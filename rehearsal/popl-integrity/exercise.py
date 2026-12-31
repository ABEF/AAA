"""One private graph per run. No remote endpoints or transaction RPC methods."""
from pathlib import Path
import sys
HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'popl-integration'))
from bundle import admit, need, sources
capsule = Path(sys.argv.pop()).resolve(strict=True)
release = admit(capsule)
import keeper, zzz_ops, frontend_api, indexer
sys.path.insert(0,str(HERE.parent/'v12-continuity'))
from series import (Sequence, CONF, STAMP, DAY, screen, prices, rebalance,
                    number, project, accounting, rights, hash_rows, merge)
from journey import move, request
from session import address, digest

def run(fn):
    args=screen.parser().parse_args()
    args.output.mkdir(exist_ok=False)
    ctx,info,accounts,lab=screen.restart(args,args.output)
    with lab as node:
        s=Sequence(node,ctx,info,accounts,args.output)
        s.stamp=STAMP
        s.results['release']=release
        fn(s)
        sources(capsule)
        head=node.head()
        need(head['stateRoot']==s.head['stateRoot'] and not node.reconstruct,'Root drift')
        s.head=head
        s.done()
