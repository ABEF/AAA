"""Offline companion for the guarded V12 direct-bootstrap path. Never sends or signs."""
import argparse
import hashlib
from pathlib import Path
import re
import sys


RELEASE = '31cc730dd4d064af5f12a7eb2b5512e9fa5f6d3a2939e69e4c21abc840b605a1'
MIB = 1024 * 1024
HELPERS = {'bind:protocol_policy': 'bindProtocolPolicy(address)',
           'bind:lp_converter': 'bindConverter(address)',
           'bind:seadrop_mint': 'setSeaDropMint(address)'}


class Refused(ValueError):
    """Only locally defined messages are safe for display."""


def require(ok, label):
    if not ok:
        raise Refused(label)


def bounded(file, cap):
    require(file.is_file() and not file.is_symlink(), 'missing or indirect evidence')
    with file.open('rb') as stream:
        raw = stream.read(cap + 1)
    require(len(raw) <= cap, 'oversize evidence')
    return raw


def load_release(folder):
    import json
    require(sys.flags.isolated and sys.dont_write_bytecode, 'use python -I -B')
    raw = bounded(folder / 'release/popl.json', MIB)
    require(hashlib.sha256(raw).hexdigest() == RELEASE, 'release identity')
    for name, pin in json.loads(raw)['service_sha256'].items():
        body = bounded(folder / name, 64 * MIB)
        require(hashlib.sha256(body).hexdigest() == pin, 'service source pin')
    # Use a freshly assembled, privately controlled source tree, never input-supplied modules.
    sys.path.insert(0, str(folder))
    global D, seq, guarded, abi, authority
    from zzz_ops import deployment_plan as D, deployment_sequence as seq, guarded_v12 as guarded
    from zzz_ops import abi, v12_authority as authority
    require(D.ROOT.resolve() == folder, 'assembly path')


def quantity(value):
    require(type(value) is str and re.fullmatch(r'0x(?:0|[1-9a-fA-F][0-9a-fA-F]{0,15})', value),
            'RPC quantity')
    return int(value, 16)


def checked_graph(plan, result):
    graph = plan['bindings_plan']
    base = graph['policy_plan']
    require((plan['schema'], graph['schema'], base['schema'], result['schema']) == (4, 3, 2, 4)
            and result['scope'] == 'unsealed_v12_original_closed_graph_and_permission_history'
            and result['build'] == base['build'] == D.GUARDED_BUILD_PROFILE
            and base['chain_id'] == 4663 and result['instance_count'] == 39
            and result['module_count'] == 16 and result['passes'] == 4, 'guarded pre-seal scope')
    for key, obj in [('plan', plan), ('bindings_plan', graph), ('policy_plan', base)]:
        require(result[key + '_sha256'] == D.sha(D.canonical(obj)), 'pre-seal plan digest')
    for key in ('guarded_runtime_projection_verified', 'prelaunch_snapshot_matched', 'binding_graph_matched',
                'access_permission_history_matched', 'protocol_policy_history_matched',
                'module_event_history_matched', 'seadrop_permission_history_matched'):
        require(result[key] is True, 'incomplete pre-seal observation')
    for key in ('production_approved', 'ready_for_submission', 'sealing_authorized'):
        require(result[key] is False, 'unexpected authorization')
    anchor = base['observed_block']
    require(all(type(anchor[k]) is int and 0 < anchor[k] < 2**64 for k in ('number', 'timestamp'))
            and result['anchor'] == dict(anchor, hash=D._hash(anchor['hash'])), 'pre-seal anchor')
    require(not (graph['contracts'].keys() & base['contracts'].keys()), 'duplicate role')
    return base, {**base['contracts'], **graph['contracts']}


