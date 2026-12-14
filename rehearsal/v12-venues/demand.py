"""Offline gross-input demand for a different venue, with the original LP spot fixed.

The single swap consumes only the alternate venue's depth. The recorded
85/12 refusals keep their original chronology. Each alternate quote answers a
single counterfactual, with neither subsequent repricing nor earlier successes.
Synthetic books normalize inventory *at adjustment*, not at the earlier deposit.
No quote here proves feed independence, execution gas, venue approval or liveness.
"""
from hashlib import sha256
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'v12-history'))
from archive import FOLDER, load_file, read_history
from capture import digest, need
from compare import BASE, BPS, SEED, Trial
from market import Market, sqrt, tick_at
from portfolio import (MAX_DELTA, MAX_L, PPM, Q, UNIT, _evaluate, _minimum, _spot_ok,
                       _tick, _trade, _valid, _value, adjust, amounts, bounds, threshold_side)
from tape import START, STOP, Observations, add, reconstruct, value, window

BUDGETS = (1, 5, 40)
WIDTH = 2500
PRIOR = '68205f01f9ce8a506b7121167f2115af94dcab14ba19a354e61eaed44b3db3b4'


class _Demand(Trial):
    def replace(self, m, reference):
        # The three pinned arms all have zero accepted replacements. Capture
        # pre-attempt inventory/dust without rerunning the old venue solver.
        extra = tuple(x // 20 for x in add(self.pending, self.dust))
        before = add(self.principal(m.sqrt_x96), extra)
        self.contexts.append(dict(
            scenario='historical', budget_eth=self.budget, at=self.time, source=m.last,
            spot_x96=m.sqrt_x96, reference_x96=reference, tick=m.tick, inventory=before,
            old_center_x96=self.center, old_main=self.main, target_gross=sorted(m.gross.items()),
            target_protocol=m.protocol_fee, compound=add(self.reserve, extra)))
        self.reasons['archived rejection'] += 1
        return False


def historical():
    """All attempts on the original refused path. Opening budgets are in ETH."""
    path = FOLDER / 'COMPARISON.json'
    need(sha256(path.read_bytes()).hexdigest() == PRIOR, 'Wrong prior comparison')
    paired = load_file(path)['paired']
    rows, marks, _ = read_history()
    frames = window(reconstruct(rows), START, STOP)
    obs = Observations(marks)
    contexts = []
    for size in BUDGETS:
        case, = [x for x in paired if x['budget_wei'] == size * UNIT]
        prev = case['arms'][BASE]
        need((case['start'], case['end'], case['seed'], case['width_bps']) == (START, STOP, SEED, WIDTH)
             and prev['clock']['accepted'] == 0 and prev['clock']['rejected'] == 154
             and not prev['replacements'], 'Not the archived all-refused scenario')
        trial = _Demand(frames[0], START, size * UNIT, BASE, obs, SEED, WIDTH)
        trial.contexts, trial.budget = [], size
        current = trial.run(frames, START, STOP)
        # Compare every original book, timer and exposure. Solver diagnostics
        # stay in the original file. They are totals, not per-attempt reasons.
        need(sum(prev['failures'].values()) == sum(current['failures'].values())
             and digest({k: v for k, v in current.items() if k != 'failures'}) ==
             digest({k: v for k, v in prev.items() if k not in ('failures', 'vs_baseline_wei')})
             and len(trial.contexts) == prev['clock']['rejected'], 'Changed historical context')
        contexts.extend(trial.contexts)
    return contexts


def _old_range(p, side, threshold):
    """Closest old centre passing with real outward-rounded ticks. A tick
    alignment jump can skip the exact 85% fraction. Record the reached ratio.
    """
    def hit(c):
        return threshold_side(c, *bounds(c), p, threshold) == side

    inside, outside = p, p*2 if side == 1 else p//2
    need(not hit(inside) and hit(outside), 'Cannot bracket trigger')
    while abs(inside - outside) > 1:
        mid = (inside + outside) // 2
        if hit(mid):
            outside = mid
        else:
            inside = mid
    c = outside
    lo, hi = bounds(c)
    edge = sqrt(lo if side == 1 else hi)
    fraction = abs(c*c - p*p) * edge**2 * 10000 // (p*p * abs(c*c - edge**2))
    need(fraction >= threshold and (threshold == 10000 or lo <= tick_at(p) < hi),
         'Invalid old main geometry')
    return c, (lo, hi), fraction


def matched(spot_x96, tick=None):
    """Twelve normalized mark-to-market current inventories at an identical spot.

    Use the stored destination tick at exact crossing prices. The synthetic
    destination has no competing positions. The quote venue is always separate.
    """
    p = spot_x96
    t = _tick(p, tick)
    items = []
    for side, asset in ((1, 'eth'), (2, 'zzz')):
        for threshold, tag in ((8500, 'edge'), (10000, 'full')):
            center, ticks, reached = _old_range(p, side, threshold)
            for size in BUDGETS:
                lo, hi = 0, min(MAX_DELTA, Market().max_per_tick) + 1
                budget = size * UNIT
                while lo + 1 < hi:
                    mid = (lo + hi) // 2
                    eth, zzz = amounts((*ticks, mid), p)
                    if eth*p*p + zzz*Q**2 <= budget*p*p:
                        lo = mid
                    else:
                        hi = mid
                position = (*ticks, lo)
                pair = amounts(position, p)
                need(lo > 0 and max(pair) <= MAX_DELTA and
                     0 <= budget - value(pair, p) <= 2 and
                     ((pair[int(side == 1)] == 0) if threshold == 10000 else min(pair) > 0),
                     'Unrepresentable edge inventory')
                items.append(dict(scenario=tag+'_'+asset, budget_eth=size, at=None, tick=t,
                                  inventory=pair, spot_x96=p, reference_x96=p, old_main=position,
                                  old_center_x96=center, distance_bps=reached, target_gross=[],
                                  target_protocol=0, compound=(0, 0)))
    return items


def _rate(lp_fee, packed, direction):
    need(type(lp_fee) is int and 0 <= lp_fee <= 100000 and type(packed) is int
         and 0 <= packed >> 12 <= 1000 and packed & 4095 <= 1000, 'Invalid venue fee')
    proto = packed & 4095 if direction else packed >> 12
    return lp_fee + proto - lp_fee*proto//PPM


class _Deep:
    """Zero-impact reference-priced limit. Economic size, never a quote guarantee."""
    def __init__(self, p, lp_fee, protocol_fee):
        self.sqrt_x96, self.lp_fee, self.protocol_fee = p, lp_fee, protocol_fee

    def fee(self, direction):
        return _rate(self.lp_fee, self.protocol_fee, direction)

    def quote(self, direction, gross):
        rate = self.fee(direction)
        net = gross * (PPM-rate) // PPM
        p = self.sqrt_x96
        out = net*p*p//Q**2 if direction else net*Q**2//(p*p)
        return dict(amount_in=gross, amount_out=out, sqrt_x96=p, fee_ppm=rate)


class _Separate:
    """Evaluate venue guards at the quoted venue, LP composition at the target."""
    def __init__(self, ctx, venue, prices, attempts):
        self.venue, self.ctx, self.prices, self.attempts = venue, ctx, prices, attempts
        self.lp_fee, self.protocol_fee = venue.lp_fee, venue.protocol_fee

    def fee(self, direction):
        rate = _rate(self.lp_fee, self.protocol_fee, direction)
        need(self.venue.fee(direction) == rate, 'Venue fee mismatch')
        return rate

    def quote(self, direction, gross):
        ref = self.ctx['reference_x96']
        amount_wei = gross if direction else value((0, gross), ref)
        rate = self.fee(direction)
        floor = _minimum(gross, rate, self.prices, direction, BPS)
        row = dict(zero_for_one=direction, amount_in=gross, amount_in_wei=amount_wei,
                   amount_out=None, minimum_out=floor, venue_after_x96=None, reason=None)
        self.attempts.append(row)
        try:
            q = self.venue.quote(direction, gross)
            need(isinstance(q, dict) and
                 all(type(q.get(k)) is int for k in ('amount_in', 'amount_out', 'sqrt_x96', 'fee_ppm')),
                 'Incomplete venue quote')
            out, after = q['amount_out'], q['sqrt_x96']
            need(q['amount_in'] == gross and 0 < out <= MAX_DELTA
                 and q['fee_ppm'] == rate and _valid(after), 'Invalid exact-input quote')
            row.update(amount_out=out, venue_after_x96=after)
            need(_spot_ok(after, ref, BPS), 'post-swap venue deviation')
        except ValueError as exc:
            row['reason'] = str(exc)
            raise
        # The historical solver observes the destination price. In this branch
        # the venue has its own post-swap price and cannot move that destination.
        p, tick = self.ctx['spot_x96'], self.ctx['tick']
        if not floor or out < floor:
            row['reason'] = 'swap output floor'
        else:
            a, b = self.ctx['inventory']
            pair = (a-gross, b+out) if direction else (a+out, b-gross)
            total, used, _, _ = _evaluate(pair, bounds(ref), p, self.prices)
            if used*10000 < total*6001:
                row['reason'] = 'insufficient main allocation'
        return dict(amount_in=gross, amount_in_wei=amount_wei, amount_out=out, fee_ppm=rate,
                    venue_after_x96=after, sqrt_x96=p, tick=tick)


def screen(ctx, venue):
    """Guarded economic screen with a separate Market-shaped quote source.

    A required 60.01% sizing headroom applies only to necessary swaps. Run the
    original no-extra-trade LP debt/placement checks on the resulting balances.
    Check pre-mint and retained capital floors against the original inventory.
    """
    result = dict(authorized=False, gas_verified=False, reason=None, swap=None, attempts=[])
    try:
        p = ctx['spot_x96']
        ref = ctx['reference_x96']
        ticks = bounds(ref)
        t = _tick(p, ctx['tick'])
        need(ticks[0] <= t < ticks[1] and _spot_ok(p, ref, BPS), 'inactive or deviating target')
        need(_spot_ok(venue.sqrt_x96, ref, BPS), 'pre-swap venue deviation')
        prices = (UNIT, Q**2*UNIT//ref**2)
        original = ctx['inventory']
        need(len(original) == 2 and all(type(v) is int and 0 <= v <= MAX_L for v in original)
             and min(prices) > 0, 'invalid inventory or prices')
        route = _Separate(ctx, venue, prices, result['attempts'])
        pair, after, end_tick, swap = _trade(original, p, t, ticks, ref, route, prices, BPS, BPS)
        need((after, end_tick) == (p, t), 'unexpected LP venue movement')
        before = _value(original, prices)
        need(_value(pair, prices) >= before*(10000-BPS)//10000, 'pre-mint floor')
        target = Market(protocol_fee=ctx['target_protocol'])
        target.sqrt_x96, target.tick = p, t
        target.gross = dict(ctx['target_gross'])
        post = adjust(pair, p, ref, target.quote, tick=t, prices=prices)
        need(post['reason'] is None, post['reason'])
        need(post['swap'] is None, 'second swap required')
        leg = amounts(post['main'], p)
        aux = amounts(post['residual'], p)
        retained = _value(add(leg, aux), prices) + _value(post['idle'], prices)
        need(retained >= before-before*300//10000, 'maintenance floor')
        need(pair == add(amounts(post['main'], p, True), amounts(post['residual'], p, True),
                         post['idle']), 'unreconciled swap and mint debts')
        result.update(post, swap=swap, before_wei=before, retained_wei=retained)
    except ValueError as exc:
        failed = result['attempts']
        result['reason'] = str(exc)
        if str(exc).startswith('no qualifying quote;') and failed and failed[-1]['reason']:
            result['reason'] = failed[-1]['reason']
    return result


def project(ctx, lp_fee, protocol_fee):
    """Single deep-venue substitution at the exact independent reference mark."""
    return screen(ctx, _Deep(ctx['reference_x96'], lp_fee, protocol_fee))
