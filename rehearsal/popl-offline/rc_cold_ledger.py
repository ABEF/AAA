"""Unsigned RC1 opening-ledger recovery with one or all token readers unavailable."""
import argparse
import json
from pathlib import Path
import re
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import rc_cold_entry as base
from rc_cold_entry import addr, number, read, sha, fingerprint, need, lab, ledger, digest, project, words
import cohort
import rights

COLD='02464560289ee9ed2ef112a6e992c64cc147ae64d8ed98086c4c5a5f9712095e'
COHORT='07314e0e63a23ce50dfb104982c070ac9b4cfcf2fe30809f1397dcf7e0c32fb2'
RIGHTS='2cf424627638f3740915f5a42e2a30d7f6966317d36e3783e85e9efc364b90f1'
ROY='royalty_rewards'
CLAIM=(12_000_000,20)
SYNC=(24_000_000,25)
INDEX=18


class Ledger(base.Case):
    def view(self,key,sig,*values):
        # A zero RPC caller is the mock token's failingReader after restoration.
        # Use the same nonzero external reader before, during and after failure.
        if key=='currency_17' and sig=='balanceOf(address)':
            return words(self.request('eth_call',self.tx(self.gov,key,sig,*values)))
        return super().view(key,sig,*values)

    def initialize(self,seed):
        self.accounts=seed['alloc']
        self.roy=number(self.a[ROY])
        self.asset=number(self.a['currency_17'])
        self.ids=[rights._key(4663,number(self.a['vault']),i) for i in range(1,1001)]
        self.ctx=dict(contracts=self.a,ids=self.ids,sale_end=cohort.SALE_END,extra=dict(entrant=self.owner))
        need(self.ids[-1]==self.id and self.one(ROY,'assetCount()')==65 and
             self.one(ROY,'assets(uint256)',INDEX)==self.asset and self.one(ROY,'royaltiesOpen()')==1,
             'Maximum registry')
        self.original=rights.check(self.accounts,self.ctx,999)
        self.opening=cohort.check(self.accounts,self.ctx,False)

    def merged(self):
        accounts=dict(self.accounts)
        for key,row in self.state.items():
            need(key in accounts and set(row)<={'stateDiff','balance','nonce'},'Unexpected account delta')
            account=accounts[key]=dict(accounts[key])
            account['storage']=dict(account.get('storage',{}),**row.get('stateDiff',{}))
            if 'balance' in row:
                account['balance']=row['balance']
        return accounts

    def toggle(self,indices,blocked):
        reader=self.roy if blocked else 0
        for i in indices:
            key='currency_'+str(i-1)
            self.advance(('fault ' if blocked else 'restore ')+str(i),self.tx(self.gov,key,'failFor(address)',reader))
            need(self.one(key,'failingReader()')==reader,'Reader toggle')
        need(self.one('currency_17','balanceOf(address)',self.roy)==cohort.RECEIPT,'Direct balance')

    def blocked(self,tx):
        failure=self.trace(tx,False)
        diff=self.trace(tx,True)
        need(failure.get('error') and set(diff['pre'])<={tx['from']} and
             set(diff['post'])<={tx['from']} and set(diff['post'].get(tx['from'],{}))<={'nonce'},
             'Expected rollback')
        return failure.get('output','0x')[:10]

    def advance(self,tag,tx,returns=False):
        trace=super().advance(tag,tx,returns)
        if tag=='activate':
            event=digest(b'RoyaltyAssetDeferred(uint256,address)')
            self.deferred=[tuple(map(number,t[1:])) for sender,t,_ in ledger(trace)
                           if sender==self.a[ROY] and t and t[0]==event]
        return trace

    def measure(self,label,tx,limits,expected=None):
        cap,percent=limits
        tx=dict(tx,gas=hex(cap))
        est=number(self.request('eth_estimateGas',tx))
        padded=(est*(100+percent)+99)//100
        print(label,est,padded,flush=True)
        need(21000<=est<=padded<=cap,'Padded budget')
        tx['gas']=hex(padded)
        if expected is None:
            trace=self.advance(label,tx)
        else:
            before=fingerprint(self.state)
            out=self.request('eth_call',tx)
            trace=self.trace(tx,False)
            need(words(out)==[expected] and out==trace.get('output') and not trace.get('error'),'Claim return')
            diff=self.trace(tx,True)
            self.state=project(self.node,self.state,diff)
            self.actions.append(dict(step=label,request_sha256=fingerprint(tx),before=before,
                                     after=fingerprint(self.state),effects_sha256=fingerprint(diff)))
        used=number(trace['gasUsed'])
        need(0<used<=padded and self.node.head()==self.anchor,'Gas or anchor')
        return dict(estimate=est,padded=padded,trace_gas=used,margin=cap-padded,cap=cap,padding_percent=percent)

    def claim(self,token,amount,liability,label):
        owner=self.one('nft','ownerOf(uint256)',token)
        def balance(who):
            return self.one('currency_17','balanceOf(address)',who)
        before=balance(owner)
        need(self.one(ROY,'claimable(uint256,address)',token,self.asset)==amount and
             self.one(ROY,'liabilities(address)',self.asset)==balance(self.roy)==liability,'Pre-payment')
        result=self.measure(label,self.tx(addr(owner),ROY,'claim(uint256,address)',token,self.asset),CLAIM,amount)
        need(self.one(ROY,'claimable(uint256,address)',token,self.asset)==0 and
             balance(owner)==before+amount and balance(self.roy)==liability-amount==
             self.one(ROY,'liabilities(address)',self.asset)==self.one(ROY,'accounted(address)',self.asset)
             and not self.one(ROY,'pending(address)',self.asset),'Post-payment')
        return dict(result,paid=amount,liability_remaining=liability-amount)

    def branch(self,indices):
        self.state={}
        self.actions=[]
        self.toggle(indices,True)
        incoming=self.blocked(self.tx(self.owner,ROY,'pending(address)',self.asset))
        # The same source-bound LP/control fingerprints as the healthy predecessor
        # must still match with deferred royalty enrollment.
        activated=self.evaluate(False)
        need(activated['excess_floor_error']=='0x7dd37f70' and
             self.deferred==[(self.id,number(self.a['currency_'+str(i-1)])) for i in indices],
             'Fault cohort or minimum')
        slots=self.merged()[self.a[ROY]]['storage']
        for i in range(65):
            token=0 if i==0 else number(self.a['currency_'+str(i-1)])
            held=cohort.RECEIPT if i in indices else 0
            need(rights._get(slots,17,token)==held and rights._get(slots,23,token)==cohort.RECEIPT-held and
                 rights._get(slots,24,token)==0 and rights._get(slots,16,token)&65535==(999 if held else 1000),
                 'Deferred ledger')
        need(not self.one(ROY,'eligibleFor(uint256,address)',self.id,self.asset) and
             self.one(ROY,'eligibleFor(uint256,address)',self.id,0)==1 and
             self.one(ROY,'claimable(uint256,address)',self.ids[998],0)==2,'Isolation')
        bulk=self.tx(self.owner,ROY,'syncAll()')
        failed_sync=self.blocked(dict(bulk,gas=hex(SYNC[0])))
        failed_claim=self.blocked(self.tx(self.gov,ROY,'claim(uint256,address)',self.ids[998],self.asset))
        need(self.one('nft','ownerOf(uint256)',self.ids[998])==number(self.gov),'Claim authority')
        self.toggle(indices,False)
        need(self.one(ROY,'claimable(uint256,address)',self.id,self.asset)==0 and
             self.one(ROY,'claimable(uint256,address)',self.ids[998],self.asset)==2,'Recovery preview')
        sync=self.measure('sync all',bulk,SYNC)
        accounts=self.merged()
        holders=rights.check(accounts,self.ctx,1000)
        restored=cohort.check(accounts,self.ctx,True)
        need(holders['incumbent_sha256']==self.original['incumbent_sha256'] and
             restored['allocation_sha256']==self.opening['allocation_sha256'] and
             self.one(ROY,'eligibleFor(uint256,address)',self.id,self.asset)==1 and
             self.one(ROY,'claimable(uint256,address)',self.id,self.asset)==0,'Old cohort')
        payment=self.claim(self.ids[998],2,cohort.RECEIPT,'opening claim')
        # One complete new turn rewards the late entrant exactly once.
        weight=self.one(ROY,'totalWeight()')
        need(weight==1500 and self.one(ROY,'weightOf(uint256)',self.id)==1,'Weight')
        self.advance('later receipt',self.tx(self.gov,'currency_17','mint(address,uint256)',self.roy,weight))
        need(self.one(ROY,'pending(address)',self.asset)==weight and
             self.one(ROY,'claimable(uint256,address)',self.id,self.asset)==1,'New receipt')
        single=self.measure('sync token',self.tx(self.owner,ROY,'sync(address)',self.asset),SYNC,weight)
        late=self.claim(self.id,1,cohort.RECEIPT-2+weight,'new claim')
        return dict(failures=len(indices),fault_indices=indices,activate=activated,holders=holders,restored=restored,
                    refusals=dict(pending=incoming,sync_all=failed_sync,opening_claim=failed_claim),
                    sync_all=sync,old_claim=payment,sync_one=single,new_claim=late,
                    actions=len(self.actions),actions_sha256=fingerprint(self.actions))


