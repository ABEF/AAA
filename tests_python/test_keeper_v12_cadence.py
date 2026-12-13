"""Receipt-first V12 timing with simulated chain time. No real journals or signer."""
import unittest
from unittest.mock import patch

from keeper import monitor
from tests_python import test_keeper_v12_writer as writer
from zzz_ops.abi import calldata
from zzz_ops.rpc import RpcError


class ConfirmationReceiptTiming(unittest.TestCase):
    def prepare(self, *, sample_age=None, jitter=0, action='observe'):
        fixture = writer.Writer()
        self.addCleanup(fixture.doCleanups)
        fixture.setUp()
        fixture.pending()
        self.fixture = fixture
        self.rpc = fixture.rpc
        k = fixture.keeper()
        now = int(self.rpc.head['timestamp'], 16)
        self.now = now
        if sample_age is not None:
            checked = now - sample_age
            k.state[monitor.PORTFOLIO_STATE_NAMESPACE] = {'7': dict(
                identity='0x'+'66'*32, observed_at=checked, last_checked_at=checked,
                next_check_at=checked+240, execute_after=checked+jitter if jitter else 0)}
        if action in ('observe', 'resetObservation'):
            name = 'rebalance_observation' if action == 'observe' else 'rebalance_reset'
            if action == 'resetObservation':
                k.state[monitor.CONFIRMATION_RESETS] = {'7': True}
            data = calldata(action+'(uint256)', 7)
            dest = k.contracts['rebalance_confirmation']
            k.state['pending'].update(key=name+':7', to=dest, data=data)
            self.rpc.transaction.update(to=dest, input=data)
            self.rpc.receipt.update(to=dest)
        k.save()
        # Cold restore. Only the durable timing and original pending data survive.
        return fixture.keeper()

    def delay(self, k):
        before = self.fixture.journal.read_bytes()
        with patch.object(monitor.time, 'monotonic', return_value=(k._poll_clock or (0, 0))[1]):
            wait = k.poll_delay(240)
        self.assertEqual(self.fixture.journal.read_bytes(), before)
        return wait

    def test_receipt_only_cycle_does_not_spend_gap_margin_on_another_sleep(self):
        k = self.prepare(sample_age=250)
        with patch.object(k, '_verify_v12', side_effect=AssertionError):
            self.assertFalse(k.run_cycle())
        self.assertEqual(1, self.delay(k))
        self.assertEqual(1, k.state['next_nonce'])
        self.assertEqual(240000, sum(k.state['spent'].values()))
        self.assertIsNone(k.state['pending'])
        # The next real attempt may be blocked. Never poll every second in a loop.
        with patch.object(k, 'cycle'), patch.object(k, '_observe_execution_health'), \
                patch.object(monitor, 'observe_confirmation_health', return_value={'state':'pending_recovery'}):
            k.run_cycle()
        self.assertEqual(60, self.delay(k))
        self.assertEqual(1, self.rpc.calls.count('eth_getTransactionReceipt'))

    def test_short_jitter_and_scheduled_sample_survive_unrelated_paid_work(self):
        for age, jitter, expected in ((50, 60, 10), (79, 60, 1), (80, 0, 160)):
            with self.subTest(age=age):
                k = self.prepare(sample_age=age, jitter=jitter, action='compound')
                before = k.state[monitor.PORTFOLIO_STATE_NAMESPACE]['7'].copy()
                k.run_cycle()
                self.assertEqual(expected, self.delay(k))
                self.assertEqual(before, k.state[monitor.PORTFOLIO_STATE_NAMESPACE]['7'])

    def test_pending_hash_with_active_schedule_gets_bounded_receipt_recheck(self):
        k = self.prepare(sample_age=20)
        original = self.fixture.journal.read_bytes()
        with patch.object(self.rpc, 'receipt', None):
            k.run_cycle()
            self.assertEqual(60, self.delay(k))
        self.assertEqual(original, self.fixture.journal.read_bytes())
        k.run_cycle()
        self.assertEqual(220, self.delay(k))

    def test_hashless_cold_pending_no_schedule_and_rpc_failure_do_not_speed_up(self):
        k = self.prepare(sample_age=10)
        k.state['pending']['hash'] = None
        k.save()
        k.run_cycle()
        self.assertEqual(240, self.delay(k))
        k = self.prepare(action='compound')
        with patch.object(self.rpc, 'receipt', None):
            k.run_cycle()
            self.assertEqual(240, self.delay(k))
        k = self.prepare(sample_age=290)
        raw = self.fixture.journal.read_bytes()
        with patch.object(self.rpc, 'call', side_effect=RpcError('unavailable')):
            self.assertFalse(k.run_cycle())
            self.assertEqual(480, self.delay(k))
        self.assertEqual(raw, self.fixture.journal.read_bytes())

    def test_reverted_observation_and_confirmed_clear_wake_for_fresh_validation(self):
        for action, ok in (('observe', False), ('resetObservation', True)):
            with self.subTest(action=action):
                k = self.prepare(sample_age=150, action=action)
                if not ok:
                    self.rpc.receipt['status'] = '0x0'
                k.run_cycle()
                self.assertEqual(1, self.delay(k))
                self.assertNotIn('7', k.state[monitor.PORTFOLIO_STATE_NAMESPACE])
                if ok:
                    self.assertTrue(k.state[monitor.CONFIRMATION_CLEARS]['7']['awaiting_healthy_read'])
                else:
                    self.assertTrue(k.state[monitor.CONFIRMATION_RESETS]['7'])
                    self.assertGreater(k.state['retry_after']['rebalance_observation:7'], self.now)
