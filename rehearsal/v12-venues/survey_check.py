"""Focused refusal controls for the survey, not a live provider client."""
from copy import deepcopy
from io import BytesIO
import unittest

from assess import header, inputs, rebuild, run_current
from quotes import classify
from capacity_review import price_band
from survey import HOSTS, Public, keccak256, raw, word


class Checks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data,cls.events,cls.proof,_=inputs()
        cls.pools,cls.keys=header(cls.data,cls.events)
        cls.books={k:rebuild(cls.pools[k],cls.events) for k in cls.keys}

    def test_batch_refuses_duplicate_and_mutation(self):
        class Fake:
            def open(self,*args,**kwargs):
                return BytesIO(raw([dict(id=1,jsonrpc='2.0',result='0x1237')]*2))
        q=Public()
        q.http=Fake()
        with self.assertRaisesRegex(ValueError,'Mismatched reply'):
            q._send(HOSTS[0],[('eth_chainId',[])]*2,False)
        with self.assertRaisesRegex(ValueError,'Read only'):
            q._send(HOSTS[0],[('unsupported',[])],False)

    def test_identity_and_receipt(self):
        changed=deepcopy(self.data)
        changed['pools'][0]['spacing']+=1
        with self.assertRaisesRegex(ValueError,'Survey input'):
            header(changed,self.events)
        key=self.keys[0]
        sel=lambda s:keccak256(s.encode())[:4]
        inner=sel('NotEnoughLiquidity(bytes32)')+word(key)
        payload=sel('UnexpectedRevertBytes(bytes)')+word(32)+word(36)+inner+bytes(28)
        refusal=dict(error=3,revert='0x'+payload.hex())
        self.assertEqual(classify(key,refusal)['status'],'incomplete_input')
        self.assertEqual(classify(self.keys[1],refusal)['status'],'opaque_refusal')
        self.assertEqual(classify(key,dict(error=3))['status'],'opaque_refusal')

    def test_public_quotes_and_negative_controls(self):
        def read(proof):
            return run_current(self.data,proof,self.pools,self.books)
        self.assertEqual(read(self.proof)['quoted'],dict(quoted=31,incomplete_input=49))
        changed=deepcopy(self.proof)
        changed['calls']='0'*64
        with self.assertRaisesRegex(ValueError,'calldata'):
            read(changed)
        changed=deepcopy(self.proof)
        row=next(x for x in changed['orders'] if x['replies'][0]['status']=='quoted')
        row['replies'][0]['amount_out']+=1
        with self.assertRaisesRegex(ValueError,'Unmatched'):
            read(changed)
        row['replies'][1]['amount_out']+=1
        with self.assertRaisesRegex(ValueError,'Raw output'):
            read(changed)

    def test_band_endpoints(self):
        for key in self.keys:
            p=self.pools[key]['sqrt_x96']
            lo,hi=price_band(p)
            allowed=lambda x: abs((x*10**18//p)**2//10**18-10**18)<=2*10**16
            self.assertTrue(allowed(lo) and allowed(hi))
            self.assertFalse(allowed(lo-1) or allowed(hi+1))


if __name__=='__main__':
    unittest.main()
