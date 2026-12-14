"""V12 pool/reference divergence with genuine policy reads and unsigned keeper scheduling.

Only a new PID-checked loopback child can answer reads. The Anvil block is
empty, and all trial state comes from the same carried eth_call overlay.
No signatures, live configuration, operating journals or submissions.
"""
import json
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT),str(HERE.parent/'v12-continuity')]
from series import CONF, DAY, STAMP, Sequence, need, prices, screen, number, step_price, hash_rows, record
from keeper import monitor, v12_profile
from tests_python.test_keeper_v12_writer import make_release_config

PIN = '2e21beeb875ade03d14f2d2cce2a4721ddb153672b50b270920cebbab78ed060'
KEEPER = '0x'+format(0xa01100,'040x')


class Projected:
    """Read the exact block requested. Bind its simulated state deltas for this sample."""
    def __init__(self,s):
        self.s = s

    def eth_call(self,target,data):
        return self.call('eth_call',[dict(to=target,data=data),'latest'])

    def call(self,method,params):
        if method=='eth_getBlockByNumber':
            need(params[1] is False, 'Header only')
            return self.s.node.call(method,*params)
        need(method in ('eth_getCode','eth_call') and len(params)==2, 'Read-only adapter')
        if method=='eth_getCode':
            need('code' not in self.s.state.get(params[0],{}),'Unexpected runtime override')
            return self.s.node.call(method,*params)
        return self.s.node.call(method,*params,self.s.state)


def schedule(s,config):
    k=monitor.Keeper(config,rpc=Projected(s),initialize_v12=True)
    need(k.live is False and k.sender==KEEPER and k._v12 and k.state.get('pending') is None,
         'Fresh unsigned identity')
    # This identity exists only in this lab. Bind the fresh dry-run schedule
    # to the empty child and refuse any state override or prior journal.
    need(KEEPER not in s.state and not k.path.exists() and k.state['next_nonce'] is None
         and all(number(s.node.call('eth_getTransactionCount',KEEPER,tag))==0
                 for tag in ('latest','pending')), 'Used fixture sender')
    need(s.node.call('eth_getCode',KEEPER,'latest')=='0x'
         and number(s.node.call('eth_getBalance',KEEPER,'latest'))==0,'Unexpected account')
    # The independent ledger merger accepts only declared accounts. Project
    # nonce-only deltas for this empty lab sender alongside the original map.
    s.accounts={**s.accounts,KEEPER:dict(storage={},nonce=0,balance='0x0',code='0x')}
    k.state['next_nonce']=0
    return k


def check(s,k,expected,*,submission=False):
    # Wall-clock adapter only. The policies, identity hashes, deadlines, old
    # observations, on-chain eligibility, jitter draw and journal writes are real.
    start=hash_rows(s.state)
    anchor=s.node.head()
    with patch('time.time',return_value=s.stamp):
        if submission:
            due=k._rebalance_submission_ready((s.bucket,1,s.stamp+180))
        else:
            fields,_=k._bucket(s.bucket)
            due=k._rebalance_due(s.bucket,fields,s.stamp)
    need(due==expected and s.node.head()==anchor and start==hash_rows(s.state),
         'Wrong schedule or state changed during read')
    status=k.rebalance_confirmation.last_observation
    need(status['block_timestamp']==s.stamp and status['reference_exit_required']
         and status['threshold_bps']==8500 and status['duration_seconds']==600
         and status['maximum_gap_seconds']==300 and not status['manual']
         and status['block_hash']==anchor['hash'], 'Stale or wrong policy')
    need(status['ready']==bool(s.one(CONF,'ready(uint256)',s.bucket)), 'Contradictory status')
    sample=dict(time=s.stamp-STAMP,block=number(anchor['number']),ready=status['ready'],
                status=status['status'],due=due,submission_check=submission,
                sides=[status['physical_threshold_side'],status['reference_threshold_side']],
                sample_due=k._rebalance_observation_due is not None,reset_due=k._rebalance_reset_due is not None)
    s.results['reads'].append(sample)
    print(sample,flush=True)
    return sample


def request(s):
    return s.tx(KEEPER,'vault','rebalance(uint256,uint128,uint256)',s.bucket,1,s.stamp+180)


def observation(s):
    val,_=s.step('record observation',s.tx(KEEPER,CONF,'observe(uint256)',s.bucket))
    obs=s.get(CONF,'observations(uint256)',s.bucket)
    return val,obs


