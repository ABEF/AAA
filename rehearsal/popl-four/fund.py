"""One target at a time with four separate funded custody denominators."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from four import (cli, resume, checkpoint, project_at, need, rights, number, DAY, STAMP,
                  CONFIGURE, INIT, mode, rebalance, move, crosses, buckets, prices, request)

MINT='293b24547d7f8050c1e4dff25ad69c8f14869037a44ad7aa6fb78f29e6ae23ab'
ORDINALS=[[1,2,34,512],[3,32,513,1000],[4,33,700,998],[6,64,701,999]]


def enter(s,b,n,zzz=False,usd=125):
    bucket=rights._key(4663,number(s.a['vault']),s.pool)
    print('entry',b,n,usd,flush=True)
    ops=s.book['ops']
    buckets.enter(s,s.book['keys'],bucket,n-1,zzz,usd,ops)
    need(s.book['keys'][b]==bucket,'Cross-bucket entry')
    e=ops[-1]
    e.update(bucket=b,time=s.stamp)
    old=s.book['entries'].setdefault(str(n),[b,0])
    need(old[0]==b and (e['action']=='activate')==(old[1]==0),'Mixed shares')
    old[1]+=int(e['issued'])
    if zzz:
        owner=s.gov if n<1000 else s.other
        need(not s.one('zzz','allowance(address,address)',number(owner),number(s.a['activation_entry'])),
             'Unexpected unspent allowance')


def collect(s,b,compound=False):
    keys=s.book['keys']
    buckets.collect(s,keys,keys[b],s.book['ops'],compound)
    s.book['ops'][-1].update(bucket=b,time=s.stamp)


def first(s):
    s.book['ops']=[]
    s.advance(0,False)
    for role,usd in [('eth',2000*10**18),('zzz',10**18)]:
        for copy in ('a','b'):
            s.step('feed setup',s.tx(s.gov,role+'_feed_'+copy,
                'set(int256,uint256,uint256)',usd,s.stamp,s.stamp))
    enter(s,0,1)
    s.bucket=s.book['keys'][0]
    s.advance(3600)
    enter(s,0,2,True)
    enter(s,0,1,False,30)
    s.step('enable second position',mode(s,1))
    move(s,2,1,2)
    need(s.one('rebalance_confirmation','ready(uint256)',s.bucket),'Governance geometry not ready')
    due=buckets.total(buckets.owed(buckets.physical(s,s.bucket)))
    _,tr=s.step('guarded replacement',rebalance(s))
    need(s.events(tr,'vault',buckets.COLLECT)==[[s.bucket,*due]],'Replacement earnings')
    s.book['ops'].append(dict(action='replace',gross=[due],bucket=0,time=s.stamp))
    s.main,s.residual=s.legs_now()
    s.advance(3*DAY)
    enter(s,0,34)
    enter(s,0,512,True)
    crosses(s)
    prices(s,s.spot())
    collect(s,0,True)
    crosses(s)
    collect(s,0)
    s.book['primary']=s.pool
    s.book['cfg']=s.get('pools','accounting(bytes32)',s.pool)
    s.book['pools']=[s.pool]
    s.book['capacity']=s.one('royalties','assetCount()')
    s.book['open']=s.one('royalties','royaltiesOpenAt()')
    print('Royalty inventory',s.book['capacity'],'open',s.book['open']<=s.stamp,flush=True)


def select(s,cfg):
    prior=s.one('pools','contributionPool()')
    s.step('stop prior deposits',s.tx(s.gov,'pools','disablePool(bytes32,bool,bool)',prior,1,0))
    need(not s.one('pools','contributionPool()'),'Overlap')
    ret,_=s.step('one target',s.tx(s.gov,'pools',CONFIGURE,*cfg))
    s.pool=rights._key(*cfg[:5])
    need(ret==[s.pool] and s.pool==s.one('pools','contributionPool()'),'Target drift')


def route(s,key):
    s.step('simulation swap venue',s.tx(s.gov,'balancing_router','configureExecutionPools(bytes32[],bytes32)',
                                     64,123,1,key))


def additional(s,b):
    s.pool=s.book['primary']
    s.advance((3+b)*DAY)
    cfg=s.book['cfg'][:]
    cfg[2]=[0,500,1000,2000][b]
    need(cfg[2]!=s.book['cfg'][2],'Identical pool')
    s.step('new local venue',s.tx(s.other,'pool_manager',INIT,*cfg[:5],s.spot()))
    stale,_=request(s,ORDINALS[b-1][0]-1,False,20)
    select(s,cfg)
    s.reject('previous target',stale,'InvalidConfiguration','InvalidState','InvalidAmount')
    if s.one('strategy','rangeOrientation(bytes32)',s.pool)!=1:
        s.step('price orientation',s.tx(s.gov,'strategy','setRangeOrientation(bytes32,uint8)',s.pool,1))
    s.book['pools'].append(s.pool)
    order=ORDINALS[b]
    for i,n in enumerate(order):
        enter(s,b,n,i==1,5000 if i==0 else 145)
    route(s,s.pool)
    enter(s,b,order[1],True,9)
    enter(s,b,order[0],False,12)
    collect(s,b)
    route(s,s.book['primary'])
    need(s.one('vault','bucketCount()')==b+1 and s.one('liquidity','activeSecondaryCount()')==1,'Inventory')


def run(args,start=0,pin=MINT):
    seed=resume(args.prefix,'fund'+str(start-1) if start else 'through102',pin)
    for b in range(start,4):
        with project_at(args,seed,'pool'+str(b)) as s:
            if b==0:first(s)
            else:additional(s,b)
            seed=checkpoint(s,'fund'+str(b))


if __name__=='__main__':run(cli())
