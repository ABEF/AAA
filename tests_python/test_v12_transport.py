"""Only the V12 connection and paired RPC changes, with deterministic faults."""
from collections import Counter
import json
import threading
import unittest
from unittest.mock import patch

from frontend_api.canonical_cache import cached, prime, scope
from frontend_api.earnings_checkpoint import identity, source_identity
from frontend_api.service import Projection, ProjectionError
from frontend_api.wallet_http import WalletHTTP, TransportRefused
from frontend_api.wallet_rpc_batch import DECIMALS
from frontend_api.wallet_transport import transport
from tests_python.test_v12_earnings_history import fixture
from zzz_ops.errors import WorkLimit
from zzz_ops.rpc import Rpc
from zzz_ops.work_budget import Budget, BudgetedRPC, request_scope


class PairedReads(unittest.TestCase):
    def setUp(self):
        self.f = fixture(self)
        self.cfg = dict(self.f.config, wallet_read_batch=1, wallet_summary_batch=1, wallet_rpc_batch=1,
                        wallet_proof_batch=1, wallet_royalty_batch=1, wallet_binding_batch=1,
                        wallet_transport_batch=1)
        self.p = Projection(self.cfg, self.f.rpc)
        self.p._rpc_groups = True
        self.client = Rpc(['http://127.0.0.1:1'], self.p.chain, retries=2)
        self.p.rpc = BudgetedRPC(self.client)
        self.at = {'blockHash': self.f.rpc.hash(21), 'requireCanonical': True}
        self.txs = [dict(to='0x'+('%040x' % i), data=DECIMALS) for i in range(1, 50)]
        self.lock = threading.Lock()
        self.events = []
        self.failure = None
        self.triggered = False
        self.done = threading.Event()
        self.now = 1

    def send(self, url, raw):
        rows = json.loads(raw)
        self.assertEqual(self.client.active_url, url)
        method = rows[0]['method']
        lane = 'worker' if rows[0]['id'] >= 1 << 32 else 'caller'
        with self.lock:
            self.events.append((lane, method, len(rows), threading.current_thread()))
            broken = lane == 'worker' and not self.triggered
            if broken and method == 'eth_call':
                self.triggered = True
        if method == 'eth_chainId':
            if broken and self.failure == 'quota':
                raise TransportRefused('HTTP failure')
            if broken and self.failure == 'expiry':
                self.now = 2
            result = hex(self.p.chain + int(broken and self.failure == 'chain'))
            answers = [dict(jsonrpc='2.0', id=r['id'], result=result) for r in rows]
        else:
            self.assertEqual(method, 'eth_call')
            if broken and self.failure == 'disconnect':
                raise OSError('reset')
            if self.failure == 'ordered':
                if lane == 'worker':
                    self.done.set()
                else:
                    self.assertTrue(self.done.wait(2))
            answers = []
            for row in rows:
                tx, block = row['params']
                self.assertEqual(block, self.at)
                answers.append(dict(jsonrpc='2.0', id=row['id'], result='0x'+tx['to'][2:].rjust(64,'0')))
            if broken and self.failure == 'corrupt':
                answers[-1]['id'] = 1
        return json.dumps(answers[::-1]).encode()

    def check(self, count, budget=None, error=None):
        with patch.object(WalletHTTP, 'read', self.send):
            with request_scope(budget) as b, transport(self.p), scope(self.p):
                try:
                    prime(self.p, self.at, 'eth_call', self.txs[:count])
                except BaseException:
                    if error and not issubclass(error, WorkLimit):
                        for tx in self.txs:
                            self.assertEqual(cached(self.p, self.at, tx['to'], DECIMALS), (False, None))
                    raise
                for i, tx in enumerate(self.txs[:count], 1):
                    self.assertEqual(cached(self.p, self.at, tx['to'], DECIMALS), (True, '0x'+f'{i:064x}'))
        self.assert_clean()
        return b

    def assert_clean(self):
        self.assertNotIn('_read_http', vars(self.client))
        self.assertNotIn('_wallet_session', vars(self.client))
        for lane, _, _, thread in self.events:
            if lane == 'worker':
                self.assertFalse(thread.is_alive())

    def test_flag_identity_injected_transport_and_nested_refusal(self):
        for v in (True, '1', 1.0, -1, 2, None):
            with self.assertRaisesRegex(ValueError, 'Wallet transport'):
                Projection(dict(self.cfg, wallet_transport_batch=v), self.f.rpc)
        with self.assertRaisesRegex(ValueError, 'Wallet transport'):
            Projection(dict(self.cfg, wallet_binding_batch=0), self.f.rpc)
        old = Projection(dict(self.cfg, wallet_transport_batch=0), self.f.rpc)
        with request_scope(), transport(old):
            self.assertFalse(old._rpc_groups)
        self.assertNotIn('wallet_transport_batch', identity(old.earnings_history))
        self.assertEqual(identity(self.p.earnings_history)['wallet_transport_batch'], 1)
        for part in ('wallet_http.py', 'wallet_transport.py'):
            self.assertIn('frontend_api/'+part, source_identity(2))
        with self.assertRaises(ValueError), request_scope(), transport(Projection(self.cfg, self.f.rpc)):
            self.fail()
        with self.assertRaises(ValueError), request_scope(), transport(self.p), transport(self.p):
            self.fail()
        self.assert_clean()

    def test_reversed_parallel_groups_barrier_then_sequential_tail(self):
        self.failure = 'ordered'
        b = self.check(33)
        self.assertEqual([x[1] for x in self.events], ['eth_chainId']*2+['eth_call']*2+
                         ['eth_chainId', 'eth_call'])
        self.assertEqual({x[0] for x in self.events[:2]}, {'worker','caller'})
        self.assertEqual((b.calls, b.posts), (1024-33, 2048-6))

    def test_foreign_chain_or_http_refusal_stops_both_data_groups(self):
        for self.failure, error in (('chain', ProjectionError), ('quota', TransportRefused)):
            self.events.clear()
            with self.assertRaises(error):
                self.check(49, error=error)
            self.assertTrue(self.events)
            self.assertTrue(all(x[1]=='eth_chainId' for x in self.events))
            self.assert_clean()

    def test_late_cross_lane_id_publishes_no_partial_response(self):
        self.failure = 'corrupt'
        with self.assertRaises(ProjectionError):
            self.check(49, error=ProjectionError)
        self.assertLessEqual(len(self.events), 4)
        self.assert_clean()

    def test_retry_repeats_chain_only_for_disconnected_group(self):
        self.failure = 'disconnect'
        b = self.check(17)
        self.assertEqual((b.calls, b.posts), (1024-17, 2048-6))
        self.assertEqual([x[1] for x in self.events if x[0]=='worker'], ['eth_chainId','eth_call']*2)
        self.assertEqual(Counter(x[0] for x in self.events), {'worker':4,'caller':2})

    def test_shared_budget_exhaustion_and_wall_expiry(self):
        for calls, posts in ((16, 8), (17, 1), (17, 3)):
            self.events.clear()
            b = Budget(calls=calls, posts=posts)
            with self.assertRaises(WorkLimit) as error:
                self.check(17, b, WorkLimit)
            self.assertEqual(error.exception.reason, 'rpc_budget')
            self.assertLessEqual(len(self.events), posts)
            self.assert_clean()
        self.events.clear()
        self.failure = 'expiry'
        b = Budget()
        b.expire_at(2, lambda: self.now)
        with self.assertRaises(WorkLimit) as error:
            self.check(33, b, WorkLimit)
        self.assertEqual(error.exception.reason, 'snapshot_expired')
        self.assertTrue(all(x[1]=='eth_chainId' for x in self.events))
        self.assert_clean()

    def test_multihost_keeps_serial_cursor(self):
        self.client = Rpc(['http://127.0.0.1:1','http://127.0.0.1:2'], self.p.chain)
        self.p.rpc = BudgetedRPC(self.client)
        self.check(33)
        self.assertEqual([x[0] for x in self.events], ['caller']*6)
        self.assertEqual([x[1] for x in self.events], ['eth_chainId','eth_call']*3)
