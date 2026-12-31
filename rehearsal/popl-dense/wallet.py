"""Consume the exact completed index and history prefix in the current unsigned API."""
from pathlib import Path
import sys
import time
sys.path.insert(0,str(Path(__file__).resolve().parent))
from tape import captured,cli,Projection,sha,need,record,json,number

DB='e61be4a470b0ae79f8efe669f951257d8539d44e388ffee8a2c3045e460a9dda'
CP='2aa70e5061cce606239fe9e5b106d429d95b5b9ed3c1d2b2b2c905d8c77c6e8c'


def project(args):
    with captured(args) as (s,rpc,cfg):
        directory=args.prefix.parent/'early2'
        path=directory/'checkpoint.json'
        db=directory/'indexed.sqlite'
        need(sha(db)==DB and sha(path)==CP,'Artifact pin')
        cfg['history']['database']=str(db.resolve())
        cfg['earnings_history']['checkpoint']=dict(path=str(path.resolve()),sha256=CP)
        start=time.monotonic()
        p=Projection(cfg,rpc,clock=lambda:s.stamp+int(time.monotonic()-start))
        eth,zzz,coin=[x['address'] for x in cfg['assets']]
        manifest=dict(chain=p.chain,confirmations=1,maxAgeSeconds=120,
                  configuration=p.identity,assets=sorted(cfg['assets'],key=lambda x:x['address']),
                  lpAssets=[eth,zzz],royaltyAssets=[eth,coin],checkpoint=CP,review={},
                  nft=s.a['nft'],vault=s.a['vault'],access=s.a['access'])
        h=rpc.blocks[51]['hash']
        for who,indices in ((s.other,[1,2,3,4]),(s.gov,[5,6,7,8,9,10])):
            paths={'/v1/protocol':p.protocol()}
            base='/v1/wallets/'+who
            paths[base+'/summary-all/51']=p.wallet_summary_all(who,51)
            paths[base+'/aggregate/51/0']=p.wallet_aggregate(who,51,0)
            cards=[]
            for token,n in sorted((s.ids[i-1],i) for i in indices):
                base='/v1/nfts/'+str(token)
                card=p.nft_at(str(token),51,h)
                earned=p.earnings_at(str(token),51,h)
                paths[base+'/at/51/'+h]=card
                paths[base+'/earnings/at/51/'+h]=earned
                need(card['owner']==who and card['mint_ordinal']==n and
                     card['position']['status']==('dormant' if n in (4,7,8) else 'exited') and
                     card['principal_return']['paid']==(n in (1,2,5)),'Wrong owner or exit state')
                for kind,role in [('lp','rewards'),('royalties','royalties')]:
                    for row in card['claimable'][kind]:
                        need(int(row['raw'])==s.one(role,'claimable(uint256,address)',token,number(row['asset'])),
                             'Claimable differs from contract')
                cards.append(card)
                print('reconciled',n,round(time.monotonic()-start,2),flush=True)
            need(all(len(json.dumps(r).encode())<=1<<20 for r in paths.values()),'Reply budget')
            record(args.output/('private-'+str(len(cards))+'.json'),
                   dict(paths=paths,pins=manifest,owner=who,stamp=s.stamp,items=cards))
        need(sha(db)==DB and sha(path)==CP,'Input changed')

if __name__=='__main__':project(cli())
