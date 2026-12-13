"""Ordinary timed adjustment and a separate operator mode change at cooldown."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from session import run, need, number, screen, rights, record
from timing import at, observe, checkpoint, rebalance, prices, mode, step_price, CONF
from audit import merge

MERGED='abe507eb1bb0a9fa3499533070411462591ab434235d59fa7d862b040140f492'


def checked_move(s,label,expected_two):
    v,g=s.one,s.get
    prev=g('vault','group(uint256)',s.bucket)
    old=rights.check(s.accounts,s.ctx,999)
    need(v(CONF,'ready(uint256)',s.bucket)==1,'Not ready')
    _,tr=s.step(label,rebalance(s))
    now=g('vault','group(uint256)',s.bucket)
    secondary=v('liquidity','secondaryId(uint256)',now[1])
    need(now[0]==s.pool and now[1]!=prev[1] and now[4]==prev[4] and now[6]==s.until-300 and
         bool(secondary)==expected_two and v('liquidity','activeSecondaryCount()')==int(expected_two)
         and not v('position_manager','getPositionLiquidity(uint256)',prev[1]),'Wrong replacement')
    tick=g('state_view','getSlot0(bytes32)',s.pool)[1]
    for pos in [now[1]]+([secondary] if secondary else []):
        low,high=g('liquidity','ticks(uint256)',pos)
        need(v('position_manager','ownerOf(uint256)',pos)==number(s.a['vault']) and
             v('position_manager','getPositionLiquidity(uint256)',pos)>0 and
             (low<=tick<high)==(pos==now[1]),'Position owner, liquidity or range')
    need(rights.check(merge(s.accounts,s.state),s.ctx,999)==old,'Changed LP holder rights')
    events=s.events(tr,'vault','FeesCollected(uint256,uint256,uint256)')
    need(events and sum(events[0][1:])>0,'Missing fee checkpoint')
    return dict(positions=1+int(expected_two),shares_and_tickets_unchanged=True,active_main=True,
                raw_fee_legs=[str(z) for z in events[0][1:]])


def evaluate(s,side):
    s.state=screen.load(Path('cache-lifecycle-timing-1/private-merged.json'),MERGED)
    inside,spot=step_price(s,side)
    v,g,b=s.one,s.get,s.bucket
    prices(s,inside)
    need(g(CONF,'marketSides(uint256)',b)==[side,0] and observe(s)==([0],[0,0,0,0]),
         'Local-only movement counted')
    prices(s,spot)
    output,start=observe(s)
    stamp=number(s.head['timestamp'])
    need(output==[0] and start[0]!=0 and start[1:]==[stamp,stamp,side],'First sample')
    print('Sampled',side,flush=True)
    with at(s,240,'second'):
        prices(s,spot)
        need(observe(s)==([0],[start[0],stamp,stamp+240,side]),'240s')
        saved=s.state
        prices(s,inside)
        need(observe(s)==([0],[0,0,0,0]),'Corroboration loss')
        s.state=saved
    with at(s,480,'third'):
        prices(s,spot)
        need(observe(s)==([0],[start[0],stamp,stamp+480,side]),'480s')
    saved=s.state
    for gap in (300,301):
        with at(s,480+gap,'gap'+str(gap)):
            prices(s,spot)
            record_now=stamp+480+gap
            need(observe(s)==([0],[start[0],stamp if gap==300 else record_now,record_now,side]),'Strict gap')
        s.state=saved
    # Deliberate operator mode change at cooldown is isolated from ordinary evidence.
    with at(s,43200,'eligible'):
        prices(s,spot)
        s.step('enable second position',mode(s,1))
        need(v('portfolio_policy','configurationPending(uint256)',b) and
             v('liquidity','activeSecondaryCount()')==0,'Mode mutated holdings')
        s.results['manual']=checked_move(s,'one to two',True)
    print('Verified operator change',flush=True)
    s.state=saved
    with at(s,43200-600,'new_start'):
        prices(s,spot)
        value,first=observe(s)
        need(value==[0] and first[1]==stamp+42600,'Stale sample reused')
    for elapsed in (42840,43080,43199,43200):
        with at(s,elapsed,'review'+str(elapsed)):
            prices(s,spot)
            if elapsed!=43199:
                value,o=observe(s)
                need(o[1:]==[stamp+42600,stamp+elapsed,side] and value==[int(elapsed>=43200)],
                     'Sample or clock mismatch')
            else:
                need(not v(CONF,'ready(uint256)',b),'Early execution')
                s.reject('one second early',rebalance(s),'InvalidState')
    # Deterministic edge of the service jitter interval, no randomness claim.
    with at(s,43500,'execution'):
        prices(s,spot)
        s.results['ordinary']=checked_move(s,'ordinary threshold',False)
    s.results['window']=dict(side=side,within_main=True,trigger_fraction_bps=8580,
        first=42600,delay_after_window=300,accepted_gap=300,reset_gap=301,disagreement_resets=True)


if __name__=='__main__':
    falling = '--falling' in sys.argv
    if falling:
        sys.argv.remove('--falling')
    with run() as s:
        evaluate(s,2 if falling else 1)