def run(args):
    for module,pin in ((base,COLD),(rights,RIGHTS),(cohort,COHORT)):
        read(Path(module.__file__),pin)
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
        seed=json.loads(private)
        case=Ledger(local,roles,seed,prior['observed'],addr(number(trader)))
        case.initialize(seed)
        cases=[case.branch([INDEX]),case.branch(list(range(1,65)))]
        need(local.head()==case.anchor and not local.reconstruct,'Chain state')
    need(local.child.poll() is not None,'Unclosed node')
    base.record(args.output/'result.json',dict(cases=cases,calls=local.calls,opening=case.opening,
           graph=base.GRAPH,seed=base.SEED,roles=base.ROLES,vault=base.BOUND_VAULT,anvil=base.ANVIL,
           prior=base.OBSERVATIONS,script=sha(Path(__file__).read_bytes()),cold=COLD,cohort=COHORT,rights=RIGHTS,
           timestamp=lab.FINAL_TIME,anchor=case.anchor['hash'],runtime_map=case.runtime_sha256,
           activation_cap=base.CAP,activation_padding_percent=20,submitted_transactions=0,deployment=False,
           sealing=False,production_approved=False,scope='Two independent cold local overrides. Synthetic '
           'ledger-only faults. Opening rights from complete storage before payouts. Two direct owner token '
           'claims per case. No live token, wrapper, provider or fee qualification.'))


if __name__=='__main__':
    parser=argparse.ArgumentParser(allow_abbrev=False)
    for param in ('anvil','fixture','roles','observations','output'):
        parser.add_argument('--'+param,type=Path,required=True)
    run(parser.parse_args())
