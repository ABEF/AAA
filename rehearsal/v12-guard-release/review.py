"""Unsigned guarded build review. No RPC, executable payloads or profile changes."""
import argparse
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / 'v12-guard-graph'))
from rebuild import ROOT, PROFILE, INPUT, OUTPUT, SOLC, need, read, sha, source
import archive
from zzz_ops import deployment_plan as D, deployment_sequence as seq

V12 = D.FIXED_ARTWORK_PROFILE
ORDER = archive.REVIEW
GRAPH = HERE.parent / 'v12-guard-graph/graph.json'
SPECS = ORDER['constructor_specifications']()
CHILDREN = {role for role, (_, _, creator, _) in SPECS.items() if creator}
LIMITS = {'runtime_bytes': 24576, 'full_initcode_bytes': 49152}


def authenticate(build):
    # Verify both streams against an independently assembled source tree. No
    # caller-supplied digest can grant membership in this review profile.
    raw, pins, controls = source()
    _, contracts, delta = archive._builds(build)
    mapping = json.loads(read(GRAPH, archive.OFFSETS))
    need(sha(raw) == INPUT == delta['input_sha256'] and
         OUTPUT == mapping['guarded_output_sha256'] == delta['output_sha256'] and
         SOLC == mapping['compiler_sha256'] == delta['solc_sha256'], 'Guarded artifact identity')
    need(mapping['instances'].keys() == SPECS.keys() and D.LIMITS == LIMITS, 'Build scope')
    identity = dict(profile=PROFILE, base=delta['base'], compiler_sha256=SOLC,
                    source_pins_sha256=sha(D.canonical(pins)), controls_sha256=controls,
                    compiler_input_sha256=INPUT, compiler_output_sha256=OUTPUT,
                    immutable_map_sha256=archive.OFFSETS, source_count=len(pins),
                    abi_layout_comparisons=delta['abi_and_storage_comparisons'],
                    size_gates=delta['runtime_and_minimum_creation_gates'])
    return contracts, mapping['instances'], identity


def context(request):
    D._keys(request, ('review_profile', 'bootstrap', 'starting_nonce', 'constructor_input', 'children'))
    need(request['review_profile'] == PROFILE, 'Separate guarded profile required')
    plan = D.validate(request['constructor_input'], profile=V12)
    inputs = plan['inputs']
    need(None not in inputs.values(), 'Missing constructor input')
    sequence = seq.derive(request['bootstrap'], request['starting_nonce'], profile=V12)
    sender = sequence['deployer']
    top = sequence['predicted_addresses']
    need(top == plan['planned_addresses'], 'Top-level addresses must match reviewed direct EOA order')
    D._keys(request['children'], CHILDREN)
    addresses = top | {key: D._address(value) for key, value in request['children'].items()}
    targets = set(addresses.values())
    external = set(D.NATIVE.values()) | {D.SEADROP, inputs['sequencer']}
    wallets = {sender} | {inputs[k] for k in ('governance', 'keeper', 'guardian', 'mint_recipient')}
    need(len(targets) == 39 and targets.isdisjoint(external | wallets) and sender not in external,
         'Duplicate or conflicting child, authority or dependency address')
    need(inputs['keeper'] not in {sender, inputs['governance'], inputs['guardian']},
         'Keeper separation required for this review')
    return plan, sequence, addresses


def word(value):
    return bytes.fromhex(value[2:]).rjust(32, b'\0')


