"""One combined card with all descriptors under one actual transport budget."""
import json,sys,tempfile
from pathlib import Path
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'popl-integration'))
from bundle import admit,need,sources

def run(root,output):
    admit(root)
    sys.path.insert(0,str(here.parent/'v12-backend'))
    import rpc
    from run import build_prefix
    from frontend_api.service import Projection
    from frontend_api.wallet_transport import transport
    from zzz_ops.work_budget import request_scope,Budget
    output.mkdir()
    with rpc.serve(output,distinct=True) as lab:
        build_prefix(lab,output)
        parent=Projection(lab.config,_prepare_checkpoint_admission=True)
        p=Projection(lab.config,_checkpoint_admission=parent.earnings_history.checkpoint.worker_admission())
        lab.finalize()
        token=sorted(lab.owners)[0]
        budget=Budget()
        with request_scope(budget),transport(p):
            card=p.card_at(token,99,lab.history.hash(99))
        sources(root)
        need(card['owner']==card['card_earnings']['owner']==lab.owners[token] and
             not lab.errors and lab.dropped and len(card['card_earnings']['all_time'])==66,'card mismatch')
        info=dict(logical=1024-budget.calls,posts=lab.posts,batches=lab.batches,calls=dict(lab.calls),
                  pairs={','.join(k):n for k,n in lab.anchor_pairs.items()},
                  size=len(json.dumps(card,separators=(',',':'))))
        print(info)
        (output/'cost.json').write_text(json.dumps(info))
if __name__=='__main__':
    run(Path(sys.argv[1]).resolve(),Path(sys.argv[2]).resolve())
