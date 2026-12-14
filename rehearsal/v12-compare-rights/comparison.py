"""Independent per-NFT verification for guarded V12 policy alternatives.

Only new day-11 through day-14 suffixes are interpreted. The prior day-10
and ordinary 85%/12h terminal books are digest-bound references. No baseline
transactions, estimates, view suites or keeper workflows are repeated.
"""
from fractions import Fraction
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0,str(HERE.parent/'v12-turnover-oracle'))
from holder import (Portfolio, Sequence, weights, flatten, screen, need, STAMP, N, merge, STAGES,
                    key, hash_rows, record, seed, extend, verify, audit_growth, pair, ints,
                    storage_accounts, TURNOVER)

PRIOR = '0aec782ea8c14703ef718f1504f359fd4d3472802283f98afab44e5160634ccc'
NAMES = ('nft','membership','royalties','royalty_rewards','claim_router')


def baseline(args, accounts, ctx):
    result = screen.load(ROOT/'evidence/v12-turnover-oracle-20261214/INDEX.json',PRIOR)
    need(result['turnover_sha256']==TURNOVER and result['graph_sha256']==screen.GRAPH_SHA and
         screen.lab.sha(HERE.parent/'v12-turnover-oracle/holder.py')==result['source_sha256'],
         'P10 reference or model changed')
    report=screen.load(ROOT/'evidence/v12-turnover-20261214/TURNOVER.json',TURNOVER)
    p,previous=seed(ctx,accounts,args.prefix)
    # Only the already-qualified terminal balances and weights are needed
    # to calculate a new counterfactual. Do not replay baseline transactions.
    frozen=screen.load(args.ordinary/'private-after4.json',report['current_pin'])
    final=result['stages'][-1]
    need(frozen['events'][:p.next]==previous['events'] and
         hash_rows(frozen['overlay'])==final['reads']['account_diff_sha256'],
         'Baseline snapshot mismatch')
    saved = Portfolio(ctx,None)
    slots=storage_accounts(saved,merge(accounts,frozen['overlay']))
    saved.quantities=weights(slots,saved.ids)
    saved.books={(b,c):flatten(slots('rewards'),saved.quantities[b],tree,c)
                 for b,tree in enumerate((key(p.bucket,5),6)) for c in (0,1)}
    need(hash_rows(saved.rows())==final['components_sha256'] and
         hash_rows(saved.quantities)==final['quantity_digest'] and
         saved.quantities[1]==p.quantities[1]==[1]*N,'Prior qualified rights')
    return report,p,previous,saved


def equity(point,portfolio,mark):
    # Use exact share fractions for attribution. Per-NFT on-chain display
    # flooring is verified independently against the actual contract getters.
    principal=pair(point['main'],point['residual'],point['idle'],point['compound'])
    supply=sum(portfolio.quantities[0])
    rows=portfolio.rows()
    need(supply==int(point['share_total']) and
         [sum(sum(r[c]) for r in rows) for c in (0,1)]==ints(point['liability']),
         'Share supply or total funded weights')
    cash=[sum(a*p for a,p in zip(map(sum,r),mark,strict=True)) for r in rows]
    nav=sum(a*p for a,p in zip(principal,mark,strict=True))
    lp=[nav*weight/supply for weight in portfolio.quantities[0]]
    need(sum(lp)==nav and len(cash)==N, 'Principal attribution')
    return lp,cash


def deposits(cycles):
    """External top-ups by NFT 1,000 only. Never count deposited assets as profit."""
    raw=[0,0]
    for cycle in cycles:
        op=cycle['intervening']
        sent=[int(x)-int(y) for x,y in zip(op['before']['entrant'],op['after']['entrant'],strict=True)]
        need(min(sent)>=0,'Unexpected entrant inflow')
        if 'entry' in op:
            need(op['entry']['ordinal']==N and op['entry']['growth'] and
                 [v>0 for v in sent]==[op['kind']=='ETH',op['kind']=='ZZZ'],'Contribution owner or currency')
        else:
            need(sent==[0,0],'Unexpected debit without issued shares')
        raw=pair(raw,sent)
    return raw


def subtract(after,before):
    return [x-y for x,y in zip(after,before,strict=True)]


def results(start,end,cycles,mark):
    principal=subtract(end[0],start[0])
    cash=subtract(end[1],start[1])
    need(min(cash)>=0,'Previously funded rights fell')
    incoming=deposits(cycles)
    spent=sum(a*p for a,p in zip(incoming,mark,strict=True))
    principal[-1]-=spent
    total=pair_exact(principal,cash)
    need(sum(total)==sum(map(sum,end))-sum(map(sum,start))-spent,'Aggregate net loss')
    return principal,cash,total


def pair_exact(x,y):
    # Do not use integer token-pair helpers on fractional share attribution.
    return [a+b for a,b in zip(x,y,strict=True)]


