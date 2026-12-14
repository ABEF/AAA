"""Settle only the outstanding 48h adjustment at a flat price.

Resume day 11 and reconstruct the missing prefix using only prestate deltas
at the original projected gas. Do not rerun prior estimates or test suites.
"""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from continuation import (Market, STAMP, CONF, ALTERNATIVES, screen, need, prices, record,
                          number, hash_rows, observe, delta, restore, move, segment)
from maintenance import project
from mint_debt import check
from review import PINS, SUFFIX, OUT, load, equity, marks, show, sub, usd


class Restore(Market):
    replay = True

    def step(self,label,tx,**options):
        if not self.replay:
            return super().step(label,tx,**options)
        op=next(self.work)
        g=op['gas']
        need((label,self.stamp-STAMP)==(op['label'],op['elapsed']) and
             21000<=g['call_gas']==g['padded']==(g['estimate']*125+99)//100<=g['cap']==24000000,
             'Expected prefix operation')
        diff=self.trace(dict(tx,gas=hex(g['call_gas'])),True)
        self.state=project(self.node,self.state,diff)
        self.prefix_count+=1
        return None


def reconstruct(s,ledger,suffix):
    # Rebuild an input state for the new question, without resending
    # transactions or assuming the original US dollar result is a balance.
    s.prefix_count=0
    last=int(ledger['cycles'][0]['move_after']['spot_x96'])
    for c in suffix['cycles']:
        t=c['move_before']['elapsed']
        s.work=iter(c['operations'])
        s.advance(t,False)
        prices(s,last)
        last=int(c['move_after']['spot_x96'])
        move(s,last)
        for sample in c['observations']:
            wait=sample['offset']
            if wait:
                s.advance(t+wait,False)
                prices(s,last)
            if wait==240:
                s.step('harvest',s.tx(s.gov,'vault','collectFees(uint256,uint256)',s.bucket,s.until))
            if sample['sides'][0] and t+wait>=c['earliest']-900:
                s.step('observe',s.tx(s.gov,CONF,'observe(uint256)',s.bucket))
        s.advance(c['before']['elapsed'],False)
        prices(s,last)
        if c['gas']:
            s.step('replace',s.tx(s.gov,'vault','rebalance(uint256,uint128,uint256)',s.bucket,1,s.until))
            s.current=s.legs_now()
            s.visited.update(s.current)
        need(next(s.work,None) is None and hash_rows(s.point('checkpoint'))==hash_rows(c['after']) and
             s.full_rights()==suffix['rights'],'Prefix mismatch')
    s.replay=False
    s.ops=[]
    return last


def settle(s,last,c):
    earliest=c['earliest']
    need(c['decision']=='cooldown' and not c['active_at_move'] and
         earliest==s.group_now()[6]-STAMP+172800 and not s.one(CONF,'ready(uint256)',s.bucket),
         'Wrong outstanding adjustment')
    start=earliest-900
    samples=[]
    for offset in (0,240,480,600,840,900):
        s.advance(start+offset,False)
        prices(s,last)
        sides=s.get(CONF,'marketSides(uint256)',s.bucket)
        result,obs=observe(s)
        need(sides==[1,1] and obs[1:]==[STAMP+start,s.stamp,1] and
             result==[int(offset==900)] and result==[s.one(CONF,'ready(uint256)',s.bucket)]
             and (not samples or hash_rows(obs[0])==samples[0]['identity']),'Clock or condition drift')
        samples.append(dict(offset=offset,identity=hash_rows(obs[0]),sides=sides,ready=bool(result[0])))
    # Use a fixed 180-second scheduled wait under constant market and fresh feed rounds.
    s.advance(earliest+180,False)
    prices(s,last)
    pre=s.point('cooldown and jitter elapsed')
    # Canonicalize in-memory id tuples and persisted arrays identically.
    need(hash_rows(pre)==hash_rows(dict(c['after'],elapsed=earliest+180)), 'Intervening movement')
    need(s.one(CONF,'ready(uint256)',s.bucket),'Cooldown or confirmation refusal')
    s.upkeep('replace',2)
    post=s.point('late adjustment')
    segment(s,pre,post)
    op=s.ops[-1]
    result=dict(index=5,day=15,side=1,before=pre,after=post,operations=s.ops,gas=op['gas'],
                collected=op['collected'],swaps=op['swaps'],observations=samples,jitter=180,
                earliest=earliest,wait_from_day14_seconds=pre['elapsed']-c['after']['elapsed'])
    # No intervening trades, additions, claims or harvestable receipts.
    steady=dict(before=pre,after=pre)
    result['rounding']=check(dict(result,move_before=pre,move_after=pre,intervening=steady))['mint_minus_immediate_close']
    result['marked_cost_usd']=show(usd(sub(equity(pre),equity(post)),marks(pre)))
    result['final_holder_usd']=show(usd(equity(post),marks(post)))
    need(s.last_rights==s.full_rights() and s.node.head()['stateRoot']==s.head['stateRoot'] and
         not s.node.reconstruct and s.spot()==int(op['swaps'][0]['spot_after_x96']), 'Rights or state')
    return result


if __name__=='__main__':
    cli=screen.parser()
    cli.add_argument('--prefix',type=Path,required=True)
    args=cli.parse_args()
    ledger=load(ALTERNATIVES/'INTERVAL.json',PINS['interval'])
    tail,=[r for r in load(OUT/'BRANCHES.json',SUFFIX) if (r['arm'],r['market'])==('interval','whipsaw')]
    need(tail['source_ledger']==PINS['interval'] and
         tail['initial_checkpoint']==ledger['snapshots']['after1'],'Prefix source')
    args.output.mkdir(exist_ok=False)
    ctx,info,accounts,owned=screen.restart(args,args.output)
    with owned as node:
        s=Restore(node,ctx,info,accounts,args.output)
        restore(s,'interval',args.prefix,ledger)
        last=reconstruct(s,ledger,tail)
        result=settle(s,last,tail['cycles'][-1])
        record(args.output/'result.json',dict(control=result,prefix_diff_calls=s.prefix_count,
               graph=screen.GRAPH_SHA,rights=s.last_rights,source=SUFFIX,production_approved=False,
               public_transactions=0,deployment=False,sealing=False))
        print(result['marked_cost_usd'],result['final_holder_usd'],result['wait_from_day14_seconds'])
