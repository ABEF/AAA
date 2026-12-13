"""V12 profile admission and exact grouped deployment proof parity."""
from collections import Counter
import json
import unittest
from unittest.mock import patch

from frontend_api.canonical_cache import prime, scope
from frontend_api.earnings_checkpoint import identity
from frontend_api.service import Projection, ProjectionError
from frontend_api.wallet_rpc_batch import read_helpers
from tests_python.test_v12_earnings_history import fixture
from zzz_ops.abi import calldata
from zzz_ops.rpc import Rpc
from zzz_ops.work_budget import Budget, BudgetedRPC, request_scope


class Proofs(unittest.TestCase):
    def setUp(self):
        self.f = fixture(self)
        self.cfg = dict(self.f.config, wallet_read_batch=1, wallet_summary_batch=1,
                        wallet_rpc_batch=1, wallet_proof_batch=1)
        self.p = Projection(self.cfg, self.f.rpc)
        self.client = Rpc(['https://read.invalid'], self.p.chain, retries=1)
        self.p.rpc = BudgetedRPC(self.client)
        self.block = dict(blockHash=self.f.rpc.hash(21), requireCanonical=True)
        self.calls = []
        self.posts = []

    def answer(self, url, data):
        body = json.loads(data)
        array = type(body) is list
        self.posts.append(body)
        replies = []
        for row in body if array else [body]:
            method, params = row['method'], row['params']
            if method == 'eth_chainId':
                result = hex(self.p.chain)
            else:
                self.assertEqual(self.block, params[1])
                self.calls.append((method, json.dumps(params, sort_keys=True)))
                result = self.f.rpc.call(method, params)
            replies.append(dict(jsonrpc='2.0', id=row['id'], result=result))
        return json.dumps(replies[::-1] if array else replies[0]).encode()

    def verify(self, answer=None):
        self.calls.clear()
        self.posts.clear()
        budget = Budget()
        with patch.object(self.client, '_read_http', side_effect=answer or self.answer), request_scope(budget), scope(self.p):
            result = self.p._verify_deployment(self.block)
        self.assertEqual(1024-budget.calls, len(self.calls))
        self.assertEqual(2048-budget.posts, len(self.posts))
        return result

    def test_exact_scalar_queries_reversed_batches_and_scope(self):
        self.assertFalse(self.p._rpc_groups)
        expected = self.verify()
        before = Counter(self.calls)
        self.assertEqual(len(self.posts), 2*len(self.calls))
        self.p._rpc_groups = True
        self.assertEqual(expected, self.verify())
        self.assertEqual(before, Counter(self.calls))
        self.assertTrue(all(type(rows) is list and 1 <= len(rows) <= 16 for rows in self.posts))
        self.assertEqual(len(self.posts), 20)
        self.assertEqual(expected, self.verify())
        self.assertEqual(before, Counter(self.calls))

    def test_gates_and_profile_binding(self):
        for flag in (True, '1', 2, None, -1):
            with self.assertRaisesRegex(ValueError, 'Proof grouping'):
                Projection(dict(self.cfg, wallet_proof_batch=flag), self.f.rpc)
        with self.assertRaisesRegex(ValueError, 'Proof grouping'):
            Projection(dict(self.cfg, wallet_rpc_batch=0), self.f.rpc)
        self.assertEqual(identity(self.p.earnings_history)['wallet_proof_batch'], 1)
        legacy = Projection(dict(self.cfg, wallet_proof_batch=0), self.f.rpc)
        self.assertNotIn('wallet_proof_batch', identity(legacy.earnings_history))
        with request_scope(), scope(self.p), self.assertRaises(ValueError):
            prime(self.p, self.block, 'eth_call', [], proof_stage='sealed')
        self.p._rpc_groups = True
        with request_scope(), scope(self.p):
            for args in (['unexpected'], [{'to':self.f.c['access'], 'data':calldata('paused()') }]):
                with self.assertRaises(ValueError):
                    prime(self.p, self.block, 'eth_call', args, proof_stage='sealed')

    def test_code_seal_and_final_link_fail_closed(self):
        self.p._rpc_groups = True
        for position, signature in ((2, None), (6, 'isSealed()'), (20, 'moduleAt(uint8)')):
            def corrupt(url, raw):
                replies = json.loads(self.answer(url, raw))
                if len(self.posts) == position:
                    row = self.posts[-1][-1] if signature is None else next(
                        r for r in self.posts[-1] if r['params'][0]['data'] ==
                        (calldata(signature,3) if position == 20 else calldata(signature)))
                    next(r for r in replies if r['id']==row['id'])['result'] = '0x'+'00'*32
                return json.dumps(replies).encode()

            with self.subTest(position=position), self.assertRaises(ProjectionError):
                self.verify(corrupt)
            # Both runtime groups arrive before checking the pins. No call
            # against those contracts is allowed until every pin matches.
            self.assertEqual(len(self.posts), max(4, position))

    def test_helper_inputs_cannot_forward_custom_programs(self):
        roles = tuple(self.f.c[k] for k in ('nft','vault','royalties','rewards'))
        selected = (1,2,3,4)
        with patch.object(self.client, '_read_http', side_effect=AssertionError), request_scope():
            for kind, at, modules, ids in (
                    ('custom', self.block, roles, selected), ('summary', 'latest', roles, selected),
                    ('summary', dict(self.block, requireCanonical=1), roles, selected),
                    ('summary', self.block, (roles[0],)*4, selected),
                    ('summary', self.block, roles, tuple(range(1,17))),
                    ('summary', self.block, roles, (1,2,3,3)),
                    ('earnings', self.block, roles, selected)):
                with self.assertRaises(ValueError):
                    read_helpers(self.client, at, kind, modules, ids)
