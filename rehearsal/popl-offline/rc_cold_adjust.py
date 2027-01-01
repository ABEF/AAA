"""Cold RC1 guarded geometry changes, isolated synthetic Anvil and read overrides.

Only empty local blocks are mined. No transaction, deployment or key. Use the
old in-process position sizes as independent checks, never as gas estimates.
"""
import argparse
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import rc_cold_entry as base
import rc_cold_compound as compound
import rights
from rc_cold_entry import addr, digest, fingerprint, lab, ledger, need, number, read, record, sha, words
from fixture import RPCError

COLD = '02464560289ee9ed2ef112a6e992c64cc147ae64d8ed98086c4c5a5f9712095e'
COMPOUND = '16fc5f77b9e663fd5b39540f00339d2e2706a01e648c85945f2d5fca8d3475a3'
RIGHTS = '2cf424627638f3740915f5a42e2a30d7f6966317d36e3783e85e9efc364b90f1'
PRIOR = '958c15d684d16dd79ecba5ba7117e1faced52a13228b78dd7975859add71f9fa'
CAP = 24_000_000
KEEPER = compound.KEEPER
POLICY = 'portfolio_policy'
REPLACED = digest(b'Rebalanced(uint256,uint256,uint256,uint160)')


class Timed(base.ColdNode):
    def tick(self,elapsed):
        prev = self.head()
        stamp = number(prev['timestamp'])+elapsed
        need(elapsed in (87,43_199,1,173) and not self.reconstruct,'Unexpected interval')
        self.reconstruct = True
        try:
            super(base.ColdNode,self).call('evm_setNextBlockTimestamp',stamp)
            super(base.ColdNode,self).call('evm_mine')
        finally:
            self.reconstruct = False
        head = self.head()
        need(head['parentHash']==prev['hash'] and not head['transactions'] and
             number(head['timestamp'])==stamp,'Expected new empty block')
        return head


