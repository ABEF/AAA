"""Continuous 21-day scenario from the pinned 999-active V12 book."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from series import (run, accounting, need, STAMP, DAY, number, screen, project, selector,
                    CONF, prices, mode, rebalance, observe, step_price, crosses, CLAIM, hash_rows)


def components(s, nft):
    return [s.get('rewards', 'claimableComponents(uint256,address)', nft, coin) for coin in s.legs]


def request(s, index, zzz=False, dollars=120):
    nft = s.ids[index]
    owner = s.other if index == 999 else s.gov
    coin = s.legs[int(zzz)]
    grow = int(s.one('membership', 'eligible(uint256)', nft))
    low = s.get('oracle', 'priceBounds(address)', coin)[0]
    scale = 10**s.one('oracle', 'tokenDecimals(address)', coin)
    amount = (dollars*10**18*scale + low-1)//low
    fingerprint = s.one('protocol_policy','entryFingerprint()')
    sig = 'executeReviewed((uint256,bytes32,address,uint256,uint128,uint256,bool),uint16,bytes32)'
    tx = s.tx(owner,'activation_entry',sig,nft,s.pool,coin,amount,1,s.until,grow,300,fingerprint,
              gas=32_000_000)
    tx['value'] = hex(0 if zzz else amount)
    need(tx['data'][:10]=='0x6169e438', 'Wrong contribution profile')
    if zzz:
        s.step('approve exact ZZZ',s.tx(owner,'zzz','approve(address,uint256)',
                                       number(s.a['activation_entry']),amount))
    return tx, grow


def contribute(s, index, zzz=False, dollars=120, *, incumbent=None):
    nft = s.ids[index]
    other = s.ids[incumbent if incumbent is not None else (1 if index != 1 else 2)]
    tx, growth = request(s,index,zzz,dollars)
    before = s.state
    old = [components(s,t) for t in (other,nft)]
    earlier = s.legs_now()
    result,tr,diff = screen.entry(s.node, tx, before)
    s.state = project(s.node, before, diff)
    proof = accounting.audit_entry(s.node,s.ctx,before,s.state,tx,tr,other,expected_legs=len(earlier))
    current = [components(s,t) for t in (other,nft)]
    for prior,now in zip(old,current,strict=True):
        need(all(c>=a for row,new in zip(prior,now,strict=True)
                 for a,c in zip(row,new,strict=True)), 'Accrued rights fell')
    if not growth:
        need(current[1] == old[1] == [[0,0],[0,0]],'Entrant captured old LP fees')
        s.active += 1
    if zzz:
        need(not s.one('zzz','allowance(address,address)',number(tx['from']),number(tx['to'])),
             'Entrant allowance not consumed')
    need(earlier == s.inspect('growth' if growth else 'activation') == s.current,
         'Contribution replaced LP')
    s.last_rights = s.full_rights()
    s.entries.append(dict(elapsed=s.stamp-STAMP,ordinal=index+1,growth=bool(growth),
                          positions=len(earlier),asset='ZZZ' if zzz else 'ETH',usd=dollars,
                          gas=result,checks=proof,rights=s.last_rights['rights_sha256']))
    print('growth' if growth else 'activate',index+1,len(earlier),'positions',result['padded'],flush=True)
    return tx


def move(s, day, side, expected):
    s.advance(day*DAY)
    _,spot = step_price(s,side)
    prices(s,spot)
    need(s.get(CONF,'marketSides(uint256)',s.bucket)==[side,side], 'Independent side')
    return spot


def adjustment(s, day, side, jitter, expected, entry=None):
    need(60 <= jitter <= 300,'Jitter bounds')
    move(s,day,side,expected)
    for i, t in enumerate((0,240,480,600)):
        if t:
            s.advance(day*DAY+t)
        if i==1 and entry:
            contribute(s,*entry)
        ready, obs = observe(s)
        need(ready == [int(t==600)] and obs[1:] == [STAMP+day*DAY,s.stamp,side],
             'Carried sample or freshness')
        if not i:
            identity = obs[0]
        need(identity == obs[0] != 0, 'Unexpected identity drift')
    s.advance(day*DAY+600+jitter)
    s.upkeep('replace',expected)


def pay(s, index):
    nft = s.ids[index]
    who = s.other if index==999 else s.gov
    verified = []
    before = s.legs_now()
    for coin in s.legs:
        entitled = s.one('rewards',CLAIM,nft,coin)
        funds = s.cash(who,coin)
        liability = s.one('rewards','liabilities(address)',coin)
        need(entitled > 0, 'Expected earned LP')
        out,_ = s.step('claim',s.tx(who,'rewards','claim(uint256,address)',nft,coin),claim=True)
        need(out==[entitled] and funds+entitled==s.cash(who,coin) and
             not s.one('rewards',CLAIM,nft,coin) and
             s.one('rewards','liabilities(address)',coin)==liability-entitled==s.cash('rewards',coin),
             'Claim or its backing')
        verified.append(str(entitled))
    need(before==s.legs_now() and s.last_rights==s.full_rights(), 'Claim moved principal')
    s.results.setdefault('claims',[]).append(dict(ordinal=index+1,paid=verified,elapsed=s.stamp-STAMP))


def journey(s):
    # All operations in this function are serial. No snapshot rollback between days.
    s.advance(3600)
    contribute(s,0)
    s.step('enable optional residual',mode(s,1))
    s.reject('pending geometry cannot skip cooldown',rebalance(s),'InvalidState')
    move(s,1,1,2)
    s.upkeep('replace',2)
    s.advance(2*DAY)
    s.main, s.residual = s.current
    crosses(s)
    prices(s,s.spot())
    s.upkeep('harvest')
    opened = contribute(s,999)
    s.reject('duplicate activation',opened,'InvalidState','Unauthorized','InvalidAmount')
    contribute(s,999,True)
    s.advance(3*DAY)
    s.upkeep('compound')
    adjustment(s,5,2,127,2,(0,False))
    s.advance(6*DAY)
    s.step('disable without immediate withdrawal',mode(s,0))
    need(len(s.legs_now())==2,'Early close')
    contribute(s,999,False)
    s.upkeep('replace',1)
    s.advance(8*DAY)
    contribute(s,999,True)
    s.step('enable again',mode(s,1))
    move(s,9,1,2)
    s.upkeep('replace',2)
    s.advance(10*DAY)
    s.upkeep('harvest')
    pay(s,999)
    adjustment(s,12,2,300,2,(999,False))
    s.advance(14*DAY)
    s.step('merge again',mode(s,0))
    s.upkeep('replace',1)
    adjustment(s,16,1,60,1,(0,True))
    s.advance(18*DAY)
    s.step('reopen when needed',mode(s,1))
    move(s,19,2,2)
    s.upkeep('replace',2)
    s.advance(21*DAY)
    contribute(s,999,False)
    s.upkeep('harvest')
    pay(s,0)


if __name__ == '__main__':
    run(journey)
