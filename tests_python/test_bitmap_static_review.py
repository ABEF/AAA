"""Current bitmap static-review adoption; no analyzer, compiler or EVM runs."""
import copy
import gzip
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
PUBLIC = ROOT / 'evidence/bitmap-static-20261203'
CHECKER = ROOT / 'scripts/check-slither-review.py'
SPEC = importlib.util.spec_from_file_location('bitmap_static_current_gate', CHECKER)
gate = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(gate)


class BitmapStaticReviewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.review_raw = (PUBLIC / 'static-review.json').read_bytes()
        cls.review = json.loads(cls.review_raw)
        cls.report_raw = gzip.decompress((PUBLIC / 'static-input.json.gz').read_bytes())
        cls.report = json.loads(cls.report_raw)

    def test_new_default_binds_actual_complete_bitmap_scan_and_current_sources(self):
        self.assertEqual(gate.DEFAULT_REVIEW, PUBLIC / 'static-review.json')
        self.assertEqual(hashlib.sha256(self.review_raw).hexdigest(),
                         '2df3907c973c554e049e439802eff9f3f483694d3a5b653fa5eecc285a889580')
        self.assertEqual(hashlib.sha256(self.report_raw).hexdigest(),
                         '854581c8b69fa5619226ec598cdc9db8cf7a816c9d563f30e759cd51b9a6c122')
        self.assertEqual(self.review['scope']['build'], 'activation-bitmap-20261202')
        self.assertEqual(self.review['scope']['total'], 604)
        self.assertEqual(self.review['scope']['individually_current_records'], 40)
        self.assertEqual(self.review['scope']['unique_exact_reused'], 564)
        self.assertEqual(len(self.report['results']['detectors']), 604)
        self.assertEqual(len(self.review['source_sha256_lf']), 64)
        self.assertEqual(gate.check(self.report, self.review), [])
        for name, pin in self.review['scope']['all100_compiler_source_raw_hashes_rechecked'].items():
            self.assertEqual(hashlib.sha256((ROOT / name).read_bytes()).hexdigest(), pin, name)
        self.assertFalse(self.review['independent_audit'])

    def test_frozen_f6_review_stays_exact_and_refuses_bitmap_scan(self):
        raw = (ROOT / 'reports/activation-final-six-20261118/static-review.json').read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(),
                         'a412c7d94917f1bdfd60a2adfa11dd3b2099e368b7c8769cc05a2db04388b9da')
        old = json.loads(raw)
        self.assertEqual(old['scope']['build'], 'activation-final-six-20261118')
        errors = gate.check(self.report, old)
        self.assertIn('Reviewed content changed: src/libraries/ExactRoyaltyAllocation.sol', errors)
        self.assertTrue(any(error.startswith('Unreviewed finding:') for error in errors))

    def test_real_cli_default_accepts_complete_scan_and_refuses_missing_or_failed_input(self):
        allowed = {'SYSTEMROOT', 'WINDIR', 'SYSTEMDRIVE', 'COMSPEC', 'PATHEXT',
                   'TEMP', 'TMP', 'USERPROFILE', 'LOCALAPPDATA', 'APPDATA', 'PROGRAMDATA'}
        env = {key: value for key, value in os.environ.items() if key.upper() in allowed}
        env['PYTHONDONTWRITEBYTECODE'] = '1'
        missing = copy.deepcopy(self.report)
        missing['results']['detectors'].pop()
        failed = copy.deepcopy(self.report)
        failed['success'] = False
        with tempfile.TemporaryDirectory() as name:
            folder = Path(name)
            for label, report, wanted in (('actual', self.report, True),
                                           ('missing', missing, False),
                                           ('failed', failed, False)):
                path = folder / (label + '.json')
                path.write_text(json.dumps(report), encoding='utf8')
                result = subprocess.run([sys.executable, '-B', '-X', 'utf8', str(CHECKER), str(path)],
                                        cwd=ROOT, env=env, capture_output=True, timeout=30)
                with self.subTest(case=label):
                    self.assertEqual(result.returncode, 0 if wanted else 1)
                    self.assertEqual(json.loads(result.stdout)['review_coverage_pass'], wanted)
                    self.assertFalse(json.loads(result.stdout)['independent_audit'])


if __name__ == '__main__':
    unittest.main()
