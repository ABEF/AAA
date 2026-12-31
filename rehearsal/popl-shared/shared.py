"""One maximum wallet or four independent browsers behind one client identity. Serve the pinned site and forward real GETs to the four-worker API."""
from contextlib import ExitStack
import hashlib
import json
from pathlib import Path
import py_compile
import subprocess
import sys
import threading
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'popl-linked'))
from http_view import serve, ingress, ready_mock, admit, need, sources, sha
sys.path.insert(0,str(HERE))
from heads import advance


def run(root,out,count):
    release=admit(root)
    from frontend_api.server import ReadServer,handler
    from frontend_api.worker import WorkerPool
    from frontend_api.admission import ClientAdmission
    sys.path.insert(0,str(HERE.parent/'v12-backend'))
    import client,rpc
    from run import build_prefix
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
        since=[None]*count
        checks=[None]*count
        proofs=threading.Lock()
        busy=[0]*count
        def start():
            with lock:
                if not opened:
                    opened.append(time.monotonic())
                    lab.finalize()
                elif lab.rpc.safe<110 and time.time()-lab.history.timestamp(lab.rpc.safe)>16:
                    advance(lab)
        records=[{} for _ in range(count)]
        spec=[]
        sources(root)
        with headers,ExitStack() as stack:
            api=stack.enter_context(serve(ReadServer(('127.0.0.1',0),handler(pool),max_connections=8,admission=ClientAdmission())))
            class Verify(client.Journey):
                def get(self,stage,path):
                    self.stage=stage
                    self.remaining()
                    data=records[self.report['client']][path]
                    self.attempts.append(dict(status=200))
                    self.commitment.update(hashlib.sha256(data).digest())
                    return json.loads(data,object_pairs_hook=client.unique,parse_float=client.reject_float)
            def verify(i):
                with proofs:
                    rows=records[i]
                    need(len(rows)==27 and not checks[i],'Missing or duplicate replies')
                    client.TIP=json.loads(rows['/v1/protocol'])['provenance']['block_number']
                    with (out/('private-wallet-%d.json'%i)).open('x') as stream:
                        json.dump({path:json.loads(body) for path,body in rows.items()},stream)
                    v=Verify(api,lab,spec[i]['wallet'],i,120,since[i],threading.Barrier(1))
                    report=v.execute()
                    print('Verified',i,client.TIP,report.get('reason',v.stage),v.proofs,flush=True)
                    need(report['ok'] and v.proofs==602 and report['age_seconds']<120,'Invalid or late proof')
                    checks[i]={k:report[k] for k in ('count','successes','pages','history_seconds','cards','descriptors',
                                            'age_seconds','raw_getters','responses_sha256','block_number')}

            def shared(i):
                server=ingress(root,api,'127.0.0.2',pin,records[i],start)
                class Edge(server.RequestHandlerClass):
                    def do_GET(self):
                        if self.path=='/verified':
                            verify(i)
                            self.send_response(200)
                            self.send_header('Content-Length','0')
                            self.end_headers()
                            return
                        if self.path=='/v1/protocol':
                            since[i]=time.monotonic()
                        super().do_GET()

                    def send_header(self,key,value):
                        if key=='Retry-After':
                            busy[i]+=1
                            value='10'  # same delay as the ingress example
                        super().send_header(key,value)
                server.RequestHandlerClass=Edge
                return serve(server)

            for i,owner in enumerate(sorted(set(lab.owners.values()))):
                port=stack.enter_context(shared(i))
                ids=[n for n,h in lab.owners.items() if h==owner]
                total=sum(72+16*lab.history.weights[n] for n in ids)
                spec.append(dict(port=port,wallet=owner,size=len(ids),lp=f'${2500*len(ids):,.2f}',
                                 eth='0.'+f'{total:018d}'.rstrip('0')+' ETH'))
            need(len(spec)==count and all(x['size']==1000//count for x in spec),'Ownership')
            path=out/'private-clients.json'
            path.write_text(json.dumps(spec))
            result=subprocess.run(['node',str(HERE/'shared.cjs'),str(path),str(out/'browser.json')],timeout=270)
            print('Observed',list(map(len,records)),lab.posts,lab.errors,flush=True)
            result.check_returncode()
            need(all(checks) and not lab.errors and (count==1 or sum(busy)>0) and lab.rpc.safe>99,'Complete proofs')
            age=max(c['age_seconds'] for c in checks)
        sources(root)
        need(pool._available.qsize()==4 and all(c._unreaped is None for c in pool._clients),'Cleanup')
        need(sha(out/'checkpoint.json')==pin['checkpoint'],'Changed checkpoint')
        summary=dict(release=release['release'],clients=checks,age=age,busy=busy,last=lab.rpc.safe,rpc_posts=lab.posts,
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
