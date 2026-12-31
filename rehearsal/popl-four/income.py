"""Replay modeled events reconstructed from the independent ledger, not captured logs."""
from pathlib import Path
import json
import sys
from types import SimpleNamespace
from collections import defaultdict

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'popl-integration'))
from bundle import admit, need, sha
root=Path(sys.argv.pop()).resolve(strict=True)
admit(root)
from frontend_api.earnings_exact_lp import ExactReplay, EXACT_TOPICS
from frontend_api.earnings_replay import TOPICS
from frontend_api.earnings_prices import value_report

LAYOUT={(r,n):(h,t,w) for (r,h),(n,t,w) in TOPICS.items()}
LAYOUT.update({('rewards',n):(h,t,w) for h,(n,t,w) in EXACT_TOPICS.items()})


def encode(x):
    return '0x'+format(x,'064x')


def replay(data,scope):
    p=data['p']
    selected={int(r['token_id']):r['mint_ordinal'] for r in scope}
    card=len(scope)==1
    descriptors={a['address']:SimpleNamespace(**a) for a in p['assets']}
    x=ExactReplay(data['stamp'],**(dict(nft_id=next(iter(selected))) if card else
        dict(wallet_ids=tuple(selected),tracked_assets=tuple(descriptors))))
    x.begin(data['roles'],p['lpAssets'],p['royaltyAssets'],fee_intake_version=1,royalty_settlement_version=4)
    t=data['opening']-5000
    tx=1
    log=0

    def emit(role,name,*args):
        nonlocal log
        h,indexed,words=LAYOUT[role,name]
        need(len(args)==indexed+words,'Event layout')
        topics=[h]+[encode(i) for i in args[:indexed]]
        payload='0x'+''.join(encode(i)[2:] for i in args[indexed:])
        log+=1
        x(data['roles'][role],topics,payload,tx,encode(tx),t,encode(tx+10000),log)

    def royalties(name,*args):
        emit('royalties',name,*args)

    royalties('AssetAdded',0,0)
    royalties('MintEndConfigured',data['opening']-3600,data['opening'])
    ids=list(map(int,data['ids']))
    # Only ordinal assignment matters to this replay. Holder sets are checked from contract reads.
    for i,token in enumerate(ids,1):
        tx+=1
        emit('nft','Transfer',0,1,token)
    t=data['opening']
    tx+=1
    royalties('RoyaltyOpeningFinalized',t,0,0)
    grants=list(data['royalty'])
    units=[]
    assets=[int(a,16) for a in p['lpAssets']]
    def distribute(limit):
        nonlocal t,tx
        while grants and grants[0][0]<limit:
            t,unit=grants.pop(0)
            tx+=1
            if not units:royalties('AssetAdded',int(p['royaltyAssets'][1],16),0)
            total=sum(x.weights.values())
            need(total>0,'Missing cohort')
            for factor,addr in enumerate(p['royaltyAssets'],1):
                tx+=1
                amt=unit*total*factor
                royalties('RoyaltiesAllocated',int(addr,16),amt,len(x.weights),total,0,0)
                royalties('RoyaltiesReceived',int(addr,16),amt,1)
            units.append((t,unit,set(x.weights)))

    for kind,*args in data['events']:
        if kind=='time':
            distribute(args[0])
            tx+=1
            t=args[0]
        elif kind=='add':
            n,b,old,issued,total,members,net=args
            token=ids[n-1]
            bucket=data['keys'][b]
            emit('rewards','ShareWeightSynchronized',token,bucket,n,old,old+issued,total)
            if not old:
                emit('rewards','CollectiveWeightSynchronized',token,n,0,1,members)
                emit('membership','MembershipActivated',token)
                royalties('Activated',token,1+(data['order'][n-1]>>11))
            emit('vault','SharesAdded',token,bucket,issued,net)
        elif kind=='paid':
            n,c,paid=args
            emit('rewards','Claimed',ids[n-1],assets[c],int(p['owner'],16),paid)
        else:
            b,c,*rest=args
            role,name={'credit':('rewards','PoolRewardsCredited'),'fees':('fees','FeesAllocated'),
                       'dust':('fees','MembershipDustSettled')}[kind]
            emit(role,name,data['keys'][b],assets[c],*rest)
    distribute(data['stamp']+1)
    x.finish()
    report=x.report(descriptors)
    need(report['window']==dict(after_timestamp_exclusive=data['stamp']-86400,
                                 through_timestamp_inclusive=data['stamp']),'24-hour bounds')
    for item in scope:
        i=int(item['token_id'])
        claim=item['claimable']['lp']
        need({r['asset']:int(r['raw']) for r in claim}=={a:sum(x.components(i,a)) for a in p['lpAssets']},
             'Exact replay differs from paid/unpaid LP')
    for period,lower in [('all_time',0),('last_24h',data['stamp']-86400)]:
        want=defaultdict(int)
        for t,n,stream,c,value in data['rows']:
            if t>lower and ids[n-1] in selected:
                want[p['lpAssets'][c],('lp_individual','lp_collective')[stream]]+=value
        for t,unit,cohort in units:
            if t<=lower:continue
            for token,n in selected.items():
                if token in cohort:
                    for factor,a in enumerate(p['royaltyAssets'],1):
                        want[a,'royalties']+=unit*factor*(1+(data['order'][n-1]>>11))
        for row in report[period]:
            for kind in ('lp_individual','lp_collective','royalties'):
                need(int(row[kind+'_raw'])==want[row['asset'],kind],'Earnings '+period+' '+kind)
    # Synthetic display prices only. The original ERC-20 has no reviewed price here.
    prices={a:dict(available=a in p['lpAssets'],usd_per_token_18=(
        str((2400 if a==p['lpAssets'][0] else 2)*10**18) if a in p['lpAssets'] else None)) for a in descriptors}
    return value_report(report,descriptors,prices)


def run(source,target):
    data=json.loads(source.read_bytes())
    all_items=data['items']
    wallet=replay(data,all_items)
    cards={x['token_id']:replay(data,[x]) for x in all_items}
    with target.open('x',encoding='utf-8') as out:
        json.dump(dict(input=sha(source),wallet=wallet,cards=cards),out,sort_keys=True)
    print(source.stem,sha(target),wallet['event_count'],flush=True)

if __name__=='__main__':
    folder,out,*labels=sys.argv[1:]
    Path(out).mkdir(exist_ok=True)
    for label in labels:
        run(Path(folder)/('private-'+label+'.json'),Path(out)/('private-'+label+'.json'))
