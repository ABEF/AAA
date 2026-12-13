"""Independent, call-only 24M maintenance screens on the retained 999-active predecessor."""
import argparse
from copy import deepcopy
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from fixture import Local, load, need, END, CONTEXT, verify_code, record, checked, number
from measure import bind, digest, walk, selector, LIVE, HEADS, verify_projection

CAP = 24_000_000
REQUEST = 'consolidateResidual((uint256,bytes32,uint8,int24,int24,bytes32,bool,uint128,uint128,uint128,uint256,bytes32),bool)'
ZERO = '0x'+'0'*64


def data(sig,*args):
    return selector(sig)+''.join(format(n % 2**256,'064x') for n in args)


def simulate(local, tx, overrides):
    start = local.head()
    full = {**tx, 'gas':hex(CAP)}
    estimate = number(local.call('eth_estimateGas',full,'latest',overrides))
    padded = (estimate*125+99)//100
    need(21000<=estimate<=padded<=CAP,'Maintenance budget with full 25 percent')
    full['gas'] = hex(padded)
    need(local.call('eth_call',full,'latest',overrides)=='0x','Padded execution')
    def trace(tracer,options):
        return local.call('debug_traceCall',full,'latest',dict(tracer=tracer, tracerConfig=options,
                          stateOverrides=overrides, timeout='45s'))
    calls = trace('callTracer',dict(withLog=True))
    diff = trace('prestateTracer',dict(diffMode=True))
    need(not calls.get('error') and calls.get('output','0x')=='0x' and local.head()==start,'Trace or head')
    return dict(estimate=estimate,padded=padded,margin=CAP-padded,trace_gas=number(calls['gasUsed'])),calls,diff


def project(local,overrides,diff):
    """Use only the trace's changes. Preserve unaffected slots, clear removed entries."""
    updated = deepcopy(overrides)
    need(set(diff)=={'pre','post'} and not set(diff['pre'])-set(diff['post']), 'Unexpected deletion')
    for who,post in diff['post'].items():
        pre = diff['pre'].get(who,{})
        need(set(post)<= {'storage','balance','nonce'}, 'Unexpected code delta')
        if 'code' in pre:
            expected = overrides.get(who,{}).get('code') or local.call('eth_getCode',who,'latest')
            need(expected==pre['code'], 'Trace predecessor code')
        item = updated.setdefault(who,{})
        changed = dict.fromkeys(pre.get('storage',{}),ZERO)
        changed.update(post.get('storage',{}))
        if changed:
            item.setdefault('stateDiff',{}).update(changed)
        for k in ('balance','nonce'):
            if k in post:
                item[k] = post[k]
    return updated


