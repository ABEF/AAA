"""One mixed wallet at seven projected lifecycle anchors. No signing or network RPC."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from four import cli, project_at, resume, need, record, sha
from ledger4 import Ledger4, owner
from allocate import calculate
from joined import snapshot, claim_config
from frontend_api.service import Projection

VIEWS=[
    ('before1','live',0,0,'d796ac6f47ec2982e69ab341d66cbecfb4e2f0cc355a41f05fffe1ac29552fac'),
    ('exit1','closing',1,0,'f8cd6e76bb9d01a05c3a3e994b89496fa6a272b57d18b26b2bd70a2fa770de13'),
    ('alloc1','through256',2,256,'5fead802fc189408f379707a558d0982dc4aae097bf63c809cb7a48ecd9fd284'),
    ('alloc1','through1000',3,1000,'2d7603fef5b4c642e645bb22599a06bf2b58950c8ae07dfece46dbd092f15257'),
    ('pay1','interrupted',3,1000,'62933c2cb40ed5c13f41d4dee3bb2d3fe85faf19ab11c8b88985b6d2a32d4878'),
    ('pay1','returned',3,1000,'85049fa72eefb9aaf5cbdda5d146d744f5bde01bfaaded0d151ff3532614e8f5'),
    ('pay1','claimed',3,1000,'9212cf5f058e7ca8b3f7de480c53b06936f67c3213a8ad70d91f6fdbb5f44b9c')
]


def verify(s,label,phase,cursor):
    cfg,_=claim_config(s)
    cfg['assets']=cfg['assets'][:3]
    p=Projection(cfg,snapshot(s),clock=lambda:s.stamp)
    eth,zzz,coin=[x['address'] for x in cfg['assets']]
    manifest=dict(chain=p.chain,confirmations=1,maxAgeSeconds=120,owner=s.other,
                  configuration=p.identity,assets=sorted(cfg['assets'],key=lambda x:x['address']),
                  lpAssets=[eth,zzz],royaltyAssets=[eth,coin],
                  nft=s.a['nft'],vault=s.a['vault'],access=s.a['access'])
    amounts=calculate(s)[0] if cursor else {}
    ledger=Ledger4(s)
    cards=[]
    for token,n in sorted((token,i) for i,token in enumerate(s.ids,1) if owner(s,i)==s.other):
        item=p.nft(str(token))
        pos=item['position']
        k=str(n)
        b,q=s.book['entries'].get(k,(0,0))
        bucket=s.book['keys'][b] if q else 0
        closed=q and str(b) in s.book.get('gross',{})
        status='dormant' if not q else 'exited' if closed else 'active'
        weight=1+(ledger.order[n-1]>>11) if q else 0
        need(item['owner']==s.other and item['mint_ordinal']==n and item['token_id']==str(token)
             and pos['status']==status and pos['activated']==bool(q) and pos['royalty_weight']==weight
             and pos['bucket_id']==str(bucket) and pos['shares_raw']==str(q),'Position '+k)
        available,usd=s.get('nft','currentLPValue(uint256)',token)
        need(pos['current_lp_value']['raw']==(str(usd) if available else None)
             and (status=='active' or (available and usd==0)),'Valuation')
        lp={eth:sum(ledger.due(n)[0]),zzz:sum(ledger.due(n)[1])}
        base=(sum(row[1] for row in s.book['royalty'])-s.book.get('late',{}).get(k,0))*weight
        if n==700 and label=='claimed':base=0
        for category,due in [('lp',lp),('royalties',{eth:base,coin:2*base})]:
            rows=item['claimable'][category]
            need(len(rows)==2 and {r['asset']:int(r['raw']) for r in rows}==due,'Balance '+category+' '+k)
        ret=item['principal_return']
        paid=n in s.book.get('paid',[])
        need(ret['phase_code']==phase and ret['paid']==paid and ret['allocated']==(n<=cursor)
             and ret['beneficiary']==s.other,'Principal phase')
        for asset,x in zip([eth,zzz],amounts.get(k,[0,0]),strict=True):
            row=next(r for r in ret['assets'] if r['asset']==asset)
            need(row['allocated_raw']==(str(x) if n<=cursor else None)
                 and row['remaining_raw']==(str(0 if paid else x) if n<=cursor else None)
                 and row['claimable_raw']==(str(0 if paid else x) if phase==3 else None),'Principal receivable')
        cards.append(item)
    return dict(p=manifest,items=cards,ids=list(map(str,s.ids)),rows=ledger.rows,
                events=ledger.events,royalty=s.book['royalty'],stamp=s.stamp,keys=s.book['keys'],
                roles={k:s.a[k] for k in ('nft','membership','vault','fees','rewards','royalties','handoff')},
                opening=s.book['open'],order=ledger.order)


def run(args):
    for sub,label,phase,cursor,digest in VIEWS:
        obj=resume(args.prefix.parent/sub,label,digest)
        with project_at(args,obj,'view_'+label) as s:
            data=verify(s,label,phase,cursor)
        path=args.output/('private-'+label+'.json')
        record(path,data)
        print(label,len(data['items']),sha(path),flush=True)

if __name__=='__main__':run(cli())
