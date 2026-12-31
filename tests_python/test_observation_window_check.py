"""Use the actual pinned-read V12 review producer with a synthetic RPC and no service journal."""
import copy
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import unittest

from tests_python import test_keeper_v12_review as fixture


SCRIPT = Path(__file__).resolve().parents[1] / 'scripts/check-observation-window.py'
spec = importlib.util.spec_from_file_location('timing', SCRIPT)
timing = importlib.util.module_from_spec(spec)
spec.loader.exec_module(timing)


class ObservationWindowTest(unittest.TestCase):
    def setUp(self):
        f = fixture.FixedArtworkKeeperReview()
        self.addCleanup(f.doCleanups)
        f.setUp()
        self.f = f
        self.now = f.rpc.now

    def snapshot(self, age=599, since=119, unlock=0):
        rpc = self.f.rpc
        rpc.position = list(rpc.position)
        rpc.position[6] = self.now - 43200 + unlock
        rpc.record = (1, self.now-age, self.now-since, rpc.physical_side)
        report = self.f.inspect()
        self.assertFalse(self.f.path.exists())
        return report

    def test_paid_branch_599_to_600_and_mature_recheck(self):
        before = self.snapshot()
        out = timing.analyze(before, 7, self.now+1)
        self.assertEqual({'maturity': self.now+1}, out['boundaries'])
        self.assertEqual(self.now+181, out['last_valid_second'])
        mature = timing.analyze(self.snapshot(age=600, since=120), 7, self.now+1)
        self.assertEqual({}, mature['boundaries'])
        self.assertIs(mature['ready_for_submission'], False)

    def test_cooldown_and_strict_gap_are_independent(self):
        report = self.snapshot(age=603, since=299, unlock=1)
        self.assertEqual({'cooldown': self.now+1}, timing.analyze(report, 7, self.now+1)['boundaries'])
        self.assertEqual({'cooldown': self.now+1, 'sample_restart': self.now+2},
                         timing.analyze(report, 7, self.now+2)['boundaries'])
        self.assertEqual({'sample_restart': self.now+1},
                         timing.analyze(self.snapshot(age=603, since=300), 7, self.now+1)['boundaries'])

    def test_expiry_precedes_nominal_maturity_without_renewal(self):
        early = timing.analyze(self.snapshot(age=240, since=0), 7, self.now+360)
        self.assertTrue(early['needs_renewal_before_maturity'])
        self.assertEqual({'sample_restart': self.now+301}, early['boundaries'])
        exact = timing.analyze(self.snapshot(age=599, since=299), 7, self.now+1)
        self.assertFalse(exact['needs_renewal_before_maturity'])
        self.assertEqual({'maturity': self.now+1}, exact['boundaries'])

    def test_reject_stale_mixed_unmatched_and_unobserved(self):
        report = self.snapshot()
        for change in (dict(block_timestamp=self.now+1), dict(first_seen=True), dict(ready=True),
                       dict(reference_threshold_side=1), dict(manual=True), dict(observation_expires_at=self.now+182)):
            altered = copy.deepcopy(report)
            altered['operations'][0]['checks']['confirmation']['value'].update(change)
            with self.subTest(change=change), self.assertRaises(ValueError):
                timing.analyze(altered, 7, self.now+2)
        for other, bucket, through in ((report, 8, self.now+1), (report, 7, self.now),
                                       (self.snapshot(age=605, since=301), 7, self.now+1)):
            with self.assertRaises(ValueError):
                timing.analyze(other, bucket, through)

    def test_cli_crossing_and_invalid_input(self):
        path = self.f.path.parent / 'timing.json'
        command = [sys.executable, '-I', '-B', str(SCRIPT), '--review', str(path),
                   '--bucket', '7', '--through', str(self.now+1)]
        for report, rc in ((self.snapshot(), 2), (self.snapshot(age=601), 0), (None, 1)):
            path.write_text(json.dumps(report) if report else '{"key":"private","key":"sentinel"}', encoding='utf-8')
            result = subprocess.run(command, capture_output=True, timeout=10)
            self.assertEqual(rc, result.returncode, result.stderr)
            if rc == 1:
                self.assertNotIn(b'sentinel', result.stdout+result.stderr)
            else:
                self.assertIs(json.loads(result.stdout)['ready_for_submission'], False)
