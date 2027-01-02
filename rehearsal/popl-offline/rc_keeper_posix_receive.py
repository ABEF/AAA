"""Receive an explicitly synthetic RC1 lab kit in a new private Linux root.

Run with -I -S -B as a disposable non-root user. The caller separately pins
this script, isolates the process and supplies the trusted input digest.
No RPC, service installation, signing, key import or operator path arguments.
"""
from argparse import ArgumentParser
import base64
import contextlib
from datetime import datetime, timezone
from hashlib import sha256
import io
import json
import os
from pathlib import Path
import re
import signal
import stat
import sys
import time

NAME = 'rc_keeper_posix_receive.py'
MANIFEST = '827a15c00977dcdff18c340463ef45a5789e57fca89e852f39017c88191e1670'
SOURCES = '56a71ced9f97ad821db0c7d67f72ccc42aeb05ee8950c0c141d964fd0eaefc71'
CONFIG = '1078bd5abe19d61cc9f86a719bafa7fe1c19dfdf660a14efac4a9bdd4c12e839'
TX = '0x'+'68'*32


class Stop(Exception):
    """Fixed labels only."""


def need(valid, code):
    if not valid:
        raise Stop(code)


def digest(raw):
    return sha256(raw).hexdigest()


def compact(obj):
    return json.dumps(obj,sort_keys=True,separators=(',',':'),allow_nan=False).encode()


def reviewed(data, pin, witness, worker):
    need(0<len(data)<=2<<20 and digest(data)==pin,'kit_digest')
    kit = json.loads(data)
    need(set(kit)=={'schema','synthetic','receiver','files','session'}
         and type(kit['schema']) is int and kit['schema']==1 and kit['synthetic'] is True
         and kit['receiver']==worker and re.fullmatch('[a-f0-9]{32}',kit['session'])
         and compact(kit)==data,'format')
    need(witness==digest(compact(['synthetic-source-stopped',kit['session'],pin])),'synthetic_fence')
    files = kit['files']
    need(type(files) is dict and len(files)==42, 'count')
    raw = {n:base64.b64decode(v,validate=True) for n,v in files.items()}
    static = {'manifest.json','unsigned.json','package/journal.json','package/manifest.json'}
    need(static <= set(raw) and all(0<len(v)<=1<<20 for v in raw.values()),'required_file')
    need(digest(raw['manifest.json'])==MANIFEST and digest(raw['unsigned.json'])==CONFIG,'release')
    sources = {}
    for key in raw.keys()-static:
        need(re.fullmatch(r'release/(?:keeper|zzz_ops|scripts)/[A-Za-z0-9_-]+\.py',key),'path')
        sources[key[8:]] = digest(raw[key])
    manifest = json.loads(raw['manifest.json'])
    need(len(sources)==38 and digest(compact(sources))==manifest['keeper_sha256']==SOURCES
         and all(manifest['service_sha256'][name]==value for name,value in sources.items()),'source_set')
    journal = json.loads(raw['package/journal.json'])
    native = json.loads(raw['package/manifest.json'])
    need(native['source_files_sha256']==sources and native['configuration_raw_sha256']==CONFIG
         and native['files']==[dict(path='journal.json',bytes=len(raw['package/journal.json']),
             sha256=digest(raw['package/journal.json']))] and native['signer_material_included'] is False
         and native['unsigned'] is True and native['live_ready'] is False,'native')
    need(journal['next_nonce']==8 and journal['pending']['hash'] is None
         and journal['pending']['key']=='harvest:7','intent')
    return raw


def clock(created):
    age = int(time.time())-created
    need(0<=age<=600,'clock')
    return age


def local_file(path):
    info = path.lstat()
    need(stat.S_ISREG(info.st_mode) and info.st_uid==os.getuid() and info.st_nlink==1 and
         info.st_mode & 0o077==0 and 0<info.st_size<=2<<20, 'private_file')
    return path.read_bytes()


def write(path, data):
    with path.open('xb') as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    need(local_file(path)==data,'copy')


