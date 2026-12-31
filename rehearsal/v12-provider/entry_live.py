"""Bounded read-only Entry transport samples. No PoPL transaction or deployment."""
from collections import Counter
import json
import threading
import time
from types import SimpleNamespace

import screen
from entry_screen import ABSTRACT, STATE, POOL, positive_trace, quantity
from frontend_api.entry_rpc_batch import _Stage
from frontend_api.transaction_gas import observe, wei_quantity
from frontend_api.wallet_http import WalletHTTP
from zzz_ops.abi import calldata, decode_words, keccak256
from zzz_ops.rpc import Rpc
from zzz_ops.tick_math import decode_slot0
from zzz_ops.work_budget import BudgetedRPC, checkpoint, expire_at, request_scope

require = screen.require
LIMIT = 32_000_000
# Expected POST order and widths, excluding the mandatory matching preflights.
PLAN = {
    'bindings': (('eth_getBlockByNumber',1), ('eth_blockNumber',1), ('eth_getBlockByNumber',1),
                 ('eth_call',1), ('eth_call',1), ('eth_call',1),
                 ('eth_getBlockByNumber',1), ('eth_getBlockByNumber',1)),
    'market': (('eth_getBlockByNumber',1), ('eth_blockNumber',1), ('eth_getBlockByNumber',1),
               ('eth_getCode',16), ('eth_call',16), ('eth_getCode',1), ('eth_call',1),
               ('eth_getBlockByNumber',1)),
    'execution': (('eth_getBlockByHash',1), ('debug_traceCall',1), ('debug_traceCall',1),
                  ('eth_estimateGas',1), ('eth_gasPrice',1), ('eth_getBalance',1),
                  ('eth_getBlockByNumber',1), ('eth_getBlockByNumber',1)),
}


def market(rpc, result):
    def header(tag):
        row = screen.header(rpc.call('eth_getBlockByNumber', [tag, False]))
        require(row[0] == int(tag, 16), 'height')
        return row

    require(header('0x0')[1] == screen.GENESIS, 'genesis')
    head = quantity(rpc.call('eth_blockNumber'))
    require(head > 11, 'depth')
    anchor = header(hex(head-11))
    require(anchor[2] <= time.time(), 'future')
    expire_at(anchor[2]+120, time.time)
    result.update(anchor=anchor, head=head)
    at = screen.selector(anchor)
    slot = (STATE, calldata('getSlot0(bytes32)', POOL))
    liquidity = (STATE, calldata('getLiquidity(bytes32)', POOL))
    height = (screen.MODULES[0], calldata('arbBlockNumber()'))
    decimals = (screen.ZZZ, calldata('decimals()'))
    balance = (screen.ZZZ, calldata('balanceOf(address)', ABSTRACT))
    calls = [slot, liquidity, height, decimals, balance] * 3 + [slot]
    targets = list(screen.PINS)*2 + [STATE, screen.ZZZ]
    require(len(targets) == len(calls) == 16, 'batch')
    stage = _Stage(SimpleNamespace(chain=screen.CHAIN, rpc=rpc), at, targets, calls)
    verified, values = {}, {}
    for address in targets:
        raw = stage.call('eth_getCode', [address, at])
        if address not in verified:
            require(keccak256(bytes.fromhex(raw[2:])).hex() == screen.PINS[address], 'pin')
            verified[address] = raw
        require(raw == verified[address], 'repeat_code')
    for key in calls:
        answer = stage.call('eth_call', [dict(to=key[0], data=key[1]), at])
        require(values.setdefault(key, answer) == answer, 'repeat_call')
    stage.finish()
    require(values[height] == f'0x{anchor[0]:064x}' and values[decimals] == f'0x{18:064x}', 'chain')
    _, tick, _, fee = decode_slot0(decode_words(values[slot]), expected_fee=10020)
    require(0 <= int(values[liquidity],16) < 2**128, 'liquidity')
    require(rpc.call('eth_getCode', [screen.ZZZ, at]) == verified[screen.ZZZ], 'code_compare')
    require(rpc.call('eth_call', [dict(to=STATE, data=slot[1]), at]) == values[slot], 'slot_compare')
    require(header(hex(anchor[0])) == anchor, 'market_anchor')
    result['market'] = dict(code_pins=len(verified), slot_match=True, tick=tick, lp_fee=fee,
                            token_balance_read=True, active_liquidity=int(values[liquidity],16)>0)
    return anchor, values[slot]


