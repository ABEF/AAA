"""Six cold eth_estimateGas + exact padded simulations against one guarded synthetic V12 graph."""
import argparse
import gzip
import json
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
import population as lab
import seed
from bindings import sha, need
from fixture import load, record, number
from measure import INTENTS, walk, selector
from maintenance import CAP, REQUEST, data, project, simulate

GRAPH_SHA = '21488fc1d671e5b973cf08c4241a1da66385cdd5381a1e8104925effadc8d888'
GENESIS_SHA = 'b27fa68cc969ec957d395f26143ed9c449eea94934ccd72a148341d746e7d37e'
ACCOUNTS = '54c191dc558962327ac8eedb418a4a948b822782ac4c4acfbbd0072f5ff827a8'
GAS = ('opening-ZZZ','opening-ETH','growth-ETH','growth-ZZZ','compound','consolidation')


def canonical(obj):
    return json.dumps(obj,sort_keys=True,separators=(',',':')).encode('ascii')


def state(args):
    ctx = load(args.cache/'population-002/CONTINUATION_CONTEXT.json',seed.CONTEXT)
    a = ctx['contracts']
    info = json.loads((args.population/'population.json').read_bytes())
    genesis = load(args.population/'private-genesis.json', GENESIS_SHA)
    accounts = load(args.population/'private-accounts.json', ACCOUNTS)
    need(info['accounts_sha256']==ACCOUNTS and info['timestamp']==lab.FINAL_TIME,'Workload')
    specs = load(seed.HERE/'graph.json',seed.GRAPH)['instances']
    graph = {k:[a[k],sha(bytes.fromhex(accounts[a[k]]['code'][2:]))] for k in specs}
    need(sha(canonical(graph))==GRAPH_SHA,'Complete graph identity')
    for addr,row in accounts.items():
        if addr in genesis['alloc']:
            need(row['code']==genesis['alloc'][addr]['code'],'Unexpected code change')
        else:
            need(row['code']=='0x','New contract in fixture')
    return ctx, info, genesis, accounts


def restart(args,out):
    ctx, info, genesis, accounts=state(args)
    alloc={addr:{**v,'nonce':hex(v['nonce'])} for addr,v in accounts.items()}
    snapshot=out/'private-current.json'
    genesis.update(alloc=alloc,timestamp=hex(lab.FINAL_TIME-1),baseFeePerGas='0x7')
    record(snapshot,genesis)
    local=lab.Lab(args.anvil,snapshot,out/'node',lab.FINAL_TIME-1)
    return ctx, info, accounts, local


def verify(local,ctx,info):
    # A --init genesis header alone may expose a placeholder state root.
    # Require a fresh empty block with the identical account trie and timestamp.
    local.call('evm_setNextBlockTimestamp',lab.FINAL_TIME)
    local.call('evm_mine')
    local.reconstruct=False
    h=local.head()
    need(h['stateRoot']==info['state_root'] and number(h['timestamp'])==lab.FINAL_TIME and
         h['transactions']==[], 'Restored account root or timestamp mismatch')
    need(lab.identities(local,ctx,info['runtime_keccak'])==info['external'],'Live fixture identity')
    a=ctx['contracts']
    rd=lambda *args:lab.read(local,ctx,*args)
    need(rd('nft','mintedCount()')==1000 and rd('membership','totalEligible()')==
         rd('royalties','activationCount()')==999 and rd('vault','bucketCount()')==1,'Population')
    bucket=rd('vault','bucketAt(uint256)',0)
    def words(role,sig,*values):
        raw=local.call('eth_call',dict(to=a[role],data=data(sig,*values)),'latest')
        return [number(raw[j:j+64]) for j in range(2,len(raw),64)]
    pool,main=words('vault','group(uint256)',bucket)[:2]
    secondary=rd('liquidity','secondaryId(uint256)',main)
    for position in (main,secondary):
        need(position and rd('position_manager','getPositionLiquidity(uint256)',position)>0 and
             rd('position_manager','ownerOf(uint256)',position)==number(a['vault']) and
             rd('position_manager','subscriber(uint256)',position)==0,'LP owner, subscriber or liquidity')
    bounds=words('liquidity','ticks(uint256)',main)
    spot=words('state_view','getSlot0(bytes32)',pool)[1]
    actor=rd('access','governance()')
    need(0<bounds[0]<=spot<bounds[1]<2**23 and main!=secondary and rd('access','keepers(address)',actor)==1
         and rd('budget','compoundReady(uint256)',bucket)==1 and
         rd('strategy','rangeUpdatePending(uint256)',bucket)==0 and
         words('strategy','rebalanceCondition(uint256)',bucket)==[0,0],'Ordinary compound readiness')
    return '0x'+format(actor,'040x'),bucket,bounds


