"""One contribution target, safe aliases and local same-pair cutover at capacity."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from session import run, need, rights, hash_rows, number, screen
from authority import CONFIGURE
from audit import merge

INIT='initialize((address,address,uint24,int24,address),uint160)'


def run_move(s):
    v,g=s.one,s.get
    live=g('pools','accounting(bytes32)',s.pool)
    price=g('state_view','getSlot0(bytes32)',s.pool)[0]
    configure=lambda cfg:s.tx(s.gov,'pools',CONFIGURE,*cfg)
    reserve=lambda key,b:s.tx(s.gov,'vault','reservePool(bytes32,uint256)',key,b)
    def create(fee):
        cfg=live[:]
        cfg[2],cfg[5]=fee,0
        key=rights._key(*cfg[:5])
        need(g('state_view','getSlot0(bytes32)',key)[0]==0,'Already initialized')
        s.step('synthetic market',s.tx(s.other,'pool_manager',INIT,*cfg[:5],price))
        value,_=s.step('admit operations only',configure(cfg))
        need(value==[key] and g('pools','accounting(bytes32)',key)==cfg,'Admission')
        return key,cfg
    before=rights.check(s.accounts,s.ctx,999)
    for i,fee in enumerate([500,1000,2000,3000]):
        key,cfg=create(fee)
        bucket=rights._key(4663,number(s.a['vault']),key)
        if i==0:
            s.reject('typo',reserve(key,bucket+1),'InvalidConfiguration')
        if i<3:
            s.step('new bucket',reserve(key,bucket))
            need(v('vault','bucketAt(uint256)',i+1)==bucket and
                 v('vault','poolBucket(bytes32)',key)==bucket,'Bucket identity')
        else:
            s.reject('fifth bucket',reserve(key,bucket),'InvalidState')
            s.step('existing alias at capacity',reserve(key,s.bucket))
    cfg[5]=1
    s.reject('overlapping deposits',configure(cfg),'InvalidConfiguration')
    s.reject('redirect reserved alias',reserve(key,bucket),'InvalidState')
    s.step('freeze new funds',s.tx(s.gov,'pools','disablePool(bytes32,bool,bool)',s.pool,1,0))
    need(not v('pools','contributionPool()') and v('vault','bucketCount()')==4,'Gap not protected')
    if v('strategy','rangeOrientation(bytes32)',key)!=1:
        s.step('new orientation',s.tx(s.gov,'strategy','setRangeOrientation(bytes32,uint8)',key,1))
    tx=s.tx(s.gov,'migration','moveFunds(uint256,bytes32,uint128,uint256)',s.bucket,key,1,s.until)
    s.reject('holder move',{**tx,'from':s.other},'Unauthorized')
    s.step('move both into new main',tx)
    s.step('admit single destination',configure(cfg))
    now=g('vault','group(uint256)',s.bucket)
    need(now[0]==v('pools','contributionPool()')==key and now[-1]==1 and now[1] not in (0,s.main,s.residual) and
         now[4]==s.group[4] and v('position_manager','getPositionLiquidity(uint256)',now[1])>0 and
         v('position_manager','ownerOf(uint256)',now[1])==number(s.a['vault']) and
         v('liquidity','activeSecondaryCount()')==0,'Destination not active')
    for pos in [s.main,s.residual]:
        need(not v('position_manager','getPositionLiquidity(uint256)',pos),'Old leg retained')
    accounts=merge(s.accounts,s.state)
    for i in s.ids:
        for slot in (3,4,5):
            need(rights._get(accounts[s.a['vault']]['storage'],slot,i)==
                 rights._get(s.accounts[s.a['vault']]['storage'],slot,i),'NFT bucket or shares changed')
    need(v('vault','bucketTotalShares(uint256)',s.bucket)==int(before['shares']) and
         v('vault','poolBucket(bytes32)',s.pool)==v('vault','poolBucket(bytes32)',key)==s.bucket and
         v('vault','bucketCount()')==4,'Shares or reservation count')
    s.results['move']=dict(ordinal_checks=1000,active=999,from_fee=live[2],to_fee=cfg[2],
        prior_legs=2,current_legs=1,remaining_slots=0,same_bucket=True,actual_market=False)


if __name__=='__main__':
    with run() as s:
        run_move(s)
