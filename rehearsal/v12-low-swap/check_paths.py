"""Independent offline ledger check for the low-swap hypotheses.

No original solver, strategy simulation, quote provider or live configuration.
Rebuild raw fees along the fixed historical path, value each actual interval,
and check the settled trades against old holdings and real external ranges.
Accepted-event times prove the cooldown and fresh same-side marks at execution.
PATHS contains no per-poll transcript to certify every earlier observation.
"""
from bisect import bisect_right
from collections import Counter
from functools import lru_cache
import gzip
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from zzz_ops.tick_math import sqrt_price_at_tick as sqrt
from floor_bound import _edges

PRIOR = ROOT / 'evidence/v12-history-20261214'
FILES = ROOT / 'evidence/v12-low-swap-20261214'
COMPARISON = '68205f01f9ce8a506b7121167f2115af94dcab14ba19a354e61eaed44b3db3b4'
HISTORY = 'a910d55d195158fd41b47e2dc3761e91a188159b7ef2eb663c1411bb6e2e971a'
START, STOP = 1789689600, 1794105540
Q, UNIT, PPM = 1 << 96, 10**18, 10**6
root = lru_cache(maxsize=16384)(sqrt)


def check(ok, why):
    if not ok:
        raise ValueError(why)


def read(path, pin=None):
    check(path.stat().st_size <= 1024**2, 'oversize evidence')
    if pin:
        check(sha256(path.read_bytes()).hexdigest() == pin, 'archive pin')
    if path.suffix == '.gz':
        with gzip.open(path, 'rb') as f:
            raw = f.read(4*1024**2+1)
        check(len(raw) <= 4*1024**2, 'expansion bound')
    else:
        raw = path.read_bytes()
    return json.loads(raw)


