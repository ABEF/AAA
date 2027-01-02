"""RC1 principal distribution through Safe using only projected calls on an owned lab.

Synthetic Safe owners approve a hash in EVM state overrides. No signing,
deployment, service, receipt submission or adoption of fixture parameters.
"""
import argparse
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from rc_safe_cancel import runtime, PACKAGE, ARCHIVE, ARTIFACTS
from rc_cold_payout import (Review, PRIOR, RECEIVERS, CAP, RATE, STIPEND, PAID, SKIPPED,
        sha, address, data, hash_rows, need, number, project, record, screen)
from session import digest

OWNERS = [address(i) for i in range(0xbfe420,0xbfe423)]
SENDER = address(0xbfe423)
HASH = 'getTransactionHash(address,uint256,bytes,uint8,uint256,uint256,uint256,address,address,uint256)'
EXEC = 'execTransaction(address,uint256,bytes,uint8,uint256,uint256,uint256,address,address,bytes)'
SETUP = 'setup(address[],uint256,address,bytes,address,address,uint256,address)'
OK = digest(b'ExecutionSuccess(bytes32,uint256)')
FAIL = digest(b'ExecutionFailure(bytes32,uint256)')
PARTIAL = 1_100_000
FLOOR = 7_000_000


def word(value):
    need(0 <= value < 1<<256,'Word range')
    return f'{value:064x}'


