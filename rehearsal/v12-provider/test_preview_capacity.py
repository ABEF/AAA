"""Only the combined provider-planning extension. No live RPC or browser execution."""
from contextlib import redirect_stderr, redirect_stdout
from hashlib import sha256
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import preview_capacity as tool


class PreviewPlan(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = tool.SOURCE.read_bytes()
        cls.samples = tool.measurements(cls.raw)

    def plan(self, **kw):
        return tool.screen(*self.samples, **kw)

    def test_ubuntu_binding_methods_limits_and_no_approval_trace(self):
        opts = dict(ubuntu_binding_entry=True, mixed_runs=0, direct_waves=1, approval_waves=1)
        plan = self.plan(**opts, rolling_minute_calls=2333, peak_methods=471, reserve_ms=3000)
        self.assertEqual(plan['entry_profile'], 'ubuntu_binding')
        self.assertEqual(plan['release'], tool.capacity.RELEASE)
        self.assertFalse(plan['provider_qualified'])
        self.assertEqual(plan['comparison'], dict(daily_posts=946, daily_calls=4414,
                                                  batch_limit=16, peak_posts=55, peak_methods=472))
        self.assertEqual(set(plan['insufficient']), {'rolling_minute_calls','peak_methods'})
        self.assertEqual(plan['entry_rolling_minute_minimum'], 2334)
        self.assertEqual(plan['grouped_samples']['activate_zzz_approval']['modeled_rpc_us'], 11386244)
        self.assertEqual(plan['grouped_samples']['increase_zzz']['modeled_rpc_us'], 11599819)
        self.assertEqual(self.plan(**opts, average_post_us=274999, reserve_ms=3000)['insufficient'], [])
        refused = self.plan(**opts, average_post_us=275000, reserve_ms=3000)['insufficient']
        self.assertEqual(set(refused), {'latency.'+k for k in tool.ENTRY_NAMES if not k.endswith('_approval')})

    def test_ubuntu_binding_refuses_mixed_profiles_stale_and_invalid_proofs(self):
        raw = tool.UBUNTU_BINDING_SOURCE.read_bytes()
        for other in (raw+b' ', tool.ENTRY_SOURCE.read_bytes(), tool.BINDING_SOURCE.read_bytes()):
            with self.assertRaises(ValueError):
                tool.grouped_samples(other, ubuntu_binding=True)
        for option in ('binding_entry','grouped_entry'):
            with self.assertRaises(ValueError):
                self.plan(mixed_runs=0,direct_waves=1,ubuntu_binding_entry=True,**{option:True})
        for path, key, value in ((('public_probe','result'), 'controls_passed', False),
                                 (('public_probe','result','proofs','portfolio'), 'rows', 70),
                                 (('private_replay','result','direct','tls','entries',0), 'proof_rows', [105,125]),
                                 (('private_replay','result','approval','waves',0,'elapsed_ms'), 'primary',25000),
                                 (('binding_us',), '125', 10)):
            data = target = json.loads(raw)
            for part in path:
                target = target[part]
            target[key] = value
            changed = json.dumps(data).encode()
            with patch.object(tool,'UBUNTU_BINDING_PIN',sha256(changed).hexdigest()), self.assertRaises(ValueError):
                tool.grouped_samples(changed, ubuntu_binding=True)

    def test_binding_all_six_profiles_and_strict_budget(self):
        samples = json.loads(tool.BINDING_SOURCE.read_bytes())['profiles']
        prior = json.loads(tool.ENTRY_SOURCE.read_bytes())['profiles']
        options = dict(binding_entry=True, mixed_runs=0, reserve_ms=3000)
        total = sum(p['methods'] for p in samples.values())
        plan = self.plan(**options, extra=dict.fromkeys(tool.ENTRY_NAMES, 1), daily_calls=total-1)
        self.assertEqual(plan['release'], tool.capacity.RELEASE)
        self.assertEqual(plan['entry_profile'], 'windows_binding')
        self.assertEqual(plan['insufficient'], ['daily_calls'])
        self.assertEqual(plan['comparison']['daily_calls'], total)
        self.assertEqual(plan['comparison']['daily_posts'], sum(p['posts'] for p in samples.values()))
        self.assertIsNone(plan['comparison']['peak_methods'])
        for key in tool.ENTRY_NAMES:
            row = samples[key]
            self.assertLess(row['methods'], prior[key]['methods'])
            self.assertEqual(plan['grouped_samples'][key]['sample_methods'], row['methods'])
            self.assertEqual(plan['grouped_samples'][key]['modeled_rpc_us'], row['fresh_estimate_us'])
        key = 'increase_zzz'
        boundary = (22000000-1)//samples[key]['posts']
        self.assertFalse(self.plan(**options, extra={key:1}, average_post_us=boundary)['insufficient'])
        self.assertEqual(self.plan(**options, extra={key:1}, average_post_us=boundary+1)['insufficient'],
                         ['latency.'+key])
        with self.assertRaises(ValueError):
            self.plan(**options, extra={key:1}, age_ms=117000)

    def test_binding_waves_include_wallet_reads_and_distinguish_approvals(self):
        data = json.loads(tool.BINDING_SOURCE.read_bytes())
        direct, approval = (data['windows'][k]['result']['rpc'] for k in ('direct', 'approval'))
        extra = data['profiles']['activate_zzz']
        peak = max(approval['peak_methods'], direct['peak_methods'])
        minimum = max(approval['methods'], direct['methods'], extra['methods'])
        plan = self.plan(binding_entry=True, mixed_runs=0, direct_waves=2, approval_waves=1,
                         extra={'activate_zzz':1}, rolling_minute_calls=minimum-1, peak_methods=peak)
        self.assertEqual(plan['entry_rolling_minute_minimum'], minimum)
        self.assertEqual(plan['insufficient'], ['rolling_minute_calls'])
        self.assertEqual(plan['comparison']['peak_methods'], peak)
        for field in ('methods', 'posts'):
            key = 'daily_calls' if field == 'methods' else 'daily_posts'
            self.assertEqual(plan['comparison'][key], 2*direct[field]+approval[field]+extra[field])
        only = self.plan(binding_entry=True, mixed_runs=0, approval_waves=1)
        self.assertEqual(set(only['grouped_samples']), {'activate_eth','increase_eth',
                                                        'activate_zzz_approval','increase_zzz_approval'})
        self.assertFalse(only['provider_qualified'])

    def test_binding_scopes_and_receipt_refusals(self):
        raw = tool.BINDING_SOURCE.read_bytes()
        for other in (raw+b' ', tool.ENTRY_SOURCE.read_bytes()):
            with self.assertRaises(ValueError):
                tool.grouped_samples(other, binding=True)
        with self.assertRaises(ValueError):
            tool.grouped_samples(raw)
        for bad in (dict(grouped_entry=True),dict(binding_entry=1),dict(mixed_runs=1),
                    dict(extra={'claim_lp_eth':1})):
            with self.assertRaises(ValueError):
                self.plan(**dict(dict(binding_entry=True, mixed_runs=0, direct_waves=1), **bad))
        # A freshly pinned file alone cannot turn a failed wave into a pass.
        for path, key, value in (((), 'release', tool.capacity.PREVIOUS_ENTRY_RELEASE),
                                 (('windows','approval'), 'wave', 'direct'),
                                 (('windows','direct','result','elapsed_ms'), 'primary', 25000),
                                 (('windows','approval','tls'), 'preview_methods', 0)):
            data = target = json.loads(raw)
            for part in path:
                target = target[part]
            target[key] = value
            changed = json.dumps(data).encode()
            with patch.object(tool,'BINDING_PIN',sha256(changed).hexdigest()), self.assertRaises(ValueError):
                tool.grouped_samples(changed, binding=True)

    def test_binding_cli_separates_releases(self):
        argv = ['plan','--mixed-runs','0','--approval-waves','1']
        for mode, release in (('--ubuntu-binding-entry',tool.capacity.RELEASE),
                              ('--binding-entry',tool.capacity.RELEASE),
                              ('--grouped-entry',tool.capacity.PREVIOUS_ENTRY_RELEASE)):
            out = io.StringIO()
            with patch.object(sys,'argv',argv+[mode]), redirect_stdout(out):
                self.assertEqual(tool.main(),0)
            report = json.loads(out.getvalue())
            self.assertEqual(report['release'], release)
            self.assertFalse(report['provider_qualified'])
        with patch.object(sys,'argv',argv+['--grouped-entry','--binding-entry']), redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit) as failed:
                tool.main()
            self.assertEqual(failed.exception.code, 2)

    def test_grouped_entry_methods_are_not_discounted(self):
        plan = dict(mixed_runs=0, grouped_entry=True, extra=dict.fromkeys(tool.ENTRY_NAMES, 1))
        actual = self.plan(**plan, batch_limit=15, daily_posts=668, daily_calls=6165)
        self.assertEqual(actual['comparison'], dict(daily_posts=668, daily_calls=6166,
            batch_limit=16, peak_methods=None, peak_posts=None))
        self.assertEqual(set(actual['insufficient']), {'daily_calls','batch_limit'})
        self.assertNotIn('scalar_samples', actual)
        self.assertIsNone(actual['optimistic_mixed_sequence_us'])
        self.assertFalse(actual['provider_qualified'])
        self.assertIn('extra_preview_peaks', actual['unspecified'])
        self.assertEqual(actual['grouped_samples']['increase_zzz']['sample_methods'], 1030)
        self.assertEqual(actual['grouped_samples']['increase_zzz']['sample_posts'], 112)

    def test_grouped_entry_limits_and_evidence(self):
        plan = dict(mixed_runs=0, grouped_entry=True, extra={'increase_eth':1}, reserve_ms=3000)
        self.assertFalse(self.plan(**plan, average_post_us=196428)['insufficient'])
        self.assertEqual(self.plan(**plan, average_post_us=196429)['insufficient'], ['latency.increase_eth'])
        combined = self.plan(**plan, single_runs=1)
        self.assertEqual(combined['comparison']['daily_calls'],27540+1028)
        self.assertEqual(combined['comparison']['daily_posts'],4572+112)
        for override in (dict(mixed_runs=1), dict(extra={}), dict(grouped_entry=1),
                         dict(extra={'claim_lp_eth':1}), dict(extra={'increase_zzz':-1}),
                         dict(age_ms=117000)):
            with self.assertRaises(ValueError):
                self.plan(**dict(plan, **override))
        with self.assertRaises(ValueError):
            tool.grouped_samples(tool.ENTRY_SOURCE.read_bytes()+b' ')
        with patch.object(tool.capacity, 'GROUPED_RELEASE', '0'*64), self.assertRaises(ValueError):
            tool.grouped_samples(tool.ENTRY_SOURCE.read_bytes())
        with patch.object(tool.capacity, 'RELEASE', '0'*64), self.assertRaises(ValueError):
            tool.grouped_samples(tool.ENTRY_SOURCE.read_bytes())

    def test_grouped_wave_limits_do_not_double_count_previews_or_peak_rates(self):
        plan = dict(mixed_runs=0, grouped_entry=True, direct_waves=2, approval_waves=1)
        result = self.plan(**plan, rolling_minute_calls=4717, peak_methods=649)
        self.assertEqual(result['comparison'],dict(daily_posts=1856,daily_calls=13900,
                         peak_posts=55,peak_methods=650,batch_limit=16))
        self.assertEqual(result['insufficient'],['rolling_minute_calls','peak_methods'])
        self.assertEqual(result['entry_rolling_minute_minimum'],4718)
        self.assertEqual(set(result['grouped_samples']), set(tool.ENTRY_NAMES))
        self.assertIn('overlap_and_other_minute_traffic',result['unspecified'])
        self.assertFalse(result['provider_qualified'])
        approval = self.plan(**dict(plan,direct_waves=0), rolling_minute_calls=4464,
                             peak_methods=628,peak_posts=55,daily_posts=548,daily_calls=4464)
        self.assertFalse(approval['insufficient'])
        self.assertEqual(set(approval['grouped_samples']), {'activate_eth','increase_eth',
                                                           'activate_zzz_approval','increase_zzz_approval'})
        # The boundary for a ZZZ approval differs from the direct deposit.
        only = self.plan(**dict(plan,direct_waves=0),age_ms=105650)
        self.assertEqual(only['insufficient'], ['latency.activate_eth', 'latency.increase_eth'])
        self.assertEqual(approval['entry_rolling_minute_minimum'],4464)
        more = self.plan(**plan,extra={'increase_zzz':1})
        self.assertEqual(more['comparison']['daily_posts'],1856+112)
        self.assertEqual(more['comparison']['daily_calls'],13900+1030)
        self.assertIn('extra_preview_peaks',more['unspecified'])
        for bad in (dict(rolling_minute_calls=False),dict(rolling_minute_calls=-1),dict(direct_waves=True),
                    dict(approval_waves=-1),dict(mixed_runs=1),dict(grouped_entry=False)):
            with self.assertRaises(ValueError):
                self.plan(**dict(plan,**bad))

    def test_grouped_projection_vs_quota_and_remaining_snapshot(self):
        plan = dict(mixed_runs=0, grouped_entry=True, extra={'activate_zzz_approval':1})
        result = self.plan(**plan,rolling_minute_calls=120, reserve_ms=3000)
        self.assertEqual(result['insufficient'],['rolling_minute_calls'])
        self.assertEqual(result['entry_rolling_minute_minimum'],1026)
        timing = result['grouped_samples']['activate_zzz_approval']
        self.assertEqual(timing['maximum_average_us'],199999)
        self.assertEqual(timing['modeled_rpc_us'],14200545)
        self.assertEqual(timing['modeled_margin_us'],7799455)
        for kw in (dict(average_post_us=200000,reserve_ms=3000),dict(age_ms=105800)):
            self.assertEqual(self.plan(**plan,**kw)['insufficient'],['latency.activate_zzz_approval'])
        self.assertFalse(self.plan(**plan,age_ms=105799)['insufficient'])
        self.assertFalse(self.plan(**plan,age_ms=105800,average_post_us=100000)['insufficient'])

    def test_grouped_cli_with_ubuntu_waves(self):
        out = io.StringIO()
        argv = ['plan','--mixed-runs','0','--grouped-entry','--direct-waves','1',
                '--approval-waves','1','--rolling-minute-calls','120','--reserve-ms','3000']
        with patch.object(sys,'argv',argv), redirect_stdout(out):
            self.assertEqual(tool.main(),1)
        result = json.loads(out.getvalue())
        self.assertEqual(set(result['grouped_samples']),set(tool.ENTRY_NAMES))
        self.assertEqual(result['comparison']['daily_calls'],9182)
        self.assertEqual(result['comparison']['daily_posts'],1202)
        self.assertEqual(result['insufficient'], ['rolling_minute_calls'])
        self.assertFalse(result['provider_qualified'])

    def test_receipt_and_source_drift(self):
        for raw in (self.raw+b' ', tool.capacity.PAIRED.read_bytes()):
            with self.assertRaises(ValueError):
                tool.measurements(raw)
        with tempfile.TemporaryDirectory() as name:
            temp = Path(name)
            (temp/'release').mkdir()
            intended = (tool.capacity.ROOT/'release/popl.json').read_bytes()
            path = temp/'release/popl.json'
            path.write_bytes(intended+b' ')
            with patch.object(tool.capacity,'ROOT',temp):
                with self.assertRaises(ValueError):
                    tool.measurements(self.raw)
                path.write_bytes(intended)
                first = temp/next(iter(json.loads(intended)['service_sha256']))
                first.parent.mkdir(parents=True,exist_ok=True)
                first.write_bytes(b'changed')
                with self.assertRaisesRegex(ValueError,'Service source mismatch'):
                    tool.measurements(self.raw)

    def test_independent_waves_and_no_double_count(self):
        actual = self.plan(single_runs=1,four_runs=1)
        self.assertEqual(actual['comparison'],dict(daily_posts=24688,daily_calls=117660,
            batch_limit=16,peak_posts=898,peak_methods=2658))
        self.assertFalse(actual['provider_qualified'])
        self.assertEqual(len(actual['unspecified']),6)
        self.assertEqual(self.plan(mixed_runs=2)['comparison']['daily_calls'],31918)
        self.assertEqual(self.plan(mixed_runs=2)['comparison']['peak_methods'],1155)
        self.assertEqual(self.plan(extra={'increase_eth':2})['comparison']['daily_calls'],15959+2056)

    def test_extra_previews_alone_do_not_invent_peak_rates(self):
        result = self.plan(mixed_runs=0,extra=dict.fromkeys(tool.NAMES,1),peak_methods=10000)
        self.assertEqual(result['comparison']['daily_posts'],3888)
        self.assertEqual(result['comparison']['daily_calls'],3888)
        self.assertIsNone(result['comparison']['peak_methods'])
        self.assertIn('peak_methods',result['unspecified'])

    def test_admission_timing_and_strict_integer_boundary(self):
        self.assertEqual(self.plan(average_post_us=24319)['insufficient'],[])
        self.assertEqual(self.plan(average_post_us=24320)['insufficient'],['latency.increase_eth'])
        self.assertEqual(self.plan(age_ms=100000,reserve_ms=1000)['preview_ms'],19000)
        self.assertEqual(self.plan(age_ms=102800)['insufficient'],['mixed_pacing'])
        exact = self.plan(mixed_runs=0,extra={'claim_lp_eth':1},reserve_ms=1200,average_post_us=70000)
        self.assertEqual(exact['insufficient'],['latency.claim_lp_eth'])
        self.assertEqual(exact['scalar_samples']['claim_lp_eth']['maximum_average_us'],69999)

    def test_limits_and_unknown_inputs(self):
        plan = dict(daily_posts=7875,daily_calls=15959,peak_posts=898,peak_methods=1155,batch_limit=16)
        self.assertEqual(self.plan(**plan)['insufficient'],[])
        for name in plan:
            self.assertEqual(self.plan(**dict(plan,**{name:plan[name]-1}))['insufficient'],[name])
        for bad in (dict(mixed_runs=0),dict(mixed_runs=False),dict(daily_calls=1.5),
                    dict(extra={'grow':2}),dict(extra={'increase_eth':True}),
                    dict(average_post_us=0),dict(average_post_us=True),dict(age_ms=120000),
                    dict(reserve_ms=25000),dict(mixed_runs=0,single_runs=1,average_post_us=2000)):
            with self.assertRaises(ValueError):
                self.plan(**bad)

    def test_combined_latency_and_unmeasured_bursts(self):
        # Each operation individually fits. The primary browser still expires.
        report = self.plan(age_ms=22000,average_post_us=24000)
        self.assertEqual(report['insufficient'],['mixed_sequence'])
        self.assertEqual(report['optimistic_mixed_sequence_us'],6200000+3888*24000)
        self.assertEqual(self.plan(average_post_us=1000)['optimistic_mixed_sequence_us'],
                         6200000+3080*1000+11000000)
        mixed = self.plan(extra={'claim_lp_eth':2},peak_posts=898,peak_methods=1155)
        self.assertIn('extra_preview_peaks',mixed['unspecified'])
        self.assertEqual(mixed['comparison']['peak_posts'],898)

    def test_cli_quota_shortfall(self):
        stdout = io.StringIO()
        with patch.object(sys,'argv',['plan','--extra-increase-eth','1','--daily-calls','16986']),redirect_stdout(stdout):
            self.assertEqual(tool.main(),1)
        self.assertEqual(json.loads(stdout.getvalue())['insufficient'],['daily_calls'])


if __name__ == '__main__':
    unittest.main()