def resume(s,info,prefix,folder):
    snap=screen.load(prefix,PIN)
    s.start()
    s.advance(snap['stamp']-STAMP,False)
    s.state,s.active=snap['overlay'],snap['active']
    s.current=s.legs_now()
    s.last_rights=s.full_rights()
    s.origin={'checkpoint':PIN}
    s.series=[]
    need(s.current==(8,9) and s.active==1000 and s.last_rights==snap['rights']
         and s.inspect('restored')==s.current and s.stamp==STAMP+10*DAY,'Wrong prefix')
    s.snapshot()
    need(KEEPER not in s.accounts and KEEPER not in s.state and
         s.one('access','keepers(address)',number(KEEPER))==0,'Keeper collision')
    for actor,on in ((KEEPER,1),(s.gov,0)):
        s.step('project test authority',s.tx(s.gov,'access','setKeeper(address,bool)',number(actor),on))
    need(s.one('access','keeperAuthorized(address)',number(KEEPER))==1 and
         s.one('access','keeperAuthorized(address)',number(s.gov))==0,'Role separation')
    cfg=make_release_config(folder)
    by_address={s.a[name]:pin for name,pin in (info['runtime_keccak']|info['external']).items()}
    targets={name:s.a[name] for name in v12_profile.ROLES}
    pins={name:by_address[addr] for name,addr in targets.items()}
    pins['idle_compounding_budget']=by_address[s.a['budget']]
    cfg.update(sender=KEEPER,contracts=targets,code_hashes=pins,idle_compounding_budget=s.a['budget'])
    need(s.one('vault','migrationBudget()')==number(s.a['budget']),'Budget identity')
    return cfg


