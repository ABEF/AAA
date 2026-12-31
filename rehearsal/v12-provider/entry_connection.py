"""One 25-second direct TLS sample. Entry workers still use their stock transport."""
import json
import threading
import time

from entry_screen import BudgetedRPC, Rpc, checkpoint, expire_at, grouped, request_scope, require, screen
from frontend_api.wallet_http import WalletHTTP


def run():
    url = screen.PROVIDERS['pinax']
    client = Rpc([url], screen.CHAIN, retries=1, timeout=5)
    rpc = BudgetedRPC(client)
    samples = []
    result = dict(provider='pinax', network=screen.CHAIN, transport='lab_only_wallet_http',
                  samples=samples, controls_passed=False, provider_qualified=False,
                  full_preview_qualified=False, posted_transactions=0)
    start = time.monotonic()
    last = None

    def send(target, data):
        nonlocal last
        require(target == url and len(samples) < 16 and len(data) <= 65536, 'wire_limit')
        message = json.loads(data)
        rows = message if type(message) is list else [message]
        method = rows[0]['method']
        require(method in ('eth_chainId', 'eth_getBlockByNumber', 'eth_call', 'eth_getCode')
                and 1 <= len(rows) <= 16 and all(r['method'] == method for r in rows), 'method')
        if last is not None:
            time.sleep(max(0, last+screen.MIN_INTERVAL-time.monotonic()))
        checkpoint()
        owner = threading.current_thread()
        before = session._lanes.get(owner, (None, None))[1]
        last = time.monotonic()
        post = dict(method=method, width=len(rows), at_ms=round((last-start)*1000, 3))
        samples.append(post)
        try:
            raw = session.read(target, data)
            after = session._lanes[owner][1]
            post.update(bytes=len(raw), reused=before is not None and before is after)
            return raw
        finally:
            post['duration_ms'] = round((time.monotonic()-last)*1000, 3)

    def header(tag):
        row = screen.header(rpc.call('eth_getBlockByNumber', [tag, False]))
        require(tag == 'latest' or row[0] == int(tag, 16), 'height')
        return row

    try:
        with request_scope():
            session = WalletHTTP(client, require_chain_on_open=True)
            client._read_http = send
            try:
                require(header('0x0')[1] == screen.GENESIS, 'genesis')
                tip = header('latest')
                anchor = header(hex(tip[0]-11))
                require(anchor[2] <= tip[2] <= time.time(), 'clock')
                expire_at(anchor[2]+120, time.time)
                result.update(anchor=anchor, head=tip)
                result['grouped'] = grouped(rpc, anchor)
                require(header(hex(anchor[0])) == anchor, 'anchor_changed')
                require(len(samples) == 16 and all(p['reused'] for p in samples[1:]), 'session')
            finally:
                session.close()
                del client._read_http
            checkpoint()
            require(time.monotonic()-start < 25, 'elapsed')
            result['controls_passed'] = True
    except Exception as exc:
        result.update(error=type(exc).__name__)
        if isinstance(exc, screen.Refused):
            result.update(reason=str(exc))
    result.update(posts=len(samples), elapsed_ms=round((time.monotonic()-start)*1000, 3))
    return result
