"""Offline continuous depth of one static, hookless native ETH/ZZZ venue.

The survey verifies pool IDs, log provenance and the anchor. Rebuild open
positions from ModifyLiquidity and value the entire book at that anchor's tick.
No historical swaps, hypothetical PoPL liquidity, independent feed or gas claims.
"""
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'v12-history'))
from market import (MAX_EVENTS, MAX_STEPS, MAX_TICK, PPM, Q96, U256, Market, Unavailable,
                    _amounts, _check, _next_input, ceil_div, sqrt, tick_at)
from portfolio import _spot_ok

ZERO = '0x' + '0'*40
LIMIT = (1 << 127) - 1
BPS = 200


class Venue(Market):
    """Same integer v4 tick walk, with the surveyed venue's own static key."""

    def __init__(self, pool):
        spacing, fee = pool['spacing'], pool['fee']
        _check(re.fullmatch('0x[0-9a-f]{64}', pool['id']) and pool['hook'] == ZERO
               and type(spacing) is int and 1 <= spacing <= 32767
               and type(fee) is int and 0 <= fee < 100000
               and type(pool.get('lp_fee', fee)) is int and pool.get('lp_fee', fee) == fee,
               'Unsupported static pool')
        self.spacing, self.lp_fee = spacing, fee
        self._protocol(pool['protocol_fee'])
        self.tick, self.sqrt_x96 = pool['tick'], pool['sqrt_x96']
        floor = tick_at(self.sqrt_x96)
        # A downward crossing at a tick boundary stores the tick just below it.
        _check(type(self.tick) is int and -MAX_TICK <= self.tick < MAX_TICK and
               (self.tick == floor or (self.tick == floor-1 and floor % spacing == 0
                                       and self.sqrt_x96 == sqrt(floor))), 'Inconsistent slot0 tick')
        self.liquidity = 0
        self.max_per_tick = ((1 << 128)-1) // (MAX_TICK//spacing - (-MAX_TICK//spacing) + 1)
        self.gross, self.net, self.words, self.positions = {}, {}, {}, {}
        self.last = (-1, -1)
        self.time = self.count = 0


def build(pool, modifies):
    """Replay deltas in log order, validating every position before aggregation."""
    m = Venue(pool)
    _check(isinstance(modifies, list) and len(modifies) <= MAX_EVENTS, 'Modify history size')
    for row in modifies:
        block, index, sender, lo, hi, delta, salt = row
        _check(all(type(x) is int and 0 <= x < 1 << 64 for x in (block, index))
               and (block, index) > m.last and re.fullmatch('0x[0-9a-f]{40}', sender)
               and sender != ZERO and all(type(x) is int for x in (lo, hi, delta, salt))
               and -MAX_TICK <= lo < hi <= MAX_TICK and -(1 << 127) <= delta <= LIMIT
               and 0 <= salt < U256, 'Invalid modify log or ordering')
        # The anchor tick is held fixed across deltas. Only final L is compared
        # with StateView, since a price path cannot be inferred from these logs.
        m._modify((lo % U256, hi % U256, delta % U256, salt), (None, None, sender))
        m.last = block, index
        m.count += 1
    active = running = 0
    for tick in sorted(m.net):
        gross, net = m.gross[tick], m.net[tick]
        running += net
        _check(abs(net) <= gross and (gross-net) % 2 == 0 and 0 <= running < 1 << 128,
               'Inconsistent tick book')
        if tick <= m.tick:
            active = running
    _check(running == 0 and type(pool['liquidity']) is int
           and m.liquidity == active == pool['liquidity'], 'Active liquidity mismatch')
    return m


def capacity(m, zero_for_one):
    """Largest gross input before the first gap or 200 bps of own-spot drift.

    Use LPBalancer._validSpot's rounded raw price ratio. This metric excludes
    separate output floors. Walk whole tick/word steps, then search only the
    final partial step to avoid rounding an exact-input quote past the limit.
    """
    down = zero_for_one
    _check(type(down) is bool, 'Invalid direction')
    start = s = m.sqrt_x96
    t, liquidity = m.tick, m.liquidity
    amount = output = 0
    rate = m.fee(down)
    bound = sqrt(-MAX_TICK)+1 if down else sqrt(MAX_TICK)-1
    for _ in range(MAX_STEPS):
        if not liquidity:
            reason = 'gap' if m.liquidity else 'no_active'
            break
        if (s <= bound if down else s >= bound):
            reason = 'price_limit'
            break
        tick = m._edge(t, down)
        edge = sqrt(tick)
        end = max(edge, bound) if down else min(edge, bound)
        net, produced = _amounts(s, end, liquidity, down)
        cost = ceil_div(net * PPM, PPM-rate)
        in_band = _spot_ok(end, start, BPS)
        if not in_band or max(amount+cost, output+produced) > LIMIT:
            low, high = 0, min(cost, LIMIT - amount + 1)
            # The next whole tick may violate both limits. Preserve the reason
            # for the first rejected unit, rather than a farther price boundary.
            reason = 'raw_limit' if high < cost or in_band else 'band'
            while low + 1 < high:
                mid = (low + high)//2
                p = _next_input(s, liquidity, mid*(PPM-rate)//PPM, down)
                safe = _spot_ok(p, start, BPS)
                if safe and output + _amounts(s, p, liquidity, down)[1] <= LIMIT:
                    low = mid
                else:
                    high = mid
                    reason = 'raw_limit' if safe else 'band'
            p = _next_input(s, liquidity, low*(PPM-rate)//PPM, down)
            output += _amounts(s, p, liquidity, down)[1]
            amount += low
            s = p
            break
        amount += cost
        output += produced
        s = end
        if s == bound:
            reason = 'price_limit'
            break
        t, liquidity = m._cross(tick, liquidity, down)
    else:
        raise Unavailable('Traversal bound')
    if output:
        exact = m.quote(down, amount)
        _check((exact['amount_out'], exact['sqrt_x96']) == (output, s), 'Depth quote mismatch')
    else:
        amount, s = 0, start
    return dict(amount_in=amount, amount_out=output, sqrt_x96=s, stop=reason)


def diagnose(m, zero_for_one, amount_in):
    """Own starting spot is the comparison mark for both floors and price motion.

    These single-venue research screens cannot substitute for admitted USD
    prices, the route planner, full operation simulation or a fee estimate.
    """
    _check(type(amount_in) is int and 0 < amount_in <= LIMIT, 'Invalid quote amount')
    depth = capacity(m, zero_for_one)
    try:
        quote = m.quote(zero_for_one, amount_in)
    except Unavailable as exc:
        return dict(quote=None, depth=depth, reason=str(exc))
    num, den = m.sqrt_x96**2, Q96**2
    if not zero_for_one:
        num, den = den, num
    net = amount_in * (PPM - quote['fee_ppm']) // PPM
    gross_floor = (amount_in * num // den) * (10000-BPS) // 10000
    extra_floor = ceil_div((net * num // den) * 9900, 10000)
    failures = []
    if not _spot_ok(quote['sqrt_x96'], m.sqrt_x96, BPS):
        failures.append('spot')
    if quote['amount_out'] < gross_floor:
        failures.append('gross')
    if quote['amount_out'] < extra_floor:
        failures.append('additional')
    return dict(quote=quote, depth=depth, reason='+'.join(failures) or None,
                gross_floor=gross_floor, extra_floor=extra_floor)
