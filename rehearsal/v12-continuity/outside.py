"""Follow the entire shared position outside its range and back through a guarded adjustment."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from journey import (move, run, mode, prices, contribute, observe, need, request,
                     DAY, CONF, accounting, number, rebalance, screen)
from interruptions import trade
from series import STAMP
from frontend_api.activation_trace import _verify_increase_debts


def marked_adjustment(s,expected):
    # Compare both legs and attributed idle at the independent pre-adjustment marks.
    prices_before = [s.get('oracle','priceBounds(address)',asset)[0] for asset in s.legs]
    scales = [10**s.one('oracle','tokenDecimals(address)',asset) for asset in s.legs]
    floor = s.one('portfolio_policy','minimumMainBps(bytes32)',s.pool)
    s.upkeep('replace',expected)
    def value(amounts):
        return sum(int(a)*p//q for a,p,q in zip(amounts,prices_before,scales,strict=True))
    legs = [value(r) for r in s.series[-1]['raw']]
    idle = value(s.group_now()[2:4])
    total = sum(legs)+idle
    need(total>0 and floor>=6000 and legs[0]*10000>=floor*total and
         sum(legs[1:])*10000<=(10000-floor)*total,'Allocation floor')
    s.results.setdefault('placements',[]).append(dict(floor_bps=floor,main_bps=legs[0]*10000//total,
        residual_bps=sum(legs[1:])*10000//total,idle_usd18=str(idle)))


def outside(s):
    s.advance(3600)
    s.step('enable optional second',mode(s,1))
    move(s,1,1,2)
    marked_adjustment(s,2)
    # Reverse past BOTH actual bounds before cooldown. No position should vanish.
    edge = s.get('liquidity','ticks(uint256)',s.current[0])[1]
    end = accounting._sqrt(edge+100)
    s.advance(DAY+3600)
    original = s.spot()
    for part in range(1,5):
        trade(s,original+(end-original)*part//4)
    s.inspect('past both boundaries')
    need(all(int(a)==0 and int(b)>0 for a,b in s.series[-1]['raw']),
         'Expected both legs entirely ZZZ')
    s.reject('outside before cooldown',rebalance(s),'InvalidState')
    s.upkeep('harvest')
    for index,zzz in ((999,True),(0,False)):
        old = s.series[-1]
        contribute(s,index,zzz)
        new = s.series[-1]
        need(new['liquidity'][1]==old['liquidity'][1] and new['ticks']==old['ticks']
             and int(new['raw'][0][0])==0, 'Main range or residual drift')
        details=s.entries[-1]['checks']
        _verify_increase_debts(int(new['sqrt_x96']),new['ticks'][0],int(details['added_liquidity']),
                               tuple(map(int,details['gross_principal'])))
    # The independent observation gate must survive ordinary top-ups and the
    # waiting period. The trader cannot make either leg rebalance independently.
    for elapsed in (0,240,480,600):
        s.advance(2*DAY+elapsed)
        answer, sample = observe(s)
        need(sample[1:]==[STAMP+2*DAY,s.stamp,2] and answer==[int(elapsed==600)],'Outside window')
    s.advance(2*DAY+740)
    marked_adjustment(s,2)
    s.advance(4*DAY)
    s.step('return to main only',mode(s,0))
    marked_adjustment(s,1)
    s.advance(7*DAY)
    contribute(s,999,False)
    need(min(map(int,s.series[-1]['raw'][0]))>0,'Expected working main')


if __name__=='__main__':
    run(outside)
