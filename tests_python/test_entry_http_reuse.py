"""V12 request-local preview transport. Only the economic builder is stubbed."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from http.server import ThreadingHTTPServer
import json
import ssl
import threading
import unittest
from unittest.mock import patch

from frontend_api.activation import ActivationTransactions
from frontend_api.entry_rpc_batch import _Stage
from frontend_api.service import Projection
from frontend_api.wallet_http import TransportRefused, _body
from tests_python.test_v12_preparation import setup
from tests_python.test_wallet_transport_integrity import AT, CHAIN, DATA, Handler, ROWS
from zzz_ops.errors import RpcError, WorkLimit
from zzz_ops.work_budget import Budget, expire_at, request_scope


HEIGHT = 'eth_blockNumber'


def late_reply(clock, expiry):
    """Advance the clock after receipt, before the RPC layer can accept the preflight."""
    def finish(*args):
        body = _body(*args)
        clock[0] = expiry
        return body
    return patch('frontend_api.wallet_http._body', finish)


def grouped(builder):
    targets = [row[1][0] for row in ROWS[:2]]
    stage = _Stage(builder.p, AT, targets, [])
    data = [stage.call(DATA, [target, AT]) for target in targets]
    stage.finish()
    return data


class EntryHTTPReuse(unittest.TestCase):
    def setUp(self):
        self.posts, self.actions = [], []
        server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        self.addCleanup(server.server_close)
        server.lock = threading.Lock()
        server.response = self.response
        thread = threading.Thread(target=server.serve_forever, args=(.01,), daemon=True)
        thread.start()
        self.addCleanup(thread.join)
        self.addCleanup(server.shutdown)
        url = f'http://127.0.0.1:{server.server_port}'
        fixture = setup(self)
        self.payload = fixture.request
        # Only the loopback Handler's chain ID is accepted.
        config = dict(fixture.config, chain_id=4663, rpc_urls=[url+'/one', url+'/two'])
        self.p = Projection(config)
        fee = dict(fixture.activation_config['fee_policy'], max_gas_limit='32000000',
                   max_network_fee_wei=str(10**18))
        self.policy = dict(fixture.activation_config, projection_sha256=self.p.identity, fee_policy=fee,
                           schema=2, entry_rpc_batch=1, entry_http_reuse=1)
        self.service = ActivationTransactions(self.p, self.policy)

    def response(self, address, path, rows):
        self.posts.append((address, path, rows[0]['method'], len(rows)))
        return self.actions.pop(0) if self.actions else 'ok'

    def test_strict_opt_in_and_policy_fingerprint(self):
        old = self.policy.copy()
        del old['entry_http_reuse']
        plain = ActivationTransactions(self.p, old)
        self.assertFalse(plain.config.entry_http_reuse)
        self.assertNotEqual(plain.config.identity, self.service.config.identity)
        expected = json.dumps(self.policy, sort_keys=True, separators=(',', ':')).encode()
        self.assertEqual(self.service.config.identity, sha256(expected).hexdigest())
        for flag in (True, False, None, 1.0, '1', 0, 2):
            with self.subTest(flag=flag), self.assertRaises(ValueError):
                ActivationTransactions(self.p, dict(self.policy, entry_http_reuse=flag))
        missing = self.policy.copy()
        del missing['entry_rpc_batch']
        with self.assertRaises(ValueError):
            ActivationTransactions(self.p, missing)
        for key in ('wallet_transport_batch', 'lineage'):
            with patch.object(self.p, key, 1), self.assertRaises(ValueError):
                ActivationTransactions(self.p, self.policy)
        self.assertFalse(self.posts)

    def test_reject_incompatible_client_at_admission_and_again_at_use(self):
        for attr, value in (('_read_http', None), ('_wallet_session', object()),
                            ('transport_attempt_complete', lambda: None), ('chain_id', 1)):
            with self.subTest(attr=attr), patch.object(self.p.rpc.inner, attr, value, create=True):
                with self.assertRaises(ValueError):
                    ActivationTransactions(self.p, self.policy)
                with self.assertRaises(ValueError):
                    self.service.prepare(self.payload)
        self.assertFalse(self.posts)

    def test_shared_builder_two_concurrent_previews_use_one_socket_each(self):
        gate = threading.Barrier(2, timeout=5)

        def wire(builder, payload, req):
            self.assertIsNot(builder.p.rpc, self.p.rpc)
            self.assertEqual(builder.p.rpc.call(HEIGHT), '0x29')
            gate.wait()
            self.assertEqual(grouped(builder), ['0x11', '0x11'])
            return builder.p.rpc.inner

        with patch.object(ActivationTransactions, '_prepare', wire), ThreadPoolExecutor(2) as pool:
            clients = list(pool.map(self.service.prepare, [self.payload]*2))
        self.assertIsNot(clients[0], clients[1])
        sockets = {peer for peer, *_ in self.posts}
        self.assertEqual(len(sockets), 2)
        for peer in sockets:
            self.assertEqual([row[1:] for row in self.posts if row[0] == peer],
                             [('/one', CHAIN, 1), ('/one', HEIGHT, 1), ('/one', CHAIN, 2), ('/one', DATA, 2)])
        self.assertNotIn('_read_http', vars(self.p.rpc.inner))

    def probe(self, batch):
        def wire(builder, payload, req):
            return grouped(builder) if batch else builder.p.rpc.call(HEIGHT)
        with patch.object(ActivationTransactions, '_prepare', wire):
            return self.service.prepare(self.payload)

    def test_closed_preflight_rechecks_failover_and_charges_unsent_attempt(self):
        for batch in (False, True):
            self.posts.clear()
            self.actions = ['close']
            width = 2 if batch else 1
            with self.subTest(batch=batch), request_scope() as budget:
                self.assertEqual(self.probe(batch), ['0x11']*2 if batch else '0x29')
                self.assertEqual((budget.calls, budget.posts), (1024-width, 2044))
            self.assertEqual([row[1:] for row in self.posts], [
                ('/one', CHAIN, width), ('/two', CHAIN, width), ('/two', DATA if batch else HEIGHT, width)])
            self.assertEqual(self.posts[1][0], self.posts[2][0])
            self.assertEqual(self.p.rpc.inner.active, 0)

    def test_wrong_chain_after_close_never_receives_data(self):
        for batch in (False, True):
            self.posts.clear()
            self.actions = ['close', 'wrong']
            with self.subTest(batch=batch), self.assertRaises(RpcError):
                self.probe(batch)
            self.assertEqual([row[1:3] for row in self.posts], [('/one', CHAIN), ('/two', CHAIN)])

    def test_quota_is_terminal_and_next_request_starts_clean(self):
        for batch in (False, True):
            self.posts.clear()
            self.actions = ['ok', 'quota']
            with self.subTest(batch=batch), self.assertRaises(TransportRefused):
                self.probe(batch)
            self.assertEqual(len(self.posts), 2)
            self.assertEqual(self.probe(False), '0x29')
            self.assertEqual(self.posts[2][1:], ('/one', CHAIN, 1))
            self.assertNotEqual(self.posts[2][0], self.posts[1][0])

    def test_reject_ambiguous_endpoint_before_startup(self):
        for url in ('https://user@provider.invalid', 'https://provider.invalid/#path',
                    'https://provider.invalid:0', 'http://provider.invalid'):
            with self.subTest(url=url), patch.object(self.p.rpc.inner, 'urls', (url,)):
                with self.assertRaises(TransportRefused):
                    ActivationTransactions(self.p, self.policy)
        self.assertFalse(self.posts)

    def test_certificate_failure_stops_before_request_or_failover(self):
        def reject(conn):
            self.assertTrue(conn._context.check_hostname)
            self.assertEqual(conn._context.verify_mode, ssl.CERT_REQUIRED)
            raise ssl.SSLCertVerificationError('test refusal')

        urls = ('https://provider.invalid', self.p.rpc.inner.urls[1])
        with patch.object(self.p.rpc.inner, 'urls', urls), patch(
                'http.client.HTTPSConnection.connect', autospec=True, side_effect=reject) as connect:
            for batch in (False, True):
                with self.subTest(batch=batch), self.assertRaises(TransportRefused):
                    self.probe(batch)
        self.assertEqual(connect.call_count, 2)
        self.assertFalse(self.posts)

    def test_application_refusal_closes_healthy_connection(self):
        sessions = []

        def refuse(builder, payload, req):
            self.assertEqual(builder.p.rpc.call(HEIGHT), '0x29')
            session = builder.p.rpc.inner._read_http.__self__
            sessions.append(session)
            self.assertIsNotNone(session._lanes[threading.current_thread()][1].sock)
            raise ValueError('review refused')

        with patch.object(ActivationTransactions, '_prepare', refuse):
            with self.assertRaisesRegex(ValueError, 'review refused'):
                self.service.prepare(self.payload)
        self.assertTrue(sessions[0]._closed)
        self.assertFalse(sessions[0]._lanes)
        self.assertNotIn('_read_http', vars(self.p.rpc.inner))

    def test_outer_work_and_expiry_limits_cover_retry_and_inflight_response(self):
        self.actions = ['close']
        with self.assertRaisesRegex(WorkLimit, 'rpc_budget'), request_scope(Budget(posts=2)):
            self.probe(True)
        self.assertEqual([row[2] for row in self.posts], [CHAIN])
        self.posts.clear()
        wall = [0]
        with self.assertRaisesRegex(WorkLimit, 'snapshot_expired'), request_scope(), late_reply(wall, 60):
            expire_at(60, lambda: wall[0])
            self.probe(False)
            self.fail('Accepted expired snapshot')
        self.assertEqual([row[2] for row in self.posts], [CHAIN])
        self.assertNotIn('_read_http', vars(self.p.rpc.inner))

    def test_batch_is_charged_per_read_and_original_deadline_is_not_reset(self):
        with self.assertRaisesRegex(WorkLimit, 'rpc_budget'), request_scope(Budget(calls=1)):
            self.probe(True)
        self.assertFalse(self.posts)
        # Simulate reaching the outer deadline while waiting on the preflight.
        clock = [0]
        budget = Budget(clock=lambda: clock[0])
        with self.assertRaisesRegex(WorkLimit, 'deadline'), request_scope(budget), late_reply(clock, 25):
            self.probe(True)
            self.fail('Accepted late preflight')
        self.assertEqual([row[2:] for row in self.posts], [(CHAIN, 2)])
