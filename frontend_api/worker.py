"""Killable isolated API workers with bounded parallel admission."""
from __future__ import annotations

import json
import multiprocessing
import queue
from pathlib import Path
import tempfile
import threading
import time

from frontend_api.service import Projection, UnknownNFT
from frontend_api.http_runtime import ServiceBusy
from zzz_ops.errors import RpcError, WorkLimit
from zzz_ops.work_budget import request_scope

MAX_RESULT = 1024 * 1024
HARD_SECONDS = 30
_log_lock = threading.Lock()


def _log_record(record):
    # print can write the JSON and its newline separately on unbuffered
    # stdout. Serialize both across request and quarantine supervisors.
    line = json.dumps(record)
    with _log_lock:
        print(line, flush=True)


def _release_status(started, wall_start, stamp, expiry):
    """Include decoding and cleanup. A wall clock rollback buys no extra time."""
    now = time.time()
    elapsed = time.monotonic() - started
    if elapsed >= HARD_SECONDS:
        return 'deadline'
    if (expiry is not None and max(now, wall_start + elapsed) >= expiry or
            stamp is not None and stamp > now + 30):
        return 'snapshot_expired'
    return 'ok'


def _send_checkpoint_admission(connection, admission, outcome):
    """One trusted-parent builtin message; the sender owns its write handle."""
    try:
        connection.send(admission)
        outcome.append(True)
    except BaseException:
        outcome.append(False)
    finally:
        try:
            connection.close()
        except BaseException:
            outcome.append(False)


def _run(output, config, activation_config, action, payload, transaction_config=None,
         checkpoint_channel=None):
    # Catch/sanitize failures inside the child: multiprocessing must never print
    # upstream exception strings or configured credentials in a traceback.
    try:
        checkpoint_admission = None
        proofs = ()
        if checkpoint_channel is not None:
            # Only the private one-way handle passed by our trusted supervisor
            # can provide this message. No file/network/application pickle input.
            try:
                if activation_config is not None or transaction_config is not None or action in (
                        'activation','transactions','claim_plan'):
                    raise ValueError('Prepared checkpoint admission is read-only')
                checkpoint_admission = checkpoint_channel.recv()
                if type(checkpoint_admission) is not tuple:
                    raise ValueError('Invalid private checkpoint admission message')
                if len(checkpoint_admission)==3 and checkpoint_admission[0]=='wallet_static_v1':
                    if action!='wallet_aggregate':
                        raise ValueError('Unexpected public wallet table')
                    _,checkpoint_admission,proofs = checkpoint_admission
            finally:
                checkpoint_channel.close()
        from frontend_api.activation import ActivationTransactions, ActivationInputError
        p = (Projection(config) if checkpoint_admission is None else
             Projection(config, _checkpoint_admission=checkpoint_admission))
        from frontend_api.wallet_transport import transport
        with request_scope(), transport(p):
            if action == 'protocol':
                result = p.protocol()
            elif action == 'mint_readiness':
                result = p.mint_readiness()
            elif action == 'nft':
                result = p.nft(payload)
            elif action == 'card_at':
                result = p.card_at(*payload)
            elif action == 'nft_at':
                result = p.nft_at(*payload)
            elif action == 'wallet':
                result = p.wallet(payload)
            elif action == 'wallet_page':
                result = p.wallet_page(*payload)
            elif action == 'collection':
                result = p.collection(*payload)
            elif action == 'wallet_summary':
                result = p.wallet_summary(*payload)
            elif action == 'wallet_summary_all':
                result = p.wallet_summary_all(*payload)
            elif action == 'wallet_earnings':
                result = p.wallet_earnings(*payload)
            elif action == 'wallet_view':
                result = p.wallet_view(*payload)
            elif action == 'wallet_aggregate':
                from frontend_api.read_batch import _public_proofs
                with _public_proofs(proofs):
                    result = p.wallet_aggregate(*payload)
            elif action == 'earnings':
                result = p.earnings(payload)
            elif action == 'earnings_at':
                result = p.earnings_at(*payload)
            elif action == 'activation' and activation_config is not None:
                result = ActivationTransactions(p, activation_config).prepare(payload)
            elif action == 'transactions' and transaction_config is not None:
                from frontend_api.transactions import Transactions
                result = Transactions(p, transaction_config).prepare(payload)
            elif action == 'claim_plan' and transaction_config is not None:
                from frontend_api.transactions import Transactions
                result = Transactions(p, transaction_config).plan_claims(payload)
            else:
                raise ValueError('Unsupported operation')
        envelope = {'ok': result}
    except WorkLimit as exc:
        envelope = {'error': exc.reason}
    except UnknownNFT:
        envelope = {'error': 'nft_not_minted'}
    except BaseException as exc:
        # Map only the exact known input exception; no names or messages leak.
        from frontend_api.activation import ActivationInputError
        from frontend_api.transactions import TransactionInputError
        envelope = {'error': 'invalid_activation' if isinstance(exc, ActivationInputError) else
                    'invalid_transaction' if isinstance(exc, TransactionInputError) else 'unavailable'}
    try:
        encoded = json.dumps(envelope, separators=(',', ':'), allow_nan=False).encode()
        if len(encoded) > MAX_RESULT:
            encoded = b'{"error":"result_limit"}'
        Path(output).write_bytes(encoded)
    except BaseException:
        # Parent rejects missing/partial/malformed output after the child exits.
        pass


