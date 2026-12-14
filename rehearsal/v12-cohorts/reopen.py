"""Resume the exact final single-main portfolio for the opposite market direction."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from cohorts import (Books, screen, need, STAMP, DAY, hash_rows, prices, mode,
                     move, crosses)

PREFIX = '51f5daea67ebb0013ef56c6a9265176fc3b79cab731fc3e0a2df2a5979b7246c'


def resume(s, path):
    snap = screen.load(path,PREFIX)
    s.start()
    s.advance(snap['stamp']-STAMP,False)
    s.state,s.active,s.results=snap['overlay'],snap['active'],snap['album']
    s.costs,s.entries,s.series=snap['costs'],snap['entries'],snap['positions']
    s.maintenance,s.rejections=snap['upkeep'],snap['refusals']
    s.events_private=snap['events']
    s.results['snapshots']['final']=PREFIX
    s.last_rights=s.full_rights()
    s.current=s.legs_now()
    s.visited=set(snap['visited'])
    need(s.last_rights==snap['rights'] and s.active==1000 and
         s.current==tuple(s.series[-1]['ids'])==(7,) and s.spot()==int(s.series[-1]['sqrt_x96'])
         and s.stamp==STAMP+7*DAY and not s.one('portfolio_policy','enabled(bytes32)',s.pool),
         'Single-main checkpoint')
    s.origin.update(prefix_sha256=PREFIX,prior_cost_rows=len(s.costs),calls_scope='Resumed instance only')


def reopen(s):
    s.snapshot()
    before=s.state[s.a['royalties']]
    offset=len(s.events_private)
    s.step('enable second time',mode(s,1))
    move(s,9,2,2)
    s.upkeep('replace',2)
    s.main,s.residual=s.current
    s.advance(10*DAY)
    crosses(s)
    prices(s,s.spot())
    s.upkeep('harvest')
    need(min(map(int,s.maintenance[-1]['receipts'][0]))>0,'Expected both receipts')
    need(s.state[s.a['royalties']]==before and
         all(log['address']!=s.a['royalties'] for v in s.events_private[offset:] for log in v['logs']),
         'Unexpected royalty change')
    s.save('reopened')
    s.results['lp_events_sha256']=hash_rows(s.events_private)
    s.results['lp_backing_sha256']=hash_rows(s.snapshot())


if __name__=='__main__':
    cli=screen.parser()
    cli.add_argument('--prefix',type=Path,required=True)
    args=cli.parse_args()
    args.output.mkdir(exist_ok=False)
    ctx,info,accounts,owned=screen.restart(args,args.output)
    with owned as node:
        s=Books(node,ctx,info,accounts,args.output)
        resume(s,args.prefix)
        reopen(s)
        s.finish()
