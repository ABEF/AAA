"""Local HTTP service and read-only wire observation for the isolated rehearsal."""

from collections import Counter
from contextlib import contextmanager
import hashlib
from http.client import HTTPConnection
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import threading
import time

from frontend_api.admission import ClientAdmission
from frontend_api.server import ReadServer, handler
from frontend_api.worker import WorkerPool


LOOPBACK = "127.0.0.1"
ALLOWED_READS = frozenset({"eth_chainId", "eth_blockNumber", "eth_getBlockByNumber",
                          "eth_getBlockByHash", "eth_getCode", "eth_getBalance",
                          "eth_call", "eth_estimateGas", "eth_gasPrice"})
MAX_RPC_RESPONSE = 8 * 1024 * 1024
MAX_RPC_REQUEST = 64 * 1024
MAX_WIRE_ARTIFACT = 256 * 1024 * 1024


def sha256(data):
    return hashlib.sha256(data).hexdigest()


@contextmanager
def serve_in_thread(server):
    worker = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": .1})
    worker.start()
    try:
        yield server.server_address[1]
    finally:
        server.shutdown()
        server.server_close()
        worker.join(timeout=3)
        if worker.is_alive():
            raise RuntimeError("Owned HTTP listener did not stop")


class WireObserver:
    def __init__(self, path):
        self.path = path
        self.rows = []
        self.written = 0
        self.lock = threading.Lock()
        self.raw = None

    def record(self, method, request, status, response):
        parsed = json.loads(response)
        error = parsed.get("error")
        row = {"index": len(self.rows), "method": method, "status": status,
               "request_sha256": sha256(request), "response_sha256": sha256(response),
               "response_bytes": len(response), "rpc_error_code": error.get("code") if isinstance(error, dict) else None}
        envelope = {"observed": row, "request": json.loads(request), "response": parsed}
        raw = (json.dumps(envelope, separators=(",", ":"), allow_nan=False) + "\n").encode("utf-8")
        if self.written + len(raw) > MAX_WIRE_ARTIFACT:
            raise RuntimeError("Private wire capture exceeded its finite bound")
        self.raw.write(raw)
        self.raw.flush()
        self.written += len(raw)
        with self.lock:
            self.rows.append(row)

    def count(self):
        with self.lock:
            return len(self.rows)

    def summary(self, start):
        with self.lock:
            rows = self.rows[start:]
        counts = Counter(row["method"] for row in rows)
        errors = [row for row in rows if row["status"] != 200 or row["rpc_error_code"] is not None]
        return {"start_index": start, "record_count": len(rows), "physical_rpc_posts": len(rows),
                "rpc_methods": dict(sorted(counts.items())),
                "logical_rpc_calls_upper_bound": counts["eth_chainId"],
                "logical_count_basis": "One chain check per attempt. Retries can increase checks above logical calls.",
                "rpc_errors": [{"index": row["index"], "method": row["method"],
                                "status": row["status"], "code": row["rpc_error_code"]} for row in errors]}


@contextmanager
def observe_wire(fixture, path):
    """Forward the exact allowed requests and response bytes to one owned node."""
    node = fixture.node
    port = node.port
    observer = WireObserver(path)
    upstream = HTTPConnection(LOOPBACK, port, timeout=5)

    class Forwarder(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.0"

        def log_message(self, fmt, *args):
            pass

        def do_POST(self):
            self.close_connection = True
            try:
                lengths = self.headers.get_all("Content-Length", [])
                if (self.path != "/" or self.client_address[0] != LOOPBACK or len(lengths) != 1
                        or not lengths[0].isdigit() or not 1 <= int(lengths[0]) <= MAX_RPC_REQUEST
                        or self.headers.get_all("Transfer-Encoding") or self.headers.get_all("Expect")):
                    raise ValueError("Invalid fixture wire request")
                if node.proc.poll() is not None or node.port != port:
                    raise RuntimeError("Owned node changed while observing")
                raw = self.rfile.read(int(lengths[0]))
                message = json.loads(raw)
                if (type(message) is not dict or set(message) != {"jsonrpc", "id", "method", "params"}
                        or message["method"] not in ALLOWED_READS or type(message["params"]) is not list):
                    raise ValueError("Unknown or mutable fixture RPC request")
                upstream.request("POST", "/", raw, {"Content-Type": "application/json"})
                reply = upstream.getresponse()
                body = reply.read(MAX_RPC_RESPONSE + 1)
                if len(body) > MAX_RPC_RESPONSE or node.proc.poll() is not None:
                    raise RuntimeError("Owned response bound or life check failed")
                observer.record(message["method"], raw, reply.status, body)
                self.send_response(reply.status)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.send_header("Connection", "close")
                self.end_headers()
                self.wfile.write(body)
            except (OSError, ValueError, RuntimeError):
                upstream.close()
                self.close_connection = True

    fixture.node.guard()
    try:
        with path.open("xb") as stream:
            observer.raw = stream
            with serve_in_thread(HTTPServer((LOOPBACK, 0), Forwarder)) as loopback_port:
                yield loopback_port, observer
    finally:
        upstream.close()


class ClaimHTTP:
    """Honor the stock client admission policy with one sequential requester."""

    def __init__(self, port, observer):
        self.port = port
        self.observer = observer
        self.last = None

    def plan(self, request):
        if self.last is not None:
            time.sleep(max(0, self.last + 10.1 - time.monotonic()))
        self.last = time.monotonic()
        start = self.observer.count()
        connection = HTTPConnection(LOOPBACK, self.port, timeout=35)
        try:
            body = json.dumps(request, separators=(",", ":")).encode("utf-8")
            connection.request("POST", "/v1/claims/plan", body, {"Content-Type": "application/json"})
            response = connection.getresponse()
            raw = response.read(1024 * 1024 + 1)
            if len(raw) > 1024 * 1024:
                raise ValueError("Unexpected oversized fixture plan response")
            outcome = json.loads(raw)
            return {"status": response.status, "result": outcome, "response_sha256": sha256(raw),
                    "elapsed_seconds": round(time.monotonic() - self.last, 6),
                    "rpc": self.observer.summary(start)}
        finally:
            connection.close()


@contextmanager
def serve_claims(config, policy, observer):
    pool = WorkerPool(config, transaction_config=policy, workers=1)
    server = ReadServer((LOOPBACK, 0), handler(pool, pool), max_connections=8, admission=ClientAdmission())
    with serve_in_thread(server) as port:
        yield ClaimHTTP(port, observer)
