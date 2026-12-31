"""Settle at 32 entries per page, interrupt and reconstruct from the contract."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from four import (cli, project_at, resume, checkpoint, STAMP, DAY, number, screen,
          need, rights, principal, hash_rows, components, selector, HERE)
from exit4 import backing
from ledger4 import Ledger4, transfer, owner, royalty
from allocate import verify
sys.path.insert(0,str(HERE.parent/'popl-continuity'))
from holder_exit import refusing_wallet, batch

READY='2d7603fef5b4c642e645bb22599a06bf2b58950c8ae07dfece46dbd092f15257'
WALLET='0x'+'ef'*20
REJECT=700


def payout(s,group,refusal=None):
    def balance(who):
        return [s.cash(who,k) for k in s.legs]
    before={owner(s,n):balance(owner(s,n)) for n in group}
    ids=[s.ids[n-1] for n in group]
    paid=s.book['paid']
    task=s.tx(s.gov,'migration','distributePrincipal(uint256[])',32,len(ids),*ids)
    if not paid:s.reject('unauthorized payout',dict(task,**{'from':s.other}),'Unauthorized')
    count,tr=s.step('push',task,distribution=True)
    expected=[]
    for n in group:
        row=s.book['due'][str(n)]
        if not any(row) or n in paid or n==refusal:continue
        who=owner(s,n)
        expected.append([s.ids[n-1],number(who),number(who),*row])
        paid.append(n)
        for k in (0,1):before[who][k]+=row[k]
    need(count==[len(expected)] and expected==s.events(tr,'migration',
         'PrincipalPaid(uint256,address,address,uint256,uint256)') and
         s.events(tr,'migration','PrincipalDeferred(uint256)')==([[s.ids[refusal-1]]] if refusal else []),
         'Actual payments differ from expected recipients')
    need(all(before[who]==balance(who) for who in before),'Mixed or partial payment')
    verify(s,1000)
    s.book.setdefault('paid_rows',[]).extend(expected)


def recover(s):
    # Rebuild from principal flags, never from off-chain progress.
    durable=s.book.pop('paid')
    paid=[n for n,token in enumerate(s.ids,1) if principal(s,token)[2]==257]
    need(sorted(durable)==paid,'Lost principal or repeated payment')
    s.book['paid']=paid
    verify(s,1000)
    return paid


def finish(s):
    v=s.one
    need(len(s.book['paid'])==len(s.book['paid_rows'])==len(s.book['entries']) and
         backing(s)==[0,0],'Missing final payment')
    s.step('allow ordinary claims',s.tx(s.gov,'access','setPaused(bool)',0))
    s.reject('restart',s.tx(s.gov,'migration','resume(uint256,bytes32,uint128,uint256)',
                           s.bucket,s.pool,1,s.until),'LPExitLocked')
    s.reject('harvest',s.tx(s.gov,'vault','collectFees(uint256,uint256)',s.bucket,s.until),'LPExitLocked')
    s.advance(8*DAY+73,False)
    royalty(s,151)
    Ledger4(s).check('principal returned')
    s.results['distribution']=dict(ordered_payments_sha256=hash_rows(s.book['paid_rows']),
        paid=len(s.book['paid']),unique_beneficiaries=len(set(x[1] for x in s.book['paid_rows'])),
        recovered_ordinal=REJECT,remaining=backing(s),calls=sum(x['action']=='push' for x in s.costs),
        largest_padded_execution=max((125*x['trace_gas']+99)//100 for x in s.costs if x['action']=='push'))
    need(all(v('nft','ownerOf(uint256)',i)==number(owner(s,n))
             for n,i in enumerate(s.ids,1) if str(n) in s.book['entries']),'Beneficiaries')


def prove_claim(s):
    i=s.ids[REJECT-1]
    coin=number(s.a['currency_0'])
    items=[(0,0),(s.legs[1],0),(0,1),(coin,1)]
    s.reject('former owner reward',batch(s,i,s.gov,items),'Unauthorized')
    before=[s.cash(s.other,k) for k in (0,s.legs[1],coin)]
    amount=[s.one('royalties' if royalty else 'rewards','claimable(uint256,address)',i,k) for k,royalty in items]
    need(min(amount)>0,'Missing continuing credit')
    for amounts in (amount,[0]*4):
        got,_=s.step('post-exit claims',batch(s,i,s.other,items),claim=True)
        need(got==[32,4,*amounts],'Claim settlement')
    need([s.cash(s.other,k)-v for k,v in zip((0,s.legs[1],coin),before,strict=True)]==
         [amount[0]+amount[2],amount[1],amount[3]],'Payout balances')
    for k,j in items:
        role='royalties' if j else 'rewards'
        need(s.cash(role,k)==s.one(role,'liabilities(address)',k) and
             not s.one(role,'claimable(uint256,address)',i,k),'Claim backing')
    for c in range(2):
        s.book['ops'].append(dict(action='claim',bucket=2,time=s.stamp,ordinal=REJECT,coin=c,paid=amount[c]))
    Ledger4(s).check('rewards paid')
    s.results['after_exit']=dict(new_owner_paid=amount,repeated=[0]*4,principal_remaining=backing(s))


def run(args):
    with project_at(args,resume(args.prefix,'through1000',READY),'pay') as s:
        verify(s,1000)
        transfer(s,18,s.other)
        for n in range(1,321,32):payout(s,list(range(n,n+32)))
        transfer(s,1,s.other)
        seed=checkpoint(s,'interrupted')
    with project_at(args,seed,'after') as s:
        recovered=recover(s)
        need(1 in recovered and 18 in recovered and 5 not in recovered,'Recovered payment boundary')
        payout(s,[1,5,18,18])
        fallback=lambda who,n:s.tx(who,'migration','claimPrincipal(uint256,address)',s.ids[n-1],number(who))
        s.reject('new owner already paid',fallback(s.other,1),'InvalidState')
        # Only the external receiver is modeled by an isolated code override.
        # The 39 reviewed PoPL runtimes and their storage remain untouched.
        need(WALLET not in s.accounts and WALLET not in s.state,'Wallet collision')
        token=s.ids[REJECT-1]
        s.state[WALLET]=dict(code=refusing_wallet(args.compiler,s,token))
        transfer(s,REJECT,WALLET)
        for n in range(321,1001,32):
            group=list(range(n,min(1001,n+32)))
            payout(s,group,REJECT if REJECT in group else None)
        need(backing(s)==s.book['due'][str(REJECT)]==s.get('migration','claimablePrincipal(uint256)',token)
             and not any(s.cash(WALLET,c) for c in s.legs),'Missing or partial deferral')
        s.reject('former owner principal',fallback(s.gov,REJECT),'Unauthorized')
        s.step('receiver transfers NFT',dict(to=WALLET,data=selector('release()'),gas=hex(24000000),
                                             **{'from':s.gov}))
        s.book['owners'][str(REJECT)]=s.other
        need(s.one('nft','ownerOf(uint256)',token)==number(s.other),'Transfer after deferral')
        payout(s,[REJECT,1,REJECT])
        # Drop only the external fixture after proving no code-dependent rights remain.
        need(s.state[WALLET].keys()=={'code'},'Unexpected receiver state')
        del s.state[WALLET]
        finish(s)
        seed=checkpoint(s,'returned')
    with project_at(args,seed,'claimed') as s:
        prove_claim(s)
        checkpoint(s,'claimed')

if __name__=='__main__':run(cli())
