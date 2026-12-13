"""Opt-in reuse of identical canonical reads within one bounded request.

Raw successful eth_call/eth_getCode responses and explicitly prefetched static
getter failures are memoized. Callers still
decode and authenticate each response, and all head/chain/header/final checks
remain live. The proxy sits outside an existing BudgetedRPC: a miss retains its
ordinary call/POST charges, while a hit checks the same request's deadline and
snapshot expiry without starting another RPC. No result survives scope exit.
"""
from __future__ import annotations

from contextlib import contextmanager
from contextvars import ContextVar
from copy import deepcopy
import json
import re

from zzz_ops.work_budget import BudgetedRPC, checkpoint
from zzz_ops.errors import RpcError, WorkLimit
from zzz_ops.abi import keccak256


_current = ContextVar('popl_canonical_read_cache', default=None)
_HASH = re.compile(r'0x[0-9a-fA-F]{64}')
MAX_ENTRY_BYTES = 64 * 1024
# Include encoded keys and raw JSON results. A current graph's legitimate
# runtime hex can exceed 1MiB; this finite cache allowance is not provider or
# maximum-workload qualification and changes no RPC/POST/body/work budget.
MAX_RETAINED_BYTES = 8 * 1024 * 1024
_RUNTIME_DIGEST_DOMAIN = 'popl_runtime_keccak256_v1'


def require_independent_scope():
    """Offline group jobs must not reset or discard an enclosing read cache."""
    state = _current.get()
    if state is not None and state.active:
        raise RuntimeError('Offline account groups require an independent canonical scope')


def _conflict():
    # An integrity contradiction must never become an isolated financial
    # availability error. Import at use time to avoid the Projection cycle.
    from frontend_api.service import ProjectionError
    raise ProjectionError('Conflicting read-only batch replies')


class _State:
    def __init__(self):
        self.replies = {}
        # A reviewed static batch may include a reverted getter. Remember that
        # outcome for this request so normal consumers cannot retry around it.
        self.failures = set()
        # Retain transports as well as their IDs; object IDs cannot be reused
        # for another transport during this scope, including nested scopes.
        self.transports = {}
        self.retained_bytes = 0
        self.active = True
        self.account_group_active = False


def _json_size(value, maximum):
    """Screen retention before copying raw results; uncacheable is not failure."""
    if maximum < 0:
        return None
    # Small scalar replies and exact wire keys dominate the account loops.
    # Count the actual ASCII JSON, including escapes, delimiters and quotes.
    # Keep streaming for large or unusual values, including all subclasses.
    if type(value) is str and len(value) <= 1024:
        size = len(json.dumps(value))
        return size if size <= maximum else None
    if (type(value) is tuple and len(value) == 3 and type(value[0]) is int and
            0 <= value[0] < 1 << 64 and type(value[1]) is str and len(value[1]) <= 32 and
            type(value[2]) is str and len(value[2]) <= 1024):
        size = len(json.dumps(value, separators=(',', ':')))
        return size if size <= maximum else None
    size = 0
    try:
        for chunk in json.JSONEncoder(sort_keys=True, separators=(',', ':'),
                                      ensure_ascii=True, allow_nan=False).iterencode(value):
            size += len(chunk)  # ensure_ascii makes this exact UTF-8 byte size.
            if size > maximum:
                return None
    except (TypeError, ValueError, RecursionError):
        return None
    return size


def _key(transport, method, params):
    if method not in ('eth_call', 'eth_getCode') or type(params) is not list or len(params) != 2:
        return None
    block = params[1]
    if (type(block) is not dict or set(block) != {'blockHash', 'requireCanonical'} or
            block['requireCanonical'] is not True or type(block['blockHash']) is not str or
            _HASH.fullmatch(block['blockHash']) is None):
        return None
    try:
        # Preserve the complete wire input, including sender/gas/value and any
        # other transaction field. Sorting only object keys is JSON-equivalent.
        encoded = json.dumps(params, sort_keys=True, separators=(',', ':'), allow_nan=False)
    except (TypeError, ValueError, RecursionError):
        return None
    return id(transport), method, encoded


