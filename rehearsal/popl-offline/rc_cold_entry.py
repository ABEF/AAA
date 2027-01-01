"""Cold RC1 Entry estimates from a pinned, synthetic two-position predecessor.

One new Anvil child, no signed transaction, no submissions, no contract
creation. One empty local block establishes the fixture timestamp. Every
subsequent change exists only as a request-scoped state override.
"""
import argparse
from pathlib import Path
import json
import re
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE), str(HERE.parent/'v12-guard-graph')]
import population as lab
from fixture import number, need, record, checked, ANVIL, CAP, keccak256
from maintenance import data, project
from measure import ledger, digest
from rc_handoff import GRAPH, ROLES, read, sha
from rc_native import SEED, WALLET

OBSERVATIONS = '7c54306113c063756529c24a7db312deb7bce9354a1449e5f6a85f50bceb6537'
BOUND_VAULT = 'fe3eea8c4aa2245e732498d248d6eee7fa1325a965096a8b89d384cc17157596'
REVIEWED = 'executeReviewed((uint256,bytes32,address,uint256,uint128,uint256,bool),uint16,bytes32)'
STEP = 240
UNIT = 10**18


def fingerprint(obj):
    return sha(json.dumps(obj, sort_keys=True, separators=(',',':')).encode('ascii'))


def addr(n):
    need(0<n<2**160, 'Invalid address')
    return f'0x{n:040x}'


def words(body):
    need(body.startswith('0x') and len(body)%64==2, 'Non-word data')
    return [int(body[i:i+64],16) for i in range(2,len(body),64)]


class ColdNode(lab.Lab):
    # The inherited laboratory launcher verifies the child executable and PID.
    def call(self, method, *params):
        need(method in ('eth_getBlockByNumber','eth_chainId','eth_getCode','eth_getBalance',
                        'eth_call','eth_estimateGas','debug_traceCall') or
             (self.reconstruct and (method,params) in (
                 ('evm_setNextBlockTimestamp',(lab.FINAL_TIME,)),('evm_mine',()))), 'Method')
        return super().call(method,*params)


