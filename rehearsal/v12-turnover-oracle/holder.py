"""Reconcile holder outcomes through successive ordinary guarded adjustments.

Resume exactly at the published, already verified day-ten book. Apply *only*
new successful financial events to the eager allocation model. All future
checkpoint storage and EVM calls are independent comparisons, never seeds.
No send method, deployment, seal, RPC endpoint, journal or signer is needed.
"""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0,str(HERE.parent/'v12-lp-oracle'))
from oracle import (Portfolio, Sequence, weights, flatten, screen, need, STAMP, N, merge,
                    STAGES, word, key, number, hash_rows, record, logs, digest)
from series import accounting

BASE = '3272c0fad6568ac968779f92d64a1836c485bf131dceace53b3c17c1eef848c3'
SAMPLE = (0, 998, 999)


def storage_accounts(portfolio, accounts):
    return lambda role:accounts[portfolio.roles[role]]['storage']


def seed(ctx, accounts, folder):
    prior = screen.load(ROOT/'evidence/v12-lp-oracle-20261214/INDEX.json',BASE)
    need(prior['graph_sha256']==screen.GRAPH_SHA and prior['root_accounts_sha256']==screen.ACCOUNTS
         and screen.lab.sha(HERE.parent/'v12-lp-oracle/oracle.py')==prior['script_sha256']
         and prior['snapshots_sha256']['reopened']==STAGES['reopened'],'Different LP oracle')
    checkpoint = screen.load(folder/'private-reopened.json',STAGES['reopened'])
    need(hash_rows(checkpoint['events'])==prior['evm']['actions_sha256'] and
         hash_rows(checkpoint['overlay'])==prior['evm']['input_state_sha256'],'Different prefix')
    portfolio = Portfolio(ctx,None)
    slots = storage_accounts(portfolio,merge(accounts,checkpoint['overlay']))
    vault,fees,rewards=slots('vault'),slots('fees'),slots('rewards')
    bucket = word(vault,key(9))
    portfolio.bucket = bucket
    portfolio.quantities = weights(slots,portfolio.ids)
    portfolio.next = len(checkpoint['events'])
    portfolio.elapsed = checkpoint['stamp']-STAMP
    portfolio.incumbent = word(slots('nft'),2,portfolio.ids[0])
    portfolio.dust = [word(fees,key(bucket,1),t) for t in portfolio.assets]
    portfolio.compound = [word(fees,key(bucket,2),t) for t in portfolio.assets]
    portfolio.burn = [word(fees,3,t) for t in portfolio.assets]
    portfolio.books = {(b,c):flatten(rewards,portfolio.quantities[b],tree,c)
                       for b,tree in enumerate((key(bucket,5),6)) for c in (0,1)}
    final = prior['stages'][-1]
    need(bucket and word(vault,9)==1 and portfolio.next==final['actions']==100
         and portfolio.elapsed==final['elapsed'] and portfolio.quantities[1]==[1]*N
         and hash_rows(portfolio.rows())==prior['evm']['actual_sha256']
         and hash_rows([sorted(b.phase.items()) for b in portfolio.books.values()])==final['phase_sha256']
         and portfolio.dust==final['dust'] and list(map(str,portfolio.compound))==final['compound']
         and list(map(str,portfolio.burn))==final['burn'],'Earlier book changed')
    return portfolio,checkpoint


def extend(p,accounts,previous,snap,label):
    need(previous['events']==snap['events'][:p.next] and
         previous['entries']==snap['entries'][:len(previous['entries'])],'Discontinuous event prefix')
    # The companion independently determines these NAV terms from amounts,
    # entry prices and per-position debt. Take these, not minted shares, as
    # inputs and verify issuance rounding, unchanged membership and supply.
    entries = iter(snap['entries'][len(previous['entries']):])
    old_supply = sum(p.quantities[0])
    issued = 0
    for transaction in snap['events'][p.next:]:
        seen = logs(transaction['logs'],p.topics,p.roles)
        need(not any(row[0]=='Claimed' for row in seen),'Unexpected payout')
        for row in seen:
            if row[0]=='SharesAdded':
                entry = next(entries)
                proof=entry['checks']
                incumbent,net = int(proof['incumbent_nav']),int(proof['net_usd'])
                amount = (old_supply+issued)*net//incumbent
                need(entry['growth'] and entry['elapsed']==transaction['elapsed'] and
                     amount==int(proof['issued_shares'])>0 and
                     row[1:]==(p.ids[entry['ordinal']-1],p.bucket,amount,net),'Net share issue')
                issued+=amount
        p.replay(transaction)
    need(next(entries,None) is None and p.elapsed==snap['stamp']-STAMP and
         sum(p.quantities[0])==old_supply+issued,'Entry or clock mismatch')
    merged=merge(accounts,snap['overlay'])
    slots=storage_accounts(p,merged)
    nft,vault=slots('nft'),slots('vault')
    need(all(word(nft,2,t)==(p.entrant if i==N-1 else p.incumbent)
             and word(nft,11,t)==i+1 and word(vault,3,t)==p.bucket
             for i,t in enumerate(p.ids)),'Holder, NFT or domain changed')
    p.compare(merged,snap,label)
    need(p.quantities[1]==[1]*N,'Membership changed during turnover')
    stage=p.history[-1]
    stage.update(new_shares=str(issued),total_shares=str(old_supply+issued),
                 quantity_digest=hash_rows(p.quantities))
    return stage


