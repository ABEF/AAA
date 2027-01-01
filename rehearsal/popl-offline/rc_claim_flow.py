"""Join RC1 web selection, backend plans, simulated settlement and receipt review.

Only an isolated, owned, keyless local process. Empty headers distinguish
fixture observations. State overlays and receipt envelopes are synthetic.
No submitted transaction, deployment, provider, signer, HTTP or finality proof.
"""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
import runpy
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
TREE = '52a75211ac5e000f73863beab6af5e73ca55f669f467528273f2ede70e9532ba'
CHECK = HERE/'rc_claim_flow.mjs'
WEB = '4ba685ba114414618d43c2912feabf9a8bd20d7e96669523eb491faa8cb44216'
PREP = '6e3888d95cc00ceab9a82385a98261ae913e0705f11aface494fd1d084771952'
BUNDLE = '743bb4006b3ca664f5993475958a9748e64ae37aa92db15666d0a8e3d1ce2400'
VERIFY = 'd937a1d2e5fe0e90a54508fe29e834ff177a5b1a325339f4776f54988e75f11c'
ZERO = '0x'+'0'*40


def browser(root, view, **changes):
    encoded = json.dumps(dict(view,**changes)).encode()
    answer = subprocess.run(['node',str(CHECK),str(root)],input=encoded,capture_output=True,timeout=15)
    if answer.returncode:
        # Never print a private projection or arbitrary process output.
        raise RuntimeError('Browser refused projection')
    return json.loads(answer.stdout)


def rights(items):
    return {(r['token_id'],v['asset'],group=='royalties'):int(v['raw'])
            for r in items for group in ('lp','royalties') for v in r['claimable'][group]
            if v['raw'] not in (None,'0')}


def key(row):
    return row['token_id'],row['asset'],row['royalty']


