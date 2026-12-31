"""Only in a new private Ubuntu unit. Test the complete listener, no HTTP mocks on the API side."""
from collections import Counter
import gc
import http.client
import json
from pathlib import Path
import py_compile
import selectors
import signal
import socket
import subprocess
import sys
import tempfile
import threading
import time
import traceback

from run import API,admit,build_prefix,emit,memory,require
from heads import advance
import client,rpc


def exercise(group,lab,root):
    runtime=Path(__file__).resolve().parents[3]/'runtime'
    for f in runtime.rglob('*.py'):
        py_compile.compile(str(f),doraise=True,invalidation_mode=py_compile.PycInvalidationMode.CHECKED_HASH)
    build_prefix(lab,root)
    cfg=root/'admitted.json'
    with cfg.open('x') as out: json.dump(lab.config,out)
    gc.collect()
    proc=subprocess.Popen([sys.executable,'-I','-B','-u','-c',API,str(group),str(runtime),str(cfg)],
          stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL)
    outcomes=Counter()
    latencies=[]
    def watch():
        for line in proc.stdout:
            try:
                entry=json.loads(line)
                if entry['event']!='api_request' or len(latencies)>=340:
                    raise ValueError('bad worker record')
                latencies.append(entry['elapsed_ms'])
                outcomes[entry['outcome']]+=1
            except Exception:
                outcomes['other']+=1
    watcher=None
    try:
        with selectors.DefaultSelector() as sel:
            sel.register(proc.stdout,selectors.EVENT_READ)
            require(sel.select(timeout=60),'Listener cold setup deadline')
            port=json.loads(proc.stdout.readline(1024))['port']
        watcher=threading.Thread(target=watch,daemon=True)
        watcher.start()
        emit('ready',memory=memory(group))
        lab.finalize()
        # One client drops the connection after request framing. Its work must
        # terminate before the real cohort starts. No retry by that client.
        with socket.create_connection(('127.0.0.1',port),timeout=4) as conn:
            conn.sendall(f'GET /v1/protocol HTTP/1.0\r\nHost: 127.0.0.1:{port}\r\n\r\n'.encode())
            conn.shutdown(socket.SHUT_WR)
        for _ in range(310):
            if latencies:break
            time.sleep(.1)
        require(len(latencies)==1 and outcomes['ok']==1,'Disconnect recovery')
        emit('disconnect',outcome='reaped',ms=latencies[0])
        for k in range(3):
            client.TIP=advance(lab)
            calls=lab.calls.copy()
            wire=lab.posts
            initial=len(latencies)
            start=time.monotonic()
            result=client.run(port,lab,clients=4,seconds=120)
            duration=time.monotonic()-start
            rows=result['clients']
            safe=[{name:r.get(name) for name in ('stage','reason','error','successes','pages','raw_getters','cards',
                'descriptors','history_seconds','count','age_seconds','responses_sha256')} for r in rows]
            emit('wave',wave=k+1,height=client.TIP,duration=round(duration,3),peak=memory(group),
                outcomes=dict(outcomes),clients=safe,calls=dict(lab.calls-calls),posts=lab.posts-wire,
                dropped=bool(lab.dropped),age=round(time.time()-lab.history.timestamp(client.TIP),3),
                resident=int((group/'memory.current').read_text()),transport_errors=len(lab.errors))
            require(result['ok'] and duration<120 and len(rows)==4 and
                all([r['count'],r['pages'],r['raw_getters'],r['successes'],r['history_seconds']]==[250,17,602,27,86400]
                    and len(r['requests'])==27 for r in rows) and
                len(latencies)-initial==108 and not lab.errors and set(outcomes)=={'ok'},'Incomplete wave')
        require(lab.dropped and not lab.inflight and lab.peak<=8,'Transport bounds')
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
            and max(latencies)<30000 and outcomes=={'ok':325},'Supervision failed')


def main():
    group=admit()
    with tempfile.TemporaryDirectory(prefix='fresh-') as name:
        with rpc.serve(Path(name),distinct=True) as lab:
            exercise(group,lab,Path(name))
    emit('complete',passed=True,unit=memory(group.parent))


if __name__=='__main__':
    try:main()
    except Exception as exc:
        emit('refused',error=type(exc).__name__,where=[(Path(x.filename).name,x.name,x.lineno)
              for x in traceback.extract_tb(exc.__traceback__)[-6:]])
        sys.exit(1)
