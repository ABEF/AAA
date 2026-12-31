"""Reconcile P10 holder exposure from pinned local captures. No RPC, writer or key.

Run from the AAA root with -I -B. Supply the private population, context and
checkpoint files at their original paths. Only aggregate values leave memory.
"""
from collections import Counter
from fractions import Fraction
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT/'rehearsal/v12-guard-graph'),
                str(ROOT/'rehearsal/v12-market-risk')]
import rights
from economics import add, sub, raw, principal, equity, marks, show, usd, need, TURNS, PIN
from zzz_ops.exact_lp import Tree, Q

COST = 'evidence/popl-integrity-20261230/MARKET_COST.json'
COST_PIN = 'b40173589dfcc8ed7b3c245669168dafc90e90ee35b4891d3a4c627c167b7a9b'
CONTEXT = '5ebcb098407e6a13f7738a843aa8badf21cf3952011ccb40e30fa5905debe6b0'
INITIAL = '54c191dc558962327ac8eedb418a4a948b822782ac4c4acfbbd0072f5ff827a8'
ZERO = (0, 0)
key = lru_cache(maxsize=40000)(rights._key)
get = rights._get


def pinned(path, digest):
    path = ROOT/path
    need(path.resolve(strict=True) == path and path.stat().st_size <= 16*1024**2, 'Input path or size')
    blob = path.read_bytes()
    need(sha256(blob).hexdigest() == digest, 'Capture changed')
    return json.loads(blob)


def merge(base, snap):
    accounts = dict(base)
    for addr, changes in snap['overlay'].items():
        need(addr in base and changes.keys() <= {'stateDiff', 'balance', 'nonce'}, 'Different graph')
        accounts[addr] = dict(base[addr], storage=dict(base[addr]['storage'], **changes.get('stateDiff', {})))
    return accounts


def value(slots, base, n):
    return get(slots, key(n,base))


def decode(slots, base):
    """Fixed accounting7 layout. Independent of event-ledger reconstruction."""
    tree = Tree()
    tree.weights = {n:value(slots,base,n) for n in range(1,2048)}
    for book in (0,1):
        offset = base + 1 + 3*book
        tree.outstanding[book] = get(slots,offset+2)
        for node in range(1,2048):
            amount = value(slots,offset,node)
            if amount:
                tree.pending[book][node] = amount
            if node < 1024:
                ptr = key(node,offset+1)
                low, high = divmod(get(slots,ptr),Q)
                wide = get(slots,ptr+1)
                if low == Q-1:
                    need(wide >= Q-1,'Bad wide remainder')
                    low = wide
                else:
                    need(wide == 0,'Unexpected wide remainder')
                if low or high:
                    tree.carry[book][node] = (high,low)
    return tree


def awards(tree, book):
    """Push each node once with one rational quotient, compare each backend path."""
    pending = tree.pending[book]
    need(sum(pending.values()) == tree.outstanding[book], 'Unfunded book')
    path = [0]*2048
    for node in range(1,2048):
        path[node] += pending.get(node,0)
        if node < 1024:
            w = tree.weights[node]
            left = tree.weights[2*node]
            high,low = tree.carry[book].get(node,(0,0))
            need(w == left + tree.weights[2*node+1], 'Weight sum')
            if w:
                need(low < w, 'Invalid phase')
                amount = (path[node]*left*Q + high*w + low)//(w*Q)
                need(0 <= amount <= path[node], 'Split exceeded funds')
                path[2*node] = amount
                path[2*node+1] = path[node]-amount
            else:
                need(path[node] == 0, 'Unowned amount')
    actual = path[1024:2024]
    need(actual == [tree.claimable(book,i) for i in range(1,1001)], 'Backend entitlement mismatch')
    need(sum(actual) == tree.outstanding[book] and not any(path[2024:]), 'Unassigned units')
    return actual


