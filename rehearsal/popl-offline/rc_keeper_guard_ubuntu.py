"""Receive the verified unsigned reset lab in an isolated Linux process only.

The audited launcher pins the entire bounded input before loading this file.
Input is source only. All synthetic state is created in the private unit.
"""
import base64
import contextlib
import hashlib
import io
import json
import os
from pathlib import Path
import re
import signal
import socket
import stat
import sys
import tempfile
import time


CLOSURE = '35f6c7713968126099ba6d1b88ccdeb427b548249137d1b2474073033d609895'
FIXTURES = 'af2f5f4845bbee0d9f49b5d97d7c843923bc6267c2da0a14e356dfec69119d4b'
TREE = '439dbdc24eddd351650c0b093823007803cf4cdf09ccf9bf45ff3d861ecfaebe'


def check(ok, step):
    if not ok:
        raise ValueError(step)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def compact(obj):
    return json.dumps(obj, sort_keys=True, separators=(',',':'), allow_nan=False).encode()


def private(path):
    item = path.lstat()
    check(stat.S_ISREG(item.st_mode) and item.st_uid == os.getuid() and item.st_nlink == 1
          and stat.S_IMODE(item.st_mode) == 0o600 and item.st_size <= 1<<20, 'unsafe_file')
    return path.read_bytes()


def extract(kit, root):
    check(set(kit)=={'schema','tree','worker','keeper','fixtures','probes','nonce'}
          and kit['schema']==1 and kit['tree']==TREE and re.fullmatch('[a-f0-9]{32}',kit['nonce']), 'shape')
    inventory={}
    for group,total,pin in [('keeper',38,CLOSURE),('fixtures',14,FIXTURES),('probes',1,None)]:
        check(len(kit[group])==total, 'count')
        pins={}
        for name,value in kit[group].items():
            check(re.fullmatch(r'(?:keeper|zzz_ops|scripts|tests_python)/[A-Za-z0-9_-]+\.py',name)
                  and name not in inventory, 'path')
            if group=='probes':
                check(name=='tests_python/reset_probes.py','probe')
            raw = base64.b64decode(value,validate=True)
            pins[name]=inventory[name]=digest(raw)
            path=root/name
            path.parent.mkdir(mode=0o700,exist_ok=True)
            with path.open('xb') as f:
                f.write(raw)
            check(private(path)==raw,'source')
        check(not pin or digest(compact(pins))==pin,'source_map')
    return inventory


def block_external(event,args):
    if event.startswith(('subprocess.', 'os.exec','os.spawn')) or event in (
            'os.system','socket.bind','socket.connect','socket.sendto','socket.getaddrinfo'):
        raise RuntimeError('external_io')


def error(exc):
    frames=[]
    tb=exc.__traceback__
    while tb:
        frames.append([Path(tb.tb_frame.f_code.co_filename).name,tb.tb_lineno])
        tb=tb.tb_next
    return dict(failure=type(exc).__name__,frames=frames[-7:])


