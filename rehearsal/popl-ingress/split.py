"""Verify TLS routing with real HTTP handlers and controlled unsigned preparers only."""
from contextlib import ExitStack
import http.client
import json
from pathlib import Path
import sys
import tempfile
import threading
import time
import traceback

from edge import ClientAdmission, SITE, ReadServer, fetch, handler, logs, proxy
from frontend_api.activation_server import handler as entry_handler
from run import admit, emit, memory, require


class Marker:
    def __init__(self, port):
        self.port = port
        self.calls = []

    def record(self, action, body):
        self.calls.append(action)
        return {'listener': self.port, 'action': action, 'body': body}

    def protocol(self):
        return self.record('read',{})

    def plan_claims(self, body):
        return self.record('plan',body)

    def prepare(self, body):
        return self.record('prepare',body)


def post(tls, url, peer, *, origin=SITE, data=b'{"probe":7}'):
    c = http.client.HTTPSConnection('127.0.0.1',18443,timeout=8,context=tls,source_address=(peer,0))
    try:
        c.request('POST',url,body=data,headers={'Content-Type':'application/json','Origin':origin,
                  'Sec-Fetch-Site':'same-origin','Connection':'close'})
        r = c.getresponse()
        raw = r.read(4097)
        require(len(raw)<=4096 and r.headers.get_all('Cache-Control')==['no-store'] and
                r.headers.get_all('X-Content-Type-Options')==['nosniff'],'headers')
        # A rate refusal can be an Nginx page. Never parse that as a preview
        # and never retry a POST. Verify its origin against the access log.
        if r.status == 429:
            require(r.headers.get_all('Retry-After') == ['10'], 'rate backoff')
            return r.status, None
        require(r.status in (200, 400, 403) and r.headers.get_content_type() == 'application/json',
                'unexpected response')
        return r.status, json.loads(raw)
    finally:
        c.close()


def check(root,prefix):
    read,tx,entry = (Marker(n) for n in (8787,8789,8788))
    base = prefix+'/v1/'
    statuses = []
    burst = []
    with ExitStack() as stack:
        for obj,adapter in ((read,handler(read)),(entry,entry_handler(entry,entry)),(tx,handler(tx,tx))):
            server = stack.enter_context(ReadServer(('127.0.0.1',obj.port),adapter,
                                         admission=ClientAdmission(),proxy_origin=SITE))
            thread = threading.Thread(target=server.serve_forever,args=(.05,),daemon=True)
            thread.start()
            stack.callback(thread.join,2)
            stack.callback(server.shutdown)
        with proxy(root,prefix) as tls:
            status,_,body = fetch(tls,'127.0.0.2',base+'protocol')
            require(status==200 and json.loads(body)==dict(listener=8787,action='read',body={}), 'reader')
            statuses.append(status)
            for i,(path,port,action) in enumerate((('transactions/prepare',8789,'prepare'),
                    ('claims/plan',8789,'plan'),('activation/prepare',8788,'prepare'))):
                peer = '127.0.0.'+str(i+3)
                # The shared edge admits eight requests/s across all clients.
                # Pace each group of four separately from the burst control.
                time.sleep(.55)
                code,result = post(tls,base+path,peer)
                require(code==200 and result==dict(listener=port,action=action,body={'probe':7}), 'preview')
                wrong = fetch(tls,peer,base+path)[0]
                origin = post(tls,base+path,peer,origin='https://invalid.example')
                malformed = post(tls,base+path,peer,data=b'{"probe":7,"probe":8}')
                require(wrong == 405 and origin == (403, {'error':'origin_not_allowed'})
                        and malformed == (400, {'error':'invalid_json_body'}), 'negative')
                statuses.extend((code,wrong,origin[0],malformed[0]))
            if not prefix:
                # Only invalid bodies. Exercise the shared rate limit once,
                # stopping at the first refusal without sending another POST.
                time.sleep(1.2)
                for n in range(16):
                    code,body = post(tls,base+'claims/plan','127.0.0.6',
                                     data=b'{"probe":7,"probe":%d}' % n)
                    burst.append(code)
                    if code == 429:
                        break
                    require((code,body) == (400, {'error':'invalid_json_body'}), 'burst body')
                require(burst[0] == 400 and burst[-1] == 429, 'missing edge rate control')
            require((read.calls,tx.calls,entry.calls)==(['read'],['prepare','plan'],['prepare']), 'forwarding')
    rows = logs(root)
    require([row['status'] for row in rows] == statuses + burst, 'log mismatch')
    for row in rows:
        code = row['status']
        require(row['upstream_status'] == ('' if code in (405,429) else str(code)), 'unexpected upstream')
        require((row['rate'] == 'REJECTED') == (code == 429), 'unexpected rate result')
    emit('control',prefix=prefix,statuses=statuses,read=read.calls,transaction=tx.calls,
         entry=entry.calls,burst=burst,rate_retry_seconds=10 if burst else None)


def main():
    require(sys.argv[1:] == ['controls'],'unsupported')
    group = admit()
    with tempfile.TemporaryDirectory(prefix='private-') as name:
        for folder,prefix in (('root',''),('prefixed','/api')):
            check(Path(name)/folder,prefix)
    emit('complete',passed=True,unit=memory(group.parent))


if __name__ == '__main__':
    try:
        main()
    except Exception as exc:
        emit('refused',error=type(exc).__name__,where=[(Path(x.filename).name,x.name,x.lineno)
              for x in traceback.extract_tb(exc.__traceback__)[-7:]])
        sys.exit(1)
