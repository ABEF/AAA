"""Conditional venue comparison. Positive quotes alone never admit a venue."""
from collections import Counter
import json
import argparse
import re
from survey import (PINS, BLOCK, END, FOLDER, OBSERVER, POOL, ROOT, TOPICS,
                    ZERO, ZZZ, digest, keccak256, load, need, save, signed,
                    unhex, validate_slot0, word)
from book_events import candidates, order
from demand import (BPS, BUDGETS, UNIT, historical, matched, project, screen, _spot_ok,
                    _minimum)
from depth import capacity, build, diagnose
from quotes import request_plan
from snapshots import frames, gather
from market import sqrt
from tape import price


def header(data,events):
    need(data['chain']==4663 and data['hash']==BLOCK and data['block']==END
         and data['runtimes']==PINS,'Unexpected anchor or runtime')
    pools={p['id']:p for p in data['pools']}
    need(len(pools)==len(data['pools'])==102 and {POOL,OBSERVER}<=set(pools),'Pool IDs')
    for key,p in pools.items():
        key_raw=b''.join(word(x) for x in (ZERO,ZZZ,p['fee'],p['spacing'],p['hook']))
        need('0x'+keccak256(key_raw).hex()==key and 0<p['spacing']<=32767 and
             0<=p['liquidity']<1<<128 and 0<p['block']<=END,'Survey input')
        validate_slot0(p['sqrt_x96'],p['tick'],p['protocol_fee'],p['lp_fee'],
                       expected_fee=p['fee'] if p['fee']<=1000000 else None)
    order(events)
    keys=candidates(data['pools'])
    seen=set()
    for r in events:
        k=r['topics'][1]
        kind=r['kind']
        need(r['topics'][0]==TOPICS[kind] and k in keys and pools[k]['block']<=r['block']<=END and
             (kind=='init')==(k not in seen) and kind in ('init','protocol','modify'),'Log identity')
        if kind=='init':
            p=pools[k]
            need(r['topics'][2:]==['0x'+'0'*64,'0x'+'0'*24+ZZZ[2:]] and
                 r['words'][:3]==[p['fee'],p['spacing'],0] and
                 (r['block'],r['index'])==(p['block'],p['index']),'Pool initialization')
            seen.add(k)
    need(seen==set(keys),'Missing init')
    return pools,keys


def rebuild(pool,events,frame=None):
    key=pool['id']
    at=frame['block'] if frame else END
    changes=[]
    protocol=0
    for e in events:
        if e['block']>at or e['topics'][1]!=key:
            continue
        if e['kind']=='modify':
            sender=e['topics'][2]
            need(unhex(sender,32)<1<<160,'Modify sender')
            l,h,n,salt=e['words']
            changes.append([e['block'],e['index'],'0x'+sender[-40:],
                            signed(l,24),signed(h,24),signed(n,128),salt])
        if e['kind']=='protocol':
            protocol,=e['words']
    if frame:
        need(frame['id']==key and pool['block']<=at<=END,'Archive pool')
        pool={**pool,**frame}
        validate_slot0(pool['sqrt_x96'],pool['tick'],pool['protocol_fee'],pool['lp_fee'],expected_fee=pool['fee'])
        L=sum(n for _,_,_,lo,hi,n,_ in changes if lo<=pool['tick']<hi)
        need(frame.get('liquidity',L)==L,'Historical active liquidity')
        pool['liquidity']=L
    need(protocol==pool['protocol_fee'],'Fee history')
    return build(pool,changes)


def fees(p):
    def combined(proto):
        return p['fee']+proto-p['fee']*proto//1000000
    return [combined(p['protocol_fee']&4095),combined(p['protocol_fee']>>12)]


def diagnostic(inputs,venue):
    attempted=Counter()
    for c in inputs:
        d=screen(c,venue)
        need(d['authorized'] is False and d['gas_verified'] is False and
             len(d['attempts'])<=8,'Approval or solver scope')
        attempted[d['reason'] or 'candidate']+=1
    return attempted


