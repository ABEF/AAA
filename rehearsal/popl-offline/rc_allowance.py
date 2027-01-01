"""RC1 nonzero ZZZ allowance and transfer checks. Synthetic read overrides only."""
import argparse
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import rc_reverse_entry as previous
from rc_cold_entry import (addr, number, read, sha, fingerprint, need, UNIT, CAP, STEP,
                           REVIEWED, project, lab, record, data)
from rc_reverse_entry import base, observed, verify_nav

REVERSE = 'c7f0eab06d931a46ff7c10ba0b88380c9d62dd4bb264df1a48072129878af138'


class Allowance(previous.Reverse):
    def entry_tx(self,grow,amount,minimum):
        policy=self.one('protocol_policy','entryFingerprint()')
        return self.tx(self.owner,'activation_entry',REVIEWED,self.id,self.pool,
                       self.zzz_token,amount,minimum,lab.FINAL_TIME+STEP,int(grow),300,policy)

    def transfer(self,sender,recipient):
        self.advance('transfer NFT',self.tx(sender,'nft','transferFrom(address,address,uint256)',
                                            number(sender),number(recipient),self.id))
        need(self.one('nft','ownerOf(uint256)',self.id)==number(recipient),'NFT transfer')

    def test_return(self,recipient,request,amount):
        # The old ZZZ approval still belongs to the seller. Neither wallet can
        # use it to enter while the buyer holds the NFT and has no allowance.
        need(not self.node.call('eth_getCode',recipient,'latest')[2:] and not self.native(recipient)
             and not self.zzz(recipient),'Expected new recipient')
        self.state.setdefault(recipient,{})['balance']=hex(UNIT)
        self.advance('fund recipient',self.tx(self.gov,'zzz','transfer(address,uint256)',
                                              number(recipient),amount),True)
        seller=self.owner
        before=self.rights(),self.zzz(seller),self.allowance(),self.inventory()
        self.transfer(seller,recipient)
        stale=self.refused(request)
        need(stale==data('Unauthorized()'),'Unexpected former-owner refusal')
        self.owner=recipient
        need(self.zzz(recipient)==amount and self.allowance()==0 and self.rights()==before[0],
             'Buyer rights')
        buyer=self.refused({**request,'from':recipient})
        need(buyer=='0xfb8f41b2','Buyer used seller approval')
        self.transfer(recipient,seller)
        self.owner=seller
        need(before==(self.rights(),self.zzz(seller),self.allowance(),self.inventory()),
             'Transfer changed wallet exposure or liquidity')
        return dict(former_owner=stale,new_owner_unapproved=buyer)

    def check_entry(self,grow,amount):
        # The grow branch models a pre-existing, finite allowance with one
        # extra raw unit. The entry under review never requests that surplus.
        label='growth' if grow else 'activation'
        wallet=self.zzz(self.owner)
        need(wallet>amount and self.allowance()==0,'Fresh allowance')
        old=self.rights()
        initial=self.inventory()
        previous=amount+1 if grow else amount-1
        self.advance('existing '+label+' approval',self.tx(self.owner,'zzz','approve(address,uint256)',
                                                         self.entry,previous),True)
        need(self.allowance()==previous,'Prior approval')
        out=dict(input_raw=amount,initial_allowance=previous)
        if not grow:
            short=self.refused(self.entry_tx(False,amount,1))
            need(short=='0xfb8f41b2' and self.allowance()==amount-1,'Short by one')
            out['short_error']=short
            tx=self.tx(self.owner,'zzz','approve(address,uint256)',self.entry,amount)
            _,out['replacement']=self.measured('nonzero replacement',tx,True)
        current=amount+int(grow)
        need(self.allowance()==current and self.zzz(self.owner)==wallet and
             self.rights()==old and self.inventory()==initial,'Approval changed funds or rights')
        self.count(1000 if grow else 999)
        target=self.spot()-self.spot()//100000
        self.advance(label+' external trade',self.tx(self.trader,'external_actor',
                     'moveTo(uint160,uint256)',target,8000*UNIT,value=8000*UNIT))
        before=self.inventory()
        need(before['spot']==target,'Spot move')
        saved=self.state
        try:
            self.state=project(self.node,saved,self.trace(self.entry_tx(grow,amount,1),True))
            floor=self.one('position_manager','getPositionLiquidity(uint256)',self.main)-before['main L']
        finally:
            self.state=saved
        need(1<floor<2**128-1,'No added LP')
        out['excess_floor_error']=self.refused(self.entry_tx(grow,amount,floor+1))
        need(out['excess_floor_error']==data('Slippage()') and self.allowance()==current and
             self.zzz(self.owner)==wallet and self.inventory()==before and self.rights()==old,'Rollback')
        request=self.entry_tx(grow,amount,floor)
        out['transfers']=self.test_return(addr(0xd0120+int(grow)),request,amount)
        # Re-evaluate the exact old calldata after ownership returns. This is
        # an unchanged-policy validity check, never an instruction to resend.
        need(request==self.entry_tx(grow,amount,floor),'Terms changed')
        trace,gas=self.measured(label,request)
        out.update(gas)
        row=observed(trace)
        self.receipts(trace,row)
        after=self.inventory()
        new=self.rights()
        self.count(1000)
        need(new[0]==after['shares'] and new[2]==self.bucket and new[4]==1000 and
             new[3] in (1,2,3) and (not grow or new[2:]==old[2:]),'Entitlement')
        need(after['main L']-before['main L']==floor and self.native(self.owner)==UNIT
             and self.zzz(self.owner)==wallet-amount and self.allowance()==current-amount,
             'Wallet debit')
        need(self.native(self.a['vault'])==after['idle0'] and self.zzz(self.a['vault'])==after['idle1'],
             'Idle balances')
        row.update(credit=new[1]-old[1],input=amount)
        out.update(exact_L=floor,remaining_allowance=self.allowance(),debit=wallet-self.zzz(self.owner),
                   independent=verify_nav(self.marks,True,before,after,row),observed=row,
                   active_weight=new[3],activation_ordinal=new[4],request_sha256=fingerprint(request))
        return out

    def exercise(self):
        self.transfer_to_fresh(False)
        start,growth=[(usd*UNIT**2+self.marks['zzz']-1)//self.marks['zzz'] for usd in (120,10)]
        self.advance('fund owner',self.tx(self.gov,'zzz','transfer(address,uint256)',
                                         number(self.owner),start+growth+1),True)
        activate=self.check_entry(False,start)
        grow=self.check_entry(True,growth)
        before=self.inventory(),self.rights()
        _,revoke=self.measured('owner revocation',self.tx(self.owner,'zzz','approve(address,uint256)',
                                                           self.entry,0),True)
        need(self.zzz(self.owner)==1 and self.allowance()==0 and before==(self.inventory(),self.rights()),
             'Revocation effects')
        return dict(activate=activate,grow=grow,revoke=revoke,final_allowance=0)


def run(args):
    read(HERE/'rc_reverse_entry.py',REVERSE)
    read(HERE/'rc_cold_entry.py',previous.COLD)
    read(HERE/'rc_share_nav.py',previous.NAV)
    private=read(args.fixture/'private-genesis.json',base.SEED)
    roles=json.loads(read(args.roles,base.ROLES))[0]
    prior=json.loads(read(args.observations,base.OBSERVATIONS))
    need(prior['state']==base.SEED and prior['roles']==base.ROLES and prior['actor_fixture']==base.WALLET,'Prior')
    trader,=re.findall(r'vm.prank\(address\(uint160\((0x[0-9a-fA-F]+)\)\)\);\s+actor.moveTo',
                       read(args.fixture/'test/Maximum.t.sol',base.WALLET).decode('ascii'))
    args.output.mkdir(exist_ok=False)
    snapshot=args.output/'private-genesis.json'
    with snapshot.open('xb') as f:
        f.write(private)
    local=base.ColdNode(args.anvil,snapshot,args.output/'node',lab.FINAL_TIME-1)
    with local:
        case=Allowance(local,roles,json.loads(private),prior['observed'],addr(number(trader)))
        results=case.exercise()
        need(local.head()==case.anchor and not local.reconstruct,'Chain state')
    need(local.child.poll() is not None,'Unclosed node')
    record(args.output/'result.json',dict(**results,calls=local.calls,
           graph=base.GRAPH,seed=base.SEED,roles=base.ROLES,vault=base.BOUND_VAULT,anvil=base.ANVIL,
           prior=base.OBSERVATIONS,script=sha(Path(__file__).read_bytes()),actions=case.actions,
           reverse=REVERSE,cold=previous.COLD,nav=previous.NAV,timestamp=lab.FINAL_TIME,
           anchor=case.anchor['hash'],runtime_map=case.runtime_sha256,budget=CAP,padding_percent=20,
           submitted_transactions=0,deployment=False,sealing=False,production_approved=False,
           scope='Cold local Anvil calls with read overrides. Two-leg synthetic RC1. '
           'Exact nonzero replacement and finite growth allowance. Ownership returns before '
           'deadline, unchanged policy and market after quote. Synthetic native gas funding. '
           'No live token, browser, nonce, provider or fee qualification.'))


if __name__=='__main__':
    parser=argparse.ArgumentParser(allow_abbrev=False)
    for param in ('anvil','fixture','roles','observations','output'):
        parser.add_argument('--'+param,type=Path,required=True)
    run(parser.parse_args())
