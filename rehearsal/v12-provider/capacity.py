"""Offline V12 plan sizing from pinned Ubuntu wallet workloads. No provider admission."""
import argparse
from hashlib import sha256
import json
from pathlib import Path


WORKLOAD = Path(__file__).resolve().parents[2] / 'evidence/v12-transport-20261213/RUNS.json'
DIGEST = '08fa5ff7a30f3d0291435070e654624889e0ced504e176c70197bf7e4ec97d8a'
WINDOWS = WORKLOAD.parents[1] / 'v12-windows-20261213/RUNS.json'
WINDOWS_DIGEST = 'dfa41fa9da3e727ece4e55f11f4083a445222fa0c2c7d80fd9ad2b96e749ee92'
INTEGRITY = WORKLOAD.parents[1] / 'v12-integrity-20261213/RUNS.json'
INTEGRITY_DIGEST = 'ea8c88f55e845cff5a0911a04faffeca7c24c41a4cc070ce52ce0f0748c3178e'
# NodeFlare's 2026-12-13 rate table, only for the methods in these two journeys.
# This is a comparable planning cost, never an invoice or another provider's rate.
CU = {'eth_blockNumber': 1, 'eth_chainId': 1, 'eth_getBlockByNumber': 2, 'eth_getCode': 2, 'eth_call': 5}


def workloads(raw, *, windows=False, integrity=False):
    if windows and integrity:
        raise ValueError('Choose one workload generation')
    expected = INTEGRITY_DIGEST if integrity else WINDOWS_DIGEST if windows else DIGEST
    if sha256(raw).hexdigest() != expected:
        raise ValueError('Reconcile the workload and source before using another receipt')
    return {k: v['observations'][4] for k, v in json.loads(raw).items()}


