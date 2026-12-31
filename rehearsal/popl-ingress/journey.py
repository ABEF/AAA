"""Private V12 edge and upstream quota measurements."""
import sys
import tempfile
import traceback
from pathlib import Path
from run import admit,emit,memory,require
from edge import controls


from collections import Counter, deque
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
import gc
import hashlib
import json
import py_compile
import selectors
import signal
import subprocess
import threading
import time

import client
import rpc
from edge import SITE, fetch, logs, proxy
from run import API, build_prefix


class Traffic:
    """Count every attempt, including the preflight dropped before ledger execution."""
    def __init__(self):
        self.items = deque()
        self.lock = threading.Lock()
        self.batch = self.posts = self.methods = 0
        self.post_peak = self.method_peak = self.in_window = 0

    def account(self,rows):
        with self.lock:
            now=time.monotonic_ns()
            while self.items and self.items[0][0] <= now-1_000_000_000:
                self.in_window -= self.items.popleft()[1]
            self.items.append((now,len(rows)))
            self.in_window += len(rows)
            self.posts += 1
            self.methods += len(rows)
            self.batch = max(self.batch,len(rows))
            self.post_peak = max(self.post_peak,len(self.items))
            self.method_peak = max(self.method_peak,self.in_window)


class SecureJourney(client.Journey):
    def __init__(self,tls,prefix,*args):
        super().__init__(18443,*args)
        self.tls=tls
        self.prefix=prefix
        self.next_get=0

    def get(self,stage,path):
        self.stage=stage
        self.wait(self.next_get-time.monotonic())
        self.next_get=time.monotonic()+1
        status,headers,body=fetch(self.tls,self.peer,self.prefix+path,timeout=min(30,self.remaining()))
        self.attempts.append({'status':status})
        client.require(status==200,'edge_status')
        client.require(headers.get('Content-Type','').split(';')[0]=='application/json' and
                       headers.get_all('X-Content-Type-Options')==['nosniff'],'edge_headers')
        self.commitment.update(hashlib.sha256(body).digest())
        self.remaining()
        return json.loads(body.decode('utf-8'),object_pairs_hook=client.unique,
                          parse_constant=client.reject_float,parse_float=client.reject_float)


@contextmanager
def worker_api(group,root,lab):
    runtime=Path(__file__).resolve().parents[3]/'runtime'
    for f in runtime.rglob('*.py'):
        py_compile.compile(str(f),doraise=True,invalidation_mode=py_compile.PycInvalidationMode.CHECKED_HASH)
    build_prefix(lab,root)
    cfg=root/'admitted.json'
    with cfg.open('x') as out:
        json.dump(lab.config,out)
    # Select only the Nginx template's private listener and exact HTTPS origin.
    require(API.count("('127.0.0.1',0)")==API.count('admission=ClientAdmission()')==1,'listener')
    entry=API.replace("('127.0.0.1',0)","('127.0.0.1',8787)").replace(
        'admission=ClientAdmission()',f'admission=ClientAdmission(),proxy_origin={SITE!r}')
    gc.collect()
    proc=subprocess.Popen([sys.executable,'-I','-B','-u','-c',entry,str(group),str(runtime),str(cfg)],
          stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL)
    outcomes=Counter()
    latencies=[]
    def watch():
        for line in proc.stdout:
            try:
                entry=json.loads(line)
                if entry['event']!='api_request' or len(latencies)>=112:
                    raise ValueError('worker log')
                latencies.append(entry['elapsed_ms'])
                outcomes[entry['outcome']]+=1
            except Exception:
                outcomes['other']+=1
    watcher=None
    try:
        with selectors.DefaultSelector() as sel:
            sel.register(proc.stdout,selectors.EVENT_READ)
            require(sel.select(timeout=60),'Cold setup deadline')
            require(json.loads(proc.stdout.readline(1024))['port']==8787,'api port')
        watcher=threading.Thread(target=watch,daemon=True)
        watcher.start()
        emit('ready',memory=memory(group))
        yield
    finally:
        if proc.poll() is None:proc.send_signal(signal.SIGINT)
        try:proc.wait(timeout=35)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait(timeout=5)
        if watcher:watcher.join(5)
        proc.stdout.close()
        for _ in range(50):
            if not (group/'cgroup.procs').read_text().strip():break
            time.sleep(.05)
        empty=not (group/'cgroup.procs').read_text().strip()
        mem=memory(group)
        emit('cleanup',empty=empty,code=proc.returncode,worker_max_ms=max(latencies,default=None),
             outcomes=dict(outcomes),memory=mem)
    require(proc.returncode==0 and empty and not watcher.is_alive() and not any(mem['events'].values())
            and max(latencies)<30000 and outcomes=={'ok':27*len(set(lab.owners.values()))},'supervision')


