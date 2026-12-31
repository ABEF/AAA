"""Exercise the unsigned V12 outer loop with a synthetic moving chain and private state."""
import json
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from keeper import health, monitor, rebalance_confirmation
from tests_python import test_keeper_v12_review as fixture
from tests_python.test_keeper_v12_writer import make_release_config
from zzz_ops.abi import calldata
from zzz_ops.rpc import RpcError


class DeadlineRecovery(unittest.TestCase):
    def setUp(self):
        f = fixture.FixedArtworkKeeperReview()
        self.addCleanup(f.doCleanups)
        f.setUp()
        rpc = self.rpc = f.rpc
        cfg = self.cfg = make_release_config(f.path.parent)
        cfg.update(contracts=f.cfg['contracts'], code_hashes=f.cfg['code_hashes'],
                   idle_compounding_budget=rpc.budget, submission_fee_profile=2)
        f.put('access', 'keepers(address)', 1, cfg['sender'])
        f.put('vault', 'bucketCount()', 1)
        f.put('vault', 'bucketAt(uint256)', 7, 0)
        f.put('strategy', 'rangeOrientation(bytes32)', 1, rpc.pool)
        self.start = rpc.now
        rpc.position[6] = self.start - 43_200
        self.estimates = []
        self.elapsed = 0
        self.harvest_latency = 0
        self.after_estimate = None
        self.drop_reads = False
        self.draw = self.start_patch(monitor.secrets, 'randbelow', return_value=120)
        self.start_patch(monitor, 'log')
        self.start_patch(monitor, 'run_cast', side_effect=AssertionError('unexpected signer'))
        clock = SimpleNamespace(monotonic=lambda: self.elapsed, time=lambda: rpc.now)
        for module in (monitor, health, rebalance_confirmation):
            self.start_patch(module, 'time', clock)
        self.original = rpc.call
        rpc.call = self.call
        self.k = monitor.Keeper(cfg, rpc=rpc, initialize_v12=True)
        self.k.initialize_state()

    def start_patch(self, *args, **kwargs):
        stub = patch.object(*args, **kwargs)
        self.addCleanup(stub.stop)
        return stub.start()

    def call(self, method, params):
        if self.drop_reads:
            raise RpcError('synthetic read outage')
        if method == 'eth_chainId':
            return 4663
        if method == 'eth_getCode' and params[1] == 'latest':
            return self.rpc.code(params[0])
        if method == 'eth_getTransactionCount':
            return '0x0'
        if method == 'eth_gasPrice':
            return '0x7'
        height = 100 + self.rpc.now - self.start
        header = dict(number=hex(height), timestamp=hex(self.rpc.now), hash=f'0x{height:064x}')
        if method == 'eth_getBlockByNumber':
            if params == [hex(height-11), False]:
                return dict(number=params[0], timestamp=hex(self.rpc.now-11), hash=f'0x{height-11:064x}')
            self.assertIn(params, (['latest', False], [header['number'], False]))
            return header
        if method != 'eth_estimateGas' and not (method == 'eth_call' and 'from' in params[0]):
            return self.original(method, params)

        tx = params[0]
        self.assertEqual(tx['from'], self.cfg['sender'])
        self.assertEqual(int(tx['gas'], 16), 24_000_000)
        actions = {
            calldata('observe(uint256)', 7): 'observe',
            calldata('resetObservation(uint256)', 7): 'reset',
            calldata('collectFees(uint256,uint256)', 7, self.rpc.now+180): 'harvest',
            calldata('rebalance(uint256,uint128,uint256)', 7, 1, self.rpc.now+180): 'rebalance',
        }
        action = actions[tx['data']]
        self.assertEqual(tx['to'], self.cfg['contracts'][
            'rebalance_confirmation' if action in ('observe', 'reset') else 'vault'])
        if method == 'eth_call':
            if action == 'observe':
                self.assertEqual(params[1], dict(blockHash=header['hash'], requireCanonical=True))
                return f'0x{int(self.rpc.sample()[2]):064x}'
            return '0x'
        self.estimates.append(action)
        if action == 'observe':
            self.assertEqual(params[1:], [header['number']])
            ready = self.rpc.sample()[2]
            if self.after_estimate:
                self.after_estimate()
            return hex(1_121_849 if ready else 845_301)
        if action == 'harvest':
            self.elapsed += self.harvest_latency
        return hex(300_000)

    def cycle(self, age, status='dry_run_v2'):
        self.rpc.now = self.start + age
        self.estimates.clear()
        self.k.run_cycle()
        pulse = json.loads(self.k.health_path.read_bytes())
        self.assertEqual(pulse['status'], status)
        self.assertEqual(self.k.state['spent'], {})
        self.assertIsNone(self.k.state['pending'])
        self.assertEqual(self.k.state['next_nonce'], 0)
        self.assertEqual(json.loads(self.k.path.read_bytes()), self.k.state)
        return health.summary(pulse)

    def seed(self, last=310):
        # The contract has a matching sample, independently of this unsigned
        # reviewer's simulations. Sender, nonce and journal remain untouched.
        self.cycle(0)
        self.assertEqual(self.estimates, ['observe', 'harvest'])
        self.rpc.record = (1, self.start, self.start+last, self.rpc.physical_side)

    def test_harvest_crosses_600_then_reprices_before_expiry(self):
        self.seed()
        self.harvest_latency = 2
        self.cycle(599)
        self.assertEqual(self.estimates, ['harvest'])
        self.assertEqual(self.k.poll_delay(240), 1)
        self.cycle(602)
        self.assertEqual(self.estimates, ['observe', 'harvest'])
        self.assertEqual(self.draw.call_count, 1)
        record = self.k.state[monitor.PORTFOLIO_STATE_NAMESPACE]['7']
        self.assertEqual(record['execute_after'], self.start+602+180)
        self.assertEqual(self.k.poll_delay(240), 178)

    def test_frozen_head_gets_only_one_fast_wake_then_expiry_resets_window(self):
        self.seed()
        self.harvest_latency = 2
        for delay in [1, 60]:
            self.cycle(599)
            self.assertEqual(self.estimates, ['harvest'])
            self.assertEqual(self.k.poll_delay(240), delay)
        self.cycle(661)
        self.assertEqual(self.estimates, ['observe', 'harvest'])
        self.draw.assert_not_called()
        self.assertFalse(self.k.state[monitor.PORTFOLIO_STATE_NAMESPACE]['7']['execute_after'])

    def test_harvest_crosses_jitter_then_attempted_deadline_does_not_spin(self):
        self.seed(480)
        self.cycle(600)
        self.harvest_latency = 3
        self.cycle(779)
        self.assertEqual(self.k.poll_delay(240), 1)
        self.rpc.record = (1, self.start, self.start+601, self.rpc.physical_side)
        self.cycle(783)
        self.assertEqual(self.estimates, ['rebalance', 'harvest'])
        self.assertEqual(self.k.poll_delay(240), 60)
        self.draw.assert_called_once()

    def test_observation_failure_survives_harvest_but_not_next_cycle(self):
        self.seed()
        self.after_estimate = lambda: setattr(self.rpc, 'reference', 1)
        view = self.cycle(602, 'degraded')
        self.assertEqual(self.estimates, ['observe', 'harvest'])
        self.assertEqual(view['observation_failure'], 'observation_estimate_stale')
        self.assertEqual(view['gas_review']['estimated_gas'], 300_000)
        self.assertIsNone(view['gas_review']['reason'])
        self.assertTrue(self.k.state[monitor.CONFIRMATION_RESETS]['7'])
        saved = self.k.path.read_bytes()
        self.drop_reads = True
        failed = self.cycle(603, 'error')
        self.assertNotIn('gas_review', failed)
        self.assertNotIn('observation_failure', failed)
        self.assertGreater(self.k.poll_delay(240), 240)
        self.assertEqual(self.k.path.read_bytes(), saved)

    def test_unavailable_recheck_survives_harvest_and_restart_preserves_reset(self):
        self.seed()
        def outage():
            self.rpc.fail_raw = True
        self.after_estimate = outage
        original = self.k.rebalance_confirmation.status
        def status(bucket):
            if self.rpc.fail_raw:
                raise RpcError('unavailable')
            return original(bucket)
        with patch.object(self.k.rebalance_confirmation, 'status', status):
            view = self.cycle(602, 'degraded')
        self.assertEqual(self.estimates, ['observe', 'harvest'])
        self.assertEqual(view['observation_failure'], 'observation_recheck_unavailable')
        self.rpc.fail_raw = False
        saved = self.k.path.read_bytes()
        self.k = monitor.Keeper(self.cfg, rpc=self.rpc)
        self.assertEqual(saved, self.k.path.read_bytes())
        self.cycle(605)
        self.assertEqual(self.estimates, ['reset', 'harvest'])
        self.assertTrue(self.k.state[monitor.CONFIRMATION_RESETS]['7'])

    def test_pending_hash_preempts_the_crossed_deadline(self):
        self.seed()
        self.harvest_latency = 2
        self.cycle(599)
        k = self.k
        # Simulate another already-reviewed journal entry, never send it.
        day = monitor.dt.datetime.fromtimestamp(self.rpc.now, monitor.dt.timezone.utc).date().isoformat()
        txid = '0x' + '99'*32
        k.state['pending'] = dict(key='harvest:7', nonce=0, value=0, hash=txid, day=day,
            to=k.contracts['vault'], data=calldata('collectFees(uint256,uint256)', 7, self.rpc.now+180),
            fee_review=dict(schema=2, gas_limit=375000, max_fee_per_gas=7, l1_fee_allowance_wei=0,
                            maximum_cost_wei=2625000, receipt_fee_policy='included',
                            execution_fee_model='eip1559_zero_tip'))
        k.save()
        self.assertEqual(k.poll_delay(240), 60)
        saved = k.path.read_bytes()
        self.k = monitor.Keeper(self.cfg, rpc=self.rpc)
        self.rpc.now += 60
        with patch.object(self.rpc, 'call', return_value=None) as calls:
            self.k.run_cycle()
        calls.assert_called_once_with('eth_getTransactionReceipt', [txid])
        self.assertEqual(saved, self.k.path.read_bytes())
        self.assertEqual(self.k.poll_delay(240), 60)
        self.assertEqual(json.loads(self.k.health_path.read_bytes())['status'], 'awaiting_receipt')

    def test_cold_restart_before_execute_requires_a_new_sample(self):
        self.seed(480)
        self.cycle(600)
        saved = self.k.path.read_bytes()
        self.k = monitor.Keeper(self.cfg, rpc=self.rpc)
        self.assertEqual(saved, self.k.path.read_bytes())
        self.rpc.record = (1, self.start, self.start+601, self.rpc.physical_side)
        self.cycle(780)
        self.assertEqual(self.estimates, ['reset', 'harvest'])
        self.assertTrue(self.k.state[monitor.CONFIRMATION_RESETS]['7'])
        self.assertNotIn('7', self.k.state[monitor.PORTFOLIO_STATE_NAMESPACE])
        self.draw.assert_called_once()

    def test_no_private_or_outdated_observation_failure_in_summary(self):
        for state, reason in [('not_reviewed_this_cycle','observation_estimate_stale'),
                              ('reviewed_this_cycle','private payload')]:
            view = health.summary({'gas_review': {'state': state, 'observation_failure': reason}})
            self.assertNotIn('observation_failure', view)
            self.assertNotIn('private', json.dumps(view))
