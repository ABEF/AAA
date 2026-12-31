"""Production summary accumulator over known ownership. Separate from card and log replay."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from views import VIEWS, cli, project_at, resume, need, owner, claim_config, Projection, snapshot, record, sha
from frontend_api.portfolio import _summary_assets, _accumulate


def run(args):
    for sub,label,phase,cursor,digest in VIEWS:
        obj=resume(args.prefix.parent/sub,label,digest)
        with project_at(args,obj,'summary_'+label) as s:
            cfg,_=claim_config(s)
            cfg['assets']=cfg['assets'][:3]
            p=Projection(cfg,snapshot(s),clock=lambda:s.stamp)
            header,_,block=p._snapshot()
            life=p._verify_deployment(block)
            state,lp,royalties=_summary_assets(p,block,header)
            ids=sorted(token for i,token in enumerate(s.ids,1) if owner(s,i)==s.other)
            need(len(ids)<=16 and life['lp_exit_phase_code']==phase and len(lp)==len(royalties)==2,'State')
            _accumulate(p,s.other,ids,block,life,state,minted_count=1000)
            need(state['eth_ok'] and state['royalties_open'],'Actual native amounts unavailable')
            result=dict(token_ids=list(map(str,ids)),anchor=header['hash'],configuration=p.identity,
                        summary=dict(lp_usd_18=str(state['total_lp']) if state['lp_ok'] else None,
                                     claimable_eth_wei=str(state['total_eth'])))
        path=args.output/('private-'+label+'.json')
        record(path,result)
        print(label,len(ids),sha(path),flush=True)

if __name__=='__main__':run(cli())
