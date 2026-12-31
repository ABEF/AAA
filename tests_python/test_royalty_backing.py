"""Only synthetic pinned replies. No wallet, network or live deployment."""
import contextlib
from copy import deepcopy
import importlib.util
import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from zzz_ops.abi import keccak256
from zzz_ops import royalty_backing as book
from zzz_ops.errors import RpcError, WorkLimit
from zzz_ops.rpc import Rpc, WrongChain
from zzz_ops.work_budget import Budget, request_scope


def addr(i):
    return f'0x{i:040x}'


def h(i):
    return f'0x{i:064x}'


def identity(i):
    return dict(address=addr(i),runtime_hash='0x'+keccak256(i.to_bytes(2,'big')).hex())


def call_data(signature, *args):
    return '0x'+keccak256(signature.encode()).hex()[:8]+''.join(h(x)[2:] for x in args)


def cfg(n=2, watch=0):
    return dict(schema=1,chain_id=31337,genesis_hash=h(300),minimum_confirmations=4,
                observed_block=dict(number=100,hash=h(400)),
                contracts={'access':identity(1),'nft':identity(2),'royalties':identity(3)},
                admitted_erc20=[identity(10+i) for i in range(n)],
                watch_erc20=[identity(90+i) for i in range(watch)])


class Ledger:
    def __init__(self,n=2,watch=0,stamp=10000):
        self.config = cfg(n, watch)
        self.stamp = stamp
        self.eth = 98
        self.faults = {}
        self.answers = {}
        self.calls = []
        self.reorg = False
        self.blocks = 0
        self.replaced = set()
        for who, getters in {
            1:dict(isSealed=1,canonicalState=0,bootstrap=0,paused=0,preparationActive=0,lpExitStarted=0),
            2:dict(access=1,royaltyRewards=3,MINT_ARTWORK_PROFILE=3,mintedCount=1000),
            3:dict(canonicalController=1,nft=2,ROYALTY_SETTLEMENT_VERSION=4,ROYALTY_ALLOCATION_VERSION=2,
                   ROYALTY_RECOVERY_VERSION=2,ACTIVATION_WINDOW=3600,activationCount=3,totalWeight=6,
                   assetCapacity=64,assetCount=n+1,mintEnd=6400,mintEndRevision=2,royaltiesOpenAt=10000,
                   royaltiesOpen=int(stamp>=10000)),
        }.items():
            for field,value in getters.items():
                self.put(who,field+'()',value)
        self.put(1,'module(bytes32)',2,int.from_bytes(keccak256(b'ZZZNFT'),'big'))
        self.put(2,'royaltyInfo(uint256,uint256)',(3,999),0,19999)
        for k,token in enumerate([0]+list(range(10,10+n))):
            self.put(3,'assets(uint256)',token,k)
            self.put(3,'isAsset(address)',1,token)
            self.book(token,liabilities=98,orphaned=0,openingPool=0,accounted=98,pending=0,
                      eligibleCount=3,eligibleWeight=6,effectiveEligibleCount=3,allocationCursor=1)
            if token:
                self.put(token,'balanceOf(address)',98,3)
        for i in range(90,90+watch):
            self.put(3,'isAsset(address)',0,i)
            self.put(i,'balanceOf(address)',0,3)

    def put(self,who,sig,value,*args):
        data = value if type(value) is tuple else (value,)
        self.answers[addr(who),call_data(sig,*args)] = '0x'+''.join(h(x)[2:] for x in data)

    def book(self,token,**values):
        for field,value in values.items():
            self.put(3,field+'(address)',value,token)

    def call(self,method,params):
        self.calls.append(method)
        if method=='eth_chainId':
            return 31337
        if method=='eth_getBlockByNumber':
            i = 104 if params[0]=='latest' else int(params[0],16)
            if i==100:
                self.blocks+=1
            changed=self.reorg and self.blocks>1 and i==100
            return dict(number=hex(i),hash=h(401 if changed else i+300),timestamp=hex(self.stamp+i-100))
        tx,sel = params
        assert sel==dict(blockHash=h(400),requireCanonical=True)
        if method=='eth_getBalance':
            assert tx==addr(3)
            return hex(self.eth)
        if method=='eth_getCode':
            return '0x1234' if tx in self.replaced else '0x'+tx[-4:]
        assert method=='eth_call' and set(tx)=={'to','data','gas'}
        key=tx['to'],tx['data']
        if key in self.faults:
            raise self.faults[key]
        return self.answers[key]

    def rows(self):
        return book.page(self,self.config)['rows']


