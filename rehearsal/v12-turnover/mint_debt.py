"""Reconcile the ordinary-adjustment receipt without EVM or state calls.

Use exact rational token amounts per physical position. The new mint pays
ceilings. An immediate close pays floors. Compare the measured difference
to that gap per currency and require no unexplained balance movement.
"""
import argparse
from copy import deepcopy
from fractions import Fraction
from math import ceil, floor
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from ordinary import screen, need, accounting, strings, delta, record

SOURCE='eb39319793aa66c9dfb18d982712a0a451aaf7d4127c518d193f98bc39d5d8ab'
CASH=('trader','entrant','actor_contract','pool_manager','idle','compound','burn','liability','dust')


def debt(mark):
    scale=1<<96
    spot=int(mark['spot_x96'])
    legs=[]
    for ticks,qty,inventory in zip(mark['ticks'],mark['liquidity'],[mark['main'],mark['residual']],strict=True):
        low,high=map(accounting._sqrt,ticks)
        need(low<high and int(qty)>0,'Empty leg')
        middle=min(max(spot,low),high)
        eth=int(qty)*(Fraction(scale,middle)-Fraction(scale,high))
        zzz=int(qty)*Fraction(middle-low,scale)
        close=[floor(eth),floor(zzz)]
        mint=[ceil(eth),ceil(zzz)]
        need(close==list(map(int,inventory)),'Position inventory discrepancy')
        legs.append(dict(close=strings(close),mint=strings(mint)))
    return legs


def check(c):
    before,after=c['before'],c['after']
    old,new=debt(before),debt(after)
    work=c['intervening']
    op=c['operations'][-1]
    need(c['collected']==op['collected']==[['0','0']] and c['swaps']==op['swaps'] and
         op['label']=='replace' and len(op['swaps'])==1,'Unexpected replacement or unpaid fee')
    # Both external roles are the same synthetic sender. Count it once.
    for a,b in [(c['move_before'],c['move_after']),(work['before'],work['after']),(before,after)]:
        need(a['trader']==a['keeper'] and b['trader']==b['keeper'],'Actor identity')
        for i in [0,1]:
            need(sum(delta(a,b,k)[i] for k in CASH)==0,'Custody conservation')
    for key in ('burn','dust','liability','individual','collective','entrant','actor_contract','keeper'):
        need(before[key]==after[key],'Unexpected replacement movement')
    plan,=op['plans']
    swap=op['swaps'][0]
    movement=list(map(int,swap['delta']))
    paid=0 if plan['zero_for_one'] else 1
    need(swap['target_pool'] and swap['spot_after_x96']==after['spot_x96'] and
         -movement[paid]==int(plan['amount'])>0 and
         movement[1-paid]==int(plan['expected_output'])>0,'Swap plan vs actual')
    gap=[]
    for i in [0,1]:
        release=sum(int(row['close'][i]) for row in old)
        fund=sum(int(row['mint'][i]) for row in new)
        close=sum(int(row['close'][i]) for row in new)
        used=sum(-delta(before,after,key)[i] for key in ('idle','compound'))
        need(used==delta(before,after,'pool_manager')[i],'PoolManager funding mismatch')
        need(release+used+movement[i]==fund,'Unexplained mint funding')
        need(0<=fund-close<=len(new),'Invalid rounding')
        gap.append(fund-close)
    return dict(cycle=c['index'],old_legs=old,new_legs=new,mint_minus_immediate_close=gap,
                pool_manager_net=strings(delta(before,after,'pool_manager')))


def review(ledger):
    need(ledger['trader_is_keeper'] and not ledger['entrant_is_trader'],'Wrong scope')
    cycles=ledger['cycles']
    report=[check(c) for c in cycles]
    # The source hash is already checked. Independently exercise arithmetic
    # refusals with a one-unit change inside the parsed copy only.
    refusals=[]
    for key in ('residual','pool_manager','keeper'):
        altered=deepcopy(cycles[0])
        altered['after'][key][0]=str(int(altered['after'][key][0])+1)
        try:
            check(altered)
        except ValueError as exc:
            refusals.append([key,str(exc)])
        else:
            raise ValueError('Accepted changed balance')
    total=[sum(c['mint_minus_immediate_close'][i] for c in report) for i in [0,1]]
    return dict(ledger=SOURCE,cycles=report,raw_rounding_total=total,one_unit_refusals=refusals,
                gas_debited=False,live_calls=0,production_approved=False)


if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('--ledger',type=Path,required=True)
    cli.add_argument('--output',type=Path,required=True)
    args=cli.parse_args()
    need(not args.output.exists(),'Existing result')
    proof=review(screen.load(args.ledger,SOURCE))
    record(args.output,proof)
    print('ETH and ZZZ in raw units',proof['raw_rounding_total'],flush=True)