def describe(rows):
    # Negative numbers use floor only for these summaries. Sign comparisons
    # and digest retain exact fractions. Unit is 10^-18 USD.
    return dict(gain=sum(x>0 for x in rows),equal=rows.count(0),loss=sum(x<0 for x in rows),
                sum_usd18_floor=str(sum(rows)//1),min_usd18_floor=str(min(rows)//1),
                max_usd18_floor=str(max(rows)//1),ordinal_1000_usd18_floor=str(rows[-1]//1),
                digest=hash_rows([(x.numerator,x.denominator) for x in rows]))


def comparison(standard,candidate):
    delta=[subtract(a,b) for a,b in zip(candidate,standard,strict=True)]
    need(pair_exact(*delta[:2])==delta[2],'Holder attribution gap')
    return {name:{k:describe(v) for k,v in zip(('principal_net','funded_lp','holder_net'),rows,strict=True)}
            for name,rows in [('ordinary',standard),('alternative',candidate),('alternative_minus_ordinary',delta)]}


def opening(ordinary,variant,portfolio):
    original=ordinary['cycles'][0]['move_before']
    first=variant['cycles'][0]['move_before']
    for k in ('main','residual','idle','compound','liability','dust','burn','ticks','ids',
              'liquidity','spot_x96','share_total','individual','collective','prices_lo','scales'):
        need(first[k]==original[k],'Different starting '+k)
    lo,scale=ints(first['prices_lo']),ints(first['scales'])
    mark=[Fraction(p,d) for p,d in zip(lo,scale,strict=True)]
    return dict(lower_usd18=[str(i) for i in lo],scales=[str(i) for i in scale]),mark,equity(first,portfolio,mark)


def named_roles(s,snapshot):
    # The branch may simulate new market prices and operational configuration.
    # No mint, transfer, royalty or eligibility mutation belongs in its deltas.
    return hash_rows([snapshot['overlay'].get(s.a[k],{}) for k in NAMES])


def controls(values, shares, portfolio):
    # A proportional re-mark can pass a total test while assigning the wrong
    # asset to a holder. Require these alternatives to change observed rights.
    need(shares[-1]!=shares[0] and values[-1]!=values[0],'Weight control inconclusive')
    other=values[:]
    other[-1],other[0]=other[0],other[-1]
    need(sum(other)==sum(values) and hash_rows(other)!=hash_rows(values),'Owner permutation escaped')
    book=portfolio.rows()
    need(any(row[0][0]!=row[0][1] for row in book),'Component control inconclusive')
    changed=[[[a[1],a[0]],b] for a,b in book]
    need(hash_rows(changed)!=hash_rows(book) and all(sum(x[0])==sum(y[0])
         for x,y in zip(changed,book,strict=True)),'Component swap escaped')
    return ['ordinal_1_and_1000_values_exchanged','ETH_classes_exchanged']


def analyze(s,p,prefix,report,args):
    previous=prefix
    roles=named_roles(s,prefix)
    states=[]
    resolutions=[]
    for cycle in report['cycles']:
        index=cycle['index']
        events=[]
        growth=audit_growth(p,cycle)
        for side in ('before','after'):
            label=side+str(index)
            point=cycle[side]
            snap=screen.load(args.snapshots/f'private-{label}.json',report['snapshots'][label])
            need(named_roles(s,snap)==roles and snap['active']==N,'Changed membership or NFT economics')
            for tx in snap['events'][p.next:]:
                events.append((tx['action'],tx['elapsed'],hash_rows(tx['logs'])))
            stage=extend(p,s.accounts,previous,snap,label)
            changed=snap['overlay']!=previous['overlay']
            if side=='before':
                need(stage['new_shares']==(growth['shares'] if growth else '0'),'Growth rights')
                pre=stage
                prev_balances=p.rows()
            else:
                need(stage['quantity_digest']==pre['quantity_digest'] and stage['new_shares']=='0',
                     'Membership changed during decision')
                need(all(a<=b for old,new in zip(prev_balances,p.rows(),strict=True)
                         for pair_a,pair_b in zip(old,new,strict=True)
                         for a,b in zip(pair_a,pair_b,strict=True)), 'Prior funded entitlement lost')
                if not changed:
                    need(all(stage[k]==pre[k] for k in ('components_sha256','phase_sha256','dust','burn','compound'))
                         and all(cycle['before'][k]==point[k] for k in ('ids','main','residual','liability','idle')),
                         'Unexpected change while skipped')
            if changed or label=='after4':
                stage['reads'],values=verify(s,p,snap,point,label=='after4')
            else:
                need(side=='after' and previous['stamp']==snap['stamp'] and cycle['before']==point,
                     'Cannot inherit read on changed timestamp or point')
                stage['same_state_as']='before'+str(index)
            previous=snap
            states.append(stage)
            print('Verified',args.branch,label,'holder main/residual and both LP books',flush=True)
        operations=[(o['label'],o['elapsed'],o['ledger_event_sha256']) for o in cycle['operations']]
        if index==1:
            need(len(events)==len(operations)+1,'Policy call missing')
            policy=events.pop(0)
            setup=report['policy']['setup']
            need(policy==(setup['label'],setup['elapsed'],setup['ledger_event_sha256'])
                 and policy[2]==hash_rows([]),'Policy call changed financial state')
        # branches.py relabels this one lab action to align with ordinary.py.
        original=[('external trade' if k=='market movement' else k,elapsed,pin)
                  for k,elapsed,pin in operations]
        need(events==original and changed==(cycle['decision']=='replace'),'Call chronology or decision drift')
        resolutions.append(dict(index=index,decision=cycle['decision'],change=changed,top_up=growth))
    need(s.full_rights()==report['rights'] and p.counts['CollectiveWeightSynchronized']==0
         and not p.counts['Claimed'] and previous['rights']==report['rights'],'Terminal identity')
    return dict(stages=states,resolutions=resolutions,events=dict(p.counts),
                prior_actions=len(prefix['events']),new_actions=p.next-len(prefix['events']),
                captured_unchanged_roles=list(NAMES),
                final_controls=controls(values,p.quantities[0],p),
                new_nft_values=sum(stage.get('reads',{}).get('checked_nfts',0) for stage in states))


DRIVERS={
    'threshold':'928c62848676cf17593b2e67ce6fa97c0d54e48dd65b16af8a8cf3106a0eeecc',
    'interval':'2debcda364d680b378912c5f3beb349f8ae9afda8d5624a296c5aba2d3be77bf'
}


def main():
    parser=screen.parser()
    parser.add_argument('--prefix',type=Path,required=True)
    parser.add_argument('--ordinary',type=Path,required=True)
    parser.add_argument('--snapshots',type=Path,required=True)
    parser.add_argument('--branch',choices=tuple(DRIVERS),required=True)
    args=parser.parse_args()
    args.output.mkdir(exist_ok=False)
    pin=DRIVERS[args.branch]
    ledger=ROOT/'evidence/v12-compare-20261214'/(args.branch.upper()+'.json')
    variant=screen.load(ledger,pin)
    need(variant['baseline']==TURNOVER and variant['policy']['kind']==args.branch
         and variant['initial_checkpoint']==STAGES['reopened'] and variant['graph']==screen.GRAPH_SHA
         and variant['current_pin']==variant['snapshots']['after4'] and
         [r['index'] for r in variant['cycles']]==[1,2,3,4],'Unexpected comparison report')
    ctx,info,accounts,owned=screen.restart(args,args.output)
    ordinary,p,previous,terminal=baseline(args,accounts,ctx)
    vector,mark,start=opening(ordinary,variant,p)
    need(deposits(variant['cycles'])==deposits(ordinary['cycles']),'Different holder outlays')
    old_end=equity(ordinary['cycles'][-1]['after'],terminal,mark)
    standard=results(start,old_end,ordinary['cycles'],mark)
    with owned as node:
        s=Sequence(node,ctx,info,accounts,args.output)
        s.stamp,s.active=STAMP,N
        audit=analyze(s,p,previous,variant,args)
    need(owned.child.poll() is not None,'Live child')
    new_end=equity(variant['cycles'][-1]['after'],p,mark)
    alternate=results(start,new_end,variant['cycles'],mark)
    measured=audit['new_nft_values']
    record(args.output/'INDEX.json',dict(profile='guarded-fixed-artwork-review-20261213',
        graph_sha256=screen.GRAPH_SHA,source_sha256=screen.lab.sha(Path(__file__)),
        turnover_holder_oracle_sha256=PRIOR,baseline_ledger_sha256=TURNOVER,
        alternate_ledger_sha256=pin,branch=args.branch,verified_final_nfts=N,
        common_price_vector=vector,actual_holder_debits=list(map(str,deposits(variant['cycles']))),
        outcomes=comparison(standard,alternate),checks=audit,claimable_components_calls=2*measured,
        current_lp_value_calls=measured,owned_child_stopped=True,submitted_transactions=0,
        deployment=False,sealing=False,independent_audit=False,production_approved=False,
        scope=['Prior 100 actions and ordinary 85 percent, 12h terminal book reused through verified exact hashes. No old actions or contract suites repeated.',
               'Each changed decision pair checks all holder weights, funded LP components and phase in projected storage. Identical intermediate states reuse before checks. Final views read all 1000 NFTs by ordinal on the private overlay. Earlier changed states sample ordinals 1, 999 and 1000.',
               'Single bucket, two wallets, no new activations or claims. Preserved ledger overlays for NFT, membership and royalty rights. No requalification of the royalty book or account history.',
               'Outcomes mark both physical positions, idle and compound by exact fractional shares plus funded individual and collective LP units, less actual contributions for ordinal 1000. Exclude royalties, unrelated reserves, gas and uncollected future fees. Mark vector fixed to opening lower USD prices. On-chain display flooring checked separately.',
               'Four synthetic endpoints. These simulated counterfactuals are not rankings for a live market or authority to change policy.']))
    print(args.branch,'checked',measured,'marks and',2*measured,'component calls',flush=True)


if __name__=='__main__':
    main()
