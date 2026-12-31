"""RC1 parked cross-pool recovery and deposit ordering at the permanent bucket cap."""
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
from rc_move import (laboratory, identity, need, as_candidate, aliases, holdings, stop, enable,
                     shift, request, parking, admit, config, TARGET, RESUME, CONFIG, MOVE, L)


def exercise(s):
    identity(s)
    s.active,s.series=999,[]
    s.origin_pool=s.pool
    s.initial=s.get('pools',CONFIG,s.pool)
    s.aliases={s.pool:s.bucket}
    setup=s.step
    s.step=lambda label,tx:as_candidate(s,setup,label,tx)
    need(s.full_rights()==s.evidence['before']['holders'],'Unverified starting rights')
    s.inspect('source')
    initial=holdings(s)
    keys=[]
    def reserve(key,id_):
        return s.tx(s.gov,'vault','reservePool(bytes32,uint256)',key,id_)

    for i,fee in enumerate((500,1000,2000,3000)):
        key,cfg=admit(s,fee)
        canonical=s.one('vault_canonical','bucketIdentity(bytes32)',key)
        if i<3:
            s.step('historical reservation',reserve(key,canonical))
            keys.append(key)
            s.aliases[key]=canonical
        else:
            s.reject_pair('fifth bucket',reserve(key,canonical),'InvalidState')
            s.compare('reserve destination alias',reserve(key,s.bucket))
            s.aliases[key]=s.bucket
            s.reject_pair('rebind occupied alias',reserve(key,canonical),'InvalidState')
    aliases(s)
    stop(s,s.pool)
    s.reject_pair('occupied destination',s.tx(s.gov,'migration',MOVE,s.bucket,keys[0],1,s.until),'InvalidState')

    # A configured alias does not accept a new NFT while its bucket is elsewhere.
    # Isolate that mistake before continuing with the reviewed ordering.
    gap=s.state
    enable(s,key,cfg)
    s.pool=key
    early,_=request(s,999,False)
    s.reject_pair('early activation on alias',early,'InvalidState')
    s.state,s.pool=gap,s.origin_pool
    need(not s.one('pools',TARGET) and holdings(s)==initial,'Predecessor drift')

    s.step('pause',s.tx(s.gov,'access','setPaused(bool)',1))
    s.reject_pair('move paused',s.tx(s.gov,'migration',MOVE,s.bucket,key,1,s.until),'Paused')
    before=s.snapshot()
    prior=s.legs_now()
    amounts=s.get('liquidity','portfolioAmounts(uint256)',s.main)
    _,trace=s.compare('park before changing market',parking(s,'park',amounts))
    current=s.group_now()
    # ZZZTypes keeps legacy enum slots 2 and 3. Parked is 4.
    need(current[0]==s.origin_pool and not current[1] and current[7]==4,'Parked status')
    need(all(not s.one('position_manager',L,pos) for pos in prior) and
         all(current[i+2]==s.group[i+2]+amounts[i] for i in range(2)),'Raw parking return')
    need(holdings(s)==initial,'Parked NFT rights')
    (bucket,eth,zzz),=s.events(trace,'vault','FeesCollected(uint256,uint256,uint256)')
    need(bucket==s.bucket,'Parking fee domain')
    for a,b,received in zip(before,s.snapshot(),(eth,zzz),strict=True):
        units,tail=divmod(a[4]+received,20)
        need(b==(a[0]+16*units,a[1]+2*units,a[2]+units,a[3]+units,tail,a[5]+18*units,a[6]),
             'Parked aggregate or fee split')
    resume=s.tx(s.gov,'migration',RESUME,s.bucket,key,1,s.until)
    s.reject_pair('resume paused',resume,'Paused')
    s.step('unpause',s.tx(s.gov,'access','setPaused(bool)',0))
    s.reject_pair('active move on parked funds',s.tx(s.gov,'migration',MOVE,s.bucket,key,1,s.until),'InvalidState')
    s.reject_pair('resume by non-governance',{**resume,'from':s.other},'Unauthorized')
    s.step('suspend destination',s.tx(s.gov,'pools','disablePool(bytes32,bool,bool)',key,0,1))
    s.reject_pair('operations disabled',resume,'InvalidConfiguration')
    need(s.group_now()==current and not s.one('pools',TARGET),'Failed recovery drift')
    s.step('review destination again',config(s,cfg))
    shift(s,'resume elsewhere',key,parked=True)
    enable(s,key,cfg)
    need(holdings(s)==initial and s.one('vault','bucketCount()')==4,'Restored rights')
    s.results['physical']=s.series
    s.results['slot_recovery']=dict(initial=initial,slots=4,alias_count=len(s.aliases),
                                    parked_raw=list(map(str,current[2:4])),deposits_on_destination=True)


if __name__=='__main__':
    with laboratory() as pair:
        exercise(pair)
