"""Sampled trigger around actual rounded bounds on the guarded graph. No direct pool edits."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import math
from contextlib import contextmanager
from session import run, need, rights, number, screen, record, hash_rows, digest, hx, accounting
from maximum import generated
from authority import CONFIGURE
from fixture import PLAN

CONF='rebalance_confirmation'


def mode(s,on):
    return s.tx(s.gov,'portfolio_policy','setMode(bytes32,bool,bytes32)',s.pool,on,
                number(digest(b'isolated portfolio geometry')))


def rebalance(s):
    return s.tx(s.gov,'vault','rebalance(uint256,uint128,uint256)',s.bucket,1,s.until)


def checkpoint(s,name):
    record(s.folder/('private-'+name+'.json'),s.state)
    return screen.sha((s.folder/('private-'+name+'.json')).read_bytes())


def narrow(s):
    v,g=s.one,s.get
    c=g('pools','accounting(bytes32)',s.pool)
    need(c[7]==5000 and c[11]==43200 and v('portfolio_policy','enabled(bytes32)',s.pool) and
         v('strategy','rangeOrientation(bytes32)',s.pool)==1,'Original width or orientation')
    s.reject('in range without pending change',rebalance(s),'InvalidState')
    s.step('disable residual',mode(s,0))
    c[7]=2500
    s.step('narrow width',s.tx(s.gov,'pools',CONFIGURE,*c))
    need(v(CONF,'ready(uint256)',s.bucket)==1 and
         v('liquidity','secondaryId(uint256)',s.main)==s.residual,'Change moved funds before adjustment')
    s.step('two to one',rebalance(s))
    now=g('vault','group(uint256)',s.bucket)
    need(now[1] not in (0,s.main,s.residual) and now[6]==number(s.head['timestamp']) and
         not v('liquidity','activeSecondaryCount()') and
         all(not v('position_manager','getPositionLiquidity(uint256)',pos) for pos in (s.main,s.residual))
         and not v('strategy','rangeUpdatePending(uint256)',s.bucket),'Replacement mismatch')
    saved=s.state
    s.step('enable during cooldown',mode(s,1))
    need(not v(CONF,'ready(uint256)',s.bucket) and v('portfolio_policy','configurationPending(uint256)',s.bucket),
         'Pending width/mode bypassed cooldown')
    s.reject('early pending replacement',rebalance(s),'InvalidState')
    s.state=saved
    s.results['new_width_bps']=c[7]
    s.results['merged_sha256']=checkpoint(s,'merged')


@contextmanager
def at(s,offset,tag):
    """Use a fresh private clock, preserving every accumulated call-only diff."""
    old,until=s.node,s.until
    stamp=number(s.head['timestamp'])+offset
    path=s.folder/('private-'+tag+'.json')
    record(path,dict(generated(s),timestamp=hex(stamp)))
    with screen.lab.Lab(old.binary,path,s.folder/tag,stamp) as node:
        node.reconstruct=False
        s.node=node
        s.until=stamp+300
        head=node.head()
        try:
            need(number(head['timestamp'])==stamp,'Scenario time')
            yield
            need(node.head()==head,'Scenario head drift')
        finally:
            s.node,s.until=old,until


def step_price(s,side):
    # Use the actual rounded edge and ZZZ in ETH, including nearest spacing.
    p=s.get('vault','group(uint256)',s.bucket)
    ticks=s.get('liquidity','ticks(uint256)',p[1])
    center=p[5]
    edge=accounting._sqrt(ticks[side-1])
    need(side in (1,2) and (edge<center)==(side==1),'Boundary')
    def target(bps):
        return math.isqrt(10000*center**2*edge**2//((10000-bps)*edge**2+bps*center**2))
    inside,beyond=target(8420),target(8580)
    for spot,want in [(inside,0),(beyond,side)]:
        need(s.one('portfolio_policy','thresholdSide(uint160,int24,int24,uint160)',center,*ticks,spot)==want,
             'Direction or threshold')
    src=screen.load(Path('cache-q03-fullgraph-20261203/RECONSTRUCTION_PLAN_PRIVATE.json'),PLAN)
    row,=[r for r in src['actions'] if r['number']==1367]
    sender=row['row']['submitted']['from']
    limit=(8000 if side==1 else 12_000_000)*10**18
    if side==2:
        s.step('test trader allowance',s.tx(sender,'zzz','approve(address,uint256)',number(s.a['external_actor']),limit))
    tx=s.tx(sender,'external_actor','moveTo(uint160,uint256)',beyond,limit)
    tx['value']=hex(limit if side==1 else 0)
    s.step('market movement',tx)
    now=s.get('state_view','getSlot0(bytes32)',s.pool)
    need(now[0]==beyond and ticks[0]<=now[1]<ticks[1],'Did not reach active threshold')
    return inside,beyond


def prices(s,spot):
    stamp=s.until-300
    price=2000*10**18*2**192//spot**2
    for coin,value in [('eth',2000*10**18),('zzz',price)]:
        for copy in ('a','b'):
            target=coin+'_feed_'+copy
            tx=s.tx(s.gov,target,'set(int256,uint256,uint256)',value,stamp,stamp)
            need(tx['data'][:10]=='0xc5d227fb','Fixture feed selector')
            s.step('simulated round',tx)
    ref=s.one('oracle','referenceX96(address,address)',*s.legs)
    need(abs(ref-spot)<spot//10**12,'Fixture price deviation')


def observe(s):
    value,_=s.step('observe',s.tx(s.gov,CONF,'observe(uint256)',s.bucket))
    return value,s.get(CONF,'observations(uint256)',s.bucket)


if __name__=='__main__':
    with run() as s:
        narrow(s)
