"""Synthetic RC1 same-pair cutovers on pinned V12 state. No transactions or deployments."""
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
from vault_pair import (laboratory, need, merge, number, hash_rows, rights, accounting, ENTRY,
                        checks, walk, selector)
from rc_emergency import identity, book
from vault_manual import request as parking
from markets import CONFIGURE, INIT
from closing_fees import crosses
from journey import components, request

MOVE = 'moveFunds(uint256,bytes32,uint128,uint256)'
RESUME = 'resume(uint256,bytes32,uint128,uint256)'
CONFIG = 'accounting(bytes32)'
TARGET = 'contributionPool()'
BUCKET = 'poolBucket(bytes32)'
L = 'getPositionLiquidity(uint256)'


def as_candidate(s, fn, *args):
    """Use RC1 on auxiliary actions too. Remove only this code override between projections."""
    ref = s.state
    s.state = s.variant(ref)
    try:
        result = fn(*args)
        row = dict(s.state[s.vault])
        need(row.pop('code')==s.new, 'Candidate runtime drift')
        ref = dict(s.state)
        if row:
            ref[s.vault] = row
        else:
            del ref[s.vault]
        return result
    finally:
        s.state = ref


def holdings(s):
    # The earlier one-pool verifier requires the original PoolId. A move retains
    # the home ID, bucket and rewards domain, but legitimately changes group.poolId.
    state = merge(s.accounts,s.state)
    def slots(name):
        return state[s.a[name]]['storage']
    v,r = slots('vault'),slots('rewards')
    shares = [rights._get(v,4,nft) for nft in s.ids]
    active = [int(x>0) for x in shares]
    need(len(shares)==1000 and sum(active)==s.active and
         sum(shares)==s.one('vault','bucketTotalShares(uint256)',s.bucket) and
         sum(rights._get(v,5,nft) for nft in s.ids)==s.group_now()[4], 'Share or deposit totals')
    rights._weights(r,rights._key(s.bucket,5),shares)
    rights._weights(r,6,active)
    rows=[]
    for nft,flag in zip(s.ids,active,strict=True):
        row = [rights._get(v,slot,nft) for slot in (2,3,4,5)]
        need(row[0]==1 and row[1]==rights._get(r,16,nft)==flag*s.bucket and
             int(row[3]>0)==flag,'Mint or bucket domain')
        rows.append(row)
    return hash_rows([rows,slots('nft'),slots('membership'),slots('royalties')])


def aliases(s):
    need(s.one('vault','homePoolId(uint256)',s.bucket)==s.origin_pool and
         s.one('vault','bucketAt(uint256)',0)==s.bucket, 'Changed home')
    ids=set()
    for i,(market,key) in enumerate(s.aliases.items()):
        need(s.one('vault',BUCKET,market)==key==s.one('vault_canonical','aliasBucket(bytes32)',market)
             and s.one('vault_canonical','aliases(uint256)',i)==market, 'Alias mismatch')
        ids.add(key)
    need(s.one('vault','bucketCount()')==len(ids)<=4,'Slot count')


def config(s,cfg):
    return s.tx(s.gov,'pools',CONFIGURE,*cfg)


def admit(s,fee):
    cfg = s.initial[:]
    cfg[2],cfg[5]=fee,0
    key=rights._key(*cfg[:5])
    need(not s.get('state_view','getSlot0(bytes32)',key)[0], 'Already initialized')
    s.step('synthetic market',s.tx(s.other,'pool_manager',INIT,*cfg[:5],s.spot()))
    out,_=s.step('operations only',config(s,cfg))
    need(out==[key] and s.get('pools',CONFIG,key)==cfg and cfg[6], 'Admission')
    if s.one('strategy','rangeOrientation(bytes32)',key)!=1:
        s.step('target orientation',s.tx(s.gov,'strategy','setRangeOrientation(bytes32,uint8)',key,1))
    return key,cfg


def enable(s,market,cfg):
    current=cfg[:]
    current[5]=1
    s.step('select deposits',config(s,current))
    need(s.one('pools',TARGET)==market and s.get('pools',CONFIG,market)==current,'Contribution selection')


def stop(s,market):
    s.step('stop deposits',s.tx(s.gov,'pools','disablePool(bytes32,bool,bool)',market,1,0))
    need(not s.one('pools',TARGET) and s.get('pools',CONFIG,market)[5:7]==[0,1], 'Deposit gap')


