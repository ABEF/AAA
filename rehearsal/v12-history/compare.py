"""Conditional paired history study. No execution, configuration or keeper integration."""
from collections import Counter
import json

from archive import FOLDER, read_history
from capture import need
from portfolio import adjust, amounts, initial, threshold_side, _spot_ok
from tape import (DAY, START, STOP, UNIT, ZERO, Observations, add, attribute,
                  reconstruct, summary, value, window)
from timing import Timing


POLICIES={'85/12':(8500,12),'90/12':(9000,12),'85/48':(8500,48)}
BASE='85/12'
BPS=200  # assumed spot and gross venue screens, not adopted parameters
SEED='zzz-market-01'


def active(leg,tick):
    return leg is not None and leg[0]<=tick<leg[1]


def scales(pair,n):
    return tuple(x*n for x in pair)


class Trial:
    def __init__(self,opening,start,budget,policy,observer,seed,width):
        self.bps,hours=POLICIES[policy]
        self.clock=Timing(start,seed,hours*3600)
        self.observer=observer
        self.width=width
        m=opening.market
        self.center=m.sqrt_x96
        self.main=initial(budget,self.center,width_bps=width)
        need(active(self.main,m.tick) and all(m.gross.get(i,0)+self.main[2]<=m.max_per_tick
                                             for i in self.main[:2]),'Opening range')
        self.deposit=amounts(self.main,self.center,True)
        self.residual=None
        self.idle=self.gross=self.pending=self.dust=self.units=self.reserve=ZERO
        self.served=ZERO
        self.seconds=Counter()
        self.blocks=Counter()
        self.reasons=Counter()
        self.trades=[]
        self.time=start
        self.harvest_at=start+3600

    def accrue(self,now,f):
        need(now>=self.time,'Time regression')
        dt=now-self.time
        self.time=now
        m=f.market
        outside=not active(self.main,m.tick)
        self.seconds['total']+=dt
        if outside:
            self.seconds['main_out']+=dt
            self.seconds['both_out']+=dt*int(not active(self.residual,m.tick))
            self.seconds['main_out_with_depth']+=dt*int(bool(m.liquidity))
        if self.residual:
            self.seconds['two_positions']+=dt
        if m.liquidity:
            self.seconds['external_active']+=dt

    def harvest(self):
        combined=add(self.dust,self.pending)
        units=tuple(x//20 for x in combined)
        self.dust=tuple(x%20 for x in combined)
        self.units=add(self.units,units)
        self.reserve=add(self.reserve,units)
        self.pending=ZERO

    def principal(self,p):
        return add(amounts(self.main,p),amounts(self.residual,p),self.idle,self.reserve)

    def replace(self,m,reference):
        # A refused atomic operation cannot harvest, change legs or consume reserves.
        extra=tuple(x//20 for x in add(self.pending,self.dust))
        before=add(self.principal(m.sqrt_x96),extra)
        decision=adjust(before,m.sqrt_x96,reference,m.quote,tick=m.tick,width_bps=self.width,
                        max_spot_bps=BPS,slippage_bps=BPS)
        if decision['reason']:
            self.reasons[decision['reason']]+=1
            return False
        self.harvest()
        p=decision['spot_x96']
        swap=decision['swap']
        paid=list(before)
        if swap:
            i=int(not swap['zero_for_one'])
            paid[i]-=swap['amount_in']
            paid[1-i]+=swap['amount_out']
        self.main,self.residual,self.idle=(decision[k] for k in ('main','residual','idle'))
        self.center=decision['center_x96']
        self.served=add(self.served,self.reserve)
        self.reserve=ZERO
        need(tuple(paid)==add(amounts(self.main,p,True),amounts(self.residual,p,True),self.idle),
             'Replacement debt does not reconcile')
        mark=m.sqrt_x96
        self.trades.append(dict(at=self.time,source=m.last,main=self.main,residual=self.residual,
                                spot_x96=mark,reference_x96=reference,post_x96=p,
                                swap_input=swap['amount_in'] if swap else 0,
                                input_eth=swap['zero_for_one'] if swap else None,
                                execution_cost_wei=value(before,mark)-value(tuple(paid),mark),
                                restored_mark_cost_wei=value(before,mark)-value(self.principal(mark),mark)))
        return True

    def check(self,f):
        m=f.market
        instant=self.time
        p=m.sqrt_x96
        ref=None
        side=0
        if self.observer is None:
            self.blocks['unqualified']+=1
        elif not m.liquidity:
            self.blocks['empty']+=1
        elif instant-f.last_swap>300:
            self.blocks['no_recent_trade']+=1
        else:
            local=threshold_side(self.center,*self.main[:2],p,self.bps)
            ref=self.observer.read(instant)
            if ref is None:
                self.blocks['no_recent_observer']+=1
            elif not _spot_ok(p,ref,BPS):
                self.blocks['disagree']+=1
            elif local==0:
                self.blocks['inside']+=1
            elif threshold_side(self.center,*self.main[:2],ref,self.bps)!=local:
                self.blocks['different_side_or_below']+=1
            else:
                self.blocks['both']+=1
                side=local
        self.clock.step(side,lambda:self.replace(m,ref))

    def advance(self,to,f,inclusive):
        while True:
            when=min(self.clock.next_at,self.harvest_at)
            if when>to or (when==to and not inclusive):
                break
            self.accrue(when,f)
            if when==self.harvest_at:
                self.harvest()
                self.harvest_at+=3600
            if when==self.clock.next_at:
                self.check(f)
        self.accrue(to,f)

    def run(self,path,start,end):
        prev=path[0]
        for f in path[1:]:
            # All observed logs in chain order precede a check at the same second.
            self.advance(f.time,prev,False)
            if f.kind=='swap':
                income=attribute(f,self.main,self.residual)
                self.gross=add(self.gross,income)
                self.pending=add(self.pending,income)
            prev=f
        self.advance(end,prev,True)
        self.harvest()  # common final settlement, including the last partial hour
        p=prev.market.sqrt_x96
        principal=self.principal(p)
        rewards=scales(self.units,18)
        holders=value(add(principal,rewards),p)
        held=value(self.deposit,p)
        counts=self.clock.summary()
        need(self.seconds['total']==end-start and sum(self.blocks.values())==counts['checks']
             and counts['accepted']==len(self.trades) and counts['rejected']==sum(self.reasons.values()),
             'Clock accounting')
        need(self.gross==add(rewards,self.units,self.units,self.dust) and
             self.units==add(self.reserve,self.served) and max(self.dust)<20,'80/10/5/5')
        side=threshold_side(self.center,*self.main[:2],p,self.bps)
        return dict(clock=counts,checks=self.blocks,failures=self.reasons,seconds=self.seconds,
                    end_main_active=active(self.main,prev.market.tick),end_local_side=side,
                    end_main=self.main,end_residual=self.residual,end_idle=self.idle,
                    next_cooldown_end=self.clock.last_adjustment+self.clock.interval,
                    initial=self.deposit,principal=principal,fees=self.gross,unit5=self.units,dust=self.dust,
                    compound_reinvested=self.served,compound_remaining=self.reserve,
                    gross_fee_wei=value(self.gross,p),funded_reward_wei=value(rewards,p),
                    closing_holder_wei=holders,held_wei=held,vs_hold_wei=holders-held,
                    execution_cost_wei=sum(x['execution_cost_wei'] for x in self.trades),
                    restored_mark_cost_wei=sum(x['restored_mark_cost_wei'] for x in self.trades),
                    replacements=self.trades)


def compare(path,start,end,budget,observer,seed=SEED,width=2500):
    arms={k:Trial(path[0],start,budget,k,observer,seed,width).run(path,start,end) for k in POLICIES}
    need(len({r['initial'] for r in arms.values()})==1,'Opening token mismatch')
    for r in arms.values():
        r['vs_baseline_wei']=r['closing_holder_wei']-arms[BASE]['closing_holder_wei']
    return dict(start=start,end=end,budget_wei=budget,seed=seed,width_bps=width,arms=arms)


def results(rows,marks):
    events=reconstruct(rows)
    obs=Observations(marks)
    path=window(events,START,STOP)
    small=UNIT//10
    sizes=(UNIT//20,small,UNIT//4,UNIT//2,UNIT,5*UNIT,40*UNIT)
    main=[compare(path,START,STOP,b,obs) for b in sizes]
    control=[Trial(path[0],START,b,BASE,None,SEED,2500).run(path,START,STOP) for b in sizes]
    for row,refused in zip(main,control):
        need(refused['clock']['accepted']==refused['clock']['samples']==0,'Missing corroboration')
        row['passive_wei']=refused['closing_holder_wei']
    splits=[]
    for i in range(3):
        a,b=START+17*i*DAY,START+17*(i+1)*DAY
        chunk=window(events,a,b)
        splits.append(dict(market=summary(chunk,a,b),
                           trials=[compare(chunk,a,b,n,obs) for n in (small,UNIT)]))
    seeds=[compare(path,START,STOP,n,obs,seed=f'zzz-market-{i:02}')
           for n in (small,UNIT) for i in (2,3,4,5)]
    wide=[compare(path,START,STOP,n,obs,width=5000) for n in (small,UNIT)]
    total={k:add(*(f.flow[k] for f in events)) for k in ('inputs','outputs','lp_fees','protocol_fees')}
    need(events[-1].market.liquidity==0 and events[-1].market.last[0]==110428709,'End state')
    return dict(full_archive_raw=total,market=summary(path,START,STOP),paired=main,no_qualified_reference=control,
                separate_windows=splits,jitter_sensitivity=seeds,wide=wide)


if __name__=='__main__':
    data=results(*read_history()[:2])
    expected=json.dumps(data,sort_keys=True,indent=2).encode()+b'\n'
    target=FOLDER/'COMPARISON.json'
    if target.exists():
        need(target.read_bytes()==expected,'Historical comparison mismatch')
    else:
        with target.open('xb') as f:
            f.write(expected)
    print('Compared',len(POLICIES),'policies on identical ETH/ZZZ history.')
