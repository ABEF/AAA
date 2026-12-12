"""Fresh local E18 composition; import no fixture state or production signer."""

import hashlib
import importlib.util
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
PRIOR = ROOT / 'cache-q03-fullgraph-20261203'
sys.path.insert(0, str(ROOT))


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


assert sha(PRIOR / 'continuation_v2.py') == '8b63f81e65bef3f8716b2578a7136837a6ec7ff1d1e56e39b0147b160750c83b'
assert sha(PRIOR / 'guard_hash.py') == 'd2d10d8163f8c043c950a358157f1170aeff043ce766a4e1be5687a44f001e9a'
assert sha(PRIOR / 'hybrid_stage.py') == 'a336766ee689e31bf648518216cc5fcbd93cce2571f6ed3b1fe5a648011404db'
assert sha(PRIOR / 'run_preflight.py') == '8fc2420e15ff726de605be1bec525a0bd875da78518bf9d7ce159035bc98083b'
assert sha(PRIOR / 'actor-compile-001/ACTOR_ARTIFACT.json') == 'd43db421c79ed1124e489f6e3f2619188c33d489a6d56d350e74f38d8f326716'
C = load(PRIOR / 'continuation_v2.py', 'e18_fixture')
G = load(PRIOR / 'guard_hash.py', 'e18_fresh_runtime_guard')
H = load(PRIOR / 'hybrid_stage.py', 'e18_actual_price_setup')
N = C.N
N.WORK = HERE
need = N.require
save = N.save
UNIT = N.UNIT
ZZZ = N.P.NATIVE['zzz']
CAP = 24_000_000
PADDING = 2500
PIN = 'ff4421cd0f0551eafed59e061750b4790b48394e9f7e57d7980282298062bf88'
REVIEW = N.bytes_hash(b'E18 isolated same-chain holder rights and funded abort 20261212')
POSITION_FIELDS = ('pool', 'main', 'idle_eth', 'idle_zzz', 'deposited_usd', 'centre', 'last_rebalance', 'status')
ACTIVE, PARKED = 1, 4


class Node(N.OwnedNode):
    constructor_writes = 0

    def mutate(self, method, params):
        if method == 'eth_sendTransaction' and self.phase == 'construction':
            need(self.pending == 'submission_uncertain_do_not_resend', 'Reviewed constructor only')
            self.constructor_writes += 1
            save(self.folder / f'construction-intent-{self.constructor_writes:03d}.json', params[0])
        return C.Node.mutate(self, method, params)


class Fixture(C.Fixture):
    def read(self, target, signature, *args, block='latest'):
        tx = {'from': N.SENDER, 'to': self.contracts.get(target, target), 'data': N.encode(signature, *args)}
        return N.words(self.rpc.call('eth_call', [tx, block]))

    def send(self, label, target, payload, **kwargs):
        row = super().send(label, target, payload, **kwargs)
        actual = row['transaction']
        expected = self.contracts.get(target, target) if target else None
        need(actual['from'].lower() == self.sender and
             (actual['to'].lower() if actual['to'] else None) == expected,
             'Actual sender and destination match reviewed transaction')
        need(int(row['receipt']['gasUsed'], 16) <= row['padded_gas'], 'Included gas within reviewed limit')
        return row

    def no_pending(self):
        need(self.node.pending is None, 'No unresolved fixture submission')
        for sender in (N.SENDER, C.ENTRANT):
            need(self.rpc.call('eth_getTransactionCount', [sender, 'latest']) ==
                 self.rpc.call('eth_getTransactionCount', [sender, 'pending']), 'No queued fixture nonce')


def stage(name, **details):
    print(json.dumps({'stage': name, **details}, sort_keys=True), flush=True)


def config_peer(f, peer, role, sig, *values):
    return f.send(f'{peer}:{role}:{sig}', f.graphs[peer][role], N.encode(sig, *values))


