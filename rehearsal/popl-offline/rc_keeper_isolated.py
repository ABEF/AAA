"""Reconstruct only a fresh synthetic 38-file RC1 keeper on isolated Windows.

Use python -I -S -B and a new private --output beneath the reviewed lab.
No endpoint, signer, deployment, old state, service or adoption is accepted.
"""
from argparse import ArgumentParser
from collections import Counter
import contextlib
from datetime import datetime, timezone
from hashlib import sha256
import io
import json
import os
from pathlib import Path
import re
import runpy
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
LAB = HERE.parents[1]/'cache-popl-release-pub16/vault-rc1'
FIXTURE = '2cf7b81cdd9f9ba0c7c86eab3be0520f03fcd80ff76e51fc36aaa33ce5814381'
WORKER = '43e000be70c71cec0dc9e23508948318226b02e1fc1410714fa3268d80c7199d'


def need(valid, message):
    if not valid:
        raise ValueError(message)


def sha(path):
    return sha256(path.read_bytes()).hexdigest()


def copy_exact(source, destination, pin):
    raw = source.read_bytes()
    need(sha256(raw).hexdigest()==pin,'source changed')
    destination.parent.mkdir(exist_ok=True,parents=True,mode=0o700)
    with destination.open('xb') as f:
        f.write(raw)
    destination.chmod(0o600)
    need(sha(destination)==pin and not destination.samefile(source),'independent copy')


