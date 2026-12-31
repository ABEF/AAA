"""Only new Entry quota, meter and pricing behavior. No live RPC or signatures."""
from contextlib import redirect_stdout
import io
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
import entry_billing as billing
import entry_quota as quota


class Billing(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = billing.workloads()

    def pair(self, **kw):
        return billing.quote(self.data, plan='pro', direct_waves=1, approval_waves=1, **kw)

    def test_free_team_rejects_all_six_single_previews(self):
        for name, calls in (('activate_eth',430), ('increase_eth',432), ('activate_zzz',432),
                            ('increase_zzz',434), ('activate_zzz_approval',430), ('increase_zzz_approval',432)):
            r = billing.quote(self.data, plan='free', extra={name:1}, minute_cap=10000)
            self.assertEqual(r['insufficient'], ['minute_calls'])
            self.assertIsNone(r['cycle']['estimated_team_bill_usd'])
            self.assertEqual(r['window']['cap'],120)
            self.assertEqual(r['window']['total_calls'],calls)
            self.assertEqual(r['limits']['entry_seconds'],25)

    def test_combined_minute_does_not_discount_batches_or_count_reads_twice(self):
        r = self.pair(minute_cap=4414, peak_cap=472)
        self.assertEqual(r['insufficient'],[])
        self.assertFalse(r['provider_qualified'])
        w = r['window']
        self.assertEqual((w['previews'],w['wallet_reads'],w['preview_and_wallet_posts']),(8,4,946))
        self.assertEqual((w['total_calls'],sum(w['by_method'].values())),(4414,4414))
        self.assertEqual(w['by_method']['eth_chainId'],2220)
        self.assertEqual(w['by_method']['debug_traceCall'],12)
        self.assertEqual(w['gross_usage_usd'],'0.026484')
        self.assertEqual(self.pair(minute_cap=4413,peak_cap=471)['insufficient'],
                         ['minute_calls','observed_peak_calls'])
        self.assertEqual(self.pair(minute_cap=4414,additional_calls=1)['insufficient'],['minute_calls'])

    def test_fresh_preview_is_separate_after_approval(self):
        r = billing.quote(self.data, plan='pro', extra={'activate_zzz_approval':1,'activate_zzz':1})
        self.assertEqual(r['window']['total_calls'],862)
        self.assertEqual(r['window']['gross_usage_usd'],'0.005172')
        self.assertIsNone(r['window']['max_separate_wave_calls_per_second'])
        self.assertEqual(r['window']['by_method']['debug_traceCall'],2)

    def test_team_credits_applied_once_with_exact_overage(self):
        r = self.pair(windows_per_day=100)
        self.assertEqual(r['cycle']['calls'],13242000)
        self.assertEqual(r['cycle']['rpc_usd'],'79.452000')
        self.assertEqual(r['cycle']['estimated_team_bill_usd'],'49.000000')
        full = self.pair(windows_per_day=100,other_usage_microusd=120548001)
        self.assertEqual(full['cycle']['estimated_team_bill_usd'],'49.000001')
        free = billing.quote(self.data,plan='free',direct_waves=1,other_usage_microusd=25000000)
        self.assertIn('free_credit_exhausted',free['insufficient'])

    def test_meter_requires_two_values_and_no_auto_approval(self):
        self.assertIsNone(self.pair()['meter_comparison'])
        r = self.pair(meter_calls=4414,meter_microusd=26484)
        self.assertFalse(r['provider_qualified'])
        self.assertEqual(r['meter_comparison'],dict(calls_delta=0,usage_delta_microusd=0))
        for calls,cost in ((946,26484),(4414,26485)):
            bad = self.pair(meter_calls=calls,meter_microusd=cost)
            self.assertEqual(bad['insufficient'],['meter_mismatch'])
            self.assertIsNone(bad['cycle']['estimated_team_bill_usd'])
        for kw in (dict(meter_calls=1),dict(meter_microusd=2),dict(minute_cap=True),dict(days=0),
                   dict(days=32),dict(windows_per_day=1441),dict(other_usage_microusd=-1),
                   dict(extra={'grow':1}),dict(extra={'increase_zzz':False})):
            with self.assertRaises(ValueError):
                self.pair(**kw)

    def test_cli_shortfall(self):
        out = io.StringIO()
        with patch.object(sys,'argv',['plan','--plan','free','--direct-waves','1']), redirect_stdout(out):
            self.assertEqual(billing.main(),1)
        self.assertEqual(json.loads(out.getvalue())['window']['total_calls'],2334)


class Probe(unittest.TestCase):
    def test_header_filter_and_stop_on_refusal(self):
        class Reply:
            status = 429
            def getheader(self,key):
                return {'retry-after':'12','ratelimit-limit':'unknown','cookie':'ignore'}.get(key)
        with patch.object(quota.http.client,'HTTPSConnection') as conn:
            conn.return_value.getresponse.return_value = Reply()
            r = quota.sample()
        self.assertFalse(r['control_passed'])
        self.assertEqual(len(r['samples']),1)
        self.assertEqual(r['samples'][0]['headers'],{'retry-after':12,'ratelimit-limit':'non_numeric'})
        conn.return_value.close.assert_called_once()

    def test_public_batch_identity(self):
        req = [dict(id=3,method='eth_chainId'), dict(id=4,method='eth_getBlockByNumber')]
        a = dict(id=3, jsonrpc='2.0',result='0x1237')
        b = dict(id=4, jsonrpc='2.0',result=dict(number='0x0',hash=quota.GENESIS))
        quota.validate(json.dumps([b,a]),req)
        for replies in ([a,a],[b],[b,dict(a,result='0x1')],[a,dict(b,result={})],[a,dict(b,error={})]):
            with self.assertRaises(ValueError):
                quota.validate(json.dumps(replies),req)


if __name__ == '__main__':
    unittest.main()