def _flat_capture(method, params):
    """Capture ordinary wire containers once; unusual inputs keep the old path.

    Only exact built-in scalar values qualify. Neither a caller-owned nested
    container nor a custom object's encoding/copy behavior enters this path.
    _key still validates and serializes every complete captured wire input.
    """
    if (method not in ('eth_call', 'eth_getCode') or type(params) is not list or
            len(params) != 2):
        return None
    first, original_block = params
    if type(original_block) is not dict or len(original_block) > 2:
        return None
    block = original_block.copy()
    if method == 'eth_getCode' and type(first) is str:
        captured = [first, block]
    elif method == 'eth_call' and type(first) is dict and len(first) <= 16:
        captured = [first.copy(), block]
    else:
        return None
    # Validate the copies, not a caller-owned map that can change between
    # validation and copying. Unusual captures still use the original path.
    if (len(block) > 2 or type(captured[0]) is dict and len(captured[0]) > 16 or
            any(type(k) is not str or type(v) not in (str, int, bool, type(None))
                for part in captured if type(part) is dict for k, v in part.items())):
        return None
    return captured


class _CanonicalRPC:
    def __init__(self, rpc):
        self.inner = rpc

    def call(self, method, params=None):
        state = _current.get()
        if state is None or not state.active:
            return self.inner.call(method, params)
        checkpoint()
        captured = _flat_capture(method, params)
        if captured is None:
            key = _key(self.inner, method, params)
            if key is None or _json_size(key, MAX_ENTRY_BYTES) is None:
                return self.inner.call(method, params)
            # Unusual wire values retain the original validation/copy order.
            captured = deepcopy(params)
        # Both lookup and miss use this same captured input. The ordinary flat
        # case avoids serializing and measuring an uncaptured duplicate first.
        key = _key(self.inner, method, captured)
        if key is None:
            return self.inner.call(method, captured)
        # A hit was charged against both bounds at insertion. Its complete
        # canonical identity and the transport object are retained until release.
        if key in state.failures:
            raise RpcError('Read-only batch getter failed')
        if key in state.replies:
            result = deepcopy(state.replies[key])
            checkpoint()
            return result
        key_bytes = _json_size(key, MAX_ENTRY_BYTES)
        if key_bytes is None:
            return self.inner.call(method, captured)
        # Both key and transport input describe the captured request, even if a
        # transport or caller later mutates its original parameter containers.
        result = self.inner.call(method, captured)
        checkpoint()
        result_bytes = _json_size(result, min(MAX_ENTRY_BYTES - key_bytes,
            MAX_RETAINED_BYTES - state.retained_bytes - key_bytes))
        checkpoint()
        if result_bytes is None:
            return result
        saved = deepcopy(result)
        returned = deepcopy(saved)
        checkpoint()
        state.transports[id(self.inner)] = self.inner
        state.replies[key] = saved
        state.retained_bytes += key_bytes + result_bytes
        return returned

    def eth_call(self, to, data, sender=None, block='latest'):
        tx = {'to': to, 'data': data}
        if sender:
            tx['from'] = sender
        return self.call('eth_call', [tx, block])

    def __getattr__(self, name):
        return getattr(self.inner, name)


def grouped(projection):
    """Only private, original V12 workers inside a canonical read operation."""
    state = _current.get()
    return (getattr(projection, '_rpc_groups', False) and state is not None and
            state.active and isinstance(projection.rpc, _CanonicalRPC))


