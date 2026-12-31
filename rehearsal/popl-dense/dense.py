"""Grow a previously checked four-bucket graph to 1,000 active shares in private projections."""
from pathlib import Path
import gzip
import hashlib
import json
import sys
import time

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'popl-four'))
from four import (cli, project_at, need, release, material, sha, screen, STAMP, DAY, request,
                  number, buckets, project, components, prices, record, capsule, rights)
from ledger4 import Ledger4, FUND, owner, transfer, partial
import fund

EARLIER='eeeec723faae1cdf73d8738ea13a9a16b37f29bedd3416f48e1029373d897641'
OLD_READER='027eeb4e274b9be90aeaeeb177fdab801aaf68f6a12577769c9298b80d607334'


# Reuse only raw laboratory inputs. The previous manifest must match
# byte-for-byte after excluding the offline operator-only additions.
CAPTURE='bb6ecce4865cca98b0e7bf1b7c722f7806a4b11c6ffbe2224f486af419bb023b'


def prior_manifest():
    data=screen.load(capsule/'release/popl.json',release['release'])
    tool='scripts/reconcile-principal.py'
    need(sha(capsule/tool)==data['service_sha256'].pop(tool)==sha(HERE.parents[1]/tool),'Unreviewed tool')
    for name in ('scripts/plan-principal.py','zzz_ops/principal_page.py',
                 'frontend_api/read_batch/WalletPrincipalBatch.sol','frontend_api/read_batch/WalletPrincipalBatch.json'):
        need(sha(capsule/name)==data['service_sha256'].pop(name)==sha(HERE.parents[1]/name),'Changed payout tools')
    raw=(json.dumps(data,indent=2)+'\n').encode()
    need(hashlib.sha256(raw).hexdigest()==CAPTURE,'Runtime changed since capture')
    return data


def captured_with():
    previous=prior_manifest()
    return dict(release,release=CAPTURE,services=len(previous['service_sha256']))


def start(folder):
    # Reuse the old chain fixture only. Keep its exact source identity in every continuation.
    obj=screen.load(folder/'fund1/private-fund3.json',FUND)
    old=screen.load(folder/'popl.json',EARLIER)
    current=prior_manifest()
    need(old['website_sha256']['reader.js']==OLD_READER and
         {**old,'website_sha256':{**old['website_sha256'],'reader.js':current['website_sha256']['reader.js']}}==current
         and obj['release']==dict(captured_with(),release=EARLIER),'Unrelated earlier projection')
    obj['origin']=dict(seed_sha256=FUND,source=obj['release'],prior=obj['origin'])
    available=[i for i in range(1,1001) if str(i) not in obj['book']['entries']]
    need(len(available)==984,'Dormant input')
    obj['book']['schedule']=[available[b::4] for b in range(4)]
    return obj


def save(s,label):
    need(s.node.head()==s.head and not s.node.reconstruct,'Mutation')
    obj=dict(accounts=material(s),stamp=s.stamp,book=s.book,origin=s.origin,costs=s.costs,
             rejected=s.rejections,results=s.results,release=release)
    path=s.folder/('private-'+label+'.gz')
    payload=json.dumps(obj,sort_keys=True,separators=(',',':')).encode()
    need(len(payload)<64<<20,'Oversized continuation')
    with path.open('xb') as f:f.write(gzip.compress(payload,compresslevel=1,mtime=0))
    print(label,len(s.book['entries']),s.node.calls,sha(path),flush=True)
    return obj


def restore(path,pin):
    need(sha(path)==pin and path.stat().st_size<16<<20,'Unverified continuation')
    with gzip.open(path) as f:raw=f.read((64<<20)+1)
    need(len(raw)<64<<20,'Continuation limit')
    obj=json.loads(raw)
    need(obj['release'] in (release,captured_with()) and obj['origin']['seed_sha256']==FUND,'Release changed')
    if obj['release']!=release:
        obj['origin']=dict(seed_sha256=FUND,source=obj['release'],input_sha256=pin,prior=obj['origin'])
    return obj


