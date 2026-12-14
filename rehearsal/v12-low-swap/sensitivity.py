"""Change only jitter or the extra post-trade spacing requirement, offline."""
from hashlib import sha256
from paths import (BUDGETS, FOLDER, PRIOR, SEED, SMALL, START, STOP, UNIT, Observations,
                   Path, evidence, load_file, need, read_history, reconstruct, window)
from capture import digest


def stress():
    prior = FOLDER/'COMPARISON.json'
    need(sha256(prior.read_bytes()).hexdigest() == PRIOR, 'control identity')
    paired = load_file(prior)['paired']
    rows, marks, _ = read_history()
    frames = window(reconstruct(rows), START, STOP)
    obs = Observations(marks)
    groups = []
    for size in BUDGETS:
        case, = [x for x in paired if x['budget_wei'] == size*UNIT]
        held = case['passive_wei']
        samples = []
        # Seed 01 without a post-fill gap is already in PATHS. No-swap fills
        # never move the price, so repeating the margin test on them is redundant.
        for seed in [f'zzz-market-{i:02}' for i in range(1, 6)]:
            settings = [(SMALL, True)]
            if seed != SEED:
                settings += [(0, False), (SMALL, False)]
            for cap, strict in settings:
                arm = Path(frames[0], size, obs, 5000, 1, cap, seed=seed, post_gap=strict)
                r = arm.run(frames, START, STOP)
                need(list(r['initial']) == case['arms']['85/12']['initial'], 'opening')
                events = r['replacements']
                need(all(x['gross_wei']*10000 <= (x['before_wei']+1)*cap for x in events),
                     'gross bound')
                if not events:
                    need(r['closing_holder_wei'] == held, 'passive value')
                samples.append(dict(seed=seed, input_cap_bps=cap, require_post_gap=strict,
                                    events_sha256=digest(events), zero=sum(not x['swap'] for x in events),
                                    swapped_wei=sum(x['gross_wei'] for x in events),
                                    vs_passive_wei=r['closing_holder_wei']-held,
                                    **{k: r[k] for k in ('clock', 'seconds', 'failures', 'gross_fee_wei',
                                                         'closing_holder_wei', 'execution_cost_wei')}))
        groups.append(dict(opening_eth=size, passive_wei=held, samples=samples))
    return dict(width_bps=5000, gap=1, authorized=False, gas_verified=False, results=groups)


if __name__ == '__main__':
    data = stress()
    evidence('SENSITIVITY.json', data)
    print(sum(len(x['samples']) for x in data['results']), 'new timing and margin paths')
