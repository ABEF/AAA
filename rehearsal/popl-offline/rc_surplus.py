"""Direct ETH/ZZZ prefunds through two-leg fee settlement and complete RC1 holder return.

Synthetic Anvil state projections only. No signing, sending, deployments or resets.
The original clean run supplies expected books, not transaction outcomes.
"""
import argparse
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import rc_stress
from rc_cold_adjust import rights, compound, base, ledger, number, read, sha, record, fingerprint, need, words
from rc_cold_compound import KEEPER, BUYER, UNIT, CAP, EXPIRY, addr, digest, lab

BASELINE = 'f36c2589da850aa7a90242941fc648126e35ee2dca0fa582d20ccea814ff7749'
MODEL = 'a15a854e01dc5f235ff34aa1d32e92c8998b93bccb59cfea1212a520e3c54dfa'
ACCOUNTS = ('vault', 'fees', 'rewards', 'buyback', 'migration', 'liquidity',
            'position_manager', 'lp_position_executor', 'balancing_router', 'lp_v4_executor', 'compounder')
ALLOCATED = digest(b'PrincipalAllocated(uint256,uint256,uint256,uint256)')
PAID = digest(b'PrincipalPaid(uint256,address,address,uint256,uint256)')
CLOSED = digest(b'BucketClosed(uint256,uint256,uint256,uint256)')


