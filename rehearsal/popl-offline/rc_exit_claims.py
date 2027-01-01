"""Cold RC1 mixed claims by the owner after a paid group on the terminal Ready branch.

The predecessor, router and all 39 instances come from the pinned local corpus.
Only eth_call, estimates and traces with projected deltas on an owned child.
No calls to a signer, no sends and no modifications of the running lab.
"""
import argparse
import hashlib
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from rc_cold_payout import Review, PRIOR, PAID, SKIPPED, address, hash_rows, need, number, record, screen, sha
from rc_cold_entry import ColdNode, ROOT, BOUND_VAULT, GRAPH, ROLES, ANVIL

ROUTER = 'claimBatch((uint256,address,bool)[])'
BATCH = 'BatchClaimed(address,uint256)'
CLAIM = 'Claimed(uint256,address,address,uint256)'
R = 'royalty_rewards'
LP = 'rewards'
BUDGET = 12_000_000


def ledger(entry):
    return R if entry[2] else LP


def totals(entries, amounts, keys):
    return {key:sum(value for row,value in zip(entries,amounts,strict=True)
                    if (ledger(row),row[1])==key) for key in keys}


class Paid(Review):
    def setup(self,obj):
        graph = screen.load(ROOT/'release/vault-rc1/graph.json',GRAPH)['instances']
        need(len(graph)==len(set(self.a[k] for k in graph))==39, 'Graph')
        runtime = {}
        for role in sorted([*graph,'pool_manager','position_manager','state_view','zzz','permit2']):
            code = self.node.call('eth_getCode',self.a[role],'latest')
            need(code!='0x' and obj['alloc'][self.a[role]]['code']==code, 'Runtime')
            runtime[role] = hashlib.sha256(bytes.fromhex(code[2:])).hexdigest()
        need(runtime['vault']==BOUND_VAULT and self.one('nft','claimRouter()')==number(self.a['claim_router'])
             and self.one('claim_router','MAX_CLAIMS()')==32 and self.a['royalties']==self.a[R] and
             self.one('access','lpExitStarted()')==1 and self.one(R,'royaltiesOpen()')==1,'Bindings')
        self.costs,self.rejections = [],[]
        self.token = self.one(R,'assets(uint256)',1)
        self.affected = self.one(R,'assets(uint256)',18)
        need(self.affected==number(self.a['currency_17']) and self.token!=self.affected,'Currencies')
        self.assets = (*self.legs,self.token,self.affected)
        self.keys = ((LP,0),(LP,self.legs[1]),(R,0),(R,self.token),(R,self.affected))
        self.select = self.ids[:8]
        self.owner,self.buyer = self.initial[0],self.initial[8]
        self.plan = [(i,asset,royalty) for i in self.select for asset,royalty in
                     ((0,0),(self.legs[1],0),(0,1),(self.affected if i==self.select[-1] else self.token,1))]
        self.amounts = self.preview(self.plan)
        need(len(self.amounts)==32 and min(self.amounts)>0,'All entries must be funded')
        self.opening_book = self.book()
        self.bucket = self.one('vault','bucketAt(uint256)',0)
        self.fixed = self.invariants()
        self.results['runtime_map'] = hash_rows(runtime)
        self.results['opening_amounts_sha256'] = hash_rows(self.amounts)
        self.results['totals'] = list(totals(self.plan,self.amounts,self.keys).values())

    def cash(self,who,asset):
        if asset and asset==getattr(self,'affected',None):
            # The ledger is the faulted reader, so use a separate fixed
            # external account to prove the underlying balance throughout.
            request = self.tx(self.gov,'currency_17','balanceOf(address)',number(self.a.get(who,who)))
            return number(self.call('eth_call',request))
        return super().cash(who,asset)

    def book(self):
        result = {}
        for role,asset in self.keys:
            debt = self.one(role,'liabilities(address)',asset)
            booked = debt+self.one(role,'orphaned(address)',asset)
            if role==R:
                booked += self.one(role,'openingPool(address)',asset)
                need(booked==self.one(role,'accounted(address)',asset),'Royalty backing categories')
            need(self.cash(role,asset)==booked,'Payout backing')
            result[role,asset] = booked
        return result

    def invariants(self):
        need(self.one('migration','exitPhase()')==3 and self.one('access','paused()')==1,'Ready')
        return hash_rows([[self.one('vault','sharesOf(uint256)',i),self.one(R,'weightOf(uint256)',i)]
                          for i in self.ids[:9]]+
                         [[self.cash('fees',a),self.one('fees','buybackBalance(address)',a),
                           self.one('fees','compoundBalance(uint256,address)',self.bucket,a),
                           self.one('fees','dust(uint256,address)',self.bucket,a)] for a in self.legs]+
                         [[self.one(LP,'claimable(uint256,address)',i,a) for a in self.legs]+
                          [self.one(R,'claimable(uint256,address)',i,a) for a in (0,self.token)]
                          for i in self.ids[8:10]])

    def preview(self,entries):
        result = []
        for i,asset,royalty in entries:
            if royalty:
                value = self.one(R,'claimable(uint256,address)',i,asset)
            else:
                value = sum(self.get(LP,'claimableComponents(uint256,address)',i,asset))
                need(value==self.one(LP,'claimable(uint256,address)',i,asset),'LP components')
            result.append(value)
        return result

    def transfer(self,i,old,new):
        tx = self.tx(old,'nft','transferFrom(address,address,uint256)',number(old),number(new),i)
        reply,_ = self.step('transfer',tx)
        need(not reply and self.one('nft','ownerOf(uint256)',i)==number(new),'Owner')

    def group(self):
        ids = self.ids[:9]
        start = [[self.cash(owner,a) for a in self.legs] for owner in self.initial[:9]]
        order = self.tx(self.gov,'migration','distributePrincipal(uint256[])',32,len(ids),*ids)
        value,trace = self.step('principal',order,distribution=True)
        paid = self.events(trace,'migration',PAID)
        need(value==[len(ids)] and not self.events(trace,'migration',SKIPPED) and
             paid==[[i,number(w),number(w),*self.pairs[i]] for i,w in zip(ids,self.initial[:9],strict=True)],
             'Settled group')
        self.remaining = self.opening[:]
        for j,i in enumerate(ids):
            for k,asset in enumerate(self.legs):
                units = self.pairs[i][k]
                self.remaining[k] -= units
                need(self.cash(self.initial[j],asset)==start[j][k]+units,'Principal recipient')
        need(min(self.remaining)>0 and self.book()==self.opening_book,'Separate principal')
        self.results['principal'] = dict(count=len(ids),paid_sha256=hash_rows(paid),
            remaining=self.remaining,opening=self.opening)
        self.verify_principal()
        for i,holder in zip(ids[1:8],self.initial[1:8],strict=True):
            self.transfer(i,holder,self.owner)
        need(self.preview(self.plan)==self.amounts and self.book()==self.opening_book,'Rights after transfer')
        self.verify_principal()

    def verify_principal(self):
        self.backing(self.remaining)
        for index,i in enumerate(self.ids[:10]):
            need(self.get('migration','principalOf(uint256)',i)==[*self.pairs[i],1,int(index<9)],
                 'Principal status')
        need(self.invariants()==self.fixed, 'Shares, weights, reserves or unselected rights')

    def request(self,owner,entries):
        return self.tx(owner,'claim_router',ROUTER,32,len(entries),*(x for row in entries for x in row),
                       gas=BUDGET)

    def pay(self,tag,owner,entries,expected):
        need(self.preview(entries)==expected and min(expected)>0,'Live funded selection')
        before = self.book()
        start = [self.cash(owner,a) for a in self.assets]
        tx = self.request(owner,entries)
        out,trace = self.step(tag,tx,claim=True)
        need(out==[32,len(entries),*expected] and
             self.events(trace,'claim_router',BATCH)==[[number(owner),len(entries)]],'Batch result')
        for role in (LP,R):
            need(self.events(trace,role,CLAIM)==[[i,a,number(owner),v] for (i,a,r),v in
                 zip(entries,expected,strict=True) if ledger((i,a,r))==role],'Ledger payment events')
        changes = totals(entries,expected,self.keys)
        need(self.book()=={k:v-changes[k] for k,v in before.items()},'Ledger movements')
        for asset,old in zip(self.assets,start,strict=True):
            increase = sum(v for (_,a),v in changes.items() if a==asset)
            need(self.cash(owner,asset)==old+increase and self.cash('claim_router',asset)==0,'Recipient delta')
        need(not any(self.preview(entries)), 'Claims still payable')
        self.verify_principal()
        print(tag,self.costs[-1]['estimate'],self.costs[-1]['padded'],flush=True)

    def end(self):
        deltas = totals(self.plan,self.amounts,self.keys)
        need(self.book()=={k:v-deltas[k] for k,v in self.opening_book.items()}
             and not any(self.preview(self.plan)),'End reconciliation')
        return hash_rows(list(self.book().values()))

    def fault(self,blocked):
        arg = number(self.a[R]) if blocked else 0
        self.step('fault' if blocked else 'restore',self.tx(self.gov,'currency_17','failFor(address)',arg))
        need(self.one('currency_17','failingReader()')==arg,'Reader fault fixture')

    def branches(self):
        base = self.state
        full = self.request(self.owner,self.plan)
        self.reject('over 32',self.request(self.owner,self.plan+[(self.select[0],self.affected,1)]),'InvalidBatch')
        self.reject('duplicate',self.request(self.owner,self.plan[:-1]+self.plan[:1]),'DuplicateClaim')
        self.pay('combined-32',self.owner,self.plan,self.amounts)
        reference = self.end()
        self.state = base
        self.transfer(self.select[-1],self.owner,self.buyer)
        self.reject('owner changed',full,'Unauthorized')
        self.pay('retained-28',self.owner,self.plan[:-4],self.amounts[:-4])
        self.pay('buyer-4',self.buyer,self.plan[-4:],self.amounts[-4:])
        need(self.end()==reference,'Different balances on transfer')
        self.state = base
        self.fault(True)
        trace = self.trace(full)
        diff = self.trace(full,True)
        need(trace.get('error') and set(diff['pre'])<={self.owner} and set(diff['post'])<={self.owner}
             and set(diff['post'].get(self.owner,{}))<={'nonce'}, 'Fault mutated balances')
        self.results['fault_return'] = trace.get('output','0x')[:10]
        need(self.book()==self.opening_book and self.preview(self.plan[:-1])==self.amounts[:-1],'Fault rollback')
        self.pay('omitted-31',self.owner,self.plan[:-1],self.amounts[:-1])
        self.fault(False)
        self.pay('recovered-1',self.owner,self.plan[-1:],self.amounts[-1:])
        need(self.end()==reference,'Different balances after recovery')
        self.results['final_book_sha256'] = reference


