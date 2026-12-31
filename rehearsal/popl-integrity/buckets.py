"""Independent fee growth, NAV, entitlement and reserve checks on two active V12 buckets."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from exercise import (run, need, request, number, project, accounting, rights, hash_rows,
                      merge, screen, prices)
from authority import CONFIGURE
from markets import INIT
from closing_fees import crosses
from journey import components
from session import walk, selector

Q128 = 1 << 128
MOD = 1 << 256
COLLECT = 'FeesCollected(uint256,uint256,uint256)'
ADD = 'SharesAdded(uint256,uint256,uint256,uint256)'


def physical(s,b):
    g=s.get('vault','group(uint256)',b)
    pool,main=g[:2]
    if not main:return {}
    aux=s.one('liquidity','secondaryId(uint256)',main)
    positions={}
    for pos in ([main,aux] if aux else [main]):
        info=s.get('position_manager','getPoolAndPositionInfo(uint256)',pos)
        def tick(shift):
            raw=(info[5]>>shift)&0xffffff
            return raw-(1<<24) if raw>=1<<23 else raw
        lo,hi=tick(8),tick(32)
        need(lo<hi and rights._key(*info[:5])==pool and
             s.one('position_manager','ownerOf(uint256)',pos)==number(s.a['vault']) and
             not s.one('position_manager','subscriber(uint256)',pos),'Unrelated position')
        size,f0,f1=s.get('state_view','getPositionInfo(bytes32,address,int24,int24,bytes32)',
                          pool,number(s.a['position_manager']),lo,hi,pos)
        inside=s.get('state_view','getFeeGrowthInside(bytes32,int24,int24)',pool,lo,hi)
        need(len(inside)==2 and size==s.one('position_manager','getPositionLiquidity(uint256)',pos)>0,
             'Pool and position manager disagree')
        positions[pos]=(size,(accounting._sqrt(lo),accounting._sqrt(hi)),(f0,f1),inside)
    return positions


def owed(positions):
    # v4 settles per leg in Q128 with wrapping fee-growth counters. Never sum L.
    return [[(inside[i]-last[i])%MOD*size//Q128 for i in range(2)]
            for size,_,last,inside in positions.values()]


def total(pairs):
    return [sum(x[i] for x in pairs) for i in range(2)]


def books(s,buckets):
    # Check every ordinal and the complete cash backing, including the other bucket.
    a=merge(s.accounts,s.state)
    store=lambda role:a[s.a[role]]['storage']
    get=rights._get
    rows=[]
    for i,nft in enumerate(s.ids):
        key,q,paid=(get(store('vault'),n,nft) for n in (3,4,5))
        active=int(q>0)
        need((key in buckets if active else not key) and (paid>0)==bool(active)
             and get(store('membership'),0,nft)==active and get(store('rewards'),16,nft)==key
             and get(store('nft'),2,nft)==number(s.other if i==999 else s.gov),'Holder domain')
        rows.append((key,q,paid))
    roots={b:s.get('rewards','allocationTree(uint256)',b) for b in [0,*buckets]}
    need(roots[0][0]==sum(q>0 for _,q,_ in rows)==s.one('membership','totalEligible()'),'Collective count')
    result={}
    for b in buckets:
        group=s.get('vault','group(uint256)',b)
        members=[r for r in rows if r[0]==b]
        need(sum(r[1] for r in members)==s.one('vault','bucketTotalShares(uint256)',b)==roots[b][0]
             and sum(r[2] for r in members)==group[4],'Share conservation')
        result[b]=dict(group=group,root=roots[b],compound=[],dust=[])
    totals=[]
    for i,c in enumerate(s.legs):
        burn=s.one('fees','buybackBalance(address)',c)
        fees=burn
        for b in buckets:
            reserve=s.one('fees','compoundBalance(uint256,address)',b,c)
            dust=s.one('fees','dust(uint256,address)',b,c)
            need(0<=dust<20,'Dust domain')
            fees+=reserve+dust
            result[b]['compound'].append(reserve)
            result[b]['dust'].append(dust)
        liability=s.one('rewards','liabilities(address)',c)
        need(fees==s.one('fees','accounted(address)',c)==s.cash('fees',c) and
             sum(result[b]['group'][2+i] for b in buckets)==s.cash('vault',c) and
             liability==s.cash('rewards',c) and
             all(s.cash(k,c)==0 for k in ('activation_entry','liquidity','lp_position_executor')),
             'Reserve or custody mismatch')
        totals.append((burn,liability,roots[0][1+i]))
    return rows,result,totals


def split(pre,post,b,gross,entry=False,compound=False):
    a,z=pre[1],post[1]
    units=[]
    for i in range(2):
        settled=sum(x['dust'][i] for x in a.values()) if entry else 0
        left=0 if entry else a[b]['dust'][i]
        count=0
        for receipt in gross:
            new,left=divmod(receipt[i]+left,20)
            count+=new
            if entry:
                settled+=left
                left=0
        for k,r in z.items():
            previous=a.get(k)
            dust=previous['dust'][i] if previous else 0
            reserve=previous['compound'][i] if previous else 0
            personal=previous['root'][1+i] if previous else 0
            own=16*count+settled if k==b else 0
            if entry and k!=b:
                own=dust
            if entry and k==b:
                own-=sum(other['dust'][i] for n,other in a.items() if n!=b)
            if k==b:
                reserve=0 if entry else (count-(a[b]['dust'][i]+gross[0][i])//20
                    if compound else reserve+count)
            need(r['root'][1+i]-personal==own and r['compound'][i]==reserve and
                 r['dust'][i]==(left if k==b else (0 if entry else dust)), 'Local allocation')
        changes=[v-u for u,v in zip(pre[2][i],post[2][i],strict=True)]
        need(changes==[count,18*count+settled,2*count],'Global reserve or collective allocation')
        units.append([count,settled,left])
    return units


def growth(s,prior,b,tr,double):
    legs=owed(prior)
    now=physical(s,b)
    need(not prior or list(prior)==list(now),'Changed portfolio identity')
    later=[]
    for pid,(size,bounds,last,inside) in prior.items():
        new,edges,checkpoint,current=now[pid]
        need(edges==bounds and new>=size and list(checkpoint)==current,'Fee checkpoint or range')
        later.append([(current[i]-inside[i])%MOD*size//Q128 for i in range(2)])
    expected=[total(legs),total(later)] if double else [total(legs)]
    if not prior:expected=[]
    need((double or total(later)==[0,0]) and
         s.events(tr,'vault',COLLECT)==[[b,*x] for x in expected],'Gross fees vs v4 growth')
    return now,expected,legs


def enter(s,buckets,b,index,zzz,dollars,rows):
    pre=books(s,buckets)
    before=physical(s,b)
    tx,grow=request(s,index,zzz,dollars)
    who=tx['from']
    start=[s.cash(who,c) for c in s.legs]
    price=[(s.get('oracle','priceBounds(address)',c)[0],10**s.one('oracle','tokenDecimals(address)',c))
           for c in s.legs]
    def usd(pair):
        return sum(n*p//scale for n,(p,scale) in zip(pair,price,strict=True))
    result,tr,diff=screen.entry(s.node,tx,s.state)
    s.costs.append(dict(action='grow' if grow else 'activate',**result))
    s.state=project(s.node,s.state,diff)
    if b not in buckets:buckets.append(b)
    post=books(s,buckets)
    after,gross,_=growth(s,before,b,tr,True)
    unit=split(pre,post,b,gross,entry=True)
    old=pre[1].get(b)
    new=post[1][b]
    need(new['group'][0]==s.pool and (not old or new['group'][5:]==old['group'][5:]),
         'Unrequested recenter or clock reset')
    spot=s.spot()
    def deployed(positions):
        return usd(total([accounting._amounts(bounds,spot,size) for size,bounds,*_ in positions.values()]))
    old_lp=deployed(before)
    main=next(iter(after))
    delta=after[main][0]-(before[main][0] if before else 0)
    debt=accounting._amounts(after[main][1],spot,delta,True)
    need(delta>0 and all(before[k][0]==after[k][0] for k in before if k!=main),'LP movement')
    actual=[start[i]-s.cash(who,c) for i,c in enumerate(s.legs)]
    amount=accounting._words('0x'+tx['data'][10:])[3]
    need(actual==([0,amount] if zzz else [amount,0]),'Input custody')
    sale,=[accounting._words(f['output']) for f in walk(tr) if f.get('to')==s.a['liquidity']
        and f.get('from')==s.a['vault'] and f['input'][:10]==selector('balance(bytes32,uint256,uint256,uint256,uint256)')]
    earlier=[old['group'][2+i]+old['compound'][i]+gross[0][i]//20 if old else 0 for i in range(2)]
    later=[gross[1][i]//20 if old else 0 for i in range(2)]
    idle=[earlier[i]+later[i]+sale[i]-debt[i] for i in range(2)]
    need(idle==new['group'][2:4] and all(x>=y for x,y in zip(sale,debt,strict=True)), 'Idle or principal debt')
    incumbent=old_lp+usd(earlier)+usd(later)
    net=deployed(after)+usd(idle)-incumbent
    supply=old['root'][0] if old else 0
    issued=supply*net//incumbent if supply else net
    expected=list(pre[0])
    key,q,paid=expected[index]
    expected[index]=(b,q+issued,paid+usd(actual))
    need(issued>0 and post[0]==expected and bool(grow)==bool(q) and (not q or key==b)
         and s.events(tr,'vault',ADD)==[[s.ids[index],b,issued,net]],'Share issuance')
    if not grow:need(components(s,s.ids[index])==[[0,0],[0,0]],'Inherited prior rewards')
    rows.append(dict(action='grow' if grow else 'activate',ordinal=index+1,source='ZZZ' if zzz else 'ETH',
        legs=len(after),net=str(net),issued=str(issued),incumbent=str(incumbent),
        gross=gross,baskets_settled_dust=unit))
    print(rows[-1]['action'],index+1,len(buckets),flush=True)


def collect(s,buckets,b,rows,compound=False):
    pre=books(s,buckets)
    prior=physical(s,b)
    if compound:
        need(s.one('budget','compoundReady(uint256)',b) and
             s.get('strategy','rebalanceCondition(uint256)',b)==[0,0],'Wait for safe compound')
        tx=s.tx(s.gov,'compounder','compound(uint256,uint128,uint256)',b,1,s.until)
    else:
        tx=s.tx(s.other,'vault','collectFees(uint256,uint256)',b,s.until)
    _,tr=s.step('compound' if compound else 'harvest',tx)
    post=books(s,buckets)
    now,gross,legs=growth(s,prior,b,tr,compound)
    need(post[0]==pre[0] and (compound or prior.keys()==now.keys()),'Upkeep changed shares')
    unit=split(pre,post,b,gross,compound=compound)
    rows.append(dict(action='compound' if compound else 'harvest',initial_by_leg=legs,
                     gross=gross,baskets_settled_dust=unit))
    print(rows[-1]['action'],len(buckets),flush=True)


def dual(s):
    first=s.bucket
    original=s.pool
    cfg=s.get('pools','accounting(bytes32)',original)
    test=cfg[:]
    test[2]=500
    key=rights._key(*test[:5])
    second=rights._key(4663,number(s.a['vault']),key)
    buckets=[first]
    result=[]
    crosses(s)
    prices(s,s.spot())
    collect(s,buckets,first,result,True)
    enter(s,buckets,first,1,False,128,result)
    crosses(s)
    collect(s,buckets,first,result)
    need(any(s.one('fees','dust(uint256,address)',first,c)>0 for c in s.legs),'Missing cross-bucket dust')
    s.step('initialize lab venue',s.tx(s.other,'pool_manager',INIT,*test[:5],s.spot()))
    def switch(old,config):
        s.step('disable deposits',s.tx(s.gov,'pools','disablePool(bytes32,bool,bool)',old,1,0))
        ret,_=s.step('single target',s.tx(s.gov,'pools',CONFIGURE,*config))
        s.pool=ret[0]
        need(s.one('pools','contributionPool()')==s.pool,'Ambiguous contribution target')
    switch(original,test)
    need(s.pool==key,'Wrong pool')
    if s.one('strategy','rangeOrientation(bytes32)',key)!=1:
        s.step('price orientation',s.tx(s.gov,'strategy','setRangeOrientation(bytes32,uint8)',key,1))
    enter(s,buckets,second,999,False,155,result)
    enter(s,buckets,second,999,True,45,result)
    collect(s,buckets,first,result)
    switch(key,cfg)
    need(s.pool==original and s.one('vault','bucketCount()')==2,'Missing bucket')
    crosses(s)
    enter(s,buckets,first,1,True,51,result)
    collect(s,buckets,second,result)
    before=books(s,buckets)
    original_credit=components(s,s.ids[999])
    coin=next(i for i,row in enumerate(original_credit) if sum(row)>0)
    due=sum(original_credit[coin])
    wallet=s.cash(s.other,s.legs[coin])
    paid,_=s.step('one currency only',s.tx(s.other,'rewards','claim(uint256,address)',
        s.ids[999],s.legs[coin]),claim=True)
    after=books(s,buckets)
    need(paid==[due] and s.cash(s.other,s.legs[coin])==wallet+due and
         before[0]==after[0] and before[2][coin][1]-after[2][coin][1]==due
         and components(s,s.ids[999])[1-coin]==original_credit[1-coin],'Cross-bucket claim')
    s.results['buckets']=dict(steps=result,accounts=1000,active_buckets=2,
        rights=hash_rows(after[0]),partial_claim=str(due),claim_asset=['ETH','ZZZ'][coin],
        components=original_credit,scope='Projected local market. Activated one new bucket while earlier LP remained. Synthetic prices and currencies.')
if __name__=='__main__':run(dual)
