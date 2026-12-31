"""Loopback fixture for fresh, unmodified V12 worker processes in the private lab."""
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler
import importlib.util
import json
from pathlib import Path
import threading
import time

from frontend_api import worker
from frontend_api.worker import WorkerPool
import listeners


def _transport_fixture():
    # Reuse the independent helper encoders and bounded HTTP server. The
    # three-NFT ledger and clock come from portfolio.fixture, not the old lab.
    path = Path(worker.__file__).resolve().parents[1] / 'rehearsal' / 'v12-backend' / 'rpc.py'
    spec = importlib.util.spec_from_file_location('browser_synthetic_rpc', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


_wire = _transport_fixture()
_METHODS = frozenset(('eth_chainId', 'eth_blockNumber', 'eth_getBlockByNumber',
                      'eth_getBlockByHash', 'eth_call', 'eth_getCode', 'eth_getStorageAt',
                      'eth_getBalance', 'eth_estimateGas', 'eth_gasPrice', 'debug_traceCall'))


class _ReaderRPC:
    def __init__(self, f):
        self.f = f
        self.helpers = _wire._Batches(f.inner.responses, f.c)

    def call(self, method, params):
        if method == 'eth_call' and 'to' not in params[0]:
            tx, at = params
            if (at != dict(blockHash=self.f.inner.hash, requireCanonical=True)
                    or set(tx) != {'from', 'gas', 'value', 'data'}
                    or tx['from'] != '0x' + '0' * 40 or tx['gas'] != hex(24_000_000)
                    or tx['value'] != '0x0'):
                raise ValueError('Unexpected helper envelope')
            return self.helpers.constructor(tx)
        return self.f.rpc.call(method, params)


def reader_rpc(f):
    return _ReaderRPC(f)


class _Fixture:
    def __init__(self, rpc, events):
        self.rpc, self.events = rpc, events
        self.lock = threading.Lock()
        self.failed = threading.Event()

    def error(self, _reason):
        # Do not log method parameters, bodies, private URLs or exception text.
        self.failed.set()

    def answer(self, payload):
        requests = _wire._requests(payload)
        names = tuple(r['method'] for r in requests)
        if not set(names) <= _METHODS:
            raise ValueError('Unsupported fixture method')
        with self.lock:
            if self.failed.is_set() or len(self.events) >= 50_000:
                raise ValueError('Fixture unavailable')
            self.events.append((time.monotonic(), names))
            replies = []
            # Reverse batch order to exercise the actual request ID join.
            for request in reversed(requests):
                method = request['method']
                result = self.rpc.call(method, request['params'])
                if method == 'eth_chainId' and type(result) is int:
                    result = hex(result)
                replies.append(dict(jsonrpc='2.0', id=request['id'], result=result))
        data = json.dumps(replies if type(payload) is list else replies[0],
                          separators=(',', ':'), allow_nan=False).encode()
        if len(data) > _wire.MAX_REQUEST:
            raise ValueError('Unexpected fixture response size')
        return data


class _Handler(BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'
    disable_nagle_algorithm = True

    def log_message(self, *args):
        pass

    def do_POST(self):
        lab = self.server.lab
        try:
            length = int(self.headers.get('Content-Length', '0'))
            if (self.path != '/' or not 1 <= length <= _wire.MAX_REQUEST
                    or self.headers.get_all('Content-Length') != [str(length)]
                    or self.headers.get_all('Transfer-Encoding')):
                raise ValueError('Unexpected fixture HTTP envelope')
            raw = self.rfile.read(length)
            if len(raw) != length:
                raise ValueError('Truncated fixture request')
            body = lab.answer(json.loads(raw, object_pairs_hook=_wire._unique))
        except Exception:
            lab.error('refused')
            self.send_error(400, 'Unsupported fixture request')
            return
        self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)


@contextmanager
def endpoint(rpc, events):
    """Share one ephemeral synthetic provider across the three listeners."""
    lab = _Fixture(rpc, events)
    with _wire._Server(('127.0.0.1', 0), _Handler) as server:
        server.lab = lab
        thread = threading.Thread(target=server.serve_forever, args=(0.05,))
        thread.start()
        try:
            yield f'http://127.0.0.1:{server.server_port}'
        finally:
            server.shutdown()
            thread.join()
    if lab.failed.is_set():
        raise RuntimeError('Synthetic provider refused an operation')


def reads(f, url):
    config = dict(f.config, rpc_urls=[url])
    identities = listeners.pair(config, dict(f.scalar, rpc_urls=[url]))
    if identities['reader'] != f.gets.identity:
        raise ValueError('Reader configuration mismatch')
    return WorkerPool(config, workers=4, reuse_checkpoint_admission=True)