def exercise(group,root,mode):
    require(mode in ('single','four'),'mode')
    n=1 if mode=='single' else 4
    prefix='' if n==1 else '/api'
    with rpc.serve(root,distinct=n==4) as lab, worker_api(group,root,lab):
        traffic=Traffic()
        original=rpc._requests
        def meter(*args):
            rows=original(*args)
            traffic.account(rows)
            return rows
        rpc._requests=meter
        try:
            with proxy(root/'edge',prefix) as tls:
                people=sorted(set(lab.owners.values()))
                require(len(people)==n,'wallet layout')
                barrier=threading.Barrier(n)
                lab.finalize()
                started=time.monotonic()
                jobs=[SecureJourney(tls,prefix,lab,who,i,120,started,barrier) for i,who in enumerate(people)]
                with ThreadPoolExecutor(n) as executor:
                    rows=list(executor.map(client.Journey.execute,jobs))
                elapsed=time.monotonic()-started
                age=time.time()-lab.history.timestamp(client.TIP)
            edge=logs(root/'edge')
        finally:
            rpc._requests=original
        safe=[{name:r.get(name) for name in ('stage','reason','error','successes','pages','raw_getters','cards',
              'descriptors','history_seconds','count','age_seconds','responses_sha256')} for r in rows]
        emit('wave',profile=mode,duration=round(elapsed,4),age=round(age,4),clients=safe,calls=dict(lab.calls),
             posts=traffic.posts,methods=traffic.methods,post_peak=traffic.post_peak,method_peak=traffic.method_peak,
             max_batch=traffic.batch,interrupted=int(bool(lab.dropped)),batch_posts=lab.batches,
             helper_groups=dict(lab.helper_groups),pair_counts={','.join(k):v for k,v in lab.anchor_pairs.items()},
             http=dict(Counter(r['status'] for r in edge)),network_errors=len(lab.errors),inflight_peak=lab.peak)
        require(len(edge)==n*27 and all(
            line['status']==200 and line['upstream_status']=='200' and
            line['rate']==line['connections']=='PASSED' for line in edge),'incomplete ingress logs')
        require(not lab.errors and lab.peak<=2*n and not lab.inflight and traffic.posts==lab.posts
                and traffic.methods==sum(lab.calls.values())+int(n==4) and bool(lab.dropped)==(n==4),'traffic')
        require(age<120 and elapsed<120 and len(rows)==n and all(
            r['ok'] and [r[k] for k in ('successes','pages','raw_getters','cards','descriptors','history_seconds','count')]
            ==[27,17,602,8,66,86400,1000//n] for r in rows),'wallet proof')


def main():
    group=admit()
    mode=sys.argv[1]
    with tempfile.TemporaryDirectory(prefix='private-') as name:
        root=Path(name)
        if mode=='controls':
            controls(root/'direct','')
            controls(root/'prefixed','/api')
        else:
            exercise(group,root,mode)
    emit('complete',passed=True,unit=memory(group.parent))


if __name__=='__main__':
    try:main()
    except Exception as exc:
        emit('refused',error=type(exc).__name__,where=[(Path(x.filename).name,x.name,x.lineno)
              for x in traceback.extract_tb(exc.__traceback__)[-7:]])
        sys.exit(1)
