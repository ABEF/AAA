"""V12 deployment/view header pairs using the real request and RPC budgets."""
from contextlib import contextmanager
import json
import unittest
from unittest.mock import patch

from frontend_api.canonical_cache import scope
from frontend_api.service import Projection, ProjectionError
from frontend_api.wallet_http import WalletHTTP
from frontend_api.wallet_rpc_batch import read_header_pair
from frontend_api.wallet_transport import transport
from zzz_ops.errors import RpcError, WorkLimit
from zzz_ops.rpc import Rpc
from zzz_ops.work_budget import Budget, BudgetedRPC, request_scope


CHAIN, HEAD, BLOCK = 'eth_chainId', 'eth_blockNumber', 'eth_getBlockByNumber'


def digest(number):
    return f'0x{number:064x}'


class HeaderPair(unittest.TestCase):
    def setUp(self):
        # Exercise only header validation. No fixture, history or credential.
        p = self.p = Projection.__new__(Projection)
        p.canonical_schema, p.accounting_version, p.mint_integration_version = 12, 7, 3
        p.wallet_transport_batch = p.wallet_binding_batch = 1
        p._rpc_groups, p.lineage = True, None
        p.start, p.start_hash, p.confirmations, p.max_age = 10, digest(10), 3, 120
        p.chain = 4663
        self.client = Rpc(['http://127.0.0.1:1'], p.chain, retries=1)
        p.rpc = BudgetedRPC(self.client)
        self.head, self.now = 22, 1000
        p.clock = lambda: self.now
        self.posts = []
        self.fault = None

    def wire(self, url, data):
        request = json.loads(data)
        batch = type(request) is list
        rows = request if batch else [request]
        self.posts.append(rows)
        replies = []
        for row in rows:
            method, params = row['method'], row['params']
            if method == BLOCK:
                tag, full = params
                self.assertIs(full, False)
                result = dict(number=tag, timestamp=hex(990), hash=digest(int(tag, 16)))
            else:
                self.assertIn(method, (HEAD, CHAIN))
                self.assertEqual(params, [])
                result = hex(self.p.chain if method == CHAIN else self.head)
            replies.append(dict(jsonrpc='2.0', id=row['id'], result=result))
        if self.fault:
            self.fault(rows[0]['method'], replies)
        return json.dumps(replies[::-1] if batch else replies[0]).encode()

    @contextmanager
    def request(self, budget=None):
        with patch.object(WalletHTTP, 'read', self.wire), request_scope(budget) as b, \
                transport(self.p), scope(self.p):
            yield b

    def test_paired_fresh_anchors_keep_both_chain_guards_and_call_charges(self):
        with self.request() as b:
            header, head, block = self.p._snapshot()
            self.assertEqual((header['number'], head), (20, 22))
            self.assertEqual(block, dict(blockHash=digest(20), requireCanonical=True))
            self.head += 1
            self.p._finish(header)
        self.assertEqual([(rows[0]['method'], len(rows)) for rows in self.posts], [
            (CHAIN, 1), (CHAIN, 1), (HEAD, 1), (CHAIN, 2), (BLOCK, 2),
            (CHAIN, 1), (HEAD, 1), (CHAIN, 2), (BLOCK, 2), (CHAIN, 1)])
        self.assertEqual([[r['params'][0] for r in rows] for rows in self.posts
                          if rows[0]['method'] == BLOCK], [['0xa','0x14'], ['0x14','0xa']])
        self.assertEqual((1024 - b.calls, 2048 - b.posts), (8, 10))

    def test_fixed_view_uses_its_own_live_header_and_rechecks_at_finish(self):
        for changed in (10, 17):
            with self.subTest(changed=changed), self.request():
                self.fault = None
                header, _, _ = self.p._snapshot_at(17, digest(17))
                self.assertEqual(self.posts[-1][0]['params'], ['0x11', False])
                self.assertEqual(len(self.posts[-1]), 1)

                def reorg(method, replies):
                    if method == BLOCK:
                        for item in replies:
                            if item['result']['number'] == hex(changed):
                                item['result']['hash'] = digest(99)

                self.fault = reorg
                with self.assertRaisesRegex(ProjectionError, 'Canonical chain changed'):
                    self.p._finish(header)

    def test_invalid_inputs_and_insufficient_depth_send_no_header_reads(self):
        with self.request():
            for number in (True, 'latest', -1, 9, 1 << 63):
                with self.assertRaises(ValueError):
                    read_header_pair(self.p, number, closing=False)
            with self.assertRaises(ValueError):
                self.p._snapshot_at(17, 'bad')
            self.assertFalse(self.posts)
            self.head = 11
            with self.assertRaisesRegex(ProjectionError, 'Insufficient confirmation'):
                self.p._snapshot()
            with self.assertRaisesRegex(ProjectionError, 'lost its required'):
                self.p._finish(dict(number=20))
            self.assertNotIn(BLOCK, [rows[0]['method'] for rows in self.posts])

    def test_bad_preflight_or_header_refused_without_scalar_retry(self):
        for fault in ('chain', 'duplicate', 'missing', 'error', 'null', 'wrong_height',
                      'zero_hash', 'bad_timestamp', 'anchor', 'same_height_conflict'):
            self.posts.clear()
            self.head = 12 if fault == 'same_height_conflict' else 22

            def damage(method, replies):
                if method == CHAIN and len(replies) == 2 and fault == 'chain':
                    replies[1]['result'] = '0x1'
                if method != BLOCK:
                    return
                if fault == 'duplicate':
                    replies[1]['id'] = replies[0]['id']
                elif fault == 'missing':
                    replies.pop()
                elif fault == 'error':
                    del replies[1]['result']
                    replies[1]['error'] = dict(code=-32000, message='missing')
                elif fault == 'null':
                    replies[1]['result'] = None
                elif fault == 'wrong_height':
                    replies[1]['result']['number'] = '0x13'
                elif fault == 'zero_hash':
                    replies[1]['result']['hash'] = digest(0)
                elif fault == 'bad_timestamp':
                    replies[1]['result']['timestamp'] = '0x00'
                elif fault == 'anchor':
                    replies[0]['result']['hash'] = digest(99)
                elif fault == 'same_height_conflict':
                    replies[1]['result']['hash'] = digest(99)

            self.fault = damage
            with self.subTest(fault=fault), self.request():
                with self.assertRaises(RpcError):
                    self.p._snapshot()
                self.assertEqual(len(self.posts), 4 if fault == 'chain' else 5)

    def test_call_post_and_wall_clock_limits_stop_before_release(self):
        for budget, count in ((Budget(calls=3), 3), (Budget(posts=4), 4)):
            self.posts.clear()
            with self.assertRaises(WorkLimit), self.request(budget):
                self.p._snapshot()
            self.assertEqual(len(self.posts), count)
        with self.assertRaisesRegex(WorkLimit, 'snapshot_expired'), self.request():
            header, _, _ = self.p._snapshot()

            def expire(method, replies):
                if method == BLOCK:
                    self.now = header['timestamp'] + self.p.max_age

            self.fault = expire
            self.p._finish(header)

    def test_opt_out_and_missing_transport_stay_scalar(self):
        for enabled in (0, 1):
            self.p.wallet_transport_batch = enabled
            self.posts.clear()
            with patch.object(self.client, '_read_http', self.wire), request_scope(), scope(self.p):
                header, _, _ = self.p._snapshot()
                self.p._finish(header)
            self.assertEqual(len(self.posts), 14)
            self.assertTrue(all(len(rows) == 1 for rows in self.posts))

    def test_disconnect_restarts_both_preflights_at_new_endpoint(self):
        urls = ['http://127.0.0.1:1', 'http://127.0.0.1:2']
        self.p.rpc = BudgetedRPC(Rpc(urls, self.p.chain, retries=1))
        attempts = []

        def drop_once(_http, url, data):
            rows = json.loads(data)
            if type(rows) is list:
                attempts.append((url, [row['method'] for row in rows]))
                if len(attempts) == 2:
                    raise OSError('closed')
            return self.wire(url, data)

        with patch.object(WalletHTTP, 'read', drop_once), patch('frontend_api.wallet_rpc_batch.time.sleep'), \
                request_scope() as budget, transport(self.p), scope(self.p):
            self.assertEqual(self.p._snapshot()[0]['hash'], digest(20))
            self.assertEqual((1024 - budget.calls, 2048 - budget.posts), (4, 7))
        self.assertEqual(attempts, [(url, [method]*2) for url in urls for method in (CHAIN, BLOCK)])
