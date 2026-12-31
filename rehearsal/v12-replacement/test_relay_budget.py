"""Only new adaptive gas and fee decisions for direct relay groups."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parent))
import relay_budget as tool
from test_remaining import snapshot,DIMS


def review(progress):
    plan = tool.grouped.grouped(*DIMS,progress=progress)
    return dict(dimensions=plan['dimensions'],snapshot_sha256=plan['snapshot_sha256'],
                max_rows=64,max_legs=8,chain_id=progress['source']['chain_id'],
                block_hash=progress['source']['block_hash'],relay='0x'+'68'*20,
                relay_code_hash='0x'+'65'*32,sender='0x'+'63'*20,operator_gas_limit=24_000_000,
                provider_gas_limit=26_000_000,block_gas_limit=33_000_000,
                max_fee_per_gas_wei=2,fee_cap_wei=48_000_000,quotes=[])


def add(progress, spec, gas):
    ask = tool.size(progress,spec)
    assert ask['status']=='needs_estimate'
    spec['quotes'].append(dict(request_sha256=ask['request_sha256'],inclusive_gas=gas,simulation_ok=True))
    return tool.size(progress,spec)


class RelayBudget(unittest.TestCase):
    def test_padding_and_exact_input(self):
        p = snapshot(export=[0]*6)
        r = review(p)
        out = add(p,r,19_200_000)
        self.assertEqual((out['status'],out['padded_gas']),('fits_reviewed_limits',24_000_000))
        self.assertFalse(out['ready_for_submission'] or out['production_approved'])
        self.assertEqual(out['maximum_fee_wei'],'48000000')
        for field,val in (('sender','0x'+'80'*20),('relay_code_hash','0x'+'12'*32),
                          ('max_rows',32),('max_fee_per_gas_wei',3),('chain_id',1)):
            with self.assertRaises(ValueError):
                tool.size(p,dict(r,**{field:val}))
        self.assertEqual(add(p,review(p),19_200_001)['reductions'][0]['padded'],24_000_002)

    def test_halve_each_domain_without_skipping(self):
        cases = [(snapshot(export=[1,0,0,0,0,0]),'export',32),
                 (snapshot(imported=[1001,1005,1001,1024,0,0]),'import',8),
                 (snapshot(complete=True),'fund',1),
                 (snapshot(complete=True,funds=71,returns=0),'return',1)]
        for p,stage,half in cases:
            r = review(p)
            a = tool.size(p,r)['next_group']
            ask = add(p,r,19_200_001)
            self.assertEqual((ask['stage'],ask['status']),(stage,'needs_estimate'))
            g = ask['next_group']
            if 'indices' in a:
                self.assertEqual(g,dict(a,indices=a['indices'][:half]))
            else:
                self.assertEqual(g,dict(a,stop=a['cursor']+half))
            self.assertEqual(add(p,r,12_000_001)['padded_gas'],15_000_002)

    def test_smaller_limits_and_single_row_stop(self):
        p = snapshot(export=[0]*6)
        r = dict(review(p),provider_gas_limit=1_000_000)
        for expected in [32,16,8,4,2,1]:
            self.assertEqual(add(p,r,800_001)['max_rows'],expected)
        stop = add(p,r,800_001)
        self.assertEqual(stop['status'],'single_item_over_limit')
        self.assertIsNone(stop['next_group'])
        stop = add(p,dict(review(p),fee_cap_wei=2_499_999),1_000_000)
        self.assertEqual(stop['status'],'fee_limit_exceeded')
        self.assertIsNone(stop['next_group'])
        self.assertEqual(stop['reductions'],[])

    def test_bad_evidence_never_triggers_a_split(self):
        p = snapshot(imported=[0]*6)
        r = review(p)
        add(p,r,19_200_001)
        for key,value in (('inclusive_gas',True),('inclusive_gas',0),('simulation_ok',False),
                          ('simulation_ok',1),('request_sha256','bad')):
            bad = deepcopy(r)
            bad['quotes'][0][key] = value
            with self.assertRaises(ValueError):
                tool.size(p,bad)
        with self.assertRaises(ValueError):
            tool.size(p,dict(r,quotes=r['quotes']*2))
        with self.assertRaises(ValueError):
            tool.size(snapshot(complete=True,funds=71),r)
        with self.assertRaises(ValueError):
            tool.size(snapshot(imported=[1,0,0,0,0,0]),r)


if __name__=='__main__':
    unittest.main()
