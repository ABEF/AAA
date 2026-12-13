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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--age-ms', type=int, default=0, help='Initial confirmed snapshot age')
    parser.add_argument('--reserve-ms', type=int, default=0, help='Reserve for processing and other delays')
    for key in ('posts-s', 'methods-s', 'daily-calls', 'batch-limit'):
        parser.add_argument('--'+key, type=int, help='Optional comparable capacity for this workload')
    profile = parser.add_mutually_exclusive_group()
    profile.add_argument('--previous', action='store_true', help='Size the archived K2/K1 comparison instead')
    profile.add_argument('--windows', action='store_true', help='Size the archived W2/W1 comparison instead')
    args = parser.parse_args()
    previous = vars(args).pop('previous')
    windows = vars(args).pop('windows')
    path = WORKLOAD if previous else WINDOWS if windows else INTEGRITY
    try:
        with path.open('rb') as fixture:
            runs = workloads(fixture.read(65537), windows=windows, integrity=not (previous or windows))
        report = {name: size(row, **vars(args)) for name, row in runs.items()}
    except (OSError, ValueError) as error:
        parser.error(str(error))
    print(json.dumps(report, indent=2))
    return int(any(r['insufficient'] for r in report.values()))


if __name__ == '__main__':
    raise SystemExit(main())
