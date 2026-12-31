"""Fresh private V12 SQLite history and synthetic read-only RPC for the browser lab."""
import copy
from pathlib import Path
import tempfile
import time

from frontend_api.earnings_checkpoint_build import build
from frontend_api.earnings_exact_lp import ExactReplay
from frontend_api.service import Projection, ZERO
from indexer.monitor import Indexer
from tests_python.test_earnings_checkpoint_v2 import Checkpoint2APITests
from tests_python.test_earnings_checkpoints import MarketRPC, block_hash
from tests_python.test_exact_lp_profile7 import Fresh7API
from tests_python.test_frontend_api import addr
from tests_python.test_v12_earnings_history import identifiers, install_catalogue
from tests_python.test_wallet_summary_all import WrappedSummaryRPC
from tests_python.v12_wallet_fixture import artwork, bind_v12, put_artwork
from zzz_ops.abi import keccak256

USD = 10**18
TIP = 99
BUCKET = 7


class Market(MarketRPC):
    def __init__(self, inner, nft, timestamp):
        super().__init__(inner, nft)
        self.timestamp = timestamp

    def header(self, n):
        return dict(super().header(n), timestamp=hex(self.timestamp - (TIP - n) * 1200),
                    gasLimit=hex(40_000_000))

    def call(self, method, params=None):
        if method == 'eth_getBlockByHash':
            if params != [self.hash(TIP), False]:
                raise ValueError('Unexpected block fee request')
            return self.header(TIP)
        return super().call(method, params)


