"""Only transport-enabled exact7 multiword reads, at one pinned block."""
import json
from types import SimpleNamespace
import unittest

from frontend_api.canonical_cache import cached, scope
from frontend_api.service import ProjectionError
from frontend_api.wallet_rpc_batch import prime_stage
from zzz_ops.abi import calldata
from zzz_ops.errors import RpcError, WorkLimit
from zzz_ops.rpc import Rpc
from zzz_ops.work_budget import Budget, BudgetedRPC, request_scope


def selector(signature):
    return calldata(signature, *([1] if 'uint256' in signature and 'address' not in signature else
                                  [1, '0x'+'01'*20] if 'address' in signature else ['0x'+'11'*32]))[:10]


class PhysicalGroups(unittest.TestCase):
    def setUp(self):
        names = 'access nft principal_exit vault pools portfolio_policy position_manager liquidity state_view rewards royalties fees membership'
        contracts = {n: SimpleNamespace(address=f'0x{i:040x}') for i,n in enumerate(names.split(),1)}
        client = Rpc(['https://read.invalid'],4663,retries=1)
        client._read_http = self.serve
        lp = ('0x'+'00'*20,'0x'+'12'*20)
        self.p = SimpleNamespace(contracts=contracts, wallet_transport_batch=1,
            wallet_binding_batch=1, _rpc_groups=True, canonical_schema=12, accounting_version=7,
            mint_integration_version=3, royalty_reporting=SimpleNamespace(schema=5),
            earnings_history=SimpleNamespace(profiles={contracts['access'].address:contracts}),
            rpc=BudgetedRPC(client), assets=lp)
        self.at = {'blockHash':'0x'+'aa'*32,'requireCanonical':True}
        self.group = (3, {'pool_id':'0x'+'bb'*32,'lp_token_id':'17'})
        self.sizes = {selector(s):n for s,n in (
            ('get(bytes32)',14), ('accounting(bytes32)',14), ('getSlot0(bytes32)',4),
            ('ticks(uint256)',2), ('portfolioAmounts(uint256)',2), ('amounts(uint256)',2),
            ('getPoolAndPositionInfo(uint256)',6), ('allocationTree(uint256)',3),
            ('claimableComponents(uint256,address)',2))}
        self.secondary, self.count = 27,1
        self.posts = []
        self.failure = self.malformed = None

    def serve(self, _, body):
        rows = json.loads(body)
        self.posts.append(rows)
        answers = []
        for r in reversed(rows):
            item = dict(id=r['id'],jsonrpc='2.0')
            answers.append(item)
            if r['method']=='eth_chainId':
                item['result']=hex(4663)
                continue
            self.assertEqual(r['method'],'eth_call')
            tx, at = r['params']
            self.assertEqual(at,self.at)
            data = tx['data']
            if data==self.failure:
                item['error'] = dict(code=-32000,message='unavailable')
                continue
            width = self.sizes.get(data[:10],1)+int(data==self.malformed)
            n = {calldata('secondaryId(uint256)',17):self.secondary,
                 calldata('activeSecondaryCount()'):self.count}.get(data, 10)
            item['result']='0x'+f'{n:064x}'*width
        return json.dumps(answers).encode()

    def test_exact_legs_or_main_only(self):
        for secondary, count, expected in ((0,0,7),(0,3,7),(27,1,12)):
            self.secondary, self.count = secondary,count
            self.posts.clear()
            with request_scope() as budget, scope(self.p):
                prime_stage(self.p,self.at,'physical',self.group)
                self.assertEqual([len(x) for x in self.posts],[15,15,expected,expected])
                self.assertEqual(1024-budget.calls,15+expected)
                self.assertEqual(2048-budget.posts,4)
                terms = [r['params'][0] for r in self.posts[-1]]
                for role,sig in [('position_manager','getPoolAndPositionInfo(uint256)'),
                                 ('liquidity','ticks(uint256)'),('liquidity','amounts(uint256)')]:
                    for token in (17,27):
                        item = {'to':self.p.contracts[role].address,'data':calldata(sig,token)}
                        self.assertEqual(item in terms,token==17 or bool(secondary))
                prime_stage(self.p,self.at,'physical',self.group)
                self.assertEqual(len(self.posts),4)

    def test_secondary_inventory_rejected_before_dependent_reads(self):
        for self.secondary,self.count in ((17,1),(29,0),(0,5)):
            self.posts.clear()
            with request_scope(),scope(self.p),self.assertRaises(ProjectionError):
                prime_stage(self.p,self.at,'physical',self.group)
            self.assertEqual(len(self.posts),2)
        self.failure = calldata('secondaryId(uint256)',17)
        with request_scope(),scope(self.p),self.assertRaises(RpcError):
            prime_stage(self.p,self.at,'physical',self.group)
        self.assertEqual(len(self.posts),4)

    def test_multiword_refusal_and_no_partial_publication(self):
        self.malformed=calldata('amounts(uint256)',27)
        with request_scope(),scope(self.p):
            with self.assertRaises(ProjectionError):
                prime_stage(self.p,self.at,'physical',self.group)
            self.assertEqual(cached(self.p,self.at,self.p.contracts['liquidity'].address,
                                    calldata('ticks(uint256)',17)),(False,None))
        with request_scope(Budget(calls=26)),scope(self.p),self.assertRaises(WorkLimit):
            prime_stage(self.p,self.at,'physical',self.group)
        self.assertEqual(len(self.posts),6)

    def test_replay_exact_width_native_slot_and_failed_getter(self):
        model=SimpleNamespace(supply={3:42},fee_keys={},owner_trees={3:1},nft_id=8,minted={8})
        self.failure = selector('claimableComponents(uint256,address)')+f'{8:064x}'+64*'0'
        target = self.p.contracts['rewards'].address
        with request_scope(),scope(self.p):
            prime_stage(self.p,self.at,'replay',(model,self.p.assets))
            self.assertEqual(cached(self.p,self.at,target,self.failure),(True,None))
            for bucket in (0,3):
                self.assertEqual(cached(self.p,self.at,target,calldata('allocationTree(uint256)',bucket)),
                                 (True,'0x'+f'{10:064x}'*3))
            with self.assertRaises(RpcError):
                self.p.rpc.call('eth_call',[{'to':target,'data':self.failure},self.at])
            self.assertEqual([len(x) for x in self.posts],[16,16,5,5])

    def test_exact_lp_admission_gated(self):
        for enabled in (0,1):
            self.p.wallet_transport_batch=enabled
            with request_scope(),scope(self.p):
                prime_stage(self.p,self.at,'admission')
                for i in (0,1):
                    present,_=cached(self.p,self.at,self.p.contracts['rewards'].address,calldata('assets(uint256)',i))
                    self.assertEqual(present,bool(enabled))
