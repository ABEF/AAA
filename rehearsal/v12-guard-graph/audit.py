"""Independently reconcile populated V12 rights and bounded trace outputs. Never resubmit."""
import gzip
import json
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
import screen
import population as lab
from maintenance import data, project
from measure import walk, selector, INTENTS, digest
from fixture import load, record, number, need
from bindings import sha
import rights
import cohort
import accounting


def merge(accounts,delta):
    out=dict(accounts)
    for addr,d in delta.items():
        need(addr in accounts and set(d)<={'stateDiff','balance','nonce'},'Account change')
        account=out[addr]=dict(accounts[addr])
        account['storage']=dict(account['storage'],**d.get('stateDiff',{}))
        if 'balance' in d:
            account['balance']=d['balance']
        if 'nonce' in d:
            account['nonce']=screen.nonce_value(d['nonce'])
    return out


def checks(local,ctx,accounts,ov,opened):
    result=rights.check(accounts,ctx,999+int(opened))
    royalty=cohort.check(accounts,ctx,opened)
    need(number(local.head()['timestamp'])>=royalty['cutoff'],'Opening cutoff')
    # Compare EVM getters for each tier, the last pre-cutoff activation and the
    # prospective entrant, for native currency and the final registered token.
    a=ctx['contracts']
    slots=accounts[a['royalties']]['storage']
    ids=ctx['ids']
    for i in [998,997,978,0,999]:
        token=ids[i]
        start=rights._get(slots,22,token)
        weight=rights._get(slots,20,token)
        target=0 if i==999 else weight+min(weight,max(0,1497-start+1))
        for asset in (0,number(a['currency_63'])):
            call=dict(to=a['royalties'],data=data('claimable(uint256,address)',token,asset),gas=hex(1_000_000))
            value=local.call('eth_call',call,'latest',ov)
            need(len(value)==66 and number(value)==target,'On-chain cohort value')
    return dict(holders=result,royalties=royalty,evm_royalty_views=10)


def maintain(local,ctx,before,after,trace,closed):
    a=ctx['contracts']
    def view(ov,k,sig,*args):
        call=dict(to=a[k],gas=hex(1_000_000),data=data(sig,*args))
        return accounting._words(local.call('eth_call',call,'latest',ov))
    def one(*args):
        v,=view(*args)
        return v
    def both(*args):
        return [one(ov,*args) for ov in (before,after)]
    bucket=one(before,'vault','bucketAt(uint256)',0)
    old,new=[view(ov,'vault','group(uint256)',bucket) for ov in (before,after)]
    main=old[1]
    other,residual=both('liquidity','secondaryId(uint256)',main)
    need(old[:2]==new[:2] and old[4:]==new[4:] and other and other!=main and
         residual==(0 if closed else other) and both('access','paused()')==[int(closed)]*2 and
         both('liquidity','activeSecondaryCount()')==[1,int(not closed)],'Custody, pause or geometry')
    if closed:
        need(both('portfolio_policy','enabled(bytes32)',old[0])==[1,0],'Residual mode')
    need(both('position_manager','ownerOf(uint256)',main)==[number(a['vault'])]*2 and
         both('position_manager','subscriber(uint256)',main)==[0,0],'Main custody')
    position=both('position_manager','getPositionLiquidity(uint256)',main)
    other_l=both('position_manager','getPositionLiquidity(uint256)',other)
    need(position[1]>position[0]>0 and other_l[0]>0 and
         other_l[1]==(0 if closed else other_l[0]),'Liquidity deltas')
    if not closed:
        need(both('position_manager','ownerOf(uint256)',other)==[number(a['vault'])]*2 and
             both('position_manager','subscriber(uint256)',other)==[0,0],'Residual custody')
    bounds=[view(ov,'liquidity','ticks(uint256)',main) for ov in (before,after)]
    need(bounds[0]==bounds[1] and 0<bounds[0][0]<bounds[0][1]<2**23,'Main ticks')
    spot=view(after,'state_view','getSlot0(bytes32)',old[0])[0]
    debt=accounting._amounts(tuple(map(accounting._sqrt,bounds[0])),spot,position[1]-position[0],True)
    increased,=[f for f in walk(trace) if f.get('to')==a['lp_position_executor'] and
                f['input'][:10]==selector('increase(bytes32,uint256,uint256,uint256,uint128,uint256)')]
    need(tuple(accounting._words(increased['output']))==debt,'Independent gross principal')
    ordered=sorted((l for f in walk(trace) for l in f.get('logs',[])),key=lambda l:number(l['index']))
    def events(signature):
        topic=digest(signature.encode())
        hits=[r for r in ordered if r['address']==a['vault'] and r['topics'][0]==topic]
        need(all(len(r['topics'])==2 and number(r['topics'][1])==bucket and
                 len(r['data'])==130 for r in hits),'Bucket or currency count')
        return [accounting._words(r['data']) for r in hits]
    first,later=events('FeesCollected(uint256,uint256,uint256)')
    prior=events('Compounded(uint256,uint256,uint256)')
    need(len(prior)==int(not closed),'Compound release')
    released=[0,0] if closed else prior[0]
    def tree(k):
        left,right=[view(ov,'rewards','allocationTree(uint256)',k) for ov in (before,after)]
        need(left[0]==right[0]>0,'Changed beneficiary weight')
        return [y-x for x,y in zip(left[1:],right[1:],strict=True)]
    individual,collective=tree(bucket),tree(0)
    for i,asset in enumerate((0,number(a['zzz']))):
        reward=both('rewards','liabilities(address)',asset)
        compound=both('fees','compoundBalance(uint256,address)',bucket,asset)
        burn=both('fees','buybackBalance(address)',asset)
        dust=both('fees','dust(uint256,address)',bucket,asset)
        units,carry=divmod(dust[0]+first[i],20)
        extra,remaining=divmod(carry+later[i],20)
        count=units+extra
        need(0<=dust[0]<20 and dust[1]==remaining and individual[i]==16*count and collective[i]==2*count and
             reward[1]-reward[0]==18*count and burn[1]-burn[0]==count and
             released[i]==(0 if closed else compound[0]+units) and
             compound[1]==compound[0]+count-released[i],'Reserve or fee discrepancy')
        sums=[]
        for j,ov in enumerate((before,after)):
            def cash(role):
                addr=a[role]
                if asset:
                    return one(ov,'zzz','balanceOf(address)',number(addr))
                if 'balance' in ov.get(addr,{}):
                    return number(ov[addr]['balance'])
                return number(local.call('eth_getBalance',addr,'latest'))
            need(cash('rewards')==reward[j] and cash('vault')==(old,new)[j][2+i] and
                 cash('fees')==one(ov,'fees','accounted(address)',asset)==burn[j]+compound[j]+dust[j] and
                 cash('lp_position_executor')==cash('liquidity')==0,'Unbacked funds')
            sums.append(sum(cash(r) for r in ('vault','pool_manager','position_manager','fees','rewards')))
        need(sums[0]==sums[1],'Principal conservation')
    executor=number(a['lp_position_executor'])
    need(one(after,'zzz','allowance(address,address)',executor,number(a['permit2']))==0 and
         view(after,'permit2','allowance(address,address,address)',executor,number(a['zzz']),
              number(a['position_manager']))[0]==0,'Approval residue')
    return dict(added_liquidity=str(position[1]-position[0]),gross_principal=list(map(str,debt)),
                secondary_remaining=str(other_l[1]),fee_checkpoints=[first,later],compound_released=released,
                individual_delta=individual,collective_delta=collective,backed_both_assets=True,
                approvals_reconciled=True,paused=closed)