def run(out):
    import msvcrt
    helper,worker = HERE/'rc_kept.py', HERE/'rc_keeper_isolated_worker.py'
    need(sha(helper)==FIXTURE and sha(worker)==WORKER,'private input')
    fixture = runpy.run_path(str(helper))
    origin, kit = out/'source',out/'kit'
    origin.mkdir(mode=0o700)
    kit.mkdir(mode=0o700)
    config, _, pending = fixture['fixture'](origin)
    from keeper import recovery_bundle as recovery, v12_profile
    from zzz_ops.abi import calldata
    capsule,write = fixture['CAPSULE'],fixture['write']
    image = capsule/'release/popl.json'
    sources = v12_profile.source_hashes()
    need(len(sources)==38 and not {'keystore','password_file','rpc_url'} & set(config),'inventory')
    cfg = dict(config,state_path='journal.json',health_path='health.json',lock_path='unused.lock')
    cfgfile = origin/'unsigned.json'
    write(cfgfile,cfg)
    at = int(time.time())-16
    day = datetime.fromtimestamp(at,timezone.utc).date().isoformat()
    pending['pending'].update(key='harvest:7', to=config['contracts']['vault'], day=day,
                              data=calldata('collectFees(uint256,uint256)',7,at+180))
    pending['receipt_anchor']['timestamp'] = at-100
    pending.update(last={'harvest:7':at-3800},spent={day:12345})
    write(origin/'runtime/journal.json',pending)
    m, package = recovery.backup(cfgfile, origin/'package', working_directory=origin/'runtime')
    need(package==sha(origin/'package/manifest.json') and
         m['source_files_sha256']==sources and m['pending_summary']['present'],'backup')
    retained = {p:sha(p) for p in origin.rglob('*') if p.is_file()}
    files = {'release/'+n:(capsule/n,pin) for n,pin in sources.items()}
    files.update({'worker.py':(worker,WORKER),'unsigned.json':(cfgfile,sha(cfgfile)),
                  'package/manifest.json':(origin/'package/manifest.json',package),
                  'package/journal.json':(origin/'package/journal.json',sha(origin/'runtime/journal.json')),
                  'release/release/popl.json':(image,sha(image))})
    inventory = {n:pin for n,(_,pin) in files.items()}
    for name,(source,pin) in files.items():
        copy_exact(source,kit/name,pin)
    write(kit/'index.json',dict(files=inventory,keeper=sources,created=m['created_at'],inclusion=at))
    trust = sha(kit/'index.json')
    write(kit/'fence.json',dict(kit=trust,nonce=8,synthetic_only=True,stopped=True))
    fence = sha(kit/'fence.json')
    pins = dict(inventory,**{'index.json':trust,'fence.json':fence})
    blocked, phases, reads = [], [], Counter()

    def clone(name, exclude=None, corrupt=None):
        host = out/name
        runtime = host/'runtime'
        runtime.mkdir(parents=True,mode=0o700)
        for rel,pin in pins.items():
            if rel==exclude:
                continue
            if rel==corrupt:
                (host/rel).parent.mkdir(exist_ok=True,parents=True,mode=0o700)
                with (host/rel).open('xb') as f:
                    f.write((kit/rel).read_bytes()+b'\n')
            else:
                copy_exact(kit/rel,host/rel,pin)
        with (runtime/'lab.lock').open('xb') as f:
            f.write(b'0')
        return host

    def execute(host, phase, code=0, stop=None, trusted=fence):
        need(sha(host/'worker.py')==WORKER,'worker bytes')
        cmd = [sys.executable,'-I','-S','-B',str(host/'worker.py'),phase,trust,trusted]
        env = {n:os.environ[n] for n in ('SYSTEMROOT','WINDIR') if n in os.environ}
        proc = subprocess.run(cmd, cwd=host/'runtime',env=env,stdin=subprocess.DEVNULL,
                              stdout=subprocess.PIPE,stderr=subprocess.PIPE,close_fds=True,timeout=60)
        if proc.returncode!=code:
            safe = proc.stdout.decode('ascii','ignore').strip()
            raise ValueError('worker '+phase+' '+str(proc.returncode)+' '+
                             (safe if re.fullmatch('[a-zA-Z_]{1,28}',safe) else 'refused'))
        need(not proc.stderr and len(proc.stdout)<1024,'unexpected diagnostics')
        if stop:
            need(proc.stdout.decode().strip()==stop,'wrong refusal')
            need(not (host/'review').exists() and not (host/'runtime/journal.json').exists(),'early write')
            blocked.append(host.name)
        elif code==0:
            row = json.loads(proc.stdout)
            need(row['phase']==phase and row['outside_read_refused'],'tripwire')
            reads.update(row['read_calls'])
            phases.append(phase)
        else:
            need(code==73 and not proc.stdout,'unexpected exit')

    execute(clone('no-source',exclude='release/keeper/watchdog.py'),'prepare',2,'inventory')
    execute(clone('no-journal',exclude='package/journal.json'),'prepare',2,'inventory')
    execute(clone('config-drift',corrupt='unsigned.json'),'prepare',2,'changed')
    execute(clone('package-drift',corrupt='package/journal.json'),'prepare',2,'changed')
    execute(clone('missing-fence',exclude='fence.json'),'prepare',2,'inventory')
    execute(clone('wrong-fence'),'prepare',2,'changed',trusted='1'*64)
    host = clone('target')
    runtime = host/'runtime'
    with (runtime/'lab.lock').open('r+b') as handle:
        msvcrt.locking(handle.fileno(),msvcrt.LK_NBLCK,1)
        execute(host,'prepare',2,'busy')
    blocked[-1]='duplicate_local_owner'
    for phase in ('prepare','sender','cap'):
        execute(host,phase)
    journal = runtime/'journal.json'
    need(sha(journal)==pins['package/journal.json'],'premature change')
    execute(host,'crash',73)
    protected = sha(journal)
    need(protected!=pins['package/journal.json'],'hash not saved')
    execute(host,'fork')
    need(sha(journal)==protected,'reorg state loss')
    execute(host,'settle')
    settled = sha(journal)
    execute(host,'confirm')
    final = json.loads(journal.read_bytes())
    need(settled==sha(journal)==sha(host/'postcheck/journal.json') and
         final['spent']=={day:3212345} and final['next_nonce']==9
         and final['last']=={'harvest:7':at} and final['pending'] is None,'restart outcome')
    need(all(sha(p)==pin for p,pin in retained.items()) and
         all(sha(folder/n)==pin for folder in (kit,host) for n,pin in pins.items()),'immutable inputs')
    write(out/'result.json',dict(script=sha(Path(__file__)),worker=WORKER,fixture=FIXTURE,
        loader=fixture['HELPER'],manifest=sha(image),keeper_sources=fixture['SOURCES'],source_count=len(sources),
        retained_source_files=len(retained),reconstructed_files=len(pins),native_backup_pin=package,
        kit_index=trust,unpinned_imports=False,child_flags=['-I','-S','-B'],worker_phases=phases,
        refused=blocked,initial_spend=12345,charged_wei=3200000,settled_spend=final['spent'][day],
        next_nonce=final['next_nonce'],crash_exit=73,durable_hash_survived=True,late_reorg_preserved=True,
        prior_sender_and_fee_change_refused=True,settled_backup_verified=True,
        post_recovery_backup_separate=True,
        completed_worker_reads=dict(reads),original_files_unchanged=True,submitted_transactions=0,
        production_approved=False,sealing=False,deployment=False,
        scope='Windows same-host reconstruction. Real RC1 native backup, restore, fresh subprocesses and '
              'exclusive Windows lab lock. Synthetic unsigned journal, RPC, fees and fence. Python audit '
              'tripwire only. No POSIX scheduler or lock, physical host loss, independent signer fencing, '
              'live network, power-loss, publication or adoption proof.'))


if __name__=='__main__':
    parser = ArgumentParser(allow_abbrev=False)
    parser.add_argument('--output',type=Path,required=True)
    target=parser.parse_args().output
    need(sys.flags.isolated and sys.flags.dont_write_bytecode and sys.flags.no_site and os.name=='nt'
         and target.absolute()==target.resolve() and target.resolve().parent==LAB
         and re.fullmatch('kiso42[a-z0-9-]+',target.name),'scratch only')
    target.mkdir(mode=0o700)
    with contextlib.redirect_stderr(io.StringIO()),contextlib.redirect_stdout(io.StringIO()):
        run(target.resolve())
    print('RC1 isolated Windows reconstruction verified.')
