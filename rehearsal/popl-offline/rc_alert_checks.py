"""Synthetic RC1 alert extracts and one short-lived loopback acknowledgement receiver."""
from argparse import ArgumentParser
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import runpy
import socket
import subprocess
import sys
import threading

HERE = Path(__file__).resolve().parent
FIXTURE = '2cf7b81cdd9f9ba0c7c86eab3be0520f03fcd80ff76e51fc36aaa33ce5814381'


def need(value, message):
    if not value:
        raise ValueError(message)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(path, value):
    with path.open('xb') as f:
        f.write(json.dumps(value, sort_keys=True, separators=(',', ':')).encode('ascii'))
    return sha(path)


def observe_delivery(alerts, events):
    """Simulate an accepted event with a lost reply. Verify the exact retry on the wire."""
    deliveries = []
    errors = []
    attempts = [events[0], *events]
    expected = [alerts._json(event) for event in attempts]
    with socket.socket() as listener:
        listener.bind(('127.0.0.1', 0))
        port = listener.getsockname()[1]
        listener.listen(1)
        listener.settimeout(4)

        def receive():
            try:
                for i, body in enumerate(expected):
                    sock, peer = listener.accept()
                    with sock:
                        sock.settimeout(2)
                        need(peer[0] == '127.0.0.1', 'Unexpected peer')
                        request = (b'POST /alerts HTTP/1.1\r\nHost: 127.0.0.1:' + str(port).encode() +
                                   b'\r\nContent-Type: application/json\r\nConnection: close\r\nContent-Length: ' +
                                   str(len(body)).encode() + b'\r\n\r\n' + body)
                        data = bytearray()
                        while len(data) < len(request):
                            part = sock.recv(len(request) - len(data))
                            need(part, 'Incomplete request')
                            data.extend(part)
                        need(data == request, 'Alert wire changed')
                        event = json.loads(body)
                        ack = {'accepted': True, 'event_id': event['event_id']}
                        deliveries.append(dict(event=event, ack=ack))
                        if i:
                            encoded = alerts._json(ack)
                            sock.sendall(b'HTTP/1.1 200 OK\r\nContent-Length: ' +
                                         str(len(encoded)).encode() + b'\r\n\r\n' + encoded)
            except Exception:
                errors.append('Receiver failure')

        worker = threading.Thread(target=receive, daemon=True)
        worker.start()
        try:
            budget = alerts._Budget(12)
            try:
                alerts._deliver(port, attempts[0], budget)
            except alerts.AlertRefusal:
                pass
            else:
                raise ValueError('Accepted dropped response')
            for item in attempts[1:]:
                alerts._deliver(port, item, budget)
        finally:
            worker.join(6)
        need(not worker.is_alive() and not errors and len(deliveries) == len(attempts), 'Receiver')
    return deliveries