class Portfolio:
    # Reuse event encoders, getters and publication, never run historical tests.
    put = Checkpoint2APITests.put
    emit = Checkpoint2APITests.emit
    royalty = Checkpoint2APITests.royalty
    sync_views = Checkpoint2APITests.sync_views
    install = Checkpoint2APITests.install

    def model(self):
        result = ExactReplay(self.now, track_all=True)
        result.begin(self.roles, self.pair, self.royalties, fee_intake_version=1,
                     royalty_settlement_version=4)
        for row in self.rows:
            height = int(row['blockNumber'], 16)
            result(row['address'], row['topics'], row['data'], height, row['blockHash'],
                   int(self.rpc.header(height)['timestamp'], 16), row['transactionHash'],
                   int(row['logIndex'], 16))
        result.finish()
        return result

    def activate(self, ordinal, shares, block):
        token = self.ids[ordinal - 1]
        supply = self.model().supply[BUCKET] + shares
        self.emit('rewards', 'ShareWeightSynchronized(uint256,uint256,uint256,uint256,uint256,uint256)',
                  (token, BUCKET), (ordinal, 0, shares, supply), block)
        self.emit('rewards', 'CollectiveWeightSynchronized(uint256,uint256,uint256,uint256,uint256)',
                  (token,), (ordinal, 0, 1, ordinal), block)
        self.emit('membership', 'MembershipActivated(uint256)', (token,), (), block)
        self.emit('royalties', 'Activated(uint256,uint256)', (token,), (artwork(ordinal)[0]+1,), block)
        self.emit('vault', 'SharesAdded(uint256,uint256,uint256,uint256)',
                  (token, BUCKET), (shares, 100*USD), block)

    def fees(self, n, block):
        for asset in self.pair:
            self.emit('rewards', 'PoolRewardsCredited(uint256,address,uint256,uint256)',
                      (BUCKET,asset), (16*n,2*n), block)
            self.emit('fees', 'FeesAllocated(uint256,address,uint256,uint256)',
                      (BUCKET,asset), (20*n,0), block)

    def fresh(self):
        return Projection(self.config, WrappedSummaryRPC(self.rpc, self.c))

    def fill(self):
        model = self.sync_views()
        for n, token in enumerate(self.ids, 1):
            shares = model.shares.get(token, (0,0))[1]
            self.put(self.c['nft'], 'currentLPValue(uint256)', (token,),
                     (1, 1000*USD*shares//model.supply[BUCKET]))
            self.put(self.c['vault'], 'contributionUSD(uint256)', (token,), (100*USD if shares else 0,))
            self.put(self.c['vault'], 'nftStatus(uint256)', (token,), (1 if shares else 3,))
            self.put(self.c['principal_exit'], 'principalOf(uint256)', (token,), (0,0,0,0))
            self.put(self.c['royalties'], 'activationOrdinal(uint256)', (token,), (n if shares else 0,))
            for asset in self.royalties:
                self.put(self.c['royalties'], 'eligibleFor(uint256,address)', (token,asset),
                         (int(token in model.cohorts[asset]),))
        for asset in self.royalties:
            self.put(self.c['royalties'], 'effectiveEligibleCount(address)', (asset,), (len(model.cohorts[asset]),))


def fixture(case):
    f = Portfolio()
    base = Fresh7API(case)
    f.inner, f.q = base.rpc, base.q
    f.now = int(time.time())
    f.q.now = f.inner.header_timestamp = f.now
    f.q.tick = f.q.physical_side = f.q.reference = 0
    f.q.config[12:14] = [USD, 1_000_000*USD]
    f.c = dict(base.c, fees=addr(40), membership=addr(41))
    f.config = copy.deepcopy(base.config)
    bind_v12(f.config, f.c, f.put, f.inner.codes)
    policy = base.f.policy
    policy.set('entry',(100*USD,5*USD,500,2))
    for method in ('entryPolicy()','entryFingerprint()'):
        f.put(f.c['protocol_policy'],method,(),tuple(int(w,16) for w in policy.values[method]))
    f.rpc = Market(f.inner, f.c['nft'], f.now)
    f.ids = identifiers(f.c['vault'])
    f.i, f.j, f.k = f.ids
    f.owners = {f.i:addr(32), f.j:addr(30), f.k:addr(30)}
    for ordinal, identifier in enumerate(f.ids,1):
        put_artwork(f.c, f.put, ordinal, identifier)
    f.roles = {r:f.c[r] for r in ('nft','vault','rewards','royalties','handoff','fees','membership')}
    f.pair, f.royalties = [ZERO, addr(20)], [ZERO, addr(21)]
    f.tmp = tempfile.TemporaryDirectory()
    case.addCleanup(f.tmp.cleanup)
    f.path = Path(f.tmp.name)/'raw.sqlite'
    cfg = dict(database=str(f.path),start_block=10,start_parent_hash=block_hash(9),
               contracts=sorted(f.roles.values()))
    f.config['history'] = dict(cfg,max_events=1000)
    extra = {}
    for role, name in (('fees','ZZZFeeController'),('membership','ZZZMembership')):
        code = bytes([0x60,int(f.c[role],16),0])
        f.inner.codes[f.c[role]] = '0x'+code.hex()
        extra[role] = dict(address=f.c[role],code_hash='0x'+keccak256(code).hex())
        f.put(f.c[role], 'access()', values=(f.c['access'],))
        f.put(f.c['access'], 'module(bytes32)', ('0x'+keccak256(name.encode()).hex(),), (f.c[role],))
    f.config['earnings_history'] = dict(schema=1,deployments=[dict(controller=f.c['access'],**extra)],prices=None)
    f.put(f.c['fees'],'FEE_INTAKE_VERSION()',values=(1,))
    f.put(f.c['royalties'],'mintEndRevision()',values=(1,))
    f.index = Indexer(dict(cfg,chain_id=31337,rpc_urls=['http://127.0.0.1:1']),f.rpc)
    case.addCleanup(f.index.db.close)
    with f.index.db:
        for height in range(10,TIP+1):
            head = f.rpc.header(height)
            f.index.db.execute('INSERT INTO blocks VALUES(?,?,?,?,?)',
                               (31337,height,head['hash'],head['parentHash'],int(head['timestamp'],16)))
        f.index.db.execute('UPDATE cursors SET next_block=100')
    f.rows, f.indices = [], {}
    end = int(f.rpc.header(14)['timestamp'],16)
    for asset in f.royalties:
        f.emit('royalties','AssetAdded(address,uint256)',(asset,),(0,),10)
    f.emit('royalties','MintEndConfigured(uint64,uint256)',(),(end,end+3600),10)
    for token in f.ids:
        f.emit('nft','Transfer(address,address,uint256)',(ZERO,f.owners[token],token),(),11)
    f.activate(1,300*USD,13)
    for asset in f.royalties:
        f.emit('royalties','RoyaltiesReceived(address,uint256,bool)',(asset,),(8,0),14)
    f.emit('royalties','RoyaltyOpeningFinalized(uint256,uint256,uint256)',(),(end+3600,1,2),20)
    f.fees(1,20)
    for asset in f.royalties:
        f.royalty(asset,8,20,initial=True)
    f.fill()
    f.scalar = copy.deepcopy(f.config)
    for flag in ('read','summary','rpc','proof','royalty','binding','transport'):
        f.config['wallet_'+flag+'_batch'] = 1
    install_catalogue(f)
    f.install(build(f.fresh().earnings_history,21))
    f.activate(2,700*USD,41)
    f.fees(3,43)
    for asset in f.royalties:
        f.royalty(asset,9,44)
    f.fill()
    f.gets = f.fresh()
    return f
