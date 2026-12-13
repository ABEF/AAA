"""V12 worker preflights across clean HTTP closes, using only loopback."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import threading
from types import SimpleNamespace
import unittest

from frontend_api.wallet_http import TransportRefused
from frontend_api.wallet_rpc_batch import read
from frontend_api.wallet_transport import transport
from zzz_ops.errors import RpcError, WorkLimit
from zzz_ops.rpc import Rpc
from zzz_ops.work_budget import Budget, BudgetedRPC, request_scope


CHAIN, DATA = 'eth_chainId', 'eth_getCode'
AT = dict(blockHash='0x'+'31'*32, requireCanonical=True)
ROWS = [(DATA, ['0x'+f'{i:040x}', AT]) for i in range(1, 18)]


class Handler(BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'
    disable_nagle_algorithm = True

    def log_message(self, *args):
        pass

    def do_POST(self):
        request = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        batch = type(request) is list
        rows = request if batch else [request]
        with self.server.lock:
            action = self.server.response(self.client_address, self.path, rows)
        if action == 'quota':
            status, body = 429, b''
        else:
            status = 200
            results = {CHAIN: hex(4663 + int(action == 'wrong')), DATA: '0x11',
                       'eth_blockNumber': '0x29'}
            replies = [dict(jsonrpc='2.0', id=r['id'], result=results[r['method']]) for r in rows]
            body = json.dumps(replies[::-1] if batch else replies[0]).encode()
        self.send_response(status)
        if action == 'close':
            self.send_header('Connection', 'close')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)


class TransportIntegrity(unittest.TestCase):
    def setUp(self):
        server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        self.addCleanup(server.server_close)
        self.url = f'http://127.0.0.1:{server.server_port}'
        self.posts = []
        self.actions = []
        self.peer_closed = False
        server.lock = threading.Lock()
        server.response = self.response
        thread = threading.Thread(target=server.serve_forever, args=(.01,), daemon=True)
        thread.start()
        self.addCleanup(thread.join)
        self.addCleanup(server.shutdown)
        self.p = SimpleNamespace(wallet_transport_batch=1, wallet_binding_batch=1,
                                 mint_integration_version=3, canonical_schema=12,
                                 lineage=None, _rpc_groups=True)
        self.connect(['/one'])

    def connect(self, paths):
        self.client = Rpc([self.url + path for path in paths], 4663, retries=2, timeout=2)
        self.p.rpc = BudgetedRPC(self.client)

    def response(self, address, path, rows):
        peer = rows[0]['id'] >= 1 << 32
        self.posts.append((address, path, rows[0]['method'], len(rows), peer))
        if peer and not self.peer_closed:
            self.peer_closed = True
            return 'close'
        return self.actions.pop(0) if self.actions else 'ok'

    def test_scalar_standalone_chain_and_data_close_do_not_invalidate_results(self):
        self.actions = ['close', 'ok', 'close', 'ok', 'ok']
        with request_scope() as budget, transport(self.p):
            self.assertEqual(self.p.rpc.call(CHAIN), 4663)
            for _ in range(2):
                self.assertEqual(self.p.rpc.call('eth_blockNumber'), '0x29')
        self.assertEqual([x[2] for x in self.posts], [CHAIN]+[CHAIN, 'eth_blockNumber']*2)
        self.assertEqual((budget.calls, budget.posts), (1021, 2043))

    def test_scalar_closed_preflight_rechecks_before_sending(self):
        self.actions = ['close']
        with request_scope() as budget, transport(self.p):
            self.assertEqual(self.p.rpc.call('eth_blockNumber'), '0x29')
        self.assertEqual([x[2] for x in self.posts], [CHAIN, CHAIN, 'eth_blockNumber'])
        self.assertEqual(self.posts[1][0], self.posts[2][0])
        # The blocked data attempt remains charged even though it sent no bytes.
        self.assertEqual((budget.calls, budget.posts), (1023, 2044))

    def test_group_failover_after_close_refuses_wrong_chain(self):
        self.connect(['/one', '/two'])
        self.actions = ['close', 'wrong']
        with request_scope(), transport(self.p):
            with self.assertRaisesRegex(RpcError, 'chain mismatch'):
                read(self.client, ROWS[:2])
        self.assertEqual([x[1:4] for x in self.posts], [('/one', CHAIN, 2), ('/two', CHAIN, 2)])

    def test_closed_peer_retries_without_repeating_the_other_lane(self):
        with request_scope() as budget, transport(self.p):
            result = self.client._wallet_session.pair(ROWS[:16], ROWS[16:], False, False)
        self.assertEqual(result, ('0x11',)*17)
        for peer, methods in ((False, [CHAIN, DATA]), (True, [CHAIN, CHAIN, DATA])):
            posts = [x for x in self.posts if x[4] == peer]
            self.assertEqual([x[2] for x in posts], methods)
            self.assertEqual(posts[-2][0], posts[-1][0])
        self.assertEqual((budget.calls, budget.posts), (1007, 2042))
        self.assertNotIn('_wallet_session', vars(self.client))

    def test_retry_stops_on_work_limit_quota_or_repeated_close(self):
        for action, limit, error, count in (('ok', 2, WorkLimit, 1),
                                            ('quota', 4, TransportRefused, 2),
                                            ('close', 4, RpcError, 2)):
            self.actions = ['close', action]
            self.posts.clear()
            with self.subTest(action=action), request_scope(Budget(posts=limit)), transport(self.p):
                with self.assertRaises(error):
                    read(self.client, ROWS[:2])
                self.assertEqual([x[2] for x in self.posts], [CHAIN]*count)