class RoyaltyReview(unittest.TestCase):
    def test_deficit_then_exact_restore_then_new_income(self):
        c=Ledger()
        c.book(10,orphaned=4,liabilities=94)
        c.put(10,'balanceOf(address)',93,3)
        r=c.rows()[1]
        self.assertEqual((r['attention'],r['deficit']),(['unallocated_wait','deficit'],'5'))
        self.assertNotIn('pending',r)
        c.put(10,'balanceOf(address)',98,3)
        self.assertEqual(c.rows()[1]['attention'],['unallocated_review'])
        c.put(10,'balanceOf(address)',103,3)
        self.assertIn('pending_mismatch',c.rows()[1]['attention'])
        c.book(10,pending=5)
        fresh=c.rows()[1]
        self.assertEqual((fresh['pending'],fresh['orphaned']),('5','4'))
        self.assertIn('pending_sync',fresh['attention'])

    def test_opening_and_deferred_enrollment_are_separate(self):
        c=Ledger()
        c.book(10,eligibleCount=1,eligibleWeight=1,allocationCursor=0,effectiveEligibleCount=2,
               openingPool=98,liabilities=0)
        row=c.rows()[1]
        self.assertEqual(row['attention'],['enrollment_deferred','opening_sync_due'])
        self.assertEqual(row['orphaned'],'0')
        c.stamp-=1
        with self.assertRaises(ValueError):
            c.rows()
        c.put(3,'royaltiesOpen()',0)
        c.book(10,effectiveEligibleCount=1)
        c.eth+=4
        c.book(0,pending=4)
        self.assertEqual(c.rows()[0]['attention'],['pending_opening'])

    def test_empty_cohort_pause_and_terminal_lp_state(self):
        c=Ledger(0)
        c.book(0,orphaned=98,liabilities=0,allocationCursor=0,eligibleWeight=0,eligibleCount=0,
               effectiveEligibleCount=0)
        c.put(3,'activationCount()',0)
        c.put(3,'totalWeight()',0)
        self.assertEqual(c.rows()[0]['attention'],['unallocated_wait'])
        c.put(3,'activationCount()',1)
        c.put(3,'totalWeight()',3)
        c.book(0,eligibleCount=1,eligibleWeight=3,effectiveEligibleCount=1)
        c.put(1,'lpExitStarted()',1)
        c.put(3,'mintEndRevision()',0)  # Imported final cutoff with no local sales.
        self.assertEqual(c.rows()[0]['attention'],['unallocated_review'])
        for key in ('paused','preparationActive'):
            c.put(1,key+'()',1)
            self.assertEqual(c.rows()[0]['attention'],['unallocated_wait'])
            c.put(1,key+'()',0)

    def test_token_failures_never_erase_backing_or_poison_neighbors(self):
        c=Ledger(4,1)
        c.replaced.add(addr(10))
        c.faults[addr(11),call_data('balanceOf(address)',3)] = RpcError('private-sentinel')
        c.faults[addr(3),call_data('pending(address)',12)] = RpcError('private-sentinel')
        c.put(90,'balanceOf(address)',2**256-1,3)
        rows=c.rows()
        self.assertEqual([r['attention'] for r in rows],[[],['runtime_changed'],['balance_unavailable'],
                         ['pending_unavailable'],[],['unadmitted_balance']])
        self.assertNotIn('balance',rows[2])
        self.assertNotIn('pending',rows[3])
        self.assertEqual(rows[2]['accounted'],'98')
        self.assertEqual(rows[-1]['balance'],str(2**256-1))
        self.assertNotIn('orphaned',rows[-1])
        self.assertNotIn('private-sentinel',json.dumps(rows))

    def test_wrong_chain_budget_and_anchor_are_terminal(self):
        for error in (WrongChain('identity'),WorkLimit('deadline')):
            c=Ledger()
            c.faults[addr(10),call_data('balanceOf(address)',3)] = error
            with self.assertRaises(type(error)):
                c.rows()
        c=Ledger()
        with request_scope(Budget(seconds=60,calls=35,posts=128)), self.assertRaises(WorkLimit):
            c.rows()
        c.reorg=True
        c.blocks=0
        with self.assertRaises(ValueError):
            c.rows()

    def test_contract_registry_and_ledger_mismatch_stop(self):
        for who,sig,val,args in [(1,'canonicalState()',2,()),(1,'isSealed()',0,()),(2,'royaltyRewards()',77,()),
             (2,'royaltyInfo(uint256,uint256)',(3,1000),(0,19999)),(3,'assets(uint256)',11,(1,)),
             (3,'isAsset(address)',0,(10,)),(3,'accounted(address)',99,(0,)),(3,'assetCount()',2,()),
             (3,'allocationCursor(address)',6,(0,)),(3,'eligibleWeight(address)',4,(0,))]:
            c=Ledger()
            c.put(who,sig,val,*args)
            with self.subTest(field=sig),self.assertRaises(ValueError):
                c.rows()
        c=Ledger()
        c.replaced.add(addr(3))
        with self.assertRaises(ValueError):
            c.rows()

    def test_no_truncated_or_mixed_pages(self):
        c=Ledger()
        a=book.page(c,c.config,first=0,limit=1)
        b=book.page(c,c.config,first=1)
        self.assertEqual(book.summarize(c.config,[b,a])['attention_indices'],[])
        altered=deepcopy(a)
        altered['rows'][0]['balance']='0'
        changed=deepcopy(a)
        changed['snapshot']['paused']=True
        forged=deepcopy(a)
        forged['rows'][0]['attention']=['wrong']
        for result in (changed,forged):
            result['sha256']=book.checksum({k:v for k,v in result.items() if k!='sha256'})
        for pages in ([b],[a,a],[altered,b],[changed,b],[forged,b]):
            with self.assertRaises(ValueError):
                book.summarize(c.config,pages)
        with self.assertRaises(ValueError):
            book.summarize(dict(c.config,chain_id=42),[a,b])

    def test_maximum_registry_with_injected_rpc_envelopes(self):
        c=Ledger(64,8)
        c.put(3,'activationCount()',1000)
        c.put(3,'totalWeight()',1500)
        for asset in [0]+list(range(10,74)):
            c.book(asset,eligibleCount=1000,eligibleWeight=1500,effectiveEligibleCount=1000,
                   allocationCursor=1499,liabilities=2**256-1,accounted=2**256-1)
            if asset:
                c.put(asset,'balanceOf(address)',2**256-1,3)
        c.eth=2**256-1
        c.faults[addr(18),call_data('balanceOf(address)',3)]=RpcError('redacted')
        rpc=Rpc(['https://offline.invalid'],31337,retries=1)
        def read(_url,raw):
            req=json.loads(raw)
            value=c.call(req['method'],req['params'])
            if req['method']=='eth_chainId':
                value=hex(value)
            return json.dumps(dict(id=req['id'],jsonrpc='2.0',result=value)).encode()
        pages=[]
        with patch.object(rpc,'_read_http',new=read):
            for i in range(0,73,10):
                before=len(c.calls)
                pages.append(book.page(rpc,c.config,first=i))
                self.assertLessEqual(len(c.calls)-before,1024)
        result=book.summarize(c.config,pages[::-1])
        self.assertEqual(result['attention_indices'],[9])
        self.assertEqual(len(result['rows']),73)
        self.assertLess(len(json.dumps(result,indent=2))+1,128*1024)

    def test_private_cli_output_and_no_overwrite(self):
        path=Path(__file__).resolve().parents[1]/'scripts/reconcile-royalties.py'
        spec=importlib.util.spec_from_file_location('cli',path)
        cli=importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cli)
        c=Ledger(0)
        c.eth=97
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ,POPL_READ_RPC_URL='sentinel'), \
             patch.object(cli,'Rpc',return_value=c),contextlib.redirect_stderr(io.StringIO()) as err, \
             contextlib.redirect_stdout(io.StringIO()) as notices:
            root=Path(tmp)
            cfgfile,page,out=[str(root/name) for name in ('cfg','page','out')]
            Path(cfgfile).write_text(json.dumps(c.config))
            self.assertEqual(cli.main(['scan','--config',cfgfile,'--output',page]),2)
            args=['summary','--config',cfgfile,page,'--output',out]
            self.assertEqual(cli.main(args),2)
            original=Path(out).read_bytes()
            self.assertEqual(json.loads(original)['rows'][0]['deficit'],'1')
            self.assertEqual(cli.main(args),1)
            self.assertEqual(Path(out).read_bytes(),original)
            Path(cfgfile).write_text('{"schema":1,"schema":1}')
            self.assertEqual(cli.main(['scan','--config',cfgfile,'--output',str(root/'bad')]),1)
            self.assertNotIn('sentinel',err.getvalue()+notices.getvalue())
