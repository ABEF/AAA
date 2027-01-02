"""Verify equal-timestamp L2 blocks through the corrected RC1 indexer and raw replay.

Run with python -I -B rehearsal/popl-offline/rc_history_boundary.py --output
cache-popl-release-pub16/vault-rc1/hist44a. All data are synthetic. Each
adverse database is a disposable copy. No external RPC, service or signer.
"""
import argparse
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import re
import sqlite3
import subprocess
import sys
import tempfile
from types import SimpleNamespace


ROOT = Path(__file__).resolve().parents[2]
LAB = ROOT / 'cache-popl-release-pub16/vault-rc1'
PACKAGE = LAB / 'release40/candidate'
SERVICE = PACKAGE / 'service'
VERIFIER = ROOT / 'rehearsal/popl-complete/rc1_reader.py'
BUILDER = 'be259ce81858287d58f6199b9e38fa031fef0a637653551f44e7c0571870d602'
READER = 'dbdfb7d1d3d9cd9fe95848ebec58c89937a9fb97513a3d19ae7807a96ba1fd97'
AUDIT = '74a04ed5cbb47ab0e23794760cd83d75eeb59aa9a76a57453475bef8d6f1c912'
TEMPLATE = '8a5d78fa351a462c3ee717d180b6a0215b07b39a058a5609afb4f79a3f95cd5e'
CHAIN, T, DAY = 31337, 1796100000, 86400
TIMES = {10: T-5000, 11: T-4900, 12: T-4800, 13: T-4000, 14: T-400,
         15: T, 16: T, 17: T, 18: T, 19: T+1, 20: T+1, 21: T+DAY-1,
         22: T+DAY, 23: T+DAY, 24: T+DAY, 25: T+DAY+1}
# ETH lots and raw ETH royalties. ZZZ lots are twice the ETH lots.
INCOME = {14: (0, 3), 15: (1, 4), 16: (2, 5), 18: (4, 7), 19: (8, 8),
          20: (16, 2), 22: (32, 4), 23: (64, 10)}


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify():
    need(sha(VERIFIER) == BUILDER and sha(PACKAGE/'READER.json') == READER, 'Source pins')
    proof = json.loads(subprocess.check_output(
        [sys.executable, '-I', '-B', str(VERIFIER), '--verify', str(PACKAGE)], timeout=60))
    need(proof['reader_manifest_sha256'] == READER and proof['mode'] == 'verified'
         and proof['service_files'] == 175 and proof['offline_only']
         and not proof['production_approved'], 'Reader verification')
    return json.loads((PACKAGE/'READER.json').read_bytes())


def address(n):
    return f'0x{n:040x}'


def words(*values):
    return '0x'+''.join(f'{v:064x}' for v in values)


def block(n):
    return words(10000+n)