def screen(local,ctx,overrides,folder):
    a = ctx['contracts']
    ids = {k:number(v) for k,v in a.items()}
    head = local.head()
    now = number(head['timestamp'])
    need((number(head['number']),now,head['stateRoot'])==HEADS['opening-ZZZ'],'Same predecessor')
    def view(ov,k,sig,*values):
        raw = local.call('eth_call',dict(to=a[k],gas=hex(1_000_000),data=data(sig,*values)),'latest',ov)
        need(raw.startswith('0x') and len(raw)>2 and len(raw)%64==2,'Getter shape')
        return [number(raw[j:j+64]) for j in range(2,len(raw),64)]
    def val(ov,*args):
        single, = view(ov,*args)
        return single
    def before(*args):
        return val(overrides,*args)
    bucket = before('vault','bucketAt(uint256)',0)
    need(before('vault','bucketCount()')==1 and before('access','paused()')==0,'Single unpaused bucket')
    group = view(overrides,'vault','group(uint256)',bucket)
    pool, main = group[:2]
    residual = before('liquidity','secondaryId(uint256)',main)
    gov = before('access','governance()')
    actor = '0x'+format(gov,'040x')
    need(before('access','keepers(address)',gov)==1,'Historical fixture role')
    # This fixture combines roles. It proves execution cost, never role separation.
    lower, upper = view(overrides,'liquidity','ticks(uint256)',main)
    current = view(overrides,'state_view','getSlot0(bytes32)',pool)[1]
    need(0<lower<=current<upper<2**23 and main and residual and main!=residual,'Recorded active geometry')
    need(before('budget','compoundReady(uint256)',bucket)==1 and
         before('strategy','rangeUpdatePending(uint256)',bucket)==0 and
         view(overrides,'strategy','rebalanceCondition(uint256)',bucket)==[0,0],'Ordinary compound policy')
    shares = before('vault','bucketTotalShares(uint256)',bucket)
    liquidity = {}
    for position in (main,residual):
        need(before('position_manager','ownerOf(uint256)',position)==ids['vault'] and
             before('position_manager','subscriber(uint256)',position)==0,'Unexpected owner or subscriber')
        liquidity[position] = before('position_manager','getPositionLiquidity(uint256)',position)
        need(liquidity[position]>0,'Missing LP')

    def books(ov, group):
        rows = []
        for i,asset in enumerate((0,ids['zzz'])):
            def balance(role):
                if asset:
                    return val(ov,'zzz','balanceOf(address)',ids[role])
                addr = a[role]
                if 'balance' in ov.get(addr,{}):
                    return number(ov[addr]['balance'])
                return number(local.call('eth_getBalance',addr,'latest'))
            liability = val(ov,'rewards','liabilities(address)',asset)
            pending = val(ov,'fees','compoundBalance(uint256,address)',bucket,asset)
            burn = val(ov,'fees','buybackBalance(address)',asset)
            dust = val(ov,'fees','dust(uint256,address)',bucket,asset)
            need(balance('rewards')==liability and
                 balance('fees')==val(ov,'fees','accounted(address)',asset)==pending+burn+dust
                 and balance('vault')==group[2+i],'Ledger or idle backing')
            for role in ('liquidity','lp_position_executor'):
                need(balance(role)==0,'Transient balance')
            total = sum(balance(r) for r in ('vault','pool_manager','position_manager','rewards','fees'))
            rows.append((liability,pending,burn,dust,total))
        need(val(ov,'zzz','allowance(address,address)',ids['lp_position_executor'],ids['permit2'])==0 and
             view(ov,'permit2','allowance(address,address,address)',ids['lp_position_executor'],
                  ids['zzz'],ids['position_manager'])[0]==0,'Approval residue')
        return rows

    original = books(overrides,group)
    def audit(name, tx, state, closing):
        print('Checking',name,flush=True)
        result,calls,diff = simulate(local,tx,state)
        after = project(local,state,diff)
        updated = view(after,'vault','group(uint256)',bucket)
        need(updated[:2]==group[:2] and updated[4:]==group[4:] and
             val(after,'vault','bucketTotalShares(uint256)',bucket)==shares and
             val(after,'position_manager','ownerOf(uint256)',main)==ids['vault'] and
             val(after,'position_manager','subscriber(uint256)',main)==0 and
             view(after,'liquidity','ticks(uint256)',main)==[lower,upper],'Main, geometry or share drift')
        added = val(after,'position_manager','getPositionLiquidity(uint256)',main)-liquidity[main]
        need(added>0 and val(after,'access','paused()')==int(closing),'LP or pause')
        other = val(after,'liquidity','secondaryId(uint256)',main)
        need(other==(0 if closing else residual) and
             val(after,'liquidity','activeSecondaryCount()')==int(not closing) and
             val(after,'position_manager','getPositionLiquidity(uint256)',residual)==
             (0 if closing else liquidity[residual]),'Residual')
        if closing:
            need(val(after,'portfolio_policy','enabled(bytes32)',pool)==0,'Residual mode still enabled')
        rows = books(after,updated)
        # A balancing swap can earn new fees on the still-active main.
        # The second collection happens AFTER the compound reserve was taken.
        ordered = sorted((l for f in walk(calls) for l in f.get('logs',[])),
                         key=lambda l:number(l['index']))
        def amounts(role,sig):
            events = [l for l in ordered if l['address']==a[role] and l['topics'][0]==digest(sig.encode())]
            need(all(len(l['topics'])==2 and number(l['topics'][1])==bucket and
                     len(l['data'])==130 for l in events), 'Unexpected bucket or event shape')
            return [[number(l['data'][j:j+64]) for j in (2,66)] for l in events]
        harvests = amounts('vault','FeesCollected(uint256,uint256,uint256)')
        releases = amounts('vault','Compounded(uint256,uint256,uint256)')
        need(len(harvests)==2 and len(releases)==int(not closing),'Expected both fee barriers')
        released = [0,0] if closing else releases[0]
        for i,(old,new) in enumerate(zip(original,rows,strict=True)):
            units,dust = divmod(old[3]+harvests[0][i],20)
            if not closing:
                need(released[i]==old[1]+units,'Initial compound reserve and first harvest')
            later,remainder = divmod(dust+harvests[1][i],20)
            allocated = units+later
            need(new==(old[0]+18*allocated,old[1]+allocated-released[i],old[2]+allocated,
                       remainder,old[4]),'Reserve, holder or principal delta')
        increases = [f for f in walk(calls) if f.get('to')==a['lp_position_executor']
                     and f['input'][:10]==selector('increase(bytes32,uint256,uint256,uint256,uint128,uint256)')]
        need(len(increases)==1,'One main increase')
        debts = [f for f in walk(increases[0]) if f.get('from')==a['lp_position_executor']
                 and f.get('to')==a['lp_balance_math'] and
                 f['input'][:10]==selector('deploymentDebts(uint160,int24,int24,uint128)')]
        need(len(debts)==1 and debts[0]['output']==increases[0]['output'] and len(debts[0]['output'])==130,
             'Principal debt and balance discrepancy')
        result.update(name=name, added_liquidity=str(added), residual_after=other,
                      collections_raw=harvests, reserve_released_raw=released,
                      holder_liabilities_and_burn_reconciled=True, backing_and_allowances_checked=True,
                      gross_equals_spent=[str(number(debts[0]['output'][j:j+64])) for j in (2,66)])
        record(folder/(name+'.json'),result)
        print(name,result['estimate'],result['padded'],flush=True)
        return result

    compound = dict(to=a['compounder'],data=data('compound(uint256,uint128,uint256)',bucket,1,now+300))
    compound_result = audit('compound',{'from':actor,**compound},overrides,False)
    # Derive a paused fork from the successful governance action. Never
    # supply a guessed pause bit or override economic or permission checks.
    pause = {'from':actor,'to':a['access'],'data':data('setPaused(bool)',1)}
    _,_,change = simulate(local,pause,overrides)
    need(set(change['post'])=={actor,a['access']} and set(change['post'][actor])=={'nonce'}
         and set(change['post'][a['access']])=={'storage'} and
         len(change['post'][a['access']]['storage'])==1,'Unexpected pause effects')
    paused = project(local,overrides,change)
    need(val(paused,'access','paused()')==1 and val(paused,'access','governance()')==gov,'Pause result')
    custody = val(paused,'migration','consolidationCustodyHash(uint256)',bucket)
    review = number(digest(b'isolated V12 guarded residual consolidation, no execution'))
    encoded = data(REQUEST,bucket,custody,14,lower,upper,0,0,0,0,1,now+300,review,0)
    consolidated = audit('consolidation',{'from':actor,'to':a['migration'],'data':encoded},paused,True)
    need(local.head()==head,'Initial anchor drift')
    return dict(cases=[compound_result,consolidated], annual_or_live_fees=False,
                cap=CAP,padding_bps=2500, checks=14, forced=False,
                predecessor_root=END, original_active=999, subscriber_free_positions=2,
                basis='Q03 local direct callers, shared synthetic keeper/governance. Trace-derived pause and poststates.',
                public_transactions=0,deployment=False,sealing=False,production_approved=False)


def main(args):
    folder = args.output.resolve()
    folder.mkdir(exist_ok=False)
    ctx = load(args.cache/'population-002/CONTINUATION_CONTEXT.json',CONTEXT)
    overrides, pins = bind(args.comparison,ctx)
    original = args.predecessor.resolve()
    need(original.stat().st_size <= 32 << 20, 'Projection size')
    verify_projection(load(original, args.sha256))
    live = load(HERE.parents[1]/'evidence/v12-guard-dependencies-20261213/PINAX.json', LIVE)
    with Local(args.anvil.resolve(),original,folder/'node',HEADS['opening-ZZZ'][1]) as local:
        hashes = verify_code(local,ctx)
        need(set(hashes.values())=={v['runtime_keccak'] for v in live['runtimes'].values()},'Live code drift')
        result = screen(local,ctx,overrides,folder)
    result.update(bound_runtime_keccak=pins,dependencies=hashes)
    record(folder/'screen.json',result)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('anvil','cache','predecessor','comparison','output'):
        parser.add_argument('--'+key,type=Path,required=True)
    parser.add_argument('--sha256',required=True)
    main(parser.parse_args())