def run(args):
    out=args.output.resolve()
    out.mkdir(exist_ok=False)
    ctx,info,accounts,node=screen.restart(args,out)
    gas=load(args.capture/'gas.json',args.sha256)
    need(gas['graph_sha256']==screen.GRAPH_SHA and gas['accounts_sha256']==screen.ACCOUNTS and
         [r['name'] for r in gas['cases']]==list(screen.GAS),'Capture identity')
    with node as local:
        actor,bucket,bounds=screen.verify(local,ctx,info)
        head=local.head()
        need(head['hash']==gas['anchor'],'Recheck exact block')
        pre=checks(local,ctx,accounts,{},False)
        record(out/'before.json',pre)
        print('Reconciled 999 incumbents and opening pool',flush=True)
        projections={}
        results={}
        for stats in [gas['pause_precondition'],*gas['cases']]:
            name=stats['name']
            need(name in (*screen.GAS,'pause') and name not in projections,'Call domain')
            with gzip.open(args.capture/('private-'+name+'.gz'),'rb') as f:
                raw=f.read(32<<20)
                need(not f.read(1) and sha(raw)==stats['capture_sha256'],'Capture hash')
            payload=json.loads(raw)
            tx,before,after,trace=[payload[k] for k in ('tx','before','after','calls')]
            expected='opening-ETH' if name.startswith('growth') else 'pause' if name=='consolidation' else None
            need(before==(projections[expected] if expected else {}) and
                 project(local,before,payload['diff'])==after and trace['input']==tx['data'] and
                 trace['from']==tx['from'] and trace['to']==tx['to'] and not trace.get('error'),
                 'Unexpected branch state')
            projections[name]=after
            if name=='pause':
                need(tx['from']==actor and tx['to']==ctx['contracts']['access'] and
                     tx['data']==data('setPaused(bool)',1),'Pause authority')
                continue
            entry=name in INTENTS
            cap,percent=(lab.CAP,120) if entry else (screen.CAP,125)
            need(stats['cap']==cap and (stats['estimate']*percent+99)//100==stats['padded']<=cap and
                 stats['trace_gas']==number(trace['gasUsed'])<=stats['padded'] and
                 stats['margin']==cap-stats['padded'],'Budget mismatch')
            if entry:
                source=load(args.cache/'cases-recovery-001'/name/'INTENT.json',INTENTS[name])['exact_submitted']
                need(tx==screen.entry_input(source),'Unexpected Entry input')
                result=accounting.audit_entry(local,ctx,before,after,tx,trace,ctx['ids'][0])
            else:
                need(tx['from']==actor and tx['to']==ctx['contracts']['compounder' if name=='compound'
                     else 'migration'],'Maintenance caller')
                result=maintain(local,ctx,before,after,trace,name=='consolidation')
            checked=checks(local,ctx,merge(accounts,after),after,entry)
            need(checked['holders']['incumbent_sha256']==pre['holders']['incumbent_sha256'] and
                 checked['royalties']['allocation_sha256']==pre['royalties']['allocation_sha256'],
                 'Changed incumbent or royalty rights')
            if not entry:
                need(pre==checked,'Maintenance changed holder records')
            results[name]=dict(settlement=result,**checked)
            record(out/(name+'.json'),results[name])
            print('Reconciled',name,flush=True)
        need(local.head()==head,'Call-only proof anchor')
        record(out/'accounting.json',dict(before=pre,cases=results,gas_sha256=args.sha256,production_approved=False))


if __name__=='__main__':
    cli=screen.parser()
    cli.add_argument('--capture',type=Path,required=True)
    cli.add_argument('--sha256',required=True)
    run(cli.parse_args())
