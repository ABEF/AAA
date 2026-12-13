"""Boundary checks against the positive call captures on the same account trie."""
import gzip
import json
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
import screen
from fixture import load, record, need, number
from measure import walk, selector
from bindings import sha


def word(tx,index,value):
    raw=tx['data']
    offset=10+64*index
    need(len(raw)>=offset+64 and 0<=value<2**256,'Word edit scope')
    updated=raw[:offset]+format(value,'064x')+raw[offset+64:]
    need(raw!=updated,'Ineffective control')
    return {**tx,'data':updated}


def run(args):
    out=args.output.resolve()
    out.mkdir(exist_ok=False)
    ctx,info,_,node=screen.restart(args,out)
    proof=load(args.proof,args.sha256)
    gas=load(args.capture/'gas.json',proof['gas_sha256'])
    rows={r['name']:r for r in gas['cases']}
    results=[]
    a=ctx['contracts']
    with node as local:
        actor,_,_=screen.verify(local,ctx,info)
        h=local.head()
        need(gas['anchor']==h['hash'],'Same graph and timestamp')
        def original(name):
            with gzip.open(args.capture/('private-'+name+'.gz'),'rb') as f:
                raw=f.read(32<<20)
                need(not f.read(1) and sha(raw)==rows[name]['capture_sha256'],'Unverified call')
            obj=json.loads(raw)
            return obj['tx'],obj['before']
        def reject(label,tx,ov,err,cap,late=False):
            full={**tx,'gas':hex(cap)}
            def trace(mode,options):
                return local.call('debug_traceCall',full,'latest',dict(tracer=mode,tracerConfig=options,
                                  stateOverrides=ov,timeout='45s'))
            calls=trace('callTracer',{})
            need(calls.get('error') and calls.get('output')==selector(err+'()'),label+' expected '+err)
            if late:
                need(any(c.get('to')==a['lp_position_executor'] and c.get('error') and
                         c.get('output')==selector('Slippage()') for c in walk(calls)),
                     'Did not reach late LP check')
                delta=trace('prestateTracer',{'diffMode':True})
                need(set(delta['post'])<={tx['from']} and not set(delta['pre'])-set(delta['post']) and
                     set(delta['post'].get(tx['from'],{}))<={'nonce'},'Unexpected persistent effect')
            results.append(dict(control=label,reason=err,late_executor_rollback_checked=late))
            print(label,err,flush=True)
        tx,_=original('opening-ETH')
        outsider=tx['from']
        reject('stale-policy',word(tx,8,1),{},'InvalidState',screen.lab.CAP)
        reject('different-owner',{**tx,'from':actor},{},'Unauthorized',screen.lab.CAP)
        for name in screen.GAS[:4]:
            tx,ov=original(name)
            actual=int(proof['cases'][name]['settlement']['added_liquidity'])
            reject(name+'-minimum-plus-one',word(tx,4,actual+1),ov,'Slippage',screen.lab.CAP,True)
        tx,_=original('compound')
        reject('non-keeper',{**tx,'from':outsider},{},'Unauthorized',screen.CAP)
        tx,paused=original('consolidation')
        reject('unpaused',tx,{},'InvalidConfiguration',screen.CAP)
        reject('non-governor',{**tx,'from':outsider},paused,'Unauthorized',screen.CAP)
        reject('stale-custody',word(tx,1,1),paused,'InvalidConfiguration',screen.CAP)
        reject('wrong-checks',word(tx,2,0),paused,'InvalidConfiguration',screen.CAP)
        need(local.head()==h,'Anchor drift')
        record(out/'refusals.json',dict(controls=results,anchor=h['hash'],proof_sha256=args.sha256,
               public_transactions=0,production_approved=False))


if __name__=='__main__':
    cli=screen.parser()
    cli.add_argument('--capture',type=Path,required=True)
    cli.add_argument('--proof',type=Path,required=True)
    cli.add_argument('--sha256',required=True)
    run(cli.parse_args())
