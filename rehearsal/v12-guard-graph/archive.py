"""Verify the frozen local graph and project only the two guarded LP runtimes.

The archive contains authenticated constructor results, not populated storage.
No EVM, RPC, constructor execution, transaction or deployment profile admission.
"""
import argparse
import gzip
import io
import json
from pathlib import Path
import runpy
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[2]
REVIEW = runpy.run_path(str(ROOT / 'scripts/check-local-deployment-evidence.py'))
DELTA = runpy.run_path(str(ROOT / 'rehearsal/v12-fee-accounting/check_candidate.py'))
need, sha, canonical = (REVIEW[k] for k in ('require', 'sha', 'canonical'))
read = DELTA['read']
PROFILE = REVIEW['FIXED_ARTWORK_BUILD_PROFILE']
INDEX = 'ecbbad8db8ea0e5cf0e18271e2e5b491038111821b947399785bae5c87de52b0'
OFFSETS = '0b88797cfbee0bf255f3172a24696235ddeac97f205456e44685f164f060fafd'
MAX = 128 << 20
PAIR = {'liquidity', 'lp_position_executor'}
LP_REFS = {'access', 'balancing_router', 'position_manager', 'pool_manager',
           'state_view', 'permit2'} | PAIR
# Compiler immutable names whose spelling differs from the constructor graph.
LABELS = dict(activationAssetsFactory='activation_assets_factory', royaltyFactory='royalty_factory',
              registry='pools', activationAssets='activation_assets', balanceMath='lp_balance_math',
              poolManager='pool_manager', stateView='state_view', royalties='royalty_rewards',
              balancingRouter='balancing_router', positionExecutor='lp_position_executor',
              posm='position_manager', balancer='balancing_router', ledger='rewards',
              v4Executor='lp_v4_executor', liquidityManager='liquidity', parent='lp_converter',
              validation='custody_validation', claimRouter='claim_router', metadataRenderer='metadata_renderer',
              royaltyRewards='royalty_rewards', contributionPricing='contribution_pricing',
              activationEntry='activation_entry', canonicalModule='rewards_canonical', controller='access',
              part0='royalty_data_part0', part1='royalty_data_part1', creator='royalty_factory',
              seaDrop='seadrop', seaDropCodeHash='seadrop_codehash', portfolioPolicy='portfolio_policy',
              rebalanceConfirmation='rebalance_confirmation', migrationBudget='migration_budget')


def _unpack(raw):
    with gzip.GzipFile(fileobj=io.BytesIO(raw)) as stream:
        contents = stream.read(MAX + 1)
    need(len(contents) <= MAX, 'Oversized compiler stream')
    return contents


def _builds(comparison):
    spec = REVIEW['trusted_build'](PROFILE)

    def frozen(name):
        return json.loads(_unpack(read(ROOT / spec['directory'] / name, spec['files'][name], MAX)))

    base = SimpleNamespace(profile=PROFILE, normal_size_gates=spec['normal_size_gates'],
                           input=frozen('compiler-input.json.gz'), output=frozen('compiler-output.json.gz'))
    streams = []
    for name in ('input', 'output'):
        with (comparison / (name + '.json.gz')).open('rb') as stream:
            raw = stream.read(MAX + 1)
        need(len(raw) <= MAX, 'Oversized compressed stream')
        contents = _unpack(raw)
        need(sha(contents) == DELTA[name.upper()], 'Unreviewed guarded compiler stream')
        streams.append(contents)
    delta = DELTA['compare'](base, *streams)
    base.input['sources'][DELTA['SOURCE']]['content'] = read(DELTA['PATCH'], DELTA['PIN']).decode()
    need(json.loads(streams[0]) == base.input, 'Different compiler settings or additional source changes')
    return base.output['contracts'], json.loads(streams[1])['contracts'], delta


def _archive(attempt):
    index = json.loads(read(ROOT / 'evidence/fixed-artwork-launch-20261212/INDEX.json', INDEX))
    # Reuse the prior 44-receipt wire, CREATE trace and final-getter reconciliation
    # only for the exact archived inputs it reviewed. No re-execution or new gas claim.
    review = json.loads(read(attempt.parent / 'RECONCILED.json', index['offline_result_sha256']))
    need(review == index['independent_offline_check'] and review['build_profile'] == PROFILE
         and review['submission_receipt_trace_getters_verified'] is True, 'Archive review')
    files = {}
    for name, pin in index['private_capture_sha256'].items():
        raw = read(attempt / name, pin, MAX)
        if name in ('instances.json', 'offline-plan.json'):
            files[name] = json.loads(raw)
    return files['instances.json'], files['offline-plan.json']['inputs'], index


def _historical_lp(template, actual, expected):
    """The two old LP templates have different offsets. Check their nonzero
    PUSH32 substitutions by dependency set, without reusing new offsets.
    """
    need(len(template) == len(actual), 'Runtime length')
    bound = bytearray(template)
    words = {}
    marker = b'\x7f' + bytes(32)
    start = 0
    while (hit := template.find(marker, start)) != -1:
        start = hit + 33
        value = actual[hit + 1:start]
        if any(value):
            bound[hit + 1:start] = value
            words[hit + 1] = value
    need(bound == actual, 'Runtime changed outside compiler placeholders')
    need(set(words.values()) == expected, 'Historical LP dependency set')


