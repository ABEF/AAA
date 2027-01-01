"""RC1 offline history recovery across competing blocks and the exact day boundary.

The original history29b receipt, frozen bundle and external runtime catalogue
are inputs only. Synthetic header/getter streams feed the restored Indexer
and Projection without an HTTP listener, wallet or existing service.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import runpy
import shutil
import sqlite3
import sys
import unittest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
LAB = ROOT/'cache-popl-release-pub16/vault-rc1'
PRIOR = LAB/'history29b'
RECEIPT = 'e7dc90ed96f60b4af2d12325238642f22b68dd44dea6ea40b6b11ae61453513f'


def need(ok, text):
    if not ok:
        raise ValueError(text)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run(out, case):
    need(sha(PRIOR/'result.json') == RECEIPT, 'Wrong predecessor')
    recorded = json.loads((PRIOR/'result.json').read_bytes())
    original, loader = HERE/'rc_history.py', HERE/'vault_rc_review.py'
    need(sha(original) == recorded['script'] and sha(loader) ==
         '1affee5f57d773928dc3fac70de60fc034fd1be1d954128ea6045d27f47b791b', 'Fixture identity')
    f = runpy.run_path(str(original))
    capsule, fixtures = f['CAPSULE'], f['FIXTURES']
    need(sha(capsule/'release/popl.json') == recorded['release'] == f['MANIFEST'], 'Release')
    runpy.run_path(str(loader))['load'](capsule)
    need(all(sha(fixtures/k) == v for k,v in recorded['support'].items()), 'Fixture changed')
    sys.path.extend((str(fixtures), str(ROOT)))
    from rpc import _Pinned, _Batches, _population, Fresh7API
    from history import History, _topic, _words, CHAIN
    from indexer.monitor import Indexer, IndexerSafetyError
    from frontend_api import history_recovery as recovery, runtime_catalogue as catalogue
    from frontend_api.history import HistoryError, ZERO
    from frontend_api.service import Projection
    from zzz_ops.abi import keccak256

    # Only open copies with SQLite. Preserve a sealed local baseline even
    # after the working database has taken new canonical blocks.
    package, frozen, dbpath = out/'package', out/'frozen', out/'working.sqlite'
    shutil.copytree(PRIOR/'backup', package)
    catalogue_path = out/'catalogue.json'
    external = PRIOR/'separate/rc1.json'
    shutil.copyfile(external, catalogue_path)
    shutil.copytree(catalogue.body_directory(external), catalogue.body_directory(catalogue_path))
    manifest, receipt = recovery.restore(package, recorded['manifest'], frozen)
    need(receipt == recorded['receipt'] == sha(frozen/'restore.json'), 'Restore receipt')
    config = recovery._materialize(recovery.load_config(frozen/'profile.json'), frozen)
    config['runtime_catalogue']['path'] = str(catalogue_path)
    check = catalogue.check(config, catalogue_path, recorded['catalogue'])
    need(check['all_ethereum_keccak_recomputed'] and check['runtime_count'] == 93, 'Runtime bodies')
    config['rpc_urls'] = ['http://127.0.0.1:1']
    config['history']['database'] = str(dbpath)
    shutil.copyfile(frozen/'databases/000.sqlite', dbpath)
    need(sha(frozen/'checkpoint.json') == recorded['checkpoint'] and
         config['confirmations'] == 12 and config['max_block_age_seconds'] == 120, 'Restored limits')
    with sqlite3.connect(dbpath.as_uri()+'?mode=ro', uri=True) as db:
        stamps = {n:(h,t) for n,h,t in db.execute('SELECT number,hash,timestamp FROM blocks')}
    db.close()
    need(set(stamps) == set(range(10,100)), 'Prior range')
    cutoff = stamps[43][1] + 86400
    need(cutoff - 3 > stamps[99][1], 'No room for new blocks')

    # Reconstruct old getter replies at their original timestamps. The
    # restored SQLite file is the only event store consumed in this check.
    class Replies(History):
        def _create_db(self):
            pass

    base = Fresh7API(case)
    c, inner = base.c, base.rpc
    original_owners = _population(base, True)
    inner.epoch = stamps[10][1] - 12000
    fixture = Replies(out, inner, base.config, c, original_owners)
    fixture.tip_time = stamps[99][1]
    need(all((fixture.hash(n), fixture.timestamp(n)) == v for n,v in stamps.items()), 'Getter anchor')
    need(set(config['history']['contracts']) == set(fixture.roles.values()), 'Emitter identity')
    roles, seed = LAB/'handoff/private-roles.json', LAB/'walletmove23a/cutover/private-genesis.json'
    need(sha(roles) == f['ROLES'] and sha(seed) == f['SEED'], 'Vault fixture')
    code = json.loads(seed.read_bytes())['alloc'][json.loads(roles.read_bytes())[0]['vault']]['code']
    need('0x'+keccak256(bytes.fromhex(code[2:])).hex() == recorded['vault_runtime'], 'Vault code')
    inner.codes[c['vault']] = code
    owners = sorted(set(original_owners.values()))
    token = next(i for i in fixture.ids if original_owners[i]==owners[0] and fixture.weights[i]==3)
    assets = sorted(set(fixture.pair + fixture.royalties))
    need(len(owners) == 4 and len(assets) == 66 and len(fixture.ids) == 1000, 'Scope')

    class Canonical(_Pinned):
        branch = 1
        retreat = False
        methods = Counter()

        def timestamp(self, n):
            if n < 100:
                return stamps[n][1] if n in stamps else fixture.timestamp(n)
            return cutoff + n - 102

        def block(self, n):
            return fixture.hash(n) if n < 100 else _words(self.branch * 10**8 + n)

        def header(self, n):
            need(9 <= n <= self.safe, 'Unexpected header request')
            return dict(number=hex(n), hash=self.block(n), parentHash=self.block(n-1),
                        timestamp=hex(self.timestamp(n)))

        def call(self, method, params=None):
            self.methods[method] += 1
            if method == 'eth_getLogs':
                query, = params
                need(set(query['address']) == set(fixture.roles.values()), 'Log filter')
                span = int(query['fromBlock'],16), int(query['toBlock'],16)
                need(span in ((100,101), (100,102), (103,103)), 'Fetch span')
                if span[0] == 103:
                    if self.retreat:
                        self.safe -= 1
                    return []
                return self.logs[::-1]
            return super().call(method, params)

        def select(self, branch, tip, buyer, tickets):
            self.branch, self.safe = branch, tip
            self.owners = dict(original_owners)
            self.owners[token] = buyer
            for addr, count in Counter(self.owners.values()).items():
                fixture._put('nft', 'balanceOf(address)', (addr,), count)
            fixture._put('nft', 'ownerOf(uint256)', (token,), buyer)
            for i, weight in fixture.weights.items():
                fixture._put('royalties', 'claimable(uint256,address)', (i, ZERO), weight*(16+tickets))
            self.states = {fixture.hash(21):self.states[fixture.hash(21)]}
            for h in range(100,tip+1):
                self.states[self.block(h)] = _Batches(inner.responses.copy(), c)
            self.logs = []
            def emit(tx, role, sig, indexes, data):
                self.logs.append(dict(address=c[role], blockNumber='0x64', blockHash=self.block(100),
                    transactionHash=_words(10**10 + branch*10+tx), transactionIndex=hex(tx),
                    logIndex=hex(len(self.logs)), removed=False,
                    topics=[_topic(sig), *(_words(value) for value in indexes)], data=_words(*data)))
            emit(0, 'nft','Transfer(address,address,uint256)', (owners[0],buyer,token), ())
            total = tickets*fixture.total_weight
            emit(1,'royalties','RoyaltiesAllocated(address,uint256,uint256,uint256,uint256,uint256)',
                 (ZERO,), (total,1000,fixture.total_weight,0,0))
            emit(1,'royalties','RoyaltiesReceived(address,uint256,bool)',(ZERO,), (total,1))

    rpc = Canonical(fixture, inner, c)
    fixture.install(99)
    rpc.select(1,101,owners[1],5)
    p = Projection(config, rpc, clock=lambda:rpc.timestamp(rpc.safe))
    def index():
        return Indexer(dict(config['history'], chain_id=CHAIN, confirmations=12), rpc)

    refused, reads = [], []
    def unavailable(reason):
        try:
            p.wallet_aggregate(owners[0], rpc.safe, 0)
        except HistoryError as exc:
            need(reason in str(exc), 'Wrong history refusal')
            refused.append(reason)
            return
        raise ValueError('History crossed the canonical gap')

    def reconcile(view, subset, tickets):
        # Independent whole-unit arithmetic from original payment schedule.
        # The block 43 contribution is excluded exactly at t43 + 86,400.
        stamp = rpc.timestamp(rpc.safe)
        ids = sorted(subset)
        count = len(ids)
        weight = sum(fixture.weights[i] for i in ids)
        old = int(stamps[43][1] > stamp-86400)
        need(view['available'] and view['window']['after_timestamp_exclusive']==stamp-86400 and
             view['window']['through_timestamp_inclusive']==stamp and
             view['provenance']['block_hash']==rpc.block(rpc.safe), 'Wrong window or anchor')
        for label, per_lp, per_collective, per_ticket in (
                ('all_time',64,8,16), ('last_24h',48*old,6*old,9*old)):
            records = view[label]
            need([e['asset'] for e in records]==assets[:4 if count>1 else 66], 'Asset inventory')
            for item in records:
                asset = item['asset']
                units = count if asset in fixture.pair else 0
                expected = (per_lp*units, per_collective*units,
                            (per_ticket + (tickets if asset==ZERO else 0)) * weight
                            if asset in fixture.royalties else 0)
                actual = tuple(int(item[k+'_raw']) for k in ('lp_individual','lp_collective','royalties'))
                need(actual==expected and item['current_price']['available'] is False, 'Earnings mismatch')
        reads.append(dict(height=rpc.safe, branch=rpc.branch, nfts=count, weight=weight,
                          assets=len(records), block43_in_day=bool(old),
                          day_eth_royalties=(tickets+9*old)*weight, lifetime_eth_royalties=(16+tickets)*weight))

    def verify(tickets, affected):
        for addr in affected:
            subset = [i for i,a in rpc.owners.items() if a==addr]
            row = p.wallet_aggregate(addr, rpc.safe, 0)
            need(row['complete'] and row['verified_count']==len(subset) and
                 list(map(int,row['token_ids']))==sorted(subset), 'Wallet transfer')
            reconcile(row['earnings'], subset, tickets)
        reconcile(p.earnings(str(token)), [token], tickets)

    unavailable('has not completely processed')
    ix = index()
    try:
        need(ix.step()==2 and ix.next_block==102, 'Initial extension')
        verify(5, owners[:2])
        rpc.select(2,102,owners[2],2)
        rpc.safe = 101
        unavailable('does not match the canonical projection')
        rpc.safe = 102
        need(ix.reconcile()==2 and ix.next_block==100 and
             ix.db.execute('SELECT count(*) FROM logs WHERE block_number>=100').fetchone()==(0,),
             'Orphan rollback')
    finally:
        ix.close()
    unavailable('has not completely processed')
    ix = index()
    try:
        need(ix.step()==3 and ix.next_block==103, 'Recovery extension')
        verify(2, owners[:3])
        rpc.select(2,103,owners[2],2)
        rpc.retreat=True
        try:
            ix.step()
        except IndexerSafetyError as exc:
            need(exc.code=='confirmation_depth' and ix.next_block==103, 'Empty range mutation')
            refused.append(exc.code)
        else:
            raise ValueError('Lost confirmation accepted')
        rpc.retreat, rpc.safe = False, 103
        need(ix.step()==1 and ix.next_block==104, 'Empty range recovery')
        verify(2, [owners[2]])
        need(ix.db.execute('SELECT count(*) FROM logs WHERE block_number>=100').fetchone()==(3,),
             'Duplicate suffix')
    finally:
        ix.close()
    need(recovery.verify(frozen, recorded['manifest'])==manifest and
         sha(frozen/'restore.json')==recorded['receipt'] and sha(PRIOR/'result.json')==RECEIPT,
         'Frozen restore changed')
    for name, module in list(sys.modules.items()):
        if name.split('.')[0] in ('frontend_api','keeper','indexer','zzz_ops') and getattr(module,'__file__',None):
            need(Path(module.__file__).resolve().is_relative_to(capsule),'Release import drift')
    f['write'](out/'result.json',dict(script=sha(Path(__file__)), previous=RECEIPT,
        release=recorded['release'], manifest=recorded['manifest'], checkpoint=recorded['checkpoint'],
        runtime_count=93, emitters=7, nfts=1000, descriptors=66, wallets=4, confirmations=12,
        rollback_blocks=2, discarded_logs=3, indexed_through=103, day_seconds=86400,
        methods=rpc.methods, refused=refused, earnings=reads, submitted_transactions=0,
        deployment=False, sealing=False, production_approved=False,
        scope='Isolated working copy after frozen RC1 offline restore. Synthetic headers, events, '
              'ownership and getters. Six first-page wallet reads and three all-asset NFT reads. '
              'No live chain, completeness, provider, off-host or timing acceptance.'))


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    parser.add_argument('--output', type=Path, required=True)
    target=parser.parse_args().output.absolute()
    need(sys.flags.isolated and sys.flags.dont_write_bytecode and target.parent==LAB and
         target.resolve()==target and re.fullmatch('histreorg37[a-z0-9-]*',target.name),'New private lab only')
    target.mkdir(mode=0o700)
    case=unittest.TestCase()
    try:
        run(target, case)
    finally:
        case.doCleanups()
    print('Restored history reorg and rolling window verified.')