def recovery(root, fixture):
    """Stop with a pending nonce and again immediately after its durable settlement."""
    from keeper import monitor
    from zzz_ops.state import process_lock

    trial=fixture()
    work=root/'cycle'
    work.mkdir(mode=0o700)
    lock=work/'process.lock'
    store=work/'state.json'
    trial.setUp()
    cfg=dict(trial.cfg,lock_path=str(lock),state_path=str(store),health_path=str(work/'pulse.json'))
    check(cfg['reviewed_for_live_use'] is False and not {'keystore','password_file'} & cfg.keys() and cfg['confirmations']==12 and cfg['max_gas_limit']==24000000,'profile')

    def attempt(name):
        try:
            gate=process_lock(lock)
            gate.__enter__()
        except RuntimeError as exc:
            check(name=='contended' and 'Another instance holds' in str(exc),'lock')
            return
        try:
            check(name!='contended','unexpected_writer')
            if name in ('lag','healthy'):
                trial.nonce=2
                result=trial.cycle_result(cfg,'checkpoint_lag' if name=='lag' else 'normal')
                healthy=name=='healthy'
                check(result['health']==('dry_run_v2' if healthy else 'degraded')
                      and result['awaiting']!=healthy and result['scheduled']==healthy
                      and not result['reset'] and result['estimates']==(
                      ['observe','harvest'] if healthy else ['harvest']), 'resample')
                return
            seed=name=='pending_stop'
            trial.k=k=monitor.Keeper(cfg,rpc=trial.rpc,initialize_v12=seed)
            check(not k.live,'live')
            if seed:
                k.initialize_state()
                save=k.save
                def before():
                    save()
                    if k.state['pending'] and k.state['pending']['nonce']==1:
                        os._exit(73)
                k.save=before
                trial.settle()
                raise AssertionError('missing_pending')
            if name=='reload':
                check(k.state==json.loads(private(store)) and k.state['pending'] is None,'reload')
                return
            trial.inclusion=120
            trial.height=130 if name=='wait' else 131
            trial.nonce=2
            check(k.state['pending']['nonce']==1,'pending')
            if name=='settled_stop':
                save=k.save
                def after():
                    save()
                    if k.state['pending'] is None:
                        os._exit(74)
                k.save=after
            k.run_cycle()
            check(name=='wait' and not trial.estimates,'early_or_missing')
        finally:
            gate.__exit__(None,None,None)

    phases={}
    def phase(name, code=0):
        pid=os.fork()
        if not pid:
            signal.alarm(40)
            try:
                attempt(name)
            except Exception as exc:
                os.write(2,compact(dict(error(exc),phase=name))+b'\n')
                os._exit(1)
            os._exit(0)
        child,status=os.waitpid(pid,0)
        check(pid==child and os.waitstatus_to_exitcode(status)==code,'child_exit')
        phases[name]=code

    def book(pending,waiting):
        record=json.loads(private(store))
        clear=record[monitor.CONFIRMATION_CLEARS]['7']
        count=1 if pending else 2
        check(record['next_nonce']==count and record['receipt_anchor']['number']==(101 if pending else 120)
              and sum(record['spent'].values())==560000*count
              and (record['pending'] is not None)==pending
              and clear['number']==101 and clear['awaiting_healthy_read'] is waiting
              and not record.get(monitor.CONFIRMATION_RESETS,{}).get('7'),'ledger')
        return digest(private(store))
    try:
        with process_lock(lock):
            phase('contended')
        inode=lock.stat().st_ino
        phase('pending_stop',73)
        pending=book(True,True)
        phase('wait')
        check(book(True,True)==pending,'not_final')
        phase('settled_stop',74)
        book(False,True)
        phase('lag')
        book(False,True)
        phase('healthy')
        stable=book(False,False)
        phase('reload')
        check(stable==book(False,False) and lock.stat().st_ino==inode and not private(lock),'lock_or_reload')
    finally:
        trial.doCleanups()
    return dict(phases=phases,same_lock=True,pending_bytes_unchanged_at_depth_11=True,
                settlement_depth=12,read_rejected_at=112,read_acknowledged_at=131,
                final_nonce=2,charged_wei=1120000,additional_resets=0)


def execute(kit):
    start=time.monotonic()
    os.umask(0o077)
    signal.alarm(160)
    check(sys.platform=='linux' and sys.flags.isolated and sys.flags.no_site
          and sys.flags.dont_write_bytecode and sys.flags.optimize==0
          and os.geteuid()==os.getuid()!=0,'isolation')
    check([n for _,n in socket.if_nameindex()]==['lo'],'private_network')
    sys.addaudithook(block_external)
    with tempfile.TemporaryDirectory(prefix='popl-reset-',dir='/tmp') as tmp:
        root=Path(tmp)
        check(stat.S_IMODE(root.stat().st_mode)==0o700,'mode')
        inventory=extract(kit,root)
        sys.path.insert(0,tmp)
        from keeper import v12_profile
        from tests_python import reset_probes
        check(digest(compact(v12_profile.source_hashes()))==CLOSURE,'import_map')
        with contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
            restart=recovery(root,reset_probes.fixture_class())
            exercise=reset_probes.run()
        check(all(digest(private(root/key))==pin for key,pin in inventory.items()),'file_drift')
        check(digest(compact(v12_profile.source_hashes()))==CLOSURE,'post_map')
    check(not root.exists(),'cleanup')
    report=dict(schema=1,platform=sys.platform,python=list(sys.version_info[:3]),source_sha256=CLOSURE,
                tree=TREE,fixture_sha256=FIXTURES,probes_sha256=inventory['tests_python/reset_probes.py'],
                worker_sha256=digest(base64.b64decode(kit['worker'],validate=True)),run_nonce=kit['nonce'],
                wall_ms=int((time.monotonic()-start)*1000),private_network=True,temporary_removed=True,
                checks=exercise,recovery=restart,production_approved=False,submitted_transactions=0,
                signing=False,service_adoption=False)
    raw=compact(report)
    check(len(raw)<16384 and not re.search(rb'0x[0-9a-fA-F]{40}|https?://|/tmp/',raw),'result')
    return raw


if __name__=='__main__':
    try:
        result=execute(bundle)
    except Exception as exc:
        os.write(2,compact(error(exc))+b'\n')
        raise SystemExit(1)
    os.write(1,result+b'\n')