def prime(projection, block, method, items, *, token_health=False, proof_stage=None, proof_context=None):
    """Add exact same-block replies in bounded groups, before normal decoding."""
    if not grouped(projection) or type(items) is not list or len(items) > 195:
        raise ValueError('Wallet RPC groups require private admission')
    widths = {}
    if proof_stage is not None:
        from frontend_api.wallet_rpc_batch import deployment_calls, _send
        if items or token_health or method != 'eth_call' or type(block) is not dict:
            raise ValueError('Deployment proofs require a closed plan')
        block = block.copy()
        if (set(block) != {'blockHash','requireCanonical'} or block['requireCanonical'] is not True
                or type(block['blockHash']) is not str or _HASH.fullmatch(block['blockHash']) is None):
            raise ValueError('Expected canonical deployment block')
        if proof_stage in ('identity', 'sealed'):
            items = deployment_calls(projection, proof_stage)
        else:
            from frontend_api.wallet_rpc_batch import financial_calls
            items = financial_calls(projection, proof_stage, proof_context, widths=widths, block=block)
    from frontend_api.wallet_rpc_batch import MAX_ROWS, read
    rpc = batch_rpc(projection)
    state = _current.get()
    pending = {}
    for item in items:
        checkpoint()
        params = _flat_capture(method, [item, block])
        key = _key(rpc, method, params)
        if key is None:
            raise ValueError('Invalid wallet RPC identity')
        if key not in state.replies and key not in state.failures:
            pending[key] = (method, params)
    def legs():
        if proof_stage == 'physical' and getattr(projection, 'wallet_transport_batch', 0) == 1:
            prime(projection, block, 'eth_call', [], proof_stage='legs', proof_context=proof_context)
    if not pending:
        return legs()
    rows = list(pending.values())
    values = []
    try:
        if proof_stage == 'sealed' and getattr(projection, 'wallet_binding_batch', 0):
            # All runtime pins and the identity/seal stage have already passed.
            # The exact complete plan must succeed before publishing one row.
            from frontend_api.binding_batch import read as bindings
            values = bindings(projection, block, rows, rpc.inner)
        else:
            session = getattr(rpc.inner, '_wallet_session', None)
            width = 2*MAX_ROWS if not widths and session is not None and session.parallel else MAX_ROWS
            for offset in range(0, len(rows), width):
                if width > MAX_ROWS and offset + MAX_ROWS < len(rows):
                    values.extend(session.pair(rows[offset:offset+MAX_ROWS],
                                               rows[offset+MAX_ROWS:offset+width],
                                               proof_stage is not None, token_health))
                    continue
                subset = rows[offset:offset+MAX_ROWS]
                if widths:
                    # Preserve the closed getter's exact ABI width even after
                    # removing already cached or unavailable individual rows.
                    lengths = tuple(widths.get((tx['to'],tx['data']),32) for _, (tx, _) in subset)
                    values.extend(_send(rpc.inner, subset, lengths=lengths))
                elif proof_stage is not None:
                    values.extend(_send(rpc.inner, subset))
                else:
                    values.extend(read(rpc.inner, subset, token_health=token_health))
    except WorkLimit:
        raise
    except RpcError:
        # A bad envelope or wrong chain can never be treated as an isolated
        # unavailable asset, even in ownership-only partial-result paths.
        from frontend_api.service import ProjectionError
        raise ProjectionError('Cannot authenticate grouped wallet reads') from None
    size = 0
    for key, result in zip(pending, values, strict=True):
        checkpoint()
        k = _json_size(key, MAX_ENTRY_BYTES)
        v = _json_size(result, MAX_ENTRY_BYTES)
        if k is None or v is None or k+v > MAX_ENTRY_BYTES:
            raise WorkLimit('rpc_budget')
        size += k+v
        if state.retained_bytes+size > MAX_RETAINED_BYTES:
            raise WorkLimit('rpc_budget')
    # No partial group, zero substitution, or scalar retry of a failed row.
    state.transports[id(rpc)] = rpc
    for key, result in zip(pending, values, strict=True):
        if result is None:
            state.failures.add(key)
        else:
            state.replies[key] = result
    state.retained_bytes += size
    legs()