class Review(base.Case):
    def holders(self):
        accounts = dict(self.accounts)
        for key,row in self.state.items():
            need(set(row) <= {'stateDiff','balance','nonce'},'Unexpected state change')
            if key not in accounts:
                need(key == KEEPER and 'stateDiff' not in row,'Unexpected account')
                continue
            account = accounts[key] = dict(accounts[key])
            account['storage'] = dict(account.get('storage',{}),**row.get('stateDiff',{}))
            if 'balance' in row:
                account['balance'] = row['balance']
        return rights.check(accounts,self.ctx,999)

    def now(self):
        return number(self.anchor['timestamp'])

    def wait(self,seconds):
        self.anchor = self.node.tick(seconds)
        self.headers.append([self.now(),self.anchor['hash']])

    def refresh(self):
        p = self.spot()
        q96 = 2**96
        for symbol,price in (('eth',2_000*10**18),('zzz',2_000*10**18*q96//p*q96//p)):
            for suffix in ('_feed_a','_feed_b'):
                name = symbol+suffix
                self.advance('update '+name,self.tx(self.gov,name,'set(int256,uint256,uint256)',
                                                   price,self.now(),self.now()))
            token = self.zzz_token if symbol=='zzz' else 0
            need(self.view('oracle','priceBounds(address)',token)[:2]==[price,price],'Price refresh')

    def check_mode(self,enabled,pending):
        rev = self.one(POLICY,'geometryRevision(bytes32)',self.pool)
        main = self.group()[1]
        need(self.one(POLICY,'enabled(bytes32)',self.pool)==int(enabled) and
             self.one(POLICY,'configurationPending(uint256)',self.bucket)==int(pending) and
             self.one(POLICY,'appliedRevision(uint256)',main)==rev-int(pending),'Policy state')
        return rev

    def execute(self,tag,tx):
        tx = dict(tx,gas=hex(CAP))
        est = number(self.request('eth_estimateGas',tx))
        padded = (est*125+99)//100
        print(tag,est,padded,flush=True)
        need(21_000 <= est <= padded <= CAP,'24M with full 25 percent')
        tr = self.advance(tag,dict(tx,gas=hex(padded)))
        used = number(tr['gasUsed'])
        need(0 < used <= padded,'Invalid gas trace')
        return tr,dict(estimate=est,padded=padded,margin=CAP-padded,trace_gas=used)

    def configure(self,on):
        rev = self.check_mode(not on,False)
        before = self.book()
        tag = 'enable' if on else 'disable'
        fields = [self.pool,int(on),rev]
        review = number(digest(b''.join(word.to_bytes(32,'big') for word in fields)))
        tx = self.tx(self.gov,POLICY,'setMode(bytes32,bool,bytes32)',self.pool,int(on),review)
        _,gas = self.execute(tag,tx)
        need(self.check_mode(on,True)==rev+1 and before==self.book(),'Setter moved LP')
        return gas

    def ready(self):
        return self.one('strategy','rebalanceReady(uint256)',self.bucket)

    def rebalance(self,minimum,caller=KEEPER):
        return dict(self.tx(caller,'vault','rebalance(uint256,uint128,uint256)',
                            self.bucket,minimum,self.now()+150),gas=hex(CAP))

    def reject(self,tag,tx,error):
        sender = tx['from']
        trace,delta = self.trace(tx,False),self.trace(tx,True)
        selector = digest(error)[:10]
        pre = delta['pre'].get(sender,{})
        need(trace.get('error') and trace.get('output')==selector and
             set(delta['pre']) <= {sender} and set(pre) <= {'balance','nonce'} and
             ('balance' not in pre or number(pre['balance'])==self.native(sender)) and
             set(delta['post']) <= {sender} and set(delta['post'].get(sender,{})) <= {'nonce'},
             'Expected rollback '+tag)
        self.refusals[tag] = selector

    def book(self):
        group = self.group()
        main = group[1]
        residual = self.one('liquidity','secondaryId(uint256)',main)
        need(group[0]==self.pool and group[4]==self.initial[4] and group[7]==self.initial[7] and
             self.one('liquidity','activeSecondaryCount()')==int(bool(residual)),'LP group')
        positions = [main]+([residual] if residual else [])
        legs = [compound.Review.leg(self,n) for n in positions]
        direct = self.view('rewards','allocationTree(uint256)',self.bucket)
        shared = self.view('rewards','allocationTree(uint256)',0)
        need(direct[0]==self.one('vault','bucketTotalShares(uint256)',self.bucket)==
             int(self.original['shares']) and shared[0]==999,'Shares')
        assets = []
        for i,(coin,funds) in enumerate(((0,self.native),(self.zzz_token,self.zzz))):
            debt = self.one('rewards','liabilities(address)',coin)
            personal = self.one('rewards','directLiabilities(address)',coin)
            reserve = self.one('fees','compoundBalance(uint256,address)',self.bucket,coin)
            burn = self.one('fees','buybackBalance(address)',coin)
            dust = self.one('fees','dust(uint256,address)',self.bucket,coin)
            need(debt==funds(self.a['rewards'])==personal+direct[i+1]+shared[i+1] and
                 reserve+burn+dust==funds(self.a['fees'])==self.one('fees','accounted(address)',coin) and
                 dust<20 and funds(self.a['vault'])==group[i+2] and
                 funds(self.a['liquidity'])==0,'Asset backing')
            assets.append(dict(debt=debt,personal=personal,lp=direct[i+1],shared=shared[i+1],
                               reserve=reserve,dust=dust,burn=burn))
        return dict(positions=positions,legs=legs,assets=assets,spot=self.spot(),
                    idle=group[2:4],center=group[5],updated=group[6])

    def replace(self,on,target,residual=0):
        before = self.book()
        tag = 'restore' if on else 'merge'
        need(self.ready()==1 and self.check_mode(on,True)==(3 if on else 2),'Eligibility')
        self.reject(tag+' excessive floor',self.rebalance(target+1),b'Slippage()')
        trace,gas = self.execute(tag,self.rebalance(target))
        after = self.book()
        need(after['updated']==self.now() and self.check_mode(on,False)==(3 if on else 2) and
             not self.ready() and self.holders()==self.original,'Replacement rights')
        need(set(before['positions']).isdisjoint(after['positions']) and
             [q['size'] for q in after['legs']]==[target]+([residual] if on else []) and
             all(q['pending']==[0,0] for q in after['legs']),'Unexpected legs')
        for old in before['positions']:
            try:
                self.one('position_manager','ownerOf(uint256)',old)
            except RPCError:
                failure = self.trace(self.tx(KEEPER,'position_manager','ownerOf(uint256)',old),False)
                need(failure.get('error') and 'revert' in failure['error'].lower(),'Ownership proof')
            else:
                raise ValueError('Retired position still owned')
        need(self.one('liquidity','secondaryId(uint256)',before['positions'][0])==0,'Stale secondary')
        harvested = [sum(q['pending'][i] for q in before['legs']) for i in range(2)]
        events = []
        for source,topics,raw in ledger(trace):
            if source==self.a['vault']:
                need(len(topics)==2 and number(topics[1])==self.bucket,'Unexpected bucket')
                events.append((topics[0],words(raw)))
        need(events == [(compound.FEES,harvested),(REPLACED,[before['positions'][0],
                after['positions'][0],after['center']])],'Replacement events')
        for i,(old,new) in enumerate(zip(before['assets'],after['assets'],strict=True)):
            quanta,dust = divmod(old['dust']+harvested[i],20)
            need(new['dust']==dust and new['burn']==old['burn']+quanta and
                 new['reserve']==0 and new['lp']==old['lp']+16*quanta and
                 new['shared']==old['shared']+2*quanta and new['personal']==old['personal'],
                 'Fee allocation')
        return dict(gas,before=before,after=after,fees=harvested,rights=self.original['rights_sha256'])

    def run(self,seed,marks):
        self.accounts = seed['alloc']
        self.ctx = dict(contracts=self.a,ids=[rights._key(4663,number(self.a['vault']),n)
                        for n in range(1,1001)],extra=dict(entrant=self.owner))
        self.original = self.holders()
        self.headers = [[self.now(),self.anchor['hash']]]
        self.refusals = {}
        interval = self.view('pools','accounting(bytes32)',self.pool)[11]
        need(interval==43_200==int(marks['interval']) and self.now()>=self.initial[6]+interval,
             'Initial cooldown')
        need(not self.one('access','keeperAuthorized(address)',number(KEEPER)) and
             self.node.call('eth_getCode',KEEPER,'latest')=='0x' and not self.native(KEEPER),
             'Keeper fixture')
        self.state[KEEPER] = dict(balance=hex(10**18))
        self.advance('authorize fixture keeper',self.tx(self.gov,'access','setKeeper(address,bool)',
                                                      number(KEEPER),1))
        disable = self.configure(False)
        self.wait(87)
        self.refresh()
        self.reject('outside caller',self.rebalance(1,addr(0xa555)),b'Unauthorized()')
        self.reject('zero floor',self.rebalance(0),b'InvalidState()')
        merge = self.replace(False,int(marks['merged main L']))
        enable = self.configure(True)
        self.wait(interval-1)
        self.refresh()
        need(not self.ready(),'Cooldown shortened')
        self.reject('early',self.rebalance(1),b'InvalidState()')
        self.wait(1)
        need(self.ready()==1,'Due mode request blocked')
        actor = number(self.a['external_actor'])
        amount = 10_000_000*10**18
        target = self.spot()*1022//1000
        self.advance('trader approval',self.tx(self.trader,'zzz','approve(address,uint256)',actor,amount),True)
        self.advance('trade',self.tx(self.trader,'external_actor','moveTo(uint160,uint256)',target,amount))
        need(self.spot()==target,'Trade target')
        self.wait(173)
        self.refresh()
        restore = self.replace(True,int(marks['new pair main L']),int(marks['residual L']))
        self.reject('duplicate',self.rebalance(1),b'InvalidState()')
        return dict(disable=disable,merge=merge,enable=enable,restore=restore,interval=interval,
                    holders=self.original,headers=self.headers,refusals=self.refusals)


def run(args):
    for module,pin in ((base,COLD),(rights,RIGHTS),(compound,COMPOUND)):
        read(Path(module.__file__),pin)
    seed = json.loads(read(args.fixture/'private-genesis.json',base.SEED))
    roles = json.loads(read(args.roles,base.ROLES))[0]
    prior = json.loads(read(args.prior,PRIOR))
    observed = json.loads(read(args.observations,base.OBSERVATIONS))
    need(prior['roles']==base.ROLES and prior['state']==base.SEED and
         prior['trader_fixture']==base.WALLET,'Prior source')
    trader, = re.findall(r'vm.prank\(address\(uint160\((0x[0-9a-fA-F]+)\)\)\);\s+actor.moveTo',
                         read(args.fixture/'test/Maximum.t.sol',base.WALLET).decode('ascii'))
    args.output.mkdir(exist_ok=False)
    snapshot = args.output/'private-genesis.json'
    with snapshot.open('xb') as f:
        f.write(read(args.fixture/'private-genesis.json',base.SEED))
    local = Timed(args.anvil,snapshot,args.output/'node',lab.FINAL_TIME-1)
    with local:
        case = Review(local,roles,seed,observed['observed'],addr(number(trader)))
        results = case.run(seed,prior['observed'])
        need(local.head()==case.anchor and not local.reconstruct,'Chain state')
    need(local.child.poll() is not None,'Unclosed node')
    record(args.output/'result.json',dict(observed=results,calls=local.calls,graph=base.GRAPH,
           seed=base.SEED,roles=base.ROLES,vault=base.BOUND_VAULT,anvil=base.ANVIL,
           prior=PRIOR,cold=COLD,compound=COMPOUND,rights=RIGHTS,marks=base.OBSERVATIONS,
           script=sha(Path(__file__).read_bytes()),actions=case.actions,runtime_map=case.runtime_sha256,
           budget=CAP,padding_percent=25,submitted_transactions=0,deployment=False,sealing=False,
           production_approved=False,scope='Cold synthetic geometry request, direct governance and keeper. '
           'Read overrides, simulated feeds, empty blocks and fixed waits. No scheduler, live custody, '
           'market, provider, wallet wrapper or fee qualification.'))


if __name__=='__main__':
    parser = argparse.ArgumentParser(allow_abbrev=False)
    for param in ('anvil','fixture','roles','observations','prior','output'):
        parser.add_argument('--'+param,type=Path,required=True)
    run(parser.parse_args())
