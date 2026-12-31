"""Offline Pinax team sizing for the reviewed Ubuntu Entry workload. No account access."""
from argparse import ArgumentParser
from collections import Counter
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import preview_capacity as previews_tool
import capacity

# Published terms checked 2026-12-30. Confirm the selected team's actual
# terms before use. USD in millionths throughout. Credits apply once per team.
RATES = 'https://pinax.network/pricing/rpc'
PLANS = 'https://pinax.network/pricing'
CHAIN = 'https://pinax.network/chain/robinhood'
PER_CALL = 6
MICRO = 1_000_000
# monthly base USD, included usage USD, published team RPC minute ceiling
TERMS = {'free': (0, 25, 120), 'pro': (49, 200, None)}


def workloads():
    """Match the exact standalone histograms to the pinned Ubuntu counts."""
    with previews_tool.UBUNTU_BINDING_SOURCE.open('rb') as src:
        ubuntu = src.read(65537)
    profiles, waves = previews_tool.grouped_samples(ubuntu, ubuntu_binding=True)
    limits = json.loads(ubuntu)['limits']
    if limits != dict(calls=1024, entry_seconds=25, gas=32_000_000, max_batch=16,
                      padding_percent=20, posts=2048, snapshot_seconds=120, supervision_seconds=30):
        raise ValueError('Different Entry limits')
    with previews_tool.BINDING_SOURCE.open('rb') as src:
        raw = src.read(65537)
    previous, _ = previews_tool.grouped_samples(raw, binding=True)
    singles = {}
    for case in json.loads(raw)['comparison']:
        name = case['action']+'_'+case['asset'].lower()+('_approval' if case['approval'] else '')
        counts = case['current']['methods']
        if (case['passed'] is not True or name not in profiles or name in singles or
                any(type(n) is not int or n <= 0 for n in counts.values()) or
                sum(counts.values()) != profiles[name]['methods'] or
                any(previous[name][k] != profiles[name][k] for k in ('methods','posts','traces','max_batch')) or
                counts.get('debug_traceCall',0) != profiles[name]['traces']):
            raise ValueError('Unmatched Entry samples')
        singles[name] = counts
    if set(singles) != set(profiles):
        raise ValueError('Incomplete preview list')
    for rpc, included in waves.values():
        sub = Counter()
        for key in included:
            sub.update(singles[key])
        if not sub <= Counter(rpc['calls']):
            raise ValueError('Wave missing preview methods')
    return profiles, waves, singles, limits


def usd(n):
    return f'{n//MICRO}.{n%MICRO:06d}'


def quote(data, *, plan, direct_waves=0, approval_waves=0, extra=None,
          additional_calls=0, minute_cap=None, peak_cap=None, windows_per_day=1, days=30,
          other_usage_microusd=0, meter_calls=None, meter_microusd=None):
    """Put all selected work inside one minute. Repeat that traffic for a cost scenario."""
    profiles, waves, singles, limits = data
    extra = {} if extra is None else extra
    if plan not in TERMS or type(extra) is not dict or set(extra)-set(profiles):
        raise ValueError('Unknown plan or preview')
    counts = [direct_waves,approval_waves,*extra.values()]
    values = counts+[additional_calls,windows_per_day,days,other_usage_microusd]
    values += [v for v in (minute_cap,peak_cap,meter_calls,meter_microusd) if v is not None]
    if (any(type(n) is not int or n < 0 for n in values) or not any(counts)
            or not 1 <= windows_per_day <= 1440 or not 1 <= days <= 31
            or (meter_calls is None) != (meter_microusd is None)):
        raise ValueError('Use nonnegative integer counts, a preview workload, 1-1440 windows/day, '
                         '1-31 days in one billing cycle and both meter fields or neither')
    base, included, published = TERMS[plan]
    caps = [c for c in (published, minute_cap) if c is not None]
    cap = min(caps) if caps else None
    methods = Counter()
    posts = previews = wallet_reads = 0
    peak = None
    for branch, count in (('direct',direct_waves), ('approval',approval_waves)):
        if count:
            rpc, _ = waves[branch]
            methods.update({name:n*count for name,n in rpc['calls'].items()})
            posts += count*rpc['posts']
            previews += count*4
            wallet_reads += count*2
            peak = max(peak or 0, rpc['peak_methods'])
    for name, count in extra.items():
        if count:
            methods.update({k:v*count for k,v in singles[name].items()})
            posts += count*profiles[name]['posts']
            previews += count
    entry_calls = sum(methods.values())
    calls = entry_calls+additional_calls
    cost = PER_CALL*calls
    cycle_calls = calls*windows_per_day*days
    usage = cycle_calls*PER_CALL+other_usage_microusd
    excess = max(0, usage-included*MICRO)
    failed = []
    if cap is not None and calls > cap:
        failed.append('minute_calls')
    if peak_cap is not None and peak is not None and peak_cap < peak:
        failed.append('observed_peak_calls')
    if plan == 'free' and excess:
        failed.append('free_credit_exhausted')
    # A delta is meaningful only for a separately isolated full window.
    meter = None
    if meter_calls is not None:
        meter = dict(calls_delta=meter_calls-calls, usage_delta_microusd=meter_microusd-cost)
        if any(meter.values()):
            failed.append('meter_mismatch')
    return dict(provider_qualified=False, plan=plan, release=capacity.RELEASE,
                sources=[RATES, PLANS, CHAIN], insufficient=failed,
                window=dict(previews=previews, wallet_reads=wallet_reads, preview_and_wallet_posts=posts,
                            preview_and_wallet_methods=entry_calls, by_method=dict(methods),
                            other_rpc_calls=additional_calls, total_calls=calls, cap=cap,
                            max_separate_wave_calls_per_second=peak, peak_cap=peak_cap, gross_usage_usd=usd(cost)),
                cycle=dict(days=days,windows_per_day=windows_per_day,calls=cycle_calls,
                           rpc_usd=usd(cycle_calls*PER_CALL),other_usage_usd=usd(other_usage_microusd),
                           team_usage_usd=usd(usage),included_usd=included,base_usd=base,
                           estimated_team_bill_usd=None if failed else usd(base*MICRO+excess)),
                meter_comparison=meter, limits=limits,
                scope='One selected minute. No demonstrated overlap, retry or sustained capacity. '
                      'Null cap means unconfirmed. Separate waves exclude standalone peaks. '
                      'Null meter means no reconciliation. Check all other team usage. '
                      'Flat per-method estimate before discounts and tax. Excludes chain gas. '
                      'Check actual plan, meter, trace limits and latency independently.')


def main():
    parser = ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument('--plan', choices=TERMS, required=True)
    for key in ('direct-waves','approval-waves','additional-calls','other-usage-microusd'):
        parser.add_argument('--'+key,type=int,default=0)
    for key in ('minute-cap','peak-cap','meter-calls','meter-microusd'):
        parser.add_argument('--'+key,type=int)
    parser.add_argument('--windows-per-day',type=int,default=1)
    parser.add_argument('--days',type=int,default=30)
    for name in previews_tool.ENTRY_NAMES:
        parser.add_argument('--extra-'+name.replace('_','-'),type=int,default=0)
    options = vars(parser.parse_args())
    extra = {key:options.pop('extra_'+key) for key in previews_tool.ENTRY_NAMES}
    try:
        report = quote(workloads(),extra=extra,**options)
    except (OSError,ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps(report,indent=2,sort_keys=True))
    return int(bool(report['insufficient']))


if __name__ == '__main__':
    raise SystemExit(main())
