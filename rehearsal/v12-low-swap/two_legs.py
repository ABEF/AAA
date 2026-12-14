"""What if the old main ALSO has an ETH-only or ZZZ-only residual at inception?"""
from sizing import (UNIT, SMALL, STEP, Q, _residual_bounds, _position, amounts,
                    add, need, plan, sqrt)
from paths import evidence, OUT
from demand import Market, matched, value, _Deep
from snapshot import saved
from survey import load
from capacity_review import closed_form, ceildiv


def prior(c, eth):
    """Scale both old legs together to the same current ETH value as the main-only case."""
    center, spot = c['old_center_x96'], c['spot_x96']
    main = c['old_main']
    side = _residual_bounds(center, *main[:2], eth, STEP)
    target = value(amounts(main, center), center)*3999//6001
    balance = (target, 0) if eth else (0, target*center**2//Q**2)
    residual = _position(balance, center, side)
    budget = c['budget_eth']*UNIT

    def scaled(n):
        positions = [(*leg[:2], leg[2]*n//UNIT) for leg in (main, residual)]
        return positions, add(*(amounts(leg, spot) for leg in positions))

    lo, hi = 0, UNIT+1
    while lo+1 < hi:
        mid = (lo+hi)//2
        if value(scaled(mid)[1], spot) <= budget:
            lo = mid
        else:
            hi = mid
    (a, b), pair = scaled(lo)
    need(0 <= budget-value(pair, spot) <= 100 and max(a[2], b[2]) <= Market().max_per_tick,
         'joint position scale')
    v, w = [value(amounts(leg, center), center) for leg in (a, b)]
    need(6000*(v+w) <= v*10000 < 6002*(v+w) and min(v, w) > 0, 'old portfolio weights')
    return a, b, pair


def generous_main(pair, ticks, p, extra):
    """Keep both inputs and give BOTH free maximum outputs. Ignore all fees."""
    a, b = map(sqrt, ticks)
    eth, zzz = add(pair, extra)
    liquidity = min(eth*p*b//(Q*(b-p)), zzz*Q//(p-a))
    # Bound even the continuous amounts from above. Allow one extra wei
    # for the contract's split-vs-combined valuation rounding.
    main = ceildiv(liquidity*Q*(b-p), p*b)+ceildiv(liquidity*(p-a)*Q, p*p)
    before = pair[0]+pair[1]*(UNIT*Q**2//p**2)//UNIT
    return main, (before*97//100-1)*60//100


def compare():
    snap = load(OUT/'SNAPSHOT.json')
    p, t = snap['p'], snap['tick']
    model, = [v for v in saved('POOLS.json')['pools'] if v['id'] == snap['venue']]
    extra = closed_form(p, model, saved('BOOKS.json'))
    flat = _Deep(p, model['fee'], model['protocol_fee'])
    target = Market()
    target.sqrt_x96, target.tick = p, t
    results = []
    for c, existing in zip(matched(p, t), snap['results'], strict=True):
        need(list(c['inventory']) == existing['inventory'], 'different market')
        for eth in (None, True, False):
            a, b, pair = ((c['old_main'], None, c['inventory']) if eth is None else prior(c, eth))
            outcomes = []
            for shape in existing['cases']:
                width, gap = shape['width_bps'], shape['gap']
                if b is None:
                    r = shape['no_swap']
                    mark = shape.get('flat_input_wei', 0)
                else:
                    r = plan(pair, target, p, width, gap, 10000, alternate=flat)
                    need(not r['reason'], 'missing flat-book comparator')
                    swap = r['swap']
                    mark = 0 if not swap else value((swap['amount_in'], 0) if swap['zero_for_one']
                                                     else (0, swap['amount_in']), p)
                ceiling, required = generous_main(pair, r['ticks'], p, extra)
                outcomes.append(dict(width_bps=width, gap=gap, flat_input_wei=mark,
                                     natural_bps=r['natural_main_wei']*10000//r['before_wei'],
                                     optimistic_upper_wei=ceiling, main_required_wei=required,
                                     excluded_by_depth=ceiling < required))
            results.append(dict(budget_eth=c['budget_eth'], scenario=c['scenario'],
                                old_residual_eth=eth, old_main=a, old_residual=b, inventory=pair,
                                outcomes=outcomes))
    return dict(reference_x96=p, venue=model['id'], free_output=extra, authorized=False,
                gas_verified=False, results=results)


if __name__ == '__main__':
    data = compare()
    evidence('LEGS.json', data)
    print('Compared', len(data['results']), 'matched portfolios with one or two old legs')
