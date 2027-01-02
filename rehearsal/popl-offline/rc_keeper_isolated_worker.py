"""Private synthetic RC1 reconstruction worker. Deny external file I/O and network.
The Python audit hook is a tripwire for this controlled code, not an OS sandbox.
"""
from collections import Counter
import contextlib
from datetime import datetime, timezone
from hashlib import sha256
import io
import json
import os
from pathlib import Path
import re
import sys
import time

ROOT = Path(__file__).resolve().parent
RELEASE = ROOT/'release'
WORK = ROOT/'runtime'
POST = ROOT/'postcheck'
BASE = Path(sys.base_prefix).resolve()
MANIFEST = '827a15c00977dcdff18c340463ef45a5789e57fca89e852f39017c88191e1670'
SOURCES = '56a71ced9f97ad821db0c7d67f72ccc42aeb05ee8950c0c141d964fd0eaefc71'
CALLS = Counter()
BLOCKED = Counter()
TX = '0x'+'68'*32


class Stop(Exception):
    """Fixed diagnostic only."""


def need(valid, code):
    if not valid:
        raise Stop(code)


def audit(name, args):
    def deny(kind):
        BLOCKED[kind] += 1
        raise PermissionError('synthetic lab boundary')
    if name.startswith(('socket.', 'subprocess.', 'os.exec', 'os.spawn')) or name in ('os.system','os.chdir'):
        deny('external')
    if name == 'open':
        item, mode, flags = args
        if isinstance(item,int):
            return
        path = Path(os.fsdecode(item)).resolve()
        mask = os.O_WRONLY|os.O_RDWR|os.O_APPEND|os.O_CREAT|os.O_TRUNC
        if flags & mask:
            if not any(path.is_relative_to(root) for root in (WORK,ROOT/'review',POST)):
                deny('write')
        elif not (path.is_relative_to(ROOT) or path.is_relative_to(BASE)):
            deny('read')
    if name in ('os.listdir','os.scandir') and args[0] is not None and not isinstance(args[0],int):
        path = Path(os.fsdecode(args[0])).resolve()
        if not (path.is_relative_to(ROOT) or path.is_relative_to(BASE)):
            deny('list')
    if name in ('os.rename','os.remove','os.mkdir','os.rmdir','os.chmod','os.link','os.symlink'):
        for entry in args[:2 if name in ('os.rename','os.link','os.symlink') else 1]:
            path = Path(os.fsdecode(entry)).resolve()
            if not any(path.is_relative_to(root) for root in (WORK,ROOT/'review',POST)):
                deny('mutate')


def checked(path, expected):
    need(path.is_file() and not path.is_symlink() and path.stat().st_nlink==1 and
         path.stat().st_size <= 1<<20,'inventory')
    raw = path.read_bytes()
    need(sha256(raw).hexdigest()==expected,'changed')
    return raw


def verify(kit_hash, fence_hash):
    index = json.loads(checked(ROOT/'index.json',kit_hash))
    fence = json.loads(checked(ROOT/'fence.json',fence_hash))
    need(fence==dict(kit=kit_hash,nonce=8,synthetic_only=True,stopped=True),'fence')
    files = index['files']
    need({p.relative_to(ROOT).as_posix() for p in ROOT.rglob('*')
          if p.parts[len(ROOT.parts)] not in ('runtime','review','postcheck') and p.is_file()}
         == set(files)|{'index.json','fence.json'}, 'inventory')
    for key,pin in files.items():
        path = ROOT/key
        need(path.resolve()==path and path.is_relative_to(ROOT),'inventory')
        checked(path,pin)
    manifest = json.loads(checked(RELEASE/'release/popl.json',MANIFEST))
    sources = {n[8:]:pin for n,pin in files.items() if n.startswith('release/') and n!='release/release/popl.json'}
    need(len(sources)==38 and sha256(json.dumps(sources,sort_keys=True,separators=(',',':')).encode()).hexdigest()
         == SOURCES == manifest['keeper_sha256'] and
         all(manifest['service_sha256'][name]==pin for name,pin in sources.items()),'sources')
    return index


