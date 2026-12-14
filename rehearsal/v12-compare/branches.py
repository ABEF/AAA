"""Replay fixed ordinary-turnover market endpoints with one legitimate policy change.

This is a capped, PID-checked call-only fork of the day-ten synthetic fixture.
Neither center nor tick placement in an alternative branch sets external prices.
"""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'v12-turnover'))
from ordinary import (Market, STAMP, REOPENED, CONF, screen, need, prices, observe,
                      record, number, strings, regular, delta, digest, hash_rows)
from mint_debt import SOURCE
from authority import CONFIGURE
from interruptions import trade

BASE=Path('evidence/v12-turnover-20261214/TURNOVER.json')


def compare_marks(actual, expected):
    for key in ('elapsed','prices_lo','prices_hi','scales','reference_x96'):
        need(actual[key]==expected[key], 'Reference mismatch '+key)


class Alternate(Market):
    def apply_policy(self, kind):
        self.ops=[]
        prior=self.point('start day 10')
        cfg=self.get('pools','accounting(bytes32)',self.pool)
        trigger=self.one('portfolio_policy','thresholdBps()')
        need(trigger==8500 and cfg[11]==43200 and regular(self),'Original policy')
        if kind=='threshold':
            trigger=9000
            review=number(digest(b'Isolated turnover control only: trigger 9000'))
            tx=self.tx(self.gov,'portfolio_policy','setTriggerBps(uint16,bytes32)',trigger,review)
        else:
            need(kind=='interval','Unexpected policy')
            cfg[11]=172800
            tx=self.tx(self.gov,'pools',CONFIGURE,*cfg)
        self.step('isolated '+kind,tx)
        need(self.get('pools','accounting(bytes32)',self.pool)==cfg and
             self.one('portfolio_policy','thresholdBps()')==trigger and regular(self)
             and self.last_rights==self.full_rights() and self.point('after policy')==prior,
             'Setting changed position, user rights or other inputs')
        self.params.update(interval=cfg[11],threshold_bps=trigger)
        self.policy=dict(kind=kind,setup=self.ops[0],start=prior)

    def advance_fixed(self, stamp, point):
        # Pin the feed time and the policy-independent original spot used by
        # the baseline feed writer, including after any branch-specific swap.
        self.advance(stamp,False)
        prices(self,int(point['spot_x96']))

    def fixed_work(self, original):
        before=self.point('before work')
        compare_marks(before,original['before'])
        kind=original['kind']
        if kind=='harvest':
            self.upkeep('harvest')
            details=dict(fees=self.maintenance[-1]['receipts'])
        else:
            source=original['entry']
            need(source['ordinal']==1000 and source['growth'] and source['asset']==kind,'Entry selection')
            self.entry(kind=='ZZZ',source['usd'])
            need(self.ops[-1]['label']=='entry' and self.entries[-1]['growth'],'Wrong Entry')
            self.ops[-1]['gas']=dict(self.entries[-1]['gas'],cap=32_000_000)
            details=dict(entry=self.entries[-1])
        after=self.point('after work')
        compare_marks(after,original['after'])
        paid=delta(after,before,'entrant')
        expected=delta(original['after'],original['before'],'entrant')
        need(paid==expected and min(paid)>=0 and (kind=='harvest')==(sum(paid)==0),
             'Contribution differs from baseline')
        return dict(kind=kind,before=before,after=after,entrant_debit=strings(paid),**details)

    def condition(self):
        sides=self.get(CONF,'marketSides(uint256)',self.bucket)
        action=self.get(CONF,'condition(uint256)',self.bucket)
        side=action[0]
        need(not action[2] and regular(self) and
             side==(sides[0] if sides[0]==sides[1] else 0) and bool(action[1])==bool(side),
             'Manual or inconsistent reference')
        return sides,action

    def sample(self, offset, start):
        sides,action=self.condition()
        old=self.get(CONF,'observations(uint256)',self.bucket)
        # No writes for inactive price checks unless a stale record needs
        # clearing. Continue condition checks even during the 48-hour cooldown.
        submitted=bool(action[0] or old[0])
        if submitted:
            value,obs=observe(self)
            if action[0]:
                need(obs==[action[1],STAMP+start,self.stamp,action[0]],'Unstable observation')
            else:
                need(obs==[0,0,0,0],'Unexpected stale confirmation')
            ready=value[0]
        else:
            ready=0
        cooldown=self.stamp-self.group_now()[6]<self.params['interval']
        need(ready==self.one(CONF,'ready(uint256)',self.bucket)==
             int(bool(action[0]) and offset==600 and not cooldown),'Unexpected readiness')
        return dict(offset=offset,sides=sides,identity=hash_rows(action[1]),recorded=submitted,
                    cooldown=cooldown,ready=bool(ready))

    def run_cycle(self, row):
        turn=row['index']
        self.ops=[]
        start=row['move_before']['elapsed']
        self.advance_fixed(start,row['move_before'])
        mb=self.point('before trader')
        compare_marks(mb,row['move_before'])
        target=int(row['move_after']['spot_x96'])
        trade(self,target)
        market,=[op for op in self.ops if op['label']=='external trade']
        market['label']='market movement'
        ma=self.point('after trader')
        compare_marks(ma,row['move_after'])
        need(int(ma['spot_x96'])==target and len(market['swaps'])==1 and
             delta(mb,ma,'trader')==list(map(int,market['swaps'][0]['delta'])) and
             delta(mb,ma,'actor_contract')==[0,0],'External endpoint or balance')
        samples=[]
        for offset in (0,240,480,600):
            if offset:
                self.advance_fixed(start+offset,row['move_after'] if offset==240 else row['before'])
            if offset==240:
                work=self.fixed_work(row['intervening'])
            samples.append(self.sample(offset,start))
        self.advance_fixed(row['before']['elapsed'],row['before'])
        before=self.point('ordinary decision')
        compare_marks(before,row['before'])
        sides,action=self.condition()
        need(samples[-1]['identity']==hash_rows(action[1]) and samples[-1]['sides']==sides,
             'Signal changed at execution')
        ready=self.one(CONF,'ready(uint256)',self.bucket)
        need(ready==int(samples[-1]['ready']),'Readiness drift')
        self.save('before'+str(turn))
        if ready:
            self.upkeep('replace',2)
            result=self.ops[-1]
            reason='ordinary'
        else:
            reason='cooldown' if action[0] else 'no matching trigger'
            result=dict(gas=None,swaps=[],collected=[])
        after=self.point('after decision')
        compare_marks(after,row['after'])
        need((ready or after==before) and self.last_rights==self.full_rights() and
             all(delta(before,after,k)==[0,0] for k in ('keeper','trader','entrant','actor_contract')),
             'Unauthorized change')
        self.save('after'+str(turn))
        self.turns.append(dict(index=turn,day=row['day'],side=action[0],jitter=row['jitter'],
             decision='replace' if ready else 'hold',reason=reason,observations=samples,
             move_before=mb,move_after=ma,intervening=work,before=before,after=after,
             operations=self.ops,gas=result['gas'],collected=result['collected'],swaps=result['swaps']))
        record(self.folder/f'turn{turn}.json',self.turns[-1])

    def finish_selection(self):
        need(self.last_rights==self.full_rights() and self.node.head()['stateRoot']==self.head['stateRoot']
             and not self.node.reconstruct and len(self.turns)==4,'Final state')
        record(self.folder/'result.json',dict(graph=screen.GRAPH_SHA,initial_checkpoint=REOPENED,
               current_pin=self.results['snapshots']['after4'],baseline=SOURCE,policy=self.policy,
               epochs=self.params,cycles=self.turns,keeper_is_governance=True,
               trader_is_keeper=self.trader==self.gov,entrant_is_trader=self.other==self.trader,
               rights=self.last_rights,elapsed=self.stamp-STAMP,calls=self.node.calls-self.initial_calls,
               snapshots={k:v for k,v in self.results['snapshots'].items() if k.startswith(('before','after'))},
               approval=False,sealing=False,deployment=False,public_transactions=0))


if __name__=='__main__':
    cli=screen.parser()
    cli.add_argument('--prefix',type=Path,required=True)
    cli.add_argument('--policy',choices=['threshold','interval'],required=True)
    args=cli.parse_args()
    base=screen.load(BASE,SOURCE)
    args.output.mkdir(exist_ok=False)
    ctx,info,accounts,owned=screen.restart(args,args.output)
    with owned as node:
        s=Alternate(node,ctx,info,accounts,args.output)
        s.begin_turns(args.prefix)
        s.apply_policy(args.policy)
        for row in base['cycles']:
            s.run_cycle(row)
        s.finish_selection()
        print(args.policy,[cycle['reason'] for cycle in s.turns],node.calls,flush=True)
