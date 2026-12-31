"""Paused C/D recovery on synthetic PoPL RC1. Local PID-checked call overrides only."""
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from vault_pair import (ROOT, WORDS, digest, hash_rows, laboratory, need, number,
                        runtime, screen, walk)
from vault_manual import request

MANIFEST = '827a15c00977dcdff18c340463ef45a5789e57fca89e852f39017c88191e1670'
GRAPH = 'fa97b66d160def77bdb517530c30cdf550988f538ab2752956162b4fab0d0286'
PREVIOUS = 'f02a614379a61fa89aaa6ded9e1987fc84af28e20c808c3507edebc040f98d00'
D = 'emergencyRebalance((uint256,bytes32,uint8,int24,int24,bytes32,bool,uint128,uint128,uint128,uint256,bytes32))'
QUANTITY = 'getPositionLiquidity(uint256)'


def identity(s):
    """Match the whole guarded build and bound Vault against the differential probe."""
    release = ROOT/'release/vault-rc1'
    manifest = json.loads(runtime.read(release/'popl.json', MANIFEST))
    graph = json.loads(runtime.read(release/'graph.json', GRAPH))
    pin = manifest['compiler']['output_sha256']
    compiled = ROOT/'cache-popl-release-pub16/vault-rc1/assembled/guarded-v12/compiler-output.json'
    build = json.loads(runtime.read(compiled, pin, 64 << 20))
    old = screen.load(screen.seed.HERE/'graph.json', screen.seed.GRAPH)['instances']
    roles = graph['instances']
    need(pin == graph['guarded_output_sha256'] and len(roles) == 39 and old.keys() == roles.keys()
         and [k for k in old if old[k] != roles[k]] == ['vault'], 'Changed role set')
    role = roles['vault']
    payload = build['contracts'][role['source']][role['contract']]['evm']['deployedBytecode']['object']
    template = bytes.fromhex(payload)
    values = dict(access=number(s.a['access']), canonicalChainId=4663, migrationBudget=number(s.a['budget']))
    need(len(template) == 23810 and runtime.sha(template) == role['template_sha256']
         and runtime.bind(template, role['offsets'], values) == s.new, 'RC1 Vault mismatch')
    bodies = {k: [s.a[k], runtime.sha(bytes.fromhex(
        (s.new if k == 'vault' else s.accounts[s.a[k]]['code'])[2:]))] for k in roles}
    s.results['rc1'] = dict(manifest=MANIFEST, graph=GRAPH, compiler_output=pin,
                            bound_graph=runtime.sha(screen.canonical(bodies)),
                            vault_keccak=digest(bytes.fromhex(s.new[2:])), active=999, minted=1000)


def reviewed_swap(s):
    # This one historical quote supplies the size for all branches. Actual results
    # are checked separately after our own LP has been removed in the D cases.
    route, = [f for f in walk(s.captures['consolidation'][1]['calls'])
              if f.get('from') == s.a['liquidity'] and f.get('to') == s.a['balancing_router']
              and f.get('type') == 'CALL' and f['input'][:10] == '0x06521ed6']
    pool, direction, amount, quoted = WORDS(route['output'])[:4]
    need(pool == s.pool and direction == 1 and amount and quoted, 'Historical sizing')
    return pool, direction, amount, (quoted*99+99)//100


def book(s, before, trace, same, parked):
    fees = s.events(trace, 'vault', 'FeesCollected(uint256,uint256,uint256)')
    need(len(fees) == (2 if same else 0 if parked else 1)
         and all(f[0] == s.bucket for f in fees), 'Harvest domains')
    after = s.snapshot()
    for i, (a, b) in enumerate(zip(before, after, strict=True)):
        units, left = divmod(a[4] + sum(f[1+i] for f in fees), 20)
        release = 0 if same else a[2]+units
        need(b == (a[0]+16*units, a[1]+2*units, a[2]+units-release, a[3]+units,
                   left, a[5]+18*units, a[6]), 'Unexplained fee, reserve or principal movement')
    return dict(harvested=[list(map(str, f[1:])) for f in fees],
                backing_before=hash_rows(before), backing_after=hash_rows(after))


