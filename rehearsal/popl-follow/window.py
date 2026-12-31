"""Exercise late inclusion across a live adjustment decision in the guarded call-only graph."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'popl-integration'))
from bundle import admit, sources, need
root = Path(sys.argv.pop()).resolve(strict=True)
release = admit(root)
import keeper, zzz_ops, frontend_api, indexer
sys.path.insert(0,str(HERE.parent/'v12-continuity'))
from series import CONF, Sequence, STAMP, DAY, screen, observe, rebalance
from journey import move


def exercise(s):
    s.start()
    move(s,1,1,1)
    first = DAY
    out = []
    before = s.group_now()
    for tick in (0,300,600,901,1141,1381,1501):
        if tick:
            s.advance(DAY+tick)
        if tick==901:
            need(not s.one(CONF,'ready(uint256)',s.bucket), 'Accepted aged confirmation')
            s.reject('delayed beyond valid window',rebalance(s),'InvalidState')
            first = DAY+tick
        ready, row = observe(s)
        expected = int(DAY+tick-first>=600)
        need(ready==[expected] and row[1:]==[STAMP+first,s.stamp,1] and row[0] and
             s.one(CONF,'ready(uint256)',s.bucket)==expected and s.group_now()==before,
             'Bad inclusion boundary or principal changed')
        out.append(dict(second=tick,window_start=first-DAY,eligible=bool(expected)))
    # The source delay is separate from contract eligibility. Renew during
    # a long draw, then simulate actual replacement at its intended end.
    s.advance(DAY+1741)
    r, row = observe(s)
    need(r==[1] and row[1:]==[STAMP+first,s.stamp,1],'Lost renewed window')
    s.advance(DAY+1801)
    s.upkeep('replace',1)
    need(s.group_now()[1]!=before[1] and s.last_rights==s.full_rights(),'Principal mismatch')
    s.results.update(release=release,samples=out,renewal=1741,adjustment=1801,
                     scope='Synthetic market. Empty local time blocks and read-only state projections.')
    sources(root)
    s.finish()


if __name__=='__main__':
    args=screen.parser().parse_args()
    args.output.mkdir(exist_ok=False)
    ctx,info,accounts,lab=screen.restart(args,args.output)
    with lab as node:
        exercise(Sequence(node,ctx,info,accounts,args.output))
