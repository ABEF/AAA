"""Only the new V12 binding reader, financial stages and their refusal paths."""
from collections import Counter
import json
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from frontend_api import binding_batch as binding
from frontend_api.canonical_cache import cached, scope
from frontend_api.earnings import prime_paid
from frontend_api.earnings_checkpoint import identity, source_identity
from frontend_api.service import Projection, ProjectionError
from frontend_api.wallet_rpc_batch import deployment_calls, prime_stage
from tests_python.test_v12_earnings_history import fixture
from zzz_ops.abi import calldata, keccak256
from zzz_ops.errors import WorkLimit
from zzz_ops.rpc import Rpc
from zzz_ops.work_budget import Budget, BudgetedRPC, request_scope


class Bindings(unittest.TestCase):
    def setUp(self):
        self.f = fixture(self)
        self.cfg = dict(self.f.config, wallet_read_batch=1, wallet_summary_batch=1,
                        wallet_rpc_batch=1, wallet_proof_batch=1, wallet_royalty_batch=1,
                        wallet_binding_batch=1)
        self.p = Projection(self.cfg, self.f.rpc)
        self.client = Rpc(['https://read.invalid'], self.p.chain, retries=1)
        self.p.rpc = BudgetedRPC(self.client)
        self.block = dict(blockHash=self.f.rpc.hash(21), requireCanonical=True)
        self.calls, self.posts = [], []
        self.getters = deployment_calls(self.p, 'sealed')
        self.p._rpc_groups = True
        self.fault = None

    def plain(self, method, params):
        self.assertEqual(params[1], self.block)
        self.calls.append((method, json.dumps(params,sort_keys=True)))
        return self.f.rpc.call(method, params)

    def serve(self, _, body):
        raw = json.loads(body)
        group = type(raw) is list
        rows = raw if group else [raw]
        self.posts.append(rows)
        answers = []
        for r in rows:
            method, params = r['method'], r['params']
            if method == 'eth_chainId':
                result = hex(self.p.chain + int(self.fault=='chain' and len(self.posts)==7))
            elif method == 'eth_call' and 'to' not in params[0]:
                self.assertEqual(params[1], self.block)
                self.assertEqual(len(rows), 1)
                self.assertEqual(params[0]['gas'], hex(24_000_000))
                code = bytes.fromhex(params[0]['data'][2:])
                self.assertTrue(code.startswith(binding._creation()))
                args = code[len(binding._creation()):]
                words = [self.plain('eth_call', [tx,self.block])[2:] for tx in self.getters]
                header = binding.MAGIC + self.p.chain.to_bytes(32,'big') + keccak256(args)
                if self.fault == 'last':
                    words[-1] = '0'*64
                if self.fault == 'identity':
                    header = bytes(96)
                result = '0x'+header.hex()+f'{105:064x}'+''.join(words)
                if self.fault == 'size':
                    result = result[:-2]
            else:
                result = self.plain(method, params)
                if (self.fault == 'unsealed' and method == 'eth_call' and
                        params[0]['data']==calldata('isSealed()')):
                    result = '0x'+'0'*64
                if self.fault == 'pin' and method == 'eth_getCode':
                    result = '0xabcd'
            answers.append(dict(id=r['id'],jsonrpc='2.0',result=result))
        return json.dumps(answers[::-1] if group else answers[0]).encode()

    def test_explicit_profile_source_and_disabled_builders(self):
        for v in (True, 1.0, '1', 2, -1, None):
            with self.assertRaisesRegex(ValueError, 'Binding reader'):
                Projection(dict(self.cfg, wallet_binding_batch=v), self.f.rpc)
        with self.assertRaises(ValueError):
            Projection(dict(self.cfg, wallet_royalty_batch=0), self.f.rpc)
        prev = Projection(dict(self.cfg, wallet_binding_batch=0), self.f.rpc)
        self.assertFalse(Projection(self.cfg, self.f.rpc)._rpc_groups)
        self.assertNotIn('wallet_binding_batch', identity(prev.earnings_history))
        self.assertEqual(identity(self.p.earnings_history)['wallet_binding_batch'], 1)
        pins = source_identity(2)
        self.assertEqual(pins['frontend_api/read_batch/WalletBindingBatch.json'], binding.ARTIFACT)
        self.assertEqual(pins['frontend_api/read_batch/WalletBindingBatch.sol'], binding.SOURCE)
        self.assertIn('frontend_api/binding_batch.py', pins)

    def test_binding_matches_exact_raw_multiset_without_relaxing_logical_budget(self):
        with patch.object(self.client,'_read_http',side_effect=self.serve):
            self.p.wallet_binding_batch = 0
            with request_scope() as old, scope(self.p):
                expected = self.p._verify_deployment(self.block)
            previous = Counter(self.calls)
            self.assertEqual(len(self.posts),20)
            self.p.wallet_binding_batch = 1
            for _ in range(2):
                self.calls.clear()
                self.posts.clear()
                with request_scope() as new, scope(self.p):
                    self.assertEqual(self.p._verify_deployment(self.block),expected)
                self.assertEqual(Counter(self.calls), previous)
                self.assertEqual(new.calls, old.calls)
                self.assertEqual(len(self.posts),8)
                self.assertEqual(2048-new.posts,8)
                for ids, data in zip(self.posts[::2],self.posts[1::2],strict=True):
                    self.assertEqual(len(ids),len(data))
                    self.assertTrue(all(i['method']=='eth_chainId' for i in ids))

    def test_preflight_seal_header_and_last_link_fail_closed(self):
        for fault, expected in [('pin',4),('unsealed',6),('chain',7),('identity',8),('size',8),('last',8)]:
            self.posts.clear()
            self.fault = fault
            with self.subTest(fault=fault), request_scope(), scope(self.p), patch.object(
                    self.client,'_read_http',side_effect=self.serve):
                with self.assertRaises(ProjectionError):
                    self.p._verify_deployment(self.block)
                self.assertEqual(len(self.posts),expected)
                if fault != 'last':
                    first = self.getters[0]
                    self.assertEqual(cached(self.p,self.block,first['to'],first['data']),(False,None))

    def test_logical_exhaustion_stops_before_constructor(self):
        with request_scope(Budget(calls=138)), scope(self.p), patch.object(
                self.client,'_read_http',side_effect=self.serve):
            with self.assertRaises(WorkLimit):
                self.p._verify_deployment(self.block)
        self.assertEqual(len(self.posts),6)

    def test_emitter_pins_before_calls(self):
        self.fault = 'pin'
        with request_scope(), scope(self.p), patch.object(self.client,'_read_http',side_effect=self.serve):
            with self.assertRaises(ProjectionError):
                self.p.earnings_history.check_profile(self.p,self.block)
        self.assertEqual([r[0]['method'] for r in self.posts],['eth_chainId','eth_getCode'])

    def test_only_required_opening_balances_and_no_empty_wallet_reads(self):
        assets = tuple(self.p.assets)[:2]
        model = SimpleNamespace(initial_royalty_allocations={assets[0]})
        for opened in (0,1):
            with request_scope(), scope(self.p), patch.object(self.p,'_uint',return_value=opened), patch(
                    'frontend_api.wallet_rpc_batch.prime_stage') as stage:
                prime_paid(self.p,model,self.block,(),pending=True)
                stage.assert_not_called()
                prime_paid(self.p,model,self.block,assets,pending=True)
                self.assertEqual(stage.call_count,1+opened)
                self.assertEqual(stage.call_args_list[0].args[2:],('pending',assets))
                if opened:
                    self.assertEqual(stage.call_args_list[1].args[2:],('opening',assets[1:]))

    def test_financial_plan_rejects_unreviewed_inputs(self):
        with request_scope(), scope(self.p), patch.object(self.client,'_read_http') as send:
            for stage,ctx in [('card',0),('reporting',True),('unknown',1),('pending',('0x'+'fa'*20,)),
                              ('opening',()),('physical',(2,dict(pool_id='0x00',lp_token_id='1')))]:
                with self.assertRaises(ValueError):
                    prime_stage(self.p,self.block,stage,ctx)
            send.assert_not_called()
