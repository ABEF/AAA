"""Small public read controls using the actual grouped Entry transport.

No arbitrary URL, account, calldata, credentials, signing, state override or
send method. Each control has its own budget. This is NOT a PoPL preview.
"""
from collections import Counter
import json
import re
import time
from types import SimpleNamespace
import urllib.error
import urllib.request

import screen
from frontend_api.entry_rpc_batch import _Stage
from zzz_ops.abi import calldata, decode_words, keccak256
from zzz_ops.errors import RemoteRPCError, RpcError, WorkLimit
from zzz_ops.rpc import Rpc, _RejectRedirects
from zzz_ops.tick_math import decode_slot0
from zzz_ops.work_budget import BudgetedRPC, checkpoint, expire_at, request_scope


STATE = '0xf3334192d15450cdd385c8b70e03f9a6bd9e673b'
POOL = '0x501122bfd256e408a63bddad901cc19a2512d74b2006f0474a3cf480e94afe1b'
ABSTRACT = '0x' + '00'*18 + 'dead'
ALLOW = {'eth_chainId', 'eth_getBlockByNumber', 'eth_getBlockByHash', 'eth_getCode',
         'eth_call', 'debug_traceCall', 'eth_estimateGas', 'eth_gasPrice'}
require = screen.require


def quantity(value):
    require(type(value) is str and re.fullmatch('0x(?:0|[1-9a-f][0-9a-f]{0,15})', value), 'quantity')
    return int(value, 16)


def grouped(rpc, block):
    selector = screen.selector(block)
    # Check each reply including repetitions against the same independent pin.
    targets = [screen.ZZZ, screen.WRAPPED, STATE, '0x8366a39cc670b4001a1121b8f6a443a643e40951'] * 4
    slot = (STATE, calldata('getSlot0(bytes32)', POOL))
    liquidity = (STATE, calldata('getLiquidity(bytes32)', POOL))
    height = (screen.MODULES[0], calldata('arbBlockNumber()'))
    decimals = (screen.ZZZ, calldata('decimals()'))
    calls = [slot, liquidity, height, decimals]*4
    stage = _Stage(SimpleNamespace(chain=screen.CHAIN, rpc=rpc), selector, targets, calls)
    verified = {}
    for address in targets:
        raw = stage.call('eth_getCode', [address, selector])
        if address not in verified:
            require(keccak256(bytes.fromhex(raw[2:])).hex() == screen.PINS[address], 'code_pin')
            verified[address] = raw
        require(verified[address] == raw, 'repeated_code')
    values = {}
    for key in calls:
        answer = stage.call('eth_call', [dict(to=key[0], data=key[1]), selector])
        require(values.setdefault(key, answer) == answer, 'repeated_getter')
    stage.finish()
    require(values[height] == f'0x{block[0]:064x}' and values[decimals] == f'0x{18:064x}', 'height_or_decimals')
    for key in (slot, liquidity):
        require(rpc.call('eth_call', [dict(to=key[0], data=key[1]), selector]) == values[key], 'scalar_mismatch')
    _, tick, _, fee = decode_slot0(decode_words(values[slot]), expected_fee=10020)
    active = int(values[liquidity], 16)
    require(0 <= active < 2**128, 'liquidity')
    return dict(code_pins=len(verified), verified_height=block[0], slot_and_liquidity_match=True,
                tick=tick, lp_fee=fee, active_raw=str(active), market_qualified=False)


def positive_trace(rpc, selector, tx):
    # Same discarded approve(0) event witness as keeper.probe. Use the actual
    # pinned contribution token. The sender and spender are both the dead address.
    reply = rpc.call('debug_traceCall', [tx, selector,
                     dict(tracer='callTracer', timeout='5s', tracerConfig={'withLog': True})])
    require(type(reply) is dict and reply.get('type') == 'CALL'
            and reply.get('from') == ABSTRACT and reply.get('to') == screen.ZZZ
            and reply.get('input') == tx['data'] and reply.get('output') == f'0x{1:064x}'
            and quantity(reply.get('value')) == 0 and 0 < quantity(reply.get('gasUsed')) <= 500000
            and quantity(reply.get('gas')) <= 500000, 'trace_root')
    stack, logs, frames = [(reply, 0)], [], 0
    while stack:
        frame, depth = stack.pop()
        frames += 1
        require(frames <= 256 and depth <= 16 and type(frame) is dict and not frame.get('error')
                and not frame.get('revertReason') and type(frame.get('calls', [])) is list
                and type(frame.get('logs', [])) is list and len(stack)+len(frame.get('calls', [])) <= 256
                and len(logs)+len(frame.get('logs', [])) <= 256, 'trace_tree')
        logs.extend(frame.get('logs', []))
        stack.extend((child, depth+1) for child in frame.get('calls', []))
    topic = '0x'+keccak256(b'Approval(address,address,uint256)').hex()
    owner = '0x'+ABSTRACT[2:].zfill(64)
    require(len(logs) == 1 and logs[0].get('address') == screen.ZZZ
            and logs[0].get('topics') == [topic, owner, owner]
            and logs[0].get('data') == '0x'+'0'*64, 'trace_log')
    return dict(approval_event=True, frames=frames, gas_used=quantity(reply['gasUsed']))


