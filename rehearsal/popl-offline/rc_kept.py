"""Private synthetic RC1 reset recovery with two source-identical keeper releases.

No network, key or live journal. Captured state is immutable. Recovery changes
a scratch copy only, after reading the restored state with the actual keeper.
"""
import argparse
from collections import Counter
import contextlib
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import io
import json
from pathlib import Path
import re
import runpy
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
LAB = ROOT / 'cache-popl-release-pub16/vault-rc1'
CAPSULE = LAB / 'assembled'
OLD = LAB.parent / 'rebuild/assembled'
HELPER = '1affee5f57d773928dc3fac70de60fc034fd1be1d954128ea6045d27f47b791b'
GRAPH = '496c8f23f0b07b920409358f6e6bc6d702caacd950238ab2742677b0b82ba026'
INTEGRATION = 'd49247e86bc8f63ae81e0f6bd57cc5e2dea909e28e4d0a04e6236f10e98c224f'
SOURCES = '56a71ced9f97ad821db0c7d67f72ccc42aeb05ee8950c0c141d964fd0eaefc71'
# Model a receipt crossing UTC midnight, including a rejected final header.
NOW = int(datetime.now(timezone.utc).timestamp())
DAY = (NOW-12) // 86400 * 86400
TODAY = datetime.fromtimestamp(DAY,timezone.utc).date().isoformat()
YESTERDAY = datetime.fromtimestamp(DAY-1,timezone.utc).date().isoformat()
TX = '0x'+'68'*32


def check(ok, label):
    if not ok:
        raise ValueError(label)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(path, value):
    with path.open('xb') as f:
        f.write((json.dumps(value, indent=2, sort_keys=True)+'\n').encode())
    path.chmod(0o600)


def fixture(output):
    helper = HERE / 'vault_rc_review.py'
    check(sha(helper)==HELPER, 'loader')
    mod = runpy.run_path(str(helper))
    D = mod['load'](CAPSULE)
    from keeper import v12_profile as keeper
    from zzz_ops.abi import calldata
    old_manifest = OLD/'release/popl.json'
    check(sha(old_manifest)==mod['PRIOR'], 'reference manifest')
    old_pins = json.loads(old_manifest.read_bytes())['service_sha256']
    sources = keeper.source_hashes()
    check(len(sources)==38 and D.sha(D.canonical(sources))==SOURCES and
          all(sha(OLD/k)==old_pins[k]==v for k,v in sources.items()), 'source identity')
    graph = json.loads(mod['pinned'](LAB/'config23c/graph.json',GRAPH))
    prior = json.loads(mod['pinned'](ROOT/'evidence/v12-guard-graph-20261213/POPULATION.json',
                                     mod['CASES']['population']))['runtime_keccak']
    projected = json.loads(mod['pinned'](LAB/'integration2.json',INTEGRATION))
    base = graph['policy_plan']
    roles = graph['contracts'] | base['contracts']
    mapping = {'principal_exit':'migration','idle_compounding_budget':'migration_budget'}
    pins = {k:roles[mapping.get(k,k)]['runtime_keccak256'] for k in (*keeper.ROLES,'idle_compounding_budget')}
    check([k for k in prior if roles[k]['runtime_keccak256']!=prior[k]]==['vault'] and
          pins['vault']==projected['synthetic_vault_keccak256'], 'Vault only')
    runtime = output/'runtime'
    runtime.mkdir(mode=0o700)
    cfg = dict(keeper.REQUIRED,chain_id=4663,confirmations=12,interval_seconds=240,
               sender=base['lp_rewards']['keeper'],reviewed_for_live_use=False,
               state_path=str(runtime/'state.json'),lock_path=str(runtime/'lock'),health_path=str(runtime/'health'),
               contracts={k:roles[mapping.get(k,k)]['address'] for k in keeper.ROLES},code_hashes=pins,
               idle_compounding_budget=roles['migration_budget']['address'],maintenance={'compound':False},
               submission_fee_profile=2,receipt_fee_policy='included')
    previous = deepcopy(cfg)
    previous['code_hashes']['vault'] = prior['vault']
    marker = keeper.keeper_identity(cfg)
    check(keeper.keeper_identity(previous)!=marker,'identity collision')
    state = dict(chain_id=4663,sender=cfg['sender'],contracts=cfg['contracts'],accounting_model='shared-pools-v2',
                 accounting_version=7,fee_intake_version=1,execution_price_version=1,v12_identity=marker,
                 receipt_anchor=dict(number=300,hash='0x'+'34'*32,timestamp=DAY-100,nonce=7),
                 next_nonce=8,last={'harvest:7':DAY-140},spent={YESTERDAY:12345},retry_after={'harvest:8':DAY+32},
                 confirmation_reset_v1={'7':True},adjustment_jitter_last_v3={'7':237},bucket_cursor=1,
                 pending=dict(key='rebalance_reset:7',nonce=8,day=YESTERDAY,hash=None,
                              to=cfg['contracts']['rebalance_confirmation'],value=0,
                              data=calldata('resetObservation(uint256)',7),
                              fee_review=dict(schema=2,gas_limit=150000,max_fee_per_gas=100,
                                              maximum_cost_wei=15000000,l1_fee_allowance_wei=0,
                                              execution_fee_model='eip1559_zero_tip',receipt_fee_policy='included')))
    return cfg, previous, state


