"""Independent branch: changing market, out-of-date reviews and a mixed residual."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from journey import run, move, contribute, request, components, CONF, prices, mode, observe, rebalance
from series import STAMP, DAY, accounting, number, screen, need, selector, hash_rows
from fixture import PLAN


def trade(s, target):
    plan = screen.load(Path('cache-q03-fullgraph-20261203/RECONSTRUCTION_PLAN_PRIVATE.json'), PLAN)
    source, = [r for r in plan['actions'] if r['number'] == 1367]
    sender = source['row']['submitted']['from']
    native = target < s.spot()
    limit = (8000 if native else 12_000_000)*10**18
    if not native:
        s.step('allow test trader',s.tx(sender,'zzz','approve(address,uint256)',
                                       number(s.a['external_actor']),limit))
    tx = s.tx(sender,'external_actor','moveTo(uint160,uint256)',target,limit)
    tx['value'] = hex(limit if native else 0)
    s.step('external trade',tx)
    need(s.spot() == target,'Trade did not reach requested spot')
    prices(s,target)


def refuse_price(s, tx):
    before = hash_rows(s.state)
    tr = s.trace(tx)
    need(tr.get('error') and tr.get('output','')[:10] == selector('InvalidPrice(address)'),
         'Unexpected bad feed result '+tr.get('output','')[:10])
    diff = s.trace(tx,True)
    need(set(diff['post']) <= {tx['from']} and set(diff['pre']) <= {tx['from']} and
         set(diff['post'].get(tx['from'],{})) <= {'nonce'} and before == hash_rows(s.state),
         'Mutation on price refusal')
    s.rejections.append(['invalid reference during entry','InvalidPrice(address)'])


def exercise(s):
    s.advance(DAY)
    stale,_ = request(s,999,True)
    amount = accounting._words('0x'+stale['data'][10:])[3]
    s.advance(DAY+301)
    s.reject('expired entry after separate approval',stale,'Expired')
    need(s.one('zzz','allowance(address,address)',number(s.other),number(stale['to']))==amount
         and not s.one('vault','sharesOf(uint256)',s.ids[-1]),'Approval or activation leak')
    s.step('remove expired allowance',s.tx(s.other,'zzz','approve(address,uint256)',
                                           number(stale['to']),0))
    s.step('optional second position',mode(s,1))
    move(s,2,2,2)
    s.upkeep('replace',2)
    s.advance(4*DAY)
    pending,_ = request(s,0)
    # A transfer wins ordering against a still-live wallet review.
    nft = s.ids[0]
    saved = components(s,nft)
    for before,after in [(s.gov,s.other),(s.other,s.gov)]:
        s.step('transfer',s.tx(before,'nft','transferFrom(address,address,uint256)',
                              number(before),number(after),nft))
        need(s.one('nft','ownerOf(uint256)',nft)==number(after) and components(s,nft)==saved,
             'Transfer lost rights')
        if after == s.other:
            s.reject('prior owner after transfer',pending,'Unauthorized')
    need(s.full_rights()==s.last_rights, 'Round trip changed membership')
    bounds = s.get('liquidity','ticks(uint256)',s.current[1])
    target = sum(map(accounting._sqrt,bounds))//2
    trade(s,target)
    s.inspect('mixed after external trade')
    need(all(min(map(int,a))>0 for a in s.series[-1]['raw']),'Expected mixed positions')
    contribute(s,1,False)
    s.advance(7*DAY)
    late,_ = request(s,999)
    s.step('one feed unavailable',s.tx(s.gov,'zzz_feed_b','set(int256,uint256,uint256)',0,s.stamp,s.stamp))
    refuse_price(s,late)
    s.upkeep('harvest')
    s.advance(7*DAY+60)
    contribute(s,999,False)
    need(min(map(int,s.series[-1]['raw'][1]))>0,'Expected mixed secondary during entry')
    # Restore a healthy price after the 301-second observation gap.
    move(s,10,1,2)
    def sample():
        return observe(s)[1]
    first = sample()
    need(first[1:]==[s.stamp,s.stamp,1],'Expected upward sample')
    s.advance(10*DAY+240)
    s.step('bad feed sample',s.tx(s.gov,'eth_feed_a','set(int256,uint256,uint256)',0,s.stamp,s.stamp))
    need(sample()==[0,0,0,0],'Observation not invalidated')
    s.advance(10*DAY+300)
    need(sample()[1]==s.stamp,'Bad evidence reuse')
    s.advance(10*DAY+601)
    start=s.stamp
    need(sample()[1]==start,'Exceeded maximum gap')
    s.reject('old time cannot count',rebalance(s),'InvalidState')
    for elapsed in (240,480,600):
        s.advance(start-STAMP+elapsed)
        need(sample()[1:]==[start,s.stamp,1],'Unexpected sample loss')
    need(s.one(CONF,'ready(uint256)',s.bucket),'Expected mature window')
    old = rebalance(s)
    s.advance(start-STAMP+90+600)
    trade(s,s.group_now()[5])
    need(not s.one(CONF,'ready(uint256)',s.bucket),'Stale readiness during delay')
    s.reject('market reversed during jitter',old,'InvalidState')
    need(sample()==[0,0,0,0],'Returned market did not reset')
    s.advance(12*DAY)
    s.step('pending merge',mode(s,0))
    contribute(s,999,True)
    s.upkeep('replace',1)
    s.advance(15*DAY)
    contribute(s,1,False)
    s.results['feed_interruption_seconds']=60
    s.results['gap_seconds']=301
    s.results['delay_before_reversal_seconds']=90


if __name__ == '__main__':
    run(exercise)
