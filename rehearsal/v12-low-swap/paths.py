"""Run new strategies on the original market path with independent state per arm."""
import json

from sizing import ROOT, UNIT, SMALL, add, amounts, need, plan
from compare import BASE, SEED, Trial, active
from demand import (BUDGETS, FOLDER, PRIOR, START, STOP, Observations, load_file, read_history,
                    reconstruct, sha256, value, window)
from tape import ZERO

OUT = ROOT / 'evidence/v12-low-swap-20261214'
SHAPES = [(width, gap) for width in (2500, 5000) for gap in (0, 1, 2)]


def evidence(name, data):
    image = json.dumps(data, sort_keys=True, indent=2, allow_nan=False).encode()+b'\n'
    need(len(image) <= 1024**2, 'oversize evidence')
    OUT.mkdir(exist_ok=True)
    file = OUT/name
    if file.exists():
        need(file.read_bytes() == image, 'comparison does not match preserved evidence')
    else:
        with file.open('xb') as f:
            f.write(image)


class Path(Trial):
    def __init__(self, opening, budget, obs, width, gap, cap, *, seed=SEED, post_gap=False):
        # The opening tokens and initial range must be identical across arms.
        super().__init__(opening, START, budget*UNIT, BASE, obs, seed, 2500)
        self.next_width, self.gap, self.cap = width, gap, cap
        self.natural = []
        self.pending_exit = None
        self.post_gap = post_gap

    def accrue(self, now, frame):
        if now > self.time and self.pending_exit is not None and not active(self.main, frame.market.tick):
            self.pending_exit['first_out_after_s'] = self.time-self.pending_exit['at']
            self.pending_exit = None
        super().accrue(now, frame)

    def replace(self, m, reference):
        p = m.sqrt_x96
        extra = tuple(x//20 for x in add(self.pending, self.dust))
        before = add(self.principal(p), extra)
        r = plan(before, m, reference, self.next_width, self.gap, self.cap, post_gap=self.post_gap)
        self.natural.append(r['natural_main_wei']*10000//r['before_wei'])
        if r['reason']:
            self.reasons[r['reason']] += 1
            return False
        trade, paid = r['swap'], list(before)
        if trade:
            i = int(not trade['zero_for_one'])
            paid[i] -= trade['amount_in']
            paid[1-i] += trade['amount_out']
        after = r['post_x96']
        need(tuple(paid) == add(amounts(r['main'], after, True),
                                amounts(r['residual'], after, True), r['idle']), 'unfunded debt')
        self.harvest()
        self.served = add(self.served, self.reserve)
        self.reserve = ZERO
        self.main, self.residual, self.idle = r['main'], r['residual'], r['idle']
        self.center = reference
        # The historical tape resumes at its original mark, with neither
        # simulated LP nor earlier simulated orders available as external depth.
        event = dict(at=self.time, source=m.last, spot_x96=p, reference_x96=reference,
                     inventory=before, first_out_after_s=None, **r,
                     execution_cost_wei=value(before, p)-value(paid, p),
                     restored_mark_cost_wei=value(before, p)-value(self.principal(p), p))
        self.trades.append(event)
        self.pending_exit = event
        return True

    def result(self, frames, base):
        r = self.run(frames, START, STOP)
        need(self.natural and len(self.natural) == r['clock']['accepted']+r['clock']['rejected']
             and list(r['initial']) == base['initial'], 'incomparable opening or missed check')
        if not self.trades:
            # At equal geometry and participation, refusal cannot consume any funds.
            for k in ('end_main', 'end_idle', 'end_residual', 'principal', 'fees', 'unit5',
                      'compound_remaining', 'dust', 'closing_holder_wei', 'seconds', 'clock'):
                need(json.loads(json.dumps(r[k])) == base[k], 'refusal changed '+k)
        return dict(r, width_bps=self.next_width, gap=self.gap, input_cap_bps=self.cap,
                    natural_main_bps=[min(self.natural), max(self.natural)],
                    zero_swaps=sum(x['swap'] is None for x in self.trades),
                    total_swapped_wei=sum(x['gross_wei'] for x in self.trades),
                    vs_base_wei=r['closing_holder_wei']-base['closing_holder_wei'])


def series():
    prior = FOLDER/'COMPARISON.json'
    need(sha256(prior.read_bytes()).hexdigest() == PRIOR, 'control identity')
    paired = load_file(prior)['paired']
    rows, marks, _ = read_history()
    frames = window(reconstruct(rows), START, STOP)
    obs = Observations(marks)
    output = []
    for size in BUDGETS:
        case, = [x for x in paired if x['budget_wei'] == size*UNIT]
        base = case['arms'][BASE]
        need((case['start'], case['end'], case['seed'], case['width_bps']) ==
             (START, STOP, SEED, 2500) and base['clock']['rejected'] == 154
             and not base['replacements'] and base['closing_holder_wei'] == case['passive_wei'],
             'unexpected control history')
        # A separate path even for the same shape. An earlier fill changes all
        # subsequent eligibility, composition, fee participation and inventory.
        arms = [Path(frames[0], size, obs, width, gap, cap).result(frames, base)
                for width, gap in SHAPES for cap in (0, SMALL)]
        output.append(dict(opening_eth=size, control=base, arms=arms))
    return dict(start=START, end=STOP, seed=SEED, prior_sha256=PRIOR,
                control=BASE, same_pool_only=True, authorized=False, gas_verified=False,
                results=output)


if __name__ == '__main__':
    data = series()
    evidence('PATHS.json', data)
    print('Recorded', sum(len(g['arms']) for g in data['results']), 'new conditional paths')