def lock():
    # The Windows exercise checks actual local exclusion and kernel release
    # after child termination. The stock POSIX keeper lock remains separate.
    import msvcrt
    handle = (WORK/'lab.lock').open('r+b')
    try:
        msvcrt.locking(handle.fileno(),msvcrt.LK_NBLCK,1)
    except OSError:
        handle.close()
        raise Stop('busy') from None
    return handle


def execute(phase, kit_hash, fence_hash):
    need(sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode
         and not sys.flags.inspect and os.name=='nt' and Path.cwd()==WORK and
         all(Path(p).resolve().is_relative_to(BASE) for p in sys.path),'isolation')
    sys.addaudithook(audit)
    try:
        (ROOT.parent/'outside-tripwire').read_bytes()
    except PermissionError:
        pass
    need(BLOCKED=={'read':1},'tripwire')
    index = verify(kit_hash, fence_hash)
    with lock():
        sys.path.insert(0,str(RELEASE))
        from keeper import monitor, recovery_bundle as recovery, v12_profile
        from zzz_ops.abi import calldata
        from zzz_ops.rpc import RpcError
        need(v12_profile.source_hashes()==index['keeper'],'sources')
        cfgfile = ROOT/'unsigned.json'
        cfg = json.loads(cfgfile.read_bytes())
        need(cfg['reviewed_for_live_use'] is False and not {'keystore','password_file','rpc_url'} & set(cfg)
             and (cfg['state_path'],cfg['health_path'],cfg['lock_path']) ==
             ('journal.json','health.json','unused.lock'), 'private_config')
        package = ROOT/'package'
        pin = index['files']['package/manifest.json']
        options = dict(minimum_next_nonce=8,minimum_created_at=index['created'],max_age_seconds=900)
        recovery.verify(package,pin,cfgfile,**options)
        restored = ROOT/'review/keeper-state.json'
        journal = WORK/'journal.json'
        pending_pin = index['files']['package/journal.json']
        if phase=='prepare':
            need(not journal.exists(),'already_present')
            plan, digest = recovery.restore(package,pin,cfgfile,ROOT/'review',**options)
            checked(ROOT/'review/RESTORE_PLAN.json',digest)
            need(plan['manifest_sha256']==pin,'plan')
            with journal.open('xb') as f:
                f.write(checked(restored,pending_pin))
                f.flush()
                os.fsync(f.fileno())
        first = json.loads(checked(restored,pending_pin))
        need(first['pending']['hash'] is None and first['next_nonce']==8,'seed')
        stamp = index['inclusion']
        need(first['pending']['data']==calldata('collectFees(uint256,uint256)',7,stamp+180)
             and 0<=int(time.time())-stamp<600,'clock')
        known = dict(first,pending=dict(first['pending'],hash=TX))
        p = known['pending']
        price, used = 40, 80000
        day = datetime.fromtimestamp(stamp,timezone.utc).date().isoformat()
        fees = dict(first['spent'])
        fees[day] = fees.get(day,0)+price*used
        expected = dict(known,pending=None,next_nonce=9,spent=fees,
            receipt_anchor=dict(number=301,hash='0x'+'47'*32,timestamp=stamp,nonce=8),
            last=dict(first['last'],**{'harvest:7':stamp}),
            last_fee_observation=dict(transaction=TX,reported_price_wei=price,execution_price_wei=price,
                gas_used=used,l1_fee_wei=0,receipt_fee_policy='included',cost_wei=price*used))

        class Local:
            def __init__(self, mode):
                self.mode,self.seen = mode,0

            def call(self, method, params):
                CALLS[method] += 1
                if method=='eth_getBlockByNumber':
                    tag, full = params
                    height = 312 if tag=='latest' else int(tag,16)
                    need(full is False and height in (300,301,312),'header')
                    digest = {300:'34',301:'47',312:'50'}[height]
                    if height==301:
                        self.seen += 1
                        if self.mode=='fork' and self.seen==2:
                            digest = '98'
                    at = {300:first['receipt_anchor']['timestamp'],301:stamp,312:stamp+11}[height]
                    return dict(number=hex(height),timestamp=hex(at),hash='0x'+digest*32,baseFeePerGas=hex(price))
                need(params==[TX] and method in ('eth_getTransactionByHash','eth_getTransactionReceipt'),
                     'unexpected_rpc')
                row = dict(to=p['to'],blockHash='0x'+'47'*32,blockNumber=hex(301),transactionIndex='0x0',type='0x2')
                row['from'] = '0x'+'72'*20 if self.mode=='sender' else first['sender']
                if method=='eth_getTransactionByHash':
                    return dict(row,hash=TX,input=p['data'],value='0x0',nonce='0x8',gas=hex(150000),
                                chainId=hex(4663),maxFeePerGas=hex(101 if self.mode=='cap' else 100),
                                maxPriorityFeePerGas='0x0')
                if self.mode=='crash':
                    need(json.loads(journal.read_bytes())==known and BLOCKED=={'read':1}, 'intent not durable')
                    os._exit(73)
                log = {k:row[k] for k in ('blockHash','blockNumber','transactionIndex')}
                log.update(transactionHash=TX,address=p['to'],topics=[monitor.FEES_COLLECTED_TOPIC,
                           '0x'+format(7,'064x')],data='0x'+format(14,'064x')+format(3,'064x'),
                           logIndex='0x0',removed=False)
                return dict(row,transactionHash=TX,status='0x1',effectiveGasPrice=hex(price),
                            gasUsed=hex(used),logs=[log])

        instance = monitor.Keeper(cfg,rpc=Local(phase))
        need(not instance.live and instance._v12 and instance.confirmations==12,'writer')
        if phase=='prepare':
            need(instance.state==first and instance.poll_pending(),'pending')
            checked(journal,pending_pin)
        elif phase in ('sender','cap'):
            try:
                instance.resolve_pending(TX)
            except RpcError as exc:
                need('Pending transaction identity mismatch' in str(exc) and instance.state==first,'wrong failure')
            else:
                raise Stop('invalid_identity_accepted')
            checked(journal,pending_pin)
        elif phase=='crash':
            need(instance.state==first,'wrong_prior')
            instance.resolve_pending(TX)
            raise Stop('missing_crash')
        elif phase=='fork':
            before = journal.read_bytes()
            need(instance.state==known,'hash lost')
            try:
                instance.poll_pending()
            except RpcError as exc:
                need('block changed before checkpoint' in str(exc) and instance.state==known
                     and journal.read_bytes()==before, 'reorg')
            else:
                raise Stop('fork accepted')
        elif phase=='settle':
            need(instance.state==known,'before settlement')
            instance.run_cycle()
            need(instance.state==expected==json.loads(journal.read_bytes()),'settlement')
        elif phase=='confirm':
            before = journal.read_bytes()
            need(instance.state==expected and not instance.poll_pending() and journal.read_bytes()==before
                 and not CALLS['eth_getTransactionReceipt'],'duplicate recovery')
            # Keep all native backup outputs outside the journal's parent.
            need(not POST.is_relative_to(journal.parent) and not POST.exists(),'output overlap')
            current,digest = recovery.backup(cfgfile,POST,working_directory=WORK)
            need(current['pending_summary']==recovery._summary(expected),'backup')
            recovery.verify(POST,digest,cfgfile,minimum_created_at=index['created'],
                            minimum_next_nonce=9,max_age_seconds=900)
            need((POST/'journal.json').read_bytes()==before,'settled bytes')
        else:
            raise Stop('unexpected phase')
        need(BLOCKED=={'read':1} and all(Path(mod.__file__).resolve().is_relative_to(RELEASE)
             for n,mod in sys.modules.items() if n.split('.')[0] in ('zzz_ops','keeper')),'isolation')
        verify(kit_hash,fence_hash)
        return dict(phase=phase,read_calls=CALLS,outside_read_refused=True)


if __name__=='__main__':
    try:
        with contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
            result = execute(*sys.argv[1:])
    except Stop as exc:
        print(str(exc))
        sys.exit(2)
    except Exception as exc:
        print(type(exc).__name__)
        sys.exit(1)
    print(json.dumps(result,sort_keys=True))