class WorkerClient:
    """One child per operation, no orphan work after the response deadline.

    The supervisor uses spawn on every OS. A worker can read RPC/history but
    cannot sign or broadcast. Each client handles one child; WorkerPool owns a
    finite set of independent clients. Proxy/rate limits remain required.
    """

    def __init__(self, config, activation_config=None, *, transaction_config=None,
                 reuse_checkpoint_admission=False, _pool_admission=None):
        # Validate before accepting requests, without network calls.
        self.config = json.loads(json.dumps(config))
        self.activation_config = json.loads(json.dumps(activation_config))
        self.transaction_config = json.loads(json.dumps(transaction_config))
        if activation_config is not None and transaction_config is not None:
            raise ValueError('Use separate listeners for activation and mint/claim preparation')
        if type(reuse_checkpoint_admission) is not bool or (
                reuse_checkpoint_admission and (activation_config is not None or transaction_config is not None)) or (
                _pool_admission is not None and not reuse_checkpoint_admission):
            raise ValueError('Checkpoint admission requires an explicit read-only listener')
        self._checkpoint_admission = None
        self._static_inputs = None
        if self.config.get('wallet_rpc_batch') and not reuse_checkpoint_admission:
            raise ValueError('Wallet RPC grouping requires a read-only checkpoint listener')
        if reuse_checkpoint_admission:
            p = Projection(self.config, _checkpoint_admission=_pool_admission,
                           _prepare_checkpoint_admission=_pool_admission is None)
            self._checkpoint_admission = p.earnings_history.checkpoint.worker_admission()
        else:
            p = Projection(self.config)
        self.chain = p.chain
        # Projection validates and normalizes integer JSON/decimal-string ages.
        self._max_age = p.max_age
        if activation_config is not None:
            from frontend_api.activation import ActivationTransactions
            ActivationTransactions(p, self.activation_config)
        if transaction_config is not None:
            from frontend_api.transactions import Transactions
            Transactions(p, self.transaction_config)
        if reuse_checkpoint_admission:
            del p
            import gc
            gc.collect()
        self._lock = threading.Lock()
        self._unreaped = None

    def _request(self, action, payload=None):
        from frontend_api.activation import ActivationInputError
        from frontend_api.transactions import TransactionInputError
        if not self._lock.acquire(blocking=False):
            raise RpcError('Request worker unavailable')
        # Check quarantine under admission, not before it: a caller can be
        # preempted while the preceding request is finishing failed cleanup.
        if self._unreaped is not None:
            self._lock.release()
            raise RpcError('Request worker unavailable')
        wall_start = time.time()
        started = time.monotonic()
        event = 'failed'
        process = None
        directory = None
        admission_receiver = admission_sender = None
        sender_thread = None
        sender_started = False
        send_outcome = []
        try:
            directory = tempfile.TemporaryDirectory(prefix='popl-read-')
            output = Path(directory.name) / 'result.json'
            arguments = (str(output), self.config, self.activation_config, action, payload)
            context = multiprocessing.get_context('spawn')
            if self.transaction_config is not None or self._checkpoint_admission is not None:
                arguments += (self.transaction_config,)
            if self._checkpoint_admission is not None:
                # Large data MUST NOT be an argument to synchronous start(). A
                # blocked child import could otherwise stall its initial pipe
                # write before the parent's tracked-process watchdog can run.
                admission_receiver, admission_sender = context.Pipe(duplex=False)
                arguments += (admission_receiver,)
            process = context.Process(target=_run, args=arguments, daemon=True)
            process.start()
            if admission_receiver is not None:
                # The child is now the sole reader. Killing/reaping it reliably
                # breaks a blocked send; retaining this copy would prevent that.
                admission_receiver.close()
                admission_receiver = None
                if time.monotonic() - started >= HARD_SECONDS:
                    event = 'deadline'
                    raise WorkLimit('deadline')
                message = self._checkpoint_admission
                if self._static_inputs is not None and action=='wallet_aggregate':
                    identities,pages = self._static_inputs
                    offset = payload[2]
                    if type(offset) is int and 0<=offset<4*len(pages) and offset%4==0:
                        message = ('wallet_static_v1',message,identities+pages[offset//4])
                sender_thread = threading.Thread(target=_send_checkpoint_admission,
                    args=(admission_sender,message,send_outcome),
                    name='popl-checkpoint-admission-send',daemon=True)
                # Transfer ownership BEFORE start: interruption during start may
                # leave a late thread. If its state is uncertain, quarantine and
                # retain the handle rather than closing under that future writer.
                sender_started = True
                sender_thread.start()
                sender_thread.join(max(0,HARD_SECONDS-(time.monotonic()-started)))
                if sender_thread.is_alive():
                    event = 'deadline'
                    raise WorkLimit('deadline')
                if send_outcome != [True]:
                    raise RpcError('Checkpoint admission transfer unavailable')
            process.join(max(0, HARD_SECONDS - (time.monotonic() - started)))
            if process.is_alive():
                event = 'deadline'
                raise WorkLimit('deadline')
            if time.monotonic() - started >= HARD_SECONDS:
                event = 'deadline'
                raise WorkLimit('deadline')
            if process.exitcode != 0 or not output.is_file() or output.stat().st_size > MAX_RESULT:
                raise RpcError('Request worker did not produce a bounded result')
            envelope = json.loads(output.read_bytes())
            if not isinstance(envelope, dict):
                raise RpcError('Invalid request result')
            if set(envelope) == {'error'}:
                code = envelope['error']
                if code in ('deadline', 'rpc_budget', 'snapshot_expired'):
                    event = code
                    raise WorkLimit(code)
                if code == 'nft_not_minted':
                    raise UnknownNFT('NFT not minted')
                if code == 'invalid_activation':
                    from frontend_api.activation import ActivationInputError
                    raise ActivationInputError('Invalid activation request')
                if code == 'invalid_transaction':
                    raise TransactionInputError('Invalid transaction request')
                raise RpcError('Request worker unavailable')
            if set(envelope) != {'ok'} or not isinstance(envelope['ok'], dict):
                raise RpcError('Invalid request result')
            result = envelope['ok']
            expiry = result.get('expires_at')
            if 'expires_at' in result and type(expiry) is not int:
                raise RpcError('Invalid worker expiry')
            provenance = result.get('provenance', {})
            stamp = provenance.get('block_timestamp')
            if 'block_timestamp' in provenance:
                if type(stamp) is not int:
                    raise RpcError('Invalid worker timestamp')
                cutoff = stamp + self._max_age
                expiry = cutoff if expiry is None else min(expiry, cutoff)
            event = _release_status(started, wall_start, stamp, expiry)
            if event != 'ok':
                raise WorkLimit(event)
        except (WorkLimit, UnknownNFT, ActivationInputError, TransactionInputError):
            raise
        except Exception:
            raise RpcError('Request worker unavailable') from None
        finally:
            # Terminate stuck DNS/read/SQLite calls, then reap. No thread-pool
            # timeout that silently leaves the upstream work running.
            alive = False
            cleanup_failed = False
            try:
                if process is not None and process.pid is not None:
                    for stop in (process.terminate, process.kill):
                        if process.is_alive():
                            try:
                                stop()
                                process.join(1)
                            except (OSError, ValueError):
                                pass
                    alive = process.is_alive()
                    if alive:
                        self._unreaped = process
                        event = 'worker_cleanup_failed'
                        cleanup_failed = True
                    else:
                        process.close()
            except BaseException:
                # If cleanup cannot be established, refuse another worker.
                alive = True
                self._unreaped = process or True
                cleanup_failed = True
            # Reap the only child reader BEFORE waiting for the sender. The
            # sender exclusively closes its write handle; no concurrent parent
            # close can race descriptor reuse while it is blocked in send().
            try:
                if admission_receiver is not None:
                    admission_receiver.close()
                if admission_sender is not None:
                    if not sender_started:
                        admission_sender.close()
                    else:
                        sender_thread.join(1)
                        if sender_thread.is_alive() or not admission_sender.closed:
                            self._unreaped_admission = (sender_thread,admission_sender,send_outcome)
                            self._unreaped = self._unreaped or True
                            event = 'admission_cleanup_failed'
                            cleanup_failed = True
            except BaseException:
                self._unreaped_admission = (sender_thread,admission_sender,send_outcome)
                self._unreaped = self._unreaped or True
                cleanup_failed = True
            try:
                if directory is not None and not alive:
                    directory.cleanup()
                elif directory is not None:
                    # Retain cleanup state rather than racing a still-live worker;
                    # this client refuses ALL subsequent work and needs supervision.
                    self._unreaped_directory = directory
            except Exception:
                cleanup_failed = True
            finally:
                if cleanup_failed:
                    # Poison before releasing admission, including for direct
                    # WorkerClient callers outside the pool's exclusive lease.
                    self._unreaped = self._unreaped or True
                    event = 'worker_cleanup_failed'
                self._lock.release()
            if event == 'ok':
                event = _release_status(started, wall_start, stamp, expiry)
            _log_record({'event': 'api_request', 'outcome': event,
                         'elapsed_ms': int((time.monotonic()-started)*1000)})
            if cleanup_failed:
                raise RpcError('Request worker cleanup failed') from None
        # Even a delayed log flush must not release an expired success.
        if event == 'ok':
            event = _release_status(started, wall_start, stamp, expiry)
        if event != 'ok':
            raise WorkLimit(event)
        return result

    def protocol(self):
        return self._request('protocol')

    def mint_readiness(self):
        return self._request('mint_readiness')

    def nft(self, identifier):
        return self._request('nft', identifier)

    def nft_at(self, identifier, block_number, block_hash):
        return self._request('nft_at', [identifier, block_number, block_hash])

    def card_at(self, identifier, block_number, block_hash):
        return self._request('card_at', [identifier, block_number, block_hash])

    def wallet(self, owner):
        return self._request('wallet', owner)

    def wallet_page(self, owner, block_number, offset=0):
        return self._request('wallet_page', [owner, block_number, offset])

    def wallet_summary(self, owner, block_number, offset=0):
        return self._request('wallet_summary', [owner, block_number, offset])

    def collection(self, block_number, offset=0):
        return self._request('collection', [block_number, offset])

    def wallet_summary_all(self, owner, block_number):
        return self._request('wallet_summary_all', [owner, block_number])

    def wallet_earnings(self, owner, block_number, offset=0):
        return self._request('wallet_earnings', [owner, block_number, offset])

    def wallet_view(self, owner, block_number, offset=0, asset_offset=0):
        return self._request('wallet_view', [owner, block_number, offset, asset_offset])

    def wallet_aggregate(self, owner, block_number, asset_offset=0):
        return self._request('wallet_aggregate', [owner, block_number, asset_offset])

    def earnings(self, identifier=None):
        return self._request('earnings', identifier)

    def earnings_at(self, identifier, block_number, block_hash):
        return self._request('earnings_at', [identifier, block_number, block_hash])

    def prepare(self, payload):
        if self.activation_config is None and self.transaction_config is None:
            raise RpcError('Transaction preparation is disabled')
        return self._request('activation' if self.activation_config is not None else 'transactions', payload)

    def plan_claims(self, payload):
        if self.transaction_config is None:
            raise RpcError('Claim planning is disabled')
        return self._request('claim_plan', payload)


class WorkerPool:
    """No waiting queue or shared Projection/RPC/request budget across callers.

    Each lease owns one supervisor. Every request still creates a fresh child,
    checks freshness after completion and reaps it before returning the lease.
    Failed cleanup quarantines that slot until an operator restarts the service.
    """

    def __init__(self, config, activation_config=None, *, transaction_config=None, workers=4,
                 reuse_checkpoint_admission=False):
        if type(workers) is not int or not 1 <= workers <= 8:
            raise ValueError('workers must be between 1 and 8')
        if type(reuse_checkpoint_admission) is not bool or (
                reuse_checkpoint_admission and (activation_config is not None or transaction_config is not None)):
            raise ValueError('Checkpoint admission requires an explicit read-only listener')
        admission = None
        tables = None
        if reuse_checkpoint_admission:
            # Capture the caller's plain configuration once. Every pool client
            # and child is bound to this same snapshot, not later caller edits.
            config = json.loads(json.dumps(config))
            # Exactly one eager full semantic validation before serving. Only
            # closed immutable builtins leave this parent; never a Projection,
            # RPC, replay, clock or database connection. Each child is still new.
            prepared = Projection(config, _prepare_checkpoint_admission=True)
            admission = prepared.earnings_history.checkpoint.worker_admission()
            if getattr(prepared,'wallet_transport_batch',0)==1 and prepared.mint_integration_version==3:
                from frontend_api.read_batch import _static_inputs
                tables = _static_inputs(prepared,admission)
            del prepared
            # Projection/engine intentionally refer to each other. Do not retain
            # that otherwise unreachable large graph for each pool client.
            import gc
            gc.collect()
        self._available = queue.Queue(maxsize=workers)
        clients = []
        for _ in range(workers):
            client = WorkerClient(config, activation_config, transaction_config=transaction_config,
                **({'reuse_checkpoint_admission':True, '_pool_admission':admission}
                   if reuse_checkpoint_admission else {}))
            if tables is not None:
                client._static_inputs = tables
            self._available.put_nowait(client)
            clients.append(client)
            self.chain = client.chain
        # Available leases are only an index. Keep every bounded supervisor
        # strongly owned, including its uncertain child/sender/temp resources,
        # when failed cleanup permanently removes it from that index.
        self._clients = tuple(clients)

    def _dispatch(self, method, *args):
        try:
            client = self._available.get_nowait()
        except queue.Empty:
            raise ServiceBusy('Request capacity unavailable') from None
        try:
            return getattr(client, method)(*args)
        finally:
            if client._unreaped is None:
                self._available.put_nowait(client)
            else:
                _log_record({'event': 'api_worker_quarantined',
                             'operator_action': 'inspect_and_restart'})

    def protocol(self):
        return self._dispatch('protocol')

    def mint_readiness(self):
        return self._dispatch('mint_readiness')

    def nft(self, identifier):
        return self._dispatch('nft', identifier)

    def nft_at(self, identifier, block_number, block_hash):
        return self._dispatch('nft_at', identifier, block_number, block_hash)

    def card_at(self, identifier, block_number, block_hash):
        return self._dispatch('card_at', identifier, block_number, block_hash)

    def wallet(self, owner):
        return self._dispatch('wallet', owner)

    def wallet_page(self, owner, block_number, offset=0):
        return self._dispatch('wallet_page', owner, block_number, offset)

    def wallet_summary(self, owner, block_number, offset=0):
        return self._dispatch('wallet_summary', owner, block_number, offset)

    def collection(self, block_number, offset=0):
        return self._dispatch('collection', block_number, offset)

    def wallet_summary_all(self, owner, block_number):
        return self._dispatch('wallet_summary_all', owner, block_number)

    def wallet_earnings(self, owner, block_number, offset=0):
        return self._dispatch('wallet_earnings', owner, block_number, offset)

    def wallet_view(self, owner, block_number, offset=0, asset_offset=0):
        return self._dispatch('wallet_view', owner, block_number, offset, asset_offset)

    def wallet_aggregate(self, owner, block_number, asset_offset=0):
        return self._dispatch('wallet_aggregate', owner, block_number, asset_offset)

    def earnings(self, identifier=None):
        return self._dispatch('earnings', identifier)

    def earnings_at(self, identifier, block_number, block_hash):
        return self._dispatch('earnings_at', identifier, block_number, block_hash)

    def prepare(self, payload):
        return self._dispatch('prepare', payload)

    def plan_claims(self, payload):
        return self._dispatch('plan_claims', payload)
