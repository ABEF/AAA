"""V12 grouped constructors through the RPC codec and real cache, offline.

The HTTP edge uses independent, synthetic Solidity record replies. These
checks do not qualify a chain, provider capacity or wallet performance.
"""
import json
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from frontend_api import canonical_cache as cache, read_batch, summary_batch
from frontend_api.service import ProjectionError, ZERO
from tests_python.test_wallet_aggregate_v2 import ExactEvents, ZZZ, query
from tests_python.test_wallet_summary_all import SummaryRPC
from zzz_ops.errors import RpcError, WorkLimit
from zzz_ops.rpc import Rpc
from zzz_ops.work_budget import Budget, BudgetedRPC, request_scope


class HelperGroups(unittest.TestCase):
    def setUp(self):
        events = ExactEvents(16, royalty_count=4, unit_scale=2**72 + 1)
        self.chain = SummaryRPC(events)
        self.ids = tuple(sorted(events.ids))
        for i in self.ids:
            self.chain.put('vault', 'nftStatus(uint256)', (i,), (1,))
            self.chain.put('nft', 'currentLPValue(uint256)', (i,), (1, i//3))
        self.client = Rpc(['https://read.invalid'], self.chain.chain, retries=1)
        self.p = SimpleNamespace(
            rpc=BudgetedRPC(self.client), _rpc_groups=True, wallet_proof_batch=1,
            chain=self.chain.chain, assets=set(events.assets),
            contracts={key: SimpleNamespace(address=v) for key, v in self.chain.roles.items()})
        self.posts = []
        self.mutate = None
        self.start = (self.chain.roles['nft'], query('ownerOf(uint256)', self.ids[0]))
        self.last = (self.chain.roles['nft'], query('ownerOf(uint256)', self.ids[-1]))
        stub = patch.object(self.client, '_read_http', side_effect=self.wire)
        stub.start()
        self.addCleanup(stub.stop)

    def wire(self, url, data):
        self.assertEqual('https://read.invalid', url)
        self.assertLessEqual(len(data), 65536)
        payload = json.loads(data)
        batch = type(payload) is list
        rows = payload if batch else [payload]
        self.posts.append((batch, rows[0]['method'], len(rows)))
        self.assertLessEqual(len(rows), 6)
        replies = []
        for row in rows:
            if row['method'] == 'eth_chainId':
                self.assertEqual([], row['params'])
                value = hex(self.chain.chain)
            else:
                self.assertEqual('eth_call', row['method'])
                tx, tag = row['params']
                self.assertEqual(self.chain.block, tag)
                # The independent test encoder validates zero origin/value,
                # 24M, exact program/roles, offsets and bounded ID count.
                value = self.chain.constructor(tx)
            replies.append(dict(jsonrpc='2.0', id=row['id'], result=value))
        if self.mutate is not None:
            self.mutate(rows[0]['method'], replies)
        raw = json.dumps(replies[::-1] if batch else replies[0]).encode()
        self.assertLessEqual(len(raw), 65536)
        return raw

    def seed(self, module, ids):
        args = () if module is summary_batch else ((ZERO, ZZZ), self.chain.events.royalties)
        return module.prefetch_accounts(self.p, self.chain.block, ids, *args)

    def cached(self, key):
        return cache.cached(self.p, self.chain.block, *key)

    def test_exact_maximum_records_reverse_ids_and_zero_repeat_cost(self):
        for module, count, groups in ((summary_batch, 15, 5), (read_batch, 16, 6)):
            self.posts.clear()
            ids = self.ids[:count]
            with self.subTest(count=count), request_scope(Budget(calls=groups, posts=2)) as b, cache.scope(self.p):
                with patch.object(self.chain, 'scalar', wraps=self.chain.scalar) as read:
                    self.assertEqual(groups, self.seed(module, ids))
                    self.assertEqual(0, self.seed(module, ids))
                self.assertEqual([(True, 'eth_chainId', groups), (True, 'eth_call', groups)], self.posts)
                self.assertEqual((0, 0), (b.calls, b.posts))
                keys = {call.args for call in read.call_args_list}
                self.assertEqual(150 if module is summary_batch else 240, len(keys))
                for key in keys:
                    self.assertEqual((True, self.chain.values[key]), self.cached(key))
            with request_scope(), cache.scope(self.p):
                self.assertEqual((False, None), self.cached(self.start))

    def test_only_missing_ids_are_grouped_and_short_tail_uses_single_helper(self):
        with request_scope(), cache.scope(self.p):
            self.assertEqual(1, self.seed(summary_batch, self.ids[:3]))
            self.assertEqual(2, self.seed(summary_batch, self.ids[:7]))
            self.assertEqual(1, self.seed(summary_batch, self.ids[:9]))
            self.assertEqual([3, 3, 1, 2], self.chain.summary_sizes)
            self.assertEqual([(False, 'eth_call', 1), (True, 'eth_call', 2), (False, 'eth_call', 1)],
                             [x for x in self.posts if x[1] == 'eth_call'])

    def test_no_batch_without_explicit_capability_and_worker_gate(self):
        for flag, private in ((0, True), (1, False)):
            self.p.wallet_proof_batch, self.p._rpc_groups = flag, private
            with self.subTest(flag=flag), request_scope(), cache.scope(self.p):
                self.assertEqual(2, self.seed(read_batch, self.ids[:6]))
        self.assertEqual(8, len(self.posts))
        self.assertFalse(any(batch for batch, _, _ in self.posts))

    def test_failed_inner_getter_is_remembered_and_siblings_are_exact(self):
        failed = (self.chain.roles['royalties'], query('claimable(uint256,address)', self.ids[1], ZERO))
        self.chain.failures.add(failed)
        with request_scope(Budget(calls=2, posts=2)), cache.scope(self.p):
            self.assertEqual(2, self.seed(read_batch, self.ids[:6]))
            self.assertEqual((True, None), self.cached(failed))
            self.assertEqual((True, self.chain.values[self.start]), self.cached(self.start))
            self.assertEqual(0, self.seed(read_batch, self.ids[:6]))
            with self.assertRaisesRegex(RpcError, 'getter failed'):
                self.p.rpc.call('eth_call', [dict(to=failed[0], data=failed[1]), self.chain.block])
            self.assertEqual(2, len(self.posts))

    def test_bad_outer_or_final_record_rejects_all_without_retry(self):
        for module in (summary_batch, read_batch):
            for fault in ('chain', 'duplicate', 'error', 'order', 'short', 'magic', 'digest', 'abi'):
                self.posts.clear()

                def corrupt(method, rows):
                    last = rows[-1]
                    if method == 'eth_chainId':
                        if fault == 'chain':
                            last['result'] = '0x1'
                    elif fault == 'duplicate':
                        last['id'] = rows[0]['id']
                    elif fault == 'error':
                        last.pop('result')
                        last['error'] = dict(code=-32000, message='execution reverted')
                    elif fault == 'order':
                        last['result'] = rows[0]['result']
                    elif fault == 'short':
                        last['result'] = last['result'][:-2]
                    else:
                        offset = {'magic': 0, 'digest': 64, 'abi': 128}[fault]
                        body = bytearray.fromhex(last['result'][2:])
                        body[offset+31] ^= 3  # also maps first successful status from 1 to 2
                        last['result'] = '0x' + body.hex()

                self.mutate = corrupt
                with self.subTest(kind=module.__name__, fault=fault), request_scope(), cache.scope(self.p):
                    with self.assertRaises(ProjectionError):
                        self.seed(module, self.ids[:6])
                    self.assertEqual((False, None), self.cached(self.start))
                    self.assertEqual(1 if fault == 'chain' else 2, len(self.posts))

    def test_last_account_cache_conflict_never_commits_first_helper(self):
        previous = '0x' + '1'*64
        with request_scope(), cache.scope(self.p):
            cache.prefetch(self.p, self.chain.block, [(*self.last, previous)])
            with self.assertRaises(ProjectionError):
                self.seed(read_batch, self.ids)
            self.assertEqual((True, previous), self.cached(self.last))
            self.assertEqual((False, None), self.cached(self.start))

    def test_transport_and_cache_limits_are_terminal(self):
        for calls, posts, retained in ((1, 2, 8*1024*1024), (2, 1, 8*1024*1024), (2, 2, 512)):
            self.posts.clear()
            with (self.subTest(calls=calls, posts=posts, retained=retained),
                  request_scope(Budget(calls=calls, posts=posts)), cache.scope(self.p),
                  patch.object(cache, 'MAX_RETAINED_BYTES', retained)):
                with self.assertRaises(WorkLimit) as error:
                    self.seed(summary_batch, self.ids[:6])
                self.assertEqual('rpc_budget', error.exception.reason)
                self.assertEqual((False, None), self.cached(self.start))
                self.assertLessEqual(len(self.posts), posts)
