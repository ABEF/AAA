"""One focused branch for evolution and one for the settlement fingerprint."""
from pathlib import Path
import sys
import base64
import json
sys.path.insert(0,str(Path(__file__).resolve().parent))
from watch import (Observer,Read,restore,SEEDS,project_at,need,digest,record,screen,number,
                   hash_rows,RpcError,calldata)
from dense import fund
from zzz_ops.management_custody import PARKING_TUPLE


def stage(s,k,n,expected):
    token=s.ids[n-1]
    obs=k.rows[str(n)]
    raw=s.call('eth_call',s.tx(s.other,'nft','tokenURI(uint256)',token))
    body=bytes.fromhex(raw[2:])
    need(int.from_bytes(body[:32],'big')==32,'TokenURI offset')
    uri=body[64:64+int.from_bytes(body[32:64],'big')]
    prefix=b'data:application/json;base64,'
    need(uri.startswith(prefix),'URI data')
    meta=json.loads(base64.b64decode(uri[len(prefix):],validate=True))
    label=['Dormant','Activated','Enhanced','Singularity','LP exited'][expected] if expected is not None else 'Valuation unavailable'
    attributes={r['trait_type']:r['value'] for r in meta['attributes']}
    print(n,attributes['Evolution'],obs['available'],obs['stage'],flush=True)
    need(attributes['Evolution']==label and obs['stage']==(expected if expected is not None else 1)
         and obs['available']==meta['valuation_available']==(expected is not None)
         and meta['royalty_activated']==(expected!=0) and meta['lp_exited']==(expected==4)
         and (meta['lp_value_usd_18'] is not None)==(expected is not None),'Metadata disagrees with observation')
    image=meta['image']
    need(image.endswith('-'+('activated' if expected in (None,4) else label.lower())+'.svg'),'Image mismatch')
    return dict(ordinal=n,stage=label,art=digest(image.encode()),fingerprint=obs['lifecycle_fingerprint'])


def scan(k,n,changed=True):
    # Choose the cursor in this local single-ordinal case only. The full runs prove natural rotation.
    k.state['metadata_refresh']['cursor']=n
    k.metadata_scan=k.metadata_batch=1
    k.rpc.anchor()
    need(k.poll()==changed,'Unexpected notification decision')
    if changed:k.confirm()


def park(s,b):
    g=s.get('vault','group(uint256)',b)
    amounts=s.get('liquidity','portfolioAmounts(uint256)',g[1])
    need(len(amounts)==2 and min(amounts)>0,'Raw minimums')
    params=(b,g[0],g[1],s.one('vault','bucketTotalShares(uint256)',b),g[4],
            s.one('migration','custodyEpoch(uint256)',b),s.one('migration','parkingNonce(uint256)',b),
            *s.legs,*amounts,s.until,number(digest(json.dumps(g).encode())),
            s.one('liquidity','executionPortfolioFingerprint(uint256)',g[1]))
    s.step('park',s.tx(s.gov,'migration','park('+PARKING_TUPLE+')',*params))
    need(s.get('vault','group(uint256)',b)[1]==0,
         'Still active')


def rounds(s,ratio):
    for coin,usd in [('eth',2000*10**18),('zzz',2000*10**18*2**192//s.spot()**2)]:
        for copy in ('a','b'):
            s.step('USD scenario',s.tx(s.gov,coin+'_feed_'+copy,'set(int256,uint256,uint256)',
                                      usd*ratio,s.stamp,s.stamp))


def evolve(s):
    k=Observer(Read(s),{})
    n=925
    token=s.ids[n-1]
    rows=[]
    def check(i):
        scan(k,n)
        rows.append(stage(s,k,n,i))
    check(0)
    fund.enter(s,3,n,False,125)
    check(1)
    original=s.one('royalties','weightOf(uint256)',token)
    fund.enter(s,3,n,False,950)
    check(2)
    shares=s.one('vault','sharesOf(uint256)',token)
    rounds(s,11)
    check(3)
    rounds(s,1)
    check(2)
    b=s.book['keys'][3]
    s.step('pause',s.tx(s.gov,'access','setPaused(bool)',1))
    park(s,b)
    check(None)
    s.step('unpause',s.tx(s.gov,'access','setPaused(bool)',0))
    s.step('resume',s.tx(s.gov,'migration','resume(uint256,bytes32,uint128,uint256)',b,s.pool,1,s.until))
    check(2)
    scan(k,n,False)
    need(rows[1]['art']==rows[5]['art'] and rows[2]['art']==rows[-1]['art'] and
         s.one('royalties','weightOf(uint256)',token)==original>0 and
         shares==s.one('vault','sharesOf(uint256)',token),'Recovery changed rights')
    return rows


def paid(s):
    k=Observer(Read(s),{})
    n=385
    scan(k,n)
    before=stage(s,k,n,4)
    tx=s.tx(s.gov,'migration','distributePrincipal(uint256[])',32,1,s.ids[n-1])
    got,_=s.step('single payout',tx,distribution=True)
    need(got==[1],'Projected payment')
    k.rpc.anchor()
    k.state['metadata_refresh']['cursor']=n
    k.rpc.fail=17
    k.save()
    try:k.poll()
    except RpcError as e:need(str(e)=='Injected loss of provider','Unrelated fault')
    else:raise ValueError('Missed provider failure')
    need(k.saved==k.state,'Cursor or baseline changed on provider failure')
    k=Observer(k.rpc,k.saved)
    need(k.poll(),'Missed payout')
    k=Observer(k.rpc,k.saved)
    need(not k.poll(),'Unresolved work overtaken')
    k.rpc.fail=17
    try:k.confirm()
    except RpcError as e:need(str(e)=='Injected loss of provider','Unrelated confirmation failure')
    else:raise ValueError('Missed confirmation interruption')
    need(k.saved==k.state and k.rows[str(n)]['lifecycle_fingerprint']==before['fingerprint'],'False success')
    k=Observer(k.rpc,k.saved)
    k.confirm()
    after=stage(s,k,n,4)
    need(after['art']==before['art'] and after['fingerprint']!=before['fingerprint'],'No payment update')
    scan(k,n,False)
    return [before,after]


if __name__=='__main__':
    p=screen.parser()
    p.add_argument('--prefix',type=Path,required=True)
    p.add_argument('--payment',action='store_true')
    args=p.parse_args()
    args.output.mkdir(exist_ok=False)
    path,pin=SEEDS['returned' if args.payment else 'before']
    with project_at(args,restore(args.prefix/path,pin),'watch') as s:
        rows=(paid if args.payment else evolve)(s)
        record(args.output/'checked.json',dict(records=rows,calls=s.node.calls,seed=pin))
        print('Checked lifecycle',hash_rows(rows))
