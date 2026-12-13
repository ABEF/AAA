"""Opt-in fixed-block V12 transport for reviewed, read-only checkpoint workers.

Only independent, bounded, single-word getters and runtime reads. Keep one
chain check per row before the data POST, on the same captured endpoint.
Neither a write transport, a public JSON-RPC endpoint nor a provider cache.
"""
import http.client
import json
import re
import time

from zzz_ops.abi import address, calldata
from zzz_ops.errors import RpcError, WorkLimit
from zzz_ops.rpc import Rpc, _chain_quantity, _finite_float, _reject_constant, _unique_object
from zzz_ops.work_budget import checkpoint, consume, timeout


MAX_ROWS = 16
DECIMALS = calldata('decimals()')
ASSETS = calldata('assets(uint256)', 0)[:10]
COHORT = tuple(calldata(name + '(address)', '0x' + '1'*40)[:10]
               for name in ('allocationCursor', 'eligibleCount', 'eligibleWeight'))
EFFECTIVE = calldata('effectiveEligibleCount(address)', '0x' + '1'*40)[:10]
PENDING = calldata('pending(address)', '0x' + '1'*40)[:10]
ELIGIBLE = calldata('eligibleFor(uint256,address)', 1, '0x' + '1'*40)[:10]
CLAIMABLE = calldata('claimable(uint256,address)', 1, '0x' + '1'*40)[:10]
WORD = re.compile('0x[0-9a-fA-F]{64}')
DATA = re.compile('0x[0-9a-f]{72}')


def prime_royalties(p, block, assets, *, card=None, health=None, earnings=None):
    """Prime only getter rows the corresponding ordinary decoder will check."""
    from frontend_api.canonical_cache import prime
    target = p.contracts['royalties'].address
    if card is not None:
        single = (COHORT[0], EFFECTIVE, COHORT[2])
    else:
        single = (PENDING,) if earnings is not None else COHORT
    prime(p, block, 'eth_call', [
        {'to': target, 'data': selector + asset[2:].rjust(64, '0')}
        for asset in assets for selector in single])
    if card is not None or earnings is not None:
        token = card if card is not None else earnings
        selected = []
        for asset in assets:
            args = f'{token:064x}' + asset[2:].rjust(64, '0')
            if card is not None:
                selected.append({'to': target, 'data': ELIGIBLE + args})
            if health is None or health[asset]:
                selected.append({'to': target, 'data': CLAIMABLE + args})
        prime(p, block, 'eth_call', selected)


def _capture(method, params):
    if (type(params) is not list or len(params) != 2 or type(params[1]) is not dict or
            set(params[1]) != {'blockHash', 'requireCanonical'} or params[1]['requireCanonical'] is not True):
        raise ValueError('Canonical wallet reads required')
    block = params[1].copy()
    if type(block['blockHash']) is not str or not re.fullmatch('0x[0-9a-f]{64}', block['blockHash']):
        raise ValueError('Invalid canonical block')
    item = params[0]
    if method == 'eth_getCode' and type(item) is str and item == address(item):
        return [item, block]
    if method != 'eth_call' or type(item) is not dict or set(item) != {'to', 'data'}:
        raise ValueError('Unexpected wallet read')
    tx = item.copy()
    data = tx['data']
    if (type(tx['to']) is not str or tx['to'] != address(tx['to']) or type(data) is not str or
            not (data == DECIMALS or DATA.fullmatch(data) and (
                data[:10] == ASSETS and int(data[10:], 16) < 65 or
                data[:10] in (*COHORT, EFFECTIVE, PENDING) and data[10:34] == '0'*24) or
                re.fullmatch('0x[0-9a-f]{136}', data) and data[:10] in (ELIGIBLE, CLAIMABLE)
                and int(data[10:74], 16) and data[74:98] == '0'*24)):
        raise ValueError('Unreviewed getter')
    return [tx, block]


