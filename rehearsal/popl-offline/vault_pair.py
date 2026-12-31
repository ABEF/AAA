"""Local-only Vault differential harness. No contract creation, impersonation or submitted calls."""
from contextlib import contextmanager
import gzip
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE),str(HERE.parent/'v12-continuity'),str(ROOT)]
import vault_runtime as runtime
from series import Sequence, STAMP, need, screen, walk, number, project, selector, hash_rows
import session
from session import data, digest, hx, record, WORDS
from audit import merge, checks, maintain, accounting, rights

POP = 'ab5422c59d33e98b8296a0885a6b040220f84e20cbfa6e2c1da9762cc1fa4033'
PROOF = '476b43700ff3a543d7102adf3eb96902d1b2de7ed8a7fecfcc51867e6ee12cf9'
ENTRY = (32_000_000,120)
MAINT = (24_000_000,125)
CLAIM = (12_000_000,120)


def normalized(frame):
    # Frame order, child calls, recipients, value, complete calldata, output,
    # errors and log contents/order must all match. Gas is measured separately.
    result = {k:v for k,v in frame.items() if k not in ('gas','gasUsed','calls')}
    if 'calls' in frame:
        result['calls'] = [normalized(child) for child in frame['calls']]
    return result


def code_only(ov, vault, body):
    need(all(set(x)<= {'stateDiff','balance','nonce'} for x in ov.values()),'Additional code change')
    return {**ov, vault:{**ov.get(vault,{}),'code':body}}


def effects(diff, vault, body):
    # The pre-state tracer may return account code on touched accounts.
    # Verify both known bodies before taking out just this one predecessor field.
    pre = diff['pre'].copy()
    if 'code' in pre.get(vault,{}):
        row = dict(pre[vault])
        need(row.pop('code')==body, 'Different predecessor runtime')
        pre[vault] = row
    need('code' not in diff['post'].get(vault,{}), 'Runtime changed')
    return dict(pre=pre,post=diff['post'])


