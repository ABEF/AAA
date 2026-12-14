"""Two fixed market continuations from each already reviewed day-eleven branch.

Only the existing isolated, hash-bound graph is loaded. Synthetic feeds and
external price targets are common to all arms. No real secrets or submissions.
"""
import math
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'v12-turnover'))
from ordinary import (Market, STAMP, DAY, CONF, screen, need, prices, record, number,
                      hash_rows, observe, delta, _trader, regular)
from mint_debt import CASH, check, SOURCE

# USD cents per ZZZ. Path selection is independent of observed performance.
PATHS = {'rise': (195,224,262), 'fall': (121,101,87), 'whipsaw': (173,130,169)}
TERMS = {'baseline': (8500,43200), 'threshold': (9000,43200), 'interval': (8500,172800)}
ROOT = HERE.parents[1]
BASE = ROOT/'evidence/v12-turnover-20261214/TURNOVER.json'
ALTERNATIVES = ROOT/'evidence/v12-compare-20261214'


def restore(s, arm, prefix, ledger):
    snap = screen.load(prefix, ledger['snapshots']['after1'])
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
    need(s.last_rights==snap['rights'] and s.active==1000 and len(s.current)==2 and
         hash_rows(s.point('resume'))==hash_rows(ledger['cycles'][0]['after']) and
         s.stamp==STAMP+11*DAY+660 and s.trader==s.gov and
         s.one('access','keeperAuthorized(address)',number(s.gov))==1, 'Day eleven snapshot')
    terms=(s.one('portfolio_policy','thresholdBps()'), s.get('pools','accounting(bytes32)',s.pool)[11])
    need(terms==TERMS[arm] and s.one(CONF,'duration()')==600 and s.one(CONF,'maxObservationGap()')==300
         and s.one(CONF,'requireReferenceExit()')==1 and regular(s), 'Different policy')


def move(s, target):
    down = target>s.spot()
    limit = (12_000_000 if down else 8000)*10**18
    if down:
        s.step('test trader allowance',s.tx(s.trader,'zzz','approve(address,uint256)',
                                            number(s.a['external_actor']),limit))
    tx=s.tx(s.trader,'external_actor','moveTo(uint160,uint256)',target,limit)
    tx['value']=hex(0 if down else limit)
    s.step('market movement',tx)
    need(s.spot()==target, 'Failed exact market step')
    prices(s,target)


def segment(s, start, end):
    need(start['share_total']==end['share_total'] and start['entrant']==end['entrant']
         and start['actor_contract']==end['actor_contract'], 'Unexpected holder change')
    for i in (0,1):
        need(sum(delta(start,end,k)[i] for k in CASH)==0, 'Unreconciled cash')


