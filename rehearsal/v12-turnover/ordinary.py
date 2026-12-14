"""Ordinary timed adjustments in a carried, dual-position guarded V12 simulation.

No geometry change, state rewrite, contract deployment or submission. Lab
reference feeds track the chosen market steps. Times and jitter are fixed
scenario inputs, not evidence of live observation or random scheduling.
"""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'v12-cohorts'))
from cohorts import Books, screen, need, STAMP, DAY, hash_rows, prices, record, number, digest
from series import CONF, observe, step_price, accounting
from market_move import _trader
from ledger import REOPENED

SWAP=digest(b'Swap(bytes32,address,int128,int128,uint160,uint128,int24,uint24)')
PLAN=digest(b'BalancePlanned(bytes32,bytes32,bool,uint256,uint256,uint64)')
SCHEDULE=[(11,1,60,'ETH'),(12,2,173,'harvest'),(13,1,241,'ZZZ'),(14,2,300,'harvest')]


def strings(rows):
    return [str(v) for v in rows]


def signed(x):
    return x-2**256 if x>=2**255 else x


def successful(frame):
    if not frame.get('error'):
        yield from frame.get('logs',[])
        for child in frame.get('calls',[]):
            yield from successful(child)


class Market(Books):
    def begin_turns(self, path):
        snap=screen.load(path,REOPENED)
        self.start()
        self.advance(snap['stamp']-STAMP,False)
        self.state,self.active,self.results=snap['overlay'],snap['active'],snap['album']
        self.costs,self.entries,self.series=snap['costs'],snap['entries'],snap['positions']
        self.maintenance,self.rejections=snap['upkeep'],snap['refusals']
        self.events_private=snap['events']
        self.results['snapshots']['reopened']=REOPENED
        self.last_rights=self.full_rights()
        self.current=self.legs_now()
        self.visited=set(snap['visited'])
        need(self.last_rights==snap['rights'] and self.active==1000 and
             self.current==tuple(self.series[-1]['ids'])==(8,9) and
             self.spot()==int(self.series[-1]['sqrt_x96']) and self.stamp==STAMP+10*DAY,
             'Dual checkpoint')
        self.trader=_trader(self)
        self.actors=dict(keeper=self.gov,trader=self.trader,entrant=self.other,
                         actor_contract=self.a['external_actor'],pool_manager=self.a['pool_manager'])
        self.scales=[10**self.one('oracle','tokenDecimals(address)',a) for a in self.legs]
        self.params=dict(confirmation=self.one(CONF,'duration()'),
                         gap=self.one(CONF,'maxObservationGap()'),
                         reference=self.one(CONF,'requireReferenceExit()'),
                         interval=self.get('pools','accounting(bytes32)',self.pool)[11],
                         main_bps=self.one('portfolio_policy','minimumMainBps(bytes32)',self.pool))
        need(list(self.params.values())[:4]==[600,300,1,43200] and self.params['main_bps']>=6000,
             'Unexpected policy')
        need(self.one('access','governance()')==number(self.gov) and
             self.one('access','keeperAuthorized(address)',number(self.gov)) and
             self.other!=self.gov,'Fixture authority')
        self.turns=[]

    def capture(self,label,trace):
        super().capture(label,trace)
        events=sorted(successful(trace),key=lambda row:number(row['index']))
        swaps=[]
        plans=[]
        for row in events:
            if row['topics'][0]==SWAP and row['address']==self.a['pool_manager']:
                zero,one,spot,liquidity,tick,fee=accounting._words(row['data'])
                need(signed(zero)*signed(one)<0 and fee<1_000_000,'Swap direction or fee')
                swaps.append(dict(delta=strings([signed(zero),signed(one)]),fee_ppm=fee,
                             target_pool=number(row['topics'][1])==self.pool,
                             spot_after_x96=str(spot),liquidity_after=str(liquidity),tick_after=signed(tick)))
            elif row['topics'][0]==PLAN:
                direction,amount,output,revision=accounting._words(row['data'])
                plans.append(dict(zero_for_one=bool(direction),amount=str(amount),
                                  expected_output=str(output),revision=revision))
        receipts=self.events(trace,'vault','FeesCollected(uint256,uint256,uint256)')
        need(all(r[0]==self.bucket for r in receipts),'Wrong fee bucket')
        self.ops.append(dict(label=label,elapsed=self.stamp-STAMP,swaps=swaps,
                        collected=[strings(r[1:]) for r in receipts],plans=plans,
                        ledger_event_sha256=hash_rows(self.events_private[-1]['logs'])))

    def step(self,label,tx,**options):
        out,tr=super().step(label,tx,**options)
        self.ops[-1]['gas']=self.costs[-1]
        return out,tr

    def point(self,label):
        need(self.inspect(label)==self.current and
             self.one('portfolio_policy','enabled(bytes32)',self.pool) and
             not self.one('portfolio_policy','configurationPending(uint256)',self.bucket) and
             not self.one('strategy','rangeUpdatePending(uint256)',self.bucket),
             'Geometry changed')
        legs=self.series[-1]
        group=self.group_now()
        clauses=['individual','collective','compound','burn','dust','liability']
        values={name:strings(pair) for name,pair in zip(clauses,list(zip(*self.snapshot()))[:6],strict=True)}
        need(all(int(values['individual'][i])+int(values['collective'][i])==int(values['liability'][i])
                 for i in [0,1]),'Reward totals')
        bounds=[self.get('oracle','priceBounds(address)',asset) for asset in self.legs]
        row=dict(elapsed=self.stamp-STAMP,ids=legs['ids'],ticks=legs['ticks'],liquidity=legs['liquidity'],
                 main=legs['raw'][0],residual=legs['raw'][1] if len(self.current)==2 else ['0','0'],
                 idle=strings(group[2:4]),center_x96=str(group[5]),last_adjustment=group[6]-STAMP,
                 spot_x96=legs['sqrt_x96'],reference_x96=str(self.one('oracle','referenceX96(address,address)',*self.legs)),
                 prices_lo=strings([r[0] for r in bounds]),prices_hi=strings([r[1] for r in bounds]),
                 scales=strings(self.scales),share_total=str(self.one('vault','bucketTotalShares(uint256)',self.bucket)),
                 active_liquidity=str(self.one('state_view','getLiquidity(bytes32)',self.pool)),**values)
        for key,actor in self.actors.items():
            row[key]=strings([self.cash(actor,asset) for asset in self.legs])
        return row

    def finalize(self):
        need(self.last_rights==self.full_rights() and self.node.head()['stateRoot']==self.head['stateRoot']
             and not self.node.reconstruct and len(self.turns)==len(SCHEDULE),'Final state')
        record(self.folder/'result.json',dict(graph=screen.GRAPH_SHA,initial_checkpoint=REOPENED,
               current_pin=self.results['snapshots']['after'+str(len(self.turns))],
               epochs=self.params,cycles=self.turns,keeper_is_governance=True,
               trader_is_keeper=self.trader==self.gov,entrant_is_trader=self.other==self.trader,
               rights=self.last_rights,elapsed=self.stamp-STAMP,calls=self.node.calls-self.initial_calls,
               snapshots={k:v for k,v in self.results['snapshots'].items() if k.startswith(('before','after'))},
               approval=False,sealing=False,deployment=False,public_transactions=0))


