"""Run in an empty private Ubuntu network namespace as an unprivileged user.

The source, restart and restored work directories are new. No operating
configuration, signer, deployment, RPC URL or service name is accepted.
"""
import json
import os
from pathlib import Path
import subprocess
import sys
import threading
import time

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from replay import Loopback, need, marker, encode, sha, day
from keeper import recovery_bundle as recovery, scheduling, sidecar_recovery as side, v12_profile


def put(path, data):
    raw=data if isinstance(data,bytes) else encode(data)
    with path.open('xb') as f:
        f.write(raw)
        f.flush()
        os.fsync(f.fileno())
    return sha(raw)


def read(path):
    return json.loads(path.read_bytes())


def progress(stage):
    global current
    current=stage


def boundary(label, action):
    try:
        action()
    except (side.SidecarRefusal,recovery.RecoveryRefusal,scheduling.ScheduleRefusal):
        return
    raise ValueError(label)


def instance(name):
    folder=ROOT/name
    folder.mkdir(mode=0o700)
    (folder/'var').mkdir(mode=0o700)
    return folder


def invoke(folder, *flags, health=False):
    mode='keeper.ops' if health else 'keeper.monitor'
    cmd=[sys.executable,'-I','-S','-B','-c',
         'import sys,runpy;sys.path.insert(0,sys.argv.pop(1));runpy.run_module(sys.argv.pop(1),run_name="__main__")',
         str(runtime),mode,'--config',str(ROOT/'config.json'),*flags]
    return subprocess.Popen(cmd,cwd=folder,stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,stderr=subprocess.PIPE,env={'LANG':'C.UTF-8'})


def run(folder, *flags, health=False, expected=0):
    with invoke(folder,*flags,health=health) as child:
        try:
            stdout,stderr=child.communicate(timeout=36)
        except subprocess.TimeoutExpired:
            child.kill()
            child.communicate()
            raise
        need(len(stdout)+len(stderr)<65536,'bounded worker messages')
        events=[json.loads(line) for line in stdout.splitlines()]
        if child.returncode!=expected or stderr:
            # Restrict troubleshooting to labels. Never echo configuration or output.
            fields={k:v for k,v in events[-1].items() if k in ('event','status','error_type','error_kind','reasons')
                    } if events else {}
            raise RuntimeError('exit',child.returncode,fields)
        return events


def pending_state(host,empty):
    h=host.pending()
    return dict(empty,pending=h,next_nonce=3,last={},spent={day(host.stamp):17},
                receipt_anchor=dict(number=90,nonce=2,timestamp=host.stamp-10,hash=marker('prior')))


def interrupt(host,source):
    host.mode='interrupt'
    with invoke(source,'--once') as process:
        try:
            need(host.interrupted.wait(10),'pending read did not start')
        finally:
            process.kill()
            process.communicate(timeout=5)
            host.resume.set()
        need(process.returncode==-9,'process still running')
    # Wait until this failed socket has left the single-threaded handler.
    host.done.wait(3)
    need(host.done.is_set(),'pending response still in progress')


def scheduler(host,source,pin,hashless):
    policy=dict(schema=1,kind='popl-keeper-schedule',configuration=str(ROOT/'config.json'),
                configuration_sha256=pin,working_directory=str(source),
                scheduler_directory=str(source/'scheduler'),backup_directory=str(source/'backups'),
                alert_directory=str(source/'alerts'),source_files_sha256=v12_profile.source_hashes(),
                max_backups=4,max_health_age_seconds=300,max_backup_age_seconds=900,
                pending_max_age_seconds=120,receiver=host.url+'/alerts',allow_dry_run=True,
                max_bytes=16*1024*1024,max_seconds=60)
    p=ROOT/'policy.json'
    checksum=put(p,policy)
    result=scheduling.run_once('init',p,checksum)
    # A cold start has not read lifecycle or preparation yet. Health must
    # remain unready even when the transaction has a hash and is recent.
    observation=result['observation']['observation']
    expected=['health_not_healthy']+(['pending_ambiguous'] if hashless else [])
    need(not result['ok'] and observation['classification']=='incident' and
         observation['backup_ok'] and observation['reason_codes']==expected and
         read(source/'var/health.json')['canonical_state'] is None, 'cold pending status')
    # An interruption after committing a new alert must preserve its event ID.
    old=read(source/'alerts/state.json')
    health=source/'var/health.json'
    health.rename(source/'missing-heartbeat.json')
    result=scheduling.run_once('observe',p,checksum)
    state=read(source/'alerts/state.json')
    need(not result['ok'] and host.events and state['outbox'] and old['pending'] is not None
         and state['outbox'][0]['event_id']==host.events[0], 'undelivered incident')
    return p,checksum,result