def run(args):
    if not sys.flags.isolated or not sys.flags.dont_write_bytecode:
        raise ValueError('Run with -I -B')
    root = args.capsule.resolve(strict=True)
    verify = runpy.run_path(str(ROOT/'rehearsal/popl-complete/rc1.py'))
    files, _, _, _ = verify['inventory'](root)
    if verify['C']['verify_tree'](root, files) != TREE:
        raise ValueError('Unreviewed RC1 assembly')
    sys.path[:0] = [str(root),str(ROOT),str(HERE)]
    import keeper, indexer, frontend_api, zzz_ops
    from frontend_api.service import Projection
    from frontend_api.transactions import Transactions
    from rc_cold_ledger import (Ledger, base, ledger, lab, addr, number, read, sha, fingerprint,
                                need, project, words, digest, ROY, CLAIM)
    for module in (keeper,indexer,frontend_api,zzz_ops):
        need(Path(module.__file__).resolve().is_relative_to(root),'Mixed source')
    joined = HERE.parent/'popl-integration/joined.py'
    for f,h in [(CHECK,WEB),(joined,PREP),(joined.with_name('bundle.py'),BUNDLE),
                (HERE/'rc_claim_receipt.py',VERIFY)]:
        read(f,h)
    helpers = runpy.run_path(str(joined))

    class EmptyHeaders(base.ColdNode):
        def step(self):
            prev = self.head()
            stamp = number(prev['timestamp'])+1
            self.reconstruct = True
            try:
                super(base.ColdNode,self).call('evm_setNextBlockTimestamp', stamp)
                super(base.ColdNode,self).call('evm_mine')
            finally:
                self.reconstruct = False
            head = self.head()
            need(head['parentHash']==prev['hash'] and not head['transactions']
                 and number(head['timestamp'])==stamp,'Local block changed')
            return head

    class Journey(Ledger):
        call = base.Case.request

        def cash(self,address,asset):
            return self.native(address) if asset == 0 else self.one('zzz','balanceOf(address)',number(address))

        def step(self):
            self.anchor=self.node.step()

        def move(self,token,owner,to):
            self.advance('transfer', self.tx(owner,'nft','transferFrom(address,address,uint256)',
                                              number(owner),number(to),token))
            self.step()
            need(self.one('nft','ownerOf(uint256)',token)==number(to),'Ownership')

        def locked(self):
            return fingerprint([self.group(),self.view('liquidity','portfolioAmounts(uint256)',self.main),
                                *[self.one('position_manager','getPositionLiquidity(uint256)',leg) for leg in (self.main,self.residual)],
                                *[self.one('position_manager','ownerOf(uint256)',leg) for leg in (self.main,self.residual)],self.one('liquidity','secondaryId(uint256)',self.main),
                                *[self.one('vault','sharesOf(uint256)',token) for token in self.tokens],
                                *[self.one('fees','compoundBalance(uint256,address)',self.bucket,t) for t in (0,self.zzz_token)],
                                *[self.one('fees','buybackBalance(address)',t) for t in (0,self.zzz_token)]])

        def balances(self):
            amounts={}
            for who in [*self.wallets,self.a['rewards'],self.a[ROY]]:
                amounts[who,ZERO]=self.native(who)
                for role in ['zzz',*['currency_'+str(j) for j in range(64)]]:
                    amounts[who,self.a[role]]=words(self.request('eth_call',self.tx(self.gov,role,
                                              'balanceOf(address)',number(who))))[0]
            return amounts

        def debts(self,balances):
            rows={}
            for role,select in [('rewards',[ZERO,self.a['zzz']]),(ROY,[ZERO,*self.coins])]:
                for asset in select:
                    debt=self.one(role,'liabilities(address)',number(asset))
                    need(debt==balances[self.a[role],asset],'Claim backing')
                    rows[role,asset]=debt
            return rows

        def service(self):
            rpc = helpers['snapshot'](self)
            p = Projection(self.cfg,rpc,clock=lambda:number(self.anchor['timestamp']))
            return p,Transactions(p,dict(schema=2,chain_id=p.chain,projection_sha256=p.identity,fee_policy=self.policy))

        def cards(self,owner,tokens):
            p,api=self.service()
            ids=[str(i) for i in tokens]
            items=[p.nft(i) for i in ids]
            app=dict(chain=p.chain,confirmations=1,maxAgeSeconds=120,owner=owner,configuration=p.identity,
                     assets=self.cfg['assets'],nft=self.a['nft'],vault=self.a['vault'],access=self.a['access'],
                     review=dict(claim=dict(target=self.a['claim_router'],identity=api.config.identity,fees=self.policy)))
            return dict(p=app,items=items,ids=ids,quotes={ZERO:str(2000*10**18),
                        self.a['zzz']:str(10**18),self.coins[0]:str(10**18)})

        def bind_prefix(self):
            self.prefix=[]
            self.prefix_hash=None
            if args.resume is None:
                need(args.resume_sha256 is None,'Missing prefix')
                return
            # Verify all 12 private artifacts before using a single field.
            blobs=[]
            for j in range(6):
                for kind in ('draft','receipt'):
                    path=args.resume/('private-'+kind+str(j)+'.json')
                    need(path.is_file() and not path.is_symlink() and path.stat().st_size<=2**21,
                         'Missing retained evidence')
                    blobs.append(path.read_bytes())
            self.prefix_hash=fingerprint([sha(b) for b in blobs])
            need(self.prefix_hash==args.resume_sha256,'Unverified receipt sequence')
            for j in range(0,len(blobs),2):
                saved=json.loads(blobs[j+1])
                need(saved['draft_sha256']==sha(blobs[j]),'Saved draft mismatch')
                self.prefix.append((json.loads(blobs[j]),saved))

        def plan(self,view,advance=False):
            if len(self.plans)<len(self.prefix):
                # Restore previously reviewed inputs, never submit or rebroadcast.
                if advance:
                    self.step()
                draft,capture=self.prefix[len(self.plans)]
                need(draft['provenance']['block_hash']==self.anchor['hash'],'Recovered header')
                tx=draft['transaction']
                estimate=int(draft['network_gas']['estimated_units'])
                limit=int(draft['network_gas']['suggested_limit'])
                need(21000<=estimate and (120*estimate+99)//100==limit<=CLAIM[0],'Recovered gas')
                claims=[dict(zip(('token_id','asset','royalty'),key(row))) for row in draft['claim_operations']]
                self.plans.append(dict(from_retained_draft=True,selected=len(claims),estimate=estimate,
                                       padded=limit,draft_sha256=fingerprint(draft)))
                return draft,dict(action='claim',wallet=tx['from'],claims=claims)

            payload=dict(options=dict(small=True,unpriced=True),**view)
            group=browser(root,payload)
            request=group['body']
            need(0<len(request['claims'])<=32,'Selection')
            if advance:
                self.step()
            p,api=self.service()
            when=time.monotonic()
            plan=api.plan_claims(request)
            need(time.monotonic()-when<=25,'Plan time')
            later=[p.nft(i) for i in view['ids']] if advance else []
            checked=browser(root,payload,plan=plan,later=later)
            selected=checked['accepted']
            need(selected and checked['body']==request and
                 all(x in request['claims'] for x in selected) and
                 len(selected)==len(set(map(key,selected))),'Review')
            draft=plan['next_batch']
            need([key(r) for r in draft['claim_operations']]==list(map(key,selected)),'Draft order')
            estimate=int(draft['network_gas']['estimated_units'])
            limit=int(draft['network_gas']['suggested_limit'])
            need(21000<=estimate and (120*estimate+99)//100==limit<=CLAIM[0],'Padded estimate')
            self.plans.append(dict(requested=len(request['claims']),selected=len(selected),
                 unavailable=sum(x['status']=='unavailable' for x in plan['entries']),
                 unknown=group['unknown'],rechecked=checked['rechecked'],padded=limit,estimate=estimate,
                 draft_sha256=fingerprint(draft)))
            print('planned',len(self.plans),len(selected),self.node.calls,flush=True)
            return draft,request

        def settle(self,draft,failure=False):
            tx=dict(draft['transaction'],gas=hex(int(draft['network_gas']['suggested_limit'])))
            need(number(tx.pop('chainId'))==4663 and tx['to']==self.a['claim_router'] and
                 tx['from'] in self.wallets and tx['value']=='0x0','Envelope')
            if failure:
                self.blocked(tx)
            else:
                fresh=number(self.request('eth_estimateGas',dict(tx,gas=hex(CLAIM[0]))))
                need(fresh==int(draft['network_gas']['estimated_units']),'Estimate changed')
            frame=self.trace(tx,False)
            need(bool(frame.get('error'))==failure,'Unexpected outcome')
            if not failure:
                values=words(frame['output'])
                amounts=[int(x['view_raw']) for x in draft['claim_operations']]
                need(values==[32,len(amounts),*amounts] and frame['output']==self.request('eth_call',tx),'Payout')
                delta=self.trace(tx,True)
                self.state=project(self.node,self.state,delta)
                for r,units in zip(draft['claim_operations'],amounts,strict=True):
                    k=key(r)
                    need(self.owed.pop(k)==units and k not in self.sent,'Unpaid or duplicate')
                    self.sent[k]=units
                    role=ROY if k[2] else 'rewards'
                    self.paid[tx['from'],k[1]]+=units
                    self.paid[self.a[role],k[1]]-=units
            self.step()
            # The trace supplies output and emitted events. Local block data
            # and a unique fingerprint create an explicitly synthetic receipt.
            ref=dict(transactionHash='0x'+fingerprint([self.anchor['hash'],tx]),
                     blockHash=self.anchor['hash'],blockNumber=self.anchor['number'],transactionIndex='0x0')
            events=[] if failure else ledger(frame)
            logs=[dict(ref,logIndex=hex(i),removed=False,address=a,topics=list(t),data=d)
                  for i,(a,t,d) in enumerate(events)]
            idx=str(len(self.outcomes))
            saved=args.output/('private-draft'+idx+'.json')
            captured=args.output/('private-receipt'+idx+'.json')
            base.record(saved,draft)
            receipt=dict(ref,status='0x0' if failure else '0x1',logs=logs)
            base.record(captured,dict(schema=1,draft_sha256=sha(saved.read_bytes()),chain_id=4663,
                       transaction_hash=ref['transactionHash'],block_hash=ref['blockHash'],owner=tx['from'],
                       router=tx['to'],rewards=self.a['rewards'],royalties=self.a[ROY],
                       receipt=receipt,router_call=frame))
            if len(self.outcomes)<len(self.prefix):
                need(json.loads(captured.read_bytes())==self.prefix[len(self.outcomes)][1],
                     'Reconstructed receipt differs')
            # Restart from the saved evidence, not the in-memory group cursor.
            check=subprocess.run([sys.executable,'-I','-B',str(HERE/'rc_claim_receipt.py'),'--capsule',str(root),
                  '--draft',str(saved),'--capture',str(captured),'--capture-sha256',sha(captured.read_bytes())],
                  capture_output=True,timeout=40)
            need(check.returncode==(2 if failure else 0),'Receipt status '+str(check.returncode))
            verdict=json.loads(check.stdout)
            need(not verdict['retry_authorized'] and verdict['result']==('outer_not_successful' if failure else
                 'events_match'),'Receipt outcome')
            self.outcomes.append(dict(verified=verdict['result'],events=len(logs),trace_sha256=fingerprint(frame),
                                 requested=len(draft['claim_operations']),paid=0 if failure else len(amounts)))

        def exercise(self,seed):
            self.initialize(seed)
            self.bind_prefix()
            self.head=self.anchor
            self.plans,self.outcomes=[],[]
            self.paid,self.sent=Counter(),{}
            mark=self.marks
            price=self.spot()
            self.advance('trade before final activation',self.tx(self.trader,'external_actor',
                         'moveTo(uint160,uint256)',price-price//100000,8000*base.UNIT,value=8000*base.UNIT))
            minimum=mark['plain activate after main L']-mark['plain activate before main L']
            self.advance('activate',self.tx(self.owner,'activation_entry',base.REVIEWED,self.id,self.pool,0,
                         mark['plain activate input'],minimum,lab.FINAL_TIME+base.STEP,0,300,
                         self.one('protocol_policy','entryFingerprint()'),value=mark['plain activate input']))
            self.count(1000)
            need(not self.deferred,'Unexpected outage')
            self.tokens=[self.ids[0],self.ids[337]]
            self.wallets=[addr(998041),addr(998042)]
            self.coins=[self.a['currency_'+str(j)] for j in range(64)]
            for token,owner in zip(self.tokens,self.wallets,strict=True):
                need(owner not in self.accounts and not self.native(owner) and
                     self.node.call('eth_getCode',owner,'latest')=='0x','Expected empty local account')
                self.state[owner]=dict(balance=hex(base.UNIT))
                self.move(token,self.gov,owner)
            self.cfg,self.policy=helpers['claim_config'](self)
            first,second=self.wallets
            one,two=self.tokens
            protected=self.locked()
            opening=self.balances()
            debts=self.debts(opening)
            original=self.cards(first,[one])
            other=self.cards(second,[two])
            self.owed=rights(original['items']+other['items'])
            initial=len(self.owed)
            need(initial==134 and len(debts)==67,'Unexpected selected rights')
            displayed=browser(root,original)
            need('unpriced' in displayed['retained'] and 'small' in displayed['retained'],'Optional rows')
            print('Opening display',initial,self.node.calls,flush=True)
            full,body=self.plan(original,advance=True)
            # Impair one token after the approved draft. The user must verify
            # rollback, then review the remaining funded claims independently.
            index=self.coins.index(full['claim_operations'][-1]['asset'])
            token_role='currency_'+str(index)
            self.advance('reader unavailable',self.tx(self.gov,token_role,'failFor(address)',self.roy))
            self.step()
            self.settle(full,True)
            partial=None if self.prefix else self.cards(first,[one])
            healthy,_=self.plan(partial)
            need(not any(row['asset']==self.coins[index] for row in healthy['claim_operations'])
                 and self.coins[index] in [r['asset'] for r in full['claim_operations']],'Unisolated token')
            self.settle(healthy)
            self.advance('reader recovery',self.tx(self.gov,token_role,'failFor(address)',0))
            self.step()
            next_view=None if self.prefix else self.cards(first,[one])
            stale,old_request=self.plan(next_view)
            left=sum(k[0]==str(one) for k in self.owed)
            self.move(one,first,second)
            self.settle(stale,True)
            blocked=self.service()[1].plan_claims(old_request)
            need(blocked['next_batch'] is None and all(e['reason']=='wallet_not_current_owner'
                 for e in blocked['entries']),'Original owner retained access')
            for _ in range(6):
                if len(self.plans)<len(self.prefix):
                    saved,_=self.plan(None)
                    self.settle(saved)
                    continue
                if len(self.outcomes)==6 and not self.prefix:
                    need(len(self.sent)==128 and len(self.owed)==6,'Unexpected prefix')
                    pins=[sha((args.output/('private-'+kind+str(j)+'.json')).read_bytes())
                          for j in range(6) for kind in ('draft','receipt')]
                    return dict(stage='saved_prefix',plans=self.plans,receipts=self.outcomes,
                                prefix_sha256=fingerprint(pins),paid_once=len(self.sent),remaining=len(self.owed))
                view=self.cards(second,[one,two])
                need(rights(view['items'])==self.owed,'Mixed owner balance drift')
                if not self.owed:
                    need(not browser(root,view,options=dict(small=True,unpriced=True))['body']['claims'],
                         'Claims remained selectable')
                    break
                draft,_=self.plan(view)
                self.settle(draft)
            else:
                raise RuntimeError('Claim loop limit')
            ending=self.balances()
            outstanding=self.debts(ending)
            need(len(self.sent)==initial and not self.owed and
                 all(ending[k]-opening[k]==self.paid[k] for k in opening) and
                 all(outstanding[k]==debt+self.paid[self.a[k[0]],k[1]] for k,debt in debts.items()),
                 'Final payouts or backing differ')
            need(self.locked()==protected and all(self.one('nft','ownerOf(uint256)',i)==number(second)
                 for i in self.tokens),'LP or final owner changed')
            need(sum(x['paid'] for x in self.outcomes)==initial and
                 sum(x['paid']==0 for x in self.outcomes)==2,'Payment count')
            helpers['sources'](root)
            return dict(opening=initial,plans=self.plans,receipts=self.outcomes,stage='continued',
                        prefix_sha256=self.prefix_hash,replayed_prefix=len(self.prefix),
                        stale_owner_rejected=len(blocked['entries']),transferred_remaining=left,
                        paid_once=len(self.sent),remaining=len(self.owed),unavailable_index=index,
                        default_selected=len(displayed['body']['claims']),balances=len(opening),liabilities=len(debts),
                        protected_sha256=protected,ordered_paid_sha256=fingerprint(list(self.sent.items())))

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
    local=EmptyHeaders(args.anvil,snapshot,args.output/'node',lab.FINAL_TIME-1)
    with local:
        seed=json.loads(private)
        case=Journey(local,roles,seed,prior['observed'],addr(number(trader)))
        result=case.exercise(seed)
        need(local.head()==case.anchor and not local.reconstruct,'Unstable local anchor')
    need(local.child.poll() is not None,'Unclosed process')
    base.record(args.output/'result.json',dict(tree=TREE,script=sha(Path(__file__).read_bytes()),js=WEB,
        joined=PREP,bundle=BUNDLE,review=VERIFY,roles=base.ROLES,seed=base.SEED,prior=base.OBSERVATIONS,
        graph=base.GRAPH,vault=base.BOUND_VAULT,anvil=base.ANVIL,runtime_map=case.runtime_sha256,
        local_calls=local.calls,headers=number(case.anchor['number']),active=1000,positions=2,claim_cap=CLAIM[0],
        claim_padding_percent=CLAIM[1],result=result,submitted_transactions=0,deployment=False,sealing=False,
        production_approved=False,scope='RC1 JavaScript modules in Node and Python planner. Pinned private predecessor. '
        'Two synthetic EOA holders. Anvil call traces, empty headers and synthetic receipts. No signature, public '
        'network, actual inclusion, fee, browser DOM, wallet extension or live provider proof.'))


if __name__=='__main__':
    cli=argparse.ArgumentParser(allow_abbrev=False)
    for name in ('anvil','capsule','fixture','roles','observations','output'):
        cli.add_argument('--'+name,type=Path,required=True)
    cli.add_argument('--resume',type=Path)
    cli.add_argument('--resume-sha256')
    run(cli.parse_args())
