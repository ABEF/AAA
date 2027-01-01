"""Compare two verified RC1 alert snapshots with independently retained local receipts.

Offline only. Run the normal package and freshness checks first. This tool
never acknowledges an event or loads policy, journal, signer or service files.
"""
import argparse
import hashlib
import json
from pathlib import Path
import runpy
import sys

LOADER = '75afd5b0c2bd5371207e240a8a9995049a544832f83e248133983fb22e51a737'
LIMIT = 1 << 20


class Review(Exception):
    """Fixed stop reason, never an input or a path."""


def require(condition):
    if not condition:
        raise ValueError('Invalid private input')


def check(condition, reason):
    if not condition:
        raise Review(reason)


def pinned(path, expected, limit=LIMIT):
    require(path.is_file() and not path.is_symlink())
    with path.open('rb') as stream:
        raw = stream.read(limit + 1)
    require(0 < len(raw) <= limit and hashlib.sha256(raw).hexdigest() == expected)
    return raw


def load(capsule):
    loader = Path(__file__).with_name('rc_proof.py')
    pinned(loader, LOADER, 65536)
    runpy.run_path(str(loader))['load'](capsule.resolve(strict=True))


def snapshot(folder, pin, marker, sources):
    """Extract only the alert record bound by a separately verified sidecar manifest."""
    from keeper import alerts, sidecar_recovery as side
    require(folder.is_dir() and not folder.is_symlink())
    m = alerts._decode(pinned(folder/'manifest.json', pin))
    require(set(m) == side.MANIFEST_FIELDS and type(m['schema']) is int and m['schema'] == 1
            and m['kind'] == 'popl-keeper-sidecar-recovery' and m['scope'] == side.SCOPE
            and all(m[k] is v for k, v in side.FLAGS.items()))
    alerts._uint(m['created_at'])
    require(m['identity']['v12_identity'] == marker and m['identity']['keeper_release'] == 12
            and m['identity']['chain_id'] == 4663 and m['source_files_sha256'] == sources
            and m['producer_files_sha256'] == {k: sources[k] for k in side.PRODUCER_FILES})
    require(type(m['files']) is list and [row['path'] for row in m['files']] == list(side.PAYLOADS))
    row = next(item for item in m['files'] if item['path'] == 'alert-state.json')
    raw = pinned(folder/'alert-state.json', row['sha256'], alerts.MAX_STATE_BYTES)
    require(type(row['bytes']) is int and len(raw) == row['bytes'])
    state = side._observer(raw, v12_identity=marker)
    require(alerts._json(m['observer_summary']) == alerts._json(side._summary(state)))
    check(state['last_observed_at'] <= m['created_at'], 'observer_clock_ahead')
    return m, state


def queued(state):
    """Only acknowledged front entries can disappear from the durable queue."""
    events = state['outbox']
    first = state['sequence'] - len(events) + 1
    check(first >= 1, 'queue_sequence')
    check(len(set(state['active'].values())) == len(state['active'])
          and len(state['active']) <= state['sequence'], 'invalid_incidents')
    previous = 0
    known = {}
    for j, event in enumerate(events, first):
        check(event['sequence'] == j, 'queue_hole')
        check(event['scope_sha256'] == state['scope_sha256'], 'queue_scope_changed')
        check(previous <= event['observed_at'] <= state['last_observed_at'], 'queue_clock')
        previous = event['observed_at']
        reason = event['reason_code']
        if reason in known:
            check((known[reason] is None) == (event['type'] == 'incident'), 'queue_transition')
        known[reason] = event['event_id'] if event['type'] == 'incident' else None
    check(all(state['active'].get(k) == v for k, v in known.items()), 'queued_incident_state')
    return {e['sequence']: e for e in events}