def execution(rpc, result, anchor, slot):
    expire_at(anchor[2]+120, time.time)
    at = screen.selector(anchor)
    header = dict(zip(('number','hash','timestamp'), anchor, strict=True))
    gas = observe(SimpleNamespace(rpc=rpc), header, LIMIT)
    require(gas.effective == LIMIT, 'header_cap')
    # A pool getter at the candidate gas ceiling and a separate, discarded
    # zero-approval event. Neither witnesses contribution execution.
    view = {'from':ABSTRACT, 'to':STATE, 'data':calldata('getSlot0(bytes32)', POOL),
            'gas':hex(gas.effective), 'value':'0x0'}
    trace = rpc.call('debug_traceCall', [view, at, dict(tracer='callTracer', timeout='5s',
                                                       tracerConfig={'withLog':True})])
    require(type(trace) is dict and trace.get('type') == 'CALL' and trace.get('to') == STATE
            and trace.get('from') == ABSTRACT and trace.get('input') == view['data']
            and not trace.get('error') and not trace.get('revertReason') and trace.get('output') == slot
            and quantity(trace.get('value')) == 0 and 0 < quantity(trace['gasUsed']) <= quantity(trace['gas']) <= LIMIT,
            'slot_trace')
    token = {'from':ABSTRACT, 'to':screen.ZZZ, 'data':calldata('approve(address,uint256)', ABSTRACT, 0),
             'value':'0x0', 'gas':hex(500000)}
    event = positive_trace(rpc, at, token)
    estimate = quantity(rpc.call('eth_estimateGas', [view, at]))
    price = quantity(rpc.call('eth_gasPrice', []))
    require(21000 <= estimate and (estimate*120+99)//100 <= LIMIT and price>0, 'gas')
    wei_quantity(rpc.call('eth_getBalance',[ABSTRACT, at]))
    close = screen.header(rpc.call('eth_getBlockByNumber',[hex(anchor[0]),False]))
    final = screen.header(rpc.call('eth_getBlockByNumber',['latest',False]))
    require(close == anchor and final[0] >= result['head'] and anchor[2] <= final[2] <= time.time(), 'final_anchor')
    result.update(final=final, execution=dict(header_gas_limit=gas.block_limit, slot_trace_matches=True,
                  slot_estimate=estimate, control_event=event, gas_price_wei=price, native_balance_read=True))


def run(*, bindings=False):
    url = screen.PROVIDERS['pinax']
    samples, budgets = [], {}
    result = dict(provider='pinax', chain=screen.CHAIN, samples=samples, stages=budgets,
                  controls_passed=False, full_preview_qualified=False, provider_qualified=False,
                  posted_transactions=0)
    begin, last = time.monotonic(), None

    def pace():
        if last is not None:
            wait = last + screen.MIN_INTERVAL - time.monotonic()
            if wait > 0:
                time.sleep(wait)
        checkpoint()

    def control(name, fn, *args):
        nonlocal last
        result['stage'] = name
        plan = [(m,n) for method,n in PLAN[name] for m in ('eth_chainId',method)]
        offset = len(samples)
        # The inter-stage pause does not consume any part of either request.
        pace()
        started = time.monotonic()
        with request_scope() as budget:
            expire_at(begin+120, time.monotonic)
            client = Rpc([url],screen.CHAIN,retries=1,timeout=5)
            session = WalletHTTP(client,require_chain_on_open=True)

            def send(target, data):
                nonlocal last
                pos = len(samples)-offset
                require(target == url and len(samples)<(16 if bindings else 32) and pos<len(plan) and len(data)<=65536, 'wire_limit')
                body = json.loads(data)
                rows = body if type(body) is list else [body]
                method, width = plan[pos]
                require(len(rows) == width and all(r['method'] == method for r in rows), 'unexpected_method')
                pace()
                owner = threading.current_thread()
                before = session._lanes.get(owner,(None,None))[1]
                last = time.monotonic()
                post = dict(stage=name, method=method, width=width, at_ms=round((last-begin)*1000,3))
                samples.append(post)
                try:
                    raw = session.read(target,data)
                    after = session._lanes[owner][1]
                    post.update(reused=before is not None and before is after, bytes=len(raw))
                    require(after is not None and post['reused']==(pos>0), 'connection')
                    return raw
                finally:
                    post['duration_ms'] = round((time.monotonic()-last)*1000,3)

            client._read_http = send
            try:
                value = fn(BudgetedRPC(client),result,*args)
            finally:
                session.close()
                del client._read_http
            checkpoint()
            require(len(samples)-offset == len(plan) == 16 and budget.posts == 2048-16
                    and budget.calls == 1024-sum(width for _,width in PLAN[name])-(298 if name=='bindings' else 0), 'accounting')
        elapsed = time.monotonic()-started
        require(elapsed<25, 'deadline')
        budgets[name] = dict(elapsed_ms=round(elapsed*1000,3), opens=1, reused=15)
        return value

    try:
        if bindings:
            import entry_bindings
            anchor = control('bindings',entry_bindings.measure)
        else:
            anchor, slot = control('market',market)
            control('execution',execution,anchor,slot)
        require(time.monotonic()-begin<120 and time.time()-anchor[2]<120, 'expired')
        result.update(controls_passed=True,stage='complete')
    except Exception as exc:
        result.update(error=type(exc).__name__)
        if isinstance(exc,screen.Refused):
            result.update(reason=str(exc))
    counts = Counter()
    for item in samples:
        counts[item['method']] += item['width']
    result.update(methods=dict(counts),posts=len(samples),elapsed_ms=round((time.monotonic()-begin)*1000,3))
    return result
