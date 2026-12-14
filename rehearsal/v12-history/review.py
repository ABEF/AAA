"""Independent event-time, fee-book and end-mark controls. No keeper or strategy rerun."""
from bisect import bisect_right

from archive import FOLDER, load_file, read_history
from capture import digest, need
from market import sqrt

Q = 2**96


def check_window(trial, market, swaps, times, observations, observed_times):
    start,end=trial['start'],trial['end']
    i,j=bisect_right(times,start),bisect_right(times,end)
    need(market['counts']['swap']==j-i and len(trial['arms'])==3,'Window scope')
    spot=swaps[i-1]['words'][2]
    closing=swaps[j-1]['words'][2]
    mark=lambda pair: pair[0]+(pair[1]*Q**2)//closing**2
    unit=10**18
    need(market['zzz_in_eth_wei']['open']==unit*Q**2//spot**2 and
         market['zzz_in_eth_wei']['close']==unit*Q**2//closing**2,'Unit orientation')
    basis=trial['arms']['85/12']
    replacements=0
    for name,row in trial['arms'].items():
        need(row['initial']==basis['initial'] and
             0<=trial['budget_wei']-row['initial'][0]-row['initial'][1]*Q**2//spot**2<=2,
             'Entry mismatch')
        # Recompute opening edges by independent tick bracketing against the ideal price bounds.
        width=trial['width_bps']
        tick=swaps[i-1]['words'][4]
        need(0<tick<887270,'Expected positive opening tick')
        lo=hi=tick//200*200
        while sqrt(lo)**2*(10000+width)>spot**2*10000:
            lo-=200
        while sqrt(hi)**2*(10000-width)<=spot**2*10000:
            hi+=200
        last=start
        center=spot
        moves=row['replacements']
        replacements+=len(moves)
        need(len(moves)==row['clock']['accepted'],'Movement count')
        cursor=0
        out=0
        for k in range(i,j+1):
            when=times[k] if k<j else end
            while cursor<len(moves) and moves[cursor]['at']<when:
                trade=moves[cursor]
                t=trade['at']
                a=bisect_right(observed_times,t)-1
                stamp,ref,depth=observations[a][2:]
                p=swaps[k-1]['words'][2]
                need(0<=t-stamp<=300 and 0<=t-times[k-1]<=300 and depth and
                     ref==trade['reference_x96'] and p==trade['spot_x96'],'Look-ahead')
                need(abs(p**2-ref**2)*100<=2*ref**2,'Price mismatch')
                previous=moves[cursor-1]['at'] if cursor else start
                need(t-previous>=3600*int(name.split('/')[1])+60,'Cooldown and jitter')
                # Compare both prices to the actual edge by rational cross
                # multiplication in ZZZ-in-ETH. No reuse of threshold_side().
                edge=sqrt(lo if p<center else hi)
                for observed in (p,ref):
                    need((observed<center)==(p<center) and
                         abs(center**2-observed**2)*edge**2*100>=
                         int(name.split('/')[0])*abs(center**2-edge**2)*observed**2,'Side or threshold')
                if not lo<=tick<hi:
                    out+=t-last
                last=t
                center=ref
                lo,hi,_=trade['main']
                need(sqrt(lo)<trade['post_x96']<sqrt(hi),'Inactive mint')
                if trade['residual']:
                    u,v,_=trade['residual']
                    need(lo<=u<v<=hi and not sqrt(u)<=trade['post_x96']<sqrt(v),'Residual')
                cursor+=1
            if not lo<=tick<hi:
                out+=when-last
            last=when
            if k<j:
                tick=swaps[k]['words'][4]
                if tick>=1<<255:
                    tick-=1<<256
        need(cursor==len(moves) and row['seconds'].get('main_out',0)==out and
             row['seconds'].get('both_out',0)==out,'Exposure duration')
        need((lo<=tick<hi)==row['end_main_active'],'Final range')
        alone=[]
        funded=[]
        for token,gross in enumerate(row['fees']):
            u,d=divmod(gross,20)
            need(gross<=market['raw']['lp_fees'][token] and
                 u==row['unit5'][token]==row['compound_reinvested'][token]+row['compound_remaining'][token]
                 and d==row['dust'][token],'Unreconciled token')
            available=row['end_idle'][token]+row['compound_remaining'][token]
            for leg in (row['end_main'],row['end_residual']):
                if leg:
                    a,b,L=leg
                    lower,upper=sqrt(a),sqrt(b)
                    s=min(upper,max(lower,closing))
                    available+=L*(s-lower)//Q if token else L*Q*(upper-s)//(upper*s)
            need(available==row['principal'][token],'Final backing')
            alone.append(available)
            funded.append(gross-d-2*u)
        total=mark([a+b for a,b in zip(alone,funded)])
        need(mark(funded)==row['funded_reward_wei'] and total==row['closing_holder_wei'] and
             total-mark(row['initial'])==row['vs_hold_wei'] and
             total-basis['closing_holder_wei']==row['vs_baseline_wei'],'End value')
    return replacements


def review():
    events,observations,_=read_history()
    need(digest(events)=='15340c3da511428623d4821cad539737403648d929c6511651de64ccb51b0ad1'
         and digest(observations)=='a34f7e8ffd23b0d74dc0116e425d5439cec5e9bece6b07b7d9d189e74bb167c4',
         'Unexpected historical input')
    r=load_file(FOLDER/'COMPARISON.json')
    swaps=[x for x in events if x['kind']=='swap']
    times=[x['time'] for x in swaps]
    observed_times=[x[2] for x in observations]
    need(len(swaps)==9374 and len(observations)==52204,'Capture size')
    for section,rows in ((r['full_archive_raw'],swaps),(r['market']['raw'],
                         [x for x in swaps if r['market']['start']<x['time']<=r['market']['end']])):
        for i in range(2):
            signed=[(r['words'][i]+2**255)%2**256-2**255 for r in rows]
            need(-sum(min(0,n) for n in signed)==section['inputs'][i] and
                 sum(max(0,n) for n in signed)==section['outputs'][i],'Swap direction or volume')
    need(r['full_archive_raw']['lp_fees']==[1642532044328454929,244149576036980771056193]
         and r['full_archive_raw']['protocol_fees']==[90922729100844178,15964641482722767783197],
         'Fee reconciliation')
    oct_inputs=[sum(max(0,2**256-x['words'][i]) for x in swaps
                    if 99566672<=x['block']<=102053679 and x['words'][i]>=2**255) for i in range(2)]
    need(oct_inputs==[6022433680527845334,1343774889784611979621086],'October volume')
    groups=[(row,r['market']) for row in r['paired']+r['jitter_sensitivity']+r['wide']]
    groups.extend((row,span['market']) for span in r['separate_windows'] for row in span['trials'])
    total=sum(check_window(c,m,swaps,times,observations,observed_times) for c,m in groups)
    need(len(groups)==23 and len(r['no_qualified_reference'])==7 and all(
        a['checks']==dict(unqualified=a['clock']['checks']) and not a['replacements']
        for a in r['no_qualified_reference']),'Control scope')
    print(len(groups),'paired comparisons,',total,'modeled replacements and 7 missing-feed controls verified.')


if __name__=='__main__':
    review()