def run(args):
    prior = screen.load(args.fixture.parent/'result.json',PRIOR)
    seed = args.fixture/'private-genesis.json'
    obj = screen.load(seed,prior['observed']['candidate']['seed'])
    roles = screen.load(args.roles,ROLES)[0]
    need(prior['graph']==GRAPH and prior['roles']==ROLES and prior['rc1_bound_vault']==BOUND_VAULT and
         sha(args.anvil)==ANVIL and sha(HERE/'rc_receivers.py')==prior['source'],'Predecessor')
    args.output.mkdir(exist_ok=False)
    with ColdNode(args.anvil,seed,args.output/'node',number(obj['timestamp'])) as node:
        node.reconstruct = False
        s = Paid(node,roles,prior)
        s.setup(obj)
        s.group()
        s.branches()
        need(node.head()==s.head and not node.reconstruct,'Anchor changed')
    need(node.child.poll() is not None, 'Unclosed node')
    record(args.output/'result.json',dict(script=sha(Path(__file__)),prior=PRIOR,state=sha(seed),roles=ROLES,
        graph=GRAPH,vault=BOUND_VAULT,anvil=ANVIL,anchor=s.head['hash'],results=s.results,
        costs=s.costs,rejections=s.rejections,calls=node.calls,
        submitted_transactions=0,deployment=False,sealing=False,production_approved=False,
        keys=['LP ETH','LP ZZZ','Royalty ETH','Royalty ERC20 index 1','Royalty ERC20 index 18'],
        claim_cap=BUDGET,padding_percent=20,
        scope='Synthetic Ready branch. First 9 governance payouts, 8 transferred or retained NFTs, '
              '32 entries in three independent settlement branches. Other principal still pending. '
              'No wallet wrapper, live token, real fees or provider qualification.'))


if __name__=='__main__':
    parser = argparse.ArgumentParser(allow_abbrev=False)
    for param in ('anvil','fixture','roles','output'):
        parser.add_argument('--'+param,type=Path,required=True)
    run(parser.parse_args())