def exercise(s,cfg):
    t=11*DAY
    s.results={'reads':[]}
    k=schedule(s,cfg)
    s.advance(t)
    inside,beyond=step_price(s,1)
    # First keep the independent reference near the centre, then just inside
    # the threshold. In both cases the LP pool alone has crossed it.
    need(s.get(CONF,'marketSides(uint256)',s.bucket)==[1,0],'No physical disagreement')
    s.reject('unauthorized observations',s.tx(s.gov,CONF,'observe(uint256)',s.bucket),'Unauthorized')
    need(observation(s)==([0],[0]*4),'Local move started clock')
    # A large dislocation trips the separate deviation check even for raw eligibility.
    s.reject('major deviation',s.tx(KEEPER,'strategy','needsRebalance(uint256)',s.bucket),'Slippage')
    t+=240
    s.advance(t,False)
    prices(s,inside)
    diff_bps=(inside**2-beyond**2)*10000//beyond**2
    need(0<diff_bps<100 and check(s,k,False)['sides']==[1,0], 'Tight disagreement')
    s.reject('one side inside',request(s),'InvalidState')
    t+=240
    for wait in (0,240,480,600):
        s.advance(t+wait)
        sample=check(s,k,False)
        need(sample['sides']==[1,1] and sample['sample_due'] and sample['ready']==(wait==600),
             'Confirmation or readiness')
        val,obs=observation(s)
        need(obs[1:]==[STAMP+t,s.stamp,1] and val==[int(wait==600)],'Sample mismatch')
    key=str(s.bucket)
    delay=k.state['adjustment_jitter_last_v3'][key]
    record_due=k.state[k._confirmation_namespace()][key]['execute_after']
    need(60<=delay<=300 and record_due==s.stamp+delay,'Wrong delay')
    if delay>240:
        s.advance(t+840)
        need(check(s,k,False)['sample_due'],'Missed renewal')
        observation(s)
    s.advance(t+600+delay)
    need(check(s,k,True,submission=True)['ready'],'Wrong due boundary')
    # Positive calldata simulation only. Do not apply a rebalance here.
    reviewed=request(s)
    estimate=number(s.call('eth_estimateGas',reviewed))
    padded=(estimate*125+99)//100
    need(21000<=estimate<=padded<=24_000_000 and s.call('eth_call',dict(reviewed,gas=hex(padded)))=='0x',
         'Unexpected control refusal or budget')
    # A new reference round arrives before the reviewed call could land.
    s.advance(t+601+delay,False)
    prices(s,inside)
    before=(s.group_now(),s.full_rights(),s.snapshot())
    sample=check(s,k,False,submission=True)
    need(sample['reset_due'] and sample['sides']==[1,0] and sample['status']=='reference_disagreement'
         and key not in k.state[k._confirmation_namespace()]
         and k.state[monitor.CONFIRMATION_RESETS][key],'Failed to cancel')
    s.reject('fresh disagreement before execution',reviewed,'InvalidState')
    need(before==(s.group_now(),s.full_rights(),s.snapshot()),'Refusal changed LP or rights')
    restored=monitor.Keeper(cfg,rpc=Projected(s))
    need(restored.state==k.state and restored.state[monitor.CONFIRMATION_RESETS][key],'Restart lost reset')
    s.advance(t+602+delay)
    # Restoring prices does not itself erase the old on-chain observations.
    now_ready=bool(s.one(CONF,'ready(uint256)',s.bucket))
    with patch('time.time',return_value=s.stamp):
        need(not restored._rebalance_submission_ready((s.bucket,1,s.stamp+180)) and
             restored._rebalance_reset_due==s.bucket,'Restored service ignored reset')
    s.step('confirm clear only in projection',s.tx(KEEPER,CONF,'resetObservation(uint256)',s.bucket))
    need(s.get(CONF,'observations(uint256)',s.bucket)==[0]*4 and
         not s.one(CONF,'ready(uint256)',s.bucket),'No reset')
    s.reject('prior window after reset',request(s),'InvalidState')
    # Independent contract control only. No synthetic inclusion acknowledgement
    # is manufactured in the keeper journal. It still requires an acknowledged clear.
    epoch=t+603+delay
    for wait in (0,240,480,600):
        s.advance(epoch+wait)
        val,obs=observation(s)
        need(obs[1:]==[STAMP+epoch,s.stamp,1] and val==[int(wait==600)],'New window')
    need(now_ready and restored.state[monitor.CONFIRMATION_RESETS][key],'Lost unresolved reset')
    # Revoke after a window has matured. Prior scheduling cannot authorize
    # a protected call, and permissionless collection has independent rules.
    old=request(s)
    new='0x'+format(0xa01101,'040x')
    need(new not in s.accounts and new not in s.state and
         s.one('access','keeperAuthorized(address)',number(new))==0,'Existing role')
    s.reject('unapproved replacement',dict(old,**{'from':new}),'Unauthorized')
    s.step('remove test role',s.tx(s.gov,'access','setKeeper(address,bool)',number(KEEPER),0))
    need(not s.one('access','keeperAuthorized(address)',number(KEEPER)),'Revocation failed')
    s.reject('revoked keeper',old,'Unauthorized')
    s.reject('revoked clear',s.tx(KEEPER,CONF,'resetObservation(uint256)',s.bucket),'Unauthorized')
    harvest=s.tx(KEEPER,'vault','collectFees(uint256,uint256)',s.bucket,s.stamp+180)
    need(s.call('eth_call',harvest)=='0x','Public harvest simulation failed')
    s.step('new test role',s.tx(s.gov,'access','setKeeper(address,bool)',number(new),1))
    s.reject('old sender after replacement',old,'Unauthorized')
    # Never submit the projected positive control or adopt the old schedule.
    replacement=dict(old,**{'from':new})
    gas=number(s.call('eth_estimateGas',replacement))
    allowed=(gas*125+99)//100
    need(21000<=gas<=allowed<=24_000_000 and s.call('eth_call',dict(replacement,gas=hex(allowed)))=='0x'
         and set(s.state[KEEPER])=={'nonce'} and s.last_rights==s.full_rights(),'Unexpected role control')
    s.results.update(replacement_estimate=gas,replacement_padded=allowed,
         old_harvest_simulation=True,prior_window_reusable_onchain_by_replacement=True,tight_gap_bps_floor=diff_bps,jitter_seconds=delay,
         healthy_estimate=estimate,healthy_padded=padded,ready_before_clear=now_ready,
         clear_required_unacknowledged=True,rights_unchanged=s.last_rights==s.full_rights(),
         physical_reference_controls='pool and both synthetic ZZZ rounds moved independently',
         unsigned_source_files=hash_rows(restored.source_files_sha256))


if __name__=='__main__':
    cli=screen.parser()
    cli.add_argument('--prefix',type=Path,required=True)
    args=cli.parse_args()
    args.output.mkdir(exist_ok=False)
    ctx,info,accounts,owned=screen.restart(args,args.output)
    with owned as node, tempfile.TemporaryDirectory(dir=args.output.resolve()) as tmp:
        s=Sequence(node,ctx,info,accounts,args.output)
        config=resume(s,info,args.prefix,Path(tmp))
        exercise(s,config)
        s.finish()
