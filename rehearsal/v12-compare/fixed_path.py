"""Independent, offline path, contribution and decision checks for the two controls."""
from collections import defaultdict
from copy import deepcopy
from fractions import Fraction
from pathlib import Path
import argparse
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from branches import BASE, SOURCE, screen, need, record, compare_marks, delta
from mint_debt import accounting, check, CASH

FOLDER=BASE.parent.parent/'v12-compare-20261214'
FILES={'THRESHOLD':'928c62848676cf17593b2e67ce6fa97c0d54e48dd65b16af8a8cf3106a0eeecc',
       'INTERVAL':'2debcda364d680b378912c5f3beb349f8ae9afda8d5624a296c5aba2d3be77bf'}


def distance(row, field):
    """Fraction of centre-to-boundary distance in ZZZ-in-ETH price space."""
    center=int(row['center_x96'])
    spot=int(row[field])
    side=1 if spot<center else 2
    edge=accounting._sqrt(row['ticks'][0][side-1])
    progress=Fraction((center**2-spot**2)*edge**2,(center**2-edge**2)*spot**2)
    need(progress>=0,'Wrong tick side')
    return progress,side


def same_work(base,c):
    need(base['day']==c['day'] and base['jitter']==c['jitter'] and
         base['move_after']['spot_x96']==c['move_after']['spot_x96'],'Different market endpoint')
    for key in ('move_before','move_after','before','after'):
        compare_marks(c[key],base[key])
    for key in ('before','after'):
        compare_marks(c['intervening'][key],base['intervening'][key])
    need(c['intervening']['kind']==base['intervening']['kind'],'Work choice')
    def debit(row):
        return delta(row['intervening']['after'],row['intervening']['before'],'entrant')
    need(debit(base)==debit(c)==list(map(int,c['intervening']['entrant_debit'])),'Different raw top-up')
    for pre,post in ((c['move_before'],c['move_after']),
                     (c['intervening']['before'],c['intervening']['after']),(c['before'],c['after'])):
        for i in [0,1]:
            need(sum(delta(pre,post,k)[i] for k in CASH)==0,'Cash imbalance')


def verify(base,control):
    need(control['baseline']==SOURCE and control['initial_checkpoint']==base['initial_checkpoint']
         and control['trader_is_keeper'] and not control['entrant_is_trader'],'Wrong initial identity')
    threshold=control['epochs']['threshold_bps']
    period=control['epochs']['interval']
    need((threshold,period) in ((9000,43200),(8500,172800)),'Policy')
    decisions=[]
    rounding=[]
    costs=defaultdict(list)
    for b,c in zip(base['cycles'],control['cycles'],strict=True):
        same_work(b,c)
        for op in c['operations']:
            costs[op['label']].append(op['gas']['padded'])
        records=[c['move_after'],c['intervening']['after'],c['before'],c['before']]
        distances=[]
        for point,observation in zip(records,c['observations'],strict=True):
            sides=[]
            for field in ('spot_x96','reference_x96'):
                fraction,side=distance(point,field)
                sides.append(side if 10000*fraction>=threshold else 0)
                distances.append(fraction)
            need(sides==observation['sides'],'Directional price test')
            stamp=c['move_before']['elapsed']+observation['offset']
            need((stamp-point['last_adjustment']<period)==observation['cooldown'],'Cooldown disagreement')
        if c['decision']=='replace':
            need(c['observations'][-1]['ready'] and c['before']['elapsed']-
                 c['before']['last_adjustment']>=period,'Early replacement')
            rounding.append(check(c)['mint_minus_immediate_close'])
        else:
            need(c['before']==c['after'] and not c['swaps'] and c['gas'] is None,'Hidden movement')
        if threshold==9000:
            need(max(distances)<Fraction(9,10) and c['decision']=='hold'
                 and not any(o['recorded'] for o in c['observations']),'Alternative would diverge')
        decisions.append(dict(day=c['day'],reason=c['reason'],max_observed_progress_ppm_floor=int(max(distances)*10**6)))
    last=control['cycles'][-1]
    actions=last['operations']
    end=max(index for index,op in enumerate(actions) if op['label']=='harvest')
    need(all(not op['swaps'] or op['label']=='replace' and op['collected']==[['0','0']]
             for op in actions[end+1:]),'Uncovered last swap')
    return dict(decisions=decisions,raw_rounding=rounding,
                costs_by_label={k:dict(count=len(v),padded_total=sum(v)) for k,v in costs.items()})


def run():
    base=screen.load(BASE,SOURCE)
    checks={}
    for name,pin in FILES.items():
        control=screen.load(FOLDER/(name+'.json'),pin)
        checks[name]=verify(base,control)
    failures=[]
    original=base['cycles'][2]
    for key in ('oracle','amount','target'):
        altered=deepcopy(control['cycles'][2])
        if key=='oracle':
            altered['before']['prices_lo'][1]='1'
        elif key=='amount':
            paid=altered['intervening']['after']['entrant']
            paid[1]=str(int(paid[1])+1)
        else:
            altered['move_after']['spot_x96']=altered['before']['spot_x96']
        try:
            same_work(original,altered)
        except ValueError as exc:
            failures.append(str(exc))
        else:
            raise ValueError('Accepted alteration')
    return dict(controls=checks,manual_alteration_refusals=failures,source=SOURCE,files=FILES,
                live_calls=0,production_approved=False)


if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('--output',type=Path,required=True)
    opt=cli.parse_args()
    need(not opt.output.exists(),'Existing result')
    proof=run()
    record(opt.output,proof)
    print(proof['manual_alteration_refusals'])