def prepare(capsule, raw, start, plan, result):
    from zzz_ops.production_v2 import NATIVE_DEPENDENCIES
    base, records = checked_graph(plan, result)
    sender = D._address(base['bootstrap'])
    sequence = seq.prepare(raw, sender, start, build_profile=D.GUARDED_BUILD_PROFILE, source_capsule=capsule)
    constructors = sequence['constructor_plan']
    require(constructors['input_assignments_complete'] and constructors['top_level_constructor_payloads_complete'],
            'incomplete original inputs')
    supplied = constructors['inputs']['inputs']
    require(supplied['mint_recipient'] == D._address(plan['module_history']['initial_mint_recipient'])
            and supplied['buyback_maximum_trade_usd'] == plan['buyback']['initial_maximum_usd_18']
            and supplied['sequencer'] == D._address(plan['bindings_plan']['sequencer']['address'], zero=True),
            'initial policy values')
    rows = {r['role']: r for r in constructors['instances']}
    require(len(rows) == 39 and records.keys() == rows.keys() | D.NATIVE.keys(), 'role inventory')
    addresses = {role: D._address(rec['address']) for role, rec in records.items()}
    addresses['seadrop'] = D.SEADROP
    require(all(addresses[r] == target and D._hash(records[r]['runtime_keccak256']) == pin
                for r, (target, pin) in NATIVE_DEPENDENCIES.items()), 'external dependency pin')
    require(sender not in addresses.values() and all(addresses[r] == v for r, v in
            sequence['predicted_addresses'].items()), 'conditional address differs')
    build = D.Artifacts(build_profile=D.GUARDED_BUILD_PROFILE, source_capsule=capsule)
    projected = guarded.project(build, addresses)
    require(all(D._hash(records[r]['runtime_keccak256']) == pin for r, pin in projected.items()),
            'observed graph differs from build')
    late = {'g:Registry.activationAssets()': addresses['activation_assets'],
            'g:NFT.royaltyRewards()': addresses['royalty_rewards']}
    frames = {}
    for role, row in rows.items():
        data = row['full_initcode_hex']
        if data is None:
            values = [late[a['source']] if a['value'] is None else a['value'] for a in row['arguments']]
            creation = bytes.fromhex(build.contract(row['contract'])[1]['evm']['bytecode']['object'])
            data = '0x' + (creation + D.encode_constructor(row['constructor_types'], values)).hex()
        require(len(data) == 2 + 2 * row['full_initcode_bytes'] <= 2 + 2 * 49152, 'creation length')
        creator = row['creator_role']
        # The factory caller, not the factory's own creation, determines the root transaction.
        parent = {'activation_assets': 'pools', 'royalty_rewards': 'nft',
                  **dict.fromkeys(guarded.CARRIERS, 'access')}.get(role, creator or role)
        frames[addresses[role]] = dict(role=role, owner=addresses[creator] if creator else sender,
                                       root=parent, init=data, size=row['runtime_bytes'], pin=projected[role])
    steps = []
    for step in sequence['transactions']:
        if step['to'] is None:
            payload = frames[step['predicted_address']]['init']
        elif 'module_id' in step:
            payload = abi.calldata('bind(bytes32,address)', step['module_id'], step['bound_address'])
        else:
            payload = abi.calldata(HELPERS[step['id']], step['bound_address'])
        steps.append(dict(step, payload=payload))
    return steps, frames, sequence['manifest_sha256'], supplied


def verify_tree(trace, step, frames, outputs, seen):
    root = step.get('role') if step['to'] is None else None
    target = step.get('predicted_address') or step['to']
    require(trace['type'] == ('CREATE' if root else 'CALL')
            and D._address(trace['from']) == step['from'] and D._address(trace['to']) == target
            and trace['input'].lower() == step['payload'] and quantity(trace['value']) == 0, 'trace root')
    stack = [(trace, 0, step['from'])]
    count = 0
    while stack:
        node, depth, sender = stack.pop()
        count += 1
        require(count <= 512 and depth <= 32 and not node.get('error') and not node.get('revertReason')
                and node['type'] in ('CREATE', 'STATICCALL', 'CALL') and D._address(node['from']) == sender,
                'trace failed or unsupported')
        target = D._address(node['to'])
        if node['type'] == 'CREATE':
            require(target in frames and target not in seen, 'unexpected or repeated creation')
            frame = frames[target]
            require(frame['root'] == root and sender == frame['owner'] and quantity(node['value']) == 0
                    and node['input'].lower() == frame['init'], 'creation inputs or creator')
            output = node['output']
            require(isinstance(output, str) and len(output) == 2 + 2 * frame['size'] <= 2 + 2 * 24576
                    and re.fullmatch('0x[0-9a-fA-F]+', output), 'runtime length')
            code = bytes.fromhex(output[2:])
            # Only the negative-control harness reuses exact output bytes across cases.
            if code not in outputs:
                outputs[code] = '0x' + D.keccak256(code).hex()
            require(outputs[code] == frame['pin'], 'constructor returned different code')
            seen.add(target)
        children = node.get('calls', [])
        require(isinstance(children, list) and len(children) <= 512, 'trace children')
        stack.extend((child, depth + 1, target) for child in reversed(children))


def grants(step, supplied, frames):
    def topic(sig):
        return '0x' + D.keccak256(sig.encode()).hex()

    def word(addr):
        return '0x' + addr[2:].zfill(64)

    if step['id'] == 'create:access':
        return [([topic(name + 'Changed(address,bool)'), word(supplied[name.lower()])], '0x' + '1'.zfill(64))
                for name in ('Keeper', 'Guardian')]
    if step['id'] == 'bind:protocol_policy':
        addr = step['bound_address']
        return [([topic('ProtocolPolicyBound(address,bytes32)'), word(addr)], frames[addr]['pin'])]
    if 'module_id' in step:
        return [([topic('ModuleBound(bytes32,address)'), step['module_id'], word(step['bound_address'])], '0x')]
    return []


