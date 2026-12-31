"""V12 unsigned observation admission with the real keeper and an isolated RPC transcript."""
import copy
import json
import unittest
from unittest.mock import patch

from keeper import health, monitor
from tests_python import test_keeper_v12_review as fixture
from tests_python.test_keeper_v12_writer import make_release_config
from zzz_ops.abi import calldata
from zzz_ops.rpc import RpcError


class ObservationMaturity(unittest.TestCase):
    def setUp(self):
        f = fixture.FixedArtworkKeeperReview()
        self.addCleanup(f.doCleanups)
        f.setUp()
        rpc = self.rpc = f.rpc
        cfg = make_release_config(f.path.parent)
        cfg.update(contracts=f.cfg['contracts'], code_hashes=f.cfg['code_hashes'],
                   idle_compounding_budget=rpc.budget, submission_fee_profile=2)
        original = rpc.call
        self.requests = []
        self.estimates = []
        self.after_estimate = None
        self.limit = None
        anchor = dict(blockHash='0x'+'ab'*32, requireCanonical=True)

        def call(method, params):
            self.requests.append(method)
            if method == 'eth_chainId':
                return 4663
            if method == 'eth_getCode' and params[1] == 'latest':
                return rpc.code(params[0])
            if method == 'eth_estimateGas' or (method == 'eth_call' and 'from' in params[0]):
                tx, tag = params
                self.assertEqual(tx['data'], calldata('observe(uint256)', 7))
                self.assertEqual(tx['to'], rpc.contracts['rebalance_confirmation'])
                self.assertEqual(tx['from'], cfg['sender'])
                self.assertEqual(int(tx['gas'], 16), 24_000_000)
                ready = rpc.sample()[2]
                if method == 'eth_call':
                    self.assertEqual(tag, anchor)
                    return f'0x{int(ready):064x}'
                self.assertEqual(tag, '0x64')
                # The two observed local branch estimates, before adding the full 25%.
                estimate = self.limit or (1_121_849 if ready else 845_301)
                self.estimates.append(estimate)
                if self.after_estimate:
                    self.after_estimate()
                return hex(estimate)
            return original(method, params)

        rpc.call = call
        self.k = monitor.Keeper(cfg, rpc=rpc, initialize_v12=True)
        self.k.state['next_nonce'] = 0
        self.k.save()

    def attempt(self, age, since, *, unlock=0, reset=False):
        rpc = self.rpc
        rpc.position[6] = rpc.now - 43_200 + unlock
        rpc.record = ((1, rpc.now-age, rpc.now-since, rpc.physical_side) if age else (0, 0, 0, 0))
        snapshot = copy.deepcopy(self.k.state)
        saved = self.k.path.read_bytes()
        with patch.object(monitor, 'log') as events, patch.object(monitor, 'run_cast') as signer:
            self.assertFalse(self.k.submit('rebalance_confirmation', 'observe(uint256)', (7,),
                                           'rebalance_observation:7'))
            signer.assert_not_called()
        for field in ('spent', 'next_nonce', 'pending'):
            self.assertEqual(self.k.state.get(field), snapshot.get(field))
        if reset:
            snapshot.setdefault(monitor.CONFIRMATION_RESETS, {})['7'] = True
            self.assertEqual(json.loads(self.k.path.read_bytes()), snapshot)
        else:
            self.assertEqual(self.k.path.read_bytes(), saved)
        return any(row.args[0] == 'dry_run' for row in events.call_args_list)

    def test_regular_samples_renew_until_maturity_is_reachable(self):
        for age, since in ((0, 0), (240, 240), (480, 240)):
            with self.subTest(age=age):
                self.assertTrue(self.attempt(age, since))
        self.assertEqual([845_301]*3, self.estimates)

    def test_599_cooldown_wake_defers_then_reprices_mature_observation(self):
        self.assertFalse(self.attempt(599, 119))
        self.assertFalse(self.attempt(599, 299))  # Exactly one valid second left.
        self.assertEqual([], self.estimates)
        self.rpc.now += 2
        self.assertTrue(self.attempt(601, 121))
        self.assertEqual([1_121_849], self.estimates)
        self.assertEqual(self.k.gas_review_health['last_review']['padded_gas_required'], 1_402_312)

    def test_mature_record_avoids_cooldown_boundary_but_renews_when_needed(self):
        self.assertFalse(self.attempt(601, 121, unlock=1))
        self.assertEqual([], self.estimates)
        self.assertTrue(self.attempt(601, 240, unlock=61))
        self.assertTrue(self.attempt(601, 301))  # Expired, so a new window starts.
        self.assertEqual([845_301, 845_301], self.estimates)

    def test_changed_eligibility_discards_quote(self):
        self.after_estimate = lambda: setattr(self.rpc, 'reference', 1)
        self.assertFalse(self.attempt(601, 121, reset=True))
        self.assertEqual([1_121_849], self.estimates)
        self.assertEqual('observation_estimate_stale', self.k.gas_review_health['last_review']['reason'])
        public = health.summary({'gas_review': self.k.gas_review_health})
        self.assertEqual('observation_estimate_stale', public['gas_review']['reason'])

    def test_schedule_keeps_first_sample_and_jitter_across_early_wake(self):
        k, rpc = self.k, self.rpc
        start = rpc.now-480
        rpc.position[6] = start+599-43_200
        rpc.record = (1, start, start+480, rpc.physical_side)
        k._confirmation_seen_buckets.add(7)

        def due(age):
            rpc.now = start+age
            with patch('keeper.monitor.time.time',return_value=rpc.now):
                return k._confirmed_rebalance_due(7,'same main',rpc.now)

        with patch.object(monitor,'log'), patch('keeper.monitor.secrets.randbelow',return_value=60) as draw:
            self.assertFalse(due(480))
            self.assertEqual(start+599,k.state[monitor.PORTFOLIO_STATE_NAMESPACE]['7']['next_check_at'])
            self.assertFalse(due(599))
            self.assertIsNone(k._rebalance_observation_due)
            self.assertEqual(start+600,k.state[monitor.PORTFOLIO_STATE_NAMESPACE]['7']['next_check_at'])
            draw.assert_not_called()
            self.assertFalse(due(600))
            self.assertEqual(7,k._rebalance_observation_due)
            self.assertEqual(start+720,k.state[monitor.PORTFOLIO_STATE_NAMESPACE]['7']['execute_after'])
            rpc.record = (1,start,start+601,rpc.physical_side)
            self.assertFalse(due(719))
            self.assertTrue(due(720))
            draw.assert_called_once_with(241)

    def test_sample_replacement_discards_quote_without_repricing(self):
        self.after_estimate = lambda: setattr(self.rpc, 'record',
            (1, self.rpc.now-601, self.rpc.now, self.rpc.physical_side))
        self.assertFalse(self.attempt(601, 121))
        self.assertEqual([1_121_849], self.estimates)
        self.assertEqual('observation_estimate_stale', self.k.gas_review_health['last_review']['reason'])

    def test_later_head_requires_original_canonical_height_and_unchanged_window(self):
        k, rpc = self.k, self.rpc
        rpc.record = (1, rpc.now-601, rpc.now-120, rpc.physical_side)
        quote = k._confirmation_status(7)
        newer = dict(quote, block_number=101, block_hash='0x'+'cd'*32, block_timestamp=rpc.now+1)
        old = dict(number=hex(100),hash=quote['block_hash'],timestamp=hex(rpc.now))
        with patch.object(rpc,'call',return_value=old) as canonical:
            self.assertFalse(k._observation_quote_changed(7,quote,newer))
            canonical.assert_called_once_with('eth_getBlockByNumber',['0x64',False])
        with patch.object(rpc,'call',return_value=dict(old, hash='0x'+'fe'*32)), patch.object(monitor,'log'):
            self.assertTrue(k._observation_quote_changed(7,quote,newer))
        self.assertTrue(k.state[monitor.CONFIRMATION_RESETS]['7'])
        self.assertIsNone(k.state['pending'])

    def test_pending_intent_precedes_every_rpc(self):
        self.k.state['pending'] = dict(nonce=0, key='harvest:7', to=self.k.contracts['vault'],
            data=calldata('collectFees(uint256,uint256)', 7, self.rpc.now+180), value=0, hash=None,
            day='2026-12-31', fee_review=dict(schema=1, gas_limit=100000, max_fee_per_gas=3,
                l1_fee_allowance_wei=0, maximum_cost_wei=300000, receipt_fee_policy='included'))
        self.k.save()
        self.requests.clear()
        self.assertFalse(self.attempt(601, 121))
        self.assertEqual([], self.requests)

    def test_exact_cap_then_one_more_estimated_gas(self):
        self.limit = 19_200_000
        self.assertTrue(self.attempt(601, 121))
        self.assertEqual(self.k.gas_review_health['last_review']['padded_gas_required'],24_000_000)
        self.limit = 19_200_001
        self.assertFalse(self.attempt(601, 121))
        review = self.k.gas_review_health['last_review']
        self.assertEqual((review['reason'], review['padded_gas_required']), ('gas_limit_cap', 24_000_002))

    def test_observation_final_head_cannot_retreat_or_change_hash(self):
        now = self.rpc.now
        quote = self.k._confirmation_status(7)
        original = dict(number=hex(100),hash=quote['block_hash'],timestamp=hex(now))
        for change in (dict(number=hex(99)),dict(hash='0x'+'de'*32),dict(timestamp=hex(now-1)),
                       dict(number=hex(101),timestamp=hex(now-1))):
            with self.subTest(change=change), patch.object(self.rpc,'call',return_value=dict(original,**change)):
                with self.assertRaises(RpcError):
                    self.k._head(observation=quote)
        self.assertIsNone(self.k.state['pending'])

    def test_recheck_outage_reports_unavailable_and_preserves_reset(self):
        saved = self.k.path.read_bytes()
        with patch.object(monitor,'log'), patch.object(monitor,'run_cast') as signer:
            original = self.k.rebalance_confirmation.status
            def unavailable(bucket):
                if self.estimates:
                    raise RpcError('Synthetic observation outage')
                return original(bucket)
            with patch.object(self.k.rebalance_confirmation,'status',side_effect=unavailable):
                self.rpc.record=(1,self.rpc.now-601,self.rpc.now-121,self.rpc.physical_side)
                with self.assertRaisesRegex(RpcError,'Synthetic observation outage'):
                    self.k.submit('rebalance_confirmation','observe(uint256)',(7,),'rebalance_observation:7')
            signer.assert_not_called()
        expected = json.loads(saved)
        expected.setdefault(monitor.CONFIRMATION_RESETS,{})['7']=True
        self.assertEqual(expected,json.loads(self.k.path.read_bytes()))
        public = health.summary({'gas_review': self.k.gas_review_health})
        self.assertEqual('observation_recheck_unavailable',public['gas_review']['reason'])