def dynamic(body):
    return word(len(body))+body.hex().ljust((len(body)+31)//32*64,'0')


def wire(to, payload, floor):
    # Safe v1.4.1 CALL, no value, refund or gas price. Only the framing of
    # dynamic calldata and the approved-hash references is assembled locally.
    head = (number(to),0,320,0,floor,0,0,0,0)
    tail = dynamic(bytes.fromhex(payload[2:]))
    refs = ''.join(word(number(w))+word(0)+'01' for w in OWNERS[:2])
    return head,tail,data(EXEC,*head,320+len(tail)//2)+tail+dynamic(bytes.fromhex(refs))


def logs(trace):
    # Trace providers can retain events from reverted subcalls. Only retain
    # successful frames with successful ancestors, ordered by global index.
    def kept(frame):
        if frame.get('error'):
            return
        yield from frame.get('logs',[])
        for child in frame.get('calls',[]):
            yield from kept(child)
    rows = sorted(kept(trace),key=lambda e:number(e['index']))
    need(len(rows)==len({number(e['index']) for e in rows}),'Duplicate event indices')
    return [{k:e[k] for k in ('address','topics','data','index')} for e in rows]


class Check(Review):
    def projected(self, tx, want='0x'):
        need(self.call('eth_call',tx)==want,'Prerequisite output')
        self.state = project(self.node,self.state,self.trace(tx,True))

    def approved(self, role, payload, floor):
        target = self.a[role]
        nonce = self.one('safe','nonce()')
        head,tail,calldata = wire(target,payload,floor)
        review = dict(to=self.a['safe'],data=data(HASH,*head,nonce)+tail,gas=hex(500000))
        h = self.call('eth_call',review)
        need(len(h)==66 and number(h)>0,'Review')
        for signer in OWNERS[:2]:
            self.projected(self.tx(signer,'safe','approveHash(bytes32)',number(h)))
            need(self.one('safe','approvedHashes(address,bytes32)',number(signer),number(h))==1,'Votes')
        tx = dict(to=self.a['safe'],gas=hex(CAP),data=calldata,**{'from':SENDER})
        intent = dict(address=self.a['safe'],implementation=self.a['singleton'],owners=OWNERS,
                      threshold=2,nonce=nonce,digest=h,safeTxGas=floor,gasPrice=0)
        return tx,intent

    def handover(self, variant, code, output):
        self.output = output
        self.prefix = '' if variant=='Safe' else 'l2-'
        base = 0xbfe400+(variant=='SafeL2')
        self.a = dict(self.a,safe=address(base+16),singleton=address(base))
        for role,artifact in (('safe','SafeProxy'),('singleton',variant)):
            need(self.node.call('eth_getCode',self.a[role],'latest')==code[artifact], 'Runtime')
        need(self.one('safe','masterCopy()')==base and self.one('singleton','getThreshold()')==1
             and self.one('safe','getThreshold()')==0 and self.one('access','isSealed()')==1
             and self.one('access','pendingGovernance()')==0,'Initial proxy and controller')
        start = self.tx(SENDER,'safe',SETUP,256,2,0,384,0,0,0,0,3,*map(number,OWNERS),0)
        self.projected(start)
        need(self.one('safe','nonce()')==0 and self.one('safe','getThreshold()')==2
             and self.get('safe','getOwners()')==[32,3,*map(number,OWNERS)],'Setup')
        self.projected(self.tx(self.gov,'access','proposeGovernance(address)',number(self.a['safe'])))
        accept = data('acceptGovernance()')
        tx,meta = self.approved('access',accept,0)
        trace = self.trace(tx)
        self.check_call(trace,tx,meta,'access',accept)
        self.projected(tx,'0x'+word(1))
        need(self.one('access','governance()')==number(self.a['safe'])
             and self.one('access','pendingGovernance()')==0 and self.one('safe','nonce()')==1,'Authority')
        self.backing(self.opening)

    def check_call(self, trace, tx, meta, role, payload):
        need(not trace.get('error') and trace.get('output')=='0x'+word(1) and
             trace['from']==SENDER and trace['to']==tx['to']==meta['address'] and
             trace['input']==tx['data'],'Outer call')
        delegate, = trace['calls']
        need(delegate['type']=='DELEGATECALL' and delegate['to']==meta['implementation']
             and delegate['input']==tx['data'] and not delegate.get('error'),'Safe proxy')
        target, = [f for f in delegate['calls'] if f.get('to')==self.a[role]]
        need(target['type']=='CALL' and target['from']==tx['to'] and target['input']==payload
             and not target.get('error'),'Target')
        emitted = logs(trace)
        event, = [e for e in emitted if e['address']==tx['to'] and e['topics'][0] in (OK,FAIL)]
        need(event['topics']==[OK,meta['digest']] and event['data']=='0x'+word(0)
             and emitted[-1]==event,'Safe outcome')
        return target,emitted

    def inventory(self, paid):
        rows = []
        expected = self.opening[:]
        for token,owner in zip(self.ids,self.owners(),strict=True):
            pair = self.pairs[token]
            done = token in paid
            need(self.get('migration','principalOf(uint256)',token)==pair+[1,int(done)]
                 and self.get('migration','claimablePrincipal(uint256)',token)==([0,0] if done else pair),
                 'Claimable amount')
            rows.append(dict(id=token,owner=owner,eth=pair[0],zzz=pair[1],paid=done,
                             balance=[self.cash(owner,asset) for asset in self.legs]))
            if done:
                expected=[x-y for x,y in zip(expected,pair,strict=True)]
        self.backing(expected)
        return dict(nonce=self.one('safe','nonce()'),remaining=expected,rows=rows)

    def probe(self, label, tx, meta, pre, payload, eligible, mode):
        gas = number(tx['gas'])
        need(self.call('eth_call',tx)=='0x'+word(1),'Outer returned false')
        trace = self.trace(tx)
        target,emitted = self.check_call(trace,tx,meta,'migration',payload)
        used = number(trace['gasUsed'])
        need(21_000<=used<=gas<=CAP and (used*RATE+99)//100<=CAP,'Outer execution budget')
        paid = self.events(trace,'migration',PAID)
        deferred = self.events(trace,'migration',SKIPPED)
        attempts = len(paid)+len(deferred)
        count = number(target['output'])
        need(len(target['output'])==66 and count==len(paid),'Payout count')
        need((mode=='none' and attempts==0) or (mode=='partial' and 0<attempts<len(self.ids))
             or (mode=='complete' and attempts==len(self.ids)),'Loop coverage')
        prefix = self.ids[:attempts]
        owners = {r['id']:r['owner'] for r in pre['rows']}
        settled = set(prefix) & eligible
        need(paid==[[i,number(owners[i]),number(owners[i]),*self.pairs[i]] for i in prefix if i in settled]
             and deferred==[[i] for i in prefix if i not in settled],'Principal events')
        start = self.state
        self.state = project(self.node,start,self.trace(tx,True))
        post = self.inventory(settled)
        need(post['nonce']==pre['nonce']+1==2 and self.one('access','governance()')==number(tx['to']),
             'Nonce or authority')
        for a,b in zip(pre['rows'],post['rows'],strict=True):
            delta = self.pairs[a['id']] if b['paid'] else [0,0]
            need(a['owner']==b['owner'] and b['balance']==[x+y for x,y in zip(a['balance'],delta,strict=True)],
                 'Owner delta')
        self.state = start
        file = self.output/('private-'+label+'.json')
        record(file,dict(tx=tx,safe=meta,target=self.a['migration'],calldata=payload,
                         pre=pre,post=post,logs=emitted))
        return dict(gas=gas,trace_gas=used,trace_with_padding=(used*RATE+99)//100,
                    inner_return=count,paid=len(paid),deferred=len(deferred),not_attempted=len(self.ids)-attempts,
                    paid_sha256=hash_rows(paid),deferred_sha256=hash_rows(deferred),
                    wallet_success=True,nonce_after=post['nonce'],private_comparison_sha256=sha(file))

    def check(self, group, eligible, floor):
        label = self.prefix+('floor-' if floor else '')+group
        payload = data('distributePrincipal(uint256[])',32,len(self.ids),*self.ids)
        basis = self.state
        tx,meta = self.approved('migration',payload,floor)
        pre = self.inventory(set())
        need(meta['nonce']==pre['nonce']==1,'Batch nonce')
        estimate = number(self.call('eth_estimateGas',tx))
        padded = (estimate*RATE+99)//100
        need(21_000<=estimate<=padded<=CAP,'Estimate ceiling')
        probes = {}
        for name,gas in [('estimate',estimate),('padded',padded),('full',CAP)]:
            mode='complete' if floor or name=='full' else 'none'
            probes[name] = self.probe(label+'-'+name,dict(tx,gas=hex(gas)),meta,pre,payload,eligible,mode)
        if not floor:
            probes['partial'] = self.probe(label+'-partial',dict(tx,gas=hex(PARTIAL)),meta,pre,payload,
                                           eligible,'partial')
        else:
            short = dict(tx,gas=hex(PARTIAL))
            outcome = self.trace(short)
            need(outcome.get('error') and outcome.get('output')==data('Error(string)',32,5)+
                 b'GS010'.hex().ljust(64,'0') and not logs(outcome),'Underfunded envelope')
            self.state = project(self.node,self.state,self.trace(short,True))
            need(self.inventory(set())==pre,'Underfunded nonce or ledger')
        self.state = basis
        self.results[label]=dict(safeTxGas=floor,estimate=estimate,padded=padded,selected=len(self.ids),
            low_gas_refused_with_GS010=bool(floor),ids_sha256=hash_rows(self.ids),request_sha256=hash_rows(tx),
            pre_state_sha256=hash_rows(pre),probes=probes)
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
    wallet = runtime(a.package)
    allocated = {number(who) for who in obj['alloc']}
    need(not allocated.intersection(range(0xbfe400,0xbfe425)), 'Account collision')
    for i,contract in enumerate(('Safe','SafeL2')):
        base = 0xbfe400+i
        for addr,body,slot,value in ((base,contract,4,1),(base+16,'SafeProxy',0,base)):
            obj['alloc'][address(addr)] = dict(balance='0x0',code=wallet[body],nonce='0x1',
                storage={'0x'+word(slot):'0x'+word(value)})
    a.output.mkdir(exist_ok=False)
    genesis = a.output/'private-genesis.json'
    genesis.write_bytes(json.dumps(obj,sort_keys=True,separators=(',',':')).encode('ascii'))
    outcomes = {}
    with screen.lab.Lab(a.anvil,genesis,a.output/'node',number(obj['timestamp'])) as node:
        node.reconstruct = False
        for variant in ('Safe','SafeL2'):
            s = Check(node,roles,prior)
            s.handover(variant,wallet,a.output)
            for group in ('ordinary','mixed'):
                if group=='mixed':
                    s.transfer_to_receivers(code)
                eligible = set(s.ids if group=='ordinary' else s.ids[29:31])
                for floor in (0,FLOOR):
                    s.check(group,eligible,floor)
            need(node.head()==s.head and not node.reconstruct, 'Anchor drift')
            outcomes[variant] = s.results
        calls = node.calls
    record(a.output/'result.json',dict(script=sha(Path(__file__)),prior=PRIOR,state=sha(seed),
           dependencies={p:sha(HERE/p) for p in ('rc_safe_cancel.py','rc_cold_payout.py')},
           synthetic_state_sha256=sha(genesis),roles=sha(a.roles),anvil=sha(a.anvil),receiver_artifacts=RECEIVERS,
           package=PACKAGE,archive_sha256=ARCHIVE,artifacts=ARTIFACTS,owners=3,threshold=2,
           cases=outcomes,calls=calls,approval=False,production_approved=False,submitted_transactions=0,
           deployment=False,sealing=False,budget=CAP,padding_percent=RATE-100,payout_gas=STIPEND,
           partial_outer_gas=PARTIAL,comparison_safeTxGas=FLOOR,
           scope='Pinned synthetic Ready state. Each call is an independent simulation with projected '
                 'Safe v1.4.1 or SafeL2 hash approvals. No ECDSA signatures, selected wallet, custom modules, '
                 'guards, mined receipts, live fees, provider or recommendation to adopt a gas setting.'))


if __name__=='__main__':
    cli = argparse.ArgumentParser(allow_abbrev=False)
    for name in ('anvil','fixture','roles','package','output'):
        cli.add_argument('--'+name,required=True,type=Path)
    run(cli.parse_args())
