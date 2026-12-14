"""Vary only third-party liquidity at the exact first ordinary turnover decision."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'v12-turnover'))
from ordinary import (Market, STAMP, CONF, screen, need, record, number, strings, signed,
                      delta, accounting, _trader, hash_rows)
from mint_debt import SOURCE, debt

BASE=Path('evidence/v12-turnover-20261214/TURNOVER.json')
POSITION=(70600,70800)


def restore(s,path):
    ledger=screen.load(BASE,SOURCE)
    original=ledger['cycles'][0]
    snap=screen.load(path,ledger['snapshots']['before1'])
    s.start()
    s.advance(snap['stamp']-STAMP,False)
    s.state,s.active,s.results=snap['overlay'],snap['active'],snap['album']
    s.costs,s.entries,s.series=snap['costs'],snap['entries'],snap['positions']
    s.maintenance,s.rejections=snap['upkeep'],snap['refusals']
    s.events_private=snap['events']
    s.last_rights=s.full_rights()
    s.current=s.legs_now()
    s.visited=set(snap['visited'])
    s.trader=_trader(s)
    s.actors=dict(keeper=s.gov,trader=s.trader,entrant=s.other,
                  actor_contract=s.a['external_actor'],pool_manager=s.a['pool_manager'])
    s.scales=[10**s.one('oracle','tokenDecimals(address)',a) for a in s.legs]
    s.ops=[]
    need(s.last_rights==snap['rights'] and s.active==1000 and s.current==(8,9) and
         hash_rows(s.point('restored'))==hash_rows(original['before']) and s.trader==s.gov and
         s.one(CONF,'ready(uint256)',s.bucket)==1,'Different initial state')
    return original


def provide(s, baseline):
    prior=baseline['before']
    actor=number(s.a['external_actor'])
    extra=int(baseline['swaps'][0]['liquidity_after'])
    bounds=tuple(map(accounting._sqrt,POSITION))
    price=s.spot()
    need(bounds[0]<price<bounds[1],'Added liquidity must be in range')
    eth,zzz=accounting._amounts(bounds,price,extra,True)
    need(0<eth<8000*10**18 and 0<zzz<12_000_000*10**18,'Fixture spending bound')
    s.step('approve exact provider budget',s.tx(s.trader,'zzz','approve(address,uint256)',actor,zzz))
    tx=s.tx(s.trader,'external_actor','provide(uint128,int24,int24,uint256,uint256)',
            extra,*POSITION,eth,zzz)
    tx['value']=hex(eth)
    out,_=s.step('external depth',tx)
    now=s.point('after external provision')
    need(list(map(signed,out))==delta(prior,now,'trader')==[-eth,-zzz] and
         delta(prior,now,'pool_manager')==[eth,zzz] and
         not s.one('zzz','allowance(address,address)',number(s.trader),actor),
         'Wrong exact provider costs')
    allowed={'trader','keeper','pool_manager','active_liquidity'}
    need(all(hash_rows(now[k])==hash_rows(prior[k]) for k in prior if k not in allowed)
         and int(now['active_liquidity'])-int(prior['active_liquidity'])==extra
         and s.get(CONF,'marketSides(uint256)',s.bucket)==[1,1]
         and s.one(CONF,'ready(uint256)',s.bucket)==1 and
         not s.get(CONF,'condition(uint256)',s.bucket)[2],'Changed adjustment condition or rights')
    return now,extra,[eth,zzz]


def review(s,original,pre,extra,budgets):
    s.upkeep('replace',2)
    op=s.ops[-1]
    post=s.point('guarded replacement')
    swap,=op['swaps']
    plan,=op['plans']
    old=original['swaps'][0]
    need(swap['target_pool'] and swap['fee_ppm']==old['fee_ppm']
         and int(swap['liquidity_after'])==int(old['liquidity_after'])+extra
         and POSITION[0]<swap['tick_after']<POSITION[1]
         and int(swap['delta'][0])==-int(plan['amount'])<0
         and int(swap['delta'][1])==int(plan['expected_output'])>0
         and swap['spot_after_x96']==post['spot_x96'],'Swap accounting or depth')
    need(op['collected']==[['0','0']] and s.last_rights==s.full_rights() and
         s.node.head()['stateRoot']==s.head['stateRoot'] and not s.node.reconstruct,
         'Holder or state drift')
    for key in ('trader','actor_contract','entrant','share_total','individual','collective',
                'liability','dust','burn','prices_lo','prices_hi'):
        need(pre[key]==post[key],'Unauthorized movement or mark change')
    before_legs,after_legs=debt(pre),debt(post)
    for i in [0,1]:
        used=sum(-delta(pre,post,k)[i] for k in ('idle','compound'))
        need(used==delta(pre,post,'pool_manager')[i] and
             used+sum(int(x['close'][i]) for x in before_legs)+int(swap['delta'][i])
             ==sum(int(x['mint'][i]) for x in after_legs),'Unexplained principal')
    def principal(row):
        return [sum(int(row[k][i]) for k in ('main','residual','idle','compound')) for i in [0,1]]
    def mark(row):
        return sum(a*int(p)//int(scale) for a,p,scale in
                   zip(principal(row),pre['prices_lo'],pre['scales'],strict=True))
    values=[mark(row) for row in (pre,original['after'],post)]
    floor=s.one('portfolio_policy','minimumMainBps(bytes32)',s.pool)
    main=sum(int(a)*int(p)//int(scale) for a,p,scale in
             zip(post['main'],pre['prices_lo'],pre['scales'],strict=True))
    need(floor>=6000 and main*10000>=values[2]*floor,'Main floor')
    return dict(graph=screen.GRAPH_SHA,baseline=SOURCE,cycle=1,approved=False,txs_sent=0,
        deployment=False,sealing=False,initial_checkpoint=screen.lab.sha(args.prefix),
        ticks=POSITION,liquidity_added=str(extra),provider_debit=strings(budgets),
        operations=s.ops,after_provision=pre,after_adjustment=post,
        prior_swap=old,prior_gas=original['gas'],rights=s.last_rights,
        principal_usd18_fixed_low=dict(before=str(values[0]),baseline_after=str(values[1]),
            increased_depth_after=str(values[2]),difference=str(values[2]-values[1])),
        main_bps=main*10000//values[2],calls=s.node.calls-s.initial_calls)


if __name__=='__main__':
    cli=screen.parser()
    cli.add_argument('--prefix',type=Path,required=True)
    args=cli.parse_args()
    args.output.mkdir(exist_ok=False)
    ctx,info,accounts,owned=screen.restart(args,args.output)
    with owned as node:
        s=Market(node,ctx,info,accounts,args.output)
        baseline=restore(s,args.prefix)
        report=review(s,baseline,*provide(s,baseline))
        record(args.output/'result.json',report)
        print(report['principal_usd18_fixed_low'],report['operations'][-1]['gas']['padded'])
