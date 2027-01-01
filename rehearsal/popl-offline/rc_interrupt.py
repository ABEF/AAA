"""RC1 offline receipt and storage interruption matrix. No signer, RPC or service."""
import argparse
from contextlib import redirect_stdout, redirect_stderr
from copy import deepcopy
import hashlib
import io
import json
import os
from pathlib import Path
import re
import runpy
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
LAB = HERE.parents[1] / 'cache-popl-release-pub16/vault-rc1'
FIXTURE = '2cf7b81cdd9f9ba0c7c86eab3be0520f03fcd80ff76e51fc36aaa33ce5814381'
MODES = (
    ('rebalance', 'paid-revert', 'prior-fork'),
    ('rebalance', 'verified', 'late-depth-loss'),
    ('compound', 'duplicate', 'fee-conflict'),
    ('harvest', 'removed', 'transaction-outage'),
)


def check(ok, label):
    if not ok:
        raise ValueError(label)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def expect(kind, message, fn):
    try:
        fn()
    except kind as exc:
        check(message in str(exc), 'Unexpected refusal')
        return
    raise ValueError('Missing refusal')


def run(out):
    helper = HERE / 'rc_kept.py'
    check(sha(helper) == FIXTURE, 'RC1 fixture identity')
    f = runpy.run_path(str(helper))
    # No previous rehearsal is executed. Reuse the synthetic deployment
    # identities and fixture loader, which checks all 38 source digests.
    cfg, _, template = f['fixture'](out)
    from keeper import monitor
    from zzz_ops.abi import calldata
    from zzz_ops.rpc import RpcError
    check(f['CAPSULE'] == LAB / 'assembled', 'Wrong capsule')
    now, tx = f['NOW'], f['TX']
    stamp = now - 12

    class Reads(f['ReadOnly']):
        def __init__(self, snapshot, result, fault=''):
            super().__init__(snapshot)
            self.mode, self.fault = result, fault
            self.heads = self.anchors = 0

        def call(self, method, params):
            check(method in {'eth_getBlockByNumber', 'eth_getTransactionByHash',
                             'eth_getTransactionReceipt'}, 'Unexpected RPC')
            data = super().call(method, params)
            if method == 'eth_getBlockByNumber':
                if params[0] == 'latest':
                    self.heads += 1
                    if self.fault == 'late-depth-loss' and self.heads == 4:
                        data.update(number=hex(311), timestamp=hex(now-1), hash='0x'+'59'*32)
                elif params[0] == hex(301):
                    data['timestamp'] = hex(stamp)
                    if self.fault == 'confirmed-fork':
                        data['hash'] = '0x'+'93'*32
                elif params[0] == hex(300):
                    self.anchors += 1
                    if self.fault == 'prior-fork' and self.anchors == 2:
                        data['hash'] = '0x'+'49'*32
            elif method == 'eth_getTransactionByHash':
                if self.fault == 'transaction-outage':
                    raise RpcError('Synthetic transaction outage')
            elif self.mode == 'paid-revert':
                data['status'] = '0x0'
            else:
                if self.fault == 'fee-conflict':
                    data['l1Fee'] = '0x1'
                event = {k: data[k] for k in ('blockHash', 'blockNumber', 'transactionHash', 'transactionIndex')}
                event.update(address=cfg['contracts']['vault'], topics=[monitor.FEES_COLLECTED_TOPIC,
                             '0x'+format(7, '064x')], data='0x'+format(21, '064x')+format(3, '064x'),
                             logIndex='0x3', removed=self.mode == 'removed')
                data['logs'] = [event, event.copy()] if self.mode == 'duplicate' else [event]
            return data

    def scenario(job, result, problem):
        initial = deepcopy(template)
        folder = out / (job+'-'+result)
        folder.mkdir(mode=0o700)
        path, health = folder/'state.json', folder/'health.json'
        config = dict(cfg, state_path=str(path), health_path=str(health), lock_path=str(folder/'lock'))
        key = job+':7'
        data = (calldata('collectFees(uint256,uint256)', 7, now+60) if job == 'harvest' else
                calldata(job+'(uint256,uint128,uint256)', 7, 1, now+60))
        role = 'compounder' if job == 'compound' else 'vault'
        initial['pending'].update(key=key, hash=tx, data=data, to=cfg['contracts'][role])
        # Preserve a second bucket's retry and reset independently. The
        # previous jitter is evidence, not permission to execute a new job.
        initial['confirmation_reset_v1'] = {'8': True}
        initial['retry_after'][key] = now-61
        if job == 'rebalance':
            initial['observed_adjustment_v3'] = {'7': dict(identity='0x'+'27'*32,
                observed_at=now-300, last_checked_at=now-60, next_check_at=now+180, execute_after=now-63)}
        f['write'](path, initial)
        original = sha(path)
        sessions = []

        def start(fault=''):
            rpc = Reads(initial, result, fault)
            sessions.append(rpc)
            k = monitor.Keeper(config, rpc=rpc)
            check(k.live is False and k._v12 and k.confirmations == 12, 'Unsigned RC1 only')
            return k

        def unchanged(k):
            check(sha(path) == original and k.state == initial, 'Premature settlement')

        k = start(problem)
        k.run_cycle()
        unchanged(k)
        wait = problem == 'late-depth-loss'
        health_status = json.loads(health.read_bytes())['status']
        check(health_status == ('awaiting_receipt' if wait else 'error'), 'Wrong interruption status')
        if wait:
            check(k.rpc.heads >= 4 and k.rpc.headers == 1 and k.poll_delay(240) <= 60,
                  'Confirmation-depth retreat did not defer')

        # Faults on opposite sides of the actual atomic journal replacement.
        # Each old writer is discarded. An independently loaded stale handle
        # must also refuse a second publication after the disk state changes.
        replace = os.replace

        def publication_fault(after_replace):
            k = start()
            def interrupt(src, dst):
                if Path(dst) != path:
                    return replace(src, dst)
                check(Path(src).parent == folder and json.loads(Path(src).read_bytes()) == expected,
                      'Unexpected staged settlement')
                if after_replace:
                    replace(src, dst)
                raise OSError('Synthetic journal interruption')
            with patch.object(os, 'replace', interrupt):
                expect(OSError, 'Synthetic journal interruption', k.run_cycle)
            check(json.loads(health.read_bytes())['status'] == 'halted', 'Storage failure not halted')
            if not after_replace:
                unchanged(k)

        expected = deepcopy(initial)
        expected.update(next_nonce=9, pending=None,
            receipt_anchor=dict(number=301, hash='0x'+'47'*32, timestamp=stamp, nonce=8),
            last_fee_observation=dict(transaction=tx, reported_price_wei=40, execution_price_wei=40,
                gas_used=80000, l1_fee_wei=0, receipt_fee_policy='included', cost_wei=3200000))
        expected['spent'][f['TODAY']] = 3200000
        if result == 'paid-revert':
            expected['confirmation_reset_v1']['7'] = True
            expected['observed_adjustment_v3'].clear()
            expected['retry_after'][key] = stamp+3600
        else:
            del expected['retry_after'][key]
            if job != 'harvest':
                expected['last'][key] = stamp
            if result == 'verified':
                expected['last']['harvest:7'] = stamp
        publication_fault(False)
        stale = start()
        publication_fault(True)
        settled = sha(path)
        check(settled != original and json.loads(path.read_bytes()) == expected, 'Wrong durable result')
        expect(ValueError, 'changed outside this writer', stale.poll_pending)
        check(stale.state == initial and sha(path) == settled, 'Stale writer overwrote settlement')

        restarted = start()
        check(restarted.state == expected and not restarted.poll_pending() and sha(path) == settled,
              'Restart changed settlement')
        # A later canonical disagreement is an operator stop, never a refund,
        # automatic spend rollback, nonce reset or permission to submit again.
        fork = start('confirmed-fork')
        expect(RpcError, 'manual reorg reconciliation required', fork.poll_pending)
        check(fork.state == expected and sha(path) == settled and
              not any(rpc.calls['eth_getTransactionReceipt'] for rpc in (restarted.rpc, fork.rpc)),
              'Changed anchor resumed work')
        return dict(operation=job, receipt=result, transient_fault=problem, initial_health=health_status,
                    keeper_instances=len(sessions), before_sha256=original, settled_sha256=settled,
                    exact_journal=True, one_spend_wei=3200000, next_nonce=9,
                    harvest_clock_advanced=expected['last']['harvest:7'] == stamp,
                    reset_required=bool(expected['confirmation_reset_v1'].get('7')),
                    atomic_faults=['before_replace', 'after_replace'], stale_writer_refused=True,
                    final_anchor_change_refused=True)

    results = [scenario(*mode) for mode in MODES]
    check(all(Path(mod.__file__).resolve().is_relative_to(f['CAPSULE']) for name, mod in sys.modules.items()
              if name.split('.')[0] in ('keeper', 'zzz_ops')), 'Module outside capsule')
    f['write'](out/'result.json', dict(script=sha(Path(__file__)), fixture=FIXTURE,
        keeper_sources=f['SOURCES'], source_count=38, manifest=sha(f['CAPSULE']/'release/popl.json'),
        results=results, submitted_transactions=0, production_approved=False,
        scope='Unsigned RC1 recovery. Synthetic journals, calls, receipts, timestamps, failures. '
              'Fresh keeper instances on private local files. No power-loss, concurrent-process, RPC or live service proof.'))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument('--output', type=Path, required=True)
    path = parser.parse_args().output
    check(sys.flags.isolated and sys.dont_write_bytecode and path.absolute() == path.resolve() and
          path.resolve().parent == LAB and re.fullmatch(r'interrupt36[a-z0-9-]*', path.name), 'Private lab only')
    path.mkdir(mode=0o700)
    with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
        run(path.resolve())
    print('RC1 interruption matrix verified.')
