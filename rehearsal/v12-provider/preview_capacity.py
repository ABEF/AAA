"""Size nonoverlapping PoPL wallet workloads. No network, provider approval or signing."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import capacity

SOURCE = capacity.PAIRED.with_name('SUPERVISED.json')
PIN = 'e7787c5de7eedbf3e1a4a2abf9494a55d5d2a612740752721886924c2d301a87'
NAMES = ('activate_eth','increase_eth','claim_lp_eth','plan_four_lp_and_royalty_claims','activate_zzz_approval')


ENTRY_SOURCE = SOURCE.with_name('ENTRY_UBUNTU.json')
ENTRY_PIN = 'f1829a36171704a768f42fc606aeb9b7a38c56a5ad538a57e212803447344773'
BINDING_SOURCE = SOURCE.with_name('ENTRY_BINDINGS.json')
BINDING_PIN = '52194b51feb53671f4a1cdf2ef2116d94af24bd5c6b65da3667300f6236590d6'
UBUNTU_BINDING_SOURCE = SOURCE.with_name('ENTRY_BINDINGS_UBUNTU.json')
UBUNTU_BINDING_PIN = '09214e69cc57cbacee7ac3b0fa51216120c80f9f96e97d7400d12f0bac4a3a8e'
ENTRY_NAMES = ('activate_eth', 'increase_eth', 'activate_zzz', 'increase_zzz',
               'activate_zzz_approval', 'increase_zzz_approval')


def _binding_controls(evidence):
    """An isolated preview and a paced RPC control have different scopes."""
    probe = evidence['public_probe']['result']
    samples = probe['samples']
    counts = [105, 125, 71]
    timings = [round(row['duration_ms']*1000) for row in samples if row['method']=='eth_call']
    if (probe['controls_passed'] is not True or probe['chain'] != 4663 or probe['posted_transactions'] != 0
            or probe['live_popl_state'] is not False or probe['state_overrides'] is not False
            or probe['provider_qualified'] is not False or evidence['full_preview_qualified'] is not False
            or probe['head'] != probe['anchor'][0]+11 or probe['final'][0] < probe['head']
            or not 0 < probe['elapsed_ms'] < 25000 or len(samples) != 16
            or [s['reused'] for s in samples] != [False]+[True]*15
            or any(s['method'] != 'eth_chainId' for s in samples[::2])
            or [probe['proofs'][k]['rows'] for k in ('sealed','configuration','portfolio')] != counts
            or timings != [evidence['binding_us'][str(n)] for n in counts]
            or evidence['prior_binding_sha256'] != BINDING_PIN or evidence['prior_ubuntu_sha256'] != ENTRY_PIN):
        raise ValueError('Incomplete Ubuntu binding control')
    delta = sum(max(0, v-evidence['replay_timing_us']['eth_call']) for v in timings)
    if (delta != evidence['added_delay_per_preview_us'] or
            any(r['proof_rows'] != counts for k in ('direct','approval')
                for r in evidence['private_replay']['result'][k]['tls']['entries'])):
        raise ValueError('Unexpected binding replay')


def grouped_samples(raw, *, binding=False, ubuntu_binding=False):
    """Keep individual releases and hosts pinned to their own receipts."""
    pin = UBUNTU_BINDING_PIN if ubuntu_binding else BINDING_PIN if binding else ENTRY_PIN
    if (type(binding) is not bool or type(ubuntu_binding) is not bool or binding and ubuntu_binding
            or sha256(raw).hexdigest() != pin):
        raise ValueError('Review the exact grouped worker evidence')
    capacity.scalar_baseline()
    evidence = json.loads(raw)
    if ubuntu_binding:
        _binding_controls(evidence)
    expected = capacity.RELEASE if binding or ubuntu_binding else capacity.PREVIOUS_ENTRY_RELEASE
    if (evidence['release'] != expected or evidence['provider_qualified'] is not False
            or set(evidence['profiles']) != set(ENTRY_NAMES)):
        raise ValueError('Entry measurements have a different scope')
    samples = evidence['profiles']
    waves = {}
    for branch in ('direct', 'approval'):
        if binding:
            result = evidence['windows'][branch]
            if result['wave'] != branch:
                raise ValueError('Mislabeled Windows wave')
            wave = result['result']
        else:
            result = evidence['private_replay']['result'][branch]
            wave, = result['waves']
            if not 0 < result['elapsed_ms'] < 60000 or result['demand'] != wave['rpc']:
                raise ValueError('Incomplete Ubuntu replay')
        rpc, tls = wave['rpc'], result['tls']
        selected = {name: row for name, row in samples.items()
                    if name.endswith('_eth') or name.endswith('_approval') == (branch == 'approval')}
        labels = {k.removesuffix('_approval') for k in selected}
        if (result['clean'] is not True or result['workers'] != {'ok':6} or result['history_seconds'] != 86400
                or wave['owners'] != 2 or wave['read'] != ('card' if branch == 'direct' else 'summary')
                or wave['simultaneous_entry_leases'] != 4 or wave['overlap_ms'] <= 0
                # The worker labels the requested action even when it returns
                # only an approval. Keep the actual preview kind for timing.
                or set(wave['verified']) != labels or set(wave['elapsed_ms']) != labels | {'primary','secondary'}
                or not all(0 < ms < 25000 for ms in wave['elapsed_ms'].values())
                or rpc['methods'] != sum(rpc['calls'].values()) or rpc['max_batch'] != 16
                or tls['preview_connections'] != 4
                or not sum(p['posts'] for p in selected.values()) == tls['preview_posts'] < rpc['posts']
                or not sum(p['methods'] for p in selected.values()) == tls['preview_methods'] < rpc['methods']
                or any(p['traces'] != (0 if name.endswith('_approval') else 2) for name,p in selected.items())
                or rpc['calls']['debug_traceCall'] != sum(p['traces'] for p in selected.values()) or
                sorted((p['posts'],p['methods'],p['traces'],p['wire_replay_us']) for p in selected.values()) !=
                sorted((p['posts'],p['methods'],p['traces'],p['delay_us']) for p in tls['entries'])):
            raise ValueError('Incomplete grouped entry evidence')
        waves[branch] = (rpc, selected)
    return samples, waves


def measurements(raw):
    if sha256(raw).hexdigest() != PIN:
        raise ValueError('Check the mixed run receipt before reuse')
    data = json.loads(raw)
    if data['release_manifest_sha256'] != capacity.SCALAR_RELEASE:
        raise ValueError('Review the historical scalar preparation build')
    # Reuse the read-demand comparator's release and ingress scope checks.
    capacity.paired_workloads(capacity.PAIRED.read_bytes())
    receipt = data['successful_rehearsal']['receipt']
    stages = {row['stage']: row for row in receipt}
    supervision = stages['supervision']
    rpc = supervision['rpc']
    local = data['local_preview_screen']
    actions = {row['action']: row['rpc_posts'] for row in local['checks'] if row['action'] in NAMES}
    if (not stages['exit']['passed'] or not stages['complete']['supervised']
            or not supervision['clean'] or supervision['outcomes'] != {'ok':61}
            or stages['routing']['overlap']!=5 or stages['browser_complete']['posts']!=5
            or sum(rpc['calls'].values())!=rpc['methods'] or rpc['max_batch']>16
            or set(actions)!=set(NAMES) or sum(actions.values())!=local['rpc_posts_total']
            or local['max_rpc_methods_per_post']!=1 or not local['clean_exit']):
        raise ValueError('Incomplete preview evidence')
    return rpc,actions


def screen(rpc, actions, *, mixed_runs=1, single_runs=0, four_runs=0, extra=None,
           age_ms=0, reserve_ms=0, daily_posts=None, daily_calls=None, batch_limit=None,
           peak_posts=None, peak_methods=None, average_post_us=None, grouped_entry=False,
           binding_entry=False, ubuntu_binding_entry=False, direct_waves=0, approval_waves=0,
           rolling_minute_calls=None):
    """Daily totals are additive. Observed rolling peaks are maxima across separate waves."""
    extra = {} if extra is None else extra
    choices = (grouped_entry, binding_entry, ubuntu_binding_entry)
    if any(type(x) is not bool for x in choices) or sum(choices) > 1:
        raise ValueError('Choose one entry profile')
    grouped = any(choices)
    if type(extra) is not dict or set(extra)-set(ENTRY_NAMES if grouped else NAMES):
        raise ValueError('Use the named extra preview workloads')
    waves = dict(direct=direct_waves, approval=approval_waves)
    if (not grouped and (any(waves.values()) or rolling_minute_calls is not None)
            or rolling_minute_calls is not None and (type(rolling_minute_calls) is not int or rolling_minute_calls<0)):
        raise ValueError('Wave counts and rolling minute limits require grouped entries')
    counts = [mixed_runs,single_runs,four_runs,*extra.values(),*waves.values()]
    preview = mixed_runs or any(extra.values()) or any(waves.values())
    limits = dict(daily_posts=daily_posts,daily_calls=daily_calls,batch_limit=batch_limit,
                  peak_posts=peak_posts,peak_methods=peak_methods)
    if (any(type(n) is not int or n<0 for n in [*counts,age_ms,reserve_ms]) or not any(counts)
            or any(n is not None and (type(n) is not int or n<0) for n in limits.values())
            or average_post_us is not None and (type(average_post_us) is not int or average_post_us<=0
                                                or not preview)):
        raise ValueError('Nonnegative integer counts and limits, positive latency and some work required')
    remaining = 120000-age_ms
    budget = min(25000, remaining)-reserve_ms
    if budget<=0 and preview:
        raise ValueError('No preview time left under the 25s worker and 120s snapshot limits')
    selected = {key for key, n in extra.items() if n}
    if grouped:
        if mixed_runs or not preview:
            raise ValueError('Grouped entries need --mixed-runs 0 and an entry or wave count')
        source = UBUNTU_BINDING_SOURCE if ubuntu_binding_entry else BINDING_SOURCE if binding_entry else ENTRY_SOURCE
        with source.open('rb') as f:
            profiles, measured = grouped_samples(f.read(65537), binding=binding_entry, ubuntu_binding=ubuntu_binding_entry)
        samples = {k: (v['posts'], v['methods'], v['max_batch']) for k,v in profiles.items()}
    else:
        samples = {key: (posts, posts, 1) for key, posts in actions.items()}
    extra_posts = sum(samples[k][0]*n for k,n in extra.items())
    extra_calls = sum(samples[k][1]*n for k,n in extra.items())
    demand = dict(daily_posts=mixed_runs*rpc['posts']+extra_posts,
                  daily_calls=mixed_runs*rpc['methods']+extra_calls,
                  batch_limit=rpc['max_batch'] if mixed_runs else max((samples[k][2] for k,n in extra.items() if n), default=1),
                  peak_posts=rpc['peak_posts'] if mixed_runs else 0,
                  peak_methods=rpc['peak_methods'] if mixed_runs else 0)
    insufficient = []
    if grouped:
        # The two observed waves and each extra preview fit in a minute.
        # Extra requests have no burst proof. Never multiply a measured
        # peak by a daily count or treat non-overlap as spare quota.
        lower = max((profiles[k]['methods'] for k in selected), default=0)
        for key, count in waves.items():
            if count:
                traffic, included = measured[key]
                selected.update(included)
                lower = max(lower, traffic['methods'])
                demand['daily_posts'] += count*traffic['posts']
                demand['daily_calls'] += count*traffic['methods']
                demand['batch_limit'] = max(demand['batch_limit'], traffic['max_batch'])
                for field in ('peak_posts', 'peak_methods'):
                    demand[field] = max(demand[field], traffic[field])
        if rolling_minute_calls is not None and rolling_minute_calls < lower:
            insufficient.append('rolling_minute_calls')
    # Within one synthetic mixed run, five primary GETs are paced at 1s
    # followed by 2.2s before previews and at least 11s after the growth.
    mixed_floor = None
    if mixed_runs:
        # Primary commands are sequential. The two claims can consume the
        # wait before the second activation preview. Never count that wait twice.
        # Ignore GET service time, UI delays and CPU work for this optimistic floor.
        post = average_post_us or 0
        claims = actions['claim_lp_eth'] + actions['plan_four_lp_and_royalty_claims']
        entries = sum(actions.values()) - claims
        mixed_floor = 6200000 + entries*post + max(11000000, claims*post)
        if mixed_floor >= (remaining-reserve_ms)*1000:
            insufficient.append('mixed_pacing' if remaining-reserve_ms<=17200 else 'mixed_sequence')
    if single_runs or four_runs:
        paired = capacity.paired_workloads(capacity.PAIRED.read_bytes())
        views = capacity.compare(paired,single_runs=single_runs,four_runs=four_runs,
                                 age_ms=age_ms,reserve_ms=reserve_ms)
        demand['daily_calls'] += views['comparison']['daily_calls']
        demand['daily_posts'] += views['planned_posts']
        for k in ('batch_limit','peak_posts','peak_methods'):
            demand[k] = max(demand[k],views['comparison'][k])
        insufficient.extend(views['insufficient'])
    # Both profiles use sequential POSTs including the chain preflights.
    # An equal deadline is already expired. Charge CPU, trace time and queueing
    # separately via reserve_ms. This optimistic bound is never a latency pass.
    timings = {}
    for name, (posts, methods, width) in samples.items():
        if not mixed_runs and name not in selected:
            continue
        bound = (budget*1000-1)//posts
        timings[name] = dict(sample_posts=posts,maximum_average_us=bound)
        if grouped:
            cost = profiles[name]['fresh_estimate_us']
            timings[name].update(sample_methods=methods, max_batch=width,
                                 modeled_rpc_us=cost, modeled_margin_us=budget*1000-cost)
        # An explicit candidate average replaces the projection in the
        # comparison only. These are replay costs, never live Entry timings.
        if (bound==0 or average_post_us is not None and average_post_us>bound
                or grouped and average_post_us is None and cost>=budget*1000):
            insufficient.append('latency.'+name)
    unknown_peaks = not (single_runs or four_runs or mixed_runs or any(waves.values()))
    if unknown_peaks:
        demand.update(peak_posts=None,peak_methods=None)
    insufficient.extend(k for k,n in limits.items() if n is not None and demand[k] is not None and n<demand[k])
    unspecified = [k for k,n in limits.items() if n is None or demand[k] is None]
    if timings and average_post_us is None:
        unspecified.append('average_post_us')
    if grouped:
        if rolling_minute_calls is None:
            unspecified.append('rolling_minute_calls')
        unspecified.append('overlap_and_other_minute_traffic')
    if extra_calls:
        unspecified.append('extra_preview_peaks')
    return dict(provider_qualified=False,comparison=demand,insufficient=insufficient,unspecified=unspecified,
                optimistic_mixed_sequence_us=mixed_floor,
                preview_ms=budget if timings else None,
                **(dict(grouped_samples=timings, entry_waves=waves,
                        entry_rolling_minute_minimum=lower,
                        entry_profile=('ubuntu_binding' if ubuntu_binding_entry else
                                       'windows_binding' if binding_entry else 'ubuntu_grouped'),
                        release=capacity.PREVIOUS_ENTRY_RELEASE if grouped_entry else capacity.RELEASE)
                   if grouped else {'scalar_samples':timings}),
                mixed_runs=mixed_runs,single_runs=single_runs,four_runs=four_runs,extra=extra,
                scope=('One mixed run includes all five scalar previews. ' if not grouped else
                       ('Ubuntu binding' if ubuntu_binding_entry else
                        'Windows binding' if binding_entry else 'Earlier Ubuntu grouped') +
                       ' replay waves include two wallet reads each. The rolling minute minimum covers only '
                       'the largest Entry workload. Transport timings are modeled. Helper costs need provider review. ') +
                      'Extra counts use standalone samples. Peaks exclude extra previews. '
                      'No sustained, overlapping wave, retry or fee allowance.')


def main():
    parser = ArgumentParser(description=__doc__,allow_abbrev=False)
    for k in ('mixed_runs','single_runs','four_runs','age_ms','reserve_ms'):
        parser.add_argument('--'+k.replace('_','-'),type=int,default=int(k=='mixed_runs'))
    for k in ('daily_posts','daily_calls','batch_limit','peak_posts','peak_methods','average_post_us'):
        parser.add_argument('--'+k.replace('_','-'),type=int)
    profile = parser.add_mutually_exclusive_group()
    profile.add_argument('--grouped-entry', action='store_true',
                         help='Earlier Ubuntu grouped contributions, use with --mixed-runs 0')
    profile.add_argument('--binding-entry', action='store_true',
                         help='Windows entry_binding_batch:1 replay, use with --mixed-runs 0')
    profile.add_argument('--ubuntu-binding-entry', action='store_true',
                         help='Ubuntu binding replay with Robinhood reader controls, use with --mixed-runs 0')
    parser.add_argument('--direct-waves', type=int, default=0, help='Four direct previews and two cards')
    parser.add_argument('--approval-waves', type=int, default=0, help='Two ETH previews, two approvals and two summaries')
    parser.add_argument('--rolling-minute-calls', type=int, help='Screen a rolling 60-second method allowance for Entry')
    all_names = tuple(dict.fromkeys((*NAMES, *ENTRY_NAMES)))
    for key in all_names:
        parser.add_argument('--extra-'+key.replace('_','-'),type=int,default=0)
    args = vars(parser.parse_args())
    extra = {key: count for key in all_names if (count := args.pop('extra_'+key))}
    try:
        with SOURCE.open('rb') as f:
            report = screen(*measurements(f.read(65537)),extra=extra,**args)
    except (OSError,ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps(report,indent=2))
    return int(bool(report['insufficient']))


if __name__ == '__main__':
    raise SystemExit(main())
