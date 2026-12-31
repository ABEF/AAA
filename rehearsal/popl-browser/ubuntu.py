"""Private network only. Nginx serves the packaged modules and three real HTTP handlers."""
import base64
from collections import Counter
from contextlib import ExitStack
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import shutil
import socket
import subprocess
import sys
import threading
import time
import traceback

import edge
from frontend_api.activation_server import handler as entry_handler
from frontend_api.server import handler, ReadServer, ServiceBusy
from frontend_api.admission import ClientAdmission
from run import admit, memory, require
from wire import SITE, Pipe, frames
from zzz_ops.work_budget import request_scope


def public_certificate(folder):
    cert=(folder/'tls.crt').read_bytes()
    pub=subprocess.check_output(['openssl','x509','-pubkey','-noout'],input=cert,timeout=5)
    der=subprocess.check_output(['openssl','pkey','-pubin','-outform','der'],input=pub,timeout=5)
    return dict(caPem=cert.decode('ascii'),spki=base64.b64encode(sha256(der).digest()).decode('ascii'))


def site(root,pins):
    # The reviewed /v1 locations remain literal. Add static files only inside this private root.
    template=root/'nginx'
    include=root/'with-site'
    shutil.copytree(template,include)
    edge.TEMPLATES=include
    generated=root/'private.js'
    generated.write_text('export const RELEASE='+json.dumps(pins,allow_nan=False)+';')
    locations=include/'popl-api-locations.conf'
    locations.chmod(0o600)
    with locations.open('a') as f:
        f.write('''
        location = /v12/release.js {
            alias '''+str(generated)+''';
            keepalive_timeout 1s;
            default_type application/javascript;
            add_header Cache-Control no-store always;
        }
        location ~ "^/(v12/[a-z]+[.](js|css|html)|assets/nfts/[a-z-]+[.]svg)$" {
            root '''+str(root/'web')+''';
            keepalive_timeout 1s;
            types { text/html html; application/javascript js; text/css css; image/svg+xml svg; }
            add_header Cache-Control no-store always;
            add_header X-Content-Type-Options nosniff always;
        }
        location = /favicon.ico { return 204; }
        ''')


class Measured:
    """Direct synthetic RPC adapters. Retain the request-local work budget and active slots."""
    def __init__(self, source, role, events, failures):
        self.source,self.role,self.events,self.failures=source,role,events,failures
        self.slots=threading.BoundedSemaphore(4)

    def __getattr__(self, name):
        action=getattr(self.source,name)
        def call(*args):
            if not self.slots.acquire(False):
                raise ServiceBusy()
            start=time.monotonic()
            try:
                with request_scope():
                    result=action(*args)
                    require(len(json.dumps(result,allow_nan=False).encode())<=1048576,'result budget')
                end=time.monotonic()
                require(end-start<30,'outer time')
                self.events.append((self.role,name,start,end))
                return result
            except Exception as exc:
                self.failures.append(dict(role=self.role,method=name,**diagnose(exc)))
                raise
            finally:
                self.slots.release()
        return call


def listen(stack,lab,events,failures):
    reads,tx,entry=(Measured(getattr(lab,name),name,events,failures)
                     for name in ('reader','transactions','entry'))
    for port,adapter in ((8787,handler(reads)),(8789,handler(reads,tx)),(8788,entry_handler(reads,entry))):
        server=stack.enter_context(ReadServer(('127.0.0.1',port),adapter,max_connections=8,
                                         proxy_origin=edge.SITE,admission=ClientAdmission()))
        thread=threading.Thread(target=server.serve_forever,args=(.05,),daemon=True)
        thread.start()
        stack.callback(thread.join,2)
        stack.callback(server.shutdown)


def diagnose(exc):
    return dict(error=type(exc).__name__,where=[[Path(x.filename).name,x.name,x.lineno]
        for x in traceback.extract_tb(exc.__traceback__)[-5:]])


def run(root,output):
    pipe=Pipe(output)
    def event(stage,**fields):
        pipe.send('event',json.dumps(dict(stage=stage,**fields),allow_nan=False).encode())
    mixed=(root/'lab'/'joint.py').is_file()
    phase='init'
    events,failures=[],[]
    try:
        # Everything including Nginx and fixture is charged against 512 MiB.
        group=admit()
        (group/'cgroup.procs').write_text(str(os.getpid()))
        event('isolated',ubuntu=platform.freedesktop_os_release()['VERSION_ID'],python=platform.python_version(),
              memory_cap=memory(group)['limit_bytes'],private=True)
        phase='fixture'
        from preview import lab as fixture
        from load import Load
        with ExitStack() as stack:
            lab=stack.enter_context(fixture(root))
            if mixed:
                phase='pools'
                import joint
                pools, rpc=joint.attach(stack,lab)
            site(root,lab.pins)
            phase='listeners'
            listen(stack,lab,events,failures)
            tls=stack.enter_context(edge.proxy(root/'edge',''))
            load=Load(tls,lab)
            spec=dict(port=SITE[1],wallet=lab.owners[0],actions=lab.actions,expected=lab.expected,
                      waitExpiry=not mixed,**public_certificate(root/'edge'))
            if mixed:
                spec.update(secondary=lab.owners[1])
            pipe.send('spec',json.dumps(spec,allow_nan=False).encode())
            phase='browser'
            active=False
            summary=None
            try:
                for tag,body in frames(sys.stdin.buffer):
                    if tag=='open':
                        n=int(body)
                        require(pipe.last<n<=64,'channel')
                        pipe.attach(n,socket.create_connection(SITE,timeout=4))
                    elif tag.isdecimal():
                        pipe.deliver(int(tag),body)
                    elif tag=='load' and not active and summary is None:
                        load.start(supervised=mixed)
                        active=True
                    elif tag=='loaded' and active:
                        active=False
                        summary=load.stop()
                        event('readers',result=summary)
                    elif tag=='done' and summary is not None:
                        phase='check'
                        break
                    else:
                        raise ValueError('Browser stopped')
            finally:
                if active:
                    load.stop()
                pipe.close()
            require(phase=='check','interrupted')
        if mixed:
            phase='supervision'
            joint.verify(pools,rpc,events,event)
        phase='routing'
        rows=edge.logs(root/'edge')
        reads=[(s,e) for r,_,s,e in events if r=='reader']
        previews=[(r,k,s,e) for r,k,s,e in events if r!='reader']
        overlap=sum(any(s<b and a<e for a,b in reads) for _,_,s,e in previews)
        stats=Counter(r['status'] for r in rows)
        event('routing',statuses=dict(stats),calls=dict(Counter(r+'.'+k for r,k,_,_ in events)),
             max_ms=round(max(e-s for _,_,s,e in events)*1000),overlap=overlap)
        require(not failures and all(r['upstream_status']=='200' and r['status']==200 for r in rows)
                and len(rows)==len(events) and len(previews)==len(spec['actions'])
                and Counter((r,k) for r,k,s,e in previews)==Counter({
                    ('transactions','prepare'):1,('transactions','plan_claims'):1,('entry','prepare'):3})
                and overlap>0,'complete mixed service evidence')
        used=memory(group)
        require(not any(used['events'].values()),'memory')
        event('complete',passed=True,api=used,supervised=mixed)
    except Exception as exc:
        if mixed and 'rpc' in locals():
            event('diagnostic',rpc_posts=len(rpc),**joint.fault_context())
        event('refused',phase=phase,failures=failures[:3],**diagnose(exc))
        raise SystemExit(1) from None