def principal(s,positions):
    # Reconstruct each pair of token amounts from the PositionManager NFT at
    # session spot. Round down per physical leg, never add raw liquidity units.
    mark=s.spot()
    raw=[0,0]
    for pos in positions:
        info=s.get('position_manager','getPoolAndPositionInfo(uint256)',pos)
        pool_id=number(digest(b''.join(k.to_bytes(32,'big') for k in info[:5])))
        need(len(info)==6 and pool_id==s.pool and tuple(info[:2])==s.legs and not info[4] and
             s.one('position_manager','ownerOf(uint256)',pos)==number(s.a['vault']),
             'Unexpected position key or owner')
        def sqrt(shift):
            value=(info[5]>>shift)&0xffffff
            return accounting._sqrt(value-(1<<24) if value>=(1<<23) else value)
        bounds=(sqrt(8),sqrt(32))
        liquidity=s.one('position_manager','getPositionLiquidity(uint256)',pos)
        need(bounds[0]<bounds[1] and liquidity>0,'Invalid leg')
        amounts=accounting._amounts(bounds,mark,liquidity)
        need(list(amounts)==s.get('liquidity','amounts(uint256)',pos),'Physical amounts')
        for c in (0,1):
            raw[c]+=amounts[c]
    need(raw==s.get('liquidity','portfolioAmounts(uint256)',positions[0]),'Portfolio amounts')
    return raw


