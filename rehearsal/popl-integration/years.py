"""One continuous guarded portfolio. No keys or sends, only local Anvil call projections."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent/'v12-cohorts'), str(HERE.parent/'v12-lp-oracle')]
from cohorts import (Books, screen, need, STAMP, DAY, move, crosses, mode, prices, batch,
                     refused_batch, trade_owner, components, record, hash_rows)
from journey import adjustment
from series import merge
from oracle import Portfolio
from measure import digest


def audit(s):
    """Check all four LP ledgers, including midpoint changes in share weight."""
    p = Portfolio(s.ctx, screen.load(Path('cache-lifecycle-timing-1/private-merged.json'),
                                    s.origin['initial_merged']))
    prior = []
    for label, pin in s.results['snapshots'].items():
        snap = screen.load(s.folder/f'private-{label}.json',pin)
        need(snap['events'][:len(prior)]==prior, 'History fork')
        for tx in snap['events'][len(prior):]:
            if tx['action']=='compound':
                # First harvest funds this reinvestment. Later receipts stay reserved.
                stops = [i+1 for i,e in enumerate(tx['logs']) if e['address']==s.a['vault']
                         and e['topics'][0]==digest(b'FeesCollected(uint256,uint256,uint256)')]
                need(len(stops)==2, 'Expected both compound harvests')
                p.replay(dict(tx,logs=tx['logs'][:stops[0]]))
                for i in (0,1):
                    p.released[i]+=p.compound[i]
                    p.compound[i]=0
                p.replay(dict(tx,logs=tx['logs'][stops[0]:]))
            else:
                p.replay(tx)
        p.compare(merge(s.accounts,snap['overlay']),snap,label)
        prior=snap['events']
    need(prior==s.events_private and p.next==len(prior)+sum(x['action']=='compound' for x in prior),
         'Incomplete event replay')
    s.results['lp']=dict(records=len(prior), events=dict(p.counts), snapshots=p.history,
                         personal_and_collective_units_paid=p.paid)


def turn(s, day, enabled, side=None):
    s.advance(day*DAY)
    old=s.current
    s.step('change mode',mode(s,int(enabled)))
    need(s.legs_now()==old,'Mode moved principal')
    if side:
        move(s,day+1,side,2)
    s.upkeep('replace',2 if enabled else 1)
    if enabled:
        s.main,s.residual=s.current


def fees(s, day):
    s.advance(day*DAY)
    crosses(s)
    prices(s,s.spot())
    s.upkeep('harvest')
    need(min(map(int,s.maintenance[-1]['receipts'][0]))>0,'Missing trading receipts')


def calendar(s):
    s.begin()
    # The last NFT stays dormant while incumbents cross, harvest and compound.
    turn(s,20,True,1)
    fees(s,74)
    s.advance(100*DAY)
    s.upkeep('compound')
    s.fault_on(62,True)
    s.sync(63,0)
    s.receipt(62,23,999)
    s.fault_on(63,True)
    s.receipt(63,71,999)
    s.receipt(61,1,999)
    s.save('incumbents')
    s.advance(365*DAY)
    s.entry(False,125)
    s.counts(999,999)
    s.save('activation')
    fees(s,366)
    first=s.ids[0]
    trade_owner(s,first,s.gov,s.other)
    s.reject('previous holder',batch(s,first,s.gov,[(0,0)]),'Unauthorized')
    refused_batch(s,first)
    s.payout(0,s.other,[('lp',0),('r',61)])
    need(sum(components(s,first)[1])>0,'Healthy ZZZ rights')
    s.recover(63,71)
    s.counts(999,1000)
    for i,amount,count in [(61,2999,1000),(62,2029,999),(63,1501,1000)]:
        s.receipt(i,amount,count)
        if i!=62:
            s.sync(i,amount)
    s.payout(0,s.other,[('r',63)])
    trade_owner(s,first,s.other,s.gov)
    need(s.full_rights()==s.last_rights,'Transferred rights')
    s.advance(401*DAY)
    s.entry(True,57)
    s.counts(999,1000)
    s.save('staggered')
    turn(s,440,False)
    s.receipt(62,1,999)
    s.entry(False,37)
    s.save('single')
    s.advance(540*DAY)
    s.recover(62,2053)
    s.counts(1000,1000)
    for i,amount in [(61,1),(62,3001),(63,1499)]:
        s.receipt(i,amount,1000)
        s.sync(i,amount)
    s.payout(999,s.other,[('r',61),('r',62),('r',63)])
    s.payout(0,s.gov,[('lp',s.legs[1]),('r',62)])
    s.save('recovered')
    turn(s,731,True,2)
    fees(s,733)
    s.entry(True,27)
    s.save('second')
    # Reprice in the opposite direction with actual sampled observations.
    adjustment(s,800,1,137,2)
    s.main,s.residual=s.current
    fees(s,805)
    s.save('reversal')
    turn(s,850,False)
    s.entry(False,24)
    s.save('third')
    turn(s,1001,True,2)
    fees(s,1095)
    s.entry(True,31)
    s.save('end')
    s.snapshot()
    audit(s)


if __name__=='__main__':
    args=screen.parser().parse_args()
    args.output.mkdir(exist_ok=False)
    ctx,info,accounts,owned=screen.restart(args,args.output)
    with owned as node:
        s=Books(node,ctx,info,accounts,args.output)
        calendar(s)
        s.finish()
