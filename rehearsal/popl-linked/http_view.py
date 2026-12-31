"""One browser per local client identity. Serve the pinned site and forward real GETs to the four-worker API."""
from contextlib import ExitStack, contextmanager
import hashlib
import http.client
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import py_compile
import re
import subprocess
import sys
import threading
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'popl-follow'))
from wallet import admit, need, sources, sha


def ready_mock(lab,count):
    """Same synthetic provider cost model for either ownership layout.
    Precompute public ABI hashes on the mock only, using the independent word
    encoder. No RPC result/financial cache. Never passed to the actual API."""
    from unittest.mock import patch
    from tests_python import test_wallet_aggregate_v2 as mock
    from tests_python.test_frontend_api import words
    from zzz_ops.abi import keccak256
    modules=[lab.c[k] for k in ('nft','vault','royalties','rewards')]
    assets=sorted(set(lab.history.pair)|set(lab.history.royalties))
    domain=b'POPL_WALLET_STATIC_READ_BATCH_V1'
    headers={domain:keccak256(domain)}
    for owner in set(lab.owners.values()):
        ids=sorted(i for i,o in lab.owners.items() if o==owner)
        for offset in range(0,len(assets),4):
            subset=sorted(set(assets[offset:offset+4]) & set(lab.history.royalties))
            for j in range(0,len(ids),3):
                group=ids[j:j+3]
                raw=bytes.fromhex(words(*modules,256,*lab.history.pair,288+32*len(group),
                                        len(group),*group,len(subset),*subset)[2:])
                headers[raw]=keccak256(raw)
    need(len(headers)==1+17*count*((1000//count+2)//3) and mock.keccak256 is keccak256,'Header count')
    def digest(raw):
        return headers[raw] if raw in headers else keccak256(raw)
    return patch.object(mock,'keccak256',digest)


@contextmanager
def serve(server):
    with server:
        thread=threading.Thread(target=server.serve_forever,args=(.05,),daemon=True)
        thread.start()
        try:
            yield server.server_port
        finally:
            server.shutdown()
            thread.join(5)
            need(not thread.is_alive(),'Listener cleanup')


def ingress(root,api,peer,pin,responses,start):
    allowed=json.loads((root/'release/popl.json').read_bytes())['website_sha256']
    class Edge(BaseHTTPRequestHandler):
        def log_message(self,*args):pass

        def do_GET(self):
            path=self.path
            if (self.headers.get_all('Host')!=[f'127.0.0.1:{self.server.server_port}']
                or not re.fullmatch('/[a-zA-Z0-9._/-]{1,512}',path) or '..' in path):
                return self.send_error(400)
            status=200
            if path.startswith('/v1/'):
                start()
                conn=http.client.HTTPConnection('127.0.0.1',api,source_address=(peer,0),timeout=31)
                try:
                    conn.request('GET',path,headers={'Connection':'close'})
                    answer=conn.getresponse()
                    status=answer.status
                    mime=answer.getheader('Content-Type')
                    need(answer.getheader('Cache-Control')=='no-store' and mime.startswith('application/json'),'API headers')
                    retry=answer.getheader('Retry-After')
                    data=answer.read((1<<20)+1)
                    need(len(data)==int(answer.getheader('Content-Length'))<=1<<20,'API size')
                    if status==200:
                        need(path not in responses and len(responses)<35,'Unexpected response')
                        responses[path]=data
                finally:conn.close()
            elif path.startswith('/v12/') and path[5:] in allowed:
                mime='text/html' if path.endswith('.html') else 'text/css' if path.endswith('.css') else 'text/javascript'
                data=(root/'web'/path[1:]).read_bytes()
                if path=='/v12/release.js':
                    data=('export const RELEASE='+json.dumps(pin)+';').encode()
            elif re.fullmatch('/assets/nfts/[a-z-]+[.]svg',path):
                data=(root/'web'/path[1:]).read_bytes()
                mime='image/svg+xml'
            elif path=='/favicon.ico':
                data,mime=b'','image/x-icon'
            else:return self.send_error(404)
            self.send_response(status)
            self.send_header('Content-Type',mime)
            self.send_header('Content-Length',str(len(data)))
            self.send_header('Cache-Control','no-store')
            if status==429 and retry:self.send_header('Retry-After',retry)
            self.end_headers()
            try:self.wfile.write(data)
            except (ConnectionAbortedError,ConnectionResetError,BrokenPipeError):
                self.close_connection=True
    return ThreadingHTTPServer(('127.0.0.1',0),Edge)


def run(root,out,count):
    release=admit(root)
    from frontend_api.server import ReadServer,handler
    from frontend_api.worker import WorkerPool
    from frontend_api.admission import ClientAdmission
    sys.path.insert(0,str(HERE.parent/'v12-backend'))
    import client,rpc
    from run import build_prefix,check_transport
    out.mkdir(exist_ok=False)
    with rpc.serve(out,distinct=count==4) as lab:
        build_prefix(lab,out)
        config={k:v for k,v in lab.config.items() if k!='rpc_urls'}
        ident=hashlib.sha256(json.dumps(config,sort_keys=True,separators=(',',':')).encode()).hexdigest()
        pin=dict(chain=config['chain_id'],configuration=ident,confirmations=config['confirmations'],
            nft=lab.c['nft'],access=lab.c['access'],vault=lab.c['vault'],maxAgeSeconds=config['max_block_age_seconds'],
            assets=sorted([{k:a[k] for k in ('address','decimals','symbol')} for a in config['assets']],key=lambda a:a['address']),
            checkpoint=config['earnings_history']['checkpoint']['sha256'],lpAssets=list(lab.history.pair),
            royaltyAssets=list(lab.history.royalties),review={})
        headers=ready_mock(lab,count)
        pool=WorkerPool(lab.config,workers=4,reuse_checkpoint_admission=True)
        ids,pages=pool._clients[0]._static_inputs
        need(len(ids)==1000 and len(pages)==17 and all(len(row)==count*(1000//count//3) for row in pages),
             'Incomplete public ABI inputs')
        print('Listener ready',len(ids),len(pages[0]),flush=True)
        opened=[]
        lock=threading.Lock()
        def start():
            with lock:
                if not opened:
                    opened.append(time.monotonic())
                    lab.finalize()
        records=[{} for _ in range(count)]
        spec=[]
        sources(root)
        with headers,ExitStack() as stack:
            api=stack.enter_context(serve(ReadServer(('127.0.0.1',0),handler(pool),max_connections=8,admission=ClientAdmission())))
            for i,owner in enumerate(sorted(set(lab.owners.values()))):
                port=stack.enter_context(serve(ingress(root,api,'127.0.0.'+str(i+2),pin,records[i],start)))
                ids=[n for n,h in lab.owners.items() if h==owner]
                total=sum(72+16*lab.history.weights[n] for n in ids)
                spec.append(dict(port=port,wallet=owner,size=len(ids),lp=f'${2500*len(ids):,.2f}',
                                 eth='0.'+f'{total:018d}'.rstrip('0')+' ETH'))
            need(len(spec)==count and all(x['size']==1000//count for x in spec),'Ownership')
            path=out/'private-clients.json'
            path.write_text(json.dumps(spec))
            result=subprocess.run(['node',str(HERE/'browser.cjs'),str(path),str(out/'browser.json')],timeout=160)
            print('Observed',list(map(len,records)),lab.posts,lab.errors,flush=True)
            result.check_returncode()
            class Verify(client.Journey):
                def get(self,stage,path):
                    self.stage=stage
                    self.remaining()
                    data=records[self.report['client']].pop(path)
                    self.attempts.append(dict(status=200))
                    self.commitment.update(hashlib.sha256(data).digest())
                    return json.loads(data,object_pairs_hook=client.unique,parse_float=client.reject_float)
            checks=[]
            for i,row in enumerate(spec):
                v=Verify(api,lab,row['wallet'],i,120,opened[0],threading.Barrier(1))
                report=v.execute()
                need(report['ok'] and not records[i] and v.proofs==602,str(report.get('reason',v.stage)))
                checks.append({k:report[k] for k in ('count','successes','pages','history_seconds','cards','descriptors',
                                                      'age_seconds','raw_getters','responses_sha256')})
            age=round(time.time()-lab.history.timestamp(99),6)
            need(age<120 and not lab.errors,'Incomplete or expired')
            check_transport(lab,count,lab.rpc.states[lab.rpc.hash(99)])
        sources(root)
        need(pool._available.qsize()==4 and all(c._unreaped is None for c in pool._clients),'Cleanup')
        need(sha(out/'checkpoint.json')==pin['checkpoint'],'Changed checkpoint')
        summary=dict(release=release['release'],clients=checks,age=age,rpc_posts=lab.posts,
                     browser=json.loads((out/'browser.json').read_bytes()),checkpoint=pin['checkpoint'])
        with (out/'verified.json').open('x') as stream:json.dump(summary,stream)
        print('Checks passed',age,flush=True)


if __name__=='__main__':
    root=Path(sys.argv[1]).resolve(strict=True)
    out=Path(sys.argv[2]).resolve()
    count=int(sys.argv[3])
    need(count in (1,4) and sys.pycache_prefix and not Path(sys.pycache_prefix).exists(),'Fresh lab only')
    admit(root)
    # The private pycache redirects standard library lookups too. Prepare checked
    # hashes for worker imports once. Never modify the interpreter or trust a stale cache.
    import multiprocessing.spawn, multiprocessing.connection, multiprocessing.queues
    import ssl, sqlite3, decimal, urllib.request, asyncio, logging.config
    library=Path(sys.base_prefix,'Lib').resolve()
    for module in list(sys.modules.values()):
        filename=getattr(module,'__file__',None)
        if not filename:continue
        path=Path(filename).resolve()
        if path.suffix=='.py' and path.is_relative_to(library) and 'site-packages' not in path.parts:
            py_compile.compile(str(path),doraise=True,invalidation_mode=py_compile.PycInvalidationMode.CHECKED_HASH)
    for name in json.loads((root/'release/popl.json').read_bytes())['service_sha256']:
        if name.endswith('.py'):
            py_compile.compile(str(root/name),doraise=True,invalidation_mode=py_compile.PycInvalidationMode.CHECKED_HASH)
    run(root,out,count)
