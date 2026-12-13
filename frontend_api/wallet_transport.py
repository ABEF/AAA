"""Request-local HTTP reuse and two independent V12 read groups at a time."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
import itertools
import threading

from frontend_api.wallet_http import WalletHTTP, TransportRefused
from frontend_api.wallet_rpc_batch import _send, read, MAX_ROWS
from zzz_ops.errors import RpcError, WorkLimit
from zzz_ops.rpc import Rpc
from zzz_ops.work_budget import BudgetedRPC, checkpoint, request_scope


class _Session:
    def __init__(self, client, budget):
        self.client = client
        self.budget = budget
        self.budget_lock = threading.Lock()
        self.http = WalletHTTP(client, require_chain_on_open=True)
        # Multiple configured providers must retain the serial failover cursor.
        self.parallel = len(client.urls) == 1
        self.pool = None

    def _run(self, client, gate, rows, proof, health, lengths):
        # The second thread gets the same budget and no canonical cache.
        try:
            with request_scope(self.budget):
                if proof:
                    return _send(client, rows, gate=gate, lengths=lengths)
                return read(client, rows, token_health=health, gate=gate)
        except BaseException:
            gate.abort()
            raise

    def pair(self, left, right, proof, health, *, helper_sizes=None):
        sizes = (None, None)
        width = MAX_ROWS
        if helper_sizes is not None:
            if (not proof or health or len(helper_sizes) != 12 or len(right) != 6
                    or any(method != 'eth_call' or 'to' in params[0] for method, params in left + right)):
                raise ValueError('Expected two six-call static helper groups')
            width = 6
            sizes = helper_sizes[:6], helper_sizes[6:]
        if (not self.parallel or len(left) != width or not 1 <= len(right) <= width or
                any(params[1] != left[0][1][1] for _, params in left + right)):
            raise ValueError('Expected independent groups at one canonical block')
        if self.pool is None:
            # One private client per thread. Keep disjoint response IDs even
            # if a provider returns a sibling's complete response by mistake.
            peer = Rpc(list(self.client.urls), self.client.chain_id,
                       timeout=self.client.timeout, retries=self.client.retries)
            peer._ids = itertools.count(1 << 32)
            peer._read_http = self.http.read
            peer._wallet_session = self
            self.peer = peer
            self.pool = ThreadPoolExecutor(max_workers=1, thread_name_prefix='v12-read')
        gate = threading.Barrier(2)
        future = self.pool.submit(self._run, self.peer, gate, right, proof, health, sizes[1])
        try:
            first = self._run(self.client, gate, left, proof, health, sizes[0])
        except BaseException as exc:
            # Always join the sibling before leaving. Expired budgets take
            # precedence over a barrier cancellation from the other lane.
            gate.abort()
            other = future.exception()
            checkpoint()
            if isinstance(other, WorkLimit) or (
                    isinstance(other, TransportRefused) and not isinstance(exc, WorkLimit)):
                raise other
            if isinstance(exc, threading.BrokenBarrierError):
                if other is not None and not isinstance(other, threading.BrokenBarrierError):
                    raise other
                raise RpcError('Wallet preflight interrupted') from None
            raise
        second = future.result()
        checkpoint()
        return first + second

    def close(self):
        try:
            if self.pool is not None:
                self.pool.shutdown(wait=True, cancel_futures=True)
                del self.peer._wallet_session
        finally:
            self.http.close()


@contextmanager
def transport(p):
    """Private read worker only. Leave the keeper and unsigned builders alone."""
    if not getattr(p, 'wallet_transport_batch', 0):
        yield
        return
    if (not p._rpc_groups or p.wallet_binding_batch != 1 or p.canonical_schema != 12 or
            p.mint_integration_version != 3 or p.lineage is not None or
            type(p.rpc) is not BudgetedRPC or type(p.rpc.inner) is not Rpc or
            checkpoint() is None):
        raise ValueError('Expected admitted original V12 worker')
    client = p.rpc.inner
    if ('_read_http' in vars(client) or '_wallet_session' in vars(client) or
            client.transport_attempt_complete is not None):
        raise ValueError('Expected dedicated unmodified wallet transport')
    with request_scope() as budget:
        session = _Session(client, budget)
        client._read_http = session.http.read
        client._wallet_session = session
        try:
            yield
        finally:
            del client._wallet_session, client._read_http
            session.close()