def display(s,p,positions,point):
    physical=principal(s,positions)
    idle=s.group_now()[2:4]
    nav=0
    need(list(positions)==point['ids'] and int(point['spot_x96'])==s.spot() and
         idle==ints(point['idle']) and physical==pair(point['main'],point['residual']), 'Different market')
    for c,token in enumerate(p.assets):
        lower,upper,_=s.get('oracle','priceBounds(address)',token)
        decimals=s.one('oracle','tokenDecimals(address)',token)
        need(0<lower<=upper and 0<=decimals<=77 and
             (lower,upper,10**decimals)==tuple(int(point[k][c]) for k in ('prices_lo','prices_hi','scales')),
             'Unknown token mark')
        nav+=(physical[c]+idle[c]+p.compound[c])*lower//(10**decimals)
    weights_now=p.quantities[0]
    supply=sum(weights_now)
    values=[nav*w//supply for w in weights_now]
    need(0<=nav-sum(values)<N and min(values)>0,'Unexplained valuation residual')
    return values,dict(total_nav_usd18=str(nav),display_remainder_usd18=nav-sum(values),
                       values_sha256=hash_rows(values),physical=list(map(str,physical)),
                       idle=list(map(str,idle)))


def verify(s,p,snap,point,full):
    if s.stamp<snap['stamp']:
        s.advance(snap['stamp']-STAMP,False)
    s.state=snap['overlay']
    head=s.node.head()
    need(s.stamp==snap['stamp']==number(head['timestamp']),'Wrong read anchor')
    pos=s.legs_now()
    need(pos==tuple(snap['positions'][-1]['ids']) and len(pos) in (1,2),'Wrong portfolio')
    totals = s.snapshot()
    names=['individual','collective','compound','burn','dust','liability']
    need(all([t[k] for t in totals]==ints(point[name]) for k,name in enumerate(names))
         and sum(p.quantities[0])==int(point['share_total']), 'Unmatched turnover classes')
    expected = p.rows()
    for c,asset in enumerate(totals):
        own,shared=tuple(sum(row[c][b] for row in expected) for b in (0,1))
        need(asset[:6]==(own,shared,p.compound[c],p.burn[c],p.dust[c],own+shared),
             'Reserve or class attribution')
    values,summary=display(s,p,pos,point)
    sample=range(N) if full else SAMPLE
    calls=s.node.calls
    actual=[]
    for i in sample:
        nft=s.ids[i]
        mark=s.get('nft','currentLPValue(uint256)',nft)
        need(mark==[1,values[i]],'Marked value mismatch')
        claims=[s.get('rewards','claimableComponents(uint256,address)',nft,asset) for asset in s.legs]
        need(claims==expected[i],'Claimable component mismatch')
        actual.append([i+1,mark[1],claims])
    need(s.node.calls-calls==3*len(sample) and head==s.node.head() and not s.node.reconstruct,
         'Read count or identity changed')
    summary.update(checked_nfts=len(actual),nft_value_and_rewards_sha256=hash_rows(actual),
                   account_diff_sha256=hash_rows(s.state))
    return summary,values


def ints(values):
    return [int(x) for x in values]


def pair(*rows):
    return [sum(int(v) for v in column) for column in zip(*rows,strict=True)]


def usd(mark, amounts):
    return sum(int(a)*int(p)//int(d) for a,p,d in zip(amounts,mark['prices_lo'],mark['scales'],strict=True))


def audit_growth(portfolio, cycle):
    op = cycle['intervening']
    if op['kind']=='harvest':
        return None
    old,new = op['before'],op['after']
    proof=op['entry']['checks']
    need(old['ids']==new['ids'] and old['ticks']==new['ticks'] and
         new['liquidity'][1]==old['liquidity'][1] and int(new['liquidity'][0])>int(old['liquidity'][0])
         and int(old['share_total'])==sum(portfolio.quantities[0]),'Growth geometry or supply')
    # Reprice both old positions at actual placement spot with old liquidity.
    # Preserve per-leg token rounding before summing, then per-asset USD floors.
    def amounts(row):
        return pair(*(accounting._amounts(tuple(map(accounting._sqrt,ticks)),int(new['spot_x96']),int(qty))
                      for ticks,qty in zip(row['ticks'],row['liquidity'],strict=True)))
    need(amounts(new)==pair(new['main'],new['residual']), 'Physical principal')
    legs = next(x['collected'] for x in cycle['operations'] if x['label']=='entry')
    # All pre-entry dust is settled first and each newly earned remainder
    # settles at its own barrier. Neither can fund an incoming share.
    release0,release1 = [[int(v)//20 for v in amounts] for amounts in legs]
    release0=pair(release0,portfolio.compound)
    old_lp=usd(old,amounts(old))
    incumbent=old_lp+usd(old,pair(old['idle'],release0))+usd(old,release1)
    new_lp=usd(old,amounts(new))
    net=new_lp+usd(old,new['idle'])-incumbent
    issue=net*int(old['share_total'])//incumbent
    need([release0,release1]==proof['compound_released'] and
         0<issue==int(new['share_total'])-int(old['share_total'])==int(proof['issued_shares'])
         and incumbent==int(proof['incumbent_nav']) and net==int(proof['net_usd'])
         and new_lp-old_lp==int(proof['marginal_lp_usd']), 'Entrant or incumbent accounting')
    return dict(ordinal=op['entry']['ordinal'],asset=op['kind'],shares=str(issue),
                incumbent_usd18=str(incumbent),net_usd18=str(net))


def outcomes(pre,post):
    # Pre- and post-call marks are deliberately the same for this comparison.
    # These are mark deltas, not cash flows or realized losses. The intervening
    # contributions and harvests occurred BEFORE the two samples being compared.
    diff=[y-x for x,y in zip(pre,post,strict=True)]
    return dict(decrease=sum(x<0 for x in diff),unchanged=diff.count(0),increase=sum(x>0 for x in diff),
                least_usd18=str(min(diff)),greatest_usd18=str(max(diff)),total_usd18=str(sum(diff)),
                ordinal_1000_usd18=str(diff[-1]),deltas_sha256=hash_rows(diff))


def reserve_controls(portfolio, point, observed):
    # Require each wrong accounting model to disagree with the actual responses
    # somewhere, even though a plausible conversion to display dollars can round
    # the effect away for an individual NFT.
    situations = {
        'residual_omitted':pair(point['main'],point['idle'],point['compound']),
        'rewards_as_principal':pair(point['main'],point['residual'],point['idle'],point['compound'],point['liability']),
        'burn_as_principal':pair(point['main'],point['residual'],point['idle'],point['compound'],point['burn']),
    }
    rejected={}
    for tag,wrong in situations.items():
        w=portfolio.quantities[0]
        nav=usd(point,wrong)
        supply=sum(w)
        count=sum(nav*shares//supply!=actual for shares,actual in zip(w,observed,strict=True))
        need(count>0, 'Indistinguishable control')
        rejected[tag]=count
    return rejected


TURNOVER='eb39319793aa66c9dfb18d982712a0a451aaf7d4127c518d193f98bc39d5d8ab'


def main():
    parser=screen.parser()
    parser.add_argument('--prefix',type=Path,required=True)
    parser.add_argument('--turns',type=Path,required=True)
    args=parser.parse_args()
    args.output.mkdir(exist_ok=False)
    report=screen.load(ROOT/'evidence/v12-turnover-20261214/TURNOVER.json',TURNOVER)
    need(report['graph']==screen.GRAPH_SHA and report['initial_checkpoint']==STAGES['reopened']
         and [r['index'] for r in report['cycles']]==[1,2,3,4], 'Wrong turnover release')
    ctx,info,accounts,owned=screen.restart(args,args.output)
    p,previous=seed(ctx,accounts,args.prefix)
    results=[]
    with owned as node:
        s=Sequence(node,ctx,info,accounts,args.output)
        s.stamp,s.active=STAMP,N
        for cycle in report['cycles']:
            index=cycle['index']
            growth=audit_growth(p,cycle)
            ops=[]
            for side in ('before','after'):
                name=side+str(index)
                snap=screen.load(args.turns/f'private-{name}.json',report['snapshots'][name])
                for event in snap['events'][p.next:]:
                    ops.append((event['action'],event['elapsed'],hash_rows(event['logs'])))
                stage=extend(p,accounts,previous,snap,name)
                previous=snap
                stage['reads'],values=verify(s,p,snap,cycle[side],name=='after4')
                if side=='before':
                    before,held,basis=values,p.rows(),stage['quantity_digest']
                    need(stage['new_shares']==(growth['shares'] if growth else '0'),'Growth mismatch')
                else:
                    # Each intervening growth/harvest in this recorded workload
                    # drained the then-accrued LP fees before the adjustment.
                    need(stage['new_shares']=='0' and basis==stage['quantity_digest'] and held==p.rows()
                         and not any(int(x) for leg in cycle['collected'] for x in leg)
                         and all(cycle['before'][key]==cycle['after'][key] for key in ('prices_lo','scales')),
                         'Adjustment altered shares/fees or changed the comparison mark')
                    results.append(dict(cycle=index,growth=growth,display_changes=outcomes(before,values)))
                print('Verified',name,stage['reads']['checked_nfts'],flush=True)
            need(ops==[(op['label'],op['elapsed'],op['ledger_event_sha256']) for op in cycle['operations']],
                 'Operation transcript drift')
        rejects=reserve_controls(p,cycle['after'],values)
        need(s.full_rights()==report['rights'] and p.counts['ShareWeightSynchronized']==2
             and p.counts['CollectiveWeightSynchronized']==0 and p.next==227, 'End projection')
    need(owned.child.poll() is not None, 'Unclosed private reader')
    views=sum(stage['reads']['checked_nfts'] for stage in p.history)
    record(args.output/'INDEX.json',dict(profile='guarded-fixed-artwork-review-20261213',
        graph_sha256=screen.GRAPH_SHA,source_sha256=screen.lab.sha(Path(__file__)),
        starting_oracle_sha256=BASE,turnover_sha256=TURNOVER,previous_actions_reused=100,
        new_actions=p.next-100,events=dict(p.counts),stages=p.history,cycles=results,
        final_negative_controls_wrong_values=rejects,claims_calls=views*2,valuation_calls=views,
        earlier_read_ordinals=[i+1 for i in SAMPLE],final_all_nfts=N,
        scope=['Only the suffix after the previously verified day-ten book. No earlier actions replayed.',
               'All projected leaf balances and effective phases checked at eight states. Same pair and bucket, two wallets, no new claims, conversions or transfers.',
               'Four ordinary adjustments with unchanged control and fee rights at the replacement itself. Growth and standalone harvest happen before those pairs.',
               'Per-NFT display changes use equal lower marks within each pre/post pair, not across pairs. Include both physical legs, idle, designated compound. Exclude claimable funds, dust, burn, gas and royalties. Integer value residual is display rounding, not missing principal.',
               'Reuses the synthetic traces and sampled external inputs. EVM reads use an owned private Anvil with pinned account overlays. No live market, production lifecycle or sustained profitability claims.'],
        owned_child_stopped=True,transactions_sent=0,deployment=False,sealing=False,
        production_approved=False,independent_audit=False))
    print('Checked',views,'marks and',2*views,'claimable pairs',flush=True)


if __name__=='__main__':
    main()
