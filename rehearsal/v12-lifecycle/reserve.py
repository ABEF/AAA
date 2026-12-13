"""Individual reserve settlement while terminal holder payments are outstanding."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from session import run, need
from payouts import resume
from authority import CONFIGURE


def test(s, totals):
    v, g, b = s.one,s.get,s.bucket
    old=g('pools','accounting(bytes32)',s.pool)
    need(old[5:7]==[1,1],'Expected operating flags')
    restore=lambda fields: s.tx(s.gov,'pools',CONFIGURE,*fields)
    stop=s.tx(s.gov,'pools','disablePool(bytes32,bool,bool)',s.pool,1,1)
    s.step('stop both',stop)
    s.reject('restore deposits after exit',restore(old),'LPExitLocked')
    funded = [v('rewards','liabilities(address)',x) for x in s.legs]
    earlier = [v('fees','buybackBalance(address)',x) for x in s.legs]
    need(min(earlier)>0,'Both burn assets required')
    burn=lambda i:s.tx(s.gov,'buyback','execute(address,uint256,bytes32,uint256)',s.legs[i],earlier[i],s.pool,s.until)
    s.reject('paused burn',burn(0),'Paused')
    s.step('unpause',s.tx(s.gov,'access','setPaused(bool)',0))
    s.reject('disabled swap',burn(0),'InvalidState')
    old[5]=0
    s.step('only restore operations',restore(old))
    need(g('pools','accounting(bytes32)',s.pool)==old and not v('pools','contributionPool()'),
         'Unexpected configuration')
    supply=v('zzz','totalSupply()')
    paid=[]
    for i in [1,0]:
        tx=burn(i)
        _,tr=s.step('burn ZZZ' if i else 'buy and burn',tx)
        event,=s.events(tr,'buyback','BoughtAndBurned(address,uint256,uint256)')
        need(event[:2]==[s.legs[i],earlier[i]] and event[2]>0 and (not i or event[2]==earlier[i]),
             'Burn amount')
        supply-=event[2]
        need(v('zzz','totalSupply()')==supply and not v('fees','buybackBalance(address)',s.legs[i])
             and not s.cash('fees',s.legs[i]) and not any(s.cash('buyback',x) for x in s.legs)
             and totals==[s.cash('migration',x) for x in s.legs] and
             funded==[v('rewards','liabilities(address)',x) for x in s.legs]==[s.cash('rewards',x) for x in s.legs],
             'Supply, rewards or exit backing changed unexpectedly')
        paid.append(event[2])
    s.reject('restore principal after burns',restore(old[:5]+[1]+old[6:]),'LPExitLocked')
    s.results['reserve'] = dict(input_wei_raw=list(map(str,earlier)),
        direct_zzz_raw=str(paid[0]),acquired_zzz_raw=str(paid[1]),supply_reduction=str(sum(paid)),
        unchanged_pending_owner_count=1000,principal_restored=False)


if __name__=='__main__':
    with run() as s, resume(s) as source:
        test(s,source[1]['totals'])
