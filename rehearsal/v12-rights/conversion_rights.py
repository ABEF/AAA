"""LP settlement after activation, growth, royalty outages and partial claims."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import opening as history
from oracle import (Portfolio, word, weights, flatten, key, merge, number, screen,
                    hash_rows, need, STAMP, record, digest)
from conversion import ADD, PLAN, WORDS
from series import Sequence, DAY
sys.path.insert(0,str(history.HERE.parent/'v12-aging'))
from settle import trade_owner, batch, components

REPLAY='84b9d56deb866d924a0de04d75a509f873cdb7a86092d8d3475355ec81d07573'
RECOVERED='4dad60d1bf0d5175e04174e262391ebdf2522d47d86ec599cb9ba3fd0481757c'


def resume(args):
    proof=screen.load(args.opening,REPLAY)
    checkpoint=screen.load(args.recovered,RECOVERED)
    ctx,_,_,accounts=screen.state(args)
    p=Portfolio(ctx,None)
    slots=lambda role: accounts[p.roles[role]]['storage']
    p.bucket=word(slots('vault'),key(9))
    p.incumbent=word(slots('nft'),2,p.ids[0])
    p.quantities=weights(slots,p.ids)
    p.books={(b,c):flatten(slots('rewards'),p.quantities[b],tree,c)
             for b,tree in enumerate((key(p.bucket,5),6)) for c in (0,1)}
    origin=proof['opening']
    need(proof['graph_sha256']==screen.GRAPH_SHA and origin['components_sha256']==hash_rows(p.rows())
         and origin['phase_sha256']==hash_rows([sorted(b.phase.items()) for b in p.books.values()]),
         'Opening differs from zero-seed reconstruction')
    p.dust=origin['dust']
    p.compound=list(map(int,origin['compound']))
    p.burn=list(map(int,origin['burn']))
    for action in checkpoint['events']:
        p.replay(action)
    need(p.counts['SharesAdded']==2 and p.counts['CollectiveWeightSynchronized']==1 and
         len(p.paid)==2 and p.elapsed==180*DAY,'Unexpected continuation')
    p.compare(merge(accounts,checkpoint['overlay']),checkpoint,'recovered')
    return checkpoint,p


def compare(s,p,direct):
    # Compare every leaf and future phase after taking ZZZ, adding direct ETH,
    # transferring an NFT and paying the next claim. Direct credits are outside
    # allocation-tree outstanding amounts.
    rows=merge(s.accounts,s.state)
    store=rows[s.a['rewards']]['storage']
    for b,tree in enumerate((key(p.bucket,5),6)):
        for c in range(2):
            actual=flatten(store,p.quantities[b],tree,c)
            expected=p.books[b,c]
            need(actual.phase==expected.phase and actual.balances==expected.balances,'Tree mismatch')
    for b in (0,1):
        for i,nft in enumerate(p.ids):
            root=key(nft,13+b)
            need(word(store,root,0)==direct[b][i] and not word(store,root,s.legs[1]),'Direct book')
    final=p.rows()
    for c,asset in enumerate(s.legs):
        extra=sum(map(sum,direct)) if c==0 else 0
        total=sum(sum(row[c]) for row in final)+extra
        need(word(store,15,asset)==extra and s.cash('rewards',asset)==total==
             s.one('rewards','liabilities(address)',asset),'Net settlement')
    return hash_rows([final,direct])


def settle(s,p):
    a=s.a
    zzz=s.legs[1]
    pool=s.get('pools','accounting(bytes32)',s.pool)[:5]
    need(pool==[0,zzz,10020,200,0] and s.one('lp_converter','conversionLossBps()')==100 and
         not s.one('lp_converter','enabled()'),'Unexpected route terms')
    def code(k):
        return number(digest(bytes.fromhex(s.accounts[a[k]]['code'][2:])))
    policy=[zzz,0,*pool,number(a['pool_manager']),number(a['state_view']),code('zzz'),
            number(digest(b'ZZZ_NATIVE_ETH_V1')),code('pool_manager'),code('state_view'),
            number(digest(b'isolated V12 next-owner settlement'))]
    (route,),_=s.step('configure reviewed lab route',s.tx(s.gov,'lp_converter',ADD,*policy))
    need(route==key(number(digest(b'ZZZ_TYPED_V4_ROUTE_V1')),4663,number(a['lp_v4_executor']),
                    number(a['lp_converter']),*policy),'Route identity')
    s.step('enable lab route',s.tx(s.gov,'lp_converter','setEnabled(bool)',1))
    # Use distinct ordinals across cohorts, including the oldest contributors.
    ids=sorted(p.ids[i] for i in [*range(1,930,31),950,995])
    need(len(ids)==32==s.one('rewards','MAX_CONVERSION_NFTS()'),'Maximum conversion width')
    indexes=[p.ids.index(nft) for nft in ids]
    inputs=[[p.books[b,1].balances[i] for b in (0,1)] for i in indexes]
    total=sum(map(sum,inputs))
    need(total>0 and all(components(s,n)[1]==r for n,r in zip(ids,inputs,strict=True)),
         'ZZZ debit differs from independent ledger')
    quote=s.one('oracle','quote(address,address,uint256)',zzz,0,total)
    floor=(quote*99+99)//100
    def convert(amount):
        return s.tx(s.gov,'rewards','convertBatch(address,uint256[],bytes32,uint256,uint256)',
                    zzz,160,route,amount,s.until,len(ids),*ids)
    s.reject('uneconomic aligned quote',convert(floor),'Slippage')
    plan=screen.load(Path('cache-q03-fullgraph-20261203/RECONSTRUCTION_PLAN_PRIVATE.json'),PLAN)
    row,=[r for r in plan['actions'] if r['number']==1367]
    swap={k:row['row']['submitted'][k] for k in ('from','to','data','value')}
    need(swap['to']==a['external_actor'] and swap['data'].startswith('0x1db050a0') and
         WORDS('0x'+swap['data'][10:])==[1,10**18,4295128740,1] and number(swap['value'])==10**18,
         'Fixture trade')
    spot=s.spot()
    s.step('controlled price move',swap)
    need(s.spot()<spot and s.one('oracle','quote(address,address,uint256)',zzz,0,total)==quote,'Price check')
    before=[s.cash('rewards',coin) for coin in s.legs]
    (out,),trace=s.step('convert reviewed selection',convert(floor))
    need(out>=floor and s.cash('rewards',0)==before[0]+out and s.cash('rewards',zzz)==before[1]-total,
         'Settlement differs')
    for role,spender in [('rewards','lp_converter'),('lp_converter','lp_v4_executor')]:
        need(not s.one('zzz','allowance(address,address)',number(a[role]),number(a[spender])) and
             not any(s.cash(spender,t) for t in s.legs),'Surviving allowance or funds')
    direct=[[0]*1000 for _ in range(2)]
    events=[]
    cumulative=assigned=0
    for nft,i,row in zip(ids,indexes,inputs,strict=True):
        for b,units in enumerate(row):
            cumulative+=units
            next_total=out*cumulative//total
            direct[b][i]=next_total-assigned
            assigned=next_total
            p.books[b,1].balances[i]=0
        events.append([nft,zzz,*row,direct[0][i],direct[1][i]])
        expected=[p.books[b,0].balances[i]+direct[b][i] for b in (0,1)]
        need(components(s,nft)==[expected,[0,0]],'Unpaid holder or duplicated debit')
    emitted=s.events(trace,'rewards','LPRewardsConverted(uint256,address,uint256,uint256,uint256,uint256)')
    need(events==emitted and assigned==out and cumulative==total,'Settlement events')
    first=compare(s,p,direct)
    pick=next(i for i in indexes if min(direct[b][i] for b in (0,1))>0)
    nft=p.ids[pick]
    trade_owner(s,nft,s.gov,s.other)
    s.reject('previous owner after conversion',batch(s,nft,s.gov,[(0,0)]),'Unauthorized')
    due=sum(p.books[b,0].balances[pick]+direct[b][pick] for b in (0,1))
    old=s.cash(s.other,0)
    tx=batch(s,nft,s.other,[(0,0)])
    result,_=s.step('new owner claims converted and original ETH',tx,claim=True)
    again,_=s.step('empty repeat',tx,claim=True)
    need(result==[32,1,due] and again==[32,1,0] and s.cash(s.other,0)==old+due and
         components(s,nft)==[[0,0],[0,0]],'Owner settlement or repeat')
    for b in (0,1):
        p.books[b,0].balances[pick]=direct[b][pick]=0
    final=compare(s,p,direct)
    return dict(conversions=len(ids),input_zzz_raw=str(total),oracle_wei=str(quote),minimum_wei=str(floor),
                output_wei=str(out),paid_eth_wei=str(due),ordinal=pick+1,repeat_wei=0,
                converted_sha256=first,claim_sha256=final,components_checked_per_snapshot=4000)


def run(args):
    args.output.mkdir(exist_ok=False)
    snap,p=resume(args)
    print('Independent replay matched recovered portfolios',flush=True)
    ctx,info,accounts,owned=screen.restart(args,args.output)
    with owned as node:
        s=Sequence(node,ctx,info,accounts,args.output)
        s.stamp,s.active=STAMP,snap['active']
        s.advance(snap['stamp']-STAMP,False)
        s.state=snap['overlay']
        need(s.legs_now()==(s.main,s.residual) and s.full_rights()==snap['rights'],'Resumed portfolio')
        s.snapshot()
        initial=s.state[s.a['royalties']]
        result=settle(s,p)
        need(s.state[s.a['royalties']]==initial and node.head()['stateRoot']==s.head['stateRoot'] and
             not node.reconstruct,'Royalty or base mutation')
        record(args.output/'result.json',dict(graph_sha256=screen.GRAPH_SHA,opening_sha256=REPLAY,
               continuation_sha256=RECOVERED,recovered_lp=p.history[-1],settlement=result,costs=s.costs,
               refused=s.rejections,approved=False,submitted=0,sealing=False,deployment=False,
               scope='Single synthetic bucket. Favorable price required. No live conversion qualification.'))
        print('Reconciled',result['conversions'],'conversions and next-owner settlement',flush=True)


if __name__=='__main__':
    cli=screen.parser()
    cli.add_argument('--opening',required=True,type=Path)
    cli.add_argument('--recovered',required=True,type=Path)
    run(cli.parse_args())
