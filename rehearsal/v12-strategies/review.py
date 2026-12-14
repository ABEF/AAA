"""Verify the paired paths and mark inventories. Standard library only, no RPC."""
import copy
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'v12-market-risk'))
from economics import (add, sub, marks, equity, principal, raw, usd, need, show,
                       continuity, PIN, TURNS, ZERO)

EV = HERE.parents[1]/'evidence'
OUT = EV/'v12-strategies-20261214'
CMP = EV/'v12-compare-20261214'
PINS = {
    'baseline': PIN,
    'threshold': '928c62848676cf17593b2e67ce6fa97c0d54e48dd65b16af8a8cf3106a0eeecc',
    'interval': '2debcda364d680b378912c5f3beb349f8ae9afda8d5624a296c5aba2d3be77bf',
}
SUFFIX = '4e657c42820d3bc46640377b6724508687e2a74a7b068d306d071dfc6902b2a5'
PATHS = ('reversal','rise','fall','whipsaw')
DAY = 86400


def load(path, pin):
    with path.open('rb') as f:
        data = f.read(1048577)
    need(len(data)<=1048576 and sha256(data).hexdigest()==pin, 'Unexpected source')
    return json.loads(data)


def paid(c):
    w = c['intervening']
    return sub(raw(w['before'],'entrant'),raw(w['after'],'entrant'))


def pair(x, control):
    need(x['day']==control['day'] and x['jitter']==control['jitter']
         and paid(x)==paid(control) and x['intervening']['kind']==control['intervening']['kind'],
         'Different input or timing')
    need(x['move_after']['spot_x96']==control['move_after']['spot_x96'], 'Different external endpoint')
    for a,b in [(x,control),(x['intervening'],control['intervening'])]:
        for k in ('before','after','move_before','move_after') if a is x else ('before','after'):
            need(all(a[k][z]==b[k][z] for z in ('prices_lo','prices_hi','scales','reference_x96')),
                 'Different marks')
            # Only decision times may differ. The later hard cooldown
            # can mature during a flat-price step, before jitter starts.
            if k.startswith('move_') or a is not x:
                need(a[k]['elapsed']==b[k]['elapsed'], 'Different shock or contribution time')


