"""RC1 opposite cold Entry pair. Unsigned isolated Anvil calls with state carry only."""
import argparse
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import rc_cold_entry as base
from rc_cold_entry import (addr, number, read, sha, fingerprint, need, UNIT, CAP, STEP,
                           REVIEWED, words, ledger, digest, project, lab, record)
from rc_share_nav import model

COLD = '02464560289ee9ed2ef112a6e992c64cc147ae64d8ed98086c4c5a5f9712095e'
NAV = '906535c89014722cc68798cb77054006a8b4adbf29ef176b545cb427ad6d7475'


def observed(trace):
    fees, shares, verified = [], [], []
    for _,topics,payload in ledger(trace):
        if not topics:
            continue
        if topics[0]==digest(b'FeesCollected(uint256,uint256,uint256)'):
            fees.append(words(payload))
        elif topics[0]==digest(b'SharesAdded(uint256,uint256,uint256,uint256)'):
            shares.append(words(payload))
        elif topics[0]==digest(b'ContributionVerified(uint256,uint256,uint256,uint256,uint256,uint256,uint160,bytes32)'):
            verified.append(words(payload))
    prior, balancing = fees
    (minted,net), = shares
    (gross,upper,deployed,verified_net,mark,_), = verified
    return dict(prior0=prior[0],prior1=prior[1],balancing0=balancing[0],balancing1=balancing[1],
                minted=minted,net=net,gross=gross,upper=upper,deployed=deployed,verified=verified_net,mark=mark)


def verify_nav(prices,zzz,before,after,values):
    # The pinned independent model's original fixture identifies input asset by
    # row name. Use its ZZZ row for ZZZ and its ETH row for ETH. Operation type
    # and ordinal are checked separately against the real Entry and membership.
    row = 'grow' if zzz else 'activate'
    data = dict(values)
    for name, inventory in (('before',before),('after',after)):
        data.update({name+' '+key:val for key,val in inventory.items()})
    return model(dict(eth=prices['eth'],zzz=prices['zzz'],
                      **{'plain '+row+' '+key:val for key,val in data.items()}),row)


