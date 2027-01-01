"""One private RC1 recovery lineage over six synthetic maintenance episodes.

Only an injected read fixture is admitted. No signer, submission, timer,
production journal, RPC endpoint, installation or authority is used.
"""
from argparse import ArgumentParser, Namespace
from collections import Counter
from contextlib import redirect_stderr, redirect_stdout
from copy import deepcopy
from datetime import datetime, timezone
from hashlib import sha256
import io
import json
from pathlib import Path
import re
import runpy
import sys
import time
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
LAB = HERE.parents[1] / 'cache-popl-release-pub16/vault-rc1'
PINS = {
    'rc_kept.py': '2cf7b81cdd9f9ba0c7c86eab3be0520f03fcd80ff76e51fc36aaa33ce5814381',
    'rc_keeper_continuity.py': 'e3abd92192ea17b4cf7e2f9dc321e7b732b3015d7450771c59be9bc41d80ed9c',
    'rc_alert_reconcile.py': 'c36fe3702997e9b77ae26cad7fafc2204814be8e2569ae13e63df915091df7be',
    'rc_alert_checks.py': 'd71e741f45a15707b48f402050082a762139daf1f97f5403eab0bf961dc587d0',
}
EPISODES = (
    (0, 'harvest', True, 'rpc'),
    (1, 'rebalance', True, 'depth'),
    (7, 'compound', True, 'fork'),
    (21, 'harvest', False, 'price'),
    (34, 'rebalance', False, 'rpc'),
    (35, 'rebalance_reset', True, 'fork'),
)
# Midnight UTC in the synthetic history. Only this process uses the modeled clock.
START = 20828 * 86400


def need(ok, what):
    if not ok:
        raise ValueError(what)


def checked(name):
    p = HERE / name
    need(sha256(p.read_bytes()).hexdigest() == PINS[name], 'helper changed')
    return runpy.run_path(str(p))


def date(stamp):
    return datetime.fromtimestamp(stamp, timezone.utc).date().isoformat()


def decoded(path):
    return json.loads(path.read_bytes())


