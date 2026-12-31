"""Check every live NFT against an eager, independent whole-unit allocation ledger."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from dense import (restore,project_at,save,screen,need,number,Ledger4,prices,owner,transfer,
                   DAY,fund,buckets,record)
from four import crosses,hash_rows


def settle(s,ledger,n,c):
    token=s.ids[n-1]
    units=sum(ledger.due(n)[c])
    who=owner(s,n)
    coin=s.legs[c]
    before=s.cash(who,coin)
    got,_=s.step('claim after transfer',s.tx(who,'rewards','claim(uint256,address)',token,coin),claim=True)
    need(got==[units] and units>0 and s.cash(who,coin)==before+units,'Payout not reconciled')
    op=dict(action='claim',bucket=s.book['entries'][str(n)][0],time=s.stamp,ordinal=n,coin=c,paid=units)
    s.book['ops'].append(op)
    ledger.apply(op)


def finish(args,seed):
    with project_at(args,seed,'all') as s:
        rows=s.book['entries']
        need(len(rows)==1000 and [sum(b==k for b,q in rows.values()) for k in range(4)]==[250]*4,
             'Full funded population required')
        if not s.book.get('dense_grow'):
            fund.enter(s,3,6,False,15)
            fund.enter(s,3,64,True,18)
            fund.collect(s,3)
            s.book['dense_grow']=True
            save(s,'grow')
        if not s.book.get('dense_harvest'):
            s.pool=s.book['primary']
            s.advance(11*DAY)
            crosses(s)
            prices(s,s.spot())
            fund.collect(s,0)
            s.book['dense_harvest']=True
            save(s,'harvest')
        if not s.book.get('dense_compound'):
            s.pool=s.book['primary']
            s.advance(12*DAY)
            fund.collect(s,0,True)
            s.book['dense_compound']=True
            save(s,'compound')
        ledger=Ledger4(s)
        ledger.check('before transfers')
        for n in (1,3,4,6):transfer(s,n,s.other)
        for i,n in enumerate((1,3,4,6)):settle(s,ledger,n,i%2)
        transfer(s,1,s.gov)
        ledger.check('post claims')
        holders=[]
        for n,token in enumerate(s.ids,1):
            b,q=rows[str(n)]
            need(s.one('nft','ownerOf(uint256)',token)==number(owner(s,n)) and
                 s.one('vault','sharesOf(uint256)',token)==q==ledger.qty[b][n-1]>0 and
                 s.one('vault','nftBucket(uint256)',token)==s.book['keys'][b] and
                 s.one('royalties','weightOf(uint256)',token)==1+(ledger.order[n-1]>>11),'Position '+str(n))
            holders.append((n,b,q,int(owner(s,n)==s.other)))
        legs=[len(buckets.physical(s,k)) for k in s.book['keys']]
        need(legs==[2,1,1,1],'Changed position composition')
        s.results['population']=dict(legs=legs,position_digest=hash_rows(holders),
            actions={kind:sum(op['action']==kind for op in s.book['ops']) for kind in
                    ('activate','grow','compound','harvest','claim','replace')},
            units_credited=len(ledger.rows),distinct_shares=len(set(r[2] for r in holders)),
            per_bucket=[sum(ledger.qty[b]) for b in range(4)],payments=ledger.payments)
        save(s,'confirmed')
        record(args.output/'proof.json',dict(population=s.results['population'],rights=s.results['rights']))


if __name__=='__main__':
    parser=screen.parser()
    parser.add_argument('--prefix',type=Path,required=True)
    parser.add_argument('--pin',required=True)
    options=parser.parse_args()
    options.output.mkdir(exist_ok=False)
    finish(options,restore(options.prefix,options.pin))
