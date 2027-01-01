"""RC1 mixed claims on a synthetic owner that can catch router failure.

New private Anvil process with a pinned synthetic predecessor. Only one
empty local block, read-only state projections, no signing or submission.
"""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import rc_cold_ledger as cold
from rc_cold_ledger import (addr, base, cohort, digest, fingerprint, lab, ledger,
                            need, number, project, read, rights, sha, words, ROY)
from fixture import RPCError

LEDGER = '831551aae50455dcd348502f0483f55e1e0f4cd1f4fe203f55b0d43cced8792e'
SOLC = '537fd8d8d4a0433a971bf456fc06f7b021cdcee27b252f74da49e0d8559aeb67'
OWNER = addr(980039)
WALLET = """// SPDX-License-Identifier: MIT
pragma solidity 0.8.26;
contract SyntheticOwner {
    uint256 public attempts;
    function run(bool keepNonce, bytes calldata batch) external returns (bool) {
        require(msg.sender==address(uint160(DRIVER)));
        attempts++;
        (bool success,) = address(uint160(ROUTER)).call(batch);
        if (!keepNonce) require(success);
        return success;
    }
    receive() external payable {
        require(msg.value>0);
    }
}
"""


def compile_owner(solc, driver, router):
    read(solc, SOLC)
    source = WALLET.replace('DRIVER', str(number(driver))).replace('ROUTER', str(number(router)))
    request = dict(language='Solidity', sources={'Test.sol':dict(content=source)},
                   settings=dict(optimizer=dict(enabled=True, runs=200), evmVersion='cancun',
                                 outputSelection={'*':{'*':['evm.deployedBytecode.object']}}))
    code = subprocess.run([str(solc), '--standard-json'], input=json.dumps(request).encode('ascii'),
                          capture_output=True, check=True, timeout=30)
    need(not code.stderr and len(code.stdout) <= 32768, 'Fixture compiler')
    compiled = json.loads(code.stdout)
    need(not compiled.get('errors'), 'Wallet compilation')
    return '0x'+compiled['contracts']['Test.sol']['SyntheticOwner']['evm']['deployedBytecode']['object']


def key(i):
    return 'currency_'+str(i-1)