def runtime_digest(projection, block, target, raw):
    """Hash actual code; reuse only after its exact canonical read is retained.

    The content-keyed metadata is request-local and carries no expected pin.
    Every caller still compares this digest to its own reviewed runtime pin.
    Metadata shares the existing entry/total byte limits and scope cleanup.
    """
    checkpoint()
    if type(raw) is not str or re.fullmatch(r'0x(?:[0-9a-fA-F]{2})+', raw) is None:
        _conflict()

    def calculate():
        catalogue = getattr(projection, 'runtime_catalogue', None)
        if catalogue is not None:
            from frontend_api.runtime_catalogue import digest
            try:
                if getattr(projection, 'wallet_read_batch', 0) != 1 or getattr(projection, 'accounting_version', 0) != 7:
                    raise ValueError('Exact runtime catalogue requires its reviewed read profile')
                state = _current.get()
                return digest(catalogue, target, raw, state=state if state is not None and state.active else None)
            except (OSError, ValueError):
                from frontend_api.service import ProjectionError
                raise ProjectionError('Reviewed exact runtime catalogue is unavailable or differs') from None
        value = '0x'+keccak256(bytes.fromhex(raw[2:])).hex()
        checkpoint()
        return value

    state, rpc = _current.get(), projection.rpc
    if state is None or not state.active or not isinstance(rpc, _CanonicalRPC):
        return calculate()
    key = _key(rpc.inner, 'eth_getCode', [target, deepcopy(block)])
    if key is None:
        return calculate()
    if key in state.failures:
        _conflict()
    if key not in state.replies:
        return calculate()
    if state.replies[key] != raw:
        _conflict()
    if getattr(projection, 'runtime_catalogue', None) is not None:
        # A catalogue is keyed by its reviewed address as well as exact bytes.
        # Never let same-byte digest reuse bypass a missing target row.
        return calculate()
    if getattr(projection, 'wallet_read_batch', 0) != 1:
        return calculate()
    # RPC keys start with a transport ID (an integer). This separate string
    # domain cannot alias a provider reply, and shares identical actual code
    # across roles only after each role's own canonical read matched above.
    memo = (_RUNTIME_DIGEST_DOMAIN, raw)
    if memo in state.replies:
        value = state.replies[memo]
        if type(value) is not str or _HASH.fullmatch(value) is None:
            _conflict()
        checkpoint()
        return value
    value = calculate()
    key_bytes = _json_size(memo, MAX_ENTRY_BYTES)
    result_bytes = _json_size(value, MAX_ENTRY_BYTES)
    if (key_bytes is None or result_bytes is None or
            key_bytes+result_bytes > MAX_ENTRY_BYTES or
            state.retained_bytes+key_bytes+result_bytes > MAX_RETAINED_BYTES):
        return value
    state.replies[memo] = value
    state.retained_bytes += key_bytes+result_bytes
    checkpoint()
    return value


def prefetch(projection, block, entries):
    """Seed exact raw getter replies from the fixed reviewed static reader.

    This internal seam is not an HTTP input or an alternative trust source.
    The reader must authenticate its fixed constructor output before calling
    here. Existing target/ABI decoding remains in the ordinary Projection calls.
    A None reply means that exact getter reverted, never an uncached retry.
    All entries commit atomically within the unchanged retention bounds.
    """
    checkpoint()
    state = _current.get()
    rpc = projection.rpc
    if state is None or not state.active or not isinstance(rpc, _CanonicalRPC):
        raise RuntimeError('Read-only prefetch requires an active canonical scope')
    if not isinstance(entries, (tuple, list)) or not 1 <= len(entries) <= 256:
        raise ValueError('Invalid read-only prefetch entries')
    pending = {}
    size = 0
    for row in entries:
        checkpoint()
        if not isinstance(row, tuple) or len(row) != 3:
            raise ValueError('Invalid read-only prefetch row')
        target, data, result = row
        if (type(target) is not str or re.fullmatch(r'0x[0-9a-f]{40}', target) is None or
                target == '0x'+'0'*40 or type(data) is not str or
                re.fullmatch(r'0x[0-9a-f]{8}(?:[0-9a-f]{64}){1,2}', data) is None or
                result is not None and (type(result) is not str or
                    re.fullmatch(r'0x(?:[0-9a-f]{64}){1,2}', result) is None)):
            raise ValueError('Invalid read-only prefetch value')
        key = _key(rpc.inner, 'eth_call', [{'to': target, 'data': data}, deepcopy(block)])
        key_bytes = None if key is None else _json_size(key, MAX_ENTRY_BYTES)
        result_bytes = _json_size(result, MAX_ENTRY_BYTES)
        if key_bytes is None or result_bytes is None or key_bytes+result_bytes > MAX_ENTRY_BYTES:
            raise ValueError('Invalid read-only prefetch identity')
        if key in pending:
            if pending[key] != result:
                _conflict()
            continue
        if key in state.failures:
            if result is not None:
                _conflict()
            continue
        if key in state.replies:
            if state.replies[key] != result:
                _conflict()
            continue
        pending[key] = result
        size += key_bytes+result_bytes
        if state.retained_bytes+size > MAX_RETAINED_BYTES:
            raise WorkLimit('rpc_budget')
    checkpoint()
    for key, result in pending.items():
        if result is None:
            state.failures.add(key)
        else:
            state.replies[key] = result
    state.transports[id(rpc.inner)] = rpc.inner
    state.retained_bytes += size
    checkpoint()