def run(output):
    fixture = HERE/'rc_kept.py'
    tool = HERE/'rc_alert_reconcile.py'
    need(sha(fixture) == FIXTURE, 'Fixture source')
    harness = runpy.run_path(str(fixture))
    output.mkdir(exist_ok=False, mode=0o700)
    cfg, _, _ = harness['fixture'](output)
    from keeper import alerts, sidecar_recovery as side, v12_profile
    sources = v12_profile.source_hashes()
    identity = v12_profile.UnsignedRelease(cfg, sources).identity
    scope = hashlib.sha256(b'synthetic observer scope').hexdigest()
    marker = identity['v12_identity']
    checker = runpy.run_path(str(tool))
    code = checker['compare']

    def event(seq, kind, reason, stamp):
        return dict(schema=1, sequence=seq, observed_at=stamp, type=kind, reason_code=reason,
                    scope_sha256=scope, event_id=alerts._digest([1,scope,seq,kind,reason]),
                    unsigned=True, readiness_approved=False)

    def state(seq, at, active, outbox, pending=None):
        value = dict(schema=1, sequence=seq, last_observed_at=at, scope_sha256=scope, pending=pending,
                     v12_identity=marker, active=active, outbox=outbox)
        return side._observer(alerts._json(value), v12_identity=marker)

    def extract(key, data):
        # Only the portable alert projection. No POSIX scheduler or restore package is created.
        folder = output/key
        folder.mkdir(mode=0o700)
        state_file = folder/'alert-state.json'
        digest = write(state_file, data)
        rows = [dict(path=n, bytes=state_file.stat().st_size if n == 'alert-state.json' else 1,
                     sha256=digest if n == 'alert-state.json' else '3'*64) for n in side.PAYLOADS]
        return write(folder/'manifest.json', dict(schema=1, kind='popl-keeper-sidecar-recovery',
                     created_at=data['last_observed_at']+1, policy_sha256='1'*64,
                     configuration_raw_sha256='2'*64, identity=identity, source_files_sha256=sources,
                     producer_files_sha256={k:sources[k] for k in side.PRODUCER_FILES},
                     original_paths={'scheduler_directory':'/synthetic/scheduler',
                                     'alert_directory':'/synthetic/alerts','backup_directory':'/synthetic/backups'},
                     files=rows, observer_summary=side._summary(data), scope=side.SCOPE, **side.FLAGS))

    def pair(e):
        return dict(event=e, ack=dict(accepted=True, event_id=e['event_id']))

    e1 = event(3, 'incident', 'health_stale', 500)
    e2 = event(4, 'incident', 'backup_stale', 505)
    recovered = [event(i, 'recovery', key, 510) for i, key in enumerate(('backup_stale', 'health_stale'), 5)]
    # Two earlier acknowledged events form one closed incident.
    old = state(3, 500, {'health_stale':e1['event_id']}, [e1])
    new = state(6, 510, {}, [])
    log = observe_delivery(alerts, [e1,e2,*recovered])
    original = extract('before',old)
    final = extract('after',new)
    rec = dict(schema=1, v12_identity=marker, before_manifest_sha256=original, after_manifest_sha256=final,
               accepted_before=2, accepted_through=6, deliveries=log)
    need(code(old,new,rec) == dict(result='records_match',accepted=4,exact_retries=1,queued=0,active=0,
                                  pending=False), 'Retry should match once')
    failures = []
    stops = []

    def refuse(label, expected, work):
        try:
            work()
        except checker['Review'] as exc:
            need(str(exc)==expected, 'Wrong review condition for '+label)
        except (ValueError, alerts.AlertRefusal):
            need(expected == 'invalid', 'Wrong rejection for '+label)
        else:
            raise ValueError('Unexpected match for '+label)
        failures.append(label)

    def stop(label, status, a, b, record):
        need(code(a,b,record)['result'] == status, 'Wrong outcome for '+label)
        stops.append(label)

    early = dict(rec, deliveries=log[:1], accepted_through=3)
    stop('accepted reply lost', 'acknowledgement_uncommitted', old,old,early)
    stop('not delivered', 'queued_events', old,old,dict(rec,deliveries=[],accepted_through=2))
    drained = dict(old,outbox=[])
    stop('incident remains', 'active_incidents', old,drained,early)
    pending = dict(intent_sha256='5'*64,first_seen=505)
    stop('pending survives', 'pending_intent', old,dict(new,pending=pending),rec)
    with_pending = dict(old,pending=dict(pending,first_seen=499))
    refuse('pending timestamp reset','pending_clock_changed',
           lambda:code(with_pending,dict(new,pending=pending),rec))
    refuse('pending dropped','reconcile_pending_change',lambda:code(with_pending,new,rec))
    refuse('receipt missing','missing_acceptance',lambda:code(old,new,early))
    refuse('remote later than restored view','receiver_ahead',lambda:code(old,old,rec))
    refuse('duplicate id changed time','conflicting_retry',lambda:code(old,new,
           dict(rec,deliveries=[log[0],pair(dict(e1,observed_at=499)),*log[2:]])))
    refuse('old event rewritten','prior_event_changed',lambda:code(old,new,
           dict(rec,deliveries=[pair(dict(e1,observed_at=499)),*log[2:]])))
    refuse('different payload still queued','queued_retry_changed',lambda:code(old,old,
           dict(early,deliveries=[pair(dict(e1,observed_at=499))])))
    refuse('invalid acceptance','invalid',lambda:code(old,new,
           dict(rec,deliveries=[dict(log[0],ack=dict(log[0]['ack'],accepted=1))])))
    refuse('scope change','observer_scope',lambda:code(old,dict(new,scope_sha256='2'*64),rec))
    refuse('clock retreat','observation_time',lambda:code(old,dict(new,last_observed_at=499),rec))
    refuse('oversized sequence gap','missing_acceptance',lambda:code(old,dict(new,sequence=2**63-1),rec))
    refuse('sequence rollback','sequence_retreat',lambda:code(new,dict(old,last_observed_at=511),rec))
    refuse('skipped ack','receiver_gap',lambda:code(old,new,dict(rec,deliveries=log[:1]+log[3:])))
    refuse('queue hole','queue_hole',lambda:code(old,dict(new,outbox=[e1,recovered[-1]]),rec))
    refuse('partial all-clear','partial_recovery',lambda:code(old,
           state(5,510,old['active'],[]),dict(rec,deliveries=log[:-1],accepted_through=5)))
    refuse('invented incident','active_incidents_changed',lambda:code(old,dict(new,active=old['active']),rec))
    refuse('receipt limit','invalid',lambda:code(old,new,dict(rec,deliveries=log*26)))
    # Full queue followed by one complete eight-attempt drain.
    queue = [event(i,'incident' if i%2 else 'recovery','health_stale',500+i)
             for i in range(1,alerts.MAX_OUTBOX+1)]
    full = state(64,564,{},queue)
    count = alerts.MAX_DELIVERIES
    need(count == 8 and len(queue) == 64, 'Reviewed queue limits')
    reduced = state(64,565,{},queue[count:])
    steps = dict(rec,accepted_before=0,accepted_through=count,deliveries=list(map(pair,queue[:count])))
    partial = code(full,reduced,steps)
    need(partial['result']=='queued_events' and partial['queued']==56 and partial['accepted']==8,'Queue drain')
    late = dict(steps,accepted_through=64,deliveries=list(map(pair,queue)))
    need(code(full,state(64,566,{},[]),late)['result']=='records_match','Complete queue recovery')
    refuse('reintroduced acknowledged events','acknowledged_prefix_retreat',lambda:code(
           reduced,dict(full,last_observed_at=566),dict(steps,accepted_before=8,deliveries=[])))
    calls = []

    def invoke(tag, receipts, expected, reason=None, pin=None):
        file = output/(tag+'.json')
        actual = write(file,receipts)
        args = [sys.executable,'-I','-B',str(tool),'--capsule',str(harness['CAPSULE']),
                '--before',str(output/'before'),'--after',str(output/'after'),
                '--receipts',str(file),'--receipts-sha256',pin or actual]
        result = subprocess.run(args,capture_output=True,timeout=45)
        need(result.returncode == expected, 'Unexpected CLI result for '+tag)
        if expected == 1:
            need(not result.stdout and result.stderr.startswith(b'Invalid release, file, pin'), 'Refusal')
        else:
            obj=json.loads(result.stdout)
            need(not result.stderr and obj['result']==reason and obj['restart_authorized'] is False
                 and obj['package_verified'] is False and obj['readiness_approved'] is False, 'CLI scope')
        calls.append([tag,expected])

    invoke('complete',rec,0,'records_match')
    invoke('short',early,2,'missing_acceptance')
    invoke('wrong-pin',rec,1,pin='9'*64)
    invoke('wrong-manifest',dict(rec,before_manifest_sha256='6'*64),1)
    need(sha(output/'before/manifest.json') == original and sha(output/'after/manifest.json') == final,
         'Input changed')
    result = dict(script=sha(Path(__file__)), checker=sha(tool), fixture=FIXTURE, loader=harness['HELPER'],
                  release_manifest=sha(harness['CAPSULE']/'release/popl.json'), sources=len(sources),
                  wire_attempts=len(log), unique_accepted=4, exact_retry=1, dropped_replies=1,
                  cli=calls, held=stops, refusals=failures, queue=[64,56,0],
                  scope='Actual RC1 observer codec and HTTP client against ephemeral loopback. Synthetic '
                        'Windows observer extracts, no POSIX package, live scheduler or remote receiver proof.',
                  submitted_transactions=0,deployment=False,sealing=False,production_approved=False)
    with (output/'result.json').open('x',encoding='ascii',newline='\n') as stream:
        json.dump(result,stream,sort_keys=True,indent=2)
        stream.write('\n')
    print('CLI checks',len(calls),'holds',len(stops),'mismatches',len(failures))


if __name__ == '__main__':
    parser = ArgumentParser()
    parser.add_argument('--output', type=Path, required=True)
    run(parser.parse_args().output.resolve())