def run_current(data,proof,pools,books):
    need(proof['anchor']==BLOCK and proof['inventory']==digest(data),'Quote scope')
    now=pools[OBSERVER]
    ref=now['sqrt_x96']
    inputs=matched(ref,now['tick'])
    external={}
    for k,m in books.items():
        need(m.liquidity or not m.gross,'Off-range liquidity requires further screening')
        if not m.liquidity:
            continue
        external[k]=dict(
            active_L=m.liquidity,price_wei=price(m.sqrt_x96),fee_ppm=fees(pools[k]),
            passes_initial_spot_screen=_spot_ok(m.sqrt_x96,ref,BPS),
            positive_eth_capacity=capacity(m,True),positive_zzz_capacity=capacity(m,False),
            matched=diagnostic(inputs,m),
            local_mark_only=diagnostic(matched(m.sqrt_x96,m.tick),m))
    n=Counter()
    compared=[]
    orders,calls=request_plan(data)
    need(proof['calls']==digest(calls),'Changed quote calldata')
    for expected,q in zip(orders,proof['orders'],strict=True):
        need({k:q[k] for k in expected}==expected and q['agreed'] and len(q['replies'])==2
             and q['replies'][0]==q['replies'][1],'Unmatched public quotes')
        r=q['replies'][0]
        need((r['status']=='quoted' and 0<r['inner_gas']<500000) or
             (r['status']=='incomplete_input' and r['code']==3),'Wrong quote response')
        v=books[q['id']]
        direct=diagnose(v,q['zero_for_one'],q['amount_in'])
        n[r['status']]+=1
        item=dict(**expected,status=r['status'],own_mark=direct['reason'])
        if r['status']=='quoted':
            need(direct['quote'] and direct['quote']['amount_out']==r['amount_out'],'Raw output mismatch')
            after=direct['quote']['sqrt_x96']
            floor=_minimum(q['amount_in'],v.fee(q['zero_for_one']),(UNIT,price(ref)),q['zero_for_one'],BPS)
            output=r['amount_out']
            numerator,denominator=(ref**2,1<<192) if q['zero_for_one'] else (1<<192,ref**2)
            loss=10000-output*denominator*10000//(numerator*q['amount_in'])
            item.update(minimum_at_comparison_mark=floor,amount_out=output,
                        gross_loss_bps_ceil=loss,after_x96=after,passes_floor=output>=floor,
                        initial_spot=_spot_ok(v.sqrt_x96,ref,BPS),final_spot=_spot_ok(after,ref,BPS))
        else:
            need(r['status']=='incomplete_input' and not direct['quote'],'Unresolved or inconsistent quote')
        compared.append(item)
    return dict(observer_wei=price(ref),external=external,quoted=n,per_order=compared)


def historic(data,events,pools,archive,contexts):
    need(archive['inventory']==digest(data) and archive['events']==digest(events)
         and archive['block']==BLOCK,'Historical inputs')
    attempts={s:Counter() for s in BUDGETS}
    winners=[]
    by_key={}
    order_stats={s:[] for s in BUDGETS}
    for c in contexts:
        # Fee schedule of the largest active alternate, assuming aligned price
        # and zero impact. Only a gross demand estimate, never executable depth.
        trade=project(c,10009,4097000)['swap']
        need(trade and not trade['zero_for_one'],'Unexpected direction')
        order_stats[c['budget_eth']].append(trade['amount_in_wei'])
    for expected,f in zip(frames(data,events,contexts),archive['rows'],strict=True):
        need(all(f[k]==v for k,v in expected.items()),'Look-ahead or missing key')
        m=rebuild(pools[f['id']],events,f)
        a=by_key.setdefault(f['id'],Counter())
        a['positions']+=1
        a['sampled_l']+=int('liquidity' in f)
        relevant=[c for c in contexts if c['source'][0]==f['block']]
        need(len(relevant)==3,'Snapshot demand')
        # All reconstructed refusals are ZZZ-in. A v4 swap could skip a gap.
        # Verify no second band can start inside the allowed post-swap window.
        ref=relevant[0]['reference_x96']
        need(all(c['reference_x96']==ref for c in relevant),'Unpaired price')
        if _spot_ok(m.sqrt_x96,ref,BPS):
            L=m.liquidity
            for boundary in sorted(t for t in m.net if t>m.tick):
                new=L+m.net[boundary]
                need(L or not new or not _spot_ok(sqrt(boundary),ref,BPS),'Review gap-crossing quotes')
                L=new
        if m.liquidity:
            a['active']+=1
            if _spot_ok(m.sqrt_x96,relevant[0]['reference_x96'],BPS):
                a['aligned']+=1
        for c in relevant:
            d=screen(c,m)
            reason=d['reason'] or 'candidate'
            attempts[c['budget_eth']][reason]+=1
            if not d['reason']:
                winners.append(dict(id=f['id'],block=f['block'],at=c['at'],budget_eth=c['budget_eth'],
                                    direction=d['swap']['zero_for_one'],raw_input=d['swap']['amount_in'],
                                    raw_output=d['swap']['amount_out'],minimum_out=d['swap']['minimum_out']))
    return dict(distinct_source_blocks=len({c['source'][0] for c in contexts}),attempts=len(contexts),
                input_wei={k:[min(v),max(v)] for k,v in order_stats.items()},
                outcomes_by_size=attempts,venues=by_key,successes=winners)


