"""Read-only RC1 payout estimates before and after receiver changes on an owned Anvil."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/'v12-lifecycle'))
from session import Scenario, address, data, hash_rows, need, number, project, record, screen

PRIOR = '57f722b0edb5662af7b59bc2c67989ccd230a4b4712fe03cd219f1037d982145'
RECEIVERS = {
    'Expensive': '764a69dc6ae9b0bf307a61daca07c951f2e2eb6b5ea47d39858d3389e2121dbc',
    'ReceiptWallet': '7be0e1a5f04be7e8cbe4cc1c5bc215001ca9002d97bdfa5cbe2cf1c2569f08a7',
    'Lean': '5395577583a483f2e0ecc721f5a95d32c4ff8bfcdf694b1904e5b6b1d6172f01',
    'Refusing': 'd9be3a302a9f2780c1ef1f036306b57ae5f1ffa0f4febb9d5bf231ddc8845fd1',
}
CAP = 24_000_000
RATE = 125
STIPEND = 180_000
PAID = 'PrincipalPaid(uint256,address,address,uint256,uint256)'
SKIPPED = 'PrincipalDeferred(uint256)'


def sha(path):
    with path.open('rb') as src:
        return hashlib.file_digest(src, 'sha256').hexdigest()


class Review(Scenario):
    def __init__(self, node, roles, prior):
        self.node = node
        self.a = roles
        self.state = {}
        self.head = node.head()
        self.legs = (0, number(roles['zzz']))
        self.gov = address(self.one('access','governance()'))
        code = bytes.fromhex(node.call('eth_getCode',roles['vault'],'latest')[2:])
        need(hashlib.sha256(code).hexdigest()==prior['rc1_bound_vault'], 'Vault runtime')
        need(self.one('access','paused()')==1 and self.one('migration','exitPhase()')==3
             and self.one('migration','exitMintedCount()')==1000
             and self.one('migration','allocationCursor()')==1001
             and self.one('protocol_policy','payoutGas()')==STIPEND
             and self.one('migration','currentZZZ()')==self.legs[1]
             and self.one('royalty_rewards','assetCount()')==65, 'Receiver fixture')
        self.ids = [self.one('nft','tokenAtOrdinal(uint256)',i) for i in range(1,33)]
        self.pairs = {}
        for token in self.ids:
            eth,zzz,allocated,paid = self.get('migration','principalOf(uint256)',token)
            need(allocated==1 and paid==0 and min(eth,zzz)>0, 'Initial pair')
            self.pairs[token] = [eth,zzz]
        self.opening = [self.one('migration',f'remaining{x}()') for x in ('ETH','ZZZ')]
        self.backing(self.opening)
        self.initial = self.owners()
        need(len(set(self.ids))==len(set(self.initial))==32 and
             all(node.call('eth_getCode',who,'latest')=='0x' for who in self.initial),
             'Distinct original wallets')
        self.results = {}

    def owners(self):
        return [address(self.one('nft','ownerOf(uint256)',t)) for t in self.ids]

    def backing(self, expected):
        totals = [self.one('migration',f'remaining{x}()') for x in ('ETH','ZZZ')]
        need(totals==expected==[self.cash('migration',a) for a in self.legs], 'Backing')

    def transfer_to_receivers(self, code):
        # Apply the effects of real transferFrom calls to the next simulation only.
        # The four test wallet classes use the prior fixture's exact runtime bytes.
        wallets = []
        for i,(token,old) in enumerate(zip(self.ids,self.initial,strict=True)):
            who = address(0x700100+i)
            need(self.node.call('eth_getCode',who,'latest')=='0x' and who not in self.state
                 and not any(self.cash(who,x) for x in self.legs), 'Receiver collision')
            kind = 'Expensive' if i<29 else ('ReceiptWallet','Lean','Refusing')[i-29]
            self.state[who] = {'code':code[kind]}
            tx = self.tx(old,'nft','transferFrom(address,address,uint256)',number(old),number(who),token)
            need(self.call('eth_call',tx)=='0x', 'Transfer simulation')
            self.state = project(self.node,self.state,self.trace(tx,True))
            wallets.append(who)
        need(self.owners()==wallets, 'Projected ownership')
        self.backing(self.opening)

    def simulate(self, label, ids, expected):
        owners = dict(zip(self.ids,self.owners(),strict=True))
        before = {who:[self.cash(who,x) for x in self.legs] for who in owners.values()}
        tx = self.tx(self.gov,'migration','distributePrincipal(uint256[])',32,len(ids),*ids,gas=CAP)
        estimate = number(self.call('eth_estimateGas',tx))
        padded = (estimate*RATE+99)//100
        need(21_000<=estimate<=padded<=CAP, 'Estimate outside budget')
        probes = {}
        for name,gas in (('estimate',estimate),('padded',padded),('full',CAP)):
            req = dict(tx,gas=hex(gas))
            output = self.call('eth_call',req)
            trace = self.trace(req)
            diff = self.trace(req,True)
            used = number(trace['gasUsed'])
            need(not trace.get('error') and trace.get('output')==output and len(output)==66 and
                 trace['from']==self.gov and trace['to']==tx['to'] and trace['input']==tx['data']
                 and 21_000<=used<=gas and (used*RATE+99)//100<=CAP, 'Call/trace mismatch')
            paid = self.events(trace,'migration',PAID)
            deferred = self.events(trace,'migration',SKIPPED)
            need(len(paid)==number(output),'Count')
            if name!='full':
                need(not paid and not deferred and not trace.get('logs') and
                     set(diff['pre'])<={self.gov} and set(diff['post'])<={self.gov}
                     and set(diff['post'].get(self.gov,{}))<={'nonce'}, 'Low-gas control')
            else:
                need(paid==[[i,number(owners[i]),number(owners[i]),*self.pairs[i]]
                            for i in ids if i in expected] and
                     deferred==[[i] for i in ids if i not in expected], 'Payout events')
                original = self.state
                self.state = project(self.node,self.state,diff)
                totals = self.opening[:]
                for token in ids:
                    who = owners[token]
                    pair = self.pairs[token]
                    done = token in expected
                    need(self.get('migration','principalOf(uint256)',token)==pair+[1,int(done)]
                         and self.get('migration','claimablePrincipal(uint256)',token)==([0,0] if done else pair),
                         'Projected allocation')
                    for j,asset in enumerate(self.legs):
                        delta = pair[j] if done else 0
                        need(self.cash(who,asset)==before[who][j]+delta, 'Recipient delta')
                        totals[j]-=delta
                self.backing(totals)
                self.state = original
            probes[name] = dict(gas=gas,trace_gas=used,paid=len(paid),deferred=len(deferred),
                                not_attempted=len(ids)-len(paid)-len(deferred),
                                paid_sha256=hash_rows(paid),deferred_sha256=hash_rows(deferred))
        self.results[label] = dict(selected=len(ids),ids_sha256=hash_rows(ids),request_sha256=hash_rows(tx),
                                   receiver_state_sha256=hash_rows(self.state),probes=probes)
        print(label,estimate,padded,probes['full']['paid'],probes['full']['deferred'],flush=True)


def run(a):
    prior = screen.load(a.fixture.parent/'result.json',PRIOR)
    seed = a.fixture/'private-genesis.json'
    obj = screen.load(seed,prior['observed']['candidate']['seed'])
    roles = screen.load(a.roles,prior['roles'])[0]
    need(sha(a.fixture/'test/Maximum.t.sol')==prior['harness'] and
         sha(HERE/'rc_receivers.py')==prior['source'], 'Prior harness')
    code = {k:screen.load(a.fixture/'out'/'Maximum.t.sol'/(k+'.json'),v)['deployedBytecode']['object']
            for k,v in RECEIVERS.items()}
    a.output.mkdir(exist_ok=False)
    with screen.lab.Lab(a.anvil,seed,a.output/'node',number(obj['timestamp'])) as node:
        node.reconstruct = False
        s = Review(node,roles,prior)
        s.simulate('ordinary',s.ids,set(s.ids))
        s.transfer_to_receivers(code)
        s.simulate('mixed',s.ids,{s.ids[29],s.ids[30]})
        s.simulate('all_deferred',s.ids[:29]+s.ids[31:],set())
        need(node.head()==s.head and not node.reconstruct, 'Anchor drift')
        calls = node.calls
    record(a.output/'result.json',dict(script=sha(Path(__file__)),prior=PRIOR,
           state=sha(seed),roles=sha(a.roles),anvil=sha(a.anvil),receiver_artifacts=RECEIVERS,
           cases=s.results,calls=calls,approval=False,production_approved=False,submitted_transactions=0,
           deployment=False,sealing=False,budget=CAP,padding_percent=RATE-100,payout_gas=STIPEND,
           scope='Pinned synthetic Ready state. Direct governance simulations at one block. Receiver '
                 'bytecode and projected transfers only in state overrides. No wallet wrapper or live fees.'))


if __name__=='__main__':
    cli = argparse.ArgumentParser(allow_abbrev=False)
    for name in ('anvil','fixture','roles','output'):
        cli.add_argument('--'+name,required=True,type=Path)
    run(cli.parse_args())
