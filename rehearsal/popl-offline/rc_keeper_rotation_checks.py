"""Only isolated RC1 role change, receipt and sender boundaries. No network."""
from argparse import ArgumentParser
from collections import Counter
from contextlib import redirect_stdout, redirect_stderr
from copy import deepcopy
from hashlib import sha256
import io
import json
from pathlib import Path
import re
import runpy
import subprocess
import sys
import time
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
LAB = HERE.parents[1] / 'cache-popl-release-pub16/vault-rc1'
FIXTURE = '2cf7b81cdd9f9ba0c7c86eab3be0520f03fcd80ff76e51fc36aaa33ce5814381'
CHECKER = '5a935887c3126488b074b5ba7d4541caa3a89e96f5b672386c0019ff73255496'


def need(valid, message):
    if not valid:
        raise ValueError(message)


def sha(path):
    return sha256(path.read_bytes()).hexdigest()


def run(work):
    fixture, tool = HERE/'rc_kept.py', HERE/'rc_keeper_rotation.py'
    need(sha(fixture)==FIXTURE and sha(tool)==CHECKER, 'source changed')
    f, checked = runpy.run_path(str(fixture)), runpy.run_path(str(tool))
    cfg, _, template = f['fixture'](work)
    write = f['write']
    from keeper import monitor, recovery_bundle, v12_profile
    from zzz_ops.abi import calldata
    from zzz_ops.rpc import RpcError
    need(cfg['reviewed_for_live_use'] is False, 'unsigned')
    stamp, tx = f['DAY']+1, f['TX']
    old, new = cfg['sender'], '0x'+format(710721,'040x')
    vault, access = cfg['contracts']['vault'], cfg['contracts']['access']
    need(new not in cfg['contracts'].values() and old!=new, 'roles')
    model_time = stamp+15
    fence = sha256(b'synthetic fencing witness').hexdigest()
    a, b = [sha256(('fixture '+name).encode()).hexdigest() for name in ('first','second')]
    results, calls, refusals = [], Counter(), []

    def journal(folder, sender):
        return dict(cfg, state_path=str(folder/'journal.json'), sender=sender,
                    health_path=str(folder/'health.json'), lock_path=str(folder/'lock'))

    def projections(job, status, index):
        data = (calldata('collectFees(uint256,uint256)',7,stamp+60) if job=='harvest' else
                calldata('rebalance(uint256,uint128,uint256)',7,1,stamp+60))
        common = [301,'0x'+'47'*32]
        return dict(schema=1, chain_id=4663, source_sha256=a, fence_sha256=fence,
            confirmations=12, access=access, vault=vault, old=old, new=new, head=[312,'0x'+'50'*32],
            pending=[tx,8,data,150000,100],
            inclusion=common+[index,tx,old,vault,8,data,150000,100,0,0,status,80000,40,40,0,stamp],
            revocation=common+[1,'0x'+'42'*32,access,old,False],
            grant=common+[3,'0x'+'43'*32,access,new,True],
            old_status=[False,False,9,9], new_status=[True,True,0,0],
            buckets=[[i,'0x'+'00'*32,0,0,0,False] for i in (7,11,26,32)])

    def simulated(job, status, index):
        branch = work/(job+str(index))
        branch.mkdir(mode=0o700)
        profile = journal(branch, old)
        path = Path(profile['state_path'])
        proof = projections(job,status,index)
        initial = deepcopy(template)
        initial.update(confirmation_reset_v1={}, observed_adjustment_v3={
            '7':dict(identity='0x'+'27'*32, observed_at=stamp-300, last_checked_at=stamp-60,
                     next_check_at=stamp+180, execute_after=stamp-63)})
        initial['pending'].update(key=job+':7', hash=tx, data=proof['pending'][2], to=vault)
        write(path, initial)
        first = sha(path)

        class Reads(f['ReadOnly']):
            def __init__(self, mode):
                super().__init__(initial)
                self.mode = mode

            def call(self, method, params):
                calls[method] += 1
                if method=='eth_chainId':
                    need(self.mode=='next', 'fresh role check before pending')
                    raise RpcError('provider down before fresh work')
                if self.mode=='missing' and method=='eth_getTransactionReceipt':
                    raise RpcError('lost primary')
                need(method in {'eth_getBlockByNumber','eth_getTransactionByHash','eth_getTransactionReceipt'},
                     'unexpected role check or submission')
                result = super().call(method,params)
                if method=='eth_getBlockByNumber':
                    if params[0]=='latest':
                        result['timestamp'] = hex(model_time)
                    return result
                result['transactionIndex'] = hex(index)
                if method=='eth_getTransactionByHash':
                    if self.mode=='conflict':
                        result['transactionIndex'] = hex(3-index)
                    return result
                result.update(status=hex(status))
                if status:
                    event = {k:result[k] for k in ('blockHash','blockNumber','transactionIndex','transactionHash')}
                    event.update(address=vault,topics=[monitor.FEES_COLLECTED_TOPIC,'0x'+format(7,'064x')],
                                 data='0x'+format(14,'064x')+format(18,'064x'),logIndex='0x6',removed=False)
                    result['logs'] = [event]
                return result

        for mode in ('missing','conflict'):
            instance = monitor.Keeper(profile,rpc=Reads(mode))
            instance.run_cycle()
            need(json.loads(Path(profile['health_path']).read_bytes())['status']=='error' and
                 not instance.live and instance.state==initial and first==sha(path), 'pending loss')
        try:
            monitor.Keeper(journal(branch,new),rpc=Reads('wrong'))
        except recovery_bundle.RecoveryRefusal as exc:
            need(exc.code=='journal_envelope' and sha(path)==first, 'wrong sender denial')
        else:
            raise ValueError('accepted foreign sender')
        summary = checked['compare'](proof,dict(proof,source_sha256=b),fence)
        k = monitor.Keeper(profile,rpc=Reads('resolved'))
        k.run_cycle()
        settled = sha(path)
        exact = deepcopy(initial)
        exact.update(next_nonce=9, pending=None,
            receipt_anchor=dict(number=301, hash='0x'+'47'*32, timestamp=stamp, nonce=8),
            last_fee_observation=dict(transaction=tx,reported_price_wei=40,execution_price_wei=40,
                gas_used=80000,l1_fee_wei=0,receipt_fee_policy='included',cost_wei=3200000))
        exact['spent'][f['TODAY']] = 3200000
        if status:
            exact['last'][job+':7'] = stamp
            exact['last']['harvest:7'] = stamp
        else:
            exact['retry_after'][job+':7'] = stamp+3600
            exact['confirmation_reset_v1']['7'] = True
            exact['observed_adjustment_v3'].clear()
        need(k.state==exact and summary['old_cost_wei']==3200000 and summary['old_spend_day']==f['TODAY'],
             'receipt or fee drift')
        # Simulate another loss on a fresh binding read. It cannot change
        # the charge even if the keeper records a conservative reset.
        k = monitor.Keeper(profile,rpc=Reads('next'))
        k.run_cycle()
        need(json.loads(Path(profile['health_path']).read_bytes())['status']=='error'
             and k.state['spent']==exact['spent'] and k.state['pending'] is None and
             k.state['next_nonce']==9 and k.state['receipt_anchor']==exact['receipt_anchor'] and
             k.state['last_fee_observation']==exact['last_fee_observation'], 'post-recovery rollover')
        results.append(dict(action=job,index=index,paid=bool(status),old_sender_charge=3200000,
            settled_digest=settled, before_revocation=index<1, unknown_role_after_settlement=True,
            prior_failures_unchanged=True, cross_sender_refused=True))

    with patch.object(time,'time',return_value=model_time):
        for row in [('rebalance',1,0),('rebalance',0,2),('harvest',1,2)]:
            simulated(*row)

    # Construct only an isolated new-sender journal. No public sender
    # initialization, old observation, spend, retry or jitter state.
    folder = work/'new'
    folder.mkdir(mode=0o700)
    new_cfg = journal(folder,new)
    marker = v12_profile.keeper_identity(new_cfg)
    need(marker!=template['v12_identity'], 'sender identity collision')
    fresh = {k:template[k] for k in ('chain_id','contracts','accounting_model','accounting_version',
                                     'fee_intake_version','execution_price_version')}
    fresh.update(v12_identity=marker, sender=new, receipt_anchor=None, pending=None, next_nonce=0,
                 last={}, spent={}, retry_after={}, bucket_cursor=0)
    path = Path(new_cfg['state_path'])
    write(path,fresh)

    class Replacement:
        def eth_call(self, target, data):
            need(target==cfg['contracts']['strategy'] and data==calldata('rangeUpdatePending(uint256)',7),
                 'unexpected fresh getter')
            return '0x'+'00'*32

        def call(self, method, params):
            raise ValueError('unexpected RPC')

    def overdue(k):
        return k._confirmed_rebalance_due(7,'ordinary',model_time,force=True)

    k = monitor.Keeper(new_cfg,rpc=Replacement())
    # Inject a previously decoded observation at the keeper scheduling
    # boundary. Its old 600-second window must never arm the new sender.
    sample = dict(block_timestamp=model_time,observation_identity='0x'+'27'*32,
                  first_seen=model_time-720,last_seen=model_time-12,ready=True)
    with patch.object(k.rebalance_confirmation,'status',return_value=sample) as reader:
        need(not overdue(k) and reader.call_count==1 and k._rebalance_reset_due==7,'stale window reused')
    fresh['confirmation_reset_v1'] = {'7':True}
    need(k.state==fresh and json.loads(path.read_bytes())==fresh,'replacement inherited history')
    k = monitor.Keeper(new_cfg,rpc=Replacement())
    need(not overdue(k) and k._rebalance_reset_due==7 and k.state==fresh,'lost reset on restart')

    base = projections('rebalance',1,0)
    def invalid(label, key, slot, value, *, divergent=False):
        first,second = deepcopy(base),dict(deepcopy(base),source_sha256=b)
        for obj in [second] if divergent else [first,second]:
            if slot is None:
                obj[key] = value
            else:
                obj[key][slot] = value
        try:
            checked['compare'](first,second,fence)
        except (checked['Hold'],ValueError):
            refusals.append(label)
            return
        raise ValueError('accepted '+label)

    invalid('provider disagrees on fee','inclusion',13,79000,divergent=True)
    invalid('provider disagrees on order','inclusion',2,2,divergent=True)
    invalid('same source','source_sha256',None,a,divergent=True)
    invalid('other fence','fence_sha256',None,a)
    invalid('paid protected call after revocation','inclusion',2,2)
    invalid('same block hash differs','inclusion',1,'0x'+'12'*32)
    invalid('unconfirmed grant','grant',0,302)
    invalid('reused transaction index','grant',2,0)
    invalid('used replacement','new_status',2,1)
    invalid('replacement pending','new_status',3,1)
    invalid('stale sender pending','old_status',3,10)
    invalid('revoked but still mapped','old_status',0,True)
    invalid('hidden grant','new_status',1,False)
    invalid('unaccounted fees','inclusion',16,1)
    invalid('different reviewed hash','pending',0,'0x'+'77'*32)
    invalid('foreign sender','inclusion',4,new)
    invalid('too little depth','confirmations',None,11)
    invalid('last bucket stale observation','buckets',3,[32,'0x'+'11'*32,4,8,1,True])
    invalid('duplicate bucket','buckets',2,base['buckets'][1])
    invalid('missing bucket','buckets',None,base['buckets'][1:])

    def invoke(first, second, witness, expected):
        command = [sys.executable,'-I','-B',str(tool),'--capsule',str(f['CAPSULE']),
                   '--first',str(first),'--first-sha256',sha(first),'--second',str(second),
                   '--second-sha256',sha(second),'--fence-sha256',witness]
        result = subprocess.run(command,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=60)
        need(result.returncode == expected,'CLI code '+str(expected))
        if expected != 1:
            need(json.loads(result.stdout)['restart_authorized'] is False,'authorization')
        return result.returncode
    source_a,source_b = work/'A.json',work/'B.json'
    write(source_a,base)
    write(source_b,dict(base,source_sha256=b))
    cli = [invoke(source_a,source_b,fence,0),invoke(source_a,source_b,a,2),invoke(source_a,source_b,'',1)]
    need(all(Path(mod.__file__).resolve().is_relative_to(f['CAPSULE']) for name,mod in sys.modules.items()
             if name.split('.')[0] in ('keeper','zzz_ops')), 'unexpected source')
    write(work/'result.json',dict(script=sha(Path(__file__)), checker=CHECKER,fixture=FIXTURE,
          loader=f['HELPER'],proof_loader=checked['LOADER'],sources=f['SOURCES'],
          manifest=sha(f['CAPSULE']/'release/popl.json'),cases=results,reads=dict(calls),
          refused=refusals,cli=cli, replacement_nonce=0,replacement_spend=0,
          replacement_reset_persisted=True,submitted_transactions=0,deployment=False,
          sealing=False,production_approved=False,
          scope='Synthetic Windows RC1 role, read and fee projections. Actual unsigned keeper and source '
                'checks. Replacement scheduling given a decoded prior observation. No signer, host fencing, '
                'real key change, provider, public activity, new sender initialization or live role proof.'))


