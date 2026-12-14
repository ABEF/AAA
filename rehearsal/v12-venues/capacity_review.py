"""Independent capacity and accounting checks for the fixed 137590000 survey."""
from collections import Counter
import json
from math import isqrt

from survey import BLOCK, END, FOLDER, OBSERVER, POOL, ZERO, load, need
from zzz_ops.tick_math import sqrt_price_at_tick as sqrt

U = 10**18
Q = 2**96


def ceildiv(n,d):
    return (n+d-1)//d


def price_band(s):
    # _validSpot first floors the root, then floors its square in 1e18.
    lower=isqrt((U-2*10**16)*U-1)+1
    beyond=isqrt((U+2*10**16+1)*U-1)+1
    return ceildiv(s*lower,U),(s*beyond-1)//U


def closed_form(p,venue,events):
    # At the pinned snapshot the only price-aligned alternate has constant
    # liquidity across the whole admissible band. Prove this from boundaries.
    left,right=price_band(p)
    start=venue['sqrt_x96']
    need(left<start<right,'Starting price')
    boundaries=Counter()
    for e in events:
        if e['kind']=='modify' and e['topics'][1]==venue['id']:
            lo,hi,n,_=e['words']
            delta=(n+2**255)%2**256-2**255
            for tick in (lo,hi):
                boundaries[(tick+2**255)%2**256-2**255]+=delta
    need(all(not v or sqrt(k)<left or sqrt(k)>right for k,v in boundaries.items()),
         'New liquidity edge needs piecewise integration')
    L=venue['liquidity']
    # Amounts OUT, rounded up to favour the venue, ignoring all input costs.
    return ceildiv(L*Q*(right-start),right*start),ceildiv(L*(start-left),Q)


def bounds_for_case(case,p,available):
    lo,hi,_=case['main']
    a,b=sqrt(lo),sqrt(hi)
    eth,zzz=case['inventory']
    mark=(U*Q**2)//p**2
    need(a<p<b and eth+zzz*mark//U==case['before'],'Starting inventory')
    # Generous upper bound: retain ALL original tokens and also credit both
    # maximum possible outputs, even though a single swap goes only one way.
    L=min((eth+available[0])*p*b//(Q*(b-p)),(zzz+available[1])*Q//(p-a))
    upper=L*Q*(b-p)//(p*b)+(L*(p-a)//Q)*mark//U
    floor=ceildiv((case['before']-case['before']*300//10000)*6000,10000)
    need(upper<floor,'Allocation may be possible, inspect the exact solver')
    return dict(scenario=case['scenario'],max_main_wei=upper,minimum_main_wei=floor)


def review():
    inventory=load(FOLDER/'POOLS.json')
    events=load(FOLDER/'BOOKS.json')
    historical=load(FOLDER/'ARCHIVE.json')
    quotes=load(FOLDER/'QUOTES.json')
    result=load(FOLDER/'RESULTS.json')
    need(inventory['hash']==BLOCK and result['block']==END and not result['admitted']
         and not result['production_approved'] and not result['gas_verified'],'Scope')
    pools={p['id']:p for p in inventory['pools']}
    eligible=[k for k,v in pools.items() if k!=POOL and v['hook']==ZERO and v['fee']<20000]
    need(len(eligible)==46 and len(pools)==102,'Inventory')
    # Independent end-of-block active-liquidity sums at all historical samples.
    for r in list(historical['rows'])+[pools[k] for k in eligible]:
        if 'liquidity' not in r:
            continue
        block=r['block'] if 'hash' in r else END
        L=0
        for e in events:
            if e['topics'][1]==r['id'] and e['kind']=='modify' and e['block']<=block:
                l,h,n=[(v+2**255)%2**256-2**255 for v in e['words'][:3]]
                L+=n*int(l<=r['tick']<h)
        need(L==r['liquidity'],'Active liquidity')
    x=result['historical']
    need(len(historical['rows'])==540 and sum('liquidity' in a for a in historical['rows'])==154
         and len({f['hash'] for f in historical['rows']})==154 and x['attempts']==462
         and not x['successes'] and len(x['outcomes_by_size'])==3
         and all(sum(book.values())==540 for book in x['outcomes_by_size'].values()),
         'Historical coverage')
    now=result['current']
    need(len(quotes['orders'])==80 and len(now['external'])==4 and all(
        sum(x['matched'].values())==sum(x['local_mark_only'].values())==12
        and not x['matched'].get('candidate') and not x['local_mark_only'].get('candidate')
        for x in now['external'].values()),'Current coverage')
    p=pools[OBSERVER]['sqrt_x96']
    left,right=price_band(p)
    venue,=[pools[k] for k in eligible if pools[k]['liquidity'] and left<=pools[k]['sqrt_x96']<=right]
    available=closed_form(p,venue,events)
    controls=[]
    for group in result['synthetic']['cases']:
        need(len(group['cases'])==4 and group['first_passing_integer_multiple']==38,'Flat book')
        for c in group['cases']:
            a=c['screened_order']
            need(a['amount_out']>=a['minimum_out'] and c['retained']*100>=97*c['before'] and
                 left<=a['venue_after_x96']<=right,'Synthetic control guard')
            controls.append(dict(budget_eth=group['budget_eth'],**bounds_for_case(c,p,available)))
    need(len(controls)==12,'Twelve cases')
    for quote,row in zip(quotes['orders'],now['per_order'],strict=True):
        first,second=quote['replies']
        need(first==second and row['id']==quote['id'] and first['status']==row['status'],'RPC scope')
        if first['status']=='quoted':
            input_raw=quote['amount_in']
            output_raw=first['amount_out']
            need(output_raw==row['amount_out'],'Quote mismatch')
            n,d=(p**2,Q**2) if quote['zero_for_one'] else (Q**2,p**2)
            loss=ceildiv(10000*(input_raw*n-output_raw*d),input_raw*n)
            need(loss==row['gross_loss_bps_ceil'],'Price orientation')
            if quote['id']==venue['id'] and quote['budget_eth']:
                need(not row['passes_floor'] and not row['final_spot'],'Apparent fill')
    return dict(conditional_on_observer=OBSERVER,venue=venue['id'],band=[left,right],
                maximum_out_favoring_venue=available,optimistic_main_bounds=controls)


if __name__=='__main__':
    body=json.dumps(review(),sort_keys=True,indent=2).encode()+b'\n'
    out=FOLDER/'BOUNDS.json'
    if out.exists():
        need(out.read_bytes()==body,'Capacity evidence changed')
    else:
        with out.open('xb') as f:
            f.write(body)
    print('12 independent main-capacity bounds, 80 quote comparisons, 46 current and 154 archived L sums passed.')
