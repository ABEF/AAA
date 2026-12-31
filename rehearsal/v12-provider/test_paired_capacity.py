"""Only the current paired receipts and changed command selection. No network."""
import contextlib
import io
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
import capacity


class PairedSizing(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw=capacity.PAIRED.read_bytes()
        cls.rows=capacity.paired_workloads(cls.raw)

    def cli(self,*args,code=0):
        result=io.StringIO()
        with patch.object(sys,'argv',['capacity.py',*args]),contextlib.redirect_stdout(result):
            self.assertEqual(capacity.main(),code)
        return json.loads(result.getvalue())

    def test_receipt_identity_and_cli_default(self):
        for raw in (self.raw+b' ',capacity.INTEGRITY.read_bytes()):
            with self.assertRaises(ValueError):
                capacity.paired_workloads(raw)
        with patch.object(capacity,'ROOT',capacity.ROOT/'missing'):
            with self.assertRaises(OSError):
                capacity.paired_workloads(self.raw)
        latest=self.cli()
        self.assertFalse(latest['provider_qualified'])
        self.assertEqual(latest['planned_posts'],4572+12241)
        self.assertEqual(latest['comparison']['daily_calls'],27540+74160+1)
        self.assertEqual(set(self.cli('--integrity')),{'a1','a2'})
        for flag in ('--integrity','--windows','--previous'):
            with contextlib.redirect_stderr(io.StringIO()),self.assertRaises(SystemExit) as exc:
                self.cli(flag,'--four-runs','1')
            self.assertEqual(exc.exception.code,2)

    def test_daily_budget_combines_runs_without_double_counting_interrupts(self):
        # Both individual waves fit, but the pair can still exceed the quota.
        report=self.cli('--daily-calls','101700',code=1)
        self.assertEqual(report['insufficient'],['daily_calls'])
        four=report['workloads']['four']
        self.assertEqual(four['attempted_methods'],four['accepted_methods']+1)
        self.assertEqual(four['interrupted_preflights'],1)
        self.assertFalse(self.cli('--daily-calls','101701')['insufficient'])
        large=capacity.compare(self.rows,single_runs=7,four_runs=3)
        self.assertEqual(large['comparison']['daily_calls'],7*27540+3*74161)
        self.assertEqual(large['planned_posts'],7*4572+3*12241)

    def test_observed_peaks_and_average_are_separate(self):
        row=self.rows['single']
        actual=self.cli('--four-runs','0','--posts-s','39','--methods-s','230',
                        '--peak-methods',str(row['method_peak']-1),'--peak-posts',str(row['post_peak']),
                        '--batch-limit','16',code=1)
        self.assertEqual(actual['insufficient'],['peak_methods'])
        self.assertEqual(actual['unspecified'],['daily_calls'])
        self.assertEqual(actual['comparison']['peak_methods'],894)
        self.assertEqual(actual['comparison']['peak_posts'],116)
        self.assertEqual(set(actual['workloads']),{'single'})
        self.assertFalse(actual['provider_qualified'])
        four=self.cli('--single-runs','0','--age-ms','7000','--reserve-ms','13000',
                      '--posts-s','122','--methods-s','741','--batch-limit','15',code=1)
        self.assertEqual(four['available_ms'],100000)
        self.assertEqual(four['insufficient'],['posts_s','methods_s','batch_limit'])
        self.assertEqual(four['comparison']['posts_s'],123)
        self.assertEqual(four['comparison']['methods_s'],742)

    def test_no_time_or_no_work_is_not_a_pass(self):
        self.assertEqual(self.cli('--age-ms','94000',code=1)['insufficient'],['browser_pacing'])
        for args in (dict(single_runs=0,four_runs=0),dict(four_runs=-1),dict(single_runs=True),
                     dict(peak_posts=1.5),dict(peak_methods=-1),dict(age_ms=119999,reserve_ms=1)):
            with self.assertRaises(ValueError):
                capacity.compare(self.rows,**args)