def review_delta(work):
    """Only controls added by the second pass. Keep the prior execution distinct."""
    prior = LAB/'krot41a'
    pins = {
        'A.json': '9dea918f625ecbf70c60c7c571ec194f1883cd6b6da1e3e85ebe6adfba296950',
        'B.json': '0b20c51d5ffa7ddf41f1784325602bc365e9a4c7a1144d591b40f7a66aa7d4ce',
        'result.json': '4488c6b2ec056cb30128ca2857b532a513efbfe7ca88cd9cc693b851cb5b4485',
    }
    need(all(sha(prior/f)==pin for f,pin in pins.items()), 'prior synthetic fixture')
    tool = HERE/'rc_keeper_rotation.py'
    loader = HERE/'rc_proof.py'
    need(sha(tool)==CHECKER and sha(loader)=='75afd5b0c2bd5371207e240a8a9995049a544832f83e248133983fb22e51a737',
         'source pins')
    checked = runpy.run_path(str(tool))
    drop = runpy.run_path(str(loader))['load'](LAB/'assembled')
    from zzz_ops.abi import calldata
    pairs = [drop.decode((prior/f).read_bytes(),1<<20) for f in ('A.json','B.json')]
    receipt = json.loads((prior/'result.json').read_bytes())
    passed, held = [], []

    def case(name, reason=None, *, status=1, job='rebalance', offset=60, minimum=1, index=0,
             gas=150000, cap=100, alias=None):
        left,right = deepcopy(pairs)
        for obj in (left,right):
            row = obj['inclusion']
            deadline = row[17]+offset
            call = (calldata('rebalance(uint256,uint128,uint256)',7,minimum,deadline) if job=='rebalance'
                    else calldata('collectFees(uint256,uint256)',7,deadline))
            row[2],row[7],row[8],row[9],row[12],row[13] = index,call,gas,cap,status,min(80000,gas)
            obj['pending'][2:] = [call,gas,cap]
            if alias=='first':
                obj['fence_sha256'] = left['source_sha256']
            if alias=='second':
                obj['fence_sha256'] = right['source_sha256']
            if alias=='block':
                obj['revocation'][3] = row[1]
        try:
            result = checked['compare'](left,right,left['fence_sha256'])
        except checked['Hold'] as exc:
            need(reason and str(exc)==reason,name)
            held.append(name)
        else:
            need(reason is None and result['result']=='projections_match' and
                 result['old_cost_wei']==min(80000,gas)*40 and result['success'] is bool(status),name)
            passed.append(name)

    case('fence reused from first','fence_is_source',alias='first')
    case('fence reused from second','fence_is_source',alias='second')
    case('header used as transaction','transaction_header_alias',alias='block')
    case('later revert requires reconciliation','old_transaction_after_grant',status=0,index=4)
    case('later public success requires reconciliation','old_transaction_after_grant',job='harvest',index=4)
    case('successful zero minimum','zero_minimum_success',minimum=0)
    case('paid zero minimum revert',status=0,minimum=0)
    case('last valid second',offset=600)
    case('first valid second',offset=0)
    case('too early for successful harvest','invalid_success_deadline',offset=601,job='harvest')
    case('too early for successful rebalance','invalid_success_deadline',offset=601)
    case('expired transaction paid gas',offset=-1,status=0)
    case('below review gas range','outside_reviewed_gas_bounds',gas=20999)
    case('above review gas range','outside_reviewed_gas_bounds',gas=24000001)
    case('maximum fee exceeds uint256','outside_reviewed_gas_bounds',cap=(1<<256)-1)
    case('upper gas boundary',gas=24000000)
    need(all(sha(prior/f)==pin for f,pin in pins.items()), 'prior evidence changed')
    payload = dict(script=sha(Path(__file__)), checker=CHECKER, proof_loader=sha(loader),
        manifest=receipt['manifest'], original_receipt=pins['result.json'], prior_checker=receipt['checker'],
        prior_runner=receipt['script'], passed=passed, held=held, deployment=False, sealing=False,
        production_approved=False, submitted_transactions=0,
        scope='Additional offline paired projection controls only. Original execution and CLI checks retained '
              'under earlier pins. A held payment can still incur fees and requires independent reconciliation.')
    with (work/'result.json').open('xb') as f:
        f.write((json.dumps(payload,sort_keys=True,indent=2)+'\n').encode())


if __name__ == '__main__':
    cli = ArgumentParser(allow_abbrev=False)
    cli.add_argument('--output', type=Path, required=True)
    cli.add_argument('--review-delta', action='store_true')
    args = cli.parse_args()
    target = args.output
    need(sys.flags.isolated and sys.dont_write_bytecode and target.absolute()==target.resolve() and
         target.resolve().parent==LAB and re.fullmatch('krot41[a-z0-9-]+',target.name),'scratch only')
    target.mkdir(mode=0o700)
    with redirect_stderr(io.StringIO()), redirect_stdout(io.StringIO()):
        (review_delta if args.review_delta else run)(target.resolve())
    print('RC1 isolated rotation and provider continuity checked.')