def recover(action, cfg, args, expected=None):
    cmd = [sys.executable,'-I','-B',str(CAPSULE/'scripts/keeper-recovery.py'),action,'--config',str(cfg)]
    proc = subprocess.run(cmd+list(map(str,args)),capture_output=True,timeout=80)
    if expected:
        check(proc.returncode==1 and ('('+expected+')').encode() in proc.stderr,action+' refusal '+expected)
        return
    check(proc.returncode==0,action+' failed')
    return re.search(rb'SHA-256: ([0-9a-f]{64})',proc.stdout)[1].decode()


class ReadOnly:
    def __init__(self, state):
        self.sender = state['sender']
        self.p = state['pending']
        self.calls = Counter()
        self.mode = 'absent'
        self.headers = 0

    def call(self, method, params):
        self.calls[method] += 1
        pending = self.p
        if method=='eth_getBlockByNumber':
            check(params[1] is False,'full block requested')
            height = 312 if params[0]=='latest' else int(params[0],16)
            digest = {300:'34',301:'47',312:'50'}[height]
            if height==301:
                self.headers += 1
                if self.headers==2 and self.mode=='reorg':
                    digest = '98'
            stamp = {300:DAY-100,301:DAY+1,312:NOW}[height]
            return dict(number=hex(height),timestamp=hex(stamp),hash='0x'+digest*32,baseFeePerGas=hex(40))
        check(params==[TX], 'wrong transaction')
        fields = {'from':self.sender,'to':pending['to'],'blockHash':'0x'+'47'*32,
                  'blockNumber':hex(301),'transactionIndex':'0x0','type':'0x2'}
        if method=='eth_getTransactionByHash':
            return dict(fields,hash=TX,input=pending['data'],value='0x0',nonce='0x8',gas=hex(150000),chainId=hex(4663),
                        maxFeePerGas=hex(101 if self.mode=='wrong_fee' else 100),maxPriorityFeePerGas='0x0')
        check(method=='eth_getTransactionReceipt','non-read RPC')
        if self.mode=='absent':
            return None
        return dict(fields,transactionHash=TX,status='0x1',effectiveGasPrice=hex(40),gasUsed=hex(80000),logs=[])