def regular(s):
    return not s.one('portfolio_policy','configurationPending(uint256)',s.bucket) and \
           not s.one('strategy','rangeUpdatePending(uint256)',s.bucket)


def delta(pre,post,key):
    return [int(a)-int(b) for b,a in zip(pre[key],post[key],strict=True)]


def cycle(s,turn,day,side,jitter,work):
    start=day*DAY
    s.ops=[]
    s.advance(start)
    mb=s.point('before trader')
    need(regular(s) and start-mb['last_adjustment']>=s.params['interval'] and 60<=jitter<=300,
         'Cooldown or jitter')
    _,spot=step_price(s,side)
    trader=s.ops[-1]
    prices(s,spot)
    ma=s.point('after trader')
    need(len(trader['swaps'])==1 and delta(mb,ma,'trader')==list(map(int,trader['swaps'][0]['delta']))
         and delta(mb,ma,'actor_contract')==[0,0], 'External trade accounting')
    samples=[]
    intervening=None
    for wait in (0,240,480,600):
        if wait:
            s.advance(start+wait)
        if wait==240:
            before=s.point('before '+work)
            if work=='harvest':
                s.upkeep('harvest')
                intervening=dict(kind=work,fees=s.maintenance[-1]['receipts'])
            else:
                s.entry(work=='ZZZ',27 if work=='ETH' else 41)
                need(s.ops[-1]['label']=='entry' and s.entries[-1]['growth'],'Wrong Entry')
                s.ops[-1]['gas']=dict(s.entries[-1]['gas'],cap=32_000_000)
                intervening=dict(kind=work,entry=s.entries[-1])
            intervening.update(before=before,after=s.point('after '+work))
        actual=s.get(CONF,'marketSides(uint256)',s.bucket)
        action=s.get(CONF,'condition(uint256)',s.bucket)
        need(actual==[side,side] and action[0]==side and action[1] and not action[2] and regular(s),
             'Expected ordinary same-side evidence')
        ready,obs=observe(s)
        need(obs==[action[1],STAMP+start,s.stamp,side] and ready==[int(wait==600)]
             and (not samples or samples[-1]['identity']==hash_rows(obs[0])), 'Invalid observation')
        samples.append(dict(offset=wait,sides=actual,identity=hash_rows(obs[0]),ready=bool(ready[0])))
    s.advance(start+600+jitter)
    need(s.get(CONF,'marketSides(uint256)',s.bucket)==[side,side] and
         s.one(CONF,'ready(uint256)',s.bucket)==1 and
         s.get(CONF,'condition(uint256)',s.bucket)==action and regular(s),'Stale evidence')
    before=s.point('before ordinary')
    s.save('before'+str(turn))
    s.upkeep('replace',2)
    op=s.ops[-1]
    after=s.point('after ordinary')
    need(delta(before,after,'keeper')==delta(before,after,'trader')==
         delta(before,after,'entrant')==delta(before,after,'actor_contract')==[0,0],
         'Unexpected side payment')
    need(op['label']=='replace' and len(op['collected'])==1 and
         op['collected']==s.maintenance[-1]['receipts'] and len(op['swaps'])<=1
         and before['share_total']==after['share_total'],'Adjustment domains')
    s.save('after'+str(turn))
    s.turns.append(dict(index=turn,day=day,side=side,jitter=jitter,observations=samples,
                      move_before=mb,move_after=ma,intervening=intervening,before=before,after=after,
                      operations=s.ops,gas=op['gas'],collected=op['collected'],swaps=op['swaps']))
    record(s.folder/f'turn{turn}.json',s.turns[-1])


if __name__=='__main__':
    cli=screen.parser()
    cli.add_argument('--prefix',type=Path,required=True)
    args=cli.parse_args()
    args.output.mkdir(exist_ok=False)
    ctx,info,accounts,owned=screen.restart(args,args.output)
    with owned as node:
        s=Market(node,ctx,info,accounts,args.output)
        s.begin_turns(args.prefix)
        for i,scenario in enumerate(SCHEDULE,1):
            cycle(s,i,*scenario)
        s.finalize()
        print('Reconciled',len(s.turns),'ordinary cycles',s.node.calls,flush=True)