class Mixed(cold.Ledger):
    def prepare(self, solc):
        # Reconstruct the active predecessor once. No prior test matrix.
        mark = self.marks
        target = self.spot()-self.spot()//100000
        self.advance('trade before final activation', self.tx(self.trader, 'external_actor',
                     'moveTo(uint160,uint256)', target, 8000*base.UNIT, value=8000*base.UNIT))
        expected = mark['plain activate after main L']-mark['plain activate before main L']
        activation = self.tx(self.owner, 'activation_entry', base.REVIEWED, self.id, self.pool, 0,
            mark['plain activate input'], expected, lab.FINAL_TIME+base.STEP, 0, 300,
            self.one('protocol_policy','entryFingerprint()'), value=mark['plain activate input'])
        self.advance('activate', activation)
        self.count(1000)
        need(not self.deferred and self.one('royalty_rewards','activationOrdinal(uint256)',self.id) == 1000,
             'Enrollment')
        merged = self.merged()
        self.rights = rights.check(merged, self.ctx, 1000)
        self.royalty = cohort.check(merged, self.ctx, True)
        self.router = addr(self.one('nft', 'claimRouter()'))
        need(OWNER not in self.accounts and OWNER not in self.state and
             self.node.call('eth_getCode', OWNER, 'latest') == '0x', 'Fresh synthetic address')
        self.a['lab_wallet'] = OWNER
        self.state[OWNER] = {'code':compile_owner(solc, self.gov, self.router)}
        self.assets = {0:0, -1:self.zzz_token}
        for index in range(1,9):
            self.assets[index] = self.one(ROY, 'assets(uint256)', index)
            need(self.assets[index] == number(self.a[key(index)]), 'Registry order')
        # Spread the selected LP paths across the whole allocation tree.
        self.chosen = [self.ids[(i*337) % 999] for i in range(39)]
        need(len(set(self.chosen)) == 39, 'Distinct selection')
        for token in self.chosen:
            self.advance('NFT to synthetic wallet', self.tx(self.gov, 'nft',
                'transferFrom(address,address,uint256)', number(self.gov), number(OWNER), token))
        need(all(self.one('nft','ownerOf(uint256)',i) == number(OWNER) for i in self.chosen), 'Ownership')
        self.pre = self.principal()
        self.results = []
        self.pending = []
        self.paid = Counter()
        self.start = self.balances()
        self.impaired = False
        self.debts = self.backing()

    def principal(self):
        parts = [self.group(), self.one('vault','bucketTotalShares(uint256)',self.bucket),
                 self.one('liquidity','secondaryId(uint256)', self.main)]
        need(parts[-1] == self.residual, 'Changed residual')
        for leg in (self.main, self.residual):
            need(self.one('position_manager','ownerOf(uint256)',leg)==number(self.a['vault']), 'Custody')
            parts.append(self.one('position_manager','getPositionLiquidity(uint256)',leg))
        for value in (0, self.zzz_token):
            parts.extend([self.one('fees','compoundBalance(uint256,address)',self.bucket,value),
                          self.one('fees','buybackBalance(address)',value),
                          self.one('fees','dust(uint256,address)',self.bucket,value)])
        self.count(1000)
        return fingerprint(parts)

    def balance(self, index, whom):
        if index == 0:
            return self.native(whom)
        if index == -1:
            return self.zzz(whom)
        out, = words(self.request('eth_call',self.tx(self.gov, key(index),'balanceOf(address)',number(whom))))
        return out

    def balances(self):
        return {i:self.balance(i, OWNER) for i in self.assets}

    def backing(self):
        debts = {}
        for role, indices in (('rewards',(-1,0)),(ROY,range(9))):
            for i in indices:
                asset = self.assets[i]
                debt = self.one(role, 'liabilities(address)',asset)
                need(self.balance(i, self.a[role]) == debt, 'Ledger not backed')
                if role == ROY:
                    need(self.one(ROY,'accounted(address)',asset)==debt and
                         (self.impaired and i == 8 or self.one(ROY,'pending(address)',asset)==0), 'Unrecognized royalty receipt')
                debts[role,i] = debt
        return debts

    def expected(self, row):
        token, role, i = row
        due = self.one(role,'claimable(uint256,address)',token,self.assets[i])
        if role == 'rewards':
            values = self.view(role,'claimableComponents(uint256,address)',token,self.assets[i])
            need(len(values) == 2 and sum(values) == due, 'LP components')
        return due

    def envelope(self, selection, catch=False):
        args = [v for token, role, i in selection for v in (token,self.assets[i],int(role==ROY))]
        batch = base.data('claimBatch((uint256,address,bool)[])',32,len(selection),*args)[2:]
        tx = self.tx(self.gov,'lab_wallet','run(bool,bytes)',int(catch),64,len(batch)//2)
        return dict(tx, data=tx['data']+batch+'0'*((-len(batch))%64), gas=hex(cold.CLAIM[0]))

    def effects(self, tx, trace, label):
        before = fingerprint(self.state)
        returned = self.request('eth_call', tx)
        need(not trace.get('error') and returned == trace['output'], 'Outer result')
        diff = self.trace(tx,True)
        self.state = project(self.node,self.state,diff)
        need(self.node.head() == self.anchor, 'Anchor moved')
        self.actions.append(dict(step=label,request_sha256=fingerprint(tx),before=before,
                                 after=fingerprint(self.state),effects_sha256=fingerprint(diff)))
        return diff

    def isolate(self, selection):
        # Reader rejection is deliberately last, after LP and royalty transfers.
        final = selection[-1][2]
        self.advance('impair reader',self.tx(self.gov,key(final),'failFor(address)',self.roy))
        nonce = self.one('lab_wallet','attempts()')
        strict = self.envelope(selection)
        self.blocked(strict)
        caught = self.envelope(selection, True)
        trace = self.trace(caught,False)
        inner, = trace['calls']
        payouts = [c for c in inner['calls'] if c['to'].lower() in (self.a['rewards'],self.a[ROY])]
        need(inner['to'].lower() == self.router and inner.get('error') and
             len(payouts)==len(selection) and all(not c.get('error') and words(c['output'])[0] > 0
             for c in payouts[:-1]) and payouts[-1].get('error') and
             any(c.get('error') and c['to'].lower()==self.a[key(final)]
             and c['input']==base.data('balanceOf(address)',self.roy) for c in payouts[-1]['calls']),
             'Did not reach intended token reader')
        diff = self.effects(caught,trace,'outer success with unpaid claims')
        need(words(trace['output'])==[0] and set(diff['pre']) <= {self.gov,OWNER} and
             set(diff['post']) <= {self.gov,OWNER} and set(diff['post'].get(self.gov,{})) <= {'nonce'}
             and set(diff['post'][OWNER]) == {'storage'} and
             self.one('lab_wallet','attempts()')==nonce+1, 'Caught failure changed other state')
        need(self.start == self.balances(), 'Partial transfer')
        return dict(rolled_back=len(payouts)-1, final_currency=final, outer_success=True,
                    wallet_counter_delta=1, paid=0, failed_trace_sha256=fingerprint(trace))

    def pay(self, selection):
        need(0<len(selection)<=32 and len(set(selection))==len(selection), 'Invalid selection')
        amounts = [self.expected(row) for row in selection]
        need(all(amounts), 'Unfunded selection')
        tx = self.envelope(selection)
        cap, pad = cold.CLAIM
        try:
            estimate = number(self.request('eth_estimateGas',tx))
        except RPCError:
            trace = self.trace(tx,False)
            need(trace.get('error') and 1<len(selection), 'Unknown estimate refusal')
            self.blocked(tx)
            self.pending.append(dict(size=len(selection),status='estimate refused and call reverted at cap',
                                 request=fingerprint(tx),trace_gas=number(trace['gasUsed'])))
        else:
            padded=(estimate*(100+pad)+99)//100
            need(21000<=estimate<=cap,'Invalid estimate')
            if padded <= cap:
                return self.pay_exact(selection,amounts,tx,estimate,padded)
            need(1<len(selection), 'Single claim over budget')
            self.pending.append(dict(size=len(selection),status='padded over cap',estimate=estimate,padded=padded))
        half = len(selection)//2
        self.pay(selection[:half])
        self.pay(selection[half:])

    def pay_exact(self, selection, amounts, tx, estimate, padded):
        tx = dict(tx,gas=hex(padded))
        trace = self.trace(tx,False)
        inner, = trace['calls']
        need(not inner.get('error') and words(trace['output'])==[1] and inner['to'].lower()==self.router and
             words(inner['output'])==[32,len(amounts),*amounts], 'Nested result')
        actual = ledger(trace)
        claimed = digest(b'Claimed(uint256,address,address,uint256)')
        complete = digest(b'BatchClaimed(address,uint256)')
        logs = [(a,number(t[1]),number(t[2]),number(t[3]),number(d))
                for a,t,d in actual if t and t[0]==claimed]
        wanted = [(self.a[r],token,self.assets[i],number(OWNER),v)
                  for (token,r,i),v in zip(selection,amounts,strict=True)]
        need(logs==wanted and [(a,number(t[1]),number(d)) for a,t,d in actual if t and t[0]==complete]
             == [(self.router,number(OWNER),len(selection))], 'Ledger and router events')
        self.effects(tx,trace,'wallet claim')
        for (token,r,i),units in zip(selection,amounts,strict=True):
            self.paid[r,i] += units
        remaining = self.backing()
        need(all(remaining[k]+self.paid[k] == orig for k,orig in self.debts.items()), 'Liability mismatch')
        need(all(self.balance(i,OWNER)-orig==self.paid[ROY,i]+self.paid['rewards',i]
                 for i,orig in self.start.items()), 'Receipt mismatch')
        need(not any(self.expected(row) for row in selection), 'Unpaid entry')
        need(0<number(trace['gasUsed'])<=padded, 'Trace bounds')
        self.results.append(dict(entries=len(selection),lp=sum(r=='rewards' for _,r,_ in selection),
                            request=fingerprint(tx),gas_estimate=estimate,padded=padded,
                            trace_gas=number(trace['gasUsed']),ordered_payouts_sha256=fingerprint(wanted)))

    def exercise(self):
        x,y = self.chosen[:31], self.chosen[31:]
        mixed = [(id_,role,index) for j,id_ in enumerate(y,1)
                 for role,index in (('rewards',0),(ROY,0),('rewards',-1),(ROY,j))]
        dense = [(id_,'rewards',0) for id_ in x]+[(x[0],ROY,0)]
        need(len(mixed)==len(dense)==32, 'Selections')
        fault = self.isolate(mixed)
        self.impaired = True
        self.pay(mixed[:-1])
        self.advance('repair reader',self.tx(self.gov,key(8),'failFor(address)',0))
        self.impaired = False
        self.pay(mixed[-1:])
        self.pay(dense)
        need(not any(self.expected(row) for row in mixed+dense) and self.pre==self.principal() and
             all(self.one('nft','ownerOf(uint256)',i) == number(OWNER) for i in self.chosen)
             and self.one('lab_wallet','attempts()') == 1+len(self.results), 'Final rights')
        lines = [dict(ledger=role,index=i,opening=start,paid=self.paid[role,i],outstanding=start-self.paid[role,i])
                 for (role,i),start in self.debts.items()]
        return dict(fault=fault, paid_batches=self.results, splits=self.pending, ledgers=lines,
                    positions=2, protected_sha256=self.pre, wallet_runtime_sha256=sha(bytes.fromhex(
                    self.state[OWNER]['code'][2:])), actions_sha256=fingerprint(self.actions))


def run(args):
    for module,pin in ((cold,LEDGER),(base,cold.COLD),(rights,cold.RIGHTS),(cohort,cold.COHORT)):
        read(Path(module.__file__),pin)
    private = read(args.fixture/'private-genesis.json',base.SEED)
    roles = json.loads(read(args.roles,base.ROLES))[0]
    prior = json.loads(read(args.observations,base.OBSERVATIONS))
    need(prior['state']==base.SEED and prior['roles']==base.ROLES and
         prior['actor_fixture']==base.WALLET, 'Predecessor')
    trader, = re.findall(r'vm.prank\(address\(uint160\((0x[0-9a-fA-F]+)\)\)\);\s+actor.moveTo',
                         read(args.fixture/'test/Maximum.t.sol',base.WALLET).decode('ascii'))
    args.output.mkdir(exist_ok=False)
    snapshot = args.output/'private-genesis.json'
    with snapshot.open('xb') as f:
        f.write(private)
    local = base.ColdNode(args.anvil,snapshot,args.output/'node',lab.FINAL_TIME-1)
    with local:
        seed = json.loads(private)
        case = Mixed(local,roles,seed,prior['observed'],addr(number(trader)))
        case.initialize(seed)
        case.prepare(args.solc)
        result = case.exercise()
        need(local.head()==case.anchor and not local.reconstruct, 'Chain state')
    need(local.child.poll() is not None, 'Unclosed node')
    base.record(args.output/'result.json',dict(
        result=result,calls=local.calls,holders=case.rights,opening=case.royalty,timestamp=lab.FINAL_TIME,
        graph=base.GRAPH,seed=base.SEED,roles=base.ROLES,vault=base.BOUND_VAULT,anvil=base.ANVIL,
        solc=SOLC,prior=base.OBSERVATIONS,script=sha(Path(__file__).read_bytes()),ledger=LEDGER,
        cold=cold.COLD,cohort=cold.COHORT,rights=cold.RIGHTS,anchor=case.anchor['hash'],
        runtime_map=case.runtime_sha256,claim_cap=cold.CLAIM[0],claim_padding_percent=cold.CLAIM[1],
        submitted_transactions=0,deployment=False,sealing=False,production_approved=False,
        scope='Isolated synthetic contract owner with one counter. Two positions and 1,000 activated NFTs. '
              'Cold estimates on read-only call projections only. Splits are fixture decisions, not a live '
              'wallet wrapper, planner, platform fee, public RPC or finality proof.'))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(allow_abbrev=False)
    for param in ('solc','anvil','fixture','roles','observations','output'):
        parser.add_argument('--'+param,type=Path,required=True)
    run(parser.parse_args())