def ceil(n, d):
    return -(-n//d)


def pair(*books):
    return [sum(row[i] for row in books) for i in range(2)]


def mark(book, p):
    return book[0] + book[1]*Q**2//p**2


def leg(position, p, debt=False):
    if not position:
        return [0, 0]
    lo, hi, L = position
    check(lo < hi and lo % 200 == hi % 200 == 0 and 0 < L < 1 << 127, 'invalid position')
    a, b = root(lo), root(hi)
    x = min(b, max(p, a))
    div = ceil if debt else int.__floordiv__
    return [div(L*Q*(b-x), x*b), div(L*(x-a), Q)]


def capacity(ticks, p, funds):
    a, b = map(root, ticks)
    x = max(a, min(p, b))
    available = []
    if x < b:
        available.append(funds[0]*(x*b//Q)//(b-x))
    if x > a:
        available.append(funds[1]*Q//(x-a))
    return min(available)


def side(center, main, p):
    a, b = map(root, main[:2])
    if p <= a or p >= b:
        return 1 if p <= a else 2
    low = lambda z: (center*UNIT//z)**2//UNIT
    high = lambda z: ceil(ceil(center*UNIT, z)**2, UNIT)
    if p < center:
        return int((low(p)-UNIT)*100 >= (high(a)-UNIT)*85)
    return 2 if (UNIT-high(p))*100 >= (UNIT-low(b))*85 else 0


def near(p, ref):
    return abs((p*UNIT//ref)**2//UNIT-UNIT) <= UNIT//50


def depth(book, tick):
    return sum(L for (a, b), L in book.items() if a <= tick < b)


def parts(book, p, end, gross, i, packed, rate, actual=None):
    """Split at external range boundaries. All observed ticks stay inside one
    bitmap word or cross the explicit v4 256-spacing rounding steps below.
    Only exact-input trial trades require an exact last partial-step price.
    """
    down = i == 0
    check((p >= end if down else p <= end) and gross >= 0, 'direction')
    proto = packed & 4095 if down else packed >> 12
    check(rate == 10020 + proto - 10020*proto//PPM, 'effective fee')
    lo, hi = sorted((p, end))
    levels = {(root(a), root(b)): L for (a, b), L in book.items()}
    stops = {x for a, b in levels for x in (a, b) if lo < x < hi}
    stops.update(x for x in WORDS[i] if lo < x < hi)
    steps = []
    left, output, total_fee, tax = gross, 0, 0, 0
    for target in [*sorted(stops, reverse=down), end]:
        a, b = sorted((p, target))
        L = sum(q for (x, y), q in levels.items() if x <= a and b <= y)
        scaled = (b-a)*L
        net = ceil(scaled*Q, a*b) if down else ceil(scaled, Q)
        cost = ceil(net*PPM, PPM-rate)
        if target == end:
            is_edge = end in {v for t in levels for v in t} or end in WORDS[i]
            if cost != left:
                check(not actual or not is_edge, 'inexact edge input')
                cost = left
                net = cost*(PPM-rate)//PPM
            if actual:
                check(L and net == left*(PPM-rate)//PPM, 'exact gross')
                reached = ceil(p*L*Q, L*Q + p*net) if down else p + net*Q//L
                check(reached == end or is_edge, 'quote endpoint')
        check(0 <= cost <= left, 'unfunded segment')
        change = cost*proto//PPM
        fee = cost-net-change
        check(fee >= 0, 'fee')
        output += scaled//Q if down else scaled*Q//(a*b)
        total_fee += cost-net
        tax += change
        if b > a and fee and L:
            steps.append((a, b, L, i, fee))
        p = target
        left -= cost
    check(left == 0, 'input remainder')
    if actual:
        check([output, total_fee, tax, total_fee-tax] == [actual[x] for x in
              ('amount_out', 'fee', 'protocol_fee', 'lp_fee')], 'quoted cash')
    return steps


WORDS = [[root(k*51200 - i*200) for k in range(-17, 18)] for i in (0, 1)]


def credit(steps, positions):
    """Weight observed LP income by input-distance, then floor Q128 dilution."""
    result = [0, 0]
    for a, b, L, i, fee in steps:
        cuts = sorted({a, b} | {x for x0, x1, _ in positions for x in (x0, x1) if a < x < b})
        for l, h in zip(cuts, cuts[1:]):
            weights = [q for x, y, q in positions if x <= l and h <= y]
            if not weights:
                continue
            n, d = h-l, b-a
            if i == 0:
                n *= a*b
                d *= l*h
            growth = ((fee*n//d) << 128)//(L+sum(weights))
            result[i] += sum(q*growth >> 128 for q in weights)
    return result


def signed(x):
    return x - (1 << 256) if x >= 1 << 255 else x


class Ledger:
    def __init__(self):
        header = read(PRIOR/'HISTORY.json', HISTORY)
        rows = [r for f in header['pool_logs'] for r in read(PRIOR/f['name'], f['sha256'])]
        self.marks = [m for f in header['observer_marks'] for m in read(PRIOR/f['name'], f['sha256'])]
        self.mt = [v[2] for v in self.marks]
        self.times, self.states = [], []
        book = {}
        packed = last_swap = 0
        for r in rows:
            kind, words = r['kind'], r['words']
            steps = []
            if kind == 'init':
                p, tick = words[3], signed(words[4])
            elif kind == 'modify':
                key = signed(words[0]), signed(words[1])
                book = dict(book)
                book[key] = book.get(key, 0) + signed(words[2])
                check(book[key] >= 0, 'historic position underflow')
                if not book[key]:
                    del book[key]
            elif kind == 'protocol':
                packed, = words
            else:
                check(kind == 'swap', 'unsupported log')
                x, y, end, L, t, rate = words
                gross = -min(signed(x), signed(y))
                i = int(signed(y) < 0 or (not gross and end > p))
                steps = parts(book, p, end, gross, i, packed, rate)
                p, tick, last_swap = end, signed(t), r['time']
                check(L == depth(book, tick), 'external active liquidity')
            self.times.append(r['time'])
            self.states.append((p, tick, book, packed, [r['block'], r['index']], last_swap, steps))

    def state(self, at):
        return self.states[bisect_right(self.times, at)-1]

    @lru_cache(maxsize=512)
    def interval(self, start, end, main, other):
        positions = [(root(x), root(y), q) for x, y, q in (main, other) if q]
        fees = [0, 0]
        seconds = Counter()
        first_out = None
        for i in range(bisect_right(self.times, start)-1, bisect_right(self.times, end)):
            _, t, book, _, _, _, steps = self.states[i]
            if self.times[i] > start and steps:
                fees = pair(fees, credit(steps, positions))
            begin = max(self.times[i], start)
            dt = min(end, self.times[i+1]) - begin
            if dt > 0:
                seconds['total'] += dt
                active = depth(book, t) > 0
                seconds['external_active'] += dt*active
                if other[2]:
                    seconds['two_positions'] += dt
                if not main[0] <= t < main[1]:
                    seconds['main_out'] += dt
                    seconds['main_out_with_depth'] += dt*active
                    seconds['both_out'] += dt*int(not other[0] <= t < other[1])
                    if first_out is None:
                        first_out = begin-start
        return fees, seconds, first_out

    def execute(self, event, main, center, width, gap, cap):
        at, before = event['at'], event['inventory']
        p, tick, book, packed, source, stamp, _ = self.state(at)
        _, _, obs_at, ref, obs_L = self.marks[bisect_right(self.mt, at)-1]
        old_side = side(center, main, p)
        check(0 <= at-stamp <= 300 and 0 <= at-obs_at <= 300 and obs_L and depth(book, tick)
              and (p, source, ref) == (event['spot_x96'], event['source'], event['reference_x96'])
              and near(p, ref) and old_side and old_side == side(center, main, ref), 'trigger')
        post, trade = event['post_x96'], event['swap']
        new, residual, idle = event['main'], event['residual'], event['idle']
        a, b = map(root, new[:2])
        low, high = _edges(ref, width)
        check(new[:2] == event['ticks'] and low <= a < ref < b <= high and a < post < b
              and (low == a or high == b) and (gap or (a, b) == (low, high))
              and root(new[0]+gap*200) <= min(p, ref) and root(new[1]-gap*200) >= max(p, ref)
              and near(post, ref) and not side(ref, new, post) and event['reason'] is None, 'main guards')
        prices = [UNIT, UNIT*Q**2//ref**2]
        raw = lambda x: x[0]*UNIT + x[1]*prices[1]
        nav = lambda x: raw(x)//UNIT
        paid = before.copy()
        check(nav(before) == event['before_wei'], 'pre-value')
        natural = capacity(new[:2], p, before)
        used = nav(leg([*new[:2], natural], p)) if natural else 0
        check(used == event['natural_main_wei'] and
              (used*100 >= nav(before)*60) == (trade is None), 'natural allocation')
        if trade is not None:
            check(type(trade['zero_for_one']) is bool, 'direction type')
            i = int(not trade['zero_for_one'])
            n, received = trade['amount_in'], trade['amount_out']
            check(0 < n <= paid[i] and n*prices[i]*10000 <= raw(before)*cap
                  and event['gross_wei'] == n*prices[i]//UNIT > 0, 'input cap')
            parts(book, p, post, n, i, packed, trade['fee_ppm'], trade)
            quoted = lambda x: x*prices[i]//UNIT*UNIT//prices[1-i]
            minimum = max(quoted(n)*98//100, ceil(quoted(n*(PPM-trade['fee_ppm'])//PPM)*99, 100))
            t = trade['tick']
            crossings = {x for pos in book for x in pos if min(t, tick) < x <= max(t, tick)}
            check(post == trade['sqrt_x96'] and root(t) <= post <= root(t+1)
                  and depth(book, t) == trade['liquidity'] and len(crossings) == trade['crossings']
                  and received >= minimum == trade['minimum_out'] > 0, 'quote limits')
            paid[i] -= n
            paid[1-i] += received
        else:
            check(post == p and event['gross_wei'] == 0, 'zero-swap')
        check(nav(paid) >= nav(before)*98//100 and min(idle) >= 0
              and new[2] == capacity(new[:2], post, paid), 'pre-mint floor or liquidity')
        if residual:
            ra, rb = residual[:2]
            rest = [a-b for a, b in zip(paid, leg(new, post, True))]
            check(new[0] <= ra < rb <= new[1] and
                  (root(ra-200) >= post or root(rb+200) <= post) and
                  capacity((ra, rb), post, rest) == residual[2], 'one-sided residual')
        for bound in {t for item in (new, residual) if item for t in item[:2]}:
            existing = sum(q for ticks, q in book.items() if bound in ticks)
            added = sum(pos[2] for pos in (new, residual) if pos and bound in pos[:2])
            check(existing + added <= ((1 << 128)-1)//8874, 'tick liquidity capacity')
        check(pair(leg(new, post, True), leg(residual, post, True), idle) == paid, 'unbacked debt')
        x, y = leg(new, post), leg(residual, post)
        m, r, u = nav(x), nav(y), nav(idle)
        total = nav(pair(x, y))+u
        check([m, r, u, total] == [event[k] for k in ('main_wei','residual_wei','idle_wei','retained_wei')]
              and total*100 >= nav(before)*97 and u*100 <= total*5 and m*100 >= (m+r+u)*60
              and r*100 <= (m+r+u)*40, 'post-mint guards')
        restored = pair(leg(new, p), leg(residual, p), idle)
        check(event['execution_cost_wei'] == mark(before, p)-mark(paid, p) and
              event['restored_mark_cost_wei'] == mark(before, p)-mark(restored, p), 'trade cost')

    def arm(self, budget, row, base):
        start = START
        center = p = self.state(start)[0]
        main = base['end_main']
        other, idle = None, [0, 0]
        check(tuple(map(root, main[:2])) == _edges(p, 2500) and row['initial'] == leg(main, p, True),
              'opening debt')
        def debt(size):
            eth, zzz = leg([*main[:2], size], p, True)
            return eth*p*p + zzz*Q**2
        check(debt(main[2]) <= budget*UNIT*p*p < debt(main[2]+1), 'opening liquidity')
        changes = row['replacements']
        clock = row['clock']
        check(len(changes) == clock['accepted'] and sum(row['checks'].values()) == clock['checks']
              and sum(row['failures'].values()) == clock['rejected'], 'counters')
        fees = served = [0, 0]
        times = Counter()
        for index, event in enumerate([*changes, None]):
            end = event['at'] if event else STOP
            earnings, seconds, first = self.interval(start, end, tuple(main), tuple(other or (0,0,0)))
            if index:
                check(first == changes[index-1]['first_out_after_s'], 'first inactive time')
            fees = pair(fees, earnings)
            times.update(seconds)
            unit = [f//20 for f in fees]
            remaining = [a-b for a,b in zip(unit, served)]
            principal = pair(leg(main, self.state(end)[0]), leg(other, self.state(end)[0]), idle, remaining)
            if not event:
                break
            check(start+43200 <= end <= STOP and principal == event['inventory'], 'cooldown or inventory')
            self.execute(event, main, center, row['width_bps'], row['gap'], row['input_cap_bps'])
            main, other, idle = event['main'], event['residual'], event['idle']
            start, center, served = end, event['reference_x96'], unit
        p, t = self.state(STOP)[:2]
        individual, collective = [16*x for x in unit], [2*x for x in unit]
        awards = pair(individual, collective)
        closing, held = mark(pair(principal, awards), p), mark(row['initial'], p)
        check(fees == row['fees'] and unit == row['unit5'] and [x%20 for x in fees] == row['dust']
              and remaining == row['compound_remaining'] and served == row['compound_reinvested']
              and pair(individual, collective, remaining, served, unit, row['dust']) == fees
              and mark(awards, p) == row['funded_reward_wei'] and mark(fees, p) == row['gross_fee_wei'],
              '80/10/5/5 split')
        check((main, other, idle, principal) == (row['end_main'], row['end_residual'],
              row['end_idle'], row['principal']) and row['end_main_active'] is (main[0] <= t < main[1])
              and row['end_local_side'] == side(center, main, p) and times == Counter(row['seconds'])
              and row['next_cooldown_end'] == start+43200, 'closing custody or clock')
        check(held == row['held_wei'] and closing == row['closing_holder_wei'] and
              closing-held == row['vs_hold_wei'] and closing-base['closing_holder_wei'] == row['vs_base_wei']
              and row['total_swapped_wei'] == sum(x['gross_wei'] for x in changes)
              and row['zero_swaps'] == sum(x['swap'] is None for x in changes)
              and all(row[k] == sum(x[k] for x in changes)
                      for k in ('execution_cost_wei', 'restored_mark_cost_wei')), 'closing marks')


def review():
    data = read(FILES/'PATHS.json')
    old = read(PRIOR/'COMPARISON.json', COMPARISON)
    check((data['start'], data['end'], data['prior_sha256'], data['control'], data['seed'])
          == (START, STOP, COMPARISON, '85/12', 'zzz-market-01') and data['same_pool_only'] is True
          and data['authorized'] is data['gas_verified'] is False, 'scope')
    ledger = Ledger()
    check(sorted(x['opening_eth'] for x in data['results']) == [1,5,40], 'budgets')
    count, swaps = 0, 0
    for group in data['results']:
        size = group['opening_eth']
        prior, = [a for a in old['paired'] if a['budget_wei'] == size*UNIT]
        control = group['control']
        check(control == prior['arms']['85/12'] and not control['replacements']
              and control['clock']['rejected'] == 154
              and control['closing_holder_wei'] == prior['passive_wei'], 'archived control')
        keys = [(a['width_bps'],a['gap'],a['input_cap_bps']) for a in group['arms']]
        check(sorted(keys) == [(w,g,c) for w in (2500,5000) for g in (0,1,2) for c in (0,500)],
              'missing strategy')
        for row in group['arms']:
            ledger.arm(size, row, control)
            count += len(row['replacements'])
            swaps += len(row['replacements']) - row['zero_swaps']
    print(f'36 arms and 3 pinned controls. {count} replacements, {swaps} swaps, {count-swaps} without swaps.')


if __name__ == '__main__':
    review()
