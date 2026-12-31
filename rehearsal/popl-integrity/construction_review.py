"""Synthetic envelopes only. No signing, chain, state changes or deployment."""
import argparse
import copy
import gzip
import hashlib
import importlib.util
import json
from pathlib import Path
import tempfile


ROOT = Path(__file__).resolve().parents[2]
CHECK = ROOT / 'scripts/check-v12-construction.py'
spec = importlib.util.spec_from_file_location('offline_creation', CHECK)
C = importlib.util.module_from_spec(spec)
spec.loader.exec_module(C)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check(value, label):
    if not value:
        raise ValueError(label)


def walk(node):
    yield node
    for inner in node.get('calls', []):
        yield from walk(inner)


def create_fixture(cache, population, capsule):
    """Reuse only old argument layouts, frame topology and binding encodings as controls."""
    D = C.D
    from zzz_ops.production_v2 import NATIVE_DEPENDENCIES
    source = cache / 'preflight-002/construction'
    context = cache / 'population-002/CONTINUATION_CONTEXT.json'
    account = population / 'private-accounts.json'
    check(sha(context) == '5ebcb098407e6a13f7738a843aa8badf21cf3952011ccb40e30fa5905debe6b0'
          and sha(account) == '54c191dc558962327ac8eedb418a4a948b822782ac4c4acfbbd0072f5ff827a8', 'private fixture')
    contracts = json.loads(context.read_bytes())['contracts']
    state = json.loads(account.read_bytes())
    old = json.loads((source / 'offline-plan.json').read_bytes())
    roles = {contracts[row['role']]: row for row in old['instances']}
    config = D.template(profile=D.FIXED_ARTWORK_PROFILE)
    supplied = config['inputs']
    supplied.update(old['inputs']['inputs'], base_uri='')
    build = D.Artifacts(build_profile=D.GUARDED_BUILD_PROFILE, source_capsule=capsule)
    ledger = bytes.fromhex(build.contract('ZZZRoyaltyRewards')[1]['evm']['bytecode']['object'])
    records = {name: dict(address=addr, runtime_keccak256=pin) for name, (addr, pin) in NATIVE_DEPENDENCIES.items()}
    for addr, row in roles.items():
        code = bytes.fromhex(state[addr]['code'][2:])
        records[row['role']] = dict(address=addr, runtime_keccak256='0x' + D.keccak256(code).hex())
    source_files = sorted(source.glob('??-*.json'))
    check(len(source_files) == 44, 'old order')
    entries, events = [], []
    for index, file in enumerate(source_files, 1):
        template = json.loads(file.read_bytes())
        original, receipt = template['transaction'], template['receipt']
        tx = {k: original[k] for k in ('nonce', 'from', 'to', 'chainId', 'type', 'value', 'input')}
        receipt = {k: receipt[k] for k in ('from', 'to', 'type', 'contractAddress', 'status', 'logs')}
        if tx['to'] is None:
            trace = json.loads(gzip.decompress(file.with_name(file.stem + '-trace.json.gz').read_bytes()))
            for frame in walk(trace):
                if frame['type'] != 'CREATE':
                    continue
                addr = frame['to']
                layout = roles[addr]
                role = layout['role']
                data = frame['input'][2:]
                cut = 2 * layout['creation_bytes']
                check(D.sha(bytes.fromhex(data[:cut])) == layout['creation_object_sha256'], 'historical layout')
                args = data[cut:]
                new = build.contract(layout['contract'])[1]['evm']['bytecode']['object']
                if role == 'nft':
                    # Replace only the URI. The two static addresses retain their original ABI slots.
                    args = args[:192] + '0' * 64
                if role in C.guarded.CARRIERS:
                    i = C.guarded.CARRIERS.index(role)
                    part = ledger[24573*i:24573*(i+1)]
                    args = f'{32:064x}{len(part):064x}' + part.hex().ljust((len(part)+31)//32*64, '0')
                frame.update(input='0x' + new + args, output=state[addr]['code'])
            tx['input'] = trace['input']
        else:
            trace = dict(type='CALL', **{k: tx[k] for k in ('from', 'to', 'input', 'value')})
        key = '0x' + D.sha(f'synthetic tx {index}'.encode() + tx['input'].encode())
        h = '0x' + D.sha(f'synthetic block {index}'.encode())
        slot = dict(blockNumber=hex(index), blockHash=h, transactionIndex='0x0')
        tx.update(slot, hash=key)
        receipt.update(slot, transactionHash=key)
        for log in receipt['logs']:
            log.update(slot, transactionHash=key)
            if log['address'] == contracts['access']:
                if index == 3:
                    log['data'] = records['protocol_policy']['runtime_keccak256']
                events.append(C.authority.normalize(log))
        entries.append(dict(transaction=tx, receipt=receipt, trace=trace, sender_code='0x',
                            block=dict(hash=h, number=hex(index), transactions=[key])))
    # Exercise the observer join only. No simulated review, authorization or provider endorsement.
    base = dict(schema=2, build=D.GUARDED_BUILD_PROFILE, chain_id=4663, bootstrap=entries[0]['transaction']['from'],
                observed_block=dict(number=45, hash='0x'+'ef'*32, timestamp=12345678),
                contracts={r: records.pop(r) for r in ('access', 'protocol_policy', 'zzz')})
    graph = dict(schema=3, policy_plan=base, contracts=records, sequencer=dict(address=supplied['sequencer']))
    plan = dict(schema=4, bindings_plan=graph, authority_history=dict(events=events),
                module_history=dict(initial_mint_recipient=supplied['mint_recipient']),
                buyback=dict(initial_maximum_usd_18=supplied['buyback_maximum_trade_usd']))
    result = dict(schema=4, build=D.GUARDED_BUILD_PROFILE, anchor=base['observed_block'], passes=4,
                  scope='unsealed_v12_original_closed_graph_and_permission_history', module_count=16,
                  instance_count=39, guarded_runtime_projection_verified=True, prelaunch_snapshot_matched=True,
                  binding_graph_matched=True, access_permission_history_matched=True, protocol_policy_history_matched=True,
                  module_event_history_matched=True, seadrop_permission_history_matched=True, production_approved=False,
                  ready_for_submission=False, sealing_authorized=False, plan_sha256=D.sha(D.canonical(plan)),
                  bindings_plan_sha256=D.sha(D.canonical(graph)), policy_plan_sha256=D.sha(D.canonical(base)))
    return config, plan, result, entries, json.loads(source_files[0].read_bytes())['transaction']['input']


def run(args):
    capsule = args.source_capsule.resolve()
    C.load_release(capsule)
    config, plan, result, captures, legacy = create_fixture(args.cache, args.population, capsule)
    prepared = C.prepare(capsule, config, '0', plan, result)
    outputs = {}
    controls = []

    def reject(name, reason, action):
        try:
            action()
        except C.Refused as exc:
            check(str(exc) == reason, 'unexpected refusal: ' + name)
            controls.append(name)
        else:
            raise ValueError('false acceptance: ' + name)

    with tempfile.TemporaryDirectory() as temp:
        folder = Path(temp)
        for i, record in enumerate(captures, 1):
            (folder / f'{i:02d}.json').write_bytes(C.D.canonical(record))
        match = C.verify(prepared, plan, C.read_captures(folder), outputs)
        (folder / '45.json').write_bytes(b'{}')
        reject('extra record', 'expected only 01.json to 44.json', lambda: list(C.read_captures(folder)))
    check(len(outputs) == 39, 'distinct deployed bytes')

    def test(name, step, update, reason):
        bad = list(captures)
        bad[step-1] = copy.deepcopy(bad[step-1])
        update(bad[step-1])
        reject(name, reason, lambda: C.verify(prepared, plan, bad, outputs))

    def flip(data):
        return data[:-1] + ('1' if data[-1] == '0' else '0')

    def wrong_governance(record):
        data = record['trace']['input']
        changed = flip(data[:-128]) + data[-128:]
        record['transaction']['input'] = record['trace']['input'] = changed

    mismatch = 'direct transaction or constructor bytes'
    test('different initial governance with identical runtime', 1, wrong_governance, mismatch)
    test('prior creation object', 1, lambda x: x['transaction'].update(input=legacy), mismatch)
    test('nonce gap', 2, lambda x: x['transaction'].update(nonce='0x2'), mismatch)
    test('delegated sender', 1, lambda x: x.update(sender_code='0xef0100'), mismatch)
    test('wrong network', 1, lambda x: x['transaction'].update(chainId='0x1'), mismatch)
    test('binding substitution', 10, lambda x: x['transaction'].update(input=captures[11]['transaction']['input']), mismatch)
    test('wrong getter-linked child', 13,
         lambda x: next(n for n in walk(x['trace']) if n['to'] == next(a for a, f in prepared[1].items()
                        if f['role'] == 'activation_entry')).update(input='0x00'), 'creation inputs or creator')
    test('wrong constructor return', 2, lambda x: x['trace'].update(output=flip(x['trace']['output'])),
         'constructor returned different code')
    test('extra child', 1, lambda x: x['trace']['calls'].append(x['trace']['calls'][0]),
         'unexpected or repeated creation')
    test('missing child', 1, lambda x: x['trace']['calls'].pop(), 'incomplete construction')
    test('missing original grants', 1, lambda x: x['receipt'].update(logs=[]), 'permission evidence')
    test('failed receipt', 3, lambda x: x['receipt'].update(status='0x0'), 'receipt')
    test('block slot disagreement', 3, lambda x: x['block'].update(transactions=[]), 'block slot')
    test('repeated transaction in block', 3, lambda x: x['block']['transactions'].append(x['transaction']['hash']),
         'block slot')
    test('conflicting receipt type', 1, lambda x: x['receipt'].update(type='0x2'), 'receipt')
    reject('wrong observation', 'pre-seal plan digest',
           lambda: C.checked_graph(plan, dict(result, plan_sha256='0'*64)))
    reject('missing permission verification', 'incomplete pre-seal observation',
           lambda: C.checked_graph(plan, dict(result, access_permission_history_matched=False)))
    return dict(schema=1, scope='offline synthetic guarded V12 construction comparison',
                source_sha256={f.relative_to(ROOT).as_posix(): sha(f) for f in (Path(__file__).resolve(), CHECK,
                               ROOT / 'release/popl.json')}, release_sha256=C.RELEASE,
                compiler_output_sha256=C.D.Artifacts(build_profile=C.D.GUARDED_BUILD_PROFILE,
                                                    source_capsule=capsule).file_pins['compiler-output.json'],
                accounts_sha256=sha(args.population / 'private-accounts.json'),
                matched={k: match[k] for k in ('top_level_creations', 'nested_creations', 'bindings')},
                unique_runtime_outputs=39, access_events=len(plan['authority_history']['events']),
                refused=controls, fixture='Prior Q03 ABI slots and topology, guarded runtime snapshot, synthetic '
                'transactions, blocks, observer fields and code substitutions. No CREATE execution or authentic receipts.',
                prior_stop='The sandbox refused hard-link publication after the first in-memory pass.',
                rpc_performed=False, deployment_performed=False, production_approved=False, sealing_authorized=False)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('cache', 'population', 'source-capsule', 'output'):
        parser.add_argument('--' + key, type=Path, required=True)
    args = parser.parse_args()
    evidence = run(args)
    C.D.write_exclusive(args.output, C.D.render(evidence))