def _exchange(rpc, url, rows, *, token_health=False):
    pending = {next(rpc._ids): (method, params) for method, params in rows}
    body = json.dumps([dict(jsonrpc='2.0', id=i, method=method, params=params)
                       for i, (method, params) in pending.items()], separators=(',', ':')).encode()
    consume('posts')
    try:
        raw = rpc._read_http(url, body)
    finally:
        if rpc.transport_attempt_complete is not None:
            rpc.transport_attempt_complete()
    checkpoint()
    # Sixteen maximum reviewed code bodies in hex plus bounded envelopes.
    if type(raw) is not bytes or len(raw) > 1024 * 1024:
        raise RpcError('Wallet RPC group exceeds bounds')
    try:
        replies = json.loads(raw, object_pairs_hook=_unique_object, parse_constant=_reject_constant,
                             parse_float=_finite_float)
    except (ValueError, RecursionError):
        raise RpcError('Malformed wallet RPC group') from None
    if type(replies) is not list or len(replies) != len(pending):
        raise RpcError('Incomplete wallet RPC group')
    values = {}
    for row in replies:
        checkpoint()
        if (type(row) is not dict or type(row.get('id')) is not int or row['id'] not in pending or
                row['id'] in values or row.get('jsonrpc') != '2.0' or
                set(row) not in ({'jsonrpc','id','result'}, {'jsonrpc','id','error'})):
            raise RpcError('Inconsistent wallet RPC envelope')
        i = row['id']
        method = pending[i][0]
        if 'error' in row:
            error = row['error']
            if (method == 'eth_chainId' or type(error) is not dict or type(error.get('code')) is not int or
                    type(error.get('message')) is not str or set(error)-{'code','message','data'}):
                raise RpcError('Invalid wallet RPC response or chain failure')
            # Remember the failure. No implicit zero or retry at another head.
            values[i] = None
            continue
        value = row['result']
        if token_health and method in ('eth_call', 'eth_getCode') and type(value) is str and (
                method == 'eth_getCode' and value == '0x' or
                method == 'eth_call' and pending[i][1][0]['data'] == DECIMALS and
                not WORD.fullmatch(value) and len(value) % 2 == 0 and re.fullmatch(r'0x[0-9a-fA-F]*', value)):
            # Missing code/ABI from one currency is not an envelope failure.
            values[i] = None
            continue
        if method == 'eth_chainId':
            if _chain_quantity(value) != rpc.chain_id:
                raise RpcError('Wallet RPC chain mismatch')
        elif (type(value) is not str or
                (method == 'eth_call' and not WORD.fullmatch(value)) or
                (method == 'eth_getCode' and (not 4 <= len(value) <= 49154 or len(value) % 2 or
                                             not re.fullmatch(r'0x[0-9a-fA-F]+', value)))):
            raise RpcError('Malformed wallet RPC result')
        values[i] = value
    checkpoint()
    return tuple(values[i] for i in pending)


def read(rpc, requests, *, token_health=False):
    if (type(rpc) is not Rpc or type(token_health) is not bool or
            type(requests) is not list or not 1 <= len(requests) <= MAX_ROWS or
            checkpoint() is None):
        raise ValueError('Expected bounded wallet RPC transport')
    rows = []
    for row in requests:
        if type(row) is not tuple or len(row) != 2 or type(row[0]) is not str:
            raise ValueError('Invalid wallet RPC row')
        method, params = row
        captured = _capture(method, params)
        if rows and captured[1] != rows[0][1][1]:
            raise ValueError('Mixed wallet RPC blocks')
        rows.append((method, captured))
    for _ in rows:
        consume('calls')
    attempts = max(rpc.retries, len(rpc.urls))
    for attempt in range(attempts):
        url = rpc.active_url
        try:
            _exchange(rpc, url, [('eth_chainId', [])] * len(rows))
            return _exchange(rpc, url, rows, token_health=token_health)
        except WorkLimit:
            raise
        except (OSError, http.client.HTTPException):
            # Retry a transport interruption only, with all checks repeated.
            rpc.active = (rpc.active + 1) % len(rpc.urls)
            if attempt + 1 < attempts:
                time.sleep(timeout(min(.2 * 2**attempt, 1.5)))
                checkpoint()
    raise RpcError('Wallet RPC transport unavailable') from None