def process(root, files, phase):
    from keeper import monitor, recovery_bundle as recovery, v12_profile
    from zzz_ops.abi import calldata
    from zzz_ops.rpc import RpcError
    from zzz_ops.state import process_lock

    os.chdir(root/'work')
    cfgfile = root/'unsigned.json'
    cfg = json.loads(local_file(cfgfile))
    journal = Path('journal.json')
    package = root/'package'
    native = json.loads(files['package/manifest.json'])
    created = native['created_at']
    clock(created)
    need(digest(compact(v12_profile.source_hashes()))==SOURCES,'imports')
    need(cfg['reviewed_for_live_use'] is False and not {'keystore','password_file','rpc_url'} & set(cfg)
         and (cfg['state_path'],cfg['health_path'],cfg['lock_path']) ==
         ('journal.json','health.json','unused.lock'),'configuration')
    try:
        gate = process_lock(cfg['lock_path'])
        gate.__enter__()
    except RuntimeError as err:
        need(phase=='contended' and 'Another instance holds' in str(err),'lock')
        return
    try:
        need(phase!='contended','duplicate_writer')
        options = dict(max_age_seconds=900,minimum_created_at=created,minimum_next_nonce=8)
        pin = digest(files['package/manifest.json'])
        recovery.verify(package,pin,cfgfile,**options)
        restored = root/'restored/keeper-state.json'
        if phase=='prepare':
            plan, plan_digest = recovery.restore(package,pin,cfgfile,root/'restored',**options)
            need(plan['manifest_sha256']==pin and digest(local_file(root/'restored/RESTORE_PLAN.json'))
                 ==plan_digest,'restore')
            write(journal,local_file(restored))
        need(local_file(restored)==files['package/journal.json'],'drift')
        original = json.loads(files['package/journal.json'])
        p = original['pending']
        at = created
        need(p['data']==calldata('collectFees(uint256,uint256)',7,at+180) and
             p['nonce']==8 and p['to']==cfg['contracts']['vault'] and p['value']==0,'harvest')
        known = dict(original,pending=dict(p,hash=TX))
        price, gas = 40, 80000
        day = datetime.fromtimestamp(at,timezone.utc).date().isoformat()
        need(original['spent']=={day:12345} and p['day']==day,'day')
        expected = dict(known,pending=None,next_nonce=9,spent={day:3212345},
            receipt_anchor=dict(number=301,hash='0x'+'47'*32,timestamp=at,nonce=8),
            last=dict(original['last'],**{'harvest:7':at}),
            last_fee_observation=dict(transaction=TX,reported_price_wei=price,execution_price_wei=price,
                gas_used=gas,l1_fee_wei=0,receipt_fee_policy='included',cost_wei=3200000))
        first = local_file(journal)
        class Reads:
            seen = 0

            def call(self, method, params):
                if method=='eth_getBlockByNumber':
                    tag, full = params
                    height = 312 if tag=='latest' else int(tag,16)
                    need(full is False and height in (300,301,312),'header')
                    tag_hash = {300:'34',301:'47',312:'50'}[height]
                    if height==301:
                        self.seen += 1
                        if phase=='fork' and self.seen==2:
                            tag_hash = '98'
                    timestamp = {300:original['receipt_anchor']['timestamp'],301:at,312:at}[height]
                    return dict(number=hex(height),timestamp=hex(timestamp),hash='0x'+tag_hash*32,
                                baseFeePerGas=hex(price))
                need(phase!='restart' and params==[TX] and method in
                     ('eth_getTransactionByHash','eth_getTransactionReceipt'),'unexpected_rpc')
                row = dict(to=p['to'],blockHash='0x'+'47'*32,blockNumber='0x12d',transactionIndex='0x0',type='0x2')
                row['from'] = '0x'+'72'*20 if phase=='sender' else original['sender']
                if method=='eth_getTransactionByHash':
                    return dict(row,hash=TX,input=p['data'],value='0x0',nonce='0x8',gas=hex(150000),
                                chainId=hex(4663),maxFeePerGas=hex(101 if phase=='fee' else 100),
                                maxPriorityFeePerGas='0x0')
                if phase=='interrupt':
                    need(json.loads(local_file(journal))==known,'hash')
                    os._exit(73)
                log = {k:row[k] for k in ('blockHash','blockNumber','transactionIndex')}
                log.update(transactionHash=TX,address=p['to'],topics=[monitor.FEES_COLLECTED_TOPIC,
                           '0x'+format(7,'064x')],data='0x'+format(14,'064x')+format(3,'064x'),
                           logIndex='0x0',removed=False)
                return dict(row,transactionHash=TX,status='0x1',effectiveGasPrice=hex(price),
                            gasUsed=hex(gas),logs=[log])

        worker = monitor.Keeper(cfg,rpc=Reads())
        need(not worker.live and worker._v12 and worker.confirmations==12,'live_or_unbound')
        if phase=='prepare':
            need(worker.state==original and worker.poll_pending(),'pending')
        elif phase in ('sender','fee'):
            try:
                worker.resolve_pending(TX)
            except RpcError as err:
                need('Pending transaction identity mismatch' in str(err) and worker.state==original,'wrong_refusal')
            else:
                raise Stop('bad_identity')
        elif phase=='interrupt':
            need(worker.state==original,'prior_pending')
            worker.resolve_pending(TX)
            raise Stop('crash_missing')
        elif phase=='fork':
            need(worker.state==known,'known_hash')
            try:
                worker.poll_pending()
            except RpcError as err:
                need('block changed before checkpoint' in str(err) and worker.state==known,'fork_charge')
            else:
                raise Stop('fork_accepted')
        elif phase=='settle':
            need(worker.state==known,'pending_missing')
            worker.run_cycle()
            need(worker.state==expected==json.loads(local_file(journal)),'wrong_settlement')
        elif phase=='restart':
            need(worker.state==expected and not worker.poll_pending(),'reprocessed')
            current, new_pin = recovery.backup(cfgfile,root/'postcheck',working_directory=root/'work')
            need(current['pending_summary']==recovery._summary(expected),'new_backup')
            recovery.verify(root/'postcheck',new_pin,cfgfile,max_age_seconds=900,
                            minimum_created_at=created,minimum_next_nonce=9)
            need(local_file(root/'postcheck/journal.json')==first,'backup_changed')
        else:
            raise Stop('phase')
        need(phase=='settle' or local_file(journal)==first,'unexpected_change')
        need(all(Path(mod.__file__).resolve().is_relative_to(root/'release') for n,mod in sys.modules.items()
                 if n.split('.')[0] in ('zzz_ops','keeper')), 'wrong_source')
    finally:
        gate.__exit__(None,None,None)