def run_branch(s, name, predecessor, checks, *, same=False, parked=False, swap=True):
    s.state = predecessor
    before = s.snapshot()
    group = s.group_now()
    need(s.one('access','paused()') and group[1] == (0 if parked else s.main)
         and not (same and parked), 'Branch identity')
    previous = s.one('position_manager', QUANTITY, s.main)
    mode = s.one('portfolio_policy','enabled(bytes32)',s.pool)
    epochs = ('custodyEpoch(uint256)', 'parkingNonce(uint256)')
    counters = [s.one('migration', f, s.bucket) for f in epochs]
    custody = s.one('migration', ('consolidation' if same else 'emergency')+'CustodyHash(uint256)', s.bucket)
    swap_args = reviewed_swap(s) if swap else (0, 0, 0, 0)

    def call(*, sender=s.gov, mask=checks, identity=custody, deadline=s.until, review=True, minimum=1):
        inputs = (s.bucket, identity, mask, *s.bounds, *swap_args, minimum, deadline)
        # Synthetic review only. Never reuse this digest in an operator request.
        marker = number(digest(screen.canonical([name, inputs]))) if review else 0
        return s.tx(sender, 'migration', screen.REQUEST if same else D, *inputs, marker, *((1,) if same else ()))

    if checks == 0:
        s.reject_pair(name+' unauthorized', call(sender=s.other), 'Unauthorized')
        s.reject_pair(name+' stale custody', call(identity=custody ^ 1), 'InvalidConfiguration')
        s.reject_pair(name+' missing review', call(review=False), 'InvalidConfiguration')
        s.reject_pair(name+' expired', call(deadline=s.stamp-1), 'Expired')
        s.reject_pair(name+' zero minimum', call(minimum=0), 'InvalidConfiguration')
        s.reject_pair(name+' late floor', call(minimum=2**127-1), 'Slippage', late=True)
    else:
        s.reject_pair(name+' confirmation retained', call(mask=checks | 16), 'InvalidState')

    tx = call()
    _, trace = s.compare(name, tx)
    event = ('ResidualConsolidated(uint256,bool,bytes32,bytes32)' if same else
             'EmergencyRebalanced(uint256,uint8,bytes32,bytes32)')
    args = WORDS('0x'+tx['data'][10:])
    request_hash = number(digest(b''.join(v.to_bytes(32, 'big') for v in
        [4663, number(s.a['migration']), number(s.vault), *args])))
    need(s.events(trace, 'migration', event) == [[s.bucket, request_hash, args[11], 1 if same else checks]],
         'Review event or retained mask')
    # Also use the real RC1 code for the post-operation getter proofs.
    after = s.state
    need(s.full_rights() == s.evidence['before']['holders'], 'Changed shares or NFT rights')
    s.state = s.variant(after)
    settled = book(s, before, trace, same, parked)
    current, = s.inspect(name)
    final = s.group_now()
    need(s.one('access','paused()') and not s.one('access','lpExitStarted()')
         and not any(s.get('migration','emergencyRequest()')) and not s.one('migration','consolidationActive()')
         and all(not s.one('budget', f+'()') for f in ('emergencyActive','emergencyBucket','emergencyChecks'))
         and final[0] == s.pool and final[4] == group[4] and final[7] == s.group[7]
         and s.get('liquidity','ticks(uint256)',current) == s.bounds
         and not s.one('position_manager', QUANTITY, s.residual)
         and not s.one('liquidity','secondaryId(uint256)', s.main), 'Incomplete settlement')
    need([s.one('migration', f, s.bucket) for f in epochs] == [n + int(same) for n in counters]
         and s.one('portfolio_policy','enabled(bytes32)',s.pool) == (0 if same else mode), 'Policy drift')
    if same:
        need(current == s.main and s.one('position_manager', QUANTITY, s.main) > previous
             and final[5:] == group[5:], 'Main not retained')
    else:
        need(current not in (0, s.main, s.residual) and not s.one('position_manager', QUANTITY, s.main)
             and final[6] == s.stamp, 'Full replacement failed')
    swaps = s.events(trace, 'pool_manager','Swap(bytes32,address,int128,int128,uint160,uint128,int24,uint24)')
    need(len(swaps) == int(swap), 'Unexpected swap count')
    if swap:
        need(swaps[0][0] == s.pool and swaps[0][2] == 2**256 - swap_args[2]
             and swaps[0][3] >= swap_args[3], 'Wrong ETH debit or ZZZ credit')
    s.results[name] = dict(**settled, checks=checks, mode_before=mode, mode_after=0 if same else mode,
                           paused=True, parked_before=parked, same_main=same, idle=list(map(str,final[2:4])),
                           amount_in=str(swap_args[2]), minimum_out=str(swap_args[3]),
                           received=str(swaps[0][3] if swap else 0))
    s.state = after
    s.reject_pair(name+' replay', tx, 'InvalidConfiguration')


def exercise(s):
    identity(s)
    s.active, s.series = 999, []
    paused = s.captures['consolidation'][1]['before']
    s.state = paused
    need(s.inspect('before') == (s.main, s.residual), 'Missing initial two-leg position')
    s.bounds = s.get('liquidity','ticks(uint256)',s.main)
    s.results['holder_checks'] = s.evidence['before']['holders']
    run_branch(s, 'C14', paused, 14, same=True)
    run_branch(s, 'D14', paused, 14)
    s.state = paused
    amounts = s.get('liquidity','portfolioAmounts(uint256)',s.main)
    s.step('materialize parked predecessor', request(s,'park',amounts))
    parked = s.state
    proof = screen.load(ROOT/'cache-popl-release-pub16/vault-lab/manual1/result.json',PREVIOUS)
    need(hash_rows(s.snapshot()) == proof['checks']['park']['backing']
         and s.full_rights() == s.results['holder_checks'], 'Wrong parked predecessor')
    s.results['park_reference'] = PREVIOUS
    run_branch(s, 'parked D14', parked, 14, parked=True)
    # Separate governance waiver branches, never an automatic retry or a production default.
    run_branch(s, 'C0', paused, 0, same=True)
    run_branch(s, 'parked D0 no swap', parked, 0, parked=True, swap=False)
    s.results['physical'] = s.series


if __name__ == '__main__':
    with laboratory() as pair:
        exercise(pair)
