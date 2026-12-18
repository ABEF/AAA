"""Verify the complete post-reopening royalty image without executing EVM calls.

This verifier is specific to the authenticated 999→1000 fixture. It expects no
other funding, canonical carry, holder debt or asset beyond the scripted ones.
"""
import argparse
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from cohorts import screen, number, RECEIPT, hash_rows, need, digest, record
from cohort import _tickets, _nonzero, SALE_END
from rights import _get, _key
from audit import merge

REOPENED = '2e21beeb875ade03d14f2d2cce2a4721ddb153672b50b270920cebbab78ed060'
# Same independently specified royalty inputs and recipients, different LP
# actions, timing and interleaving. Each branch has its own immutable pin.
YEAR_THREE = '538e0b56ae25a32ff792daced25aa198f7a3fe510dd83ccf669334437fbe884f'
# Raw units before and after the late NFT joins each asset's book. The two
# outage windows enclose different receipts despite the same LP enrollment.
FUNDING = {61:(1,2999+1),62:(23+2029+1,3001),63:(71,1501+1499)}


def model(args):
    ctx,_,_,base=screen.state(args)
    pin=YEAR_THREE if getattr(args,'year_three',False) else REOPENED
    snap=screen.load(args.reopened,pin)
    if pin==YEAR_THREE:
        need(snap['stamp']==screen.lab.FINAL_TIME+1095*86400 and len(snap['entries'])==6,
             'Unexpected three-year projection')
    accounts=merge(base,snap['overlay'])
    roles=ctx['contracts']
    receiver=roles['royalties']
    slots=accounts[receiver]['storage']
    assets=[0]+[number(roles['currency_'+str(i)]) for i in range(64)]
    need(len(set(assets))==65 and ctx['sale_end']==SALE_END,'Asset or cutoff identity')
    expected={0:1,12:64|(SALE_END<<8)|(1<<72)|(1<<136),13:number(roles['access']),
              14:999,15:1499,18:65,21:1500,26:1000}
    tickets=_tickets(expected,ctx,True)
    owners=[nft for nft,_,weight in tickets for _ in range(weight)]
    need(len(owners)==1500 and len(set(owners))==1000,'Ticket population')

    # Pull exact paid units independently from the chronological receipt logs.
    # No direct credits or carry are expected in this synthetic graph.
    paid={}
    claim=digest(b'Claimed(uint256,address,address,uint256)')
    for step in snap['events']:
        for row in step['logs']:
            if row['address']==receiver and row['topics'][0]==claim:
                nft,asset,owner=map(number,row['topics'][1:])
                need(asset in assets and nft in ctx['ids'] and owner>0,'Claim event domain')
                key=(nft,asset)
                paid[key]=paid.get(key,0)+number(row['data'])
    payout={(ctx['ids'][index],assets[i+1]):int(value)
            for i,index,value in snap['album']['repayments']}
    need(len(paid)==6 and paid==payout,'Claim event vs wallet verification')
    summary=[]
    for index,asset in enumerate(assets):
        old,new=FUNDING.get(index-1,(0,0))
        gross=RECEIPT+old+new
        want={nft:0 for nft in ctx['ids']}
        cursor=0
        rounds=0
        for amount,size in ((RECEIPT+old,1499),(new,1500)):
            if size==1500:
                birth=rounds
            for _ in range(amount):
                want[owners[cursor]]+=1
                cursor+=1
                if cursor==size:
                    cursor=0
                    rounds+=1
        if asset:
            expected[_key(18)+index]=asset
        expected[_key(asset,19)]=1
        expected[_key(asset,16)]=1000|(1500<<16)|(cursor<<32)|(1<<48)
        book=_key(1,_key(asset,8))
        expected[book]=(rounds<<32)|cursor
        enroll=_key(asset,51)
        ends=(1<<1000)-1
        if asset:
            ends&=~127  # ERC20s admitted as one cohort at ordinal eight
        for word in range(4):
            expected[enroll+1+word]=(ends>>(256*word))&((1<<256)-1)
        expected[_key(1000,enroll)]=birth

        # Independently decode all holder amounts from the final packed fields.
        packed=_get(slots,book)
        decoded,stop=divmod(packed,1<<32)
        late=_get(slots,_key(1000,enroll))
        actual={}
        for ordinal,(nft,first,weight) in enumerate(tickets,1):
            debt=paid.get((nft,asset),0)
            if debt:
                location=_key(asset,_key(nft,52))
                expected[location]=debt
                need(_get(slots,location)==debt,'Counter paid')
            units=decoded*weight+max(0,min(weight,stop-first+1))
            amount=units-(late*weight if ordinal==1000 else 0)-debt
            need(amount==want[nft]-debt>=0,'Wrong remaining per-NFT units')
            actual[nft]=amount
        expected[_key(asset,23)]=sum(actual.values())
        if asset:
            balance=_get(accounts[roles['currency_'+str(index-1)]]['storage'],0,number(receiver))
        else:
            balance=number(accounts[receiver]['balance'])
        need(balance==sum(actual.values())==gross-sum(v for (_,a),v in paid.items() if a==asset),
             'Royalty backing')
        summary.append([balance,hash_rows([actual[nft] for nft in ctx['ids']])])
    # Full nonzero equality excludes absent-slot assumptions for every unpaid
    # debt as well as unknown alternate books, accruals or orphaned funds.
    need(_nonzero(slots)==expected,'Unexpected royalty storage')
    return dict(checkpoint=pin,currencies=len(assets),nft_per_currency=len(tickets),
                compared=len(assets)*len(tickets),holder_payments=len(paid),
                all_nonzero_words=len(expected),backed_balances_sha256=hash_rows(summary),
                live_calls=0,production_approved=False)


if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('--year-three',action='store_true')
    for name in ('cache','population','reopened','output'):
        cli.add_argument('--'+name,required=True,type=Path)
    opt=cli.parse_args()
    proof=model(opt)
    need(not opt.output.exists(),'Existing result')
    record(opt.output,proof)
    print('Exact final storage and balances',proof['compared'],flush=True)