def compare(before, after, record):
    """Replay the contiguous suffix from the earlier acknowledged prefix.

    Event IDs omit observation time. An accepted retry must match the complete
    event body. A lost acknowledgement can leave the queue head at the receiver.
    """
    from keeper import alerts
    b, a = before, after
    check(0 < b['last_observed_at'] <= a['last_observed_at'], 'observation_time')
    check(b['scope_sha256'] and a['scope_sha256'] == b['scope_sha256'], 'observer_scope')
    check(b['sequence'] <= a['sequence'], 'sequence_retreat')
    prior, current = queued(b), queued(a)
    start, end = b['sequence'] - len(prior), a['sequence'] - len(current)
    check(start <= end, 'acknowledged_prefix_retreat')
    for k in ('accepted_before', 'accepted_through'):
        alerts._uint(record[k])
    check(record['accepted_before'] == start, 'receiver_start')
    deliveries = record['deliveries']
    require(type(deliveries) is list and len(deliveries) <= 2 * alerts.MAX_OUTBOX)
    accepted = {}
    last = start
    for row in deliveries:
        require(type(row) is dict and set(row) == {'event', 'ack'})
        event, ack = row['event'], row['ack']
        alerts._event_valid(event)
        require(type(ack) is dict and set(ack) == {'event_id', 'accepted'}
                and ack['event_id'] == event['event_id'] and ack['accepted'] is True)
        seq = event['sequence']
        check(event['scope_sha256'] == b['scope_sha256'], 'receiver_scope')
        if seq == last and last in accepted:
            check(accepted[last] == event, 'conflicting_retry')
            continue
        check(seq == last + 1, 'receiver_gap')
        accepted[seq] = event
        last = seq
    check(record['accepted_through'] == last, 'receiver_end')
    check(last >= end, 'missing_acceptance')
    check(last <= a['sequence'] and last <= end + 1, 'receiver_ahead')
    # Never iterate an input-controlled sequence span. It must fit the union
    # of at most 128 accepted records and 64 still queued events.
    stream = dict(accepted)
    for seq, event in current.items():
        check(seq not in stream or stream[seq] == event, 'queued_retry_changed')
        stream[seq] = event
    check(len(stream) == a['sequence'] - start, 'incomplete_history')
    check(all(stream.get(seq) == event for seq, event in prior.items()), 'prior_event_changed')

    active = dict(b['active'])
    observed = b['last_observed_at']
    closing = []
    for seq in sorted(stream):
        if seq <= b['sequence']:
            continue
        e = stream[seq]
        check(observed <= e['observed_at'] <= a['last_observed_at'], 'event_time')
        # A healthy poll clears every incident in sorted order in one save.
        if closing:
            check(observed == e['observed_at'] and e['type'] == 'recovery', 'partial_recovery')
        observed = e['observed_at']
        code = e['reason_code']
        if e['type'] == 'incident':
            check(code not in active, 'duplicate_incident')
            active[code] = e['event_id']
        else:
            check(code in active, 'unmatched_recovery')
            if not closing:
                closing = sorted(active, reverse=True)
            check(code == closing.pop(), 'recovery_order')
            del active[code]
    check(not closing, 'partial_recovery')
    check(active == a['active'], 'active_incidents_changed')
    if b['pending'] is not None:
        check(a['pending'] is not None and
              a['pending']['intent_sha256'] == b['pending']['intent_sha256'], 'reconcile_pending_change')
        check(a['pending']['first_seen'] == b['pending']['first_seen'], 'pending_clock_changed')
    status = ('acknowledgement_uncommitted' if last > end else
              'queued_events' if current else 'active_incidents' if active else
              'pending_intent' if a['pending'] else 'records_match')
    return dict(result=status, accepted=len(accepted), exact_retries=len(deliveries)-len(accepted),
                queued=len(current), active=len(active), pending=a['pending'] is not None)


def inspect(args):
    from keeper import alerts, v12_profile
    record = alerts._decode(pinned(args.receipts, args.receipts_sha256))
    require(set(record) == {'schema', 'v12_identity', 'before_manifest_sha256', 'after_manifest_sha256',
                            'accepted_before', 'accepted_through', 'deliveries'}
            and type(record['schema']) is int and record['schema'] == 1)
    marker = record['v12_identity']
    require(alerts._hex(marker) and int(marker, 16) and args.before.resolve() != args.after.resolve())
    sources = v12_profile.source_hashes()
    pairs = [snapshot(folder, record[key + '_manifest_sha256'], marker, sources)
             for folder, key in ((args.before, 'before'), (args.after, 'after'))]
    (m, b), (n, a) = pairs
    for key in ('policy_sha256', 'configuration_raw_sha256', 'identity', 'original_paths'):
        check(alerts._json(m[key]) == alerts._json(n[key]), 'sidecar_identity_changed')
    check(m['created_at'] <= n['created_at'], 'capture_time_retreat')
    return compare(b, a, record)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, 'Invalid arguments. See --help for the file interface.\n')


def main(argv=None):
    cli = Parser(description=__doc__, allow_abbrev=False)
    for option in ('capsule', 'before', 'after', 'receipts'):
        cli.add_argument('--' + option, type=Path, required=True)
    cli.add_argument('--receipts-sha256', required=True)
    args = cli.parse_args(argv)
    try:
        load(args.capsule)
        result = inspect(args)
    except Review as stop:
        result = {'result': str(stop)}
    except Exception:
        print('Invalid release, file, pin or receipt. Preserve original evidence.', file=sys.stderr)
        return 1
    print(json.dumps(dict(result, offline_only=True, package_verified=False, receiver_authenticated=False,
                          readiness_approved=False, restart_authorized=False), sort_keys=True))
    return 0 if result['result'] == 'records_match' else 2


if __name__ == '__main__':
    sys.exit(main())
