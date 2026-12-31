"""Mirror the fee source. Only the new bucket trades, then the old accepts LP again."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from buckets import (run, need, prices, rights, CONFIGURE, INIT, enter, books, components,
                     collect, hash_rows, request, physical, owed, total)

def check(s):
    first=s.bucket
    original=s.pool
    cfg=s.get('pools','accounting(bytes32)',original)
    test=cfg[:]
    test[2]=700
    key=rights._key(*test[:5])
    second=rights._key(4663,int(s.a['vault'],16),key)
    buckets=[first]
    result=[]
    prices(s,s.spot())
    s.step('new local venue',s.tx(s.other,'pool_manager',INIT,*test[:5],s.spot()))
    def switch(old,config):
        s.step('disable deposits',s.tx(s.gov,'pools','disablePool(bytes32,bool,bool)',old,1,0))
        ret,_=s.step('single target',s.tx(s.gov,'pools',CONFIGURE,*config))
        s.pool=ret[0]
        need(s.one('pools','contributionPool()')==s.pool,'Ambiguous target')
    switch(original,test)
    if s.one('strategy','rangeOrientation(bytes32)',key)!=1:
        s.step('price orientation',s.tx(s.gov,'strategy','setRangeOrientation(bytes32,uint8)',key,1))
    enter(s,buckets,second,999,False,5000,result)
    s.step('swap via new venue',s.tx(s.gov,'balancing_router','configureExecutionPools(bytes32[],bytes32)',
                                     64,123,1,key))
    before=components(s,s.ids[1])
    enter(s,buckets,second,999,True,9,result)
    enter(s,buckets,second,999,False,12,result)
    need(all(sum(step['gross'][1])>0 for step in result[-2:]),'New venue did not earn fees')
    after=components(s,s.ids[1])
    need(all(u[0]==v[0] and u[1]<v[1] for u,v in zip(before,after,strict=True)),
         'Other bucket should earn collective only')
    stale,_=request(s,999,False,10)
    switch(key,cfg)
    # This draft targets the previously open bucket. Refuse rather than crediting the new pool.
    s.reject('previous target',stale,'InvalidConfiguration','InvalidState','InvalidAmount')
    enter(s,buckets,first,4,False,12,result)
    need(total(owed(physical(s,second)))[0]>0,'Missing new venue fees')
    collect(s,buckets,second,result)
    final=books(s,buckets)
    s.results['reverse']=dict(steps=result,accounts=1000,active_buckets=2,
        rights=hash_rows(final[0]),other_personal_unchanged=True,other_collective_increased_both_assets=True,
        scope='Second synthetic market for swaps, no real venue or public transaction.')
if __name__=='__main__':run(check)
