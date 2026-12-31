"""Sample public Robinhood RPC quota headers without approaching a rate limit."""
import http.client
import json
import re
import ssl
import time

HOST = 'robinhood.rpc.pinax.network'
GENESIS = '0xaad15f3d702aaea00caf3e9bb56395efe9127bc3b31b24921abf1eee3409305c'
HEADERS = ('ratelimit-limit', 'ratelimit-remaining', 'ratelimit-reset', 'retry-after',
           'x-ratelimit-limit', 'x-ratelimit-remaining', 'x-ratelimit-reset')


def numeric_headers(reply):
    # Never retain raw header text, response bodies, cookies or credentials.
    fields = {}
    for key in HEADERS:
        raw = reply.getheader(key)
        if raw is not None:
            fields[key] = int(raw) if re.fullmatch('[0-9]{1,16}', raw) else 'non_numeric'
    return fields


def validate(raw, requests):
    value = json.loads(raw)
    if len(requests) == 1:
        value = [value]
    if type(value) is not list or len(value) != len(requests):
        raise ValueError('wrong response width')
    pending = {row['id']: row['method'] for row in requests}
    for item in value:
        if (type(item) is not dict or set(item) != {'jsonrpc','id','result'} or
                item['jsonrpc'] != '2.0' or type(item['id']) is not int or item['id'] not in pending):
            raise ValueError('wrong response identity')
        method = pending.pop(item['id'])
        result = item['result']
        if method == 'eth_chainId':
            if result != hex(4663):
                raise ValueError('wrong chain')
        elif (method != 'eth_getBlockByNumber' or type(result) is not dict or
              result.get('number') != '0x0' or result.get('hash') != GENESIS):
            raise ValueError('wrong genesis')


def sample():
    """Only three HTTPS POSTs on one public endpoint. Stop on any refusal."""
    receipts = []
    result = dict(provider='pinax', access='public_keyless', chain=4663, samples=receipts,
                  control_passed=False, provider_qualified=False, public_transactions=0)
    conn = http.client.HTTPSConnection(HOST, timeout=5, context=ssl.create_default_context())
    started = time.monotonic()
    try:
        for i, width in enumerate((1,2,1)):
            if i:
                time.sleep(1.5)
            requests = [dict(jsonrpc='2.0', id=2*i+1, method='eth_chainId', params=[])]
            if width == 2:
                requests.append(dict(jsonrpc='2.0', id=2*i+2, method='eth_getBlockByNumber', params=['0x0', False]))
            before = time.monotonic()
            if before-started >= 20:
                raise TimeoutError()
            row = dict(width=width, at_ms=round((before-started)*1000,3))
            receipts.append(row)
            conn.request('POST','/',json.dumps(requests if width==2 else requests[0]),
                         {'Content-Type':'application/json','Accept-Encoding':'identity'})
            reply = conn.getresponse()
            row.update(status=reply.status, headers=numeric_headers(reply))
            if reply.status != 200:
                break
            raw = reply.read(65537)
            if len(raw) > 65536:
                raise ValueError('oversize')
            validate(raw, requests)
            row['duration_ms'] = round((time.monotonic()-before)*1000,3)
            if row['duration_ms'] >= 5000 or time.monotonic()-started >= 25:
                raise TimeoutError()
        else:
            result['control_passed'] = True
    except Exception as exc:
        result['error'] = type(exc).__name__
    finally:
        conn.close()
    result['elapsed_ms'] = round((time.monotonic()-started)*1000,3)
    return result


if __name__ == '__main__':
    receipt = sample()
    print(json.dumps(receipt, sort_keys=True))
    raise SystemExit(0 if receipt['control_passed'] else 1)