def setup_target(f, target, source):
    set_ = lambda role, sig, *args: config_peer(f, 'target', role, sig, *args)
    for role, asset in (('eth', N.ZERO), ('zzz', ZZZ)):
        pair = []
        for suffix in ('a', 'b'):
            feed = source[role + '_feed_' + suffix]
            pair.extend((feed, f.codehash(feed), N.bytes_hash(('CORRELATED FIXTURE ' + role + suffix).encode()), 86400, 18))
        set_('oracle', 'setDualFeed(address,(address,bytes32,bytes32,uint32,uint8),(address,bytes32,bytes32,uint32,uint8),uint16,bytes32)', asset, *pair, 300, REVIEW)
    set_('activation_assets', 'configureZZZ(address,bytes32,bytes32)', ZZZ, N.NATIVE_HASHES['zzz'], REVIEW)
    set_('activation_assets', 'setAsset(address,bool,bytes32,bytes32)', N.ZERO, 1, N.bytes_hash(b'ZZZ_NATIVE_ETH_V1'), REVIEW)
    set_('rewards', 'addAsset(address)', ZZZ)
    set_('migration', 'configureZZZ(address,bytes32,bytes32)', ZZZ, N.NATIVE_HASHES['zzz'], REVIEW)
    set_('protocol_policy', 'configureRandomness(address,bytes32,bytes32,uint256,uint16,uint32,bool,bytes32)',
         source['vrf'], f.codehash(source['vrf']), 1, 1, 3, 500000, 0, REVIEW)
    sale = [0, 0, 1000, 1000, 10, 1, 2, 3, 4, 5, f.sale_end, 1, 0, N.FEE,
            N.bytes_hash(bytes.fromhex(N.word(32) + N.word(0)))]
    set_('seadrop_mint', 'configure((uint16,uint16,uint16,uint16,uint8,uint48,uint48,uint48,uint48,uint48,uint48,bool,bytes32,address,bytes32),uint128,bytes32)', *sale, 5 * 10**16, REVIEW)
    set_('nft', 'setMintEnd(uint64)', f.sale_end)
    set_('nft', 'updatePublicDrop(address,(uint80,uint48,uint48,uint16,uint16,bool))', N.P.SEADROP,
         5 * 10**16, 5, f.sale_end, 1000, 1000, 1)
    dynamic = N.encode('updateAllowList(address,(bytes32,string[],string))', N.P.SEADROP, 64, 0, 96, 128, 0, 0)
    f.send('target:nft:updateAllowList', target['nft'], dynamic)
    set_('nft', 'updateCreatorPayoutAddress(address,address)', N.P.SEADROP, N.M.PAYEE)
    set_('nft', 'updateAllowedFeeRecipient(address,address,bool)', N.P.SEADROP, N.FEE, 1)
    set_('pools', 'configureNative(((address,address,uint24,int24,address),bool,bool,uint16,uint16,uint16,uint16,uint32,uint256,uint256))',
         N.ZERO, ZZZ, 10020, 200, N.ZERO, 1, 1, 5000, 500, 100, 200, 43200, 5 * UNIT, 1_000_000 * UNIT)
    set_('balancing_router', 'configureExecutionPools(bytes32[],bytes32)', 64, REVIEW, 1, N.POOL)
    set_('strategy', 'setRangeOrientation(bytes32,uint8)', N.POOL, 1)
    set_('rebalance_confirmation', 'configure(uint32,uint32,bytes32)', 600, 300, REVIEW)
    set_('access', 'setKeeper(address,bool)', N.SENDER, 1)
    set_('nft', 'addRoyaltyAsset(address)', source['royalty_currency'])
    set_('handoff', 'prepareImport(address)', source['access'])
    set_('access', 'seal()')
    for label, sig, expected in (
            ('access', 'isSealed()', 1), ('access', 'bootstrap()', 0), ('access', 'canonicalState()', 2),
            ('nft', 'mintedCount()', 0), ('vault', 'bucketCount()', 0), ('royalties', 'activationCount()', 0)):
        need(f.read(target[label], sig) == [expected], 'Target inert exact admission: ' + sig)