def entry(local,tx,state):
    cap=lab.CAP
    call={**tx,'gas':hex(cap)}
    est=number(local.call('eth_estimateGas',call,'latest',state))
    padded=(est*120+99)//100
    need(21000<=est<=padded<=cap,'Entry budget with full 20 percent')
    call['gas']=hex(padded)
    need(local.call('eth_call',call,'latest',state)=='0x','Padded entry')
    def trace(tracer,options):
        return local.call('debug_traceCall',call,'latest',dict(tracer=tracer,tracerConfig=options,
                          stateOverrides=state,timeout='45s'))
    calls=trace('callTracer',dict(withLog=True))
    diff=trace('prestateTracer',dict(diffMode=True))
    need(not calls.get('error') and calls.get('output','0x')=='0x','Entry trace')
    return dict(estimate=est,padded=padded,margin=cap-padded,trace_gas=number(calls['gasUsed'])),calls,diff


def save(local,out,name,tx,overrides,ctx):
    print('Measuring',name,flush=True)
    stats,calls,diff=(entry if name in INTENTS else simulate)(local,tx,overrides)
    projected=project(local,overrides,diff)
    payload=canonical(dict(tx=tx,before=overrides,after=projected,calls=calls,diff=diff))
    with (out/('private-'+name+'.gz')).open('xb') as f:
        f.write(gzip.compress(payload,compresslevel=2,mtime=0))
    if name!='pause':
        a=ctx['contracts']
        hits=[f for f in walk(calls) if f.get('to')==a['lp_position_executor'] and
              f['input'][:10]==selector('increase(bytes32,uint256,uint256,uint256,uint128,uint256)')]
        need(len(hits)==1 and hits[0]['from']==a['liquidity'],'Existing LP increase')
        debts=[c for c in walk(hits[0]) if c.get('to')==a['lp_balance_math'] and
               c['from']==a['lp_position_executor'] and
               c['input'][:10]==selector('deploymentDebts(uint160,int24,int24,uint128)')]
        need(len(debts)==1 and hits[0]['output']==debts[0]['output'] and len(debts[0]['output'])==130,
             'Both gross debts vs measured amounts')
    stats.update(name=name,capture_sha256=sha(payload),padding_bps=2000 if name in INTENTS else 2500,
                 cap=lab.CAP if name in INTENTS else CAP)
    record(out/(name+'.json'),stats)
    print(name,stats['estimate'],stats['padded'],flush=True)
    return projected,stats


def entry_input(src):
    # The four archived calls came from blocks up to five seconds apart.
    # Give each NEW review the same 600-second lifetime at our shared timestamp.
    tx={k:src[k] for k in ('from','to','data','value')}
    start=10+64*5
    raw=tx['data']
    need(len(raw)==10+9*64 and lab.FINAL_TIME+600<=number(raw[start:start+64])<=lab.FINAL_TIME+605,
         'Unexpected historical deadline')
    tx['data']=raw[:start]+format(lab.FINAL_TIME+600,'064x')+raw[start+64:]
    return tx