def derive_instances(plan, addresses, build):
    contracts, offsets, _ = build
    ledger = bytes.fromhex(contracts['src/ZZZRoyaltyRewards.sol']['ZZZRoyaltyRewards']['evm']['bytecode']['object'])
    need(24573 < len(ledger) <= 49146, 'Carrier bounds')
    parts = (ledger[:24573], ledger[24573:])
    inputs = plan['inputs']
    refs = {k: word(v) for k, v in inputs.items() if k not in ('base_uri', 'buyback_maximum_trade_usd')}
    refs.update({k: word(v) for k, v in addresses.items()})
    refs.update(canonicalChainId=int(plan['chain_id']).to_bytes(32, 'big'), wrapper=bytes(32),
                creationCodeLength=len(ledger).to_bytes(32, 'big'), royaltyCodeHash=D.keccak256(ledger))
    for i, part in enumerate(parts):
        refs[f'part{i}CodeHash'] = D.keccak256(b'\x5f\x5f\xfd' + part)
    rows = {}
    for role, (name, mode, parent, sources) in SPECS.items():
        path = 'src/' + name + '.sol'
        obj = contracts[path][name]
        spec = offsets[role]
        need((spec['source'], spec['contract']) == (path, name), 'Compiler role')
        abi = next((r['inputs'] for r in obj['abi'] if r['type'] == 'constructor'), [])
        types = tuple(a['type'] for a in abi)
        need(types == D.TYPES[name] and len(types) == len(sources), 'Constructor shape')
        args = ORDER['constructor_values'](sources, plan, addresses, ledger, True)
        values = [bytes.fromhex(v[2:]) if t == 'bytes' else v for t, v in zip(types, args)]
        encoded = D.encode_constructor(types, values)
        need(encoded == ORDER['encoded'](types, args) and len(encoded) == D.argument_length(types, values),
             'Constructor encoding')
        init = bytes.fromhex(obj['evm']['bytecode']['object']) + encoded
        runtime, count = archive._project(role, bytes.fromhex(obj['evm']['deployedBytecode']['object']), spec, refs)
        if mode == 'inert_internal_create_only':
            need(count == 0 and values == [parts[int(role[-1])]], 'Inert carrier')
            runtime = b'\x5f\x5f\xfd' + values[0]
        need(0 < len(init) <= LIMITS['full_initcode_bytes'] and 0 < len(runtime) <= LIMITS['runtime_bytes'],
             'Exact constructor or runtime size refused')
        rows[role] = dict(parent=parent, full_init_bytes=len(init), full_init_sha256=sha(init),
                          runtime_bytes=len(runtime), projected_runtime_sha256=sha(runtime),
                          immutable_offsets=count)
    need(sum(row['immutable_offsets'] for row in rows.values()) == 1166, 'Binding coverage')
    return ledger, rows


def review(request, build):
    plan, sequence, addresses = context(request)
    ledger, instances = derive_instances(plan, addresses, build)
    expected = ORDER['expected_bindings'](addresses, plan['inputs'], ledger,
                                           build_profile=D.FIXED_ARTWORK_BUILD_PROFILE)
    # The historical construction lab used a single address for both roles.
    # In Access the bootstrap is the CREATE sender, even with separate governance.
    expected['access', 'bootstrap()', ()] = ('0x' + word(sequence['deployer']).hex(), False)
    reads = [[role, sig, args, value] for (role, sig, args), (value, _) in sorted(expected.items())]
    need(len(reads) == 124 and sum(sig == 'module(bytes32)' for _, sig, _, _ in reads) == 16,
         'Binding inventory')
    graph = {k: [addresses[k], row['projected_runtime_sha256']] for k, row in instances.items()}
    review = dict(schema=1, build=build[2], review_sha256=sha(D.canonical(request)), instances=instances,
                  provisional_graph_sha256=sha(D.canonical(graph)), expected_read_sha256=sha(D.canonical(reads)),
                  bootstrap_equals_governance=sequence['deployer'] == plan['inputs']['governance'],
                  construction_order_sha256=sequence['construction_order_sha256'],
                  sequence_sha256=sha(D.canonical(sequence['transactions'])), creates=sequence['creation_count'],
                  bindings=sequence['binding_count'], expected_reads=len(reads), configuration_families=
                  len(sequence['unprepared_setup_checklist']), runtime_limit=24576, init_limit=49152,
                  outcome='offline_structural_checks_passed_only', children_verified=False,
                  constructor_execution=False, permission_history_verified=False, production_approved=False,
                  deployment_profile_admitted=False, transaction_submitted=False, signing=False, sealing=False)
    return review, reads


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('input', 'build', 'output'):
        parser.add_argument('--' + key, type=Path, required=True)
    parser.add_argument('--input-sha256', required=True)
    args = parser.parse_args()
    digest = D._hash(args.input_sha256, False)
    data = read(args.input.absolute(), digest, D.MAX_INPUT)
    result, _ = review(D.decode(data), authenticate(args.build.resolve(strict=True)))
    need(read(args.input.absolute(), digest, D.MAX_INPUT) == data, 'Review changed')
    result['input_file_sha256'] = digest
    D.write_exclusive(args.output, D.canonical(result) + b'\n')
    print(PROFILE, 'structural checks passed. Provisional only. No live authority.')


if __name__ == '__main__':
    main()