def batch_rpc(projection):
    """Return the existing budgeted transport for the fixed static reader.

    Its constructor response is not retained a second time beside the decoded
    getter replies. This does not open a budget or bypass transport accounting.
    """
    checkpoint()
    state = _current.get()
    rpc = projection.rpc
    if state is None or not state.active or not isinstance(rpc, _CanonicalRPC):
        raise RuntimeError('Read-only batching requires an active canonical scope')
    if not isinstance(rpc.inner, BudgetedRPC):
        raise TypeError('Read-only batching requires an existing budgeted RPC')
    return rpc.inner


def cached(projection, block, target, data):
    """Inspect one exact same-request getter, including its remembered failure."""
    transport = batch_rpc(projection)
    state = _current.get()
    key = _key(transport, 'eth_call', [{'to': target, 'data': data}, deepcopy(block)])
    if key is None:
        raise ValueError('Invalid read-only cache lookup identity')
    if key in state.failures:
        return True, None
    if key in state.replies:
        result = deepcopy(state.replies[key])
        checkpoint()
        return True, result
    return False, None


@contextmanager
def completed_account_group(projection):
    """Release a finished account group's raw captures within the same request.

    Callers must consume and authenticate every account proof before leaving.
    Preexisting global/code captures and transport identities remain retained.
    The outer cache, RPC counters and deadline are never reset. In particular,
    a failed prefetched getter stays a failure throughout its account group.
    """
    if checkpoint() is None:
        raise RuntimeError('Canonical account groups require an active request budget')
    batch_rpc(projection)  # Requires the existing budgeted canonical scope.
    state = _current.get()
    if state.account_group_active:
        raise RuntimeError('Canonical account groups cannot be nested')
    replies, failures = set(state.replies), set(state.failures)
    original_bytes = state.retained_bytes
    state.account_group_active = True
    try:
        yield
        checkpoint()
    finally:
        # No deadline check during cleanup: retain the original refusal/expiry.
        released = 0
        for key in set(state.replies) - replies:
            value = state.replies.pop(key)
            released += _json_size(key, MAX_ENTRY_BYTES) + _json_size(value, MAX_ENTRY_BYTES)
        for key in state.failures - failures:
            # Prefetch charges the encoded null even though it stores only a
            # failure marker; release the same exact number of retained bytes.
            released += _json_size(key, MAX_ENTRY_BYTES) + 4
        state.failures.intersection_update(failures)
        state.retained_bytes -= released
        state.account_group_active = False
        if state.retained_bytes != original_bytes:
            raise RuntimeError('Canonical account-group retention accounting differs')


def _projections(projections):
    pending = [projections] if hasattr(projections, 'rpc') else list(projections)
    seen = set()
    result = []
    while pending:
        projection = pending.pop()
        if id(projection) in seen:
            continue
        seen.add(id(projection))
        rpc = projection.rpc
        if not isinstance(rpc, (BudgetedRPC, _CanonicalRPC)):
            raise TypeError('Canonical reuse requires an existing budgeted RPC')
        result.append(projection)
        lineage = getattr(projection, 'lineage', None)
        if lineage is not None:
            pending.extend(entry.projection for entry in lineage.entries)
    return result


@contextmanager
def scope(projections):
    """Temporarily wrap projections and their configured lineage peers.

    Accept one Projection or an iterable of projections. Enter inside the
    existing request_scope/bounded_request; this helper never opens a budget.
    Nested scopes share raw replies and the existing budget. Projection/RPC
    construction precedes this scope, as in the isolated API worker. Original
    RPC objects are restored on success, refusal, expiry or any other failure.
    """
    if checkpoint() is None:
        raise RuntimeError('Canonical reuse requires an active request budget')
    selected = _projections(projections)
    state = _current.get()
    token = None
    if state is None or not state.active:
        state = _State()
        token = _current.set(state)
    restored = []
    proxies = {}
    try:
        for projection in selected:
            original = projection.rpc
            if isinstance(original, _CanonicalRPC):
                continue
            proxy = proxies.get(id(original))
            if proxy is None:
                proxy = proxies[id(original)] = _CanonicalRPC(original)
            projection.rpc = proxy
            restored.append((projection, original, proxy))
        checkpoint()
        yield
        checkpoint()
    finally:
        for projection, original, proxy in reversed(restored):
            # Do not overwrite an explicit intervening owner change.
            if projection.rpc is proxy:
                projection.rpc = original
        if token is not None:
            state.active = False
            state.replies.clear()
            state.failures.clear()
            state.transports.clear()
            state.retained_bytes = 0
            _current.reset(token)