def run(output):
    output.mkdir(mode=0o700)
    cfg, old, state = fixture(output)
    from keeper import monitor, recovery_bundle
    from zzz_ops.rpc import RpcError
    paths = [output/'rc1.json',output/'old-pin.json',Path(cfg['state_path'])]
    for path, obj in zip(paths,[cfg,old,state],strict=True):
        write(path,obj)
    original, stale, journal = paths
    pack = output/'backup'
    restored = output/'restored'
    backup_args = ['--working-directory',output,'--output',pack]
    digest = recover('backup',original,backup_args)
    check(digest==sha(pack/'manifest.json') and journal.read_bytes()==(pack/'journal.json').read_bytes(),
          'initial backup')
    immutable = {path:sha(path) for path in [*paths,*pack.iterdir()]}
    manifest = json.loads((pack/'manifest.json').read_bytes())
    check(manifest['identity']['v12_identity']==state['v12_identity'] and
          set(p.name for p in pack.iterdir())=={'journal.json','manifest.json'} and
          all(manifest[key] is val for key,val in recovery_bundle.FLAGS.items()), 'package contents')
    verify_args = ['--bundle',pack,'--manifest-sha256',digest,'--max-age-seconds',3600,
                   '--minimum-created-at',manifest['created_at'],'--minimum-next-nonce',8]
    recover('verify',stale,verify_args,'config_identity')
    recover('restore',stale,verify_args+['--output',output/'rejected'],'config_identity')
    check(not (output/'rejected').exists(),'wrong release published state')
    check(recover('verify',original,verify_args)==digest,'original manifest')
    plan = recover('restore',original,verify_args+['--output',restored])
    fresh = restored/'keeper-state.json'
    check(fresh.read_bytes()==journal.read_bytes() and plan==sha(restored/'RESTORE_PLAN.json'),'restore')
    immutable.update({path:sha(path) for path in restored.iterdir()})
    scratch = output/'restart'
    scratch.mkdir(mode=0o700)
    target = scratch/'state.json'
    with target.open('xb') as f:
        f.write(fresh.read_bytes())
    target.chmod(0o600)
    new = dict(cfg,state_path=str(target),lock_path=str(scratch/'new.lock'),health_path=str(scratch/'new.health'))
    rpc = ReadOnly(state)
    try:
        monitor.Keeper(dict(new,code_hashes=old['code_hashes']),rpc=rpc)
    except recovery_bundle.RecoveryRefusal as exc:
        check(exc.code=='journal_envelope' and not rpc.calls, 'wrong rejection stage')
    else:
        raise ValueError('accepted stale journal')
    def start():
        return monitor.Keeper(new,rpc=rpc)
    k = start()
    check(k.state==state and k.poll_pending() and sha(target)==immutable[journal], 'missing hash')
    rpc.mode = 'wrong_fee'
    try:
        k.resolve_pending(TX)
    except RpcError as exc:
        check('Pending transaction identity mismatch' in str(exc) and
              sha(target)==immutable[journal] and k.state==state,'fee mutation')
    else:
        raise ValueError('fee change')
    rpc.mode = 'absent'
    k.resolve_pending(TX)
    hashed = sha(target)
    check(hashed!=immutable[journal] and k.state['pending']['hash']==TX,'saved hash')
    k = start()
    rpc.mode = 'reorg'
    try:
        k.poll_pending()
    except RpcError as exc:
        check('block changed before checkpoint' in str(exc) and sha(target)==hashed and
              k.state['spent']==state['spent'], 'final receipt reorg')
    else:
        raise ValueError('late reorg')
    rpc.mode = 'confirmed'
    k = start()
    check(k.poll_pending() is False, 'did not settle')
    settled = sha(target)
    k = start()
    check(k.poll_pending() is False and sha(target)==settled and k.state['pending'] is None and
          k.state['next_nonce']==9 and k.state['spent']=={YESTERDAY:12345,TODAY:3200000} and
          k.state['confirmation_reset_v1']=={} and k.state['confirmation_clear_v1']['7']==dict(
              number=301,hash='0x'+'47'*32,timestamp=DAY+1,nonce=8,awaiting_healthy_read=True) and
          k.state['adjustment_jitter_last_v3']==state['adjustment_jitter_last_v3'] and
          k.state['retry_after']==state['retry_after'] and k.state['last']['harvest:7']==DAY-140 and
          k.state['last']['rebalance_reset:7']==DAY+1, 'settled state')
    check(all(sha(path)==digest for path,digest in immutable.items()),'original files changed')
    check(all(Path(mod.__file__).resolve().is_relative_to(CAPSULE) for name,mod in sys.modules.items()
              if name.split('.')[0] in ('keeper','zzz_ops')),'imported source')
    result = dict(script=sha(Path(__file__)),manifest=sha(CAPSULE/'release/popl.json'),loader=HELPER,
        graph=GRAPH,projection=INTEGRATION,keeper_sources=SOURCES,source_count=38,
        same_keeper_sources_as_reference=True,identical_addresses_different_vault_identity=True,
        backup_manifest=digest,restore_plan=plan,original_sha256=immutable[journal],
        exact_backup_and_restore=True,hash_saved_sha256=hashed,settled_sha256=settled,
        stale_vault_refused=['verify','restore','keeper_load_before_rpc'],retained_original_files=len(immutable),
        rejected_fee_change=True,late_reorg_preserved=True,read_calls=dict(rpc.calls),
        settled_once=True,attempt_nonce=8,next_nonce=9,wait_for_healthy_read=True,
        daily_spend_wei=k.state['spent'],prior_jitter_preserved_seconds=237,submitted_transactions=0,
        production_approved=False,sealing=False,deployment=False,service_adopted=False,
        scope='Offline RC1 CLI and unsigned Keeper on private Windows files. Synthetic receipt data, fees, state, and sender. No operating provider, signer, new host, timer, service or restart qualification.')
    write(output/'result.json',result)


if __name__=='__main__':
    parser = argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument('--output',type=Path,required=True)
    opts = parser.parse_args()
    check(sys.flags.isolated and sys.dont_write_bytecode and opts.output.absolute()==opts.output.resolve() and
          opts.output.resolve().parent==LAB and re.fullmatch(r'keeper25[a-z0-9-]*',opts.output.name),'private lab')
    with contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
        run(opts.output.resolve())
    print('RC1 isolated pending recovery verified.')