def verify(prepared, plan, captures, outputs=None):
    steps, frames, sequence_pin, supplied = prepared
    anchor = plan['bindings_plan']['policy_plan']['observed_block']
    access = steps[0]['predicted_address']
    history = [authority.normalize(e) for e in plan['authority_history']['events']]
    outputs = {} if outputs is None else outputs
    previous = (0, -1)
    block_contents = {}
    seen, txs, blocks, block_ids, pins = set(), set(), {}, {}, []
    for step, record in zip(steps, captures, strict=True):
        tx, receipt, block = (record[k] for k in ('transaction', 'receipt', 'block'))
        height, slot = quantity(tx['blockNumber']), quantity(tx['transactionIndex'])
        key, h = D._hash(tx['hash']), D._hash(tx['blockHash'])
        require(previous < (height, slot) and 0 < height <= anchor['number'] and key not in txs
                and blocks.setdefault(height, h) == h and block_ids.setdefault(h, height) == height
                and (height == anchor['number']) == (h == anchor['hash'].lower()), 'chain order')
        previous = (height, slot)
        txs.add(key)
        hashes = block['transactions']
        require(quantity(block['number']) == height and D._hash(block['hash']) == h
                and isinstance(hashes, list) and slot < len(hashes) and D._hash(hashes[slot]) == key
                and block_contents.setdefault(h, hashes) == hashes
                and sum(D._hash(entry) == key for entry in hashes) == 1,
                'block slot')
        require(record['sender_code'] == '0x' and quantity(tx['chainId']) == 4663
                and quantity(tx['type']) in (0, 1, 2) and 'authorizationList' not in tx
                and quantity(tx['nonce']) == int(step['nonce']) and quantity(tx['value']) == 0
                and tx['input'].lower() == step['payload'], 'direct transaction or constructor bytes')
        require(quantity(receipt['status']) == 1 and quantity(receipt['type']) == quantity(tx['type'])
                and D._hash(receipt['transactionHash']) == key
                and D._hash(receipt['blockHash']) == h and quantity(receipt['blockNumber']) == height
                and quantity(receipt['transactionIndex']) == slot, 'receipt')
        for row in (tx, receipt):
            require(D._address(row['from']) == step['from'] and
                    (None if row['to'] is None else D._address(row['to'])) == step['to'], 'caller or target')
        addr = receipt['contractAddress']
        require((None if addr is None else D._address(addr)) == step.get('predicted_address'), 'receipt address')
        require(isinstance(receipt['logs'], list) and len(receipt['logs']) <= authority.MAX_RECEIPT_LOGS,
                'receipt logs')
        events = [authority.normalize(e) for e in receipt['logs'] if D._address(e['address']) == access]
        require(events == [e for e in history if e['transactionHash'] == key]
                and [(e['topics'], e['data']) for e in events] == grants(step, supplied, frames)
                and all(e['address'] == access and e['blockHash'] == h and
                        quantity(e['blockNumber']) == height and quantity(e['transactionIndex']) == slot
                        for e in events), 'permission evidence')
        verify_tree(record['trace'], step, frames, outputs, seen)
        pins.append(D.sha(D.canonical(record)))
    require(len(pins) == 44 and seen == frames.keys(), 'incomplete construction')
    return dict(schema=1, scope='offline_guarded_v12_direct_construction_comparison',
                release_sha256=RELEASE, plan_sha256=D.sha(D.canonical(plan)), sequence_sha256=sequence_pin,
                capture_sha256=pins, top_level_creations=25, nested_creations=14, bindings=19,
                rpc_performed=False, canonical_history_proven=False, production_approved=False,
                ready_for_submission=False, sealing_authorized=False)


def read_captures(folder):
    files = [folder / f'{i:02d}.json' for i in range(1, 45)]
    expected = set(files)
    require(not folder.is_symlink(), 'indirect capture directory')
    for path in folder.iterdir():
        require(path in expected, 'expected only 01.json to 44.json')
        expected.remove(path)
    require(not expected, 'missing records')
    left = 16 * MIB
    for file in files:
        raw = bounded(file, min(2 * MIB, left))
        left -= len(raw)
        yield D.decode(raw, 2 * MIB)


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    for key in ('source-capsule', 'input', 'preseal-plan', 'preseal-result', 'captures', 'output'):
        parser.add_argument('--' + key, type=Path, required=True)
    parser.add_argument('--starting-nonce', required=True)
    args = parser.parse_args()
    load_release(args.source_capsule.resolve())
    raw = D.decode(bounded(args.input, D.MAX_INPUT))
    plan = D.decode(bounded(args.preseal_plan, MIB), MIB)
    result = D.decode(bounded(args.preseal_result, MIB), MIB)
    prepared = prepare(args.source_capsule.resolve(), raw, args.starting_nonce, plan, result)
    out = verify(prepared, plan, read_captures(args.captures))
    out['preseal_result_sha256'] = D.sha(D.canonical(result))
    out['checker_sha256'] = D.sha(Path(__file__).read_bytes())
    D.write_exclusive(args.output, D.render(out))


if __name__ == '__main__':
    try:
        main()
    except Refused as exc:
        sys.exit(f'Construction evidence refused at {exc}.')
    except Exception:
        sys.exit('Construction evidence refused. Check the trusted assembly, inputs and complete capture set.')