def events(roles):
    from zzz_ops.abi import keccak256
    logs = defaultdict(list)

    def emit(n, tx, role, sig, indexes, data):
        logs[n].append(dict(address=roles[role], blockNumber=hex(n), blockHash=block(n),
            transactionHash=words(100000+n*100+tx), transactionIndex=hex(tx),
            logIndex=hex(len(logs[n])), removed=False, data=words(*data),
            topics=['0x'+keccak256(sig.encode()).hex(), *map(words, indexes)]))

    transfer = 'Transfer(address,address,uint256)'
    received = 'RoyaltiesReceived(address,uint256,bool)'
    emit(10, 0, 'royalties', 'AssetAdded(address,uint256)', (0,), (0,))
    emit(10, 1, 'royalties', 'MintEndConfigured(uint64,uint256)', (), (T-4000, T-400))
    for i in (1, 2):
        emit(11, i, 'nft', transfer, (0, 100+i, i), ())
        emit(12, i, 'rewards', 'ShareWeightSynchronized(uint256,uint256,uint256,uint256,uint256,uint256)',
             (i, 7), (i, 0, 1, i))
        emit(12, i, 'rewards', 'CollectiveWeightSynchronized(uint256,uint256,uint256,uint256,uint256)',
             (i,), (i, 0, 1, i))
        emit(12, i, 'membership', 'MembershipActivated(uint256)', (i,), ())
        emit(12, i, 'royalties', 'Activated(uint256,uint256)', (i,), (i,))
        emit(12, i, 'vault', 'SharesAdded(uint256,uint256,uint256,uint256)', (i, 7), (1, 100*10**18))
    emit(13, 0, 'royalties', received, (0,), (3, 0))
    emit(14, 0, 'royalties', 'RoyaltyOpeningFinalized(uint256,uint256,uint256)', (), (T-400, 2, 3))
    cursor = 0
    for n, (lots, amount) in INCOME.items():
        if lots:
            for asset, scale in ((0, 1), (20, 2)):
                q = lots*scale
                emit(n, 0, 'rewards', 'PoolRewardsCredited(uint256,address,uint256,uint256)',
                     (7, asset), (16*q, 2*q))
                emit(n, 0, 'fees', 'FeesAllocated(uint256,address,uint256,uint256)',
                     (7, asset), (20*q, 0))
        after = (cursor+amount) % 3
        emit(n, 1, 'royalties', 'RoyaltiesAllocated(address,uint256,uint256,uint256,uint256,uint256)',
             (0,), (amount, 2, 3, cursor, after))
        if n == 14:
            emit(n, 1, 'royalties', 'InitialRoyaltiesAllocated(address,uint256,uint256,uint256)',
                 (0,), (amount, 2, 3))
        else:
            emit(n, 1, 'royalties', received, (0,), (amount, 1))
        cursor = after
    for role, amount in (('rewards', 27), ('royalties', 4)):
        emit(16, 2, role, 'Claimed(uint256,address,address,uint256)', (1, 0, 101), (amount,))
    emit(16, 3, 'nft', transfer, (101, 103, 1), ())
    emit(18, 2, 'nft', transfer, (103, 104, 1), ())
    return logs


class Fixture:
    safe = 16
    fault = None

    def __init__(self, roles):
        self.logs = events(roles)
        self.addresses = set(roles.values())

    def call(self, method, params):
        if method == 'eth_chainId':
            return hex(CHAIN)
        if method == 'eth_blockNumber':
            return hex(self.safe+11)
        if method == 'eth_getBlockByNumber':
            n = int(params[0], 16)
            if n == 17 and self.fault == 'missing':
                return None
            return dict(number=hex(n+int(n == 17 and self.fault == 'misnumbered')),
                        hash=block(n), parentHash=block(n-1),
                        timestamp=hex(TIMES[n]-int(n == 17 and self.fault == 'regression')))
        need(method == 'eth_getLogs' and set(params[0]['address']) == self.addresses, 'Unexpected RPC')
        start, end = [int(params[0][key], 16) for key in ('fromBlock', 'toBlock')]
        result = [dict(log) for n in range(start, end+1) for log in self.logs.get(n, [])]
        if self.fault == 'order':
            result[-1]['transactionIndex'] = '0x0'
        return result[::-1]


def expected(height, selected, day, scale):
    # Enumerate tickets one raw unit at a time, independently of the replay's
    # quotient, remainder and wrapping logic. LP divisions are exact halves.
    cursor = lots = royalties = 0
    for n, (q, amount) in INCOME.items():
        if n > height:
            break
        inside = not day or TIMES[height]-TIMES[n] < DAY
        if inside:
            lots += q*scale*len(selected)
        for _ in range(amount):
            if inside and scale == 1 and (1, 2, 2)[cursor % 3] in selected:
                royalties += 1
            cursor += 1
    return [8*lots, lots, royalties]