class Case:
    def __init__(self,node,roles,seed,marks,trader):
        self.node,self.a,self.marks,self.trader=node,roles,marks,trader
        self.state={}
        self.actions=[]
        node.call('evm_setNextBlockTimestamp',lab.FINAL_TIME)
        node.call('evm_mine')
        node.reconstruct=False
        self.anchor=node.head()
        need(number(self.anchor['number'])==1 and not self.anchor['transactions'] and
             number(self.anchor['timestamp'])==lab.FINAL_TIME and
             number(self.anchor['gasLimit'])==CAP==32_000_000,'Anchor')
        graph=json.loads(read(ROOT/'release/vault-rc1/graph.json',GRAPH))['instances']
        need(len(graph)==len({roles[k] for k in graph})==39,'Expected distinct graph')
        pins={}
        for k in sorted([*graph,'pool_manager','position_manager','state_view','zzz','permit2']):
            code=node.call('eth_getCode',roles[k],'latest')
            need(code!='0x' and code==seed['alloc'][roles[k]]['code'],'Runtime mismatch '+k)
            pins[k]=sha(bytes.fromhex(code[2:]))
        self.runtime_sha256=fingerprint(pins)
        need(pins['vault']==BOUND_VAULT,'Other Vault')
        self.gov=addr(self.one('access','governance()'))
        self.bucket=self.one('vault','bucketAt(uint256)',0)
        self.initial=self.group()
        self.pool,self.main=self.initial[:2]
        self.residual=self.one('liquidity','secondaryId(uint256)',self.main)
        self.id=self.one('nft','tokenAtOrdinal(uint256)',1000)
        self.owner=addr(self.one('nft','ownerOf(uint256)',self.id))
        self.zzz_token=number(self.a['zzz'])
        self.entry=number(self.a['activation_entry'])
        need(self.pool==self.one('pools','contributionPool()') and self.main and self.residual and
             self.main!=self.residual and self.one('nft','mintedCount()')==1000 and
             self.one('access','isSealed()')==1 and not self.one('access','paused()'),'Setup')
        self.count(999)
        for token,key in [(0,'eth'),(self.zzz_token,'zzz')]:
            need(self.view('oracle','priceBounds(address)',token)[:2]==[marks[key]]*2 and
                 self.one('oracle','tokenDecimals(address)',token)==18,'Price scale')

    def request(self,method,tx):
        return self.node.call(method,tx,'latest',self.state)

    def view(self,key,sig,*values):
        return words(self.request('eth_call',dict(to=self.a[key],data=data(sig,*values),gas=hex(2_000_000))))

    def one(self,*args):
        result,=self.view(*args)
        return result

    def group(self):
        return self.view('vault','group(uint256)',self.bucket)

    def count(self,total):
        need(self.one('royalty_rewards','activationCount()')==total==
             self.one('membership','totalEligible()'),'Membership')

    def spot(self):
        return self.view('state_view','getSlot0(bytes32)',self.pool)[0]

    def native(self,address):
        if 'balance' in self.state.get(address,{}):
            return number(self.state[address]['balance'])
        return number(self.node.call('eth_getBalance',address,'latest'))

    def zzz(self,address):
        return self.one('zzz','balanceOf(address)',number(address))

    def allowance(self):
        return self.one('zzz','allowance(address,address)',number(self.owner),self.entry)

    def tx(self,sender,target,sig,*values,value=0):
        return {'from':sender,'to':self.a[target],'data':data(sig,*values),
                'gas':hex(CAP),'value':hex(value)}

    def trace(self,tx,diff):
        tracer,options=('prestateTracer',{'diffMode':True}) if diff else ('callTracer',{'withLog':True})
        return self.node.call('debug_traceCall',tx,'latest',dict(
            tracer=tracer,tracerConfig=options,stateOverrides=self.state,timeout='45s'))

    def advance(self,tag,tx,returns=False):
        before=fingerprint(self.state)
        out='0x'+format(1,'064x') if returns else '0x'
        result=self.request('eth_call',tx)
        if tx['to']==self.a['external_actor']:
            # The trader fixture's ABI returns data ignored by the Solidity
            # previous caller. Check against trace and resulting spot instead.
            need(0<len(words(result))<=4, 'Trade return shape')
            out=result
        need(result==out,tag+' receipt')
        trace=self.trace(tx,False)
        need(not trace.get('error') and trace.get('output','0x')==out,tag+' trace')
        diff=self.trace(tx,True)
        self.state=project(self.node,self.state,diff)
        need(self.node.head()==self.anchor, 'Anchor moved')
        self.actions.append(dict(step=tag,request_sha256=fingerprint(tx),before=before,
                                 after=fingerprint(self.state),effects_sha256=fingerprint(diff)))
        return trace

    def snapshot(self,expected):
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
        need(result==expected,'Inventory mismatch '+','.join(k for k in result if result[k]!=expected[k]))
        return result

    def receipts(self,trace,row):
        topics={
            digest(b'FeesCollected(uint256,uint256,uint256)'):('vault','fees'),
            digest(b'SharesAdded(uint256,uint256,uint256,uint256)'):('vault','issued'),
            digest(b'ContributionVerified(uint256,uint256,uint256,uint256,uint256,uint256,uint160,bytes32)'):
                ('contribution_pricing','verified')}
        seen=[]
        for sender,t,data_ in ledger(trace):
            if not t or t[0] not in topics:
                continue
            role,event=topics[t[0]]
            need(sender==self.a[role],'Unexpected emitter')
            if event=='fees':
                key='prior' if not seen else 'balancing'
                need(list(map(number,t[1:]))==[self.bucket] and
                     words(data_)==[row[key+'0'],row[key+'1']],'Fees')
            elif event=='issued':
                need(list(map(number,t[1:]))==[self.id,self.bucket] and
                     words(data_)==[row['minted'],row['net']],'Issuance')
            else:
                values=words(data_)
                need(list(map(number,t[1:]))==[self.id,self.bucket] and len(values)==6 and
                     values[-1] and values[:5]==[row[k] for k in ('gross','upper','deployed','verified','mark')],
                     'Verification')
            seen.append(event)
        need(seen==['fees','fees','verified','issued'],'Contribution log order')

    def prepare_growth(self):
        new=addr(0xd0110)
        need(self.node.call('eth_getCode',new,'latest')=='0x' and not self.native(new),'New account')
        self.advance('transfer',self.tx(self.owner,'nft','transferFrom(address,address,uint256)',
                                         number(self.owner),number(new),self.id))
        self.owner=new
        value=(15*UNIT**2+self.marks['zzz']-1)//self.marks['zzz']
        self.advance('fund ZZZ',self.tx(self.gov,'zzz','transfer(address,uint256)',number(new),value),True)
        need(self.zzz(new)==value and not self.allowance(),'Recipient funded')
        # Native funds only for the synthetic account that was empty before the transfer.
        self.state.setdefault(new,{})['balance']=hex(UNIT)

    def evaluate(self,grow):
        label='grow' if grow else 'activate'
        def extract(prefix):
            return {k[len(prefix):]:v for k,v in self.marks.items() if k.startswith(prefix)}
        key='plain '+label+' '
        row=extract(key)
        amount=row['input']
        target=self.spot()-self.spot()//100000
        self.advance(label+' external trade',self.tx(self.trader,'external_actor',
                     'moveTo(uint160,uint256)',target,8000*UNIT,value=8000*UNIT))
        need(self.spot()==target,'Move missed')
        if grow:
            self.advance('exact approval',self.tx(self.owner,'zzz','approve(address,uint256)',
                                                    self.entry,amount),True)
            need(self.allowance()==amount,'Approval')
        old=self.snapshot(extract(key+'before '))
        goal=extract(key+'after ')
        payment=(self.native(self.owner),self.zzz(self.owner),self.allowance())
        need(payment[2]>0 and payment[0]>=(0 if grow else amount),'Owner funding')
        credit=self.one('vault','contributionUSD(uint256)',self.id)
        floor=goal['main L']-old['main L']
        need(1<floor<2**128-1,'Exact LP floor')
        policy=self.one('protocol_policy','entryFingerprint()')
        def envelope(minimum):
            return self.tx(self.owner,'activation_entry',REVIEWED,self.id,self.pool,
                           self.zzz_token if grow else 0,amount,minimum,lab.FINAL_TIME+STEP,
                           int(grow),300,policy,value=0 if grow else amount)
        tx=envelope(floor)
        est=number(self.request('eth_estimateGas',tx))
        padded=(est*120+99)//100
        print(label,est,padded,flush=True)
        need(21000<=est<=padded<=CAP,'32M with 20 percent padding')
        strict=envelope(floor+1)
        rejection=self.trace(strict,False)
        revert=self.trace(strict,True)
        need(rejection.get('error') and set(revert['post'])<={self.owner} and
             set(revert['pre'])<={self.owner} and
             set(revert['post'].get(self.owner,{}))<={'nonce'},'Floor rollback')
        tx['gas']=hex(padded)
        trace=self.advance(label,tx)
        self.receipts(trace,row)
        new=self.snapshot(goal)
        self.count(1000)
        need(self.one('royalty_rewards','activationOrdinal(uint256)',self.id)==1000 and
             self.one('nft','ownerOf(uint256)',self.id)==number(self.owner),'Identity')
        need(new['supply']-old['supply']==new['shares']-old['shares']==row['minted'] and
             self.one('vault','contributionUSD(uint256)',self.id)-credit==row['credit'],'Credited')
        need(self.native(self.owner)==payment[0]-(0 if grow else amount) and
             self.zzz(self.owner)==payment[1]-(amount if grow else 0) and
             self.allowance()==(0 if grow else payment[2]),'Net payment')
        need(self.native(self.a['vault'])==new['idle0'] and self.zzz(self.a['vault'])==new['idle1'],
             'Idle balances')
        return dict(estimate=est,padded=padded,margin=CAP-padded,trace_gas=number(trace['gasUsed']),
                    exact_L=floor,excess_floor_error=rejection.get('output','0x')[:10],
                    observed_sha256=fingerprint(row),net_usd18=row['net'],shares=row['minted'])

