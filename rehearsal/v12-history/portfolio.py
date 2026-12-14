"""Offline, conditional V12 hybrid adjustment on the test ETH/ZZZ pool.

No signing or execution path. Prices, successful gas estimates, independent
feed agreement, keeper readiness and state continuity are separate evidence.
Neither replayed market marks nor a successful calculation authorize an action.
Amounts are raw integers. A position is (tickLower, tickUpper, liquidity).
"""
from math import isqrt

from market import sqrt, tick_at

Q = 1 << 96
UNIT = 10**18
PPM = 10**6
MAX_L = 2**128 - 1
MAX_DELTA = 2**127 - 1
MIN_TICK, MAX_TICK = -887272, 887272


def _check(valid, reason):
    if not valid:
        raise ValueError(reason)


def _div(n, d, up=False):
    return (n + (d-1 if up else 0)) // d


def _root(n, up=False):
    return 1 + isqrt(n-1) if up else isqrt(n)


def _ratio(x, y, up=False, unit=UNIT):
    root = _div(x*unit, y, up)
    return _div(root*root, unit, up)


def _valid(p):
    return type(p) is int and sqrt(MIN_TICK) <= p < sqrt(MAX_TICK)


def _tick(p, tick):
    # Preserve the actual stored tick on an exact downward crossing.
    _check(_valid(p), 'price outside TickMath')
    if tick is None:
        tick = tick_at(p)
        _check(p != sqrt(tick), 'stored tick required at exact boundary')
    _check(type(tick) is int and MIN_TICK <= tick < MAX_TICK
           and sqrt(tick) <= p <= sqrt(tick+1), 'inconsistent price and tick')
    return tick


def threshold_side(center_x96, lower, upper, spot_x96, threshold_bps=8500):
    """ZZZPortfolioPolicy.thresholdSide. 1 = ZZZ up, 2 = ZZZ down."""
    c, p = center_x96, spot_x96
    a, b = sqrt(lower), sqrt(upper)
    _check(_valid(p) and a < c < b and 0 < threshold_bps <= 10000, 'bad threshold inputs')
    if p <= a:
        return 1
    if p >= b:
        return 2
    if p == c:
        return 0
    if p < c:
        edge = _ratio(c, a, True)
        return int(_ratio(c, p) >= UNIT + _div((edge-UNIT)*threshold_bps, 10000, True))
    edge = _ratio(c, b)
    return 2 if _ratio(c, p, True) <= UNIT - _div((UNIT-edge)*threshold_bps, 10000, True) else 0


def bounds(reference_x96, spacing=200, width_bps=2500):
    """PortfolioPolicy.range orientation 1, ZZZ quoted in ETH."""
    _check(spacing == 200 and width_bps in (2500, 5000) and _valid(reference_x96), 'pool geometry')
    lower = reference_x96*10**16 // _root((10000+width_bps)*10**28, True)
    upper = _div(reference_x96*10**16, isqrt((10000-width_bps)*10**28), True)
    _check(sqrt(MIN_TICK) < lower < upper < sqrt(MAX_TICK), 'range exceeds TickMath')
    lo, hi = tick_at(lower)//spacing*spacing, (tick_at(upper)//spacing+1)*spacing
    _check(MIN_TICK <= lo < hi <= MAX_TICK, 'rounded main exceeds TickMath')
    return lo, hi