def bootstrap(f):
    f.prepare()
    save(f.output / 'DRIVER_SOURCES.json', {
        path.name: sha(path) for path in (Path(__file__), PRIOR / 'continuation_v2.py', PRIOR / 'run_preflight.py',
                                          PRIOR / 'hybrid_stage.py', PRIOR / 'guard_hash.py',
                                          PRIOR / 'actor-compile-001/ACTOR_ARTIFACT.json',
                                          Path(N.__file__), Path(N.M.__file__))})
    f.extra = {}
    collector = G.CodeHashCollector(PRIOR / 'guard-hash-compile-001/GUARD_ARTIFACT.json',
                                    artifact_sha256=PIN, root=ROOT)
    Node.guard = G.derive_guard(N.M.Node.guard, collector)
    f.collector = collector
    f.node = Node(N.ANVIL, f.output / 'node', f.initial)
    f.node.__enter__()
    f.rpc = f.node
    f._construct()
    source = f.contracts
    source_instances = set(source.values())
    stage('actual_source_39_constructed')
    dest_folder = f.output / 'target'
    dest_folder.mkdir()
    destination = Fixture(dest_folder)
    destination.node, destination.rpc, destination.artifacts = f.node, f.rpc, f.artifacts
    f.node.phase = 'construction'
    destination._construct()
    target = destination.contracts
    common = set(N.P.NATIVE.values()) | {N.P.SEADROP}
    need(len(source_instances - common) == 39 and len(set(target.values()) - common) == 39 and
         source_instances.intersection(target.values()) == common, 'Two independent exact 39-instance peers')
    f.graphs = {'source': source, 'target': target}
    stage('actual_target_39_constructed')
    # The retained fixture provides reviewed true native pool/feed/SeaDrop config.
    C.Q.Preflight._configure(f)
    currency = f.deploy('royalty_currency', 'MockToken', 6, token=True)
    f.configure('nft', 'addRoyaltyAsset(address)', currency)
    setup_target(f, target, source)
    stage('source_operating_target_inert_sealed')


def activate(f, sender, identifier, native, amount):
    if not native:
        f.send_as(sender, 'exact ZZZ approval', 'zzz', N.encode('approve(address,uint256)', f.contracts['entry'], amount))
    fingerprint = f.read('protocol_policy', 'entryFingerprint()')[0]
    deadline = int(f.head()['timestamp'], 16) + 600
    value = amount if native else 0
    asset = N.ZERO if native else ZZZ
    payload = N.encode('executeReviewed((uint256,bytes32,address,uint256,uint128,uint256,bool),uint16,bytes32)',
                       identifier, N.POOL, asset, amount, 1, deadline, 0, 300, fingerprint)
    f.send_as(sender, 'native Vault activation' if native else 'fixed ZZZ Vault activation',
              'entry', payload, value=value, cap=N.CAP, padding=2000)


def position(f):
    return dict(zip(POSITION_FIELDS, f.read('vault', 'group(uint256)', f.bucket), strict=True))