def run(args):
    seed=json.loads(read(args.fixture/'private-genesis.json',SEED))
    roles=json.loads(read(args.roles,ROLES))[0]
    prior=json.loads(read(args.observations,OBSERVATIONS))
    need(prior['state']==SEED and prior['roles']==ROLES and prior['actor_fixture']==WALLET,'Prior')
    trader,=re.findall(r'vm.prank\(address\(uint160\((0x[0-9a-fA-F]+)\)\)\);\s+actor.moveTo',
                       read(args.fixture/'test/Maximum.t.sol',WALLET).decode('ascii'))
    args.output.mkdir(exist_ok=False)
    snapshot=args.output/'private-genesis.json'
    with snapshot.open('xb') as f:
        f.write(read(args.fixture/'private-genesis.json',SEED))
    local=ColdNode(args.anvil,snapshot,args.output/'node',lab.FINAL_TIME-1)
    with local:
        case=Case(local,roles,seed,prior['observed'],addr(number(trader)))
        activate=case.evaluate(False)
        case.prepare_growth()
        grow=case.evaluate(True)
        need(local.head()==case.anchor and not local.reconstruct,'Chain state')
    need(local.child.poll() is not None,'Unclosed node')
    record(args.output/'result.json',dict(activate=activate,grow=grow,calls=local.calls,
           graph=GRAPH,seed=SEED,roles=ROLES,vault=BOUND_VAULT,anvil=ANVIL,
           prior=OBSERVATIONS,script=sha(Path(__file__).read_bytes()),actions=case.actions,
           timestamp=lab.FINAL_TIME,anchor=case.anchor['hash'],runtime_map=case.runtime_sha256,
           budget=CAP,padding_percent=20,submitted_transactions=0,deployment=False,sealing=False,
           production_approved=False,scope='Cold local Anvil estimates, synthetic market and two LP legs. '
           'Read-only deltas for trades, approval, transfer and ZZZ funding. New holder given one test ETH '
           'for gas via request override. Exact LP minima from the prior independent share fixture. '
           'No live market, provider, wallet wrapper or fee qualification.'))

if __name__=='__main__':
    parser=argparse.ArgumentParser(allow_abbrev=False)
    for param in ('anvil','fixture','roles','observations','output'):
        parser.add_argument('--'+param,type=Path,required=True)
    run(parser.parse_args())
