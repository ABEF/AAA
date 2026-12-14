"""Cross-check the snapshot exclusions, no-trade placements and two small fills."""
from collections import Counter
from check_paths import (FILES, PPM, ROOT, Q, UNIT, capacity, ceil, check, leg, mark,
                         near, pair, read, root)
from sizing import geometry
from survey import BLOCK, OBSERVER, load
from capacity_review import closed_form

VENUES = ROOT/'evidence/v12-venues-20261214'


def settle(c, venue, ref):
    """The already verified constant-L interval lies inside one bitmap word."""
    prices = [UNIT, UNIT*Q**2//ref**2]
    nav = lambda p: (p[0]*UNIT+p[1]*prices[1])//UNIT
    f = c['fill']
    paid = c['inventory'].copy()
    total = nav(paid)
    i = int(not c['eth_in'])
    k, x, rate = venue['liquidity'], venue['sqrt_x96'], 11008
    check((venue['fee'], venue['protocol_fee'], venue['spacing']) == (10018, 4097000, 200),
          'unexpected fee or spacing')
    check(1 <= len(c['quotes']) <= 8 and near(x, ref), 'quote budget or initial mark')
    for count, q in enumerate(c['quotes']):
        n = q['input_raw']
        check(n == ceil(c['seed']*(10000+(0,1,5,10,25,50,100,150)[count]), 10000)
              and 0 < n <= paid[i] and n*prices[i]*20 <= total*UNIT, 'ladder or gross limit')
        net = n*(PPM-rate)//PPM
        stop = x+net*Q//k if i else ceil(x*k*Q, k*Q+x*net)
        tick = q['venue_after_tick']
        output = k*Q*(stop-x)//(x*stop) if i else k*(x-stop)//Q
        quoted = lambda v: v*prices[i]//UNIT*UNIT//prices[1-i]
        floor = max(quoted(n)*98//100, ceil(quoted(net)*99, 100))
        check(root(tick) <= stop < root(tick+1) and 102400 < tick < 153399
              and stop == q['venue_after_x96'] and near(stop, ref)
              and output == q['output_raw'] and output >= floor == q['floor'] > 0, 'venue math')
        after = paid.copy()
        after[i] -= n
        after[1-i] += output
        main = [*c['ticks'], capacity(c['ticks'], ref, after)]
        mv = nav(leg(main, ref))
        passed = mv*10000 >= nav(after)*6001
        check(passed == (q['reason'] is None) == (count == len(c['quotes'])-1), 'first fill')
    residual = f['residual']
    idle = f['idle']
    rv = nav(leg(residual, ref))
    iv = nav(idle)
    check(f['main'] == main and mv == f['main_wei'] and rv == f['residual_wei']
          and min(idle) >= 0 and iv == f['idle_wei']
          and pair(leg(main, ref, True), leg(residual, ref, True), idle) == after, 'backing')
    check(nav(after)*100 >= total*98 and (mv+rv+iv)*100 >= total*97
          and mv*100 >= (mv+rv+iv)*60 and rv*100 <= (mv+rv+iv)*40
          and iv*100 <= (mv+rv+iv)*5, 'portfolio')


def review():
    results = read(FILES/'NEAR.json')
    legs = read(FILES/'LEGS.json')
    snap = read(FILES/'SNAPSHOT.json')
    pools = load(VENUES/'POOLS.json')
    check(results['block_hash'] == snap['anchor'] == pools['hash'] == BLOCK, 'anchor')
    book, = [v for v in pools['pools'] if v['id'] == results['venue']]
    p, = [v['sqrt_x96'] for v in pools['pools'] if v['id'] == OBSERVER]
    free = closed_form(p, book, load(VENUES/'BOOKS.json'))
    check(p == legs['reference_x96'] == snap['p'] and list(free) == legs['free_output'], 'depth')
    mark_zzz = UNIT*Q**2//p**2
    nav = lambda q: q[0]+q[1]*mark_zzz//UNIT
    outcomes = Counter()
    seen = set()
    for c in legs['results']:
        size = c['budget_eth']
        old, = [v for v in snap['results'] if v['budget_eth'] == size and v['scenario'] == c['scenario']]
        funds = c['inventory']
        check(old['old_main'][:2] == c['old_main'][:2] and
              funds == pair(leg(c['old_main'], p), leg(c['old_residual'], p)) and
              0 <= size*UNIT-mark(funds, p) <= 100, 'old portfolio')
        for s in c['outcomes']:
            w, g = s['width_bps'], s['gap']
            seen.add((size, c['scenario'], c['old_residual_eth'], w, g))
            ticks, _, _, _ = geometry(funds, p, p, w, g)
            a, b = map(root, ticks)
            free_eth, free_zzz = pair(funds, free)
            # Continuous capital including both free outputs, before any v4 rounding.
            l = min(free_eth*p*b//(Q*(b-p)), free_zzz*Q//(p-a))
            check(s['optimistic_upper_wei']*p*p*b >= l*Q*((b-p)*p+(p-a)*b), 'value bound')
            if s['excluded_by_depth']:
                check(s['optimistic_upper_wei'] < s['main_required_wei'] <= nav(funds)*582//1000,
                      'upper bound')
                outcomes['depth_excluded'] += 1
            elif not s['flat_input_wei']:
                principal = leg([*ticks, capacity(ticks, p, funds)], p)
                check(nav(principal)*10000//nav(funds) == s['natural_bps'] >= 6000, 'zero coverage')
                outcomes['no_swap'] += 1
            else:
                x, = [x for x in results['cases'] if x['inventory'] == funds and
                      x['width_bps'] == w and x['gap'] == g]
                check(list(ticks) == x['ticks'], 'wrong quote range')
                check(0 < len(x['quotes']) <= 8 and x['standard_last_diagnostic'], 'bounded search')
                if x['fill']:
                    settle(x, book, p)
                outcomes['near_fill' if x['fill'] else 'unresolved'] += 1
    check(len(seen) == 216 and outcomes == results['outcomes'] ==
          dict(depth_excluded=193, no_swap=15, near_fill=2, unresolved=6), 'scope')
    print('216 snapshot classifications and both bounded fills checked.')


if __name__ == '__main__':
    review()