def restore(source,policy,pin,selection,original):
    generation=selection['generation']
    bundle=source/'backups'/generation
    manifest=selection['manifest_sha256']
    cfg=ROOT/'config.json'
    opts=dict(max_age_seconds=900,minimum_next_nonce=3)
    progress('native backup verification')
    boundary('wrong backup digest',lambda:recovery.verify(bundle,'f'*64,cfg,**opts))
    boundary('nonce rollback',lambda:recovery.verify(bundle,manifest,cfg,max_age_seconds=900,minimum_next_nonce=4))
    recovery.verify(bundle,manifest,cfg,**opts)
    dest=ROOT/'native'
    recovery.restore(bundle,manifest,cfg,dest,**opts)
    boundary('restore over existing work',lambda:recovery.restore(bundle,manifest,cfg,dest,**opts))
    raw=(dest/'keeper-state.json').read_bytes()
    need(raw==original==(bundle/'journal.json').read_bytes(),'raw journal differs')
    progress('sidecar backup verification')
    sidekit=ROOT/'sidekit'
    _,sidepin=side.backup(policy,pin,sidekit)
    side.verify(sidekit,sidepin,policy,pin,max_age_seconds=900)
    target=ROOT/'recovered'
    side.restore(sidekit,sidepin,policy,pin,target,max_age_seconds=900)
    for name in ('scheduler/selected.json','alerts/state.json','backups/'+generation+'/journal.json',
                 'backups/'+generation+'/manifest.json'):
        need((target/name).read_bytes()==(source/name).read_bytes(),'sidecar bytes')
    for lock in ('scheduler/schedule.lock','alerts/alert.lock'):
        need((target/lock).stat().st_size==0 and not os.path.samefile(target/lock,source/lock),'lock reuse')
    (target/'var').mkdir(mode=0o700)
    put(target/'var/keeper.json',raw)
    return target


def cold_start(identity):
    init=instance('bootstrap')
    progress('new unsigned initialization')
    run(init,'--initialize-state')
    journal=read(init/'var/keeper.json')
    need(journal['v12_identity']==identity and journal['next_nonce']==0 and journal['pending'] is None,
         'bootstrap nonce')
    progress('normal cycle')
    events=run(init,'--once')
    need([r['action'].split(':')[0] for r in events if r['event']=='dry_run']==['compound','harvest']
         and read(init/'var/health.json')['status']=='dry_run_v2','dry-run action set')
    progress('dry run health')
    run(init,'health','--allow-dry-run',health=True)
    run(init,'health',health=True,expected=1)
    return journal


