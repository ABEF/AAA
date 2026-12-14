"""Reconstruct the external market once. Frozen trial overlays never supply their own swap depth."""
from bisect import bisect_right
from collections import Counter
from copy import copy, deepcopy
from dataclasses import dataclass

from archive import STOP
from capture import need
from market import Market, _attribute, sqrt

START = 1789689600  # first complete UTC day after initialization
DAY = 86400
UNIT = 10**18
ZERO = (0,0)


def add(*pairs):
    return sum(a for a,_ in pairs),sum(b for _,b in pairs)


def value(pair,p):
    return pair[0]+(pair[1]<<192)//p**2


def price(p):
    return (UNIT<<192)//p**2


@dataclass(frozen=True)
class Frame:
    time:int
    market:Market
    last_swap:int
    flow:dict
    kind:str


def reconstruct(rows):
    m=Market()
    events=[]
    trade=0
    for r in rows:
        # Keep independent boundary books when ranges change. Only scalar
        # fields and the fresh step list change on other historical events.
        if r['kind']=='modify':
            m=deepcopy(m)
        result=m.apply(r)
        if r['kind']=='swap':
            trade=r['time']
        events.append(Frame(r['time'],copy(m),trade,result,r['kind']))
    return events


class Observations:
    def __init__(self,marks):
        self.marks=marks
        self.times=[v[2] for v in marks]

    def read(self,t):
        i=bisect_right(self.times,t)-1
        if i<0:
            return None
        _,_,when,p,L=self.marks[i]
        return p if L and 0<=t-when<=300 else None


def attribute(frame,main,residual):
    # Fee dollars are never taken from daily volume or all historical TVL.
    # Split the external segment's actual LP fees at each hypothetical boundary.
    legs=[(sqrt(a),sqrt(b),L) for a,b,L in (x for x in (main,residual) if x)]
    result=[0,0]
    for begin,end,L,fees,down in frame.market.steps:
        paid=[0]*len(legs)
        _attribute(begin,end,L,fees,legs,paid)
        result[int(not down)]+=sum(paid)
    need(all(0<=a<=b for a,b in zip(result,frame.flow['lp_fees'])),'Dilution bound')
    return tuple(result)


def window(events,start,end):
    need(START<=start<end<=STOP,'Outside trade history')
    i=bisect_right(events,start,key=lambda f:f.time)
    j=bisect_right(events,end,key=lambda f:f.time)
    need(0<i<j,'Empty window')
    return events[i-1:j]


def weighted(values):
    duration=sum(values.values())
    if not duration:
        return None
    acc=0
    for v in sorted(values):
        acc+=values[v]
        if acc*2>=duration:
            return v


def summary(path,start,end):
    sums={k:ZERO for k in ('inputs','outputs','lp_fees','protocol_fees')}
    prices=[]
    availability=Counter()
    depth={k:Counter() for k in ('eth_in','zzz_in','active_L')}
    counts=Counter()
    for i,f in enumerate(path):
        m=f.market
        duration=(path[i+1].time if i+1<len(path) else end)-(f.time if i else start)
        need(duration>=0,'Negative duration')
        if i:
            counts[f.kind]+=1
            if f.kind=='swap':
                for key in sums:
                    sums[key]=add(sums[key],f.flow[key])
                for key in ('crossings','gaps','segments'):
                    counts[key]+=f.flow[key]
                counts['fee_ppm_'+str(m.fee(f.flow['inputs'][0]>0))]+=1
        if (i==0 or f.kind=='swap') and m.liquidity:
            prices.append(price(m.sqrt_x96))
        elif i and f.kind=='swap':
            counts['swaps_ending_empty']+=1
        if not duration:
            continue
        if not m.liquidity:
            availability['zero_L_s']+=duration
        availability['total_s']+=duration
        d=m.depth()
        d['active_L']=m.liquidity
        for key,book in depth.items():
            if d[key] is not None:
                book[d[key]]+=duration
    need(availability['total_s']==end-start and path[0].market.liquidity and
         path[-1].market.liquidity,'Duration or endpoint liquidity')
    return dict(start=start,end=end,seconds=availability,counts=counts,raw=sums,
                zzz_in_eth_wei=dict(open=prices[0],low=min(prices),high=max(prices),close=prices[-1]),
                depth={k:dict(median_when_available=weighted(book),unavailable_s=end-start-sum(book.values()))
                       for k,book in depth.items()})