def endpoint(ctx, accounts, snap, market):
    c = ctx['contracts']
    slots = lambda role: accounts[c[role]]['storage']
    vault, rewards = slots('vault'), slots('rewards')
    bucket = get(vault,key(9))
    position = snap['positions'][-1]
    need(position['ids'] == market['ids'] and position['raw'] == [market['main'],market['residual']],
         'Physical position mismatch')
    qty = [value(vault,4,nft) for nft in ctx['ids']]
    need(sum(qty)==int(market['share_total'])==int(snap['rights']['shares']), 'Share denominator')
    # The fixture has 999 successive incumbent mints and the final mint belongs to the entrant.
    # Check every owner, share and both weights separately via rights.check before this step.
    shares = (sum(qty[:-1]),qty[-1])
    need(all(shares) and len(qty)==1000, 'Empty cohort')
    trees = [decode(rewards,key(bucket,5)),decode(rewards,6)]
    for i,token in enumerate((0,int(c['zzz'],16))):
        need(get(rewards,3,token)==raw(market,'liability')[i] and not get(rewards,15,token)
             and not get(rewards,4,token), 'Liability, direct or orphan balance')
        for nft in ctx['ids']:
            need(not value(rewards,key(nft,13),token) and not value(rewards,key(nft,14),token),
                 'Unmodelled direct balances')
    need(tuple(trees[0].outstanding)==raw(market,'individual') and
         tuple(trees[1].outstanding)==raw(market,'collective'), 'LP totals')
    result = []
    principal_value = principal(market)
    by_nft = [[awards(tree,b) for b in (0,1)] for tree in trees]
    for part,selection in zip(shares,[slice(None,-1),slice(-1,None)],strict=True):
        personal, shared = [tuple(sum(asset[selection]) for asset in ledger) for ledger in by_nft]
        # Retain exact rational NAV. No pretend exit, LP sale, or owner rounding rule.
        marked = tuple(Fraction(v*part,sum(shares)) for v in principal_value)
        result.append(dict(shares=part,principal=marked,individual=personal,collective=shared,
                           total=add(marked,personal,shared)))
    need(add(*(r['total'] for r in result))==equity(market), 'Principal plus funded rewards')
    return result


def reconcile(turns, paid, snapshots, ctx, base):
    cycles = turns['cycles']
    points = [cycles[0]['move_before']] + [c['after'] for c in cycles]
    book = []
    for snap in snapshots:
        accounts = merge(base,snap)
        need(rights.check(accounts,ctx,1000)==snap['rights'], 'Owner and share proof')
        book.append(accounts)
    need(snapshots[-1]['rights']==turns['rights'] and turns['trader_is_keeper'] and
         turns['keeper_is_governance'] and not turns['entrant_is_trader'], 'Original trader identity')
    need(len({s['rights']['incumbent_sha256'] for s in snapshots}) == 1, 'Incumbent rights changed')
    endpoints = [endpoint(ctx,a,s,m) for a,s,m in zip(book,snapshots,points,strict=True)]
    return attribute(cycles,paid,endpoints)


def attribute(cycles, paid, endpoints):
    initial = marks(cycles[0]['move_before'])
    mark = lambda x: show(usd(x,initial))
    totals = paid['totals']
    supplied = trade = ZERO
    fees = Counter()
    daily = []
    for i,(cycle,row) in enumerate(zip(cycles,paid['periods'],strict=True)):
        need(cycle['day']==row['day'], 'Different periods')
        movement = sub(raw(cycle['move_after'],'trader'),raw(cycle['move_before'],'trader'))
        mid = cycle['intervening']
        entry = sub(raw(mid['before'],'entrant'),raw(mid['after'],'entrant'))
        need(min(entry)>=0, 'Contribution sign')
        supplied = add(supplied,entry)
        trade = add(trade,movement)
        fees.update(row['gas_wei'])
        trader,other = [sub(n['total'],p['total']) for p,n in zip(endpoints[i],endpoints[i+1],strict=True)]
        need(mark(sub(add(trader,other),entry))==row['holder_change_usd'], 'Daily holder change')
        amount = sub(add(trader,movement),(row['gas_wei']['trader'],0))
        daily.append(dict(day=row['day'],trader_holder_change_usd=mark(trader),
                          trader_wallet_plus_holder_usd=mark(amount),
                          entrant_holder_change_ex_inputs_usd=mark(sub(other,entry))))
    need(trade==raw(totals['trader'],'raw') and supplied==raw(totals['deposits'],'raw') and
         fees==paid['gas_wei'], 'Deposit, trading or gas scope')
    trader,entrant = [{k:sub(n[k],p[k]) for k in ('principal','individual','collective','total')}
                       for p,n in zip(endpoints[0],endpoints[-1],strict=True)]
    entrant_net = sub(entrant['total'],supplied)
    need(add(trader['total'],entrant_net)==raw(totals['holder_net'],'raw'), 'Combined ledger')
    wallet = sub(trade,(fees['trader'],0))
    economic = add(wallet,(paid['synthetic_feed_wei'],0))
    need(wallet==raw(totals['trader_wallet_net'],'raw') and
         economic==raw(totals['trader_net'],'raw'), 'Feed separation')
    def balance(x):
        return dict(raw=[str(v) for v in x],usd=mark(x))
    return dict(periods=daily,holder_999={k:balance(v) for k,v in trader.items()},
                entrant_1={k:balance(v) for k,v in entrant.items()},
                entrant_after_deposits=balance(entrant_net),
                entrant_after_deposits_and_gas=balance(sub(entrant_net,(fees['entrant'],0))),
                trading_after_trading_gas=balance(economic),
                trader_plus_holder_after_trading_gas=balance(add(economic,trader['total'])),
                trader_plus_holder_including_feed_gas=balance(add(wallet,trader['total'])),
                keeper_gas_wei=str(fees['keeper']),synthetic_feed_wei=str(paid['synthetic_feed_wei']),
                share_changes=[dict(trader=str(x['shares']),entrant=str(y['shares'])) for x,y in endpoints])


