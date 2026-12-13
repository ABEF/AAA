"""Paced TLS samples. The separate NodeFlare route check allows one pinned historical read group."""
import argparse
import http.client
import json
from pathlib import Path
import ssl
import sys
import time
from urllib.parse import urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parent))
import screen
from zzz_ops.work_budget import timeout


# Only providers whose earlier chain and fresh-header sample succeeded.
URLS = {'pinax':screen.PROVIDERS['pinax'], **{n:screen.HEADER_ONLY[n] for n in ('nodeflare','publicnode')}}


def route_label(headers):
    # Only public, finite labels. Never retain arbitrary headers, URLs or IDs.
    values = headers.get_all('nf-region', [])
    if len(values) != 1:
        return 'unknown'
    label = values[0].strip().lower()
    return label if label in ('fra', 'fra1', 'frankfurt', 'de', 'eu', 'eu-central', 'eu-central-1',
                              'ord', 'ord1', 'chicago', 'sin', 'sin1', 'singapore',
                              'cache', 'fallback') else 'unknown'


def run(name, *, route=False):
    screen.require(type(route) is bool and (not route or name == 'nodeflare'), 'route_provider')
    endpoint = URLS[name]
    parts = urlsplit(endpoint)
    screen.require(parts.scheme == 'https' and parts.port is None and not parts.query
                   and not parts.username and not parts.fragment, 'endpoint')
    client = screen.Rpc([endpoint], screen.CHAIN, timeout=5, retries=1)
    rpc = screen.BudgetedRPC(client)
    conn = http.client.HTTPSConnection(parts.hostname, 443, timeout=5, context=ssl.create_default_context())
    conn.auto_open = 0  # Never silently reconnect to replace a lost session.
    posts = []
    result = dict(provider=name, started_unix=int(time.time()), posts=posts, profile='single_tls_headers',
                  sample_passed=False, controls_passed=False, full_wallet_qualified=False, production_approved=False)
    if route:
        result.update(profile='nodeflare_route_state', historical=screen.PAST,
                      regional_capacity_qualified=False)
    start = time.monotonic()
    stage = 'handshake'

    def read(url, body):
        row = json.loads(body)
        archived = route and stage == 'archived_state'
        items = row if archived else [row]
        method = items[0]['method']
        allowed = ('eth_chainId', 'eth_call') if archived else ('eth_chainId', 'eth_getBlockByNumber')
        screen.require(url == endpoint and len(posts) < 8 and method in allowed
                       and len(body) <= (2048 if archived else 256)
                       and len(items) == (3 if archived else 1)
                       and all(i['method'] == method for i in items), 'read_only')
        if posts:
            time.sleep(max(0, start+posts[-1]['offset_ms']/1000+screen.MIN_INTERVAL+0.001-time.monotonic()))
        screen.checkpoint()
        screen.require(conn.sock is socket, 'connection_lost')
        begin = time.monotonic()
        post = dict(stage=stage, method=method, offset_ms=round((begin-start)*1000,3))
        if route:
            post['rows'] = len(items)
        posts.append(post)
        try:
            socket.settimeout(timeout(5))
            conn.request('POST', parts.path or '/', body=body,
                         headers={'Content-Type':'application/json','User-Agent':'PoPL-Wallet-Reviewer/1.0'})
            with conn.getresponse() as response:
                if response.status != 200:
                    post['http_error'] = response.status
                    raise screen.Refused('http_refusal')
                if route:
                    post['route'] = route_label(response.headers)
                raw = bytearray()
                while len(raw) <= 65536:
                    left = 5-(time.monotonic()-begin)
                    screen.require(left > 0, 'timeout')
                    socket.settimeout(timeout(left))
                    chunk = response.read1(65537-len(raw))
                    if not chunk:
                        break
                    raw.extend(chunk)
                screen.require(len(raw) <= 65536 and time.monotonic()-begin < 5
                               and conn.sock is socket, 'invalid_session_or_reply')
                post['bytes'] = len(raw)
                return bytes(raw)
        finally:
            post['ms'] = round((time.monotonic()-begin)*1000,3)

    client._read_http = read
    try:
        # One 25 s request scope contains handshake, eight calls and deliberate pacing.
        with screen.request_scope():
            conn.connect()
            socket = conn.sock
            screen.require(socket is not None, 'tls')
            result['handshake_ms'] = round((time.monotonic()-start)*1000,3)
            screen.require(result['handshake_ms'] < 5000, 'tls_timeout')
            stage = 'genesis'
            genesis = screen.header(rpc.call('eth_getBlockByNumber',['0x0',False]))
            screen.require(genesis[:2] == (0,screen.GENESIS), 'genesis')
            stage = 'latest'
            tip = screen.header(rpc.call('eth_getBlockByNumber',['latest',False]))
            screen.require(tip[0] > 11 and 0 <= time.time()-tip[2] < 120, 'tip')
            if route:
                # A tip consistency check only. No confirmed wallet reads or log access.
                anchor = tip
                screen.expire_at(anchor[2]+120,time.time)
                screen.require(anchor[0] > screen.PAST[0] and anchor[2]-screen.PAST[2] >= 86400, 'history_depth')
                stage = 'archived_state'
                screen.check_height_decimals(client, screen.PAST)
            else:
                stage = 'anchor'
                anchor = screen.header(rpc.call('eth_getBlockByNumber',[hex(tip[0]-11),False]))
                screen.require(anchor[0] == tip[0]-11 and anchor[2] <= tip[2], 'anchor')
                screen.expire_at(anchor[2]+120,time.time)
            stage = 'recheck'
            screen.require(screen.header(rpc.call('eth_getBlockByNumber',[hex(anchor[0]),False])) == anchor,
                           'changed_anchor')
            screen.require(len(posts) == 8 and 0 <= time.time()-anchor[2] < 120, 'anchor_age')
        result.update(sample_passed=True, anchor=anchor)
        if route:
            result['historical_route'] = posts[5]['route']
    except Exception as error:
        result.update(stopped_at=stage, failure=str(error) if isinstance(error,screen.Refused)
                      else type(error).__name__)
    finally:
        conn.close()
    result['elapsed_s'] = round(time.monotonic()-start,6)
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('provider', choices=tuple(URLS))
    parser.add_argument('--route', action='store_true', help='NodeFlare only, eight POSTs including pinned historical state')
    args = parser.parse_args()
    if args.route and args.provider != 'nodeflare':
        parser.error('Only NodeFlare supports this route control')
    result = run(args.provider, route=args.route)
    print(json.dumps(result,sort_keys=True))
    raise SystemExit(0 if result['sample_passed'] else 1)
