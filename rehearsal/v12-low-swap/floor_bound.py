"""Independent inventory lower bound for the offline ETH/ZZZ strategy screen.

Uses exact fractions and the project's TickMath, independent of the historical
solver, quote walking, candidate selection and debt-sizing implementations.
"""
from bisect import bisect_right
from fractions import Fraction
from math import floor, isqrt
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from zzz_ops.tick_math import (MAX_SQRT, MAX_TICK, MIN_SQRT, MIN_TICK,
                               sqrt_price_at_tick as root)

Q = 1 << 96
UNIT = 10 ** 18
SPACING = 200
LAST = MAX_TICK // SPACING * SPACING
GRID = range(-LAST, LAST + 1, SPACING)


def _edges(ref, width):
    """Match ZZZPortfolioPolicy.range orientation 1 directly on the tick grid."""
    low = ref * 10**16 // (1 + isqrt((10000 + width) * 10**28 - 1))
    high = -(-ref * 10**16 // isqrt((10000 - width) * 10**28))
    i = bisect_right(GRID, low, key=root) - 1
    j = bisect_right(GRID, high, key=root)
    if i < 0 or j >= len(GRID) or i >= j:
        raise ValueError('Main exceeds the 200-tick grid')
    return root(GRID[i]), root(GRID[j])


def floor_bound(ctx, width_bps):
    """Return a necessary gross swap input in reference ETH wei, rounded down.

    Use a matched or historical demand context, including all usable idle and
    compound funds. The destination spot stays fixed. The new main is centered
    on the captured reference with width 2500 or 5000 and spacing 200. Marks
    follow the paired study's ETH-normalized, equal-endpoint 18-decimal prices.

    Relax the 3% loss limit all the way to 97% retention, ignore the stricter
    pre-mint check and allow unrestricted idle/residual placement outside the
    60% main. A one-wei allowance covers flooring ZZZ value by physical position
    rather than in aggregate. Ignore mint rounding up, fees and adverse impact.

    On a separate static hookless venue inside the 200 bps starting spot guard,
    each swap can only worsen its own marginal price. In reference units its
    output per input is at most 1/0.98 for ZZZ sold and roughly 1.02 for ETH
    sold (even with the guard's two 1e18 floors, strictly below 1/0.98).
    Give both directions that better rate. Excludes outside funding, new
    receipts, price changes and execution policies with different bounds.
    Zero proves no positive minimum. No return value certifies feasibility.
    """
    eth, zzz = ctx['inventory']
    ref, p, tick = ctx['reference_x96'], ctx['spot_x96'], ctx['tick']
    if (any(type(x) is not int for x in (eth, zzz, ref, p, tick, width_bps))
            or not 0 <= min(eth, zzz) <= max(eth, zzz) < 1 << 128
            or width_bps not in (2500, 5000) or not MIN_SQRT <= ref < MAX_SQRT
            or not MIN_TICK <= tick < MAX_TICK or not root(tick) <= p <= root(tick+1)):
        raise ValueError('Unexpected demand context or width')
    a, b = _edges(ref, width_bps)
    mark = Q**2 * UNIT // ref**2
    if not a < p < b or not mark:
        raise ValueError('Unusable fixed target or mark')

    nav = eth + zzz * mark // UNIT
    main = max(0, nav * 97 // 100 - 1) * 60 // 100
    # Main NAV cannot exceed the unrounded reserve value per unit of L
    # multiplied by its liquidity. Every mint must supply at least those
    # continuous amounts. Allocate *all* old tokens to the main first.
    per_eth = Fraction(Q * (b-p), b*p)
    per_zzz = Fraction(p-a, Q)
    liquidity = main / (per_eth + per_zzz * mark / UNIT)
    eth_short = liquidity * per_eth - eth
    zzz_short = (liquidity * per_zzz - zzz) * Q**2 / ref**2
    return floor(max(Fraction(0), eth_short, zzz_short) * 98 / 100)
