"""Same inventory, different replacement geometry. No tape or RPC look-ahead."""
from collections import Counter
from hashlib import sha256

from sizing import UNIT, BPS, SMALL, ROOT, geometry, need, plan
from paths import evidence, SHAPES
from floor_bound import floor_bound
from demand import Market, matched, historical, _Deep, _spot_ok
from survey import BLOCK, END, FOLDER, OBSERVER, load
from assess import header, rebuild


def saved(name):
    key = FOLDER/name
    index = load(FOLDER/'INDEX.json')
    need(index['anchor'] == BLOCK and sha256(key.read_bytes()).hexdigest() ==
         index['source_and_receipt_sha256'][key.relative_to(ROOT).as_posix()], 'venue evidence')
    return load(key)


def historical_floors():
    # Keep these one-step bounds separate from each strategy's evolving positions.
    rows = historical()
    outputs = []
    for size in (1, 5, 40):
        group = [c for c in rows if c['budget_eth'] == size]
        outside = sum(c['tick'] >= c['old_main'][1] for c in group)
        need(len(group) == 154 and all(c['tick'] >= c['old_main'][0] for c in group),
             'control inventory')
        for width in (2500, 5000):
            lower = [floor_bound(c, width) for c in group]
            values = [geometry(c['inventory'], c['spot_x96'], c['reference_x96'], width, 0)
                      for c in group]
            bps = [n*10000//v[2] for n, v in zip(lower, values, strict=True)]
            outputs.append(dict(opening_eth=size, width_bps=width, points=len(group),
                                old_main_out=outside, lower_bound_wei=[min(lower), max(lower)],
                                lower_bound_bps=[min(bps), max(bps)],
                                above_cap=sum(x > SMALL for x in bps)))
    return outputs


def snapshot():
    pools, keys = header(saved('POOLS.json'), saved('BOOKS.json'))
    observer = pools[OBSERVER]
    p, t = observer['sqrt_x96'], observer['tick']
    k, = [k for k in keys if pools[k]['liquidity'] and _spot_ok(pools[k]['sqrt_x96'], p, BPS)]
    venue = rebuild(pools[k], saved('BOOKS.json'))
    prior = saved('RESULTS.json')['synthetic']
    need((prior['spot_x96'], prior['tick']) == (p, t), 'wrong comparison price')
    target = Market()
    target.sqrt_x96, target.tick = p, t
    flat = _Deep(p, venue.lp_fee, venue.protocol_fee)
    results = []
    outcomes = Counter()
    for c in matched(p, t):
        pair = c['inventory']
        group, = [x for x in prior['cases'] if x['budget_eth'] == c['budget_eth']]
        old, = [x for x in group['cases'] if x['scenario'] == c['scenario']]
        need(tuple(old['inventory']) == pair, 'different inventory')
        cases = []
        for width, gap in SHAPES:
            zero = plan(pair, target, p, width, gap, 0)
            field = dict(width_bps=width, gap=gap, no_swap=zero)
            if not gap:
                field['external_minimum_wei'] = floor_bound(c, width)
            if not zero['reason']:
                outcomes['zero'] += 1
            else:
                # The first centered ideal trade is already captured. Reuse it.
                if (width, gap) == (2500, 0):
                    swap = old['zero_impact_order']
                else:
                    ideal = plan(pair, target, p, width, gap, 10000, alternate=flat)
                    need(not ideal['reason'] and ideal['swap'], 'unavailable ideal model')
                    swap = ideal['swap']
                raw = swap['amount_in']
                mark = raw if swap['zero_for_one'] else (raw << 192)//p**2
                need(mark >= field.get('external_minimum_wei', 0), 'unsafe lower bound')
                field.update(flat_input_raw=raw, flat_input_wei=mark,
                             flat_eth_in=swap['zero_for_one'])
                if field.get('external_minimum_wei', 0)*10000 > c['budget_eth']*UNIT*SMALL:
                    # An optimistic bound already excludes a fill inside the extra cap.
                    field['observed'] = dict(reason='insufficient budget even at optimistic bound')
                else:
                    field['observed'] = plan(pair, target, p, width, gap, SMALL, alternate=venue)
                outcomes['refused' if field['observed']['reason'] else 'small'] += 1
            cases.append(field)
        results.append(dict(budget_eth=c['budget_eth'], scenario=c['scenario'],
                            inventory=pair, old_main=c['old_main'], distance_bps=c['distance_bps'],
                            cases=cases))
    return dict(block=END, anchor=BLOCK, observer=OBSERVER, p=p, tick=t, venue=k, outcomes=outcomes,
                synthetic_target=True, authorized=False, gas_verified=False, results=results,
                historical_external_lower_bounds=historical_floors())


if __name__ == '__main__':
    data = snapshot()
    evidence('SNAPSHOT.json', data)
    print('Independent adjustments', dict(data['outcomes']))
