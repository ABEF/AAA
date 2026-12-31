"""One irreversible projected collective exit, with an interruption at each phase."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from four import (cli, project_at, resume, checkpoint, STAMP, DAY, number, screen,
          accounting, buckets, need, rights, principal, hash_rows, request, project, components)
from ledger4 import Ledger4, transfer, owner, royalty

LIVE='d796ac6f47ec2982e69ab341d66cbecfb4e2f0cc355a41f05fffe1ac29552fac'


def late(s):
    # First Legendary activation after ETH and original-token royalties have settled.
    n=18
    b=s.book['keys'][3]
    s.advance(7*DAY+73,False)
    old=s.get('vault','group(uint256)',b)
    supply=s.one('vault','bucketTotalShares(uint256)',b)
    prior=buckets.physical(s,b)
    need(old[0]==s.pool and len(prior)==1 and (rights._order()[n-1]>>11)==2,'Late pool')
    tx,active=request(s,n-1,False,170)
    price=[(s.get('oracle','priceBounds(address)',c)[0],10**s.one('oracle','tokenDecimals(address)',c))
           for c in s.legs]
    def usd(pair):
        return sum(x*p//d for x,(p,d) in zip(pair,price,strict=True))
    reserve=[s.one('fees','compoundBalance(uint256,address)',b,c) for c in s.legs]
    cost,tr,diff=screen.entry(s.node,tx,s.state)
    s.costs.append(dict(action='late activation',**cost))
    s.state=project(s.node,s.state,diff)
    now,gross,_=buckets.growth(s,prior,b,tr,True)
    group=s.get('vault','group(uint256)',b)
    def value(rows):
        size,bounds,*_=rows[old[1]]
        return usd(accounting._amounts(bounds,s.spot(),size))
    before=value(prior)+usd([old[i+2]+reserve[i]+gross[0][i]//20 for i in range(2)])+usd([x//20 for x in gross[1]])
    net=value(now)+usd(group[2:4])-before
    issued=supply*net//before
    nft=s.ids[n-1]
    need(not active and net>0 and issued==s.one('vault','sharesOf(uint256)',nft) and
         s.events(tr,'vault',buckets.ADD)==[[nft,b,issued,net]] and
         components(s,nft)==[[0,0],[0,0]] and group[5:]==old[5:],'Late shares')
    for coin in (0,number(s.a['currency_0'])):
        need(not s.one('royalties','claimable(uint256,address)',nft,coin),'Inherited royalties')
    s.book['late']={str(n):sum(x[1] for x in s.book['royalty'])}
    s.book['entries'][str(n)]=[3,issued]
    s.book['ops'].append(dict(action='activate',bucket=3,ordinal=n,issued=str(issued),net=str(net),
                              time=s.stamp,gross=gross))
    royalty(s,23)
    Ledger4(s).check('late')


def backing(s):
    net=[sum(v[c] for v in s.book['gross'].values()) for c in (0,1)]
    for n in s.book.get('paid',[]):
        for c in (0,1):net[c]-=s.book['due'][str(n)][c]
    need(net==[s.cash('migration',k) for k in s.legs]==[s.one('migration',v+'()')
         for v in ('remainingETH','remainingZZZ')],'Unpaid principal')
    return net


def begin(s):
    late(s)
    s.book['gross']={}
    make=lambda who:s.tx(who,'migration','beginCollectiveExit(bytes32)',number('0x'+hash_rows(s.book)))
    s.reject('live start',make(s.gov),'InvalidState')
    s.step('pause',s.tx(s.gov,'access','setPaused(bool)',1))
    s.reject('outsider start',make(s.other),'Unauthorized')
    s.step('commit exit',make(s.gov))
    need(s.one('migration','remainingBuckets()')==4 and
         s.one('migration','exitMintedCount()')==1000,'Exit population')
    s.reject('duplicate start',make(s.gov),'InvalidState')


def close(s,k):
    b=s.book['keys'][k]
    v,g=s.one,s.get
    old=g('vault','group(uint256)',b)
    spot=g('state_view','getSlot0(bytes32)',old[0])[0]
    legs=buckets.physical(s,b)
    need(len(legs)==(2 if k==0 else 1),'Missing physical position')
    gross=buckets.total(buckets.owed(legs))
    pool=buckets.total([accounting._amounts(bounds,spot,size) for size,bounds,*_ in legs.values()])
    before=Ledger4(s)
    amounts=[old[i+2]+before.reserve[k][i]+(before.dust[k][i]+gross[i])//20+pool[i] for i in range(2)]
    def tx(who,extra=0):
        return s.tx(who,'migration','closeBucket(uint256,uint256,uint256,uint256)',
                    b,amounts[0]+extra,amounts[1],s.until)
    s.reject('insufficient floor',tx(s.gov,1),'Slippage')
    s.reject('unauthorized close',tx(s.other),'Unauthorized')
    _,tr=s.step('close bucket',tx(s.gov))
    need(s.events(tr,'vault',buckets.COLLECT)==[[b,*gross]] and
         g('migration','bucketSettlement(uint256)',b)==[sum(before.qty[k]),*amounts,0,0,0,1] and
         g('vault','group(uint256)',b)[-1]==5 and
         all(v('position_manager','getPositionLiquidity(uint256)',pid)==0 for pid in legs),
         'Principal vs fee mix')
    s.book['gross'][str(k)]=amounts
    s.book['ops'].append(dict(action='close',bucket=k,gross=[gross],time=s.stamp))
    remaining=4-len(s.book['gross'])
    need(v('migration','remainingBuckets()')==remaining and
         v('migration','exitPhase()')==(1 if remaining else 2),'Skipped bucket')
    s.reject('duplicate close',tx(s.gov),'InvalidState')
    backing(s)
    Ledger4(s).check('closed '+str(k))


def run(args):
    with project_at(args,resume(args.prefix,'live',LIVE),'late') as s:
        begin(s)
        close(s,2)
        close(s,0)
        s.reject('early allocation',s.tx(s.gov,'migration','allocatePrincipal(uint256)',32),'InvalidState')
        seed=checkpoint(s,'closing')
    with project_at(args,seed,'restored') as s:
        backing(s)
        transfer(s,34,s.other)
        for k in (3,1):close(s,k)
        need(not s.one('liquidity','activeSecondaryCount()') and
             all(not s.cash('vault',c) for c in s.legs),'Undistributed Vault principal')
        checkpoint(s,'closed')

if __name__=='__main__':run(cli())
