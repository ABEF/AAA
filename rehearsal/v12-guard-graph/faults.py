"""Fault/recovery branches on the same populated V12 state. No measured submissions."""
from pathlib import Path
import sys
import json

sys.path.insert(0,str(Path(__file__).resolve().parent))
import audit
from audit import accounting, screen, lab, project, data, merge, walk, need, rights
from fixture import load, record, number
from measure import INTENTS, digest
from maintenance import simulate
from seed import hx


def run(args):
    out=args.output.resolve()
    out.mkdir(exist_ok=False)
    ctx,info,accounts,node=screen.restart(args,out)
    a=ctx['contracts']
    currencies=[a['currency_'+str(i)] for i in range(64)]
    ros=a['royalties']
    member=ctx['ids'][-1]
    prior=load(args.proof,args.sha256)
    need(prior['gas_sha256']=='f08a833c53bd536027940b44a51eb7c2636712887ac4c9051821d1e53a74b679',
         'Different healthy comparison')
    results=[]
    with node as local:
        actor,_,_=screen.verify(local,ctx,info)
        head=local.head()
        for faults,asset in [(1,'ZZZ'),(64,'ETH')]:
            failed=currencies[-faults:]
            # Only toggle the synthetic ERC20s' failingReader field (slot 5).
            # All protocol mutations below derive from successful trace results.
            ov={addr:{'stateDiff':{hx(5):hx(number(ros))}} for addr in failed}
            for addr in failed:
                c=dict(to=addr,data=data('failingReader()'))
                need(number(local.call('eth_call',c,'latest',ov))==number(ros),'Mock failure scope')
            trials=[]
            for name in ['opening-'+asset]+(['growth-ETH'] if faults==64 else []):
                src=load(args.cache/'cases-recovery-001'/name/'INTENT.json',INTENTS[name])['exact_submitted']
                tx=screen.entry_input(src)
                stats,calls,delta=screen.entry(local,tx,ov)
                after=project(local,ov,delta)
                events=[l['topics'][1:] for f in walk(calls) for l in f.get('logs',[])
                        if l['address']==ros and l['topics'][0]==digest(b'RoyaltyAssetDeferred(uint256,address)')]
                expected=[] if name.startswith('growth') else [[hx(member),hx(number(k))] for k in failed]
                need(events==expected,'Unexpected deferred eligibility')
                proof=accounting.audit_entry(local,ctx,ov,after,tx,calls,ctx['ids'][0])
                check=prior['cases'][name]
                need(proof==check['settlement'],'Fault changed LP accounting')
                state=merge(accounts,after)
                need(rights.check(state,ctx,1000)==check['holders'],'Fault changed shares or NFT rights')
                slots=state[ros]['storage']
                for addr in ['0x0']+currencies:
                    k=number(addr)
                    held=2996 if addr in failed else 0
                    need(rights._get(slots,17,k)==held and rights._get(slots,23,k)==2996-held and
                         rights._get(slots,24,k)==0 and
                         rights._get(slots,16,k)&65535==(999 if held else 1000),'Lost receipt or enrollment')
                trials.append(dict(name=name,deferred=len(events),cap=lab.CAP,padding_bps=2000,**stats))
                print(faults,name,stats['padded'],flush=True)
                ov=after
            for addr in failed:
                need(ov[addr]=={'stateDiff':{hx(5):hx(number(ros))}},'Unintended currency changes')
                del ov[addr]
            # Sync previously failed currencies after reads recover. Preserve all
            # accounting and enrollment deltas from activation/growth.
            tx={'from':actor,'to':ros,'data':data('syncAll()')}
            stats,_,delta=simulate(local,tx,ov)
            recovered=project(local,ov,delta)
            actual=audit.checks(local,ctx,merge(accounts,recovered),recovered,True)
            need(actual['royalties']==check['royalties'] and actual['holders']==check['holders'],
                 'Recovery changed cohort, debt or backing')
            item=dict(failed_assets=faults,entry=trials,sync_all=dict(**stats,cap=screen.CAP,padding_bps=2500),
                      opening_rights_sha256=actual['royalties']['allocation_sha256'],
                      rights_sha256=actual['holders']['rights_sha256'],unchanged_lp_settlement=True)
            record(out/('fault-'+str(faults)+'.json'),item)
            results.append(item)
            print(faults,'reconciled',stats['padded'],flush=True)
        need(local.head()==head,'Anchor drift')
        record(out/'faults.json',dict(healthy_sha256=args.sha256,anchor=head['hash'],results=results,
                   production_approved=False,transactions_submitted=0))


if __name__=='__main__':
    cli=screen.parser()
    cli.add_argument('--proof',type=Path,required=True)
    cli.add_argument('--sha256',required=True)
    run(cli.parse_args())