def _project(role, template, spec, refs):
    need(sha(template) == spec['template_sha256'], 'Guarded runtime template')
    code = bytearray(template)
    used = set()
    count = 0
    for name, offsets in spec['offsets'].items():
        word = refs[LABELS.get(name, name)]
        need(offsets and len(word) == 32, 'Missing immutable reference')
        for offset in offsets:
            span = range(offset, offset + 32)
            need(0 <= offset and not used.intersection(span) and template[offset:offset + 32] == bytes(32),
                 'Immutable placement: ' + role)
            used.update(span)
            code[offset:offset + 32] = word
            count += 1
    return bytes(code), count


def verify(attempt: Path, comparison: Path):
    rows, inputs, index = _archive(attempt.resolve(strict=True))
    old, guarded, delta = _builds(comparison)
    mapping = json.loads(read(Path(__file__).resolve().with_name('graph.json'), OFFSETS))
    specs = REVIEW['constructor_specifications']()
    need(mapping['guarded_output_sha256'] == delta['output_sha256']
         and mapping['instances'].keys() == specs.keys(), 'Different guarded binding build')
    addresses = {r['role']: r['address'] for r in rows}
    need(len(rows) == len(set(addresses.values())) == 39 and addresses.keys() == specs.keys(),
         'Incomplete or duplicate graph')
    ledger = bytes.fromhex(old['src/ZZZRoyaltyRewards.sol']['ZZZRoyaltyRewards']['evm']['bytecode']['object'])
    refs = {k: bytes.fromhex(v[2:]).rjust(32, b'\0') for k, v in (inputs['inputs'] | addresses).items()
            if isinstance(v, str) and v.startswith('0x') and len(v) in (42, 66)}
    refs.update(canonicalChainId=int(inputs['chain_id']).to_bytes(32, 'big'), wrapper=bytes(32),
                creationCodeLength=len(ledger).to_bytes(32, 'big'), royaltyCodeHash=REVIEW['keccak256'](ledger))
    for i, part in enumerate((ledger[:24573], ledger[24573:])):
        refs[f'part{i}CodeHash'] = REVIEW['keccak256'](b'\x5f\x5f\xfd' + part)
    before, after, projections = {}, {}, {}
    total_offsets = 0
    for row in rows:
        role = row['role']
        name, mode, parent, sources = specs[role]
        proof = row['create_proof']
        creator = addresses[parent] if parent else inputs['inputs']['governance']
        need(row['contract'] == name and proof['creator'] == creator
             and row['exact_normal_initcode_execution_authenticated'] is True, 'Role or creator')
        path = 'src/' + name + '.sol'
        original, candidate = old[path][name]['evm'], guarded[path][name]['evm']
        args = REVIEW['constructor_values'](sources, inputs, addresses, ledger, True)
        suffix = REVIEW['encoded'](REVIEW['TYPES'][name], args)
        creation = original['bytecode']['object']
        need(proof['input'] == row['full_initcode_hex'].lower() == '0x' + creation + suffix.hex(),
             'Archived constructor values')
        new_init = bytes.fromhex(candidate['bytecode']['object']) + suffix
        template = bytes.fromhex(original['deployedBytecode']['object'])
        new_template = bytes.fromhex(candidate['deployedBytecode']['object'])
        runtime = bytes.fromhex(proof['output'][2:])
        need(sha(runtime) == row['runtime_sha256'] and len(runtime) == row['runtime_bytes']
             and len(new_init) <= 49152 and 0 < len(runtime) <= 24576, 'Size or runtime identity')
        spec = mapping['instances'][role]
        need((spec['source'], spec['contract']) == (path, name), 'Compiler binding role')
        projected, count = _project(role, new_template, spec, refs)
        total_offsets += count
        if mode == 'inert_internal_create_only':
            need(count == 0, 'Unexpected carrier binding')
            projected = b'\x5f\x5f\xfd' + bytes.fromhex(args[0][2:])
        if role in PAIR:
            _historical_lp(template, runtime, {refs[key] for key in LP_REFS - {role}})
            need(creation != candidate['bytecode']['object'] and projected != runtime
                 and len(projected) <= 24576, 'Missing or oversized LP delta')
            projections[role] = dict(immutable_offsets=count, init_bytes=len(new_init),
                                     runtime_bytes=len(projected), runtime_sha256=sha(projected))
        else:
            need(creation == candidate['bytecode']['object'] and template == new_template
                 and projected == runtime, 'Unexpected constructor, immutable or runtime change: ' + role)
        before[role] = [row['address'], sha(runtime)]
        after[role] = [row['address'], sha(projected)]
    need(set(projections) == PAIR, 'Missing LP projection')
    return dict(archive_index_sha256=INDEX, instances_sha256=index['private_capture_sha256']['instances.json'],
                reused_offline_review_sha256=index['offline_result_sha256'],
                historical_graph_sha256=sha(canonical(before)), projected_graph_sha256=sha(canonical(after)),
                guarded_compiler_output_sha256=delta['output_sha256'], guarded_offsets_sha256=OFFSETS,
                instances=len(rows), unchanged=len(rows)-len(PAIR), guarded_immutable_offsets=total_offsets,
                projected=projections, populated_state_verified=False, guarded_constructors_executed=False,
                production_approved=False)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ('--attempt', '--comparison'):
        parser.add_argument(arg, required=True, type=Path)
    args = parser.parse_args()
    print(json.dumps(verify(args.attempt, args.comparison), sort_keys=True, indent=2))