def shift(s,label,dest,*,parked=False):
    old=s.group_now()
    previous=holdings(s)
    funds=s.snapshot()
    loss=s.one('budget','maintenanceLossBps()')
    idle_cap=s.get('protocol_policy','maintenancePolicy()')[0]
    prior=() if parked else s.legs_now()
    cfg=s.get('pools',CONFIG,dest)
    need(not s.one('pools',TARGET) and cfg[5:7]==[0,1] and old[0]!=dest and
         (old[1]==0)==parked and not s.one('access','paused()'), 'Wrong move stage')
    def tx(minimum):
        return s.tx(s.gov,'migration',RESUME if parked else MOVE,s.bucket,dest,minimum,s.until)
    # A synthetic sizing pass establishes the actual main L. Do not copy fixture
    # minima into operational calldata. An impossible minimum must roll back.
    probe=s.trace(tx(1))
    need(not probe.get('error'), 'Sizing refusal '+str(probe.get('output','')[:10]))
    minted=[x for x in s.events(probe,'pool_manager','ModifyLiquidity(bytes32,address,int24,int24,int256,bytes32)')
            if x[0]==dest and 0<x[4]<2**128]
    need(minted,'Missing target mint')
    floor=minted[0][4]
    s.reject_pair(label+' late minimum',tx(2**127-1),'Slippage',late=True)
    _,trace=s.compare(label,tx(floor))
    s.pool=dest
    s.aliases[dest]=s.bucket
    def after():
        group=s.group_now()
        new=s.inspect(label)
        aliases(s)
        need(group[0]==dest and group[1]==new[0] and group[4]==old[4] and group[6:]==[s.stamp,1]
             and s.one('position_manager',L,new[0])>=floor and not s.one('budget','maintenanceBucket()')
             and not s.one('pools',TARGET),'Incomplete move')
        need(not set(new).intersection(prior) and all(not s.one('position_manager',L,item) for item in prior)
             and (parked or not s.one('liquidity','secondaryId(uint256)',old[1])), 'Old LP left live')
        for item in new:
            key=s.get('position_manager','getPoolAndPositionInfo(uint256)',item)[:5]
            need(key==cfg[:5] and rights._key(*key)==dest,'Incorrect venue')
        need(s.events(trace,'vault','Rebalanced(uint256,uint256,uint256,uint160)')==
             [[s.bucket,old[1],new[0],group[5]]],'Replacement event')
        (bucket,base,deployed,idle),=s.events(trace,'budget','MigrationValueChecked(uint256,uint256,uint256,uint256)')
        total=deployed+idle
        need(bucket==s.bucket and base>0 and deployed>0 and total>=base-base*loss//10000
             and idle<=total*idle_cap//10000,'Value or idle check')
        backed=book(s,funds,trace,False,parked)
        return dict(**backed,prior_legs=len(prior),new_legs=len(new),fee=cfg[2],minimum=str(floor),
                    usd18_before_deployed_idle=list(map(str,[base,deployed,idle])),
                    loss_bps=loss,idle_cap_bps=idle_cap,slots=len(set(s.aliases.values())))
    receipt=as_candidate(s,after)
    need(previous==holdings(s),'NFT, share, membership or royalty drift')
    s.results[label]=dict(**receipt,rights=previous)
    s.reject_pair(label+' duplicate',tx(floor),'InvalidState' if parked else 'InvalidConfiguration')


def join(s,index,token):
    old=s.legs_now()
    earlier=components(s,s.ids[1])
    tx,growing=request(s,index,token)
    before=s.state
    label='growth ZZZ' if token else 'activation ETH'
    _,trace=s.compare(label,tx,budget=ENTRY)
    proof=accounting.audit_entry(s.node,s.ctx,s.variant(before),s.variant(s.state),tx,trace,s.ids[1],expected_legs=len(old))
    need(s.legs_now()==old and all(y>=x for a,b in zip(earlier,components(s,s.ids[1]),strict=True)
             for x,y in zip(a,b,strict=True)), 'Old credit lost')
    if not growing:
        need(components(s,s.ids[index])==[[0,0],[0,0]],'Inherited prior rewards')
        s.active+=1
    if token:
        need(growing and not s.one('zzz','allowance(address,address)',number(tx['from']),number(tx['to'])),
             'Unexpected top-up allowance')
    s.results[label]=dict(**proof,rights=holdings(s))


def exercise(s):
    identity(s)
    s.active,s.series=999,[]
    s.origin_pool=s.pool
    s.initial=s.get('pools',CONFIG,s.pool)
    s.aliases={s.pool:s.bucket}
    setup=s.step
    s.step=lambda label,tx:as_candidate(s,setup,label,tx)
    need(s.full_rights()==s.evidence['before']['holders'],'Unverified starting rights')
    s.results['initial']=holdings(s)
    aliases(s)
    s.inspect('source')
    target,cfg=admit(s,3000)
    enabled=cfg[:]
    enabled[5]=1
    s.reject_pair('two deposit targets',config(s,enabled),'InvalidConfiguration')
    move=s.tx(s.gov,'migration',MOVE,s.bucket,target,1,s.until)
    stale,_=request(s,999,False)
    stop(s,s.pool)
    s.reject_pair('non-governance',{**move,'from':s.other},'Unauthorized')
    s.reject_pair('zero minimum',s.tx(s.gov,'migration',MOVE,s.bucket,target,0,s.until),'InvalidConfiguration')
    s.reject_pair('expired',s.tx(s.gov,'migration',MOVE,s.bucket,target,1,s.stamp-1),'Expired')
    # The source keeps trading during the operations-only interval.
    crosses(s)
    shift(s,'active cutover',target)
    need(min(map(int,s.results['active cutover']['harvested'][0]))>0,'Expected final fees')
    s.reject_pair('old activation after move',stale,'InvalidConfiguration')
    enable(s,target,cfg)
    join(s,999,False)
    join(s,0,True)
    stop(s,target)
    shift(s,'return home',s.origin_pool)
    enable(s,s.origin_pool,s.initial)
    s.results['restored']=checks(s.node,s.ctx,merge(s.accounts,s.state),s.variant(s.state),True)
    s.results['physical']=s.series


if __name__=='__main__':
    with laboratory() as pair:
        exercise(pair)
