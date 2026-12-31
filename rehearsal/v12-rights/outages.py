"""Independent whole-unit royalty replay over a new mixed-failure two-leg branch."""
from pathlib import Path
import sys
HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'v12-cohorts'))
from cohorts import (Books, screen, need, rights, hash_rows, number, trade_owner,
                     refused_batch, DAY, RECEIPT, batch, TOKEN_RUNTIME, digest)
from aging import Aging
from series import STAMP


def independent(s, i, *, read_all=None):
    # Enumerate tickets in actual descending activation order followed by ordinal 1000.
    # Whole turns scale to wide amounts without mimicking the contract's bitmap.
    order=rights._order()
    tickets=[n for n in [*range(998,-1,-1),999] for _ in range(1+(order[n]>>11))]
    need(len(tickets)==1500 and tickets[-1]==999,'Unexpected weight sequence')
    due=[0]*1000
    cursor=0
    funded=0
    for coin,amount,cohort in [[i,str(RECEIPT),999],*s.results['receipts']]:
        if coin!=i:
            continue
        width={999:1499,1000:1500}[cohort]
        turns,tail=divmod(int(amount),width)
        funded+=int(amount)
        for t in range(width):
            due[tickets[t]]+=turns+int((t-cursor)%width<tail)
        cursor=(cursor+tail)%width
    paid=0
    for asset,idx,amount in s.results['repayments']:
        if asset==i:
            due[idx]-=int(amount)
            paid+=int(amount)
    coin=s.assets[i]
    actual=([s.one('royalties','claimable(uint256,address)',nft,coin) for nft in s.ids]
            if read_all is None else read_all(s,coin))
    need(due==actual and min(due)>=0 and cursor==s.one('royalties','allocationCursor(address)',coin)
         and sum(due)==funded-paid==s.cash('royalties',coin),'Ticket, carry or conservation mismatch')
    return dict(currency=i,rights_sha256=hash_rows(actual),funded_raw=str(funded),
                paid_raw=str(paid),unpaid_raw=str(sum(due)),cursor=cursor,accounts=len(due))


def checks(s):
    Aging.begin(s)
    s.events_private=[]
    s.visited=set(s.current)
    s.results.update(receipts=[],repayments=[],snapshots={},recovery=[])
    s.assets={i:number(s.a[f'currency_{i}']) for i in range(60,64)}
    for i,coin in s.assets.items():
        raw=s.accounts[s.a[f'currency_{i}']]['code']
        need(digest(bytes.fromhex(raw[2:]))=='0x'+TOKEN_RUNTIME and
             s.one('royalties','openingPool(address)',coin)==RECEIPT==s.cash('royalties',coin),
             'Opening inputs')
    s.advance(2*DAY)
    s.sync(62,0)
    # Three distinct amounts. Two are still awaiting their first opening sync.
    before={61:1,62:2**240+1498,63:2999}
    for i,qty in before.items():
        s.fault_on(i,True)
        s.receipt(i,qty,999)
    s.receipt(60,2,999)
    s.entry(False,125)
    need(s.active==1000 and len(s.current)==2,'Entrant or residual lost')
    for i,coin in s.assets.items():
        need(s.one('royalties','eligibleCount(address)',coin)==(1000 if i==60 else 999),'Cohort')
    # A payment after activation but before successful enrollment stays with the incumbents.
    for i in before:
        s.receipt(i,1501,999)
    s.receipt(60,1500,1000)
    s.sync(60,1500)
    s.payout(999,s.other,[('r',60)])
    nft=s.ids[0]
    trade_owner(s,nft,s.gov,s.other)
    s.reject('previous holder',batch(s,nft,s.gov,[(0,0)]),'Unauthorized')
    refused_batch(s,nft)
    s.payout(0,s.other,[('lp',0),('r',60)])
    trade_owner(s,nft,s.other,s.gov)
    s.save('deferred')
    s.advance(8*DAY)
    s.recover(61,before[61]+1501)
    s.receipt(61,1500,1000)
    s.sync(61,1500)
    s.fault_on(61,True)
    # A second outage of an already enrolled currency must never remove rights.
    s.receipt(61,3001,1000)
    s.advance(45*DAY)
    s.entry(True,57)
    for i,coin in s.assets.items():
        need(s.one('royalties','eligibleCount(address)',coin)==(1000 if i<=61 else 999),
             'Growth changed royalty enrollment')
    s.recover(63,before[63]+1501)
    s.receipt(63,1501,1000)
    s.sync(63,1501)
    s.fault_on(61,False)
    s.sync(61,3001)
    s.payout(999,s.other,[('r',63),('r',61)])
    s.save('partial')
    s.advance(180*DAY)
    s.recover(62,before[62]+1501)
    s.receipt(62,3000,1000)
    s.sync(62,3000)
    s.payout(0,s.gov,[('lp',s.legs[1]),('r',62)])
    s.payout(999,s.other,[('r',62)])
    s.save('recovered')
    proof=[]
    for i in s.assets:
        proof.append(independent(s,i))
        print('Matched 1000 royalty rows',i,s.node.calls,flush=True)
    s.results['oracle']=proof
    all_assets=[0]+[number(s.a['currency_'+str(i)]) for i in range(64)]
    for coin in all_assets:
        value=s.cash('royalties',coin)
        need(s.one('royalties','eligibleCount(address)',coin)==1000 and
             s.one('royalties','eligibleWeight(address)',coin)==1500 and
             s.one('royalties','accounted(address)',coin)==value==s.one('royalties','liabilities(address)',coin)
             and not s.one('royalties','pending(address)',coin)
             and (coin in s.assets.values() or value==RECEIPT),'Unexplained balance or enrollment')
    s.results['backed_currencies']=len(all_assets)
    s.results['lp_backing_sha256']=hash_rows(s.snapshot())
    s.results['scope']='Three overlapping read failures plus one healthy control. Same lab token code. Elapsed time is simulated.'


if __name__=='__main__':
    args=screen.parser().parse_args()
    args.output.mkdir(exist_ok=False)
    ctx,info,accounts,owned=screen.restart(args,args.output)
    with owned as node:
        scenario=Books(node,ctx,info,accounts,args.output)
        checks(scenario)
        scenario.finish()
