"""Spend the same eight independent quotes near the fee-adjusted seed.

A separate research arm. No fallback to a second search after eight attempts.
For one external pool and the eight unresolved captured geometries only.
"""
from collections import Counter

from sizing import UNIT, BPS, SMALL, MAX_DELTA, fit, geometry, need, plan, threshold_side
from paths import OUT, evidence
from portfolio import _div, _evaluate, _marked, _minimum, _spot_ok
from demand import Market
from survey import BLOCK, load
from assess import rebuild
from snapshot import saved

# Extra bps of the initial order, never of total capital. A small lift can
# avoid rounding just below the main threshold. First passing exact fill wins.
LADDER = (0, 1, 5, 10, 25, 50, 100, 150)


def explore(pair, market, venue, width, gap):
    p = market.sqrt_x96
    ticks, prices, total, used = geometry(pair, p, p, width, gap)
    need(used*10000 < total*6000 and _spot_ok(venue.sqrt_x96, p, BPS)
         and not threshold_side(p, *ticks, p), 'not a swap comparison')
    _, _, eth, units = _evaluate(pair, ticks, p, prices)
    j = int(eth)
    fee = venue.fee(eth)
    fraction = (units[j]*UNIT//sum(units))*6001//10000
    missing = _div(total*fraction, UNIT, True)-_marked(pair, prices)[j]
    amount = _div(missing*UNIT, UNIT-(UNIT-fraction)*fee//10**6, True)
    seed = _div(amount*UNIT, prices[1-j], True)
    need(0 < seed <= min(MAX_DELTA, pair[1-j]), 'seed bounds')
    result = dict(eth_in=eth, ticks=ticks, inventory=pair, seed=seed, quotes=[], fill=None)
    for extra in LADDER:
        n = _div(seed*(10000+extra), 10000, True)
        if (n > min(MAX_DELTA, pair[1-j]) or
                n*prices[1-j]*10000 > sum(a*b for a, b in zip(pair, prices))*SMALL):
            break
        floor = _minimum(n, fee, prices, eth, BPS)
        row = dict(input_raw=n, extra_bps=extra, floor=floor)
        result['quotes'].append(row)
        try:
            q = venue.quote(eth, n)
        except ValueError as exc:
            row.update(reason=str(exc))
            continue
        out = q['amount_out']
        need(q['fee_ppm'] == fee and q['amount_in'] == n and 0 < out <= MAX_DELTA, 'partial quote')
        row.update(output_raw=out, venue_after_x96=q['sqrt_x96'], venue_after_tick=q['tick'])
        if not floor or out < floor or not _spot_ok(q['sqrt_x96'], p, BPS):
            row.update(reason='execution guards')
            continue
        paid = (pair[0]-n, pair[1]+out) if eth else (pair[0]+out, pair[1]-n)
        marked, main, _, _ = _evaluate(paid, ticks, p, prices)
        if main*10000 < marked*6001:
            row.update(reason='sizing floor')
            continue
        # Both LP legs use the fixed target. The swap moved only the other pool.
        try:
            result['fill'] = fit(paid, p, market.tick, ticks, prices, total, market)
        except ValueError as exc:
            row.update(reason=str(exc))
            continue
        row.update(reason=None, gross_wei=n*prices[1-j]//UNIT)
        break
    need(len(result['quotes']) <= 8, 'quote limit')
    return result


def compare():
    snap = load(OUT/'SNAPSHOT.json')
    legs = load(OUT/'LEGS.json')
    need(snap['anchor'] == BLOCK and snap['venue'] == legs['venue'] and
         snap['p'] == legs['reference_x96'], 'scope mismatch')
    key, = [v for v in saved('POOLS.json')['pools'] if v['id'] == snap['venue']]
    venue = rebuild(key, saved('BOOKS.json'))
    target = Market()
    target.sqrt_x96, target.tick = snap['p'], snap['tick']
    out = []
    summary = Counter()
    for c in legs['results']:
        for x in c['outcomes']:
            if x['excluded_by_depth']:
                need(x['flat_input_wei'] and x['optimistic_upper_wei'] < x['main_required_wei'],
                     'invalid exclusion')
                summary['depth_excluded'] += 1
            elif not x['flat_input_wei']:
                need(x['natural_bps'] >= 6000, 'unfunded no-swap')
                summary['no_swap'] += 1
            else:
                width, gap = x['width_bps'], x['gap']
                pair = tuple(c['inventory'])
                if c['old_residual_eth'] is None:
                    original, = [v for v in snap['results'] if v['inventory'] == list(pair)]
                    prev, = [v for v in original['cases'] if (v['width_bps'], v['gap']) == (width, gap)]
                    prior = prev['observed']
                else:
                    prior = plan(pair, target, snap['p'], width, gap, SMALL, alternate=venue)
                need(prior['reason'], 'baseline changed')
                study = explore(pair, target, venue, width, gap)
                summary['near_fill' if study['fill'] else 'unresolved'] += 1
                out.append(dict(budget_eth=c['budget_eth'], scenario=c['scenario'],
                                old_residual_eth=c['old_residual_eth'], width_bps=width, gap=gap,
                                standard_last_diagnostic=prior['reason'], **study))
    need(sum(summary.values()) == 216 and len(out) == 8, 'capture scope')
    return dict(block_hash=BLOCK, venue=snap['venue'], authorized=False, gas_verified=False,
                outcomes=summary, extra_order_bps=LADDER, cases=out)


if __name__ == '__main__':
    data = compare()
    evidence('NEAR.json', data)
    print(dict(data['outcomes']))