def seed_source(f):
    C.preparation(f)
    f.send('explicit fixture holder gas', C.ENTRANT, '0x', value=10 * UNIT)
    f.configure('zzz', 'transfer(address,uint256)', C.ENTRANT, 50_000 * UNIT)
    f.node.mutate('anvil_impersonateAccount', [C.ENTRANT])
    f.configure('seadrop', 'mintPublic(address,address,address,uint256)', f.contracts['nft'], N.FEE,
                N.ZERO, 3, value=15 * 10**16, cap=N.CAP)
    f.ids = [f.read('nft', 'tokenAtOrdinal(uint256)', i)[0] for i in range(1, 4)]
    for index, identifier in enumerate(f.ids):
        remaining = f.read('nft', 'remainingToReveal()')[0]
        request = f.read('nft', 'requestOf(uint256)', identifier)[0]
        f.configure('vrf', 'fulfill(uint256,uint256,uint256)', request, remaining - 1 if index == 1 else 0, index + 1)
        f.configure('nft', 'finalizeTraits(uint256)', identifier)
    activate(f, N.SENDER, f.ids[0], True, 5 * UNIT)
    f.configure('nft', 'transferFrom(address,address,uint256)', N.SENDER, C.ENTRANT, f.ids[1])
    activate(f, C.ENTRANT, f.ids[1], False, 8_000 * UNIT)
    f.bucket = f.read('vault', 'nftBucket(uint256)', f.ids[0])[0]
    need(f.bucket == f.read('vault', 'nftBucket(uint256)', f.ids[1])[0] > 0 and
         f.read('vault', 'nftBucket(uint256)', f.ids[2]) == [0] and
         f.read('royalties', 'activationCount()') == [2] and f.read('royalties', 'totalWeight()') == [4],
         'Two active unequal-weight holders and one dormant NFT use exact current rights')
    before = position(f)
    need(before['status'] == ACTIVE and f.read('liquidity', 'secondaryId(uint256)', before['main']) == [0], 'Initial main only')
    f.configure('portfolio_policy', 'setMode(bytes32,bool,bytes32)', N.POOL, 1, REVIEW)
    adjustment_time = max(int(f.head()['timestamp'], 16) + 1, before['last_rebalance'] + 43200)
    need(adjustment_time + 600 < f.sale_end, 'Regular geometry adjustment precedes the fixture sale close')
    f.advance(adjustment_time)
    spot, _, protocol_fee, lp_fee = f.native_market()
    limit = before['centre'] * 83 // 100
    need(protocol_fee == 0 and lp_fee == 10020 and 4295128739 < limit < spot, 'Actual static fee and downward test target')
    active_liquidity = f.read('state_view', 'getLiquidity(bytes32)', N.POOL)[0]
    net = H.ceildiv(active_liquidity * (1 << 96) * (spot - limit), spot * limit)
    gross = H.ceildiv(net * 1_000_000, 1_000_000 - lp_fee) + UNIT
    need(0 < gross <= 10_000 * UNIT, 'Bounded finite external exact trade')
    f.configure('external_actor', 'moveTo(uint160,uint256)', limit, gross, value=gross)
    need(f.native_market()[0] == limit, 'Real trade reached price target')
    ref = H.publish_actual_spot(f, N)
    need(f.read('strategy', 'rebalanceReady(uint256)', f.bucket) == [1], 'Regular guarded governance geometry adjustment ready')
    f.configure('vault', 'rebalance(uint256,uint128,uint256)', f.bucket, 1, int(f.head()['timestamp'], 16) + 600)
    main = position(f)['main']
    residual = f.read('liquidity', 'secondaryId(uint256)', main)[0]
    need(main > 0 and main != before['main'] and residual > 0 and residual != main and
         f.read('liquidity', 'activeSecondaryCount()') == [1], 'Actual residual created under ordinary guards')
    legs = []
    for identifier in (main, residual):
        l_value = f.read('position_manager', 'getPositionLiquidity(uint256)', identifier)[0]
        owner = f.read('position_manager', 'ownerOf(uint256)', identifier)[0]
        need(l_value > 0 and owner == int(f.contracts['vault'], 16), 'Real same-pool native position belongs to source Vault')
        legs.append({'id': identifier, 'liquidity': l_value, 'ticks': f.read('liquidity', 'ticks(uint256)', identifier)})
    # Accrue both assets through a genuine v4 trader. Actual fees must be funded before freeze.
    trader = f.deploy('external_trader', 'Source9RehearsalTrader')
    f.configure(trader, 'execute(bool,uint256,uint256,uint160)', 1, UNIT // 2, 1, 4295128740, value=UNIT // 2)
    f.configure('zzz', 'approve(address,uint256)', trader, 1000 * UNIT)
    f.configure(trader, 'execute(bool,uint256,uint256,uint160)', 0, 1000 * UNIT, 1,
                1461446703485210103287273052203988822378723970341)
    f.configure('vault', 'collectFees(uint256,uint256)', f.bucket, int(f.head()['timestamp'], 16) + 600)
    currency = f.contracts['royalty_currency']
    f.send('Opening native royalty receipt', 'royalties', '0x', value=4 * UNIT)
    f.configure(currency, 'mint(address,uint256)', f.contracts['royalties'], 4_000_005)
    f.configure('royalties', 'sync(address)', N.ZERO)
    f.configure('royalties', 'sync(address)', currency)
    f.advance(f.sale_end + 3601)
    f.send('Post-opening native royalty receipt', 'royalties', '0x', value=2 * UNIT + 1)
    f.configure(currency, 'mint(address,uint256)', f.contracts['royalties'], 2_000_005)
    for asset in (N.ZERO, currency):
        f.configure('royalties', 'sync(address)', asset)
    for asset in (N.ZERO, ZZZ):
        for identifier in f.ids[:2]:
            need(f.read('rewards', 'claimable(uint256,address)', identifier, asset)[0] > 0, 'Actual LP fees backed for active holder in both currencies')
    f.extra.update({'actual_source_pool': N.POOL, 'before_replacement': before, 'market': ref, 'legs': legs,
                    'main': main, 'residual': residual, 'initial_owner_transfers': 1})
    save(f.output / 'SOURCE_PHYSICAL_POSITIONS.json', f.extra)
    stage('real_two_position_lp_and_funded_earnings', nfts=len(f.ids), legs=legs)


def park_source(f):
    f.configure('access', 'setPaused(bool)', 1)
    p = position(f)
    shares = f.read('vault', 'bucketTotalShares(uint256)', f.bucket)[0]
    main, residual = f.extra['main'], f.extra['residual']
    need(p['main'] == main and p['status'] == ACTIVE and f.read('liquidity', 'secondaryId(uint256)', main) == [residual], 'Reviewed active main and residual')
    portfolio = f.read('liquidity', 'executionPortfolioFingerprint(uint256)', main)[0]
    epoch = f.read('migration', 'custodyEpoch(uint256)', f.bucket)[0]
    nonce = f.read('migration', 'parkingNonce(uint256)', f.bucket)[0]
    proposed = f.read('liquidity', 'portfolioAmounts(uint256)', main)
    need(len(proposed) == 2 and min(proposed) > 0, 'Both real assets available in parked portfolio')
    minima = [max(1, amount * 999 // 1000) for amount in proposed]
    row = f.configure('migration', 'park((uint256,bytes32,uint256,uint256,uint256,uint64,uint64,address,address,uint128,uint128,uint256,bytes32,bytes32))',
                      f.bucket, N.POOL, main, shares, p['deposited_usd'], epoch, nonce, N.ZERO, ZZZ, *minima,
                      int(f.head()['timestamp'], 16) + 600, REVIEW, portfolio)
    parked = position(f)
    need(parked['main'] == 0 and parked['status'] == PARKED and f.read('liquidity', 'activeSecondaryCount()') == [0] and
         f.read('liquidity', 'secondaryId(uint256)', main) == [0] and
         f.read('vault', 'bucketTotalShares(uint256)', f.bucket) == [shares] and
         f.read('migration', 'parkingNonce(uint256)', f.bucket) == [nonce + 1] and
         f.read('migration', 'custodyEpoch(uint256)', f.bucket) == [epoch] and
         all(f.read('position_manager', 'getPositionLiquidity(uint256)', leg) == [0] for leg in (main, residual)),
         'Both physical positions close into the same attributed parked bucket without changing shares')
    save(f.output / 'SOURCE_PARKED.json', {'bucket': f.bucket, 'pre_group': p, 'parked_group': parked, 'raw_close_minima': minima,
         'shares': shares, 'execution_portfolio_fingerprint': hex(portfolio), 'actual_receipt': row['receipt']['transactionHash'],
         'estimate': row['estimated_gas'], 'padded': row['padded_gas'], 'gas_used': int(row['receipt']['gasUsed'], 16)})


def wait_for_steps(f):
    # Parent supplies reviewed SHA binding in the private rehearsal root.
    marker = HERE / f'{f.output.name}-STEPS_READY.json'
    until = time.monotonic() + 600
    while not marker.is_file() and time.monotonic() < until:
        time.sleep(2)
    identities = json.loads(marker.read_bytes())
    need(set(identities) == {'handoff_steps.py', 'handoff_rights.py'}, 'Both reviewed executable files must be bound')
    for path, digest in identities.items():
        need(sha(HERE / path) == digest, 'Reviewed phase source changed')
    return load(HERE / 'handoff_steps.py', 'e18_steps'), load(HERE / 'handoff_rights.py', 'e18_rights')


def head_identity(f):
    head = f.head()
    return {key: head[key] for key in ('number', 'hash', 'timestamp', 'stateRoot')}


def archive_parked_point(f):
    f.no_pending()
    head = head_identity(f)
    f.node.guard()
    f.export_state('PARKED_STATE_PRIVATE.json')
    need(head_identity(f) == head, 'Private rollback export occurred on the exact parked block')
    save(f.output / 'PARKED_CONTEXT_PRIVATE.json', {
        'graphs': f.graphs, 'source_runtime_pins': f.runtime_pins, 'block': head,
        'bucket': f.bucket, 'nfts': f.ids, 'sale_end': f.sale_end,
        'deployed_target_proofs_sha256': sha(f.output / 'target/construction/instances.json'),
        'original_local_genesis_sha256': sha(f.node.folder / 'genesis.json'),
        'source_identity_sha256': sha(f.output / 'DRIVER_SOURCES.json'),
        'state_export_sha256': sha(f.output / 'PARKED_STATE_PRIVATE.json'),
        'scope': 'Only this isolated new process; no existing journal or chain adoption',
    })


def run_e18(f):
    bootstrap(f)
    seed_source(f)
    stage('real_source_and_target_ready_for_handoff')
    steps, rights = wait_for_steps(f)
    source, target = f.graphs['source'], f.graphs['target']
    checker = rights.RightsRecorder(f, source, target, f.ids, ZZZ, (N.ZERO, source['royalty_currency']))
    save(f.output / 'HANDOFF_ANNOUNCE.json', steps.announce(f, source, target))
    park_source(f)
    archive_parked_point(f)
    stage('actual_parked_prefix_archived', block=f.head()['number'])
    shared = steps.prepare(f, source, target, checker.checkpoint)
    save(f.output / 'HANDOFF_SHARED.json', shared)
    f.no_pending()
    head = head_identity(f)
    checkpoint = f.node.mutate('evm_snapshot', [])
    need(type(checkpoint) is str and int(checkpoint, 16) > 0, 'Real private disposable snapshot')
    stage('fully_imported_inert_and_unfunded', block=head['number'])
    success = steps.branch(f, source, target, 'commit', shared, checker.checkpoint)
    f.no_pending()
    end = head_identity(f)
    save(f.output / 'HANDOFF_COMMIT.json', {'branch': success, 'head': end})
    need(f.node.mutate('evm_revert', [checkpoint]) is True and head_identity(f) == head, 'Exact same private prefix after branch revert')
    f.node.guard()
    f.no_pending()
    save(f.output / 'BRANCH_ORIGIN.json', {'same_exact_restored_head': head, 'commit_archived_before_revert': end, 'no_outstanding_intent': True})
    abort = steps.branch(f, source, target, 'abort', shared, checker.checkpoint)
    f.no_pending()
    save(f.output / 'HANDOFF_ABORT.json', {'branch': abort, 'head': head_identity(f)})
    f.artifacts.check_sources()
    stage('funded_abort_and_success_complete', calls=len(f.node.records))
    return {'status': 'PASS', 'source_graph_instances': 39, 'target_graph_instances': 39,
            'staged_both_from_same_exact_inert_snapshot': True, 'normal_profile': f.artifacts.profile,
            'explicit_synthetic_outside_market_and_controlled_vrf': True, 'head': head_identity(f),
            'runtime_pin_checks': f.collector.summary(), 'rpc_calls': len(f.node.records), 'public_transactions': 0}


def main():
    name = sys.argv[1] if len(sys.argv) == 2 else 'run-001'
    need(len(name) == 7 and name.startswith('run-') and name[4:].isdigit(), 'Exclusive run directory name')
    f = Fixture(HERE / name)
    try:
        result = run_e18(f)
    except BaseException as exc:
        if f.created:
            save(f.output / 'FAILURE.json', {'error': str(exc), 'type': type(exc).__name__, 'pending': f.node.pending if f.node else None, 'public_transactions': 0})
        raise
    finally:
        if f.node and not (f.node.folder / 'cleanup.json').exists():
            f.__exit__(*sys.exc_info())
    need(f.node and f.node.proc and f.node.proc.poll() is not None, 'Owned child stopped before completed evidence')
    save(f.output / 'RESULT.json', result)
    stage('owned_child_stopped', status='PASS')


if __name__ == '__main__':
    main()
