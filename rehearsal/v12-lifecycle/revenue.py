"""Independent LP and royalty claims while every exit liability remains open."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from session import run, need, number, hash_rows
from payouts import resume


def mixed(s,who,id_):
    choices = [(0,0),(s.legs[1],0),(0,1)] + [(number(s.a['currency_'+str(j)]),1) for j in range(29)]
    def batch(user,items):
        args=[i for asset,royalty in items for i in [id_,asset,royalty]]
        return s.tx(user,'claim_router','claimBatch((uint256,address,bool)[])',32,len(items),*args,
                    gas=12_000_000)
    def amounts():
        return [s.one('royalties' if flag else 'rewards','claimable(uint256,address)',id_,x)
                for x,flag in choices]
    def backing():
        totals={}
        for x,flag in choices:
            module='royalties' if flag else 'rewards'
            actual=s.cash(module,x)
            need(actual==s.one(module,'liabilities(address)',x),'Reward backing')
            totals[x,flag]=actual
        return totals
    expected = amounts()
    need(len(expected)==32 and all(expected),'Nonempty mixed claims')
    s.reject('former owner',batch(s.gov,choices),'Unauthorized')
    s.reject('duplicate claim',batch(who,choices[:1]*2),'DuplicateClaim')
    s.reject('oversized claim',batch(who,choices+[choices[0]]),'InvalidBatch')
    base = backing()
    before = {x:s.cash(who,x) for x,_ in choices}
    result,_ = s.step('32 claims',batch(who,choices),claim=True)
    need(result==[32,32,*expected] and not any(amounts()),'Amount, ordering or consumption')
    after = backing()
    for key,n in zip(choices,expected,strict=True):
        need(base[key]-after[key]==n,'Incorrect ledger debit')
        before[key[0]]+=n
    need(all(s.cash(who,k)==amount for k,amount in before.items()),'Incorrect holder credit')
    again,_ = s.step('repeat paid entries',batch(who,choices[:3]),claim=True)
    need(again==[32,3,0,0,0] and backing()==after,'Duplicate debit')
    s.results['withdrawals']=dict(count=len(choices),lp_assets=2,royalty_assets=30,
        exact_ordered_units_sha256=hash_rows(expected),native_and_token_credits=True)


def fresh(s,holders):
    # One receipt covers a full ticket cycle plus one indivisible wei.
    count = s.one('royalties','eligibleWeight(address)',0)
    need(count==1500 and s.one('royalties','eligibleCount(address)',0)==1000,'Eligible cohort')
    def send(amount):
        tx={'to':s.a['royalties'],'from':s.gov,'value':hex(amount),'data':'0x'}
        s.step('royalty receipt',tx)
        s.step('sync ETH',s.tx(s.other,'royalties','sync(address)',0))
    def entitlement(id_):
        return s.one('royalties','claimable(uint256,address)',id_,0)
    entries = {}
    for i in range(1000):
        id_=s.ids[i]
        wt = s.one('royalties','weightOf(uint256)',id_)
        entries[id_]=[entitlement(id_),wt]
    need(sum(w for x,w in entries.values())==count and {w for x,w in entries.values()}=={1,2,3},'Weight sum')
    index=s.one('royalties','allocationCursor(address)',0)
    send(count+1)
    total=0
    winner=[]
    for i,(id_,(old,weight)) in enumerate(entries.items()):
        paid=entitlement(id_)
        if paid==old+weight+1:
            winner.append(i)
            first=s.one('royalties','ticketStart(uint256)',id_)
            need(first<=index+1<first+weight,'Rounding unit to wrong ticket')
        else:
            need(paid==old+weight,'Missing or excess future royalty')
        total+=paid
    need(len(winner)==1 and total==s.one('royalties','liabilities(address)',0)==s.cash('royalties',0),
         'Residual after full 1,000-NFT proof')
    j=winner[0]
    id_,who=s.ids[j],holders[j]
    need(s.get('nft','evolution(uint256)',id_)==[1,4],'LP exited lifecycle')
    previous=s.cash(who,0)
    raw=entitlement(id_)
    s.step('post-exit royalty claim',s.tx(who,'royalties','claim(uint256,address)',id_,0),claim=True)
    need(s.cash(who,0)==previous+raw and not entitlement(id_) and
         s.one('royalties','liabilities(address)',0)==total-raw==s.cash('royalties',0),'Post-exit owner credit')
    s.results['future_royalties']=dict(holder_checks=1000,cycle=count,rotating_wei=1,paid_winning_ticket=True,
                                       stage=4,weights=[1,2,3])


if __name__=='__main__':
    with run() as s, resume(s) as source:
        users,receipt=source
        mixed(s,users[0],s.ids[0])
        print('Claim coverage verified',flush=True)
        fresh(s,users)
        need(receipt['totals']==[s.cash('migration',i) for i in s.legs] and
             s.one('access','lpExitStarted()')==1,'Claims reduced principal')
