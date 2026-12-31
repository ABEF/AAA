"""New invariants for the optional static reader and unsigned principal planner."""
from pathlib import Path
import runpy
from types import SimpleNamespace
import unittest

ROOT = Path(__file__).resolve().parents[1]
plan = runpy.run_path(str(ROOT/'scripts/plan-principal.py'))
ledger = runpy.run_path(str(ROOT/'scripts/reconcile-principal.py'))
from zzz_ops import principal_page as page
from zzz_ops.management_base import ManagementBlocked

split = plan['partition']
header = dict(hash='0x'+'91'*32,number=175)
block = dict(blockHash=header['hash'],requireCanonical=True)


def word(i):
    return '0x'+f'{i:064x}'


class Read:
    chain = 4663
    targets = dict(nft='0x'+'1'*40,vault='0x'+'2'*40,principal_exit='0x'+'3'*40)
    def __init__(self):
        self.p = SimpleNamespace(chain=self.chain,rpc=self)
        self.block = dict(block)
        self.calls = 0

    def call(self, method, params):
        self.calls += 1
        tx, anchor = params
        assert method=='eth_call' and anchor==block
        assert set(tx)=={'gas','data'} and int(tx['gas'],16)==24_000_000
        raw = bytes.fromhex(tx['data'][2:])
        assert raw[:-192]==page.program()
        self.args = raw[-192:]
        return '0x'+page.MAGIC.hex()+word(self.chain)[2:]+page.keccak256(self.args).hex()+word(1)[2:]+''.join(
            word(n)[2:] for n in range(13,25))


class PrincipalProof(unittest.TestCase):
    def test_exact_last_page_and_consumption(self):
        reader = Read()
        proof = page.PrincipalPage(reader,header,1000,1)
        self.assertEqual(reader.calls,1)
        self.assertEqual([int.from_bytes(reader.args[i:i+32],'big') for i in range(96,192,32)],[1000,1,175])
        with self.assertRaises(ManagementBlocked):
            proof.finish()
        result=[]
        for i,(role,sig,width) in enumerate(page.GETTERS):
            result.extend(proof.read(role,sig,13 if i else 1000,count=width))
        proof.finish()
        self.assertEqual([int(x,16) for x in result],list(range(13,25)))
        with self.assertRaises(ManagementBlocked):
            proof.read('nft','ownerOf(uint256)',13)

    def test_rpc_binding_and_strict_length(self):
        reader=Read()
        raw=reader.call('eth_call',[dict(gas=hex(24_000_000),data='0x'+(page.program()+bytes(192)).hex()),block])
        for bad in (raw[:-1],raw+'00',None,raw[:-1]+'Z',*(raw[:i]+word(0)[2:]+raw[i+64:] for i in [2,66,130,194])):
            with self.assertRaises(ManagementBlocked):
                page.parse(bad,reader.args,1,4663)
        with self.assertRaises(ManagementBlocked):
            page.parse(raw,b'changed',1,4663)

    def test_range_chain_target_and_anchor_fail_before_rpc(self):
        reader=Read()
        for first,count in [(True,1),(0,1),(1,0),(1,33),(970,32),(999,3)]:
            with self.assertRaises(ManagementBlocked):
                page.PrincipalPage(reader,header,first,count)
        for obj,key,value in [(reader.p.__dict__,'chain',1),(reader.block,'requireCanonical',False),
                              (reader.block,'blockHash','0x'+'a'*64),(reader.targets,'vault',reader.targets['nft'])]:
            old=obj[key]
            try:
                obj[key]=value
                with self.assertRaises(ManagementBlocked):
                    page.PrincipalPage(reader,header,1,1)
            finally:obj[key]=old
        self.assertEqual(reader.calls,0)

    def test_bad_getter_or_provider_never_retries(self):
        for args in [('nft','tokenAtOrdinal(uint256)',2),('nft','ownerOf(uint256)',1)]:
            reader=Read()
            proof=page.PrincipalPage(reader,header,1,1)
            with self.assertRaises(ManagementBlocked):
                proof.read(*args)
            self.assertEqual(reader.calls,1)
        broken=Read()
        def missing(*_):
            broken.calls+=1
            raise TimeoutError
        broken.call=missing
        with self.assertRaises(TimeoutError):
            page.PrincipalPage(broken,header,1,1)
        self.assertEqual(broken.calls,1)

    def test_missing_receipt_cannot_authorize_retry(self):
        for missing in ('eth_getTransactionByHash','eth_getTransactionReceipt'):
            p=SimpleNamespace(rpc=SimpleNamespace(call=lambda name,_:None if name==missing else {}))
            with self.assertRaises(ManagementBlocked) as exc:
                ledger['receipt'](p,header,None,None,word(1),{})
            self.assertEqual(exc.exception.code,'receipt_unavailable')


class Partition(unittest.TestCase):
    def test_dense_and_worst_case_bounds(self):
        ids=list(map(str,range(1,33)))
        good,stopped,probes=split(ids,lambda g:word(len(g)))
        self.assertEqual((good,stopped,len(probes)),([ids],[],1))
        good,stopped,probes=split(ids,lambda g:word(0))
        self.assertEqual((good,stopped,len(probes)),([],ids,63))

    def test_never_infer_a_paid_prefix(self):
        ids=['24','9','3','6','11']
        good,stopped,_=split(ids,lambda g:word(min(2,len(set(g)-{'24','6'}))))
        self.assertEqual(([n for g in good for n in g],stopped),(['9','3','11'],['24','6']))

    def test_bad_shape_count_and_rpc_failure_are_fatal(self):
        for value in (None,True,word(2),'0x1','0x'+'0'*63+'x',word(1)+'00'):
            with self.assertRaises(ManagementBlocked):
                split(['1'],lambda g:value)
        for ids in ([],['1','1'],list(range(33))):
            with self.assertRaises(ManagementBlocked):
                split(ids,lambda g:self.fail('Unexpected probe'))
        def rpc(group):
            if len(group)>1:return word(1)
            if group==['1']:return word(1)
            raise TimeoutError()
        with self.assertRaises(TimeoutError):
            split(['1','2'],rpc)


if __name__=='__main__':unittest.main()