def run(args):
    need(sys.platform=='linux' and os.geteuid()==os.getuid()!=0 and sys.flags.isolated
         and sys.flags.no_site and sys.flags.dont_write_bytecode,'environment')
    root = Path.cwd()
    here = Path(__file__).resolve()
    need(here==root/NAME and root.parent==Path('/tmp') and
         re.fullmatch(r'popl-kpos42\.[a-zA-Z0-9_-]+',root.name) and root.stat().st_uid==os.getuid()
         and stat.S_IMODE(root.stat().st_mode)==0o700,'root')
    need({p.name for p in root.iterdir()}=={NAME,'kit.json'},'fresh_directory')
    os.umask(0o077)
    signal.alarm(160)
    receiver = digest(local_file(here))
    original = local_file(root/'kit.json')
    files = reviewed(original,args.sha256,args.fence_sha256,receiver)
    created = json.loads(files['package/manifest.json'])['created_at']
    initial = clock(created)
    need(initial<=180,'late_start')
    for key,body in files.items():
        path = root/key
        path.parent.mkdir(parents=True,mode=0o700,exist_ok=True)
        write(path,body)
    (root/'work').mkdir(mode=0o700)
    sys.path.insert(0,str(root/'release'))

    def audit(event, params):
        if event.startswith(('subprocess.', 'os.exec', 'os.spawn')) or event in (
                'os.system','socket.bind','socket.connect','socket.sendto','socket.getaddrinfo'):
            raise Stop('external')
    sys.addaudithook(audit)
    from zzz_ops.state import process_lock

    def phase(name):
        pid = os.fork()
        if not pid:
            signal.alarm(60)
            try:
                process(root,files,name)
            except Exception as exc:
                detail = str(exc) if type(exc) is Stop else type(exc).__name__
                if not re.fullmatch('[a-zA-Z_]{1,60}',detail):
                    detail='input'
                os.write(2, ('RC1 '+name+' '+detail+'\n').encode())
                os._exit(1)
            os._exit(0)
        child,status = os.waitpid(pid,0)
        need(child==pid and os.waitstatus_to_exitcode(status)==(73 if name=='interrupt' else 0),name)

    lock = root/'work/unused.lock'
    with process_lock(lock):
        inode = lock.stat().st_ino
        phase('contended')
    need(not (root/'work/journal.json').exists(),'lock_failed')
    for stage in ('prepare','sender','fee','interrupt','fork','settle','restart'):
        phase(stage)
        need(lock.stat().st_ino==inode and stat.S_IMODE(lock.stat().st_mode)==0o600,'lock_inode')
    need(all(local_file(root/name)==data for name,data in files.items()) and original==local_file(root/'kit.json')
         and local_file(root/'postcheck/journal.json')==local_file(root/'work/journal.json'),'retention')
    elapsed = clock(created)
    need(elapsed>=initial,'clock_retreat')
    return dict(schema=1, lab='RC1 synthetic keeper POSIX', receiver=receiver, input_sha256=args.sha256,
        source_count=38, manifest=MANIFEST, keeper_sources=SOURCES, python=list(sys.version_info[:3]),
        initial_age=initial, final_age=elapsed, workers=8, stock_lock_exclusion=True,
        unchanged_lock_inode=True, signal_free_exit=73, wrong_sender_refused=True, fee_change_refused=True,
        saved_hash_preserved=True, late_reorg_refused=True, fee_wei=3200000, final_spend_wei=3212345,
        next_nonce=9, matching_postcheck=True, submission_enabled=False, submitted_transactions=0,
        production_approved=False, deployment=False, sealing=False,
        scope='Synthetic pending journal, RPC, fees and stop witness. Isolated Linux stock lock, worker and '
              'backup checks. No independent signer fencing, host-loss, live service or provider qualification.')


if __name__=='__main__':
    parser = ArgumentParser(allow_abbrev=False)
    parser.add_argument('--sha256',required=True)
    parser.add_argument('--fence-sha256',required=True)
    try:
        with contextlib.redirect_stderr(io.StringIO()),contextlib.redirect_stdout(io.StringIO()):
            output = run(parser.parse_args())
    except Exception as exc:
        print('RC1 POSIX refusal',str(exc) if type(exc) is Stop else type(exc).__name__)
        sys.exit(1)
    print(json.dumps(output,sort_keys=True,separators=(',',':')))