def size(row, *, age_ms=0, reserve_ms=0, posts_s=None, methods_s=None, daily_calls=None, batch_limit=None):
    if (any(type(x) is not int or x < 0 for x in (age_ms, reserve_ms)) or
            any(x is not None and (type(x) is not int or x < 0)
                for x in (posts_s, methods_s, daily_calls, batch_limit))):
        raise ValueError('Expected nonnegative integers')
    budget = 120_000 - age_ms - reserve_ms
    if budget <= 0:
        raise ValueError('No remaining snapshot time')
    # K1 lost one single-row batched chain check before the ledger saw it.
    # Include the observed attempt for capacity, without claiming it was billed.
    dropped = row['network']['interrupted_chain_posts']
    calls = row['calls']
    attempts = sum(calls.values()) + dropped
    posts = row['posts']
    clients = len(row['result']['clients'])
    # All scalar calls stay serial. Count both POSTs of each serial
    # group. The binding check remains separate for each of the 35 GETs.
    scalar = posts - row['batch_posts']
    groups = row['helper_groups']
    fixed = 2 * sum(groups.values())
    if 'anchor_pairs' in row:
        # Only the six-call account groups can overlap. K2's odd last
        # six-call group on each of 18 pages is followed by a four-call
        # serial tail. In K1 all six-call groups are paired. Each GET has
        # a separate opening and closing header pair outside these lanes.
        pages = clients * 18
        pairs, tail = divmod(groups['6'] // pages, 2)
        if (groups['6'] % pages or (pairs,tail) != ((27,1) if clients == 1 else (7,0))
                or sum(row['anchor_pairs'].values()) != 70 * clients):
            raise ValueError('Unexpected paired request plan')
        fixed += 2 * (70 * clients - 2 * pairs * pages)
    other = row['batch_posts'] - dropped - fixed
    if (row['stage'] != 'journeys' or row['result']['ok'] is not True or
            clients not in (1, 4) or set(calls) != set(CU) or other < 0):
        raise ValueError('Unexpected workload')
    # Optimistically pair all other groups and balance perfectly across
    # clients, ignoring retries, TLS setup, server work and queueing.
    slots = (2 * (scalar + fixed) + other + 2 * clients - 1) // (2 * clients)
    demand = {'posts_s': (1000 * posts + budget - 1) // budget,
              'methods_s': (1000 * attempts + budget - 1) // budget,
              'daily_calls': attempts, 'batch_limit': 16}
    limits = dict(posts_s=posts_s, methods_s=methods_s, daily_calls=daily_calls, batch_limit=batch_limit)
    return dict(available_ms=budget, accepted_methods=sum(calls.values()), attempted_methods=attempts,
                attempted_posts=posts, accepted_nodeflare_cu=sum(CU[k] * v for k, v in calls.items()),
                ideal_equal_cost_intervals=slots, equal_post_budget_us=1000 * budget // slots,
                minimum_for_one_run=demand,
                insufficient=[k for k, v in limits.items() if v is not None and v < demand[k]],
                unspecified=[k for k, v in limits.items() if v is None], provider_qualified=False)


PAIRED = WORKLOAD.parents[1] / 'popl-ingress-20261230/RUNS.json'
PAIRED_DIGEST = 'f955b29068cb8b0228642dbeae678462da4437dbf56241f7e266e04972cadfea'
ROOT = WORKLOAD.parents[2]


RELEASE = '31cc730dd4d064af5f12a7eb2b5512e9fa5f6d3a2939e69e4c21abc840b605a1'
MATURITY_RELEASE = 'bc1a9b27f58be1994c012d43322277f1ba0ceef16f380623c0cf31f4cd4648e4'
PRINCIPAL_RELEASE = 'f4d577c233e31456e2df301f13d8ba75a4527376751c77f005e85ddb28ed8c38'
ENTRY_BINDINGS_RELEASE = '6f571e6da92e1a14297929068f1e0b43f47a1ef764e5761968d58d4bbe4e49d5'
PREVIOUS_ENTRY_RELEASE = '0d640103d4208cd288b7c0173d95b5f8adbe2a30362b8cd678e00ae7f3544f05'
REUSE_RELEASE = 'abf010800a5da1ce1095565e44e03efa19a38aa97bfdf275672638bdf4eadebc'
GROUPED_RELEASE = 'f6b0ce00fb759fb502724be763a3cbc4c98e7739e008a8a43611a153cafca4b0'
SCALAR_RELEASE = 'e7095a922d1aa29582e4f4dfcc35ceb51a69aa30e3c0dd6e40f93f03e1b83be6'


def scalar_baseline():
    """Authenticate today's tree, then prove the exact scope of the older measurements.

    Preserve the intervening keeper and principal scopes. Never present
    historical mixed receipts as a measurement of grouped entry workers.
    """
    raw = (ROOT / 'release/popl.json').read_bytes()
    if sha256(raw).hexdigest() != RELEASE:
        raise ValueError('Review the current PoPL manifest before sizing')
    baseline = json.loads(raw)
    pins = baseline['service_sha256']
    for name, pin in pins.items():
        with (ROOT/name).open('rb') as f:
            if sha256(f.read(1048577)).hexdigest() != pin or f.read(1):
                raise ValueError('Service source mismatch')
    # Reconstruct the verified maturity release before the earlier source scopes.
    baseline['keeper_sha256'] = '5214f1719e1cb9a5a566f8d1ecdc2de3cb4401ac3a0adb32ce5834f4fad3fc08'
    del pins['evidence/v12-keeper-wakeup-20261231/INDEX.json']
    pins['evidence/v12-keeper-maturity-20261231/INDEX.json'] = 'a345b5e7b8fc9204bbdf812b695dddfe3f7c6cd3859b4a78433636010812c340'
    pins['keeper/health.py'] = 'a36559b1c2c592645f1881fecb67e5095ce132867ba7f4acac5c1cef29188acb'
    pins['keeper/monitor.py'] = 'a1a3184ecb40a4b92c9dccfe0ef23e129d4056d458bbe94c4d1b82ef73612a38'
    pins['scripts/check-guarded-v12-consumers.py'] = '19b8ac65ca7eac0181624c011a9677bc089536353770a86e099baa5ff7fdb7a8'
    pins['rehearsal/v12-keeper/verify.py'] = '31f5fed6b46b0a8da080fcdcc2b8eac9deecb13aa766cc784928628add6b97a5'
    baseline['service_sha256'] = pins = dict(sorted(pins.items()))
    if sha256((json.dumps(baseline, indent=2)+'\n').encode()).hexdigest() != MATURITY_RELEASE:
        raise ValueError('Unreviewed change outside keeper wakeup and health')
    # Undo exactly the observation-boundary change in memory. All source
    # checks above use the current manifest, including both keeper controls.
    baseline['keeper_sha256'] = 'e56d75b5fe036492986aaf85025b90c5828d2f454ea04bf08590b7ba8eebe437'
    del pins['evidence/v12-keeper-maturity-20261231/INDEX.json']
    pins['evidence/v12-keeper-faults-20261214/INDEX.json'] = 'a37f80abb2373d8a692a6b765efd52e3258cf7adb8011e6094346503a9a40788'
    pins['keeper/monitor.py'] = 'eaf195c27fa428aaec48e60e78e6d8cb3e282a982f2f8d52ee790bb8a321557c'
    pins['keeper/health.py'] = '5bfdf6efb3ea0e7941efc42dcdf515ecf6083073002d88b98e19cf93a1c9c203'
    pins['scripts/check-guarded-v12-consumers.py'] = '6d2ffa44b2dc2b7c022b3d785d85b8f6a06c89d62cafb8fcbc843bd16b812ccd'
    pins['rehearsal/v12-keeper/verify.py'] = 'b9c7d016cc5ded49d6a1e7bfecff9cc0a66aec8286b3cbf9c0d4ee73d56788a7'
    baseline['service_sha256'] = pins = dict(sorted(pins.items()))
    if sha256((json.dumps(baseline, indent=2)+'\n').encode()).hexdigest() != PRINCIPAL_RELEASE:
        raise ValueError('Unreviewed change outside observation timing')
    # Authenticate the two operator-only changes before comparing earlier Entry measurements.
    pins['scripts/reconcile-principal.py'] = 'a1361fc1adeeff1cb2de8502bd753bd619d6f2aee0c87acf0f763bb28aea9def'
    pins['zzz_ops/management_base.py'] = '029c275f5ccebd3f542404816618daba8d24836df4dbce5678ef3ad1d1e04b9f'
    if sha256((json.dumps(baseline, indent=2)+'\n').encode()).hexdigest() != ENTRY_BINDINGS_RELEASE:
        raise ValueError('Unreviewed change outside principal recovery')
    # Prove the exact prior Ubuntu scope without relabeling its receipts.
    for name in ('frontend_api/entry_binding_batch.py', 'frontend_api/read_batch/WalletEntryBatch.sol',
                 'frontend_api/read_batch/WalletEntryBatch.json'):
        del pins[name]
    pins['frontend_api/activation.py'] = '9acaa1155c0e0d4de237ae2cb6e75653cddf4fa6cf659915ec774d00fc484be3'
    pins['frontend_api/activation_config.py'] = '2f3844c861600ac7ef55fb524228e61261e80dc7806b294df1012d2068ee5579'
    pins['frontend_api/entry_rpc_batch.py'] = '04bfe915c97569a83242f1dfe457072ee20a1cd0fe71c045e7df8c10db00d4e9'
    if sha256((json.dumps(baseline, indent=2)+'\n').encode()).hexdigest() != PREVIOUS_ENTRY_RELEASE:
        raise ValueError('Unreviewed change outside the Entry binding proof delta')
    pins['frontend_api/activation.py'] = 'ae86eb97423f6c41eb86e5c60a017372c9eea5edd40d1c262ffc67af65e1d555'
    pins['frontend_api/entry_rpc_batch.py'] = '2c82917d6ddd7aba9ed86a6047930e2ac185329173ac03da922c773b35de7e35'
    if sha256((json.dumps(baseline, indent=2)+'\n').encode()).hexdigest() != REUSE_RELEASE:
        raise ValueError('Unreviewed change outside the grouped proof delta')
    # The first grouped measurements predate request-local Entry connections.
    pins['frontend_api/activation.py'] = 'b8ab2730409b2337ce3f0e20470cf958d7833606dbc833132b7efdc4b8a717bd'
    pins['frontend_api/activation_config.py'] = '4b861fde1c87692a5396eec10fe9b502fde86e363faeb51a0a78b6f15e70ef12'
    if sha256((json.dumps(baseline, indent=2)+'\n').encode()).hexdigest() != GROUPED_RELEASE:
        raise ValueError('Unreviewed change outside the Entry transport delta')
    del pins['frontend_api/entry_rpc_batch.py']
    pins['frontend_api/activation.py'] = '5a60fae14b7cfd67239671ab08f53e7ff170517c0067a8ea526ffa6993d1b4f8'
    pins['frontend_api/activation_config.py'] = 'b8b01117a5d5dcdfd4670c4ae75fa86595c8ebf8fd681d00f10ba8d4d764ff99'
    if sha256((json.dumps(baseline, indent=2)+'\n').encode()).hexdigest() != SCALAR_RELEASE:
        raise ValueError('Unreviewed change outside the entry delta')
    return baseline


def paired_workloads(raw):
    """Use actual wire attempts at the private provider. Do not infer them from GET counts."""
    if sha256(raw).hexdigest() != PAIRED_DIGEST:
        raise ValueError('Review the exact paired wallet receipts')
    evidence = json.loads(raw)
    # POST validators are outside this GET-only measurement. Retain the
    # original full manifest digest in RUNS for historical attribution.
    release = scalar_baseline()
    for name in ('prepare.js', 'claims.js'):
        del release['website_sha256'][name]
    scope = json.dumps(release, sort_keys=True, separators=(',', ':')).encode()
    if sha256(scope).hexdigest() != evidence['pins']['reader_scope']:
        raise ValueError('Reader changed. Review measurements before reuse')
    for name in ('config/nginx/popl-api-common.conf',
                 'config/nginx/popl-api-http.conf', 'config/nginx/popl-api-locations.conf',
                 'config/nginx/popl-api-prefixed-locations.conf'):
        if sha256((ROOT / name).read_bytes()).hexdigest() != evidence['pins'][name]:
            raise ValueError('Release or ingress changed. Review measurements before reuse')
    rows = {}
    for key, clients in (('single', 1), ('four', 4)):
        events = evidence[key]
        wave, cleanup, final = events[-3:]
        if (wave['stage'] != 'wave' or wave['profile'] != key or cleanup['stage'] != 'cleanup'
                or not cleanup['empty'] or cleanup['code'] != 0 or any(cleanup['memory']['events'].values())
                or not final['passed'] or wave['http'] != {'200': 27*clients}
                or wave['age'] >= 120 or wave['duration'] >= 120 or wave['network_errors']
                or len(wave['clients']) != clients or wave['max_batch'] > 16
                or set(wave['calls']) != set(CU) or wave['interrupted'] != int(key == 'four')
                or sum(wave['calls'].values()) + wave['interrupted'] != wave['methods']):
            raise ValueError('Incomplete workload')
        for wallet in wave['clients']:
            if [wallet[k] for k in ('stage','count','raw_getters','pages','cards','descriptors',
                                    'history_seconds','successes')] != [
                    'finished', 1000//clients, 602, 17, 8, 66, 86400, 27]:
                raise ValueError('Incomplete wallet')
        rows[key] = wave
    return rows


def compare(rows, *, single_runs=1, four_runs=1, age_ms=0, reserve_ms=0, posts_s=None, methods_s=None,
            daily_calls=None, batch_limit=None, peak_posts=None, peak_methods=None):
    """Single and four-client waves are separate. Overlapping traffic needs a separate review."""
    limits = dict(posts_s=posts_s, methods_s=methods_s, daily_calls=daily_calls,
                  batch_limit=batch_limit, peak_posts=peak_posts, peak_methods=peak_methods)
    counts = dict(single=single_runs, four=four_runs)
    if (not any(counts.values()) or
            any(type(n) is not int or n < 0 for n in (age_ms, reserve_ms, *counts.values())) or
            any(n is not None and (type(n) is not int or n < 0) for n in limits.values())):
        raise ValueError('Expected nonnegative integers and at least one selected run')
    budget = 120_000 - age_ms - reserve_ms
    if budget <= 0:
        raise ValueError('No remaining snapshot time')
    # Use integer arithmetic. These rates are optimistic averages, excluding
    # extra traffic. A matching average cannot establish burst tolerance.
    def rate(n):
        return (n*1000 + budget - 1)//budget
    selected = {}
    for key, count in counts.items():
        if not count:
            continue
        r = rows[key]
        selected[key] = dict(runs=count, wallets_per_run=len(r['clients']),
            attempted_methods=r['methods'], accepted_methods=sum(r['calls'].values()),
            attempted_posts=r['posts'], interrupted_preflights=r['interrupted'],
            minimum_methods_s=rate(r['methods']), minimum_posts_s=rate(r['posts']),
            observed_peak_methods=r['method_peak'], observed_peak_posts=r['post_peak'],
            measured_max_batch=r['max_batch'])
    def largest(field):
        return max(info[field] for info in selected.values())
    def total(field):
        return sum(info[field]*info['runs'] for info in selected.values())
    demand = dict(posts_s=largest('minimum_posts_s'), methods_s=largest('minimum_methods_s'),
                  daily_calls=total('attempted_methods'), batch_limit=16,
                  peak_posts=largest('observed_peak_posts'), peak_methods=largest('observed_peak_methods'))
    short = [k for k, v in limits.items() if v is not None and v < demand[k]]
    # Even on a zero-latency connection the 27th GET cannot start earlier.
    if budget <= 26_000:
        short.append('browser_pacing')
    return dict(available_ms=budget,workloads=selected,planned_posts=total('attempted_posts'),
                comparison=demand,insufficient=short,unspecified=[k for k,v in limits.items() if v is None],
                provider_qualified=False,
                scope='Nonoverlapping waves, separate client IPs. Peaks are observed rolling seconds on synthetic RPC.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--age-ms', type=int, default=0, help='Initial confirmed snapshot age')
    parser.add_argument('--reserve-ms', type=int, default=0, help='Reserve for processing and other delays')
    for key in ('posts-s', 'methods-s', 'daily-calls', 'batch-limit'):
        parser.add_argument('--'+key, type=int, help='Optional comparable capacity for this workload')
    profile = parser.add_mutually_exclusive_group()
    profile.add_argument('--previous', action='store_true', help='Archived K2/K1 comparison only')
    profile.add_argument('--windows', action='store_true', help='Archived W2/W1 comparison only')
    profile.add_argument('--integrity', action='store_true', help='Archived A2/A1 comparison only')
    for key in ('single-runs', 'four-runs'):
        parser.add_argument('--'+key, type=int, help='Paired runs in this quota day (default 1)')
    for key in ('peak-posts','peak-methods'):
        parser.add_argument('--'+key, type=int, help='Compare the observed rolling one-second peak')
    args = vars(parser.parse_args())
    previous, windows, integrity = (args.pop(k) for k in ('previous','windows','integrity'))
    archive = previous or windows or integrity
    optional = {k:args.pop(k) for k in ('single_runs','four_runs','peak_posts','peak_methods')}
    if archive and any(v is not None for v in optional.values()):
        parser.error('Run counts and peak limits require the paired workload')
    try:
        if archive:
            path = WORKLOAD if previous else WINDOWS if windows else INTEGRITY
            with path.open('rb') as fixture:
                runs = workloads(fixture.read(65537), windows=windows, integrity=integrity)
            report = {name: size(row, **args) for name, row in runs.items()}
            rejected = any(r['insufficient'] for r in report.values())
        else:
            with PAIRED.open('rb') as fixture:
                runs = paired_workloads(fixture.read(65537))
            report = compare(runs, **args, **{k:v for k,v in optional.items() if v is not None})
            rejected = bool(report['insufficient'])
    except (OSError, ValueError) as error:
        parser.error(str(error))
    print(json.dumps(report, indent=2))
    return int(rejected)


if __name__ == '__main__':
    raise SystemExit(main())
