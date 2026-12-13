"""Fresh loopback-only checks for request-local V12 HTTP connections."""
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import ssl
import threading
import unittest
from unittest.mock import patch

from frontend_api.wallet_http import WalletHTTP, TransportRefused
from zzz_ops.errors import WorkLimit
from zzz_ops.rpc import Rpc
from zzz_ops.work_budget import Budget, request_scope


OK = b'HTTP/1.1 200 OK\r\n'
DATA = OK + b'Content-Length: 2\r\n\r\n{}'
CHUNKS = OK + b'Transfer-Encoding: chunked\r\n\r\n'


class Handler(BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'
    disable_nagle_algorithm = True

    def setup(self):
        super().setup()
        self.connection.settimeout(4)
        with self.server.lock:
            self.server.accepted += 1
            self.serial = self.server.accepted

    def log_message(self, *args):
        pass

    def do_POST(self):
        body = self.rfile.read(int(self.headers['Content-Length']))
        with self.server.lock:
            self.server.posts.append((self.serial, self.path, body))
            reply = self.server.replies.pop(0)
        if callable(reply):
            reply = reply()
        if reply is None:
            self.close_connection = True
            return
        if b'Connection: close' in reply:
            self.close_connection = True
        self.wfile.write(reply)


class WalletTransport(unittest.TestCase):
    def setUp(self):
        server = self.server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        self.addCleanup(server.server_close)
        server.posts, server.replies = [], []
        server.accepted = 0
        server.lock = threading.Lock()
        thread = threading.Thread(target=server.serve_forever, args=(.02,), daemon=True)
        thread.start()
        self.addCleanup(thread.join)
        self.addCleanup(server.shutdown)
        self.root = 'http://127.0.0.1:%d' % server.server_port
        self.url = self.root + '/private?provider=sample'
        self.other = self.root + '/different'
        self.reader = WalletHTTP(Rpc([self.url, self.other], 4663, timeout=2))
        self.addCleanup(self.reader.close)

    def test_exact_url_lifetime_reuse_and_clean_server_close(self):
        self.server.replies.extend([DATA, CHUNKS + b'1\r\n{\r\n1\r\n}\r\n0\r\n\r\n',
                                    DATA, OK + b'Connection: close\r\nContent-Length: 2\r\n\r\n{}', DATA])
        with request_scope():
            for url in (self.url, self.url, self.other, self.other, self.other):
                self.assertEqual(self.reader.read(url, b'payload'), b'{}')
            self.reader.close()
            with self.assertRaises(TransportRefused):
                self.reader.read(self.url, b'new')
        self.assertEqual([x[0] for x in self.server.posts], [1, 1, 2, 2, 3])
        self.assertEqual(self.server.posts[0][1:], ('/private?provider=sample', b'payload'))

    def test_two_threads_use_separate_persistent_connections(self):
        barrier = threading.Barrier(2, timeout=3)

        def together():
            barrier.wait()
            return DATA

        def send(body):
            with request_scope():
                for _ in range(2):
                    self.assertEqual(self.reader.read(self.url, body), b'{}')

        self.server.replies.extend([together]*4)
        with ThreadPoolExecutor(max_workers=1) as pool, ThreadPoolExecutor(max_workers=1) as extra:
            other = pool.submit(send, b'worker')
            send(b'caller')
            other.result()
            with self.assertRaises(TransportRefused):
                extra.submit(send, b'third').result()
        self.assertEqual(len(self.server.posts), 4)
        self.assertEqual(len(set(self.server.posts)), 2)
        self.assertEqual(self.server.accepted, 2)

    def test_interrupted_or_short_reply_never_replayed_by_transport(self):
        short = OK + b'Connection: close\r\nContent-Length: 3\r\n\r\n{}'
        self.server.replies.extend([None, short, DATA])
        with request_scope():
            for body in (b'first', b'second'):
                with self.assertRaises(OSError):
                    self.reader.read(self.url, body)
            self.assertEqual(self.reader.read(self.url, b'third'), b'{}')
        self.assertEqual([x[2] for x in self.server.posts], [b'first', b'second', b'third'])
        self.assertEqual(self.server.accepted, 3)

    def test_refusals_do_not_follow_redirects_or_reuse_damaged_connections(self):
        invalid = [b'HTTP/1.1 307 Temporary Redirect\r\nLocation: /sample\r\nContent-Length: 0\r\n\r\n',
                   b'HTTP/1.1 429 Rate Limited\r\nContent-Length: 0\r\n\r\n',
                   OK + b'Content-Length: 2\r\nContent-Length: 2\r\n\r\n{}',
                   OK + b'Content-Length: 2\r\nTransfer-Encoding: chunked\r\n\r\n',
                   OK + b'Content-Length: 8388609\r\n\r\n',
                   OK + b'Content-Encoding: gzip\r\nContent-Length: 2\r\n\r\n{}',
                   CHUNKS + b'-1\r\n', CHUNKS + b'800001\r\n',
                   CHUNKS + b'2\r\n{}XX\r\n', CHUNKS + b'0\r\ntrailer\r\n']
        self.server.replies.extend(invalid + [DATA])
        with request_scope():
            for _ in invalid:
                with self.assertRaises(TransportRefused) as refused:
                    self.reader.read(self.url, b'bad')
                self.assertNotIn('sample', str(refused.exception))
            self.assertEqual(self.reader.read(self.url, b'new'), b'{}')
        self.assertEqual(self.server.accepted, len(invalid)+1)
        self.assertTrue(all(x[1] == '/private?provider=sample' for x in self.server.posts))

    def test_deadlines_cover_the_whole_exchange(self):
        now = [0]

        def advance():
            now[0] += 3
            return DATA

        self.server.replies.extend([advance, advance, DATA])
        with request_scope(), patch('frontend_api.wallet_http.time') as clock:
            clock.monotonic.side_effect = lambda: now[0]
            with self.assertRaisesRegex(TransportRefused, 'deadline'):
                self.reader.read(self.url, b'late')
        with self.assertRaises(WorkLimit), request_scope(Budget(seconds=2, clock=lambda: now[0])):
            self.reader.read(self.url, b'expired')
        with request_scope():
            self.assertEqual(self.reader.read(self.url, b'fresh'), b'{}')
        self.assertEqual(self.server.accepted, 3)

    def test_invalid_targets_tls_identity_and_required_scope(self):
        for url in ('https://user:sample@provider.invalid', 'https://provider.invalid/#sample',
                    'https://provider.invalid:0', 'https://provider.invalid/with spaces'):
            with self.assertRaises(TransportRefused):
                WalletHTTP(Rpc([url], 4663))
        with self.assertRaises(TransportRefused):
            self.reader.read(self.url, b'no-budget')
        with request_scope(), self.assertRaises(TransportRefused):
            self.reader.read(self.root, b'wrong-target')
        self.assertEqual(self.server.posts, [])
        secure = WalletHTTP(Rpc(['https://provider.invalid'], 4663))
        self.addCleanup(secure.close)
        self.assertTrue(secure._context.check_hostname)
        self.assertEqual(secure._context.verify_mode, ssl.CERT_REQUIRED)
        with request_scope(), patch('frontend_api.wallet_http.http.client.HTTPSConnection') as conn:
            conn.return_value.connect.side_effect = ssl.SSLCertVerificationError('sample')
            with self.assertRaises(TransportRefused) as refused:
                secure.read('https://provider.invalid', b'payload')
            self.assertNotIn('sample', str(refused.exception))
            self.assertIs(conn.call_args.kwargs['context'], secure._context)
            conn.return_value.request.assert_not_called()
            conn.return_value.close.assert_called_once()
