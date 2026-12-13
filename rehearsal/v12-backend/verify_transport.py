"""Loopback comparison for one bounded static stage, never a provider test."""
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import sys
import threading
import time
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from frontend_api.canonical_cache import scope, prime, cached
from frontend_api.wallet_rpc_batch import DECIMALS
from frontend_api.wallet_transport import transport
from zzz_ops.rpc import Rpc
from zzz_ops.work_budget import BudgetedRPC, request_scope

AT = dict(blockHash='0x'+'ab'*32, requireCanonical=True)
ROWS = [dict(to='0x'+f'{i:040x}', data=DECIMALS) for i in range(1,65)]


def require(ok):
    if not ok:
        raise ValueError('Synthetic fixed read differs')


class Endpoint(BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'
    disable_nagle_algorithm = True

    def setup(self):
        super().setup()
        self.connection.settimeout(4)
        with self.server.lock:
            self.server.connections += 1

    def log_message(self, *args):
        pass

    def do_POST(self):
        s = self.server
        size = int(self.headers['Content-Length'])
        require(self.path == '/' and 0 < size < 32768)
        rows = json.loads(self.rfile.read(size))
        require(type(rows) is list and len(rows) == 16)
        with s.lock:
            s.active += 1
            s.peak = max(s.peak, s.active)
        try:
            time.sleep(s.delay_ms/1000)
            response = []
            for row in reversed(rows):
                if row['method'] == 'eth_chainId':
                    require(not row['params'])
                    result = '0x7a69'
                else:
                    require(row['method']=='eth_call')
                    tx, at = row['params']
                    require(tx in ROWS and at == AT)
                    result = '0x'+tx['to'][2:].rjust(64, '0')
                response.append(dict(jsonrpc='2.0', id=row['id'], result=result))
            data = json.dumps(response).encode()
        finally:
            with s.lock:
                s.active -= 1
        self.send_response(200)
        self.send_header('Content-Length', str(len(data)))
        self.end_headers()
        self.wfile.write(data)


def sample(delay_ms, enabled):
    with ThreadingHTTPServer(('127.0.0.1',0), Endpoint) as server:
        server.lock = threading.Lock()
        server.connections = server.active = server.peak = 0
        server.delay_ms = delay_ms
        host = threading.Thread(target=server.serve_forever,args=(.02,))
        host.start()
        try:
            rpc = Rpc([f'http://127.0.0.1:{server.server_port}'],31337,retries=1)
            p = SimpleNamespace(rpc=BudgetedRPC(rpc), _rpc_groups=True, wallet_binding_batch=1,
                                wallet_transport_batch=enabled, canonical_schema=12,
                                mint_integration_version=3, lineage=None)
            start = time.monotonic()
            with request_scope() as budget, transport(p), scope(p):
                prime(p, AT, 'eth_call', ROWS)
                for i, tx in enumerate(ROWS,1):
                    require(cached(p,AT,tx['to'],DECIMALS)==(True,'0x'+f'{i:064x}'))
                require((budget.calls,budget.posts)==(1024-64,2048-8))
            duration = time.monotonic()-start
        finally:
            server.shutdown()
            host.join()
        require(server.active==0 and (server.connections,server.peak)==((2,2) if enabled else (8,1)))
        return dict(transport=enabled,delay_ms=delay_ms,connections=server.connections,peak=server.peak,
                    seconds=round(duration,6),direct_words=64,posts=8)


if __name__ == '__main__':
    print(json.dumps([sample(ms, option) for ms in (34,109) for option in (0,1)]))
