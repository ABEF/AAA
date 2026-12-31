"""Paired guarded maintenance on one evolving overlay. Advance only empty local blocks."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from vault_pair import laboratory, need, ENTRY, accounting, STAMP, number
from series import DAY, CONF, mode, rebalance, observe, prices, crosses, step_price
from journey import request, components


def contribution(s,ordinal,zzz):
    index=ordinal-1
    tx,growing=request(s,index,zzz)
    prior=s.state
    ids=s.legs_now()
    clock=s.group_now()[6]
    incumbent=s.ids[1]
    old=components(s,incumbent)
    name=('grow' if growing else 'activate')+(' ZZZ' if zzz else ' ETH')+' legs '+str(len(ids))
    _,calls=s.compare(name,tx,budget=ENTRY)
    proof=accounting.audit_entry(s.node,s.ctx,s.variant(prior),s.variant(s.state),tx,calls,incumbent,
                                 expected_legs=len(ids))
    need(s.legs_now()==ids and s.group_now()[6]==clock,'Reset on contribution')
    now=components(s,incumbent)
    need(all(a<=b for row,col in zip(old,now,strict=True) for a,b in zip(row,col,strict=True)),
         'Incumbent rights fell')
    if not growing:
        need(components(s,s.ids[index])==[[0,0],[0,0]],'Inherited prior LP earnings')
        s.active+=1
    if zzz:
        need(not s.one('zzz','allowance(address,address)',number(tx['from']),number(tx['to'])),
             'Unspent allowance')
    s.last_rights=s.full_rights()
    s.entries.append(dict(ordinal=ordinal,settlement=proof,rights=s.last_rights['rights_sha256']))


def lifecycle(s):
    s.start()
    original=s.step
    def step(label,tx,**kwargs):
        if label in ('replace','harvest','compound','observe'):
            return s.compare(label,tx)
        return original(label,tx,**kwargs)
    s.step=step
    s.advance(3600)
    contribution(s,1,False)
    s.step('request residual',mode(s,1))
    s.reject_pair('cooldown',rebalance(s),'InvalidState')
    s.advance(DAY)
    _,spot=step_price(s,1)
    prices(s,spot)
    s.upkeep('replace',2)
    s.advance(2*DAY)
    s.main,s.residual=s.current
    crosses(s)
    prices(s,s.spot())
    s.upkeep('harvest')
    contribution(s,1000,False)
    contribution(s,1000,True)
    s.advance(3*DAY)
    s.upkeep('compound')
    s.advance(5*DAY)
    _,spot=step_price(s,2)
    prices(s,spot)
    need(s.get(CONF,'marketSides(uint256)',s.bucket)==[2,2],'Independent reference')
    for offset in (0,240,480,600):
        if offset:
            s.advance(5*DAY+offset)
        if offset==240:
            contribution(s,1,False)
        ready,obs=observe(s)
        need(ready==[int(offset==600)] and obs[1:]==[STAMP+5*DAY,s.stamp,2], 'Window')
        if not offset:
            identity=obs[0]
        need(identity==obs[0]!=0,'Observation identity drift')
    s.advance(5*DAY+727)
    s.upkeep('replace',2)
    s.advance(6*DAY)
    s.step('disable residual',mode(s,0))
    need(len(s.legs_now())==2,'Early close')
    contribution(s,1000,False)
    s.upkeep('replace',1)
    s.advance(8*DAY)
    contribution(s,1000,True)
    need(s.last_rights==s.full_rights() and s.active==1000,'Final rights')
    s.results.update(previous_merge=s.origin,changes=s.maintenance,contributions=s.entries,
                     final=s.last_rights,elapsed=s.stamp-STAMP)


if __name__=='__main__':
    with laboratory() as pair:
        lifecycle(pair)