def run(provider):
    require(provider in ('pinax', 'robinhood'), 'public_control_only')
    endpoint = screen.PROVIDERS[provider]
    client = Rpc([endpoint], screen.CHAIN, retries=1, timeout=5)
    client._opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), _RejectRedirects())
    rpc, send = BudgetedRPC(client), client._read_http
    start, last, anchor = time.monotonic(), None, None
    samples, checks, methods = [], {}, Counter()
    result = dict(provider=provider, started_unix=int(time.time()), network=screen.CHAIN,
                  samples=samples, checks=checks, controls_passed=False, provider_qualified=False,
                  full_preview_qualified=False, posted_transactions=0)
    phase = 'start'

    def transport(url, data):
        nonlocal last
        require(url == endpoint and len(samples) < 32 and len(data) <= 65536, 'wire_limit')
        request = json.loads(data)
        rows = request if type(request) is list else [request]
        method = rows[0]['method']
        require(method in ALLOW and 1 <= len(rows) <= 16 and all(r['method'] == method for r in rows), 'method')
        if last is not None:
            time.sleep(max(0, last+screen.MIN_INTERVAL-time.monotonic()))
        checkpoint()
        last = time.monotonic()
        post = dict(phase=phase, method=method, width=len(rows), at_ms=round((last-start)*1000, 3))
        samples.append(post)
        methods[method] += len(rows)
        try:
            raw = send(url, data)
            post['bytes'] = len(raw)
            return raw
        except urllib.error.HTTPError as error:
            post['http'] = error.code
            raise screen.Refused('http_refusal') from None
        finally:
            post['duration_ms'] = round((time.monotonic()-last)*1000, 3)

    client._read_http = transport

    def control(label, action):
        nonlocal phase
        phase = label
        before = time.monotonic()
        with request_scope():
            expire_at(start+120, time.monotonic)
            if anchor:
                expire_at(anchor[2]+120, time.time)
            value = action()
        checks[label] = dict(elapsed_ms=round((time.monotonic()-before)*1000, 3))
        return value

    def numbered(tag):
        h = screen.header(rpc.call('eth_getBlockByNumber', [tag, False]))
        require(tag == 'latest' or h[0] == int(tag, 16), 'height')
        return h

    try:
        genesis = control('genesis', lambda: numbered('0x0'))
        require(genesis[1] == screen.GENESIS, 'genesis')
        tip = control('head', lambda: numbered('latest'))
        anchor = control('anchor', lambda: numbered(hex(tip[0]-11)))
        require(anchor[2] <= tip[2] <= time.time() and time.time()-anchor[2] < 120, 'clock')
        result.update(anchor=anchor, head=tip)
        at = screen.selector(anchor)
        result['grouped'] = control('entry', lambda: grouped(rpc, anchor))
        for method in ('eth_call', 'eth_getCode'):
            control('missing_'+method, lambda: screen.check_missing(rpc, method))
        header = control('gas_header', lambda: rpc.call('eth_getBlockByHash', [anchor[1], False]))
        require(screen.header(header) == anchor and quantity(header['gasLimit']) >= 500000, 'gas_header')
        result['block_gas_limit'] = quantity(header['gasLimit'])
        tx = dict(to=screen.ZZZ, data=calldata('approve(address,uint256)', ABSTRACT, 0),
                  value='0x0', gas=hex(500000), **{'from': ABSTRACT})
        output = control('discarded', lambda: rpc.call('eth_call', [tx, at]))
        require(output == f'0x{1:064x}', 'discarded_output')
        result['estimate'] = control('estimate', lambda: quantity(rpc.call('eth_estimateGas', [tx, at])))
        require(21000 <= result['estimate'] <= 500000, 'estimate')
        result['suggested_price_wei'] = control('gas_price', lambda: quantity(rpc.call('eth_gasPrice', [])))
        require(result['suggested_price_wei'] > 0, 'gas_price')
        result['trace'] = control('event', lambda: positive_trace(rpc, at, tx))
        require(control('close', lambda: numbered(hex(anchor[0]))) == anchor, 'anchor_changed')
        final = control('final', lambda: numbered('latest'))
        require(final[0] >= tip[0] and anchor[2] <= final[2] <= time.time()
                and time.time()-anchor[2] < 120, 'final_head')
        result.update(final=final, controls_passed=True)
    except Exception as exc:
        result.update(stopped=phase, error=type(exc).__name__)
        if isinstance(exc, (WorkLimit, screen.Refused)):
            result['reason'] = str(exc)
        elif isinstance(exc, RpcError) and isinstance(exc.__cause__, RemoteRPCError):
            result.update(reason=exc.__cause__.reason, rpc_code=exc.__cause__.code)
    result.update(posts=len(samples), methods=dict(methods), elapsed_ms=round((time.monotonic()-start)*1000, 3))
    return result