class Reverse(base.Case):
    def inventory(self):
        p=self.group()
        need(p[:2]==self.initial[:2] and p[5:]==self.initial[5:] and
             self.one('liquidity','secondaryId(uint256)',self.main)==self.residual,'LP changed')
        result=dict(spot=self.spot(),supply=self.one('vault','bucketTotalShares(uint256)',self.bucket),
                    shares=self.one('vault','sharesOf(uint256)',self.id),idle0=p[2],idle1=p[3])
        amounts=self.view('liquidity','portfolioAmounts(uint256)',self.main)
        for j,token in enumerate((0,self.zzz_token)):
            result['reserve'+str(j)]=self.one('fees','compoundBalance(uint256,address)',self.bucket,token)
            result['amount'+str(j)]=amounts[j]
        for kind,n in [('main',self.main),('residual',self.residual)]:
            need(self.one('position_manager','ownerOf(uint256)',n)==number(self.a['vault']),'LP custody')
            ticks=self.view('liquidity','ticks(uint256)',n)
            for label,tick in zip(('lower','upper'),ticks,strict=True):
                result[kind+' '+label]=(tick+887272)%2**256
            result[kind+' L']=self.one('position_manager','getPositionLiquidity(uint256)',n)
        return result

    def rights(self):
        return [self.one(k,sig+'(uint256)',self.id) for k,sig in (
            ('vault','sharesOf'),('vault','contributionUSD'),('vault','nftBucket'),
            ('royalty_rewards','weightOf'),('royalty_rewards','activationOrdinal'))]

    def transfer_to_fresh(self,grow):
        before=self.rights()
        need(grow or before==[0]*5,'Expected dormant')
        new=addr(0xd0111+int(grow))
        need(self.node.call('eth_getCode',new,'latest')=='0x' and not self.native(new)
             and not self.zzz(new),'Expected empty recipient')
        self.advance('transfer active' if grow else 'transfer dormant',
                     self.tx(self.owner,'nft','transferFrom(address,address,uint256)',
                             number(self.owner),number(new),self.id))
        self.owner=new
        self.state.setdefault(new,{})['balance']=hex(UNIT)
        need(self.one('nft','ownerOf(uint256)',self.id)==number(new) and
             self.rights()==before and not self.allowance(),'Transfer rights')

    def measured(self,label,tx,returns=False):
        est=number(self.request('eth_estimateGas',tx))
        padded=(est*120+99)//100
        print(label,est,padded,flush=True)
        need(21000<=est<=padded<=CAP,'32M with 20 percent padding')
        trace=self.advance(label,dict(tx,gas=hex(padded)),returns)
        return trace,dict(estimate=est,padded=padded,margin=CAP-padded,trace_gas=number(trace['gasUsed']))

    def refused(self,tx):
        failure=self.trace(tx,False)
        diff=self.trace(tx,True)
        need(failure.get('error') and set(diff['pre'])<={self.owner} and
             set(diff['post'])<={self.owner} and set(diff['post'].get(self.owner,{}))<={'nonce'},
             'Expected rollback')
        return failure.get('output','0x')[:10]

    def envelope(self,grow,amount,minimum):
        policy=self.one('protocol_policy','entryFingerprint()')
        return self.tx(self.owner,'activation_entry',REVIEWED,self.id,self.pool,
                       0 if grow else self.zzz_token,amount,minimum,lab.FINAL_TIME+STEP,
                       int(grow),300,policy,value=amount if grow else 0)

    def prepare(self,amount):
        self.transfer_to_fresh(False)
        self.advance('fund ZZZ',self.tx(self.gov,'zzz','transfer(address,uint256)',number(self.owner),amount),True)
        before=self.inventory()
        need(self.zzz(self.owner)==amount and self.allowance()==0,'Funding')
        no_approval=self.refused(self.envelope(False,amount,1))
        tx=self.tx(self.owner,'zzz','approve(address,uint256)',self.entry,amount)
        _,result=self.measured('exact approval',tx,True)
        need(self.allowance()==amount and self.zzz(self.owner)==amount and self.inventory()==before
             and self.rights()==[0]*5,'Approval only')
        self.count(999)
        return dict(result,amount=amount,no_approval_error=no_approval)

    def execute(self,grow,amount):
        label='native growth' if grow else 'ZZZ activation'
        target=self.spot()-self.spot()//100000
        self.advance(label+' external trade',self.tx(self.trader,'external_actor',
                     'moveTo(uint160,uint256)',target,8000*UNIT,value=8000*UNIT))
        before=self.inventory()
        need(before['spot']==target,'Move missed')
        old=self.rights()
        initial_zzz=0 if grow else amount
        need((self.native(self.owner),self.zzz(self.owner),self.allowance())==
             (UNIT,initial_zzz,initial_zzz),'Initial funds')
        # Quote by tracing with a permissive nonzero user floor. Never carry the quote.
        saved=self.state
        try:
            self.state=project(self.node,saved,self.trace(self.envelope(grow,amount,1),True))
            floor=self.one('position_manager','getPositionLiquidity(uint256)',self.main)-before['main L']
        finally:
            self.state=saved
        need(1<floor<2**128-1,'No added LP')
        refusal=self.refused(self.envelope(grow,amount,floor+1))
        need(refusal=='0x7dd37f70','Wrong refusal '+refusal)
        trace,result=self.measured(label,self.envelope(grow,amount,floor))
        row=observed(trace)
        self.receipts(trace,row)
        after=self.inventory()
        self.count(1000)
        new=self.rights()
        need(self.one('nft','ownerOf(uint256)',self.id)==number(self.owner) and
             new[0]==after['shares'] and new[2]==self.bucket and new[4]==1000 and
             new[3] in (1,2,3) and (not grow or new[2:]==old[2:]),'Rights')
        need(after['main L']-before['main L']==floor and not self.allowance() and
             self.native(self.owner)==UNIT-(amount if grow else 0) and self.zzz(self.owner)==0,'Net payment')
        need(self.native(self.a['vault'])==after['idle0'] and self.zzz(self.a['vault'])==after['idle1'],
             'Idle balances')
        row.update(credit=new[1]-old[1],input=amount)
        math=verify_nav(self.marks,not grow,before,after,row)
        return dict(result,exact_L=floor,excess_floor_error=refusal,before=before,after=after,
                    observed=row,independent=math,weight=new[3],activation_ordinal=new[4])


def run(args):
    read(HERE/'rc_cold_entry.py',COLD)
    read(HERE/'rc_share_nav.py',NAV)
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
        case=Reverse(local,roles,json.loads(private),prior['observed'],addr(number(trader)))
        amount=(110*UNIT**2+case.marks['zzz']-1)//case.marks['zzz']
        approval=case.prepare(amount)
        activate=case.execute(False,amount)
        case.transfer_to_fresh(True)
        grow=case.execute(True,15*UNIT**2//case.marks['eth'])
        need(local.head()==case.anchor and not local.reconstruct,'Chain state')
    need(local.child.poll() is not None,'Unclosed node')
    record(args.output/'result.json',dict(approval=approval,activate=activate,grow=grow,calls=local.calls,
           graph=base.GRAPH,seed=base.SEED,roles=base.ROLES,vault=base.BOUND_VAULT,anvil=base.ANVIL,
           prior=base.OBSERVATIONS,script=sha(Path(__file__).read_bytes()),actions=case.actions,
           cold=COLD,nav=NAV,timestamp=lab.FINAL_TIME,anchor=case.anchor['hash'],runtime_map=case.runtime_sha256,
           budget=CAP,padding_percent=20,submitted_transactions=0,deployment=False,sealing=False,
           production_approved=False,scope='Cold local Anvil estimates, synthetic market and two LP legs. '
           'Read-only deltas for trades, approval, transfers and ZZZ funding. Fresh owners each given one test ETH '
           'via request overrides. Exact minima quoted via trace and independently checked against deployed LP. '
           'No live market, provider, wallet wrapper or fee qualification.'))


if __name__=='__main__':
    parser=argparse.ArgumentParser(allow_abbrev=False)
    for param in ('anvil','fixture','roles','observations','output'):
        parser.add_argument('--'+param,type=Path,required=True)
    run(parser.parse_args())