class Surplus(compound.Review):
    def cash(self, address):
        return [self.native(address), self.zzz(address)]

    def fund(self):
        need(len({self.a[k] for k in ACCOUNTS}) == len(ACCOUNTS), 'Account overlap')
        self.prefunds = {}
        for i,k in enumerate(ACCOUNTS, 1):
            target = self.a[k]
            old = self.cash(target)
            eth, zzz = UNIT//10 + i, 100*UNIT + i
            # Forced native arrival, with no recipient call. ZZZ uses the actual
            # fixture transfer. Neither changes the project's deposit records.
            self.state.setdefault(target, {})['balance'] = hex(old[0]+eth)
            self.advance('direct '+k, self.tx(self.trader, 'zzz', 'transfer(address,uint256)',
                                               number(target), zzz), True)
            need(self.cash(target) == [old[0]+eth, old[1]+zzz], 'Direct funding delta')
            self.prefunds[k] = [eth, zzz]

    def backing(self, idle, assets, outstanding):
        expected = dict(vault=idle, rewards=[a['debt'] for a in assets],
                        fees=[a['burn']+a['dust']+a['reserve'] for a in assets],
                        migration=outstanding)
        for k in ACCOUNTS:
            actual = self.cash(self.a[k])
            need(actual == rc_stress.total([expected.get(k, [0,0]), self.prefunds[k]]),
                 'Unexplained movement at '+k)

    def book(self):
        # Compare absolute balances with BOTH the known, unrelated prefund
        # and the independently expected on-chain obligations, per contract.
        group = self.group()
        need(group[:2] == self.initial[:2] and group[4:] == self.initial[4:] and
             self.one('liquidity','secondaryId(uint256)',self.main) == self.residual,
             'Unexpected bucket change')
        self.count(999)
        assets = []
        individual = self.view('rewards','allocationTree(uint256)',self.bucket)
        collective = self.view('rewards','allocationTree(uint256)',0)
        need(individual[0] == self.supply and collective[0] == 999, 'Membership')
        for i,token in enumerate((0,self.zzz_token),1):
            entry = dict(lp=individual[i], shared=collective[i],
                         direct=self.one('rewards','directLiabilities(address)',token),
                         debt=self.one('rewards','liabilities(address)',token),
                         reserve=self.one('fees','compoundBalance(uint256,address)',self.bucket,token),
                         burn=self.one('fees','buybackBalance(address)',token),
                         dust=self.one('fees','dust(uint256,address)',self.bucket,token),
                         claim=self.view('rewards','claimableComponents(uint256,address)',self.item,token))
            need(entry['debt'] == entry['lp']+entry['shared']+entry['direct'] and
                 entry['reserve']+entry['burn']+entry['dust'] == self.one('fees','accounted(address)',token),
                 'Ledger total')
            assets.append(entry)
        self.backing(group[2:4],assets,[0,0])
        return dict(assets=assets, idle=group[2:4], main=self.leg(self.main),
                    residual=self.leg(self.residual),clock=self.clock(),spot=self.spot())

    def holdings(self):
        merged = dict(self.accounts)
        for who, change in self.state.items():
            if 'stateDiff' in change:
                record_ = self.accounts[who]
                merged[who] = dict(record_,storage=dict(record_.get('storage',{}),**change['stateDiff']))
        return rights.check(merged,self.context,999)

    def operation(self, name, request, paid=None):
        request = dict(request,gas=hex(CAP))
        if paid is None:
            return self.advance(name,request)
        # Distribution can succeed with zero movement at low gas. Check the
        # exact paid count and every event at the reviewed allowance.
        before = fingerprint(self.state)
        out = self.request('eth_call',request)
        need(words(out) == [paid], 'Incomplete batch')
        trace = self.trace(request,False)
        need(not trace.get('error') and trace.get('output') == out, 'Payout trace')
        diff = self.trace(request,True)
        self.state = base.project(self.node,self.state,diff)
        need(self.node.head() == self.anchor, 'Anchor')
        self.actions.append(dict(step=name,request_sha256=fingerprint(request),before=before,
                                 after=fingerprint(self.state),effects_sha256=fingerprint(diff)))
        return trace

    def close(self, before):
        # Independent tick math for each leg, plus only legitimate idle and
        # compound capital. The last raw-unit dust goes to the individual tree.
        legs = [rc_stress.principal(before[key],before['spot']) for key in ('main','residual')]
        need(rc_stress.total(legs) == self.view('liquidity','portfolioAmounts(uint256)',self.main),
             'Position amounts')
        fees = rc_stress.total([before[k]['pending'] for k in ('main','residual')])
        assets, release = [], []
        for prior,gross in zip(before['assets'],fees,strict=True):
            packets, dust = divmod(prior['dust']+gross,20)
            release.append(prior['reserve']+packets)
            assets.append(dict(lp=prior['lp']+16*packets+dust,shared=prior['shared']+2*packets,
                               debt=prior['debt']+18*packets+dust,direct=prior['direct'],
                               burn=prior['burn']+packets,reserve=0,dust=0))
        principal = rc_stress.total([*legs,before['idle'],release])
        need(min(principal)>0 and all(before[k]['pending'][1]>0 for k in ('main','residual')), 'Live legs')
        self.operation('pause',self.tx(self.gov,'access','setPaused(bool)',1))
        self.operation('begin',self.tx(self.gov,'migration','beginCollectiveExit(bytes32)',
                                      int(fingerprint(before),16)))
        def close_tx(pair):
            return self.tx(self.gov,'migration','closeBucket(uint256,uint256,uint256,uint256)',
                           self.bucket,*pair,EXPIRY)
        for i in range(2):
            pair = principal.copy()
            pair[i] += 1
            tx = dict(close_tx(pair),gas=hex(CAP))
            error, delta = self.trace(tx,False),self.trace(tx,True)
            need(error.get('error') and error.get('output') == digest(b'Slippage()')[:10] and
                 set(delta['pre']) <= {self.gov} and set(delta['post']) <= {self.gov} and
                 set(delta['post'].get(self.gov,{})) <= {'nonce'}, 'Excess minimum')
        closed = self.operation('close',close_tx(principal))
        need([(number(t[1]),words(raw)) for who,t,raw in ledger(closed)
              if who==self.a['migration'] and t[0]==CLOSED] == [(self.bucket,[self.supply,*principal])],
             'Wrong closing amount')
        need([words(raw) for who,t,raw in ledger(closed)
              if who==self.a['vault'] and t[0]==compound.FEES]==[fees],'Exit harvest')
        need(self.group()[1:4] == [0,0,0] and self.one('liquidity','activeSecondaryCount()')==0 and
             self.one('migration','exitPhase()')==2,'Exit incomplete')
        for i,token in enumerate((0,self.zzz_token)):
            final = assets[i]
            need(self.one('fees','accounted(address)',token) ==
                 self.one('fees','buybackBalance(address)',token) == final['burn'] and
                 self.one('rewards','liabilities(address)',token)==final['debt'] and
                 self.view('rewards','allocationTree(uint256)',self.bucket)[i+1]==final['lp'] and
                 self.view('rewards','allocationTree(uint256)',0)[i+1]==final['shared'], 'Closing allocation')
        self.backing([0,0],assets,principal)
        return dict(legs=legs,final_fees=fees,compound=release,idle=before['idle'],
                    principal=principal,assets=assets,minimum_refusals=2)

    def distribute(self, closing):
        principal, assets = closing['principal'], closing['assets']
        ids = self.context['ids']
        amounts, previous = {}, [0,0]
        cumulative = 0
        for offset in range(0,len(ids),32):
            batch = ids[offset:offset+32]
            trace = self.operation('allocate '+str(offset),self.tx(
                self.gov,'migration','allocatePrincipal(uint256)',32))
            expected = []
            for item in batch:
                share = rights._get(self.accounts[self.a['vault']]['storage'],4,item)
                if not share:
                    need(item==self.id, 'Unexpected inactive NFT')
                    continue
                cumulative += share
                current = [v*cumulative//self.supply for v in principal]
                pair = [v-p for v,p in zip(current,previous,strict=True)]
                previous = current
                expected.append((item,self.bucket,pair))
                amounts[item] = pair
            need([(number(t[1]),number(t[2]),words(raw)) for who,t,raw in ledger(trace)
                  if who==self.a['migration'] and t[0]==ALLOCATED] == expected, 'Ordinal allocations')
        need(cumulative==self.supply and previous==principal and len(amounts)==999 and
             self.one('migration','exitPhase()')==3 and self.holdings()==self.terms,
             'Rights after closing')
        # A transfer after allocation changes the beneficiary, never the units.
        self.operation('transfer after allocation',self.tx(self.gov,'nft',
                       'transferFrom(address,address,uint256)',number(self.gov),number(BUYER),self.item))
        need(self.one('nft','ownerOf(uint256)',self.item)==number(BUYER),'Transfer')
        sent = [0,0]
        totals = {a:[0,0] for a in (self.gov,BUYER,self.owner)}
        balances = {a:self.cash(a) for a in totals}
        need(len(totals)==3, 'Receiver overlap')
        gas = []
        for offset in range(0,len(ids),32):
            batch = ids[offset:offset+32]
            expected = []
            for token in batch:
                if token in amounts:
                    owner = BUYER if token==self.item else self.gov
                    pair = amounts[token]
                    totals[owner] = rc_stress.total([totals[owner],pair])
                    sent = rc_stress.total([sent,pair])
                    expected.append((token,number(owner),number(owner),pair))
            tx = self.tx(self.gov,'migration','distributePrincipal(uint256[])',32,len(batch),*batch)
            trace = self.operation('pay '+str(offset),tx,len(expected))
            gas.append(number(trace['gasUsed']))
            need([(*map(number,t[1:]),words(raw)) for who,t,raw in ledger(trace)
                  if who==self.a['migration'] and t[0]==PAID]==expected, 'Owner payment')
            due = [p-v for p,v in zip(principal,sent,strict=True)]
            need([self.one('migration',k+'()') for k in ('remainingETH','remainingZZZ')]==due and
                 self.cash(self.a['migration'])==rc_stress.total([due,self.prefunds['migration']]),
                 'Payment reserve')
        self.operation('paid replay',tx,0)
        need(sent==principal and totals[self.owner]==[0,0] and totals[BUYER]==amounts[self.item] and
             all(self.cash(a)==rc_stress.total([balances[a],paid]) for a,paid in totals.items()),
             'Holder balances')
        self.backing([0,0],assets,[0,0])
        self.count(999)
        return dict(allocation_batches=32,distribution_batches=len(gas),pairs=len(amounts),
                    amounts_sha256=fingerprint(amounts),sent=sent,transferred=totals[BUYER],
                    dormant=totals[self.owner],paid_again=0,maximum_trace_gas=max(gas))

    def exercise(self, seed, baseline):
        self.accounts = seed['alloc']
        ids = [rights._key(4663,number(self.a['vault']),n) for n in range(1,1001)]
        self.context = dict(contracts=self.a,ids=ids,extra=dict(entrant=self.owner))
        self.terms = self.holdings()
        self.item = ids[0]
        self.supply = int(self.terms['shares'])
        need(self.one('nft','ownerOf(uint256)',self.item)==number(self.gov),'Fixture incumbent')
        self.state[KEEPER] = {'balance':hex(UNIT)}
        self.advance('authorize',self.tx(self.gov,'access','setKeeper(address,bool)',number(KEEPER),1))
        self.fund()
        price = self.spot()
        high = price*1022//1000
        actor = number(self.a['external_actor'])
        def trade(up):
            funds = min(self.zzz(self.trader),10_000_000*UNIT) if up else 8000*UNIT
            if up:
                self.advance('approve trader',self.tx(self.trader,'zzz','approve(address,uint256)',actor,funds),True)
            self.advance('move',self.tx(self.trader,'external_actor','moveTo(uint160,uint256)',
                         high if up else price,funds,value=0 if up else funds))
        trade(True)
        harvest = self.call_cold('harvest with surplus',self.tx(KEEPER,'vault',
                                 'collectFees(uint256,uint256)',self.bucket,EXPIRY))
        trade(False)
        floor = baseline['exact_added_L']
        request = self.tx(KEEPER,'compounder','compound(uint256,uint128,uint256)',self.bucket,floor,EXPIRY)
        growth = self.call_cold('compound with surplus',request,floor)
        trade(True)
        final = self.book()
        for result,name in ((harvest,'opening'),(growth,'compound')):
            need(all(result[k]==baseline[name][k] for k in ('before','values','after')), 'Clean control mismatch')
        need(final==baseline['post_compound']['before'] and self.holdings()==self.terms,'Pre-close control')
        closing = self.close(final)
        payouts = self.distribute(closing)
        return dict(prefunds=self.prefunds, opening=harvest, compound=growth, before_close=final,
                    closing=closing, payouts=payouts, cohort=self.terms)


def run(args):
    baseline = json.loads(read(args.baseline,BASELINE))
    read(HERE/'rc_cold_compound.py',baseline['script'])
    read(HERE/'rc_cold_entry.py',baseline['helper'])
    read(HERE/'rc_stress.py',MODEL)
    raw = read(args.fixture/'private-genesis.json',base.SEED)
    roles = json.loads(read(args.roles,base.ROLES))[0]
    marks = json.loads(read(args.observations,base.OBSERVATIONS))
    need(marks['state']==baseline['seed']==base.SEED and marks['roles']==baseline['roles']==base.ROLES
         and marks['actor_fixture']==base.WALLET,'Predecessor')
    trader, = re.findall(r'vm.prank\(address\(uint160\((0x[0-9a-fA-F]+)\)\)\);\s+actor.moveTo',
                         read(args.fixture/'test/Maximum.t.sol',base.WALLET).decode('ascii'))
    args.output.mkdir(mode=0o700,exist_ok=False)
    snap = args.output/'private-genesis.json'
    with snap.open('xb') as f:
        f.write(raw)
    node = base.ColdNode(args.anvil,snap,args.output/'node',lab.FINAL_TIME-1)
    with node:
        test = Surplus(node,roles,json.loads(raw),marks['observed'],addr(number(trader)))
        need(test.runtime_sha256==baseline['runtime_map'] and test.anchor['hash']==baseline['anchor'],
             'Unexpected runtime or anchor')
        result = test.exercise(json.loads(raw),baseline)
        need(node.head()==test.anchor and not node.reconstruct,'Head changed')
    need(node.child.poll() is not None, 'Unclosed node')
    record(args.output/'result.json',dict(**result,script=sha(Path(__file__).read_bytes()),
           baseline=BASELINE,model=MODEL,actions=test.actions,graph=base.GRAPH,runtime_map=test.runtime_sha256,
           anvil=base.ANVIL,seed=base.SEED,calls=node.calls,submitted_transactions=0,deployment=False,
           sealing=False,production_approved=False,scope='Synthetic forced ETH balances and simulated ZZZ transfers. '
           'One block and bucket, 999 active, 1 dormant. Direct transfers only. No live token, platform, '
           'provider, fees or time-series evidence. Distribution traces use the 24M allowance, not estimates.'))


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    for param in ('anvil','fixture','roles','observations','baseline','output'):
        cli.add_argument('--'+param,type=Path,required=True)
    run(cli.parse_args())