def _residual_bounds(p, lo, hi, excess_eth, spacing):
    """Half the relevant price distance, one full spacing beyond spot."""
    a, b = sqrt(lo), sqrt(hi)
    _check(a < p < b, 'residual requires interior spot')
    aligned = tick_at(p)//spacing*spacing
    unit = UNIT**2
    if excess_eth:
        ratio = unit - (unit-_ratio(p, b, True, unit))//2
        edge = p*UNIT//_root(ratio, True)
        result = aligned+2*spacing, tick_at(edge)//spacing*spacing
    else:
        ratio = unit + (_ratio(p, a, False, unit)-unit)//2
        edge = _div(p*UNIT, isqrt(ratio), True)
        result = (tick_at(edge)//spacing+1)*spacing, aligned-spacing
    _check(lo <= result[0] < result[1] <= hi, 'insufficient residual range')
    return result


def amounts(position, spot_x96, up=False):
    """v4 principal down, debt up. Keep rounding separate for each leg."""
    if position is None:
        return (0, 0)
    lo, hi, liquidity = position
    _check(0 <= liquidity <= MAX_L and lo < hi and _valid(spot_x96), 'invalid leg')
    a, b = sqrt(lo), sqrt(hi)
    p = max(a, min(spot_x96, b))
    return (_div(liquidity*Q*(b-p), b*p, up), _div(liquidity*(p-a), Q, up))


def _position(pair, price, ticks):
    """Use periphery's rounded intermediate in getLiquidityForAmount0."""
    a, b = map(sqrt, ticks)
    p = max(a, min(price, b))
    possible = []
    if p < b:
        possible.append(pair[0]*(p*b//Q)//(b-p))
    if p > a:
        possible.append(pair[1]*Q//(p-a))
    _check(0 <= min(possible) and max(possible) <= MAX_L, 'liquidity overflow')
    return (*ticks, min(possible))


def initial(eth_budget_wei, spot_x96, spacing=200, width_bps=2500):
    """Synthetic main, already balanced, no simulated opening trade or fee.

    Maximize L subject to exact rounded-up debt marked at opening spot.
    """
    _check(type(eth_budget_wei) is int and 0 < eth_budget_wei <= MAX_DELTA, 'opening budget')
    ticks = bounds(spot_x96, spacing, width_bps)
    lo, hi = 0, MAX_DELTA + 1
    while lo+1 < hi:
        m = (lo+hi)//2
        eth, zzz = amounts((*ticks, m), spot_x96, True)
        if max(eth, zzz) <= MAX_DELTA and zzz*Q**2 <= (eth_budget_wei-eth)*spot_x96**2:
            lo = m
        else:
            hi = m
    _check(lo > 0, 'unrepresentable opening')
    return (*ticks, lo)


def _marked(pair, prices):
    return pair[0]*prices[0]//UNIT, pair[1]*prices[1]//UNIT


def _value(pair, prices):
    return sum(_marked(pair, prices))


def _spot_ok(p, ref, max_spot_bps):
    return _valid(p) and abs(_ratio(p, ref)-UNIT) <= max_spot_bps*10**14


def _minimum(amount, fee, prices, direction, slippage):
    pin, pout = prices if direction else prices[::-1]
    def quoted(n):
        return n*pin//UNIT*UNIT//pout
    gross = quoted(amount)*(10000-slippage)//10000
    net = amount*(PPM-fee)//PPM
    return max(gross, _div(quoted(net)*9900, 10000, True))


def _evaluate(pair, ticks, p, prices):
    v0, v1 = _marked(pair, prices)
    u0, u1 = _marked(amounts((*ticks, UNIT), p), prices)
    _check(u0+u1 > 0, 'unrepresentable unit value')
    excess_eth = v0 > (v0+v1)*u0//(u0+u1)
    deployed = _value(amounts(_position(pair, p, ticks), p), prices)
    return v0+v1, deployed, excess_eth, (u0, u1)


def _trade(pair, p, t, ticks, ref, market, prices, max_spot_bps, slippage):
    """ZZZLPBalancer, single venue, hybrid mode, eight bounded quotes."""
    retained, deployed, direction, units = _evaluate(pair, ticks, p, prices)
    _check(retained > 0, 'zero marked value')
    if ticks[0] <= t < ticks[1] and deployed >= _div(retained*6000, 10000, True):
        return pair, p, t, None
    packed = market.protocol_fee
    selected = packed & 4095 if direction else packed >> 12
    fee = selected + market.lp_fee - selected*market.lp_fee//PPM
    _check(fee == market.fee(direction), 'inconsistent directional fee')
    scarce = int(direction)
    # ZZZLPBalancer._seed adds one basis point only for a necessary swap.
    fraction = (units[scarce]*UNIT//sum(units))*6001//10000
    shortfall = _div(retained*fraction, UNIT, True) - _marked(pair, prices)[scarce]
    _check(shortfall > 0, 'no sufficient trade seed')
    excess = _div(shortfall*UNIT, UNIT-(UNIT-fraction)*fee//PPM, True)
    lo, hi = 0, min(pair[1-scarce], MAX_DELTA)
    candidate = min(hi, _div(excess*UNIT, prices[1-scarce], True))
    best = None
    reason = 'no feasible hybrid quote'
    for _ in range(8):
        if lo >= hi:
            break
        try:
            result = market.quote(direction, candidate)
        except ValueError:
            hi = candidate
            reason = 'external depth or quote unavailable'
        else:
            out, after = result['amount_out'], result['sqrt_x96']
            _check(result['amount_in'] == candidate and result['fee_ppm'] == fee and
                   type(out) is int and 0 < out <= MAX_DELTA, 'inconsistent or incomplete quote')
            tick = _tick(after, result['tick'])
            minimum = _minimum(candidate, fee, prices, direction, slippage)
            if not minimum:
                lo = candidate+1
                reason = 'unrepresentable quote'
            elif out < minimum or not _spot_ok(after, ref, max_spot_bps):
                hi = candidate
                reason = 'swap output floor' if out < minimum else 'post-swap spot deviation'
            elif not ticks[0] <= tick < ticks[1]:
                if direction == (tick < ticks[0]):
                    hi = candidate
                else:
                    lo = candidate+1
                reason = 'post-swap inactive main'
            else:
                changed = (pair[0]-candidate, pair[1]+out) if direction else (pair[0]+out, pair[1]-candidate)
                total, used, excess_eth, _ = _evaluate(changed, ticks, after, prices)
                if used >= _div(total*6001, 10000, True):
                    best = (changed, after, tick, dict(result, zero_for_one=direction, minimum_out=minimum))
                    hi = candidate
                else:
                    if excess_eth == direction:
                        lo = candidate+1
                    else:
                        hi = candidate
                    reason = 'insufficient main allocation'
        candidate = lo+(hi-lo)//2
    _check(best is not None, 'no qualifying quote; last check: '+reason)
    return best


def _subtract(pair, debt):
    rest = pair[0]-debt[0], pair[1]-debt[1]
    _check(min(rest) >= 0 and max(debt) <= MAX_DELTA, 'mint debt exceeds budget')
    return rest


def adjust(inventory, spot_x96, reference_x96, quote, *, tick=None, spacing=200,
           width_bps=2500, max_spot_bps=200, slippage_bps=200, prices=None, gas_estimate=None):
    """Screen only, given external depth after removing both existing legs.

    Pass bound market.quote. Inventory includes attributed idle and pulled
    compounding only. Prices are equal lower/upper marks (18 decimals for
    both tokens). Without supplied marks the conditional model normalizes
    one ETH at 1e18, using the supplied reference ratio for ZZZ.
    No independent corroboration, chronology or gas proof is inferred here.
    In particular, even a complete quote cannot prove the 200k call stipend.
    On refusal the caller must keep both old positions and inventories.
    """
    result = dict(authorized=False, gas_verified=False, reason=None, swap=None)
    try:
        _check(len(inventory) == 2 and all(type(v) is int and 0 <= v <= MAX_L for v in inventory),
               'invalid inventory')
        _check(type(max_spot_bps) is type(slippage_bps) is int and 0 < max_spot_bps <= 500
               and 10020 < slippage_bps*100 <= 100000, 'invalid guard')
        if gas_estimate is not None:
            _check(type(gas_estimate) is int and gas_estimate >= 21000 and
                   _div(gas_estimate*125, 100, True) <= 24_000_000, 'maintenance gas cap')
        ticks = bounds(reference_x96, spacing, width_bps)
        t = _tick(spot_x96, tick)
        market = getattr(quote, '__self__', None)
        _check(market is not None and market.quote == quote and market.sqrt_x96 == spot_x96
               and market.tick == t and market.lp_fee == 10020 and market.spacing == 200,
               'unbound external market')
        _check(0 <= market.protocol_fee >> 12 <= 1000 and market.protocol_fee & 4095 <= 1000,
               'protocol fee')
        _check(_spot_ok(spot_x96, reference_x96, max_spot_bps), 'initial spot deviation')
        if prices is None:
            prices = UNIT, Q**2*UNIT//reference_x96**2
        _check(len(prices) == 2 and all(type(v) is int and v > 0 for v in prices), 'invalid marks')
        pair, p, t, trade = _trade(inventory, spot_x96, t, ticks, reference_x96, market,
                                    prices, max_spot_bps, slippage_bps)
        initial_value = _value(inventory, prices)
        _check(_value(pair, prices) >= initial_value*(10000-slippage_bps)//10000, 'pre-mint floor')
        _check(ticks[0] <= t < ticks[1], 'inactive main')
        main = _position(pair, p, ticks)
        _check(0 < main[2] <= MAX_DELTA, 'main liquidity')
        idle = _subtract(pair, amounts(main, p, True))
        def native(zzz):
            return zzz*Q//p*Q//p
        residual = None
        if idle[0]+native(idle[1]) > (pair[0]+native(pair[1]))//1000:
            excess_eth = idle[0] > native(idle[1])
            aux = _residual_bounds(p, *ticks, excess_eth, spacing)
            residual = _position((idle[0], 0) if excess_eth else (0, idle[1]), p, aux)
            _check(residual[2] <= MAX_DELTA, 'residual liquidity')
            if residual[2]:
                debt = amounts(residual, p, True)
                _check(debt[int(excess_eth)] == 0, 'mixed residual debt')
                idle = _subtract(idle, debt)
            else:
                residual = None
        a, b = amounts(main, p), amounts(residual, p)
        added = {}
        for leg in (main, residual):
            if leg:
                for boundary in leg[:2]:
                    added[boundary] = added.get(boundary, 0) + leg[2]
                    _check(market.gross.get(boundary, 0) + added[boundary] <= market.max_per_tick,
                           'tick capacity')
        deployed = _value((a[0]+b[0], a[1]+b[1]), prices)
        unused = _value(idle, prices)
        retained = deployed+unused
        _check(deployed > 0 and retained >= initial_value-initial_value*300//10000, 'maintenance floor')
        _check(unused <= retained*500//10000, 'idle ceiling')
        main_value, aux_value = _value(a, prices), _value(b, prices)
        total = main_value+aux_value+unused
        _check(main_value >= _div(total*6000, 10000, True) and aux_value <= total*4000//10000,
               'hybrid allocation floor')
        result.update(main=main, residual=residual, idle=idle, swap=trade, center_x96=reference_x96,
                      spot_x96=p, tick=t)
    except ValueError as exc:
        result['reason'] = str(exc)
    return result
