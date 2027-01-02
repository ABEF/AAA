"""Fresh, uninterrupted RC1 claim-flow comparison with fixed read helpers.

The HTTP-facing release is unchanged. The isolated projection transport
uses only pinned RC1 binding and royalty reads, and checks all seven draft
and synthetic receipt pairs against the prior two-process sequence.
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
ORIGINAL='337034b8c8b7a113c7b2ba74235f945b851d611c9c80091879a7f8a8996d5a2a'
SEQUENCE='a257f732f2cd34eb2d4f6a2c11fc80f4cd50a7d8392ef0c573f2eb9e1032190c'
PREVIOUS='8a6910c57aab46197a6ced898039b5e3d5016d75e66795461791814096f74867'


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
    read(HERE/'rc_claim_flow.py',ORIGINAL)
    from rc_claim_flow import (CHECK, WEB, PREP, BUNDLE, VERIFY, ZERO, key, browser, rights)
    prior_record=json.loads(read(ROOT/'evidence/popl-offline-20261231/VAULT_RC_WALLET_AND_RESTART.json',
                                 PREVIOUS))['records']['claims']
    joined = HERE.parent/'popl-integration/joined.py'
    for f,h in [(CHECK,WEB),(joined,PREP),(joined.with_name('bundle.py'),BUNDLE),
                (HERE/'rc_claim_receipt.py',VERIFY)]:
        read(f,h)
    helpers = runpy.run_path(str(joined))

    from frontend_api import royalty_batch as royalty, binding_batch as binding, wallet_rpc_batch as wallet
    from zzz_ops.abi import calldata

    # Private fixture transport only. Each new NFT card and each claim plan
    # gets its own fresh instance. No deployment flags, shared cache or claims
    # are changed. Only previously reviewed, fixed, static programs are used.
    stats=Counter()
    sealed_key,access_key,count_key=(calldata(sig) for sig in ('isSealed()','access()','assetCount()'))

    class Grouped:
        def __init__(self, case):
            self.case=case
            self.raw=helpers['snapshot'](case)
            self.anchor=dict(blockHash=case.anchor['hash'],requireCanonical=True)
            self.pending={}
            self.verified=False
            self.count=None
            self.assets=None
            self.used=set()

        def run(self,kind,keys,code,parse):
            need(kind not in self.used and len(set(keys))==len(keys) and
                 not set(keys).intersection(self.pending),'Ambiguous helper')
            self.used.add(kind)
            need(len(code)<=49152 and self.raw.call('eth_chainId')==4663
                 and self.raw.head==self.case.node.head(),'Helper identity')
            tx=dict(value='0x0',gas=hex(24000000),data='0x'+code.hex())
            tx['from']=ZERO
            reply=self.raw.call('eth_call',[tx,self.anchor.copy()])
            values=parse(reply)
            pairs=dict(zip(keys,values,strict=True))
            # Compare every member directly on first use; continue sampling
            # first/last rows against scalars at every later observation.
            controls=keys if not stats[kind] else (keys[0],keys[-1])
            for target,data in controls:
                actual=self.raw.call('eth_call',[dict(to=target,data=data),self.anchor.copy()])
                need(actual==pairs[target,data],'Scalar proof mismatch')
            stats['scalar_controls']+=len(controls)
            stats[kind]+=1
            stats['helper_calls']+=1
            stats['static_rows']+=len(keys)
            self.pending.update(pairs)

        def links(self):
            addresses=tuple(self.case.cfg['contracts'][role]['address'] for role in binding._LINKS)
            params=binding._arguments(addresses)
            rows,_=binding._plan()
            self.run('bindings',[(addresses[i],data) for i,data in rows],binding._creation()+params,
                     lambda raw:binding._parse(raw,params,4663))

        def royalty_rows(self,mode):
            target=self.case.a[ROY]
            need(self.count==65,'Unexpected royalty registry')
            params=royalty._arguments(target,mode,self.count,self.assets if mode else ())
            keys=([(target,wallet.ASSETS+f'{i:064x}') for i in range(self.count)] if mode==0 else
                  [(target,sig+asset[2:].rjust(64,'0')) for asset in self.assets
                   for sig in (wallet.COHORT[0],wallet.EFFECTIVE,wallet.COHORT[2])])
            self.run('cohorts' if mode else 'inventory',keys,royalty._creation()+params,
                     lambda raw:royalty._parse(raw,params,4663,len(keys)))
            if mode==0:
                rows=tuple(self.pending[k] for k in keys)
                expected=(ZERO,*self.case.coins)
                need(rows==tuple('0x'+x[2:].rjust(64,'0') for x in expected),'Currency order')
                self.assets=expected

        def call(self,method,params=None):
            if (method!='eth_call' or not isinstance(params,list) or len(params)!=2 or
                    type(params[0]) is not dict or set(params[0])!={'to','data'}):
                return self.raw.call(method,params)
            tx,block=params
            need(block==self.anchor and block['requireCanonical'] is True and
                 self.case.state is self.raw.state and self.case.anchor==self.raw.head,'Mixed anchor')
            target,data=tx['to'],tx['data']
            if target==self.case.a['access'] and data==sealed_key:
                sealed=self.raw.call(method,params)
                need(number(sealed)==1,'Unsealed fixture')
                self.verified=True
                return sealed
            if (self.verified and 'bindings' not in self.used and target==self.case.a['nft']
                    and data==access_key):
                self.links()
            if self.verified and target==self.case.a[ROY]:
                if data==count_key:
                    count=self.raw.call(method,params)
                    self.count=number(count)
                    return count
                if data==wallet.ASSETS+'0'*64 and self.assets is None:
                    self.royalty_rows(0)
                if data==wallet.EFFECTIVE+'0'*64 and 'cohorts' not in self.used:
                    self.royalty_rows(2)
            # Deliver each exact getter at most once. Any repeated read,
            # financial amount, transaction, gas estimate, header or runtime
            # query still executes independently on the original node.
            if (target,data) in self.pending:
                stats['answered']+=1
                return self.pending.pop((target,data))
            return self.raw.call(method,params)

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
            rpc = Grouped(self)
            p = Projection(self.cfg,rpc,clock=lambda:number(self.anchor['timestamp']))
            return p,Transactions(p,dict(schema=2,chain_id=p.chain,projection_sha256=p.identity,fee_policy=self.policy))

        def cards(self,owner,tokens):
            p,api=self.service()
            ids=[str(i) for i in tokens]
            items=[self.service()[0].nft(i) for i in ids]
            app=dict(chain=p.chain,confirmations=1,maxAgeSeconds=120,owner=owner,configuration=p.identity,
                     assets=self.cfg['assets'],nft=self.a['nft'],vault=self.a['vault'],access=self.a['access'],
                     review=dict(claim=dict(target=self.a['claim_router'],identity=api.config.identity,fees=self.policy)))
            return dict(p=app,items=items,ids=ids,quotes={ZERO:str(2000*10**18),
                        self.a['zzz']:str(10**18),self.coins[0]:str(10**18)})

        def plan(self,view,advance=False):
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
            later=[self.service()[0].nft(i) for i in view['ids']] if advance else []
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
            partial=self.cards(first,[one])
            healthy,_=self.plan(partial)
            need(not any(row['asset']==self.coins[index] for row in healthy['claim_operations'])
                 and self.coins[index] in [r['asset'] for r in full['claim_operations']],'Unisolated token')
            self.settle(healthy)
            self.advance('reader recovery',self.tx(self.gov,token_role,'failFor(address)',0))
            self.step()
            next_view=self.cards(first,[one])
            stale,old_request=self.plan(next_view)
            left=sum(k[0]==str(one) for k in self.owed)
            self.move(one,first,second)
            self.settle(stale,True)
            blocked=self.service()[1].plan_claims(old_request)
            need(blocked['next_batch'] is None and all(e['reason']=='wallet_not_current_owner'
                 for e in blocked['entries']),'Original owner retained access')
            for _ in range(6):
                if len(self.outcomes)==6:
                    need(len(self.sent)==128 and len(self.owed)==6,'Unexpected prefix')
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
            pins=[sha((args.output/('private-'+k+str(j)+'.json')).read_bytes())
                  for j in range(7) for k in ('draft','receipt')]
            need(fingerprint(pins)==SEQUENCE,'Changed drafts or receipts')
            need(len(self.plans)==7 and self.plans[0]['rechecked']==2
                 and self.outcomes==prior_record['result']['receipts']
                 and protected==prior_record['result']['protected_sha256']
                 and fingerprint(list(self.sent.items()))==prior_record['result']['ordered_paid_sha256'],
                 'Different outcome from the interrupted path')
            need(min(stats[name] for name in ('bindings','inventory','cohorts'))>1 and
                 stats['answered']<=stats['static_rows'],'Missing grouped evidence')
            return dict(opening=initial,plans=self.plans,receipts=self.outcomes,stage='single_process',
                        static_proofs=dict(stats),draft_and_receipt_sha256=fingerprint(pins),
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
    base.record(args.output/'result.json',dict(tree=TREE,original=ORIGINAL,previous=PREVIOUS,script=sha(Path(__file__).read_bytes()),js=WEB,
        joined=PREP,bundle=BUNDLE,review=VERIFY,roles=base.ROLES,seed=base.SEED,prior=base.OBSERVATIONS,
        graph=base.GRAPH,vault=base.BOUND_VAULT,anvil=base.ANVIL,runtime_map=case.runtime_sha256,
        local_calls=local.calls,local_call_ceiling=13000,headers=number(case.anchor['number']),active=1000,positions=2,claim_cap=CLAIM[0],
        claim_padding_percent=CLAIM[1],result=result,submitted_transactions=0,deployment=False,sealing=False,
        production_approved=False,scope='One owned process. Fixture-only grouped RC1 reads. Node JS, Python planner. '
        'Two synthetic EOA holders. Anvil call traces, empty headers and synthetic receipts. No signature, public '
        'network, actual inclusion, fee, browser DOM, wallet extension or live provider proof.'))


if __name__=='__main__':
    cli=argparse.ArgumentParser(allow_abbrev=False)
    for name in ('anvil','capsule','fixture','roles','observations','output'):
        cli.add_argument('--'+name,type=Path,required=True)
    run(cli.parse_args())
