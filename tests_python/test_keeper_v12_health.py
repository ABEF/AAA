"""V12 observability uses the unsigned writer's exact configuration and source identity."""
import copy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from keeper import alerts, health, v12_profile
from keeper.monitor import Keeper
from keeper.ops import health_check
from tests_python import test_keeper_v12_review as fixtures


class V12HeartbeatTests(unittest.TestCase):
    def setUp(self):
        fixture = fixtures.FixedArtworkKeeperReview()
        self.addCleanup(fixture.doCleanups)
        fixture.setUp()
        self.cfg = fixture.cfg
        self.path = fixture.path.with_name('heartbeat.json')
        self.cfg.update(keeper_release=12, health_path=str(self.path),
                        lock_path=str(fixture.path.with_name('keeper.lock')))
        self.keeper = Keeper(self.cfg, rpc=fixture.rpc, initialize_v12=True)
        # Exercise only the health writer and real policy readers. No signer,
        # initialization, submitted actions or existing journal is involved.
        self.keeper.state['next_nonce'] = 0
        self.keeper.canonical_lifecycle = 0
        self.keeper.preparing = False
        self.keeper.strategy_paused = False
        with patch.object(self.keeper,'cycle'), patch('keeper.monitor.log'), \
                patch('keeper.monitor.run_cast',side_effect=AssertionError('No signing')):
            self.assertTrue(self.keeper.run_cycle())
        self.data = json.loads(self.path.read_bytes())
        self.assertFalse(fixture.path.exists())

    def check(self, data, **kwargs):
        return health_check(self.cfg, snapshot=data, allow_dry_run=True, **kwargs)

    def test_exact_writer_profile_and_policy2_are_unsigned_only(self):
        original = self.path.read_bytes()
        accepted = health_check(self.cfg, allow_dry_run=True)
        self.assertTrue(accepted['ok'],accepted)
        self.assertIn('unsigned_keeper_only',health_check(self.cfg)['reasons'])
        self.assertEqual(self.data['v12_identity'], v12_profile.keeper_identity(self.cfg))
        self.assertEqual(set(v12_profile.SOURCE_FILES),set(self.data['source_files_sha256']))
        self.assertEqual(set(health.SOURCE_FILES),set(health.source_hashes()))
        self.assertEqual(2,self.data['rebalance_confirmation_health']['policy'][
            'last_observed']['maintenance_policy']['version'])
        self.assertEqual(original,self.path.read_bytes())
        self.assertIn('keeper_release_mismatch',
            self.check(dict(self.data,live=True,status='healthy_v2'))['reasons'])

    def test_release_and_both_observations_cannot_be_substituted(self):
        for field in [*v12_profile.REQUIRED,'v12_identity','source_files_sha256']:
            with self.subTest(field=field):
                snapshot = self.data.copy()
                snapshot.pop(field)
                self.assertIn('keeper_release_mismatch',self.check(snapshot)['reasons'])
        for field in ('keeper_release','canonical_schema','protocol_policy_version'):
            with self.subTest(field=field):
                self.assertFalse(health._health_profile_valid(dict(self.cfg,**{field:True})))
        self.assertFalse(health._health_profile_valid(
            {k:v for k,v in self.cfg.items() if k != 'keeper_release'}))
        bad = copy.deepcopy(self.data)
        bad['source_files_sha256']['keeper/v12_profile.py'] = 'f'*64
        self.assertIn('keeper_release_mismatch',self.check(bad)['reasons'])
        for period in ('lp_execution_health','rebalance_confirmation_health'):
            bad = copy.deepcopy(self.data)
            observation = (bad[period]['last_confirmed'] if period == 'lp_execution_health'
                           else bad[period]['policy']['last_observed'])
            observation['source_files_sha256'] = health.source_hashes()
            self.assertTrue(any(x.endswith('_source_mismatch') for x in self.check(bad)['reasons']))
        for field, attr, value in [('validated_capabilities','protocol_policy',1),
                                   ('maintenance_policy','version',1),
                                   ('maintenance_policy','fingerprint','0x'+'23'*32)]:
            bad = copy.deepcopy(self.data)
            bad['rebalance_confirmation_health']['policy']['last_observed'][field][attr] = value
            self.assertFalse(self.check(bad)['ok'])

    def test_pending_grace_requires_release_proof_even_without_fresh_observations(self):
        pending = copy.deepcopy(self.data)
        pending.update(pending=True,status='awaiting_receipt',last_success_at=None)
        pending['lp_execution_health'].update(state='pending_recovery', last_confirmed=None)
        pending['rebalance_confirmation_health']['policy'].update(
            state='pending_recovery', last_observed=None)
        reasons = self.check(pending)['reasons']
        self.assertIn('pending',reasons)
        self.assertLessEqual(set(reasons), alerts.PENDING_HEALTH_REASONS)
        pending['v12_identity'] = 'b'*64
        self.assertIn('keeper_release_mismatch',
                      set(self.check(pending)['reasons'])-alerts.PENDING_HEALTH_REASONS)

    def test_bounded_file_read_and_sanitized_malformed_status(self):
        bad = dict(self.data, active_revert_cooldowns='SENSITIVE',next_revert_retry_after='SENSITIVE',
                   preparation_active='SENSITIVE', canonical_state='SENSITIVE')
        result = self.check(bad)
        self.assertFalse(result['ok'])
        self.assertNotIn('SENSITIVE',json.dumps(result))
        for malformed in (b'{"status":"dry_run_v2","status":"failed"}',
                          self.path.read_bytes()+b' '*alerts.MAX_HEALTH_BYTES):
            self.path.write_bytes(malformed)
            with self.assertRaises(ValueError):
                health_check(self.cfg,allow_dry_run=True)
            self.assertEqual(malformed,self.path.read_bytes())


class ObserverIdentityTests(unittest.TestCase):
    def test_v12_observer_refuses_legacy_or_different_release_state(self):
        identity = '1'*64
        with tempfile.TemporaryDirectory() as root:
            path = Path(root)/'state.json'
            budget = alerts._Budget(60)
            fresh = alerts._load_state(path,budget,v12_identity=identity)
            self.assertEqual(identity,fresh['v12_identity'])
            legacy = alerts._load_state(path,budget)
            self.assertNotIn('v12_identity',legacy)
            path.touch()
            for record, marker, accepted in [(legacy,None,True),(fresh,identity,True),
                (legacy,identity,False),(fresh,None,False),(fresh,'2'*64,False)]:
                # Only Unix hosts can exercise the POSIX ownership reader.
                with patch.object(alerts,'_read',return_value=json.dumps(record).encode()):
                    if accepted:
                        self.assertEqual(record,alerts._load_state(path,budget,v12_identity=marker))
                    else:
                        with self.assertRaises(alerts.AlertRefusal):
                            alerts._load_state(path,budget,v12_identity=marker)
            self.assertEqual(b'',path.read_bytes())