def previous(folder,out,name,tx):
    # Optional reuse is limited to the exact two 600-second activations on this state.
    pin={'opening-ZZZ':'a30465309286fef077212e5d551ed5b1fa469910457ba43b0fc4d778b096b873',
         'opening-ETH':'9f535d4438e167435f9656e2e5bc2b7419430f39a61096a28c3e574560bf0385'}
    row=load(folder/(name+'.json'),pin[name])
    filename='private-'+name+'.gz'
    with gzip.open(folder/filename,'rb') as f:
        raw=f.read(32<<20)
        need(not f.read(1) and sha(raw)==row['capture_sha256'],'Prior capture')
    body=json.loads(raw)
    need(body['tx']==tx and body['before']=={},'Prior caller or prestate')
    with (out/filename).open('xb') as f:
        f.write(gzip.compress(raw,compresslevel=2,mtime=0))
    record(out/(name+'.json'),row)
    return body['after'],row


def nonce_value(value):
    # Anvil's prestate tracer returns a JSON number, RPC quantities use hex.
    if type(value) is int and 0<=value<2**64:
        return value
    need(type(value) is str and hex(number(value))==value and number(value)<2**64,'Bad nonce')
    return number(value)


def screen(args):
    out=args.output.resolve()
    out.mkdir(exist_ok=False)
    ctx,info,_,node=restart(args,out)
    a=ctx['contracts']
    with node as local:
        ctrl,bucket,bounds=verify(local,ctx,info)
        head=local.head()
        deadline=lab.FINAL_TIME+300
        results=[]
        growth=None
        for name in GAS[:4]:
            src=load(args.cache/'cases-recovery-001'/name/'INTENT.json',INTENTS[name])['exact_submitted']
            tx=entry_input(src)
            pre=growth if name.startswith('growth') else {}
            nonce=pre[src['from']]['nonce'] if pre else local.call('eth_getTransactionCount',src['from'],'latest')
            need(nonce_value(src['nonce'])==nonce_value(nonce) and src['to']==a['activation_entry'] and
                 tx['data'].startswith('0x6169e438'),'Entry authorization context')
            if name.startswith('opening') and args.first:
                after,result=previous(args.first,out,name,tx)
            else:
                after,result=save(local,out,name,tx,pre,ctx)
            if name=='opening-ETH':
                growth=after
            results.append(result)
        def action(role,encoded):
            return {'from':ctrl,'to':a[role],'data':encoded}
        compound=action('compounder',data('compound(uint256,uint128,uint256)',bucket,1,deadline))
        _,result=save(local,out,'compound',compound,{},ctx)
        results.append(result)
        pause=action('access',data('setPaused(bool)',1))
        paused,pause_row=save(local,out,'pause',pause,{},ctx)
        need(set(paused)=={a['access'],ctrl} and set(paused[ctrl])=={'nonce'} and
             set(paused[a['access']])=={'stateDiff'} and len(paused[a['access']]['stateDiff'])==1,
             'Pause transition')
        view=dict(to=a['migration'],data=data('consolidationCustodyHash(uint256)',bucket))
        custody=number(local.call('eth_call',view,'latest',paused))
        review=number(lab.digest(b'Guarded full V12 synthetic consolidation only'))
        call=action('migration',data(REQUEST,bucket,custody,14,*bounds,0,0,0,0,1,deadline,review,0))
        _,result=save(local,out,'consolidation',call,paused,ctx)
        results.append(result)
        need(local.head()==head,'Anchor drift')
        record(out/'gas.json',dict(cases=results,pause_precondition=pause_row,anchor=head['hash'],
               source_state_root=info['state_root'],reloaded_root=head['stateRoot'],accounts_sha256=ACCOUNTS,
               graph_sha256=GRAPH_SHA,public_transactions=0,deployment=False,sealing=False,
               both_activation_captures_reused=bool(args.first),entry_lifetime_seconds=600,
               measured_submissions=0,production_approved=False))


def parser():
    cli=argparse.ArgumentParser(description=__doc__)
    for name in ('cache','population','output','anvil'):
        cli.add_argument('--'+name,required=True,type=Path)
    return cli


if __name__=='__main__':
    cli=parser()
    cli.add_argument('--first',type=Path)
    screen(cli.parse_args())
