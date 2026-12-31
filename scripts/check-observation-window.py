"""Read a V12 keeper review. Flag observation gas estimates that can cross a timing boundary."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys


def require(ok):
    if not ok:
        raise ValueError('incomplete or inconsistent timing evidence')


def unique(items):
    result = dict(items)
    require(len(items) == len(result))
    return result


def timestamp(n):
    require(type(n) is int and 0 < n < 2**64)
    return n


def analyze(report, bucket, through):
    require(type(report['schema']) is int and report['schema'] == 1 and report['ok'] is True and report['read_only'] is True
            and report['production_approved'] is False and report['keeper_service_approved'] is False
            and report['scope'] == 'v12_read_only_no_journal' and report['kind'] == 'keeper_operation_review'
            and report['journal']['available'] is False)
    profile = report['profile']
    require((profile['canonical_schema'], profile['protocol_policy_version'], profile['accounting_version'],
             profile['rebalance_confirmation_version'], profile['maintenance_policy_version']) == (12, 2, 7, 3, 3))
    anchor = report['provenance']
    now = timestamp(anchor['timestamp'])
    require(now < timestamp(through) and anchor['eip1898_require_canonical'] is True
            and anchor['finality'] == 'latest_canonical_only'
            and re.fullmatch('0x[0-9a-f]{64}', anchor['hash']) and int(anchor['hash'], 16)
            and type(anchor['number']) is int and 0 <= anchor['number'] < 2**64
            and type(bucket) is int and 0 < bucket < 2**256)
    rows = [r for r in report['operations'] if r['operation'] == 'rebalance' and r['bucket_id'] == str(bucket)]
    require(len(rows) == 1)
    checks = rows[0]['checks']
    require(checks['confirmation']['available'] is True)
    v = checks['confirmation']['value']
    require(all(type(v[field]) is int for field in ('version', 'block_number', 'block_timestamp',
            'side', 'physical_threshold_side', 'reference_threshold_side', 'exit_side', 'observation_side',
            'recorded_side', 'first_observed_at', 'last_observed_at', 'observation_expires_at',
            'earliest_confirmation_at', 'max_observation_gap_seconds')))
    require((v['block_timestamp'], v['block_hash'], v['block_number']) == (now, anchor['hash'], anchor['number'])
            and v['version'] == 3 and v['configured'] is True and v['manual'] is False
            and v['manual_range_exception'] is False and v['record_matches_condition'] is True
            and v['reference_exit_required'] is True and v['side'] in (1, 2)
            and v['physical_threshold_side'] == v['reference_threshold_side'] == v['exit_side']
            == v['side'] == v['observation_side'] == v['recorded_side']
            and v['observation_identity'] == v['identity'] == v['recorded_identity'] == v['condition_identity']
            and re.fullmatch('0x[0-9a-f]{64}', v['identity']) and int(v['identity'], 16))
    duration, gap = timestamp(v['duration_seconds']), timestamp(v['maximum_gap_seconds'])
    first, last = timestamp(v['first_seen']), timestamp(v['last_seen'])
    maturity, expires = first + duration, last + gap
    unlock = timestamp(v['earliest_cooldown_at'])
    require(60 <= duration <= 604800 and 240 <= gap == v['max_observation_gap_seconds'] <= duration // 2
            and first <= last <= now <= expires and v['first_observed_at'] == first
            and v['last_observed_at'] == last and v['earliest_confirmation_at'] == maturity
            and v['observation_expires_at'] == expires and checks['hard_interval']['earliest_at'] == unlock
            and v['sampled_mature'] is (now >= maturity) and v['cooldown_elapsed'] is (now >= unlock)
            and v['ready_at_snapshot'] is (now >= max(maturity, unlock)) and v['ready'] is v['ready_at_snapshot'])
    # Expiry is inclusive. At the very next second observe() would restart.
    points = {'cooldown': unlock, 'sample_restart': expires + 1}
    if maturity <= expires:
        points['maturity'] = maturity
    changes = {name: at for name, at in points.items() if now < at <= through}
    return dict(bucket_id=str(bucket), height=anchor['number'], block_hash=anchor['hash'], observed_at=now,
                inclusion_through=through, maturity_at=maturity, needs_renewal_before_maturity=maturity > expires,
                cooldown_at=unlock, last_valid_second=expires,
                boundaries=changes, estimate_scope='crosses_timing_boundary' if changes else 'same_timing_interval_only',
                ready_for_submission=False, production_approved=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument('--review', type=Path, required=True)
    parser.add_argument('--bucket', type=int, required=True)
    parser.add_argument('--through', type=int, required=True, help='Latest modeled inclusion, Unix seconds inclusive')
    args = parser.parse_args()
    try:
        cap = 1024 * 1024
        require(args.review.is_file() and not args.review.is_symlink())
        with args.review.open('rb') as stream:
            raw = stream.read(cap + 1)
        require(len(raw) <= cap)
        report = json.loads(raw.decode('utf-8-sig'), object_pairs_hook=unique)
        result = analyze(report, args.bucket, args.through)
        result['review_sha256'] = hashlib.sha256(raw).hexdigest()
    except Exception:
        print('Timing unavailable. Require a fresh V12 review with a matching ordinary window.', file=sys.stderr)
        return 1
    print(json.dumps(result, sort_keys=True))
    return 2 if result['boundaries'] else 0


if __name__ == '__main__':
    sys.exit(main())