def build():
    source = pinned(COST,COST_PIN)
    turns = pinned(TURNS,PIN)
    paid = source['measured']
    need(source['source_sha256'][str(TURNS.relative_to(ROOT).as_posix())]==PIN
         and turns['initial_checkpoint']==source['input_sha256']['checkpoint'], 'Unpaired captures')
    base = pinned('cache-guard-graph-population-004/private-accounts.json',INITIAL)
    ctx = pinned('cache-q03-fullgraph-20261203/population-002/CONTINUATION_CONTEXT.json',CONTEXT)
    snaps = [pinned('cache-serial-cohorts-2/private-reopened.json',turns['initial_checkpoint'])]
    for i in range(1,5):
        snaps.append(pinned(f'cache-serial-turnover-1/private-after{i}.json',turns['snapshots'][f'after{i}']))
    receipts = pinned('cache-popl-ingress-1230-01/group11-cost/run6/receipts.json',source['capture_sha256']['receipts'])
    gas = Counter()
    by_job = Counter()
    for r in receipts['period']:
        gas[r['role']] += r['gas']*paid['gas_price_wei']
        by_job[r['action']] += r['gas']
    need(gas==paid['gas_wei'] and by_job==paid['gas_by_job'] and len(receipts['period'])==paid['operations']==127
         and paid['synthetic_feed_wei']==by_job['simulated round']*paid['gas_price_wei'], 'Gas receipts')
    results = reconcile(turns,paid,snaps,ctx,base)
    scripts = [Path(__file__), ROOT/'zzz_ops/exact_lp.py',ROOT/'zzz_ops/abi.py',
               ROOT/'rehearsal/v12-guard-graph/rights.py',ROOT/'rehearsal/v12-market-risk/economics.py']
    return dict(package='P10',production_approved=False,source_sha256={
        x.relative_to(ROOT).as_posix():sha256(x.read_bytes()).hexdigest() for x in scripts},
        turnover_sha256=PIN,market_cost_sha256=COST_PIN,context_sha256=CONTEXT,initial_accounts_sha256=INITIAL,
        receipts_sha256=source['capture_sha256']['receipts'],opening_snapshot_sha256=turns['initial_checkpoint'],
        endpoints_sha256=[turns['snapshots'][f'after{i}'] for i in range(1,5)],
        methods=['Original guarded V12 one-bucket snapshots at opening and four daily closes. Ownership and shares for all 1,000 NFTs across two owners and both allocation trees checked per endpoint.',
                 '20,000 per-NFT personal or collective book results compared to independent integer quotients. Raw principal marks are rational ETH wei and ZZZ base units. USD values use opening marks.',
                 'Gas overlay uses 127 synthetic paid operations already matched at 24 aggregate cuts. No resubmission. Setup and separate keeper costs excluded from trader totals.'],
        limits=['This is an offline attribution of earlier snapshots with separate gas debits, not a new per-leaf measurement on the fee-paying chain.',
                'Includes marked principal, attributed idle and compound plus funded LP rights. No redemption, unfunded fees, unallocated dust, burn reserve, NFT market value or royalties included.',
                'No proof of causation, profitability, live depth, provider costs, execution ordering or independent market prices.'],
        initial_marks_usd18=paid['initial_marks_usd18'],results=results)


if __name__ == '__main__':
    print(json.dumps(build(),sort_keys=True,indent=2))
