"""Focused checks of the offline quota comparison. No network or wallet suite."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import capacity


class Sizing(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = capacity.WORKLOAD.read_bytes()
        cls.runs = capacity.workloads(cls.raw)

    def test_counts_include_the_lost_preflight_only_once(self):
        for name, calls, posts, cu, slots, minimum in (
                ('k2', 31654, 6042, 83646, 5251, (51, 264)),
                ('k1', 90616, 16969, 226584, 3451, (142, 756))):
            report = capacity.size(self.runs[name])
            self.assertEqual(report['accepted_methods'], calls)
            self.assertEqual(report['attempted_methods'], calls + int(name == 'k1'))
            self.assertEqual(report['attempted_posts'], posts)
            self.assertEqual(report['accepted_nodeflare_cu'], cu)
            self.assertEqual(report['ideal_equal_cost_intervals'], slots)
            self.assertEqual(report['minimum_for_one_run'], dict(
                posts_s=minimum[0], methods_s=minimum[1], daily_calls=report['attempted_methods'], batch_limit=16))
            self.assertFalse(report['provider_qualified'])
            self.assertEqual(len(report['unspecified']), 4)

    def test_grouped_plan_and_baseline_have_separate_source_pins(self):
        raw = capacity.WINDOWS.read_bytes()
        with self.assertRaises(ValueError):
            capacity.workloads(raw)
        with self.assertRaises(ValueError):
            capacity.workloads(self.raw, windows=True)
        for key, row in capacity.workloads(raw, windows=True).items():
            old = capacity.size(self.runs[key.replace('w','k')])
            current = capacity.size(row, daily_calls=20000)
            self.assertEqual(current['insufficient'], ['daily_calls'])
            self.assertFalse(current['provider_qualified'])
            for field in ('accepted_methods','attempted_methods','accepted_nodeflare_cu'):
                self.assertEqual(current[field], old[field])
            self.assertEqual(current['ideal_equal_cost_intervals'], 3338 if key=='w2' else 2546)
            self.assertEqual(current['minimum_for_one_run']['posts_s'],43 if key=='w2' else 119)
            self.assertLess(current['attempted_posts'],old['attempted_posts'])
            with self.assertRaises(ValueError):
                capacity.size(dict(row, anchor_pairs={}))

    def test_integrity_counts_opening_and_retry_with_no_extra_posts(self):
        raw = capacity.INTEGRITY.read_bytes()
        with self.assertRaises(ValueError):
            capacity.workloads(raw, integrity=True, windows=True)
        for invalid in (self.raw, capacity.WINDOWS.read_bytes(), raw+b' '):
            with self.assertRaises(ValueError):
                capacity.workloads(invalid, integrity=True)
        current = capacity.workloads(raw, integrity=True)
        baseline = capacity.workloads(capacity.WINDOWS.read_bytes(), windows=True)
        for name, clients, attempts in (('a2', 1, 31660), ('a1', 4, 90641)):
            before = capacity.size(baseline['w'+name[1]])
            report = capacity.size(current[name], daily_calls=attempts-1)
            self.assertEqual(report['insufficient'], ['daily_calls'])
            self.assertEqual(report['attempted_methods'], attempts)
            self.assertEqual(report['accepted_methods'], before['accepted_methods'] + 6*clients)
            self.assertEqual(report['accepted_nodeflare_cu'], before['accepted_nodeflare_cu'] + 18*clients)
            self.assertEqual(report['attempted_posts'], before['attempted_posts'])
            self.assertFalse(report['provider_qualified'])

    def test_quota_age_and_rounding(self):
        row = self.runs['k2']
        limits = dict(posts_s=51, methods_s=264, daily_calls=31654, batch_limit=16)
        ok = capacity.size(row, **limits)
        self.assertFalse(ok['provider_qualified'])
        self.assertEqual(ok['insufficient'], [])
        reduced = capacity.size(row, age_ms=2000, reserve_ms=1000, **limits)
        self.assertEqual(reduced['insufficient'], ['posts_s', 'methods_s'])
        self.assertLess(reduced['equal_post_budget_us'], ok['equal_post_budget_us'])
        for name in self.runs:
            constrained = capacity.size(self.runs[name], daily_calls=20000, batch_limit=15)
            self.assertEqual(constrained['insufficient'], ['daily_calls', 'batch_limit'])

    def test_reject_modified_workload_and_invalid_budget(self):
        with self.assertRaises(ValueError):
            capacity.workloads(self.raw+b' ')
        for args in (dict(age_ms=119999, reserve_ms=1), dict(age_ms=-1), dict(reserve_ms=-1),
                     dict(posts_s=True), dict(batch_limit=-1), dict(methods_s=0.5)):
            with self.assertRaises(ValueError):
                capacity.size(self.runs['k1'], **args)


if __name__ == '__main__':
    unittest.main()