def audit_source():
    # This file is a separate operator tool, absent from the reader package.
    # Load only its pinned bytes, never add the checkout to the import path.
    path = ROOT/'frontend_api/history_audit.py'
    raw = path.read_bytes()
    need(hashlib.sha256(raw).hexdigest() == AUDIT, 'Independent audit source')
    ns = dict(__file__=str(path), __name__='lab_history_audit')
    exec(compile(raw, str(path), 'exec'), ns)
    return ns['HistoryAudit'], ns['AuditError']


def run(folder):
    from indexer.monitor import Indexer, IndexerSafetyError
    from frontend_api.history import History, HistoryError
    from frontend_api.earnings_exact_lp import ExactReplay

    audit_type, audit_error = audit_source()
    template = LAB/'wrestore41b/input.json'
    raw = template.read_bytes()
    need(hashlib.sha256(raw).hexdigest() == TEMPLATE, 'Synthetic fixture origin')
    profile = json.loads(raw)
    # Build a new raw-only configuration in memory. Never open the earlier
    # checkpoint, database or catalogue, or bind them to a different history.
    profile.pop('runtime_catalogue')
    profile['earnings_history'].pop('checkpoint')
    profile['rpc_urls'] = ['http://127.0.0.1:1']
    profile['deployment_block_hash'] = block(10)
    profile['history'].update(database=str(folder/'source.sqlite'), start_parent_hash=block(9))
    need(profile['deployment_block'] == profile['history']['start_block'] == 10
         and profile['chain_id'] == CHAIN and profile['confirmations'] == 12
         and profile['assets'][1]['address'] == address(20), 'Fixture identity')
    extra, = profile['earnings_history']['deployments']
    roles = {key: profile['contracts'][key]['address']
             for key in ('nft', 'vault', 'rewards', 'royalties', 'handoff')}
    roles.update({key: extra[key]['address'] for key in ('fees', 'membership')})
    rpc = Fixture(roles)
    pair = (address(0), address(20))
    descriptors = {asset: SimpleNamespace(symbol=symbol, decimals=18)
                   for asset, symbol in zip(pair, ('ETH', 'ZZZ'))}
    config = profile['history']
    need(set(config['contracts']) == set(roles.values()), 'Synthetic emitter inventory')
    refused, reads = {}, []
    ix = Indexer(dict(config, chain_id=CHAIN, confirmations=12), rpc)

    def compare(path):
        source = Fixture(roles)
        source.safe = 25
        # Both endpoints are inert. The injected second stream regenerates
        # pristine synthetic records. It is not an independent provider.
        check = dict(schema=1, provider_id='synthetic_fixture', rpc_urls=['http://localhost:1'],
                     independence_review_sha256=sha(Path(__file__)))
        audit = audit_type(dict(profile, history=dict(config, database=str(path))), check, rpc=source)
        result = audit.run(extra['controller'], 10, 25)
        need(set(result['required_earnings_emitters']) == set(roles.values())
             and result['rpc_logs'] == 64, 'Incomplete audit scope')
        return result

    def replay(height, selected=(1,), path=None):
        history = History(config if path is None else dict(config, database=str(path)),
                          chain_id=CHAIN, **{k: roles[k] for k in ('nft', 'rewards', 'royalties')})
        args = dict(nft_id=selected[0]) if len(selected) == 1 else dict(wallet_ids=selected, tracked_assets=pair)
        model = ExactReplay(TIMES[height], **args)
        model.begin(roles, pair, pair[:1], fee_intake_version=1, royalty_settlement_version=4)
        snapshot = history.read(block_number=height, block_hash=block(height), block_timestamp=TIMES[height],
                                minted_count=2, lp_assets=set(pair), royalty_assets={pair[0]},
                                consumer=model, extra_emitters=roles.values())
        model.finish()
        return model, snapshot, model.report(descriptors)

    def values(row):
        return [int(row[k+'_raw']) for k in ('lp_individual', 'lp_collective', 'royalties')]

    def check(height):
        for selection in ((1,), (2,), (1, 2)):
            model, snapshot, report = replay(height, selection)
            who = 101 if height < 16 else 103 if height < 18 else 104
            need(snapshot.owners == {1: address(who), 2: address(102)}, 'Transfer sequence')
            paid = 27 if height >= 16 else 0
            need(snapshot.claims == ({(1, pair[0]): (27, 4)} if paid else {}), 'Paid amounts')
            need(report['window'] == dict(after_timestamp_exclusive=TIMES[height]-DAY,
                                          through_timestamp_inclusive=TIMES[height]), 'Rolling window')
            for period in ('all_time', 'last_24h'):
                need([row['asset'] for row in report[period]] == list(pair), 'Currency order')
                for scale, row in enumerate(report[period], 1):
                    need(values(row) == expected(height, selection, period == 'last_24h', scale),
                         'Per-period earnings')
            for i in selection:
                for scale, asset in enumerate(pair, 1):
                    owner, collective, _ = expected(height, (i,), False, scale)
                    if i == 1 and scale == 1:
                        owner -= paid*8//9
                        collective -= paid//9
                    need(model.components(i, asset) == (owner, collective), 'Outstanding LP')
            reads.append(dict(height=height, selected=list(selection), seconds_from_day=TIMES[height]-T-DAY,
                              lifetime=list(map(values, report['all_time'])),
                              last_24h=list(map(values, report['last_24h']))))

    try:
        need(ix.step() == 7 and ix.next_block == 17, 'First span')
        rpc.safe = 20
        for fault, code in [('missing', 'header_unavailable'), ('misnumbered', 'invalid_header'),
                            ('regression', 'invalid_timestamp'), ('order', 'invalid_transaction_order')]:
            rpc.fault = fault
            before = list(ix.db.iterdump())
            try:
                ix.step()
            except IndexerSafetyError as exc:
                need(exc.code == code and list(ix.db.iterdump()) == before, 'Unsafe ingestion')
                refused[fault] = code
            else:
                raise ValueError('Expected writer refusal')
        rpc.fault = None
        need(ix.step() == 4, 'Second span')
        rpc.safe = 25
        need(ix.step() == 5 and ix.next_block == 26, 'Final span')
        for n in range(14, 26):
            check(n)

        def altered(name, sql):
            path = folder/(name+'.sqlite')
            db = sqlite3.connect(path)
            try:
                ix.db.backup(db)
                with db:
                    need(db.execute(sql).rowcount == (2 if name == 'omission' else 1), 'Fault injection')
            finally:
                db.close()
            return path

        for fault, sql, reason in (
                ('gap', 'DELETE FROM blocks WHERE number=17', 'block history has gaps'),
                ('parent', 'UPDATE blocks SET parent=hash WHERE number=17', 'ancestry or timestamps'),
                ('time', 'UPDATE blocks SET timestamp=timestamp-1 WHERE number=17', 'ancestry or timestamps'),
                ('partial', 'DELETE FROM logs WHERE block_number=20 AND log_index=0', 'funded LP reward credit')):
            path = altered(fault, sql)
            try:
                replay(23, path=path)
            except HistoryError as exc:
                need(reason in str(exc), 'Wrong replay refusal')
                refused[fault] = reason
            else:
                raise ValueError('Expected reader refusal')

        # Local consistency cannot attest the original clock or a complete
        # RPC response. Report these as limitations, never accepted totals.
        drift = altered('drift', 'UPDATE blocks SET timestamp=timestamp+1 WHERE number=18')
        omission = altered('omission', 'DELETE FROM logs WHERE block_number=20 AND log_index IN (0,1)')
        original = compare(config['database'])
        need(original['status'] == 'matched' and original['local_logs'] == 64
             and original['local_logs_sha256'] == original['rpc_logs_sha256'], 'Intact audit mismatch')
        missing = compare(omission)
        need(missing['status'] == 'mismatch' and missing['local_logs'] == 62
             and missing['rpc_logs_sha256'] == original['rpc_logs_sha256']
             and missing['discrepancies']['missing_from_index'] == dict(count=2,
                 examples=[dict(block_number=20, log_index=i) for i in (0, 1)]), 'Wrong omitted rows')
        try:
            compare(drift)
        except audit_error as exc:
            need(str(exc) == 'header_disagreement', 'Wrong clock disagreement')
        else:
            raise ValueError('Audit accepted changed header')
        audit_summary = dict(source_sha256=AUDIT, template_sha256=TEMPLATE,
            source_git_blob='0b06e5d0a8ba077ce35d8894c86a7a3a84f64d9a',
            intact=original['status'], local_logs=original['local_logs'],
            logs_sha256=original['local_logs_sha256'], headers_sha256=original['block_headers_sha256'],
            omission=missing['status'], missing=missing['discrepancies']['missing_from_index'],
            interior_second='header_disagreement', scope='Separate operator source with verified RC1 '
            'imports. HistoryAudit constructor and run over blocks 10 to 25, synthetic raw-only '
            'configuration and injected duplicate fixture. No HTTP, CLI or provider independence.')
        truth = expected(23, (1,), True, 1)
        observations = {}
        for name, path, offset in [('interior_second', drift, 4), ('whole_credit', omission, -16)]:
            _, _, report = replay(23, path=path)
            day, life = [values(report[key][0]) for key in ('last_24h', 'all_time')]
            need(day[:2] == [truth[0]+8*offset, truth[1]+offset], 'Undetected change differs')
            need((life == expected(23, (1,), False, 1)) == (name == 'interior_second'), 'Lifetime control')
            observations[name] = dict(last_24h=day, lifetime=life, matches_independent_schedule=False)
        need(replay(23)[2]['last_24h'][0]['lp_individual_raw'] == str(truth[0]), 'Original changed')
        return dict(blocks=len(TIMES), logs=sum(map(len, rpc.logs.values())), confirmations=12,
                    separate_audit=audit_summary,
                    refused=refused, reads=reads, currencies=['ETH','ZZZ'],
                    components=['lp_individual','lp_collective','royalties'], day_seconds=DAY,
                    negative_controls_block23_nft1_eth=dict(expected_day=truth,
                    expected_lifetime=expected(23, (1,), False, 1), local_replay_only=observations))
    finally:
        ix.close()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument('--output', type=Path, required=True)
    out = parser.parse_args().output.absolute()
    need(sys.flags.isolated and sys.flags.dont_write_bytecode and out.parent == LAB
         and out.resolve() == out and re.fullmatch('hist44[a-z]', out.name), 'Fresh private lab only')
    out.mkdir(mode=0o700)
    manifest = verify()
    sys.path.insert(0, str(SERVICE))
    with tempfile.TemporaryDirectory(dir=out) as name:
        result = run(Path(name))
    used = {}
    for key, module in list(sys.modules.items()):
        if key.partition('.')[0] in ('frontend_api', 'indexer', 'zzz_ops', 'keeper'):
            path = Path(module.__file__).resolve()
            relative = path.relative_to(SERVICE).as_posix()
            used[relative] = sha(path)
            need(used[relative] == manifest['service_sha256'][relative], 'Source mismatch')
    result.update(script=sha(Path(__file__)), verifier=BUILDER, reader=READER, sources=used,
                  service_map_sha256=manifest['service_map_sha256'], base=manifest['base_manifest_sha256'],
                  audit_module_packaged='frontend_api/history_audit.py' in manifest['service_sha256'],
                  production_approved=False, transactions_submitted=0,
                  scope='Synthetic reversed log responses, seven configured emitters, two NFTs, three '
                        'selections. Raw SQLite History and ExactReplay only. No live getters, prices, '
                        'checkpoint, API, archive, independent provider, timing or adoption proof.')
    with (out/'result.json').open('x', encoding='utf-8', newline='\n') as stream:
        json.dump(result, stream, sort_keys=True, indent=2)
        stream.write('\n')
    print('RC1 history boundary checks complete. Two local replay limitations recorded.')
