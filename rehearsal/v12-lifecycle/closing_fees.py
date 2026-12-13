"""Final harvest after trading into the residual and back. No live RPC or signer."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from session import run, need, number, accounting, screen, hash_rows
from fixture import PLAN
from terminal import close, allocate, distribute


def crosses(s):
    def price():
        return s.get('state_view', 'getSlot0(bytes32)', s.pool)[0]

    def bounds(token):
        pair = s.get('liquidity', 'ticks(uint256)', token)
        return [accounting._sqrt(x if x < 2**23 else x-2**256) for x in pair]

    initial = price()
    lo, hi = bounds(s.residual)
    main_lo, main_hi = bounds(s.main)
    target = (lo+hi)//2
    need(main_lo < initial < main_hi and main_lo < target < main_hi and
         not lo <= initial <= hi, 'Expected one-sided residual and active main')
    plan = screen.load(Path('cache-q03-fullgraph-20261203/RECONSTRUCTION_PLAN_PRIVATE.json'), PLAN)
    source, = [r for r in plan['actions'] if r['number'] == 1367]
    sender = source['row']['submitted']['from']
    for end in (target, initial):
        native = end < price()
        limit = (8000 if native else 12_000_000)*10**18
        if not native:
            s.step('lab trader approval', s.tx(sender,'zzz','approve(address,uint256)',
                   number(s.a['external_actor']),limit))
        tx = s.tx(sender,'external_actor','moveTo(uint160,uint256)',end,limit)
        tx['value'] = hex(limit if native else 0)
        s.step('trade into residual' if end == target else 'trade back', tx)
        need(price() == end, 'Unexpected market endpoint')


def allocation(s, key):
    return s.get('rewards', 'allocationTree(uint256)', key)


def final(s):
    keys = [s.bucket, 0]
    prior = [allocation(s, key) for key in keys]
    dust = [s.one('fees','dust(uint256,address)',s.bucket,x) for x in s.legs]
    crosses(s)
    need(prior == [allocation(s,key) for key in keys], 'Trading alone credited rewards')
    total, amounts = close(s)
    fees = list(map(int, s.results['close']['final_fees']))
    need(len(fees) == 2 and min(fees) > 0, 'Expected both fee assets')
    split = [divmod(f+d,20) for f,d in zip(fees,dust,strict=True)]
    individual = [16*n+tail for n,tail in split]
    collective = [2*n for n,_ in split]
    for key, old, expected in zip(keys, prior, [individual, collective], strict=True):
        after = allocation(s, key)
        need(old[0] == after[0] > 0 and
             [x-y for x,y in zip(after[1:],old[1:],strict=True)] == expected,
             'Final reward split')
    s.results['last_receipt'] = dict(prior_dust=dust, indivisible_to_incumbents=[t for _,t in split],
        individual_raw=list(map(str,individual)), collective_raw=list(map(str,collective)),
        each_compound_and_burn_raw=[str(n) for n,_ in split])
    rows = allocate(s,total,amounts)
    recipient_id = distribute(s,rows,amounts)
    proof = []
    for asset in s.legs:
        funded = s.one('rewards','liabilities(address)',asset)
        components = s.get('rewards','claimableComponents(uint256,address)',recipient_id,asset)
        need(min(components)>0, 'Both fee components required')
        start = s.cash(s.other,asset)
        paid,_ = s.step('transferred NFT original-currency LP claim',
                        s.tx(s.other,'rewards','claim(uint256,address)',recipient_id,asset),claim=True)
        need(paid == [sum(components)] and s.cash(s.other,asset) == start+paid[0] and
             s.one('rewards','liabilities(address)',asset) == funded-paid[0] == s.cash('rewards',asset)
             and not s.one('rewards','claimable(uint256,address)',recipient_id,asset)
             and s.cash('migration',asset) == 0, 'Post-exit owner payout')
        proof.append(components)
    s.results['lp_owner_claims_sha256'] = hash_rows(proof)


if __name__ == '__main__':
    with run() as scenario:
        final(scenario)