class Comparison(Sequence):
    def prepare(self, args, template):
        self.stamp = STAMP
        self.vault = self.a['vault']
        values = dict(access=number(self.a['access']),canonicalChainId=4663,
                      migrationBudget=number(self.a['budget']))
        self.old, self.new = [runtime.bind(*item,values) for item in template]
        need(self.accounts[self.vault]['code']==self.old and self.old!=self.new,'Bound baseline')
        self.pairs, self.denials = [], []
        self.evidence = screen.load(session.GAS_FILE.with_name('ACCOUNTING.json'),PROOF)
        self.captures = {}
        gas = screen.load(session.GAS_FILE,session.GAS)
        for row in gas['cases']:
            name=row['name']
            with gzip.open(args.prior/('private-'+name+'.gz'),'rb') as f:
                raw=f.read(32<<20)
                need(not f.read(1) and screen.sha(raw)==row['capture_sha256'],'Changed capture')
            self.captures[name]=(row,json.loads(raw))
        need(tuple(self.captures)==screen.GAS and gas['graph_sha256']==screen.GRAPH_SHA,'Case binding')
        commitments=[]
        for trial in (False,True):
            ov=self.variant({}) if trial else {}
            def read(role,sig):
                return self.node.call('eth_call',self.tx(self.gov,role,sig),'latest',ov)
            for name,value in values.items():
                need(WORDS(read('vault',name+'()'))==[value],'Wrong immutable getter')
            commitments.append(read('canonical','deploymentCommitment()'))
        need(all(len(x)==66 and number(x) for x in commitments) and commitments[0]!=commitments[1],
             'Deployment commitments must be distinct')
        self.identity = dict(bound_sha256=[screen.sha(bytes.fromhex(c[2:])) for c in (self.old,self.new)],
                             synthetic_commitments=commitments)

    def variant(self,ov):
        return code_only(ov,self.vault,self.new)

    def traces(self, tx, state):
        def trace(kind,config):
            return self.node.call('debug_traceCall',tx,'latest',dict(tracer=kind,tracerConfig=config,
                                  stateOverrides=state,timeout='45s'))
        return trace('callTracer',dict(withLog=True)),trace('prestateTracer',dict(diffMode=True))

    def measure(self, tx, state, budget):
        cap,percent=budget
        req=dict(tx,gas=hex(cap))
        est=number(self.node.call('eth_estimateGas',req,'latest',state))
        padded=(est*percent+99)//100
        need(21_000<=est<=padded<=cap, f'Estimate {est} cannot fit padded budget {padded}/{cap}')
        req['gas']=hex(padded)
        output=self.node.call('eth_call',req,'latest',state)
        trace,diff=self.traces(req,state)
        used=number(trace['gasUsed'])
        need(not trace.get('error') and output==trace.get('output','0x') and 21000<=used<=padded and
             trace['input']==tx['data'] and trace['from']==tx['from'] and trace['to']==tx['to'],'Trace mismatch')
        return dict(estimate=est,padded=padded,trace_gas=used),trace,diff

    def compare(self, name, tx, *, budget=MAINT, saved=None):
        cap,percent=budget
        before=self.state
        trial=self.variant(before)
        start=self.node.head()
        if saved:
            row,item=self.captures[saved]
            need(before==item['before'] and tx==item['tx'] and self.head==start and
                 row['cap']==cap and row['padded']==(row['estimate']*percent+99)//100<=cap and
                 row['trace_gas']==number(item['calls']['gasUsed']) and not item['calls'].get('error'),
                 'Predecessor, budget or transaction mismatch')
            old={k:row[k] for k in ('estimate','padded','trace_gas')}
            left,base=item['calls'],item['diff']
        else:
            old,left,base=self.measure(tx,before,budget)
        new,right,change=self.measure(tx,trial,budget)
        need(any(f.get('to')==self.vault for f in walk(right)), 'No Vault contact '+name)
        calls=normalized(left)
        need(normalized(right)==calls, 'Call or event drift '+name)
        same=effects(base,self.vault,self.old)
        need(effects(change,self.vault,self.new)==same,'State drift '+name)
        after=project(self.node,before,base)
        actual=project(self.node,trial,change)
        need(self.variant(after)==actual and (not saved or after==item['after']), 'Projection drift '+name)
        need(self.node.head()==start and not self.node.reconstruct, 'State drift during simulation')
        frames=list(walk(right))
        self.pairs.append(dict(name=name,reused_reference=bool(saved),baseline=old,optimized=new,
                    padded_margin=cap-new['padded'],cap=cap,padding_percent=percent-100,
                    frames=len(frames),event_count=sum(len(f.get('logs',[])) for f in frames),
                    calls_sha256=hash_rows(calls),effects_sha256=hash_rows(same),
                    tx_sha256=hash_rows(tx),predecessor_sha256=hash_rows(before),timestamp=self.stamp))
        print(name,old['padded'],'->',new['padded'],'used change',new['trace_gas']-old['trace_gas'],flush=True)
        self.state=after
        return WORDS(right.get('output','0x')),right

    def reject_pair(self, name, tx, error, *, late=False):
        proofs=[]
        for state,body in ((self.state,self.old),(self.variant(self.state),self.new)):
            tr,delta=self.traces(tx,state)
            need(tr.get('error') and tr.get('output')==selector(error+'()'), 'Wrong revert '+name)
            if late:
                need(any(c.get('to')==self.a['lp_position_executor'] and c.get('error') and
                         c.get('output')==selector('Slippage()') for c in walk(tr)), 'Early refusal')
            need(set(delta['post'])<={tx['from']} and set(delta['pre'])<={tx['from']} and
                 set(delta['post'].get(tx['from'],{}))<={'nonce'}, 'Failed rollback')
            proofs.append(hash_rows([normalized(tr),effects(delta,self.vault,body)]))
        need(proofs[0]==proofs[1],'Refusal drift '+name)
        self.denials.append(dict(name=name,error=error,late=late,proof=proofs[0]))


@contextmanager
def laboratory():
    cli=screen.parser()
    for name in ('capture','probe','prior'):
        cli.add_argument('--'+name,type=Path,required=True)
    args=cli.parse_args()
    args.output.mkdir(exist_ok=False)
    templates=runtime.templates(args.capture.resolve(),args.probe.resolve())
    screen.load(args.population/'population.json',POP)
    ctx,info,accounts,node=screen.restart(args,args.output)
    with node as local:
        s=Comparison(local,ctx,info,accounts,args.output)
        s.prepare(args,templates)
        yield s
        h=local.head()
        need(not local.reconstruct and h['stateRoot']==s.head['stateRoot'] and not h['transactions']
             and number(h['timestamp'])==s.stamp, 'Anchor or mode drift')
    need(local.child.poll() is not None, 'Unclosed child')
    record(args.output/'result.json',dict(identity=s.identity,graph=screen.GRAPH_SHA,anchor=s.head['hash'],
           probe=runtime.PROBE,anvil=screen.lab.ANVIL,reference_accounting=PROOF,
           comparisons=s.pairs,refusals=s.denials,checks=s.results,requests=local.calls,
           submitted_transactions=0,deployment=False,sealing=False,production_approved=False))