def gas(g,entry=False):
    factor,cap=(120,32_000_000) if entry else (125,24_000_000)
    need(21000<=g['trace_gas']<=g['padded']<=g['cap']==cap and
         g['padded']==(g['estimate']*factor+99)//100, 'Wrong gas policy')
    return g['padded']


def price_state(c):
    market,=[op for op in c['operations'] if op['label']=='market movement']
    trade,=market['swaps']
    tick=trade['tick_after']
    low,high=c['move_after']['ticks'][0]
    active=low<=tick<high
    need(trade['target_pool'] and trade['spot_after_x96']==c['move_after']['spot_x96']
         and c.get('active_at_move',active)==active, 'Market or tick')
    swaps=[s for op in c['operations'] for s in op['swaps']]
    last=swaps[-1]
    lo,hi=c['after']['ticks'][0]
    active_after=lo<=last['tick_after']<hi
    need(last['target_pool'] and last['spot_after_x96']==c['after']['spot_x96']
         and (not c['gas'] or active_after), 'Final main out of range after replacement or spot mismatch')
    return active,active_after


def verify_cycle(c,arm):
    start=c['move_before']['elapsed']
    before,after=c['before'],c['after']
    maturity=max(start+600,before['last_adjustment']+(172800 if arm=='interval' else 43200))
    need(start==DAY*c['day'] and 60<=c['jitter']<=300 and before['elapsed']==after['elapsed'],
         'Clock')
    need(before['share_total']==after['share_total'] and before['liability']==after['liability']
         and raw(before,'entrant')==raw(after,'entrant'), 'Rights drift on replacement')
    for a,b in [(c['move_before'],c['move_after']),(c['intervening']['before'],c['intervening']['after']),
                (before,after)]:
        for i in (0,1):
            # Synthetic keeper and actor owner coincide. Count the wallet once.
            need(a['trader']==a['keeper'] and b['trader']==b['keeper'] and
                 sum(int(b[k][i])-int(a[k][i]) for k in
                     ('trader','entrant','actor_contract','pool_manager','idle','compound',
                      'burn','liability','dust'))==0, 'Unfunded movement')
    for op in c['operations']:
        gas(op['gas'],op['label']=='entry')
    if not c['gas']:
        need(before==after and not c['swaps'] and not c['observations'][-1]['ready']
             and not any(op['label']=='replace' for op in c['operations']), 'Hidden replacement')
        return
    need(before['elapsed']==maturity+c['jitter'] and c['side'] in (1,2), 'Early or delayed execution')
    obs=c['observations']
    need(obs[0]['offset']==0 and obs[-1]['offset']+start==maturity
         and obs[-1]['ready'] and not any(o['ready'] for o in obs[:-1])
         and all(o['sides']==[c['side']]*2 and o['identity']==obs[0]['identity'] for o in obs)
         and all(0<b['offset']-a['offset']<=300 for a,b in zip(obs,obs[1:])), 'Confirmation evidence')
    need([o['elapsed']-start for o in c['operations'] if o['label']=='observe']==[o['offset'] for o in obs]
         and c['collected']==[['0','0']] and c['operations'][-1]['gas']==c['gas']
         and c['operations'][-1]['label']=='replace', 'Replacement evidence')
    need(after['last_adjustment']==after['elapsed'] and not set(before['ids']).intersection(after['ids']),
         'Unexpected LP reuse')


def measure(arm,cycles,control,ledger):
    first=control[0]['move_before']
    need(first==cycles[0]['move_before'] and len(cycles)==4, 'Initial inventory')
    prev=first
    adds=ZERO
    market=ZERO
    work=ZERO
    replace=ZERO
    details=[]
    for c,base in zip(cycles,control,strict=True):
        pair(c,base)
        verify_cycle(c,arm)
        mb,ma,a,b=(c[k] for k in ('move_before','move_after','before','after'))
        u,v=(c['intervening'][k] for k in ('before','after'))
        continuity(prev,mb)
        continuity(ma,u)
        continuity(v,a)
        adds=add(adds,paid(c))
        market=add(market,sub(equity(ma),equity(mb)))
        work=add(work,sub(sub(equity(v),equity(u)),paid(c)))
        replace=add(replace,sub(equity(b),equity(a)))
        active,active_after=price_state(c)
        details.append(dict(day=c['day'],main_active_on_arrival=active,
            main_active_after=active_after,trigger_side=c['side'],
            status='adjusted' if c['gas'] else ('cooldown' if c['side'] else 'inside'),
            decision_after_market_seconds=a['elapsed']-mb['elapsed'],
            adjustment_cost_bps=show(10000*usd(sub(principal(a),principal(b)),marks(a))/
                                     usd(principal(a),marks(a))) if c['gas'] else None))
        prev=b
    final=marks(prev)
    net=sub(sub(equity(prev),equity(first)),adds)
    need(net==add(market,work,replace) and adds==sub(raw(first,'entrant'),raw(prev,'entrant')),
         'Period bridge')
    # There is no swap earning further position fees after the final
    # harvest except a replacement while both PoPL positions are closed.
    end=cycles[-1]['operations']
    h,=[i for i,op in enumerate(end) if op['label']=='harvest']
    need(all(not op['swaps'] or op['label']=='replace' for op in end[h+1:]), 'Unharvested tail')
    gas_total=sum(gas(c['gas']) for c in cycles if c['gas'])
    setup=0 if arm=='baseline' else gas(ledger['policy']['setup']['gas'])
    value=usd(equity(prev),final)
    return value,dict(steps=details,adjustments=sum(bool(c['gas']) for c in cycles),
        padded_replacements=gas_total,one_time_padded_setting=setup,
        contribution_raw=list(map(str,adds)),ending_holder_raw=list(map(str,equity(prev))),
        ending_principal_usd=show(usd(principal(prev),final)),ending_holder_usd=show(value),
        new_funded_lp_usd=show(usd(sub(raw(prev,'liability'),raw(first,'liability')),final)),
        versus_untraded_assets_at_end_usd=show(usd(net,final)),
        change_at_initial_marks_after_inputs_usd=show(usd(net,marks(first))),
        change_bridge_initial_marks={k:show(usd(v,marks(first))) for k,v in
            [('market_inventory',market),('interim_net',work),('replacement_inventory',replace)]})


def late_check(rows):
    capture=load(OUT/'CATCHUP.json','e2d7af94f4a1620a415ac5b697fc658ab1a27278b776906f65657e30de83d95b')
    late=capture['control']
    held=rows['whipsaw','interval']['cycles'][-1]
    normal=rows['whipsaw','baseline']['cycles'][-1]
    need(capture['source']==SUFFIX and capture['rights']==rows['whipsaw','interval']['rights']
         and held['decision']=='cooldown' and held['after']==held['before'], 'Missing cooldown')
    a,b=late['before'],late['after']
    need(a==dict(held['after'],elapsed=a['elapsed']) and
         a['elapsed']==a['last_adjustment']+172800+late['jitter']==b['elapsed']
         and 60<=late['jitter']<=300, 'Delayed price or eligibility')
    samples=late['observations']
    need([o['offset'] for o in samples]==[0,240,480,600,840,900]
         and [o['ready'] for o in samples]==[False]*5+[True]
         and all(o['sides']==[1,1] and o['identity']==samples[0]['identity'] for o in samples),
         'Invalid late window')
    for op in late['operations']:
        gas(op['gas'])
    need(late['swaps']==normal['swaps'] and late['gas']==normal['gas']
         and b==dict(normal['after'],elapsed=b['elapsed'],last_adjustment=b['elapsed']),
         'Unexpected differences beyond clocks')
    pre=usd(equity(a),marks(a))
    post=usd(equity(b),marks(b))
    need(show(pre-post)==late['marked_cost_usd'] and show(post)==late['final_holder_usd'],
         'Late mark mismatch')
    return dict(pre_adjustment_lead_usd=show(pre-post), late_cost_usd=show(pre-post),
                after_vs_baseline_usd=show(post-usd(equity(normal['after']),marks(normal['after']))),
                elapsed_seconds=a['elapsed']-normal['after']['elapsed'],
                padded_replacement=gas(late['gas']), compared_snapshot_exceptions=['elapsed','last_adjustment'])


def main():
    ledgers={k:load(TURNS if k=='baseline' else CMP/(k.upper()+'.json'),v) for k,v in PINS.items()}
    new=load(OUT/'BRANCHES.json',SUFFIX)
    rows={(r['market'],r['arm']):r for r in new}
    need(len(new)==len(rows)==9,'Incomplete path grid')
    reports={}
    for path in PATHS:
        results={}
        for arm,ledger in ledgers.items():
            cycles=ledger['cycles']
            if path!='reversal':
                r=rows[path,arm]
                need(r['initial_checkpoint']==ledger['snapshots']['after1'] and r['source_ledger']==PINS[arm]
                     and r['graph']==ledger['graph'] and r['rights']['active']==1000 and not
                     (r['public_transactions'] or r['deployment'] or r['sealing']), 'Wrong prefix')
                cycles=cycles[:1]+r['cycles']
            if arm=='baseline':
                control=cycles
            value,metrics=measure(arm,cycles,control,ledger)
            if arm=='baseline':
                reference=value
            metrics['difference_vs_85_12_usd']=show(value-reference)
            results[arm]=metrics
        reports[path]=dict(arms=results,zzz_usd18=[c['move_after']['prices_lo'][1] for c in control])
    negatives=[]
    for field in ('marks','clock','budget','funding'):
        c=copy.deepcopy(rows['rise','interval']['cycles'][1])
        if field=='marks':
            c['before']['prices_lo'][1]='1'
        elif field=='clock':
            c['before']['elapsed']-=60
            c['after']['elapsed']-=60
        elif field=='budget':
            c['gas']['padded']-=1
            c['operations'][-1]['gas']['padded']-=1
        else:
            c['after']['liability'][0]=str(int(c['after']['liability'][0])+1)
        try:
            pair(c,rows['rise','baseline']['cycles'][1])
            verify_cycle(c,'interval')
        except ValueError as exc:
            negatives.append([field,str(exc)])
        else:
            raise ValueError('Accepted alteration')
    return dict(paths=reports,whipsaw_flat_extension=late_check(rows),altered_input_refusals=negatives,source_sha256=PINS,
                branches_sha256=SUFFIX,production_approved=False)


if __name__=='__main__':
    sys.stdout.buffer.write((json.dumps(main(),indent=2,sort_keys=True)+'\n').encode())