def follow(s, arm, day, cents, previous_target, delay):
    t = day*DAY
    target = math.isqrt(200_000*(1<<192)//cents)
    s.ops=[]
    s.advance(t,False)
    prices(s,previous_target)
    mb=s.point('before trader')
    move(s,target)
    ma=s.point('after trader')
    segment(s,mb,ma)
    trade,=[op for op in s.ops if op['label']=='market movement']
    need(len(trade['swaps'])==1 and trade['swaps'][0]['target_pool'] and
         delta(mb,ma,'trader')==list(map(int,trade['swaps'][0]['delta'])), 'Trade mismatch')
    low,high=ma['ticks'][0]
    tick=s.get('state_view','getSlot0(bytes32)',s.pool)[1]
    samples=[]
    earliest=ma['last_adjustment']+TERMS[arm][1]
    # The 48-hour arm has a day-13 boundary 60 seconds after maturity.
    # Do not backdate the jitter or pay for observations a day too early.
    boundary=earliest-t if 600<earliest-t<=600+delay else None
    offsets=(0,240,480,600)+((boundary,) if boundary else ())
    for wait in offsets:
        if wait:
            s.advance(t+wait,False)
            prices(s,target)
        if wait==240:
            before=s.point('before harvest')
            s.upkeep('harvest')
            interim=dict(before=before,after=s.point('after harvest'),kind='harvest')
            segment(s,before,interim['after'])
        sides=s.get(CONF,'marketSides(uint256)',s.bucket)
        side,identity,manual=s.get(CONF,'condition(uint256)',s.bucket)
        need(sides==[side,side] and not manual and regular(s) and
             (not samples or samples[0]['sides']==sides), 'Market changed')
        if side and t+wait>=earliest-900:
            val,obs=observe(s)
            need(obs==[identity,STAMP+t,s.stamp,side] and identity!=0 and
                 (not samples or samples[0]['identity']==hash_rows(identity)), 'Observation mismatch')
            need(val==[int(s.one(CONF,'ready(uint256)',s.bucket))], 'Observation result')
        samples.append(dict(offset=wait,sides=sides,identity=hash_rows(identity),
                            ready=bool(s.one(CONF,'ready(uint256)',s.bucket))))
    s.advance(t+(boundary or 600)+delay,False)
    prices(s,target)
    pre=s.point('before adjustment')
    need(60<=delay<=300 and (not boundary or boundary==660),'Unexpected timing')
    eligible=bool(side and earliest<=t+(boundary or 600))
    need([o['ready'] for o in samples]==[False]*(len(offsets)-1)+[eligible] and
         s.one(CONF,'ready(uint256)',s.bucket)==int(eligible) and
         s.get(CONF,'marketSides(uint256)',s.bucket)==[side,side], 'Unexpected eligibility')
    if eligible:
        s.upkeep('replace',2)
    post=s.point('after decision')
    segment(s,pre,post)
    op=s.ops[-1] if eligible else dict(gas=None,swaps=[],collected=[])
    item=dict(index=day-10,day=day,cents=cents,side=side,jitter=delay,observations=samples,
              move_before=mb,move_after=ma,intervening=interim,before=pre,after=post,
              gas=op['gas'],swaps=op['swaps'],collected=op['collected'],operations=s.ops,
              active_at_move=low<=tick<high, tick_at_move=tick, earliest=earliest,
              decision='adjusted' if eligible else ('cooldown' if side else 'inside trigger'))
    if eligible:
        item['rounding']=check(item)['mint_minus_immediate_close']
    else:
        need(pre==post,'Idle decision changed positions')
    need(s.last_rights==s.full_rights() and s.node.head()['stateRoot']==s.head['stateRoot']
         and not s.node.reconstruct, 'Holder drift or child mutation')
    print(arm,day,cents,item['decision'],item['active_at_move'],flush=True)
    return item,target


def run(args):
    arm=args.arm
    path=args.market
    base=screen.load(BASE,SOURCE)
    if arm=='baseline':
        ledger=base
        need(args.ledger_sha==SOURCE, 'Baseline digest')
    else:
        ledger=screen.load(ALTERNATIVES/(arm.upper()+'.json'),args.ledger_sha)
    need(ledger['graph']==base['graph'] and ledger['initial_checkpoint']==base['initial_checkpoint'],
         'Different predecessor')
    args.output.mkdir(exist_ok=False)
    ctx,info,accounts,owned=screen.restart(args,args.output)
    with owned as node:
        s=Market(node,ctx,info,accounts,args.output)
        restore(s,arm,args.prefix,ledger)
        last=int(base['cycles'][0]['move_after']['spot_x96'])
        rows=[]
        for day,cents in enumerate(PATHS[path],12):
            row,last=follow(s,arm,day,cents,last,(173,241,300)[day-12])
            rows.append(row)
        record(args.output/'result.json',dict(arm=arm,market=path,source_ledger=args.ledger_sha,
               graph=screen.GRAPH_SHA,initial_checkpoint=ledger['snapshots']['after1'],
               rights=s.last_rights,cycles=rows,calls=s.node.calls-s.initial_calls,
               production_approved=False,sealing=False,deployment=False,public_transactions=0))


if __name__=='__main__':
    cli=screen.parser()
    cli.add_argument('--prefix',type=Path,required=True)
    cli.add_argument('--ledger-sha',required=True)
    cli.add_argument('--arm',choices=TERMS,required=True)
    cli.add_argument('--market',choices=PATHS,required=True)
    run(cli.parse_args())