def benchmark(pools,keys):
    """Synthetic flat external book, as a positive control for all three sizes."""
    p=pools[OBSERVER]
    spot=p['sqrt_x96']
    model,=[pools[k] for k in keys if pools[k]['liquidity'] and
            _spot_ok(pools[k]['sqrt_x96'],spot,BPS)]
    scenarios=matched(spot,p['tick'])
    output=[]
    for size in BUDGETS:
        group=[c for c in scenarios if c['budget_eth']==size]
        for multiple in range(1,101):
            # Virtual ETH side at the observer's spot. Not deposited ETH or TVL.
            L=multiple*size*UNIT*spot//(1<<96)
            trial=dict(model,sqrt_x96=spot,tick=p['tick'],liquidity=L)
            venue=build(trial,[[1,0,ZZZ,-800000,800000,L,0]])
            results=[screen(c,venue) for c in group]
            if all(not r['reason'] for r in results):
                output.append(dict(
                    budget_eth=size,first_passing_integer_multiple=multiple,
                    virtual_eth_wei=multiple*size*UNIT,liquidity=L,
                    direction_capacity=[capacity(venue,d) for d in (True,False)],
                    cases=[dict(scenario=c['scenario'],distance_bps=c['distance_bps'],
                                inventory=c['inventory'],main=r['main'],residual=r['residual'],
                                idle=r['idle'],before=r['before_wei'],retained=r['retained_wei'],
                                zero_impact_order=project(c,trial['fee'],trial['protocol_fee'])['swap'],
                                screened_order=r['swap'])
                           for c,r in zip(group,results,strict=True)]))
                break
        else:
            raise ValueError('No positive control')
    return dict(model_fee=fees(model),spot_x96=spot,tick=p['tick'],cases=output)


def evaluate(data,events,quotes,archive):
    pools,keys=header(data,events)
    books={k:rebuild(pools[k],events) for k in keys}
    current=run_current(data,quotes,pools,books)
    earlier=historic(data,events,pools,archive,historical())
    return dict(block=END,pool_counts=dict(all=len(pools),hooks=sum(p['hook']!=ZERO for p in pools.values()),
        static_fee_at_least_200bps=sum(p['hook']==ZERO and p['fee']>=20000 for p in pools.values()),
        destination_excluded=1,alternates=len(keys),active=len(current['external'])),
        current=current,historical=earlier,synthetic=benchmark(pools,keys),
        production_approved=False,gas_verified=False,admitted=[],qualifying_references=[])


def prepare(folders):
    state,books,quotes,archive=folders
    data=load(state/'POOLS.json')
    events=gather(books)
    receipt=load(books/'receipt.json')
    need(receipt==dict(anchor=BLOCK,total=len(events),pools=digest(data)),'Event capture identity')
    files={name:load(d/name) for name,d in (('QUOTES.json',quotes),('ARCHIVE.json',archive))}
    files.update({'POOLS.json':data,'BOOKS.json':events})
    FOLDER.mkdir(exist_ok=False)
    for name,doc in files.items():
        save(FOLDER/name,doc)


def inputs():
    return [load(FOLDER/(k+'.json')) for k in ('POOLS','BOOKS','QUOTES','ARCHIVE')]


if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('--prepare',nargs=4)
    args=cli.parse_args()
    if args.prepare:
        need(all(re.fullmatch('cache-serial-v12-venues-[0-9]{1,3}',p) for p in args.prepare),'Cache path')
        prepare([ROOT/d for d in args.prepare])
    results=evaluate(*inputs())
    output=FOLDER/'RESULTS.json'
    body=json.dumps(results,sort_keys=True,indent=2).encode()+b'\n'
    if args.prepare:
        with output.open('xb') as f:
            f.write(body)
    else:
        need(output.read_bytes()==body,'Replay difference')
    print(results['pool_counts'])
    print('Historical alternatives passing',len(results['historical']['successes']))
    print('First flat-book controls',[c['first_passing_integer_multiple'] for c in results['synthetic']['cases']])
