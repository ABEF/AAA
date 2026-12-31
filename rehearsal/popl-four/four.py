"""One chain of guarded call projections; restart from exact private checkpoints only."""
from pathlib import Path
import json
import sys
from contextlib import contextmanager

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent/k) for k in ('popl-integration','popl-integrity','v12-continuity')]
from bundle import admit, sources, need, sha
capsule=Path(sys.argv.pop()).resolve(strict=True)
release=admit(capsule)
import keeper, zzz_ops, frontend_api, indexer
from series import Sequence, screen, rights, STAMP, DAY, number, project, accounting, merge, hash_rows, record
from session import walk, selector, address, digest
from staggered import Cohorts
from journey import request, components, move
from terminal import principal
from timing import mode, prices
from closing_fees import crosses
from timing import rebalance
from authority import CONFIGURE
from markets import INIT
# The existing bucket harness admits its capsule at import too.
sys.argv.append(str(capsule))
import buckets
sys.path.insert(0,str(HERE.parent/'v12-lp-oracle'))
from oracle import Ledger


def material(s):
    base=dict(s.accounts)
    for who in set(s.state)-set(base):
        need(set(s.state[who])<={'balance','nonce'} and
             s.node.call('eth_getCode',who,'latest')=='0x' and
             number(s.node.call('eth_getBalance',who,'latest'))==0,'Unmodeled account')
        base[who]=dict(balance='0x0',nonce=0,code='0x',storage={})
    return merge(base,s.state)


def checkpoint(s,label):
    need(s.node.head()==s.head and not s.node.reconstruct,'Unexpected mutation')
    rows=material(s)
    obj=dict(accounts=rows,stamp=s.stamp,book=s.book,origin=s.origin,costs=s.costs,
             rejected=s.rejections,results=s.results,release=release)
    path=s.folder/('private-'+label+'.json')
    record(path,obj)
    print(label,sha(path),len(s.costs),flush=True)
    return obj


def resume(folder,label,expected):
    obj=screen.load(folder/('private-'+label+'.json'),expected)
    need(obj['release']==release,'Wrong assembly')
    return obj


@contextmanager
def project_at(args,seed,label):
    ctx,info,g,_=screen.state(args)
    out=args.output
    path=out/('private-genesis-'+label+'.json')
    stamp=seed['stamp']
    g.update(alloc={k:{**row,'nonce':hex(row['nonce'])} for k,row in seed['accounts'].items()},
             timestamp=hex(stamp-1),baseFeePerGas='0x7')
    record(path,g)
    with screen.lab.Lab(args.anvil,path,out/label,stamp-1) as node:
        class View(Sequence):
            def advance(self,elapsed,refresh=True):
                super().advance(elapsed,refresh)
                self.head=self.node.head()
        s=View.__new__(View)
        node.call('evm_setNextBlockTimestamp',stamp)
        node.call('evm_mine')
        node.reconstruct=False
        s.head=node.head()
        need(not s.head['transactions'] and number(s.head['timestamp'])==stamp,'Wrong local anchor')
        s.ctx,s.ids,s.a,s.node,s.folder=ctx,ctx['ids'],ctx['contracts'],node,out
        s.stamp,s.until,s.accounts,s.state=stamp,stamp+300,seed['accounts'],{}
        s.book,s.origin,s.costs,s.rejections,s.results=[seed[k] for k in ('book','origin','costs','rejected','results')]
        s.gov=address(s.one('access','governance()'))
        s.other=ctx['extra']['entrant']
        s.legs=0,number(s.a['zzz'])
        s.pool=s.one('pools','contributionPool()')
        need(s.one('nft','mintedCount()')==s.book['minted'] and
             s.one('membership','totalEligible()')==len(s.book['entries']),'Changed prefix')
        if s.book['keys']:
            s.bucket=s.book['keys'][0]
            s.main=s.group_now()[1]
            s.residual=s.one('liquidity','secondaryId(uint256)',s.main) if s.main else 0
        yield s
        need(node.head()==s.head and not node.reconstruct,'Node head drift')
        sources(capsule)


def mint(args):
    ctx,info,g,_=screen.state(args)
    out=args.output
    jobs=list(screen.lab.jobs(args.cache))
    with screen.lab.Lab(args.anvil,args.population/'private-genesis.json',out/'initial',
                        number(g['timestamp'])) as node:
        # Same sealed synthetic input as the sparse controlled fixture; no initialization transaction.
        s=Cohorts(node,ctx,info,out,None)
        s.accounts={a:{**row,'nonce':number(row['nonce'])} for a,row in g['alloc'].items()}
        s.ids=ctx['ids']
        s.book=dict(entries={},keys=[],minted=10)
        seed=checkpoint(s,'first')
    for start in range(3,103,25):
        with project_at(args,seed,'mints'+str(start)) as s:
            for i in range(start,start+25):
                raw=jobs[i][3]
                need(raw['to']==s.a['seadrop'] and raw['data'][:10]=='0x161ac21f' and
                     raw['from']==(s.gov if i<102 else s.other),'Mint identity')
                tx={k:raw[k] for k in ('to','from','data','value')}
                s.step('project mint',tx)
                s.book['minted']+=10 if i<=100 else (9 if i==101 else 1)
            need(s.one('nft','mintedCount()')==s.book['minted'],'Mint supply')
            seed=checkpoint(s,'through'+str(start+24))
    store=seed['accounts'][s.a['nft']]['storage']
    order=rights._order()
    for i,token in enumerate(ctx['ids']):
        need(rights._get(store,12,i+1)==token and rights._get(store,11,token)==i+1 and
             rights._get(store,14,token)==1+order[i] and
             rights._get(store,2,token)==number(s.other if i==999 else s.gov),'Artwork or holder')
    print('1000 dormant identities and artwork assignments verified')


def cli():
    p=screen.parser()
    p.add_argument('--prefix',type=Path)
    p.add_argument('--compiler',type=Path)
    args=p.parse_args()
    args.output.mkdir(exist_ok=False)
    return args

if __name__=='__main__':mint(cli())
