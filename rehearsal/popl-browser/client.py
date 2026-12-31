"""One local sandboxed Chrome client. Only the ephemeral Ubuntu lab can terminate TLS."""
import argparse
import base64
from contextlib import ExitStack
from hashlib import sha256
import json
import os
from pathlib import Path
import queue
import secrets
import shlex
import socket
import subprocess
import sys
import threading
import time

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from wire import Pipe, SITE, frames


def stop_process(proc, *, graceful):
    if proc.poll() is not None:
        return
    if graceful:
        try:
            proc.stdin.close()
        except BrokenPipeError:
            pass
    else:
        proc.terminate()
    try:
        proc.wait(timeout=10)
    except subprocess.TimeoutExpired:
        proc.kill()
        proc.wait(timeout=5)


def cleanup(finish, pipe, node, proc, owned_spec):
    # Unwind each resource independently, even on a failed TLS join or browser launch.
    finish.set()
    with ExitStack() as stack:
        if owned_spec is not None:
            stack.callback(owned_spec.unlink, missing_ok=True)
        stack.callback(stop_process, proc, graceful=True)
        if node is not None:
            stack.callback(stop_process, node, graceful=False)
        stack.callback(pipe.close)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder',type=Path)
    parser.add_argument('host')
    parser.add_argument('pin')
    parser.add_argument('loader')
    parser.add_argument('--mixed',action='store_true')
    args=parser.parse_args()
    folder=args.folder
    if args.host!='46.225.185.212' or os.name!='nt':
        raise ValueError('Expected approved private lab')
    raw=(folder/'browser.zip').read_bytes()
    code=(HERE/'bootstrap.py').read_bytes()
    if sha256(raw).hexdigest()!=args.pin or sha256(code).hexdigest()!=args.loader:
        raise ValueError('Unreviewed source')
    unit='poplv12-'+secrets.token_hex(5)
    cmd=['systemd-run','--unit='+unit,'--quiet','--pipe','--wait','--collect']
    for prop in 'PrivateNetwork=yes,PrivateTmp=yes,PrivateDevices=yes,DynamicUser=yes,ProtectSystem=strict,ProtectHome=yes,NoNewPrivileges=yes,Delegate=yes,TasksMax=96,MemoryMax=1G,MemorySwapMax=0,RuntimeMaxSec=670,Nice=10,LimitNOFILE=512,RestrictSUIDSGID=yes,UMask=0077,CPUWeight=20'.split(','):
        cmd+=['-p',prop]
    cmd+=['/usr/bin/python3','-I','-B','-u','-c',"import base64;exec(compile(base64.b64decode('"+
          base64.b64encode(code).decode()+"'),'bootstrap.py','exec'))",args.pin,str(len(raw)),unit]
    ssh=['ssh','-o','StrictHostKeyChecking=yes','-o','BatchMode=yes','-o','IdentitiesOnly=yes',
         '-o','ConnectTimeout=10','-o','ServerAliveInterval=20','-i',os.environ.pop('LAB_IDENTITY'),
         'root@'+args.host,shlex.join(cmd)]
    results=queue.Queue(64)
    finish=threading.Event()
    spec=folder/'private-client.json'
    node=owned_spec=None
    driver=HERE/('mixed.cjs' if args.mixed else 'driver.cjs')
    with socket.socket() as bound,(folder/'receipt.jsonl').open('x') as output:
        bound.setsockopt(socket.SOL_SOCKET,socket.SO_EXCLUSIVEADDRUSE,1)
        bound.bind(SITE)
        bound.settimeout(.3)
        def record(row):
            safe=json.dumps(row,allow_nan=False)
            if len(safe)>8192:
                raise ValueError('Report bound')
            print(safe,flush=True)
            print(safe,file=output,flush=True)
        record(dict(stage='lab',unit=unit,archive=args.pin))
        with subprocess.Popen(ssh,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL) as proc:
            pipe=Pipe(proc.stdin)
            def remote():
                try:
                    for tag,body in frames(proc.stdout):
                        if tag.isdecimal():
                            pipe.deliver(int(tag),body)
                        elif tag in ('spec','event'):
                            results.put((tag,json.loads(body)))
                        else:
                            raise ValueError('Unexpected label')
                finally:
                    results.put(('remote_end',None))
            def connect():
                while not finish.is_set():
                    try:
                        conn,_=bound.accept()
                    except socket.timeout:
                        continue
                    except OSError:
                        break
                    if finish.is_set():
                        conn.close()
                        return
                    index=pipe.last+1
                    try:
                        if index>64 or len(pipe.sockets)>=12:
                            raise ValueError('Lab connection bound')
                        pipe.send('open',str(index).encode())
                        pipe.attach(index,conn)
                    except (ValueError,OSError) as exc:
                        conn.close()
                        results.put(('channel',dict(stage='channel_refused',
                            reason=type(exc).__name__,connections=len(pipe.sockets),index=index)))
                        return
            def watch():
                try:
                    while line:=node.stdout.readline(4097):
                        if len(line)>4096:
                            break
                        results.put(('chrome',json.loads(line)))
                finally:
                    results.put(('browser_end',node.wait()))
            try:
                threading.Thread(target=remote,daemon=True).start()
                proc.stdin.write(raw)
                proc.stdin.flush()
                start=time.monotonic()
                ok=ready=sent=done=loaded=False
                count=0
                expected=[]
                deadline=start+190
                while time.monotonic()<deadline:
                    kind,row=results.get(timeout=max(1,deadline-time.monotonic()))
                    if kind=='remote_end':
                        break
                    if kind=='spec':
                        if node or row['port']!=SITE[1] or row.get('startUnix') is not None:
                            raise ValueError('Unexpected origin or clock')
                        expected=[step['kind'] for step in row['actions']]
                        if expected!=['activate','increase','claim','all','approval'] or row['waitExpiry'] is not (not args.mixed) or ('secondary' in row)!=args.mixed:
                            raise ValueError('Unexpected actions')
                        with spec.open('x') as f:
                            owned_spec=spec
                            json.dump(row,f)
                        bound.listen(8)
                        threading.Thread(target=connect,daemon=True).start()
                        node=subprocess.Popen(['node',str(driver),str(spec)],
                            stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL)
                        threading.Thread(target=watch,daemon=True).start()
                    elif kind=='browser_end':
                        finish.set()
                        pipe.close()
                        sent=done and ready and row==0 and count==len(expected)
                        pipe.send('done' if sent else 'abort')
                    else:
                        record(row)
                        stage=row['stage']
                        if kind=='channel':
                            raise RuntimeError('Private TLS transport stopped')
                        if kind=='chrome':
                            if stage=='browser_ready':
                                pipe.send('load')
                                ready=True
                            elif stage=='browser_action':
                                if row['kind']!=expected[count]:
                                    raise ValueError('Unexpected preview')
                                count+=1
                                if count==len(expected):
                                    pipe.send('loaded')
                            elif stage=='browser_complete':
                                checked=(row['secondaryReads']>=2 and row['cancelled'] is True
                                         and row['overlapped']>0 and row['edited'] is True if args.mixed else row['expiryObserved'] is True)
                                done=bool(checked and not row['shiftedClock'] and row['unchanged']
                                          and row['cleared'] and row['posts']==len(expected))
                        elif stage=='readers':
                            loaded=True
                        elif stage=='complete':
                            ok=row['passed'] is True and (row.get('supervised') is True)==args.mixed
                status=proc.wait(timeout=12)
                record(dict(stage='exit',status=status,passed=bool(ok and loaded and sent and status==0)))
                return 0 if ok and loaded and sent and status==0 else 1
            finally:
                cleanup(finish,pipe,node,proc,owned_spec)


if __name__=='__main__':
    try:
        sys.exit(main())
    except Exception as exc:
        print(json.dumps(dict(stage='client_refusal',reason=type(exc).__name__)))
        sys.exit(1)
