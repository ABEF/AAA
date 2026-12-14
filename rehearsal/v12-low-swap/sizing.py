"""Offline research only. No configuration, execution, account or approval output.

Keep the reference anchor, 85% trigger, corroboration and existing capital
limits. Compare the symmetric portfolio with hypothetical inventory-aware
ticks. A trade cap is an extra refusal rule, never permission to use a partial
fill or spend reserves. No trade-dependent selection of the new geometry.
"""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'rehearsal/v12-venues'))
from demand import BPS, UNIT, MAX_DELTA, MAX_L, Q, add, amounts, bounds, need, threshold_side, tick_at
from portfolio import (_evaluate, _position, _residual_bounds, _spot_ok, _subtract,
                       _tick, _trade, _value, sqrt)

STEP = 200
SMALL = 500  # extra research maximum in bps of inventory at the reference


def geometry(pair, p, ref, width, gap):
    """gap=0 is V12. Otherwise trim only the scarce side in whole spacings.

    At planning, keep at least gap full steps beyond both prices. Use the widest naturally
    sufficient candidate or the greatest natural main fraction. With one
    asset only, minimize required missing-asset weight. Both prices
    must remain inside and the adjustment must not retrigger immediately.
    """
    need(width in (2500, 5000) and gap in (0, 1, 2), 'study geometry')
    need(_spot_ok(p, ref, BPS), 'target deviation')
    prices = UNIT, UNIT*Q**2//ref**2
    need(min(prices) > 0 and len(pair) == 2 and
         all(type(x) is int and 0 <= x <= MAX_L for x in pair), 'inventory')
    lo, hi = bounds(ref, width_bps=width)
    total, used, eth, units = _evaluate(pair, (lo, hi), p, prices)
    need(total > 0, 'zero inventory')
    best = (lo, hi)
    if gap and used*10000 < total*6000:
        # ETH-rich: less ZZZ debt by raising the lower raw sqrt-price tick.
        # ZZZ-rich: less ETH debt by lowering the upper tick.
        for shift in range(STEP, hi-lo, STEP):
            a, b = (lo+shift, hi) if eth else (lo, hi-shift)
            if a+gap*STEP > tick_at(min(p, ref)) or sqrt(b-gap*STEP) < max(p, ref):
                break
            if threshold_side(ref, a, b, p):
                break
            _, available, _, weights = _evaluate(pair, (a, b), p, prices)
            scarce = int(eth)
            if available > used or (available == used == 0 and
                    weights[scarce]*sum(units) < units[scarce]*sum(weights)):
                best, used, units = (a, b), available, weights
            if used*10000 >= total*6000:
                break
    return best, prices, total, used


class External:
    """Quote at a different venue, preserving the destination tick and price."""
    def __init__(self, book, p, t, ref):
        self.book, self.p, self.t, self.ref = book, p, t, ref
        self.lp_fee, self.protocol_fee = book.lp_fee, book.protocol_fee

    def fee(self, direction):
        return self.book.fee(direction)

    def quote(self, direction, gross):
        q = self.book.quote(direction, gross)
        need(_spot_ok(q['sqrt_x96'], self.ref, BPS), 'external final deviation')
        return dict(q, venue_after_x96=q['sqrt_x96'], sqrt_x96=self.p, tick=self.t)


def fit(pair, p, t, ticks, prices, original, market):
    """Check both legs, independent tick capacity and exact raw-unit backing."""
    need(ticks[0] <= t < ticks[1] and sqrt(ticks[0]) < p < sqrt(ticks[1]), 'inactive main')
    need(_value(pair, prices) >= original*(10000-BPS)//10000, 'pre-mint floor')
    main = _position(pair, p, ticks)
    need(0 < main[2] <= MAX_DELTA, 'main liquidity')
    idle = _subtract(pair, amounts(main, p, True))
    residual = None

    def native(tokens):
        return tokens[0]+tokens[1]*Q//p*Q//p

    if native(idle) > native(pair)//1000:
        eth = idle[0] > native((0, idle[1]))
        aux = _residual_bounds(p, *ticks, eth, STEP)
        candidate = _position((idle[0], 0) if eth else (0, idle[1]), p, aux)
        if candidate[2]:
            residual = candidate
            need(residual[2] <= MAX_DELTA and amounts(residual, p, True)[int(eth)] == 0,
                 'residual debt')
            idle = _subtract(idle, amounts(residual, p, True))
    added = {}
    for leg in (main, residual):
        if leg:
            for i in leg[:2]:
                added[i] = added.get(i, 0) + leg[2]
                need(added[i]+market.gross.get(i, 0) <= market.max_per_tick, 'tick capacity')
    need(pair == add(amounts(main, p, True), amounts(residual, p, True), idle), 'debt mismatch')
    a, b = amounts(main, p), amounts(residual, p)
    mv, rv, iv = (_value(x, prices) for x in (a, b, idle))
    retained = _value(add(a, b), prices)+iv
    need(retained >= original-original*300//10000, 'maintenance floor')
    need(iv*10000 <= retained*500, 'idle ceiling')
    need(mv > 0 and mv*100 >= (mv+rv+iv)*60 and rv*100 <= (mv+rv+iv)*40,
         'allocation floor')
    return dict(main=main, residual=residual, idle=idle, main_wei=mv, residual_wei=rv,
                idle_wei=iv, retained_wei=retained)


def plan(pair, market, ref, width, gap, cap, *, alternate=None, post_gap=False):
    """Conditional screen only. A refusal supplies no replacement or trade."""
    p = market.sqrt_x96
    t = _tick(p, market.tick)
    need(market.spacing == STEP and market.lp_fee == 10020, 'wrong LP pool')
    need(type(cap) is int and cap in (0, SMALL, 10000), 'research cap')
    ticks, prices, initial, natural = geometry(pair, p, ref, width, gap)
    common = dict(ticks=ticks, natural_main_wei=natural, before_wei=initial)
    if natural*10000 < initial*6000:
        if not cap:
            return dict(common, reason='zero-swap main shortfall')
        if alternate is not None and not _spot_ok(alternate.sqrt_x96, ref, BPS):
            return dict(common, reason='external initial deviation')
    route = market if alternate is None else External(alternate, p, t, ref)
    try:
        paid, after, end, trade = _trade(pair, p, t, ticks, ref, route, prices, BPS, BPS)
        need(alternate is None or (after, end) == (p, t), 'external changed LP price')
        gross = 0
        if trade:
            side = int(not trade['zero_for_one'])
            n = trade['amount_in']
            # Compare unrounded gross against the original marked holdings.
            need(n*prices[side]*10000 <= sum(a*b for a, b in zip(pair, prices))*cap,
                 'research input cap')
            gross = n*prices[side]//UNIT
            need(gross > 0 and trade['amount_out'] >= trade['minimum_out'] > 0, 'trade floor')
        need(not threshold_side(ref, *ticks, after), 'immediate retrigger')
        if post_gap:
            need(sqrt(ticks[0]+gap*STEP) <= after <= sqrt(ticks[1]-gap*STEP),
                 'post-trade main margin')
        result = fit(paid, after, end, ticks, prices, initial, market)
    except ValueError as exc:
        return dict(common, reason=str(exc))
    return dict(common, **result, reason=None, swap=trade, gross_wei=gross, post_x96=after)