def check(host):
    global runtime
    progress('isolated source')
    cfg=host.config()
    config_pin=put(ROOT/'config.json',cfg)
    identity=v12_profile.keeper_identity(cfg)
    recovery_only=sys.argv[1:]==['--recovery-only']
    if recovery_only:
        # A new disposable scenario. No old journal is supplied or rewritten.
        journal={k:cfg[k] for k in ('chain_id','sender','contracts','accounting_version',
                                       'fee_intake_version','execution_price_version')}
        journal.update(v12_identity=identity,accounting_model='shared-pools-v2',bucket_cursor=0)
    else:
        journal=cold_start(identity)
    source=instance('source')
    path=source/'var/keeper.json'
    pending=pending_state(host,journal)
    if recovery_only:
        pending['pending']['hash']=None
    original=encode(pending)
    put(path,original)
    if not recovery_only:
        progress('kill at pending read')
        interrupt(host,source)
        need(path.read_bytes()==original,'journal torn')
    host.mode='pending'
    progress('pending restart')
    run(source,'--once')
    status='recovery_required' if recovery_only else 'awaiting_receipt'
    need(read(source/'var/health.json')['status']==status and path.read_bytes()==original,
         'pending persisted')
    progress('scheduler pending and alarm')
    policy,pin,selection=scheduler(host,source,config_pin,recovery_only)
    progress('restore')
    target=restore(source,policy,pin,selection,original)
    # Both original CLI invocations have exited. Hide their entire work tree.
    source.rename(ROOT/'offline')
    if not recovery_only:
        progress('reconstruct the original layout')
        # A separate CLI process loads only the 38 authenticated Python members.
        # This is a new rehearsal tree, not installation onto an operating host.
        runtime=ROOT/'reconstructed'
        runtime.mkdir(mode=0o700)
        for name,expected in v12_profile.source_hashes().items():
            path=runtime/name
            path.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
            need(put(path,(ROOT/name).read_bytes())==expected,'release copy mismatch')
        target.rename(source)
        target=source
    path=target/'var/keeper.json'
    if recovery_only:
        progress('verify discovered hash')
        host.mode='wrong_input'
        run(target,'--resolve-pending',host.txhash,expected=1)
        need(path.read_bytes()==original,'wrong transaction adopted')
        host.mode='discovery'
        run(target,'--resolve-pending',host.txhash)
        pending['pending']['hash']=host.txhash
        need(read(path)==pending,'discovery changed more than hash')
        run(target,'--resolve-pending',marker('replacement'),expected=1)
    durable=path.read_bytes()
    progress('restored reorganization')
    host.mode='reorg'
    run(target,'--once')
    need(path.read_bytes()==durable,'orphaned transaction consumed')
    host.mode='included'
    progress('verified settlement')
    settled=run(target,'--once',expected=1)
    state=read(path)
    bucket=str(host.fixture['bucket'])
    expected_spend=host.fixture['used']*7
    need(read(target/'var/health.json')['status']=='degraded' and
         [e['event'] for e in settled].count('confirmed')==1 and
         state['pending'] is None and state['next_nonce']==4 and
         state['receipt_anchor']==dict(number=100,nonce=3,timestamp=host.stamp,hash=marker('block'))
         and state['last_fee_observation']['cost_wei']==expected_spend and
         state['spent']=={day(host.stamp):17+expected_spend} and
         state['last']=={'harvest:'+bucket:host.stamp,'compound:'+bucket:host.stamp},
         'receipt accounting or clock')
    reads=host.calls['eth_getTransactionReceipt']
    progress('post receipt refresh')
    host.mode='refresh'
    fresh=run(target,'--once')
    checkup=read(path)
    need(not any(e['event'] in ('confirmed','dry_run') for e in fresh)
         and all(checkup[k]==state[k] for k in ('next_nonce','pending','last','spent','receipt_anchor','last_fee_observation'))
         and reads==host.calls['eth_getTransactionReceipt'],'unexpected repeated operation')
    run(target,'health','--allow-dry-run',health=True)
    progress('restore alert delivery')
    from keeper import alerts
    host.ack=True
    stale=read(target/'alerts/state.json')
    if recovery_only:
        verified=alerts.run_once(ROOT/'config.json',working_directory=target,
            backup_bundle=target/'backups'/selection['generation'],backup_manifest_sha256=selection['manifest_sha256'],
            backup_config_path=ROOT/'config.json',directory=target/'alerts',max_health_age_seconds=300,
            max_backup_age_seconds=900,pending_max_age_seconds=120,receiver=host.url+'/alerts',
            allow_dry_run=True,expected_v12_identity=identity,expected_config_sha256=config_pin)
    else:
        verified=scheduling.run_once('observe',policy,pin)['observation']
        progress('rotate after recovery')
        new=scheduling.run_once('backup',policy,pin)
        need(new['ok'] and new['retained_generations']==2 and
             new['generation']!=selection['generation'] and
             (target/'backups'/selection['generation']/'journal.json').read_bytes()==original and
             (target/'backups'/new['generation']/'journal.json').read_bytes()==path.read_bytes(),
             'backup after restored scheduler')
        need(scheduling.run_once('observe',policy,pin)['ok'],'restored backup observation')
    after=read(target/'alerts/state.json')
    need(verified['ok'] and verified['observation']['classification']=='healthy' and
         host.events.count(stale['outbox'][0]['event_id'])>=2 and not after['outbox'] and
         after['sequence']>=stale['sequence'] and verified['delivery']['acknowledged']>0,
         'event identity lost')
    progress('nonce drift')
    host.mode='drift'
    before=read(path)
    need(set(before['observed_adjustment_v3'])=={bucket},'missing prior scheduling evidence')
    run(target,'--once',expected=1)
    # A failed fresh nonce check deliberately invalidates timing evidence.
    # It must change only the schedule and its reset marker, never the books.
    before['observed_adjustment_v3']={}
    before['confirmation_reset_v1']={bucket:True}
    need(read(path)==before and host.errors==0 and
         (ROOT/'offline/var/keeper.json').read_bytes()==original,'unexpected write or RPC')
    return dict(pending_bytes_preserved=True,sidecar_bytes_preserved=True,ambiguous_ack_recovered=True,
                killed_at_receipt=not recovery_only,orphan_refused=True,settled_once=True,receipt_nonce=3,next_nonce=4,
                booked_synthetic_cost_wei=expected_spend,harvest_coalesced=True,
                statuses=(['recovery_required'] if recovery_only else [])+
                    ['awaiting_receipt','degraded','dry_run_v2'],nonce_drift_refused=True,
                verified_discovery=recovery_only,prior_schedule_invalidated=True,
                separate_release_copy=not recovery_only,post_recovery_rotation=not recovery_only,
                simulations=[] if recovery_only else ['compound','harvest'],rpc=dict(host.calls),sender_invocations=0,
                off_host_recovery=False,signer_present=False,adopted=False)


runtime=ROOT
current='bootstrap'
if __name__=='__main__':
    os.umask(0o077)
    need(os.geteuid()!=0 and {name for _,name in __import__('socket').if_nameindex()}=={'lo'},'isolation')
    start=time.monotonic()
    with Loopback(read(ROOT/'fixture.json')) as host:
        server=threading.Thread(target=host.serve_forever,daemon=True)
        server.start()
        try:
            result=check(host)
            result.update(elapsed_seconds=round(time.monotonic()-start,3),success=True)
            print(json.dumps(result,sort_keys=True))
        except Exception as exc:
            import traceback
            frames=traceback.extract_tb(exc.__traceback__)
            print(json.dumps(dict(success=False,stage=current,kind=type(exc).__name__,
                frames=[[Path(frame.filename).name,frame.lineno] for frame in frames[-5:]],
                code=getattr(exc,'code',None),cause=getattr(exc,'cause_code',None),
                errors=host.errors,requests=host.calls,exit=exc.args[1] if type(exc)==RuntimeError
                and len(exc.args)==3 and type(exc.args[1]) is int else None)))
            sys.exit(1)
        finally:
            host.shutdown()