def activate(s,b,n,idx):
    # Price, eligibility, minimum, allowance, policy revision and deadline are read on this exact branch.
    use_token=idx%2==1
    dollars=108+idx%11
    token=s.ids[n-1]
    key=s.book['keys'][b]
    tx,active=request(s,n-1,use_token,dollars)
    need(not active and str(n) not in s.book['entries'],'Already active')
    cost,tr,diff=screen.entry(s.node,tx,s.state)
    s.state=project(s.node,s.state,diff)
    s.costs.append(dict(action='dense entry',**cost))
    rows=s.events(tr,'vault',buckets.ADD)
    got=s.events(tr,'vault',buckets.COLLECT)
    need(len(rows)==1 and rows[0][:2]==[token,key] and min(rows[0][2:])>0 and
         len(got)==2 and all(r[0]==key for r in got),'Wrong bucket or fee boundary')
    issued,net=rows[0][2:]
    need(s.one('vault','sharesOf(uint256)',token)==issued and
         s.one('vault','nftBucket(uint256)',token)==key and
         components(s,token)==[[0,0],[0,0]],'Inherited prior rewards')
    if use_token:
        need(not s.one('zzz','allowance(address,address)',number(s.gov),
                       number(s.a['activation_entry'])),'Residual allowance')
    s.book['entries'][str(n)]=[b,issued]
    s.book['ops'].append(dict(action='activate',ordinal=n,time=s.stamp,bucket=b,
        gross=[r[1:] for r in got],issued=str(issued),net=str(net),source='ZZZ' if use_token else 'ETH'))


def expand(args,seed):
    for b in range(4):
        ids=seed['book']['schedule'][b]
        done=sum(str(n) in seed['book']['entries'] for n in ids)
        need(done<=246 and all(str(i) in seed['book']['entries'] for i in ids[:done]),'Schedule gap')
        while done<len(ids):
            label='b%d-%03d'%(b,done)
            with project_at(args,seed,label) as s:
                if not done:
                    s.pool=s.book['primary']
                    s.advance((7+b)*DAY)
                    config=s.book['cfg'][:]
                    if b:config[2]=[0,500,1000,2000][b]
                    fund.select(s,config)
                need(s.pool==s.book['pools'][b],'Wrong target')
                key=s.book['keys'][b]
                prior=s.get('vault','group(uint256)',key)
                physical=buckets.physical(s,key)
                mark=time.monotonic()
                while done<len(ids):
                    n=ids[done]
                    try:
                        if done in (0,245):
                            fund.enter(s,b,n,done==245,125)
                        else:
                            activate(s,b,n,done)
                    except Exception:
                        print('Stopped',label,done,n,len(json.dumps(s.state)),flush=True)
                        raise
                    done+=1
                    if done%8==0:print(b,done,round(time.monotonic()-mark,2),flush=True)
                    if len(json.dumps(s.state))>325000 or s.node.calls>10800 or time.monotonic()-mark>395:break
                after=s.get('vault','group(uint256)',key)
                legs=buckets.physical(s,key)
                need(after[:2]==prior[:2] and after[5:]==prior[5:] and
                    list(legs)==list(physical) and legs[after[1]][0]>physical[after[1]][0] and
                    all(legs[x][1]==physical[x][1] and (x==after[1] or legs[x][0]==physical[x][0]) for x in legs),
                    'Contribution changed main identity, timing or residual size')
                need(s.one('vault','bucketTotalShares(uint256)',key)==
                     sum(q for k,q in s.book['entries'].values() if k==b),'Bucket supply')
                seed=save(s,'b%d-%03d'%(b,done))
    need(len(seed['book']['entries'])==1000,'Incomplete cohort')


if __name__=='__main__':
    parser=screen.parser()
    parser.add_argument('--prefix',type=Path,required=True)
    parser.add_argument('--pin')
    args=parser.parse_args()
    args.output.mkdir(exist_ok=False)
    expand(args,restore(args.prefix,args.pin) if args.pin else start(args.prefix))