def run(out):
    fixture = checked('rc_kept.py')
    pair = checked('rc_keeper_continuity.py')['check_pair']
    reconciler = checked('rc_alert_reconcile.py')
    wire = checked('rc_alert_checks.py')['observe_delivery']
    cfg, _, template = fixture['fixture'](out)
    sha, write = fixture['sha'], fixture['write']
    from keeper import alerts, monitor, recovery_bundle as recovery, sidecar_recovery
    from zzz_ops.abi import calldata
    from zzz_ops.rpc import RpcError

    # Private workspaces share a verified relative-path configuration. The
    # active copy is never a retained backup or a restored output file.
    config = out/'unsigned.json'
    write(config, dict(cfg, state_path='state.json', lock_path='lock', health_path='health'))
    saved = {config: sha(config)}
    original = deepcopy(template)
    original.update(pending=None, confirmation_reset_v1={}, last={'harvest:7': START-7000},
                    retry_after={'harvest:8': START+90}, spent={date(START-86410): 12345})
    original['receipt_anchor']['timestamp'] = START-7000
    state = original
    sessions, operations, delivery, outstanding = [], [], [], []
    reads = Counter()
    held = Counter()
    scope = alerts._digest(['rc1-recovery-synthetic', sha(config)])
    identity = template['v12_identity']

    def observer(seq, at, active, queue, pending):
        result = dict(schema=1, sequence=seq, last_observed_at=at, scope_sha256=scope,
                      v12_identity=identity, pending=pending, active=active, outbox=queue)
        return sidecar_recovery._observer(alerts._json(result), v12_identity=identity)

    def event(sequence, at, kind, code):
        result = dict(schema=1, sequence=sequence, observed_at=at, type=kind, reason_code=code,
                      scope_sha256=scope, unsigned=True, readiness_approved=False,
                      event_id=alerts._digest([1, scope, sequence, kind, code]))
        alerts._event_valid(result)
        return result

    def capture(folder, name, clock):
        package = folder.parent/name
        m, pin = recovery.backup(config, package, working_directory=folder, now=clock)
        need(pin == sha(package/'manifest.json') and
             (package/'journal.json').read_bytes() == (folder/'state.json').read_bytes(), 'backup drift')
        saved.update({p: sha(p) for p in package.iterdir()})
        return package, pin, m['identity']

    def compare(first, second, at, nonce, expected, code):
        args = Namespace(config=config, config_sha256=saved[config],
                         before=first[0], before_sha256=first[1],
                         after=second[0], after_sha256=second[1], max_age_seconds=3600,
                         minimum_created_at=at-3600, minimum_next_nonce=nonce)
        with patch.object(time, 'time', return_value=at):
            need(pair(args) == (expected, code), 'backup comparison')
        if expected == 2:
            held[code] += 1

    def restart_copy(package, folder, clock, floor, nonce):
        destination = folder/'verified'
        plan, digest = recovery.restore(package[0], package[1], config, destination,
                                       minimum_created_at=floor, max_age_seconds=3600,
                                       minimum_next_nonce=nonce, now=clock)
        need(digest == sha(destination/'RESTORE_PLAN.json') and
             plan['manifest_sha256'] == package[1], 'restore plan')
        saved.update({p: sha(p) for p in destination.iterdir()})
        work = folder/'resumed'
        work.mkdir(mode=0o700)
        raw = (destination/'keeper-state.json').read_bytes()
        need(raw == (package[0]/'journal.json').read_bytes(), 'restored journal')
        with (work/'state.json').open('xb') as f:
            f.write(raw)
        (work/'state.json').chmod(0o600)
        return work

    def replay(before, after, attempts, expected):
        last = before['sequence'] - len(before['outbox'])
        record = dict(accepted_before=last, accepted_through=attempts[-1]['event']['sequence'] if attempts else last,
                      deliveries=attempts)
        try:
            result = reconciler['compare'](before, after, record)['result']
        except reconciler['Review'] as mismatch:
            result = str(mismatch)
        need(result == expected, 'receiver comparison '+expected)
        if result != 'records_match':
            held[result] += 1

    for index, (day, job, success, disruption) in enumerate(EPISODES):
        at = START + day*86400
        folder = out/str(index)
        folder.mkdir(mode=0o700)
        key = job+':7'
        nonce = state['next_nonce']
        tx = '0x'+format(50000+nonce, '064x')
        target = {'compound':'compounder', 'rebalance_reset':'rebalance_confirmation'}.get(job, 'vault')
        if job == 'rebalance_reset':
            need(state['confirmation_reset_v1'] == {'7': True}, 'lost prior reset')
            data = calldata('resetObservation(uint256)', 7)
        elif job == 'harvest':
            data = calldata('collectFees(uint256,uint256)', 7, at+60)
        else:
            data = calldata(job+'(uint256,uint128,uint256)', 7, 1, at+60)
        intent = deepcopy(template['pending'])
        intent.update(nonce=nonce, key=key, to=cfg['contracts'][target], data=data, day=date(at-1))
        # Inject each new synthetic unsigned intent in a fresh directory.
        # All other state comes from the preceding episode's finalized bytes.
        original_dir = folder/'original'
        original_dir.mkdir(mode=0o700)
        write(original_dir/'state.json', dict(state, pending=intent))
        height = 10000+day*86400
        gas, price = 80000+index*17, 40+index
        block = '0x'+format(height, '064x')

        class Chain:
            def __init__(self, clock, fault):
                self.clock, self.fault, self.header_reads = clock, fault, 0

            def call(self, method, params):
                reads[method] += 1
                if method == 'eth_getBlockByNumber':
                    need(params[1] is False, 'unbounded header')
                    if params[0] == 'latest':
                        number = height+(10 if self.fault == 'depth' else self.clock-at)
                        return dict(number=hex(number), timestamp=hex(self.clock),
                                    hash='0x'+format(number, '064x'))
                    number = int(params[0], 16)
                    if number == height:
                        self.header_reads += 1
                        fork = self.fault == 'fork' and self.header_reads == 2
                        return dict(number=hex(number), hash='0x'+'99'*32 if fork else block,
                                    timestamp=hex(at), baseFeePerGas=hex(price))
                    prior = state['receipt_anchor']
                    need(number == prior['number'], 'unexpected saved checkpoint')
                    return dict(number=hex(number), timestamp=hex(prior['timestamp']), hash=prior['hash'])
                need(params == [tx], 'other transaction')
                anchors = dict(blockNumber=hex(height), blockHash=block, transactionIndex='0x0')
                args = dict(anchors, to=intent['to'], type='0x2')
                args['from'] = state['sender']
                if method == 'eth_getTransactionByHash':
                    return dict(args, hash=tx, input=data, value='0x0', nonce=hex(nonce), chainId=hex(4663),
                                gas=hex(150000), maxFeePerGas=hex(100), maxPriorityFeePerGas='0x0')
                need(method == 'eth_getTransactionReceipt', 'forbidden RPC')
                if self.fault == 'rpc':
                    raise RpcError('receipt unavailable')
                if self.fault == 'absent':
                    return None
                events = []
                if success and job != 'rebalance_reset':
                    events.append(dict(anchors, transactionHash=tx, address=cfg['contracts']['vault'],
                                       topics=[monitor.FEES_COLLECTED_TOPIC, '0x'+format(7, '064x')],
                                       data='0x'+format(index+1, '064x')+format(index, '064x'),
                                       logIndex='0x1', removed=False))
                return dict(args, status=hex(int(success)), gasUsed=hex(gas), transactionHash=tx,
                            effectiveGasPrice=hex(price+int(self.fault == 'price')), logs=events)

        def start(work, clock, fault=''):
            conf = dict(cfg, state_path=str(work/'state.json'), health_path=str(work/'health'),
                        lock_path=str(work/'lock'))
            instance = monitor.Keeper(conf, rpc=Chain(clock, fault))
            need(instance._v12 and instance.live is False and instance.confirmations == 12, 'profile')
            sessions.append((index, fault))
            return instance

        original_backup = capture(original_dir, 'unsigned', at-30)
        need(original_backup[2]['v12_identity'] == identity, 'configuration')
        with patch.object(time, 'time', return_value=at-29):
            first = start(original_dir, at-29)
            first.run_cycle()
            h = decoded(original_dir/'health')
            need(h['status'] == 'recovery_required', 'missing hash')
            prior, age, ordinary = alerts._pending(first.state, h, original_backup[2], None, at-29)
            need(age == 0 and not ordinary and prior['first_seen'] == at-29, 'missing hash not urgent')
        with patch.object(time, 'time', return_value=at+13):
            first = start(original_dir, at+13, 'absent')
            first.resolve_pending(tx)
            first.run_cycle()
            h = decoded(original_dir/'health')
            pending, age, ordinary = alerts._pending(first.state, h, original_backup[2], prior, at+13)
            need(pending == prior and age == 42 and ordinary, 'clock lost on resolution')
        known = capture(original_dir, 'known', at+14)
        compare(original_backup, known, at+14, nonce, 0, 'hash_recorded')
        restored_dir = restart_copy(known, folder, at+15, at+14, nonce)
        saved[original_dir/'state.json'] = sha(original_dir/'state.json')
        saved[original_dir/'health'] = sha(original_dir/'health')
        with patch.object(time, 'time', return_value=at+16):
            resumed = start(restored_dir, at+16, disruption)
            resumed.run_cycle()
            h = decoded(restored_dir/'health')
            need(h['status'] == ('awaiting_receipt' if disruption == 'depth' else 'error'), 'fault missed')
            need(sha(restored_dir/'state.json') == saved[original_dir/'state.json'] and
                 resumed.state == first.state, 'post-restore fault cleared pending')

        # One hour of unavailable receipt data. A fresh copy cannot restart
        # the pending clock or provide proof of transaction cancellation.
        later = at+3615
        with patch.object(time, 'time', return_value=later):
            resumed = start(restored_dir, later, 'absent')
            resumed.run_cycle()
            h = decoded(restored_dir/'health')
            current, age, ordinary = alerts._pending(resumed.state, h, known[2], pending, later)
            need(current == prior and age == 3644 and ordinary, 'prolonged pending age')
        try:
            recovery.restore(known[0], known[1], config, folder/'refused',
                             minimum_created_at=at+14, max_age_seconds=3600,
                             minimum_next_nonce=nonce, now=later)
        except recovery.RecoveryRefusal as exc:
            need(exc.code == 'backup_age_or_floor' and not (folder/'refused').exists(), 'stale backup')
        else:
            raise ValueError('accepted expired backup')
        repeated = capture(restored_dir, 'fresh', later)
        need(sha(repeated[0]/'journal.json') == saved[original_dir/'state.json'], 'pending changed')
        with patch.object(time, 'time', return_value=later+1):
            settled = start(restored_dir, later+1)
            settled.run_cycle()
            final = decoded(restored_dir/'state.json')
            need(settled.state == final, 'settlement')
            resumed = start(restored_dir, later+1)
            need(not resumed.poll_pending() and resumed.state == final, 'settlement replay')
        done = capture(restored_dir, 'done', later+2)
        compare(repeated, done, later+2, nonce, 2, 'nonce_change_requires_receipt_review')
        expected = deepcopy(state)
        cost = price*gas
        expected['spent'][date(at)] = cost
        expected.update(next_nonce=nonce+1, pending=None,
                        receipt_anchor=dict(number=height, hash=block, timestamp=at, nonce=nonce),
                        last_fee_observation=dict(transaction=tx, reported_price_wei=price,
                            execution_price_wei=price, gas_used=gas, l1_fee_wei=0,
                            receipt_fee_policy='included', cost_wei=cost))
        if success:
            expected['last'][key] = at
            expected['retry_after'].pop(key, None)
            if job == 'rebalance_reset':
                del expected['confirmation_reset_v1']['7']
                expected['confirmation_clear_v1'] = {'7':dict(expected['receipt_anchor'], awaiting_healthy_read=True)}
            else:
                expected['last']['harvest:7'] = at
        else:
            expected['retry_after'][key] = at+3600
            if job == 'rebalance':
                expected['confirmation_reset_v1']['7'] = True
        need(final == expected, 'wrong daily spend, clock, retry, reset or checkpoint')
        saved[restored_dir/'state.json'] = sha(restored_dir/'state.json')
        # A newer nonce must make even a recently verified pending copy unusable.
        try:
            recovery.verify(repeated[0], repeated[1], config, minimum_next_nonce=nonce+1,
                            max_age_seconds=3600, minimum_created_at=later, now=later+3)
        except recovery.RecoveryRefusal as exc:
            need(exc.code == 'backup_age_or_floor', 'nonce floor')
        else:
            raise ValueError('verified prior nonce')

        # Model only alert transitions. RC1 observer validation, pending
        # tracking, delivery and the offline comparator are the real code.
        seq = len(delivery)
        baseline = observer(seq, at-30, {}, [], None)
        incidents = [event(seq+1, at-29, 'incident', 'pending_ambiguous'),
                     event(seq+2, later, 'incident', 'backup_stale'),
                     event(seq+3, later, 'incident', 'pending_prolonged')]
        active = {item['reason_code']:item['event_id'] for item in incidents}
        urgent = observer(seq+1, at-29, {incidents[0]['reason_code']:incidents[0]['event_id']},
                          incidents[:1], prior)
        recorded = observer(seq+3, later, active, [], current)
        delivery.extend(incidents)
        if job != 'rebalance_reset':
            # Assume an independent later health check after settlement in
            # these five intervals. The final reset is explicitly unresolved.
            recoveries = [event(seq+4+i, later+4, 'recovery', reason)
                          for i,reason in enumerate(sorted(active))]
            delivery.extend(recoveries)
            after = observer(seq+6, later+4, {}, [], None)
        else:
            after = observer(seq+3, later+4, active, [], None)
        outstanding.append((seq, len(delivery), baseline, urgent, recorded, after))
        operations.append(dict(day=day, action=job, interrupted_by=disruption,
            success=success, paid_wei=cost, nonce=nonce, next_nonce=final['next_nonce'],
            verified_pending_age=age, harvest_clock_advanced=final['last']['harvest:7']==at,
            health_after_interruption='awaiting_receipt' if disruption=='depth' else 'error',
            hash_retained=True, unchanged_restored_bytes=True, expired_restore_refused=True,
            prior_nonce_refused=True))
        state = final

    # A missing reply causes one exact retry with no extra incident.
    records = wire(alerts, delivery)
    need(len(records)==len(delivery)+1 and records[0]==records[1], 'ambiguous receiver retry')
    for start_index, end_index, baseline, urgent, recorded, after in outstanding:
        portion = records[0 if start_index==0 else start_index+1:end_index+1]
        if start_index == 0:
            replay(baseline, urgent, portion[:1], 'acknowledgement_uncommitted')
        replay(urgent, recorded, portion[:4 if start_index==0 else 3], 'active_incidents')
        replay(recorded, after, portion[-3:] if end_index>start_index+3 else [],
               'reconcile_pending_change')
        replay(baseline, after, portion, 'active_incidents' if after['active'] else 'records_match')
    need(state['next_nonce'] == 14 and state['confirmation_clear_v1']['7']['awaiting_healthy_read']
         and sum(state['spent'].values()) == 12345+sum(row['paid_wei'] for row in operations),
         'cumulative rights')
    need(all(sha(p)==digest for p,digest in saved.items()), 'retained backup changed')
    need(all(Path(mod.__file__).resolve().is_relative_to(fixture['CAPSULE']) for name,mod in sys.modules.items()
             if name.split('.')[0] in ('keeper','zzz_ops')), 'unexpected modules')
    write(out/'result.json', dict(script=sha(Path(__file__)), helpers=PINS, loader=fixture['HELPER'],
        manifest=sha(fixture['CAPSULE']/'release/popl.json'), keeper_sources=fixture['SOURCES'],
        operations=operations, keeper_instances=len(sessions), retained_files=len(saved),
        read_calls=dict(reads), total_new_spend_wei=sum(state['spent'].values())-12345,
        incoming_spend_wei=12345, backups=len(operations)*4, exact_restores=len(operations),
        modeled_days=35, blocked=held, delivery_attempts=len(records), distinct_alerts=len(delivery),
        incident_events=sum(e['type']=='incident' for e in delivery), final_active_incidents=len(after['active']),
        final_healthy_read_required=True, submission_enabled=False, submitted_transactions=0,
        production_approved=False, deployment=False, sealing=False,
        scope='Isolated Windows. Six sampled maintenance interruptions in one synthetic lineage. '
              'Real unsigned RC1 journal, recovery and pending-age handling, local loopback alerts. '
              'Modeled headers, transactions, UTC clocks, outages, incident queue and five later healthy '
              'polls. No provider, signer, POSIX scheduler, actual backup host, gas estimation or live settlement.'))


if __name__ == '__main__':
    parser = ArgumentParser(allow_abbrev=False)
    parser.add_argument('--output', type=Path, required=True)
    target = parser.parse_args().output
    need(sys.flags.isolated and sys.dont_write_bytecode and target.absolute()==target.resolve() and
         target.resolve().parent==LAB and re.fullmatch('kcycle40[a-z0-9-]+', target.name), 'scratch only')
    target.mkdir(mode=0o700)
    with redirect_stderr(io.StringIO()), redirect_stdout(io.StringIO()):
        run(target.resolve())
    print('RC1 isolated maintenance recovery and alert evidence verified.')
