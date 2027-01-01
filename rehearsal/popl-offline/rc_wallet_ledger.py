"""Isolated RC1 mixed-owner accounting with a new checkpoint and synthetic RPC.

No signer, HTTP, deployment or write to an existing data directory. Actual
current-code price reads, exact history and website reader. No live feed proof.
"""
from collections import Counter
import argparse
import hashlib
import json
from pathlib import Path
import re
import runpy
import subprocess
import sys
import time
import unittest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
LAB = ROOT/'cache-popl-release-pub16/vault-rc1'
UNIT = 10**15
SHARE = 10**36
TOTAL = 24 * SHARE
MINTED, ACTIVE = 20, 18
CONSUMER = '2351ed1142d3a4ce89f6ed66a72435fbd80de07d7abbf81956a1dea7d0175d6e'
NODE = 'c0b01496cf3da5cceca86eb6e1b2ef5d088cd46ad4e97cf502e2c937fa7f56b9'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def need(ok, what):
    if not ok:
        raise ValueError(what)


PATCH = '6421e78a019d7d7ae49e5ce1180eeb83018ddda451b5f55c72a50c3d01f38612'
SERVICE = '242fa2e983411a068e6f99233ffc656b209c239ab82abcf8b24c499292081768'
PIN = 'dbdfb7d1d3d9cd9fe95848ebec58c89937a9fb97513a3d19ae7807a96ba1fd97'
BUILDER = 'be259ce81858287d58f6199b9e38fa031fef0a637653551f44e7c0571870d602'
FIXTURES = 'a60e11685371a25336233d0fde38b11a4b483a54'
REVIEW = '1d7280d4e00a5b1c0c432de864f2f3fbc25b808f'


def verified_reader(folder):
    builder=HERE.parent/'popl-complete/rc1_reader.py'
    need(sha(builder)==BUILDER,'Verifier pin')
    result=subprocess.run([sys.executable,'-I','-B',str(builder),'--verify',str(folder)],
                          stdout=subprocess.PIPE,timeout=60,check=True)
    need(json.loads(result.stdout)==dict(mode='verified',service_files=175,
        service_map_sha256=SERVICE,reader_manifest_sha256=PIN,offline_only=True,
        production_approved=False),'Reader verification')
    manifest=folder/'READER.json'
    need(sha(manifest)==PIN,'Reader identity')
    return json.loads(manifest.read_bytes())


def trusted_helpers(checkout):
    """Match the clean helper checkout to both source revisions before importing."""
    def git(directory,*args):
        return subprocess.check_output(['git','--no-optional-locks','-C',str(directory),*args],timeout=30)
    need(git(checkout,'rev-parse','HEAD').decode().strip()==FIXTURES,'Fixture revision')
    roots=('tests_python','rehearsal/v12-backend','profiles/fixed-artwork/src/libraries/ZZZFixedArtwork.sol',
           'frontend_api/read_batch')
    command=('ls-tree','-r','-z')
    tree=git(ROOT,*command,REVIEW,'--',*roots)
    need(tree and tree==git(checkout,*command,FIXTURES,'--',*roots),'Fixture Git trees differ')
    verified={}
    for line in tree.rstrip(b'\x00').split(b'\x00'):
        metadata,path=line.decode().split('\t')
        mode,kind,oid=metadata.split()
        member=checkout/path
        need(kind=='blob' and mode=='100644' and member.resolve(strict=True)==member and
             member.is_file() and member.stat().st_size<=8<<20,'Fixture path')
        raw=member.read_bytes()
        header=f'blob {len(raw)}'.encode()+b'\x00'
        need(hashlib.sha1(header+raw,usedforsecurity=False).hexdigest()==oid,'Fixture differs from Git')
        verified[path]=hashlib.sha256(raw).hexdigest()
    for prefix in roots[:2]:
        need(all(p.relative_to(checkout).as_posix() in verified for p in (checkout/prefix).rglob('*')
                 if p.is_file()),'Unexpected fixture file')
    return verified


def run(out, node, case, package, checkout):
    original=HERE/'rc_history.py'
    bridge=HERE/'rc_wallet_ledger.mjs'
    need(sha(original)=='e59d0cbbee3fd277f73d263994e6cf8489b71721a7bcdaf4c3d142d6db47e8c7'
         and sha(bridge)==CONSUMER and sha(node)==NODE,'Fixture pins')
    f=runpy.run_path(str(original))
    capsule,fixtures=f['CAPSULE'],checkout/'rehearsal/v12-backend'
    need(sha(capsule/'release/popl.json')==sha(ROOT/'release/vault-rc1/popl.json')==f['MANIFEST'],'Release')
    proof=verified_reader(package)
    candidate=package/'service'
    need(proof['base_manifest_sha256']==f['MANIFEST'] and proof['patch_sha256']==PATCH and
         proof['fresh_catalogue_required'] and proof['fresh_checkpoint_required'],'Reader profile')
    TARGET=proof['source_change']
    reference=json.loads((capsule/'release/popl.json').read_bytes())
    BASE,FIXED=reference['service_sha256'][TARGET],proof['service_sha256'][TARGET]
    need(sha(capsule/TARGET)==BASE and sha(candidate/TARGET)==FIXED,'Catalogue bindings')
    verified=trusted_helpers(checkout)
    need(all(sha(fixtures/k)==v for k,v in f['SUPPORT'].items()),'Fixture sources')
    reader=capsule/'web/v12/reader.js'
    reader_hash=reference['website_sha256']['reader.js']
    need(sha(reader)==reader_hash,'Consumer pin')
    sys.path[:0]=[str(candidate),str(fixtures),str(checkout)]
    from rpc import _Pinned, _Batches, _population, Fresh7API
    from history import History, _address, _words, CHAIN
    from tests_python.v12_wallet_fixture import artwork
    from frontend_api import runtime_catalogue
    from frontend_api.history import ZERO
    from frontend_api.service import Projection
    from frontend_api.earnings_checkpoint_build import BuildBudget, build, publish_candidate
    from zzz_ops.abi import keccak256
    from zzz_ops import price_policy as pp

    roles, seed = LAB/'handoff/private-roles.json', LAB/'walletmove23a/cutover/private-genesis.json'
    need(sha(roles)==f['ROLES'] and sha(seed)==f['SEED'], 'Original private lab inputs')
    code = json.loads(seed.read_bytes())['alloc'][json.loads(roles.read_bytes())[0]['vault']]['code']
    need('0x'+keccak256(bytes.fromhex(code[2:])).hex()==f['VAULT'], 'RC1 Vault')
    base = Fresh7API(case)
    inner, c, cfg = base.rpc, base.c, base.config
    _population(base,True)
    inner.codes[c['vault']] = code
    cfg['contracts']['vault']['code_hash'] = f['VAULT']
    cfg['rpc_urls'] = ['http://127.0.0.1:1']
    wallets = [_address(n) for n in range(30,33)]
    pair = [ZERO,_address(20)]
    royalty = [ZERO,_address(21),*map(_address,range(20001,20004))]
    assets = sorted(set(pair+royalty))
    ids = {n:int.from_bytes(keccak256(bytes.fromhex(_words(CHAIN,c['vault'],n)[2:])), 'big')
           for n in range(1,MINTED+1)}
    weights = {n:artwork(n)[0]+1 if n<=ACTIVE else 0 for n in ids}
    need(set(weights.values())=={0,1,2,3} and weights[18]==3, 'Membership')
    shares = {n:(1+int(n%3==0))*SHARE if n<=ACTIVE else 0 for n in ids}
    need(sum(shares.values())==TOTAL, 'LP supply')

    def owner(n,h):
        if n==18 and h>=91:
            return wallets[int(h>=93)]
        if n==20 and h>=91:
            return wallets[2]
        return wallets[(n-1)%3]

    # Integer lots go to distinct LP share and activated membership books.
    # Payments precede transfers so new holders inherit only unpaid rights.
    class Scenario(History):
        def __init__(self):
            self.inner, self.config, self.c = inner, cfg, c
            self.path, self.epoch = out/'history.sqlite', 1796000000
            self.ids, self.owners = tuple(ids.values()), {i:owner(n,10) for n,i in ids.items()}
            self.weights = {i:weights[n] for n,i in ids.items()}
            self.total_weight = sum(weights.values())
            self.pair, self.royalties = pair,royalty
            self.end = self.timestamp(14)
            self._profile()
            self._create_db()

        def timestamp(self,n):
            return self.epoch + (n*1200 if n<90 else 43*1200+86400+n-92)

        def _events(self):
            for j,a in enumerate(royalty):
                yield 10,j,'royalties','AssetAdded(address,uint256)',(a,),(0,)
            yield 10,5,'royalties','MintEndConfigured(uint64,uint256)',(),(self.end,self.end+3600)
            for n,i in ids.items():
                yield 11,n,'nft','Transfer(address,address,uint256)',(ZERO,owner(n,11),i),()
            for n in range(1,ACTIVE+1):
                i,qty=ids[n],shares[n]
                total=sum(shares[k] for k in range(1,n+1))
                yield 13,n,'rewards','ShareWeightSynchronized(uint256,uint256,uint256,uint256,uint256,uint256)',(i,7),(n,0,qty,total)
                yield 13,n,'rewards','CollectiveWeightSynchronized(uint256,uint256,uint256,uint256,uint256)',(i,),(n,0,1,n)
                yield 13,n,'membership','MembershipActivated(uint256)',(i,),()
                yield 13,n,'royalties','Activated(uint256,uint256)',(i,),(weights[n],)
                yield 13,n,'vault','SharesAdded(uint256,uint256,uint256,uint256)',(i,7),(qty,100*10**18)
            for j,a in enumerate(royalty):
                yield 14,j,'royalties','RoyaltiesReceived(address,uint256,bool)',(a,),(7*self.total_weight,0)
            yield 20,0,'royalties','RoyaltyOpeningFinalized(uint256,uint256,uint256)',(),(self.end+3600,ACTIVE,self.total_weight)
            for h,factor,tickets in ((20,1,7),(43,3,9)):
                lots=72*UNIT*factor
                for a in pair:
                    yield h,1,'rewards','PoolRewardsCredited(uint256,address,uint256,uint256)',(7,a),(16*lots,2*lots)
                    yield h,1,'fees','FeesAllocated(uint256,address,uint256,uint256)',(7,a),(20*lots,0)
                amt=tickets*self.total_weight
                for j,a in enumerate(royalty,2):
                    yield h,j,'royalties','RoyaltiesAllocated(address,uint256,uint256,uint256,uint256,uint256)',(a,),(amt,ACTIVE,self.total_weight,0,0)
                    if h==20:
                        yield h,j,'royalties','InitialRoyaltiesAllocated(address,uint256,uint256,uint256)',(a,),(amt,ACTIVE,self.total_weight)
                    else:
                        yield h,j,'royalties','RoyaltiesReceived(address,uint256,bool)',(a,),(amt,1)
            yield 88,0,'rewards','Claimed(uint256,address,address,uint256)',(ids[18],ZERO,wallets[2]),(416*UNIT,)
            yield 88,0,'royalties','Claimed(uint256,address,address,uint256)',(ids[18],royalty[-1],wallets[2]),(48,)
            for j,n in enumerate((18,20)):
                yield 91,j,'nft','Transfer(address,address,uint256)',(owner(n,90),owner(n,91),ids[n]),()
            amount=3*self.total_weight
            yield 91,2,'royalties','RoyaltiesAllocated(address,uint256,uint256,uint256,uint256,uint256)',(ZERO,),(amount,ACTIVE,self.total_weight,0,0)
            yield 91,2,'royalties','RoyaltiesReceived(address,uint256,bool)',(ZERO,),(amount,1)
            yield 92,0,'royalties','Claimed(uint256,address,address,uint256)',(ids[18],ZERO,wallets[0]),(57,)
            yield 93,0,'nft','Transfer(address,address,uint256)',(wallets[0],wallets[1],ids[18]),()

    s = Scenario()
    put = s._put
    def add_code(n):
        target = _address(n)
        need(target not in inner.codes,'Price target collision')
        raw = bytes([0x60,n%256,0])
        inner.codes[target] = '0x'+raw.hex()
        return dict(address=target,code_hash='0x'+keccak256(raw).hex())

    descriptors=sorted(cfg['assets'],key=lambda x:x['address'])
    need([v['address'] for v in descriptors]==assets,'Descriptor order')
    feeds=[]
    module=add_code(50000)
    oracle=module['address']
    cfg['earnings_history']['prices']=dict(pricing_version=2,oracle=module,sequencer=None,feeds=feeds)
    put('access','module(bytes32)',('0x'+keccak256(b'ZZZOracle').hex(),),oracle)
    for sig,v in [('access()',c['access']),('sequencerFeed()',0),('activeSequencerPolicy()',0),
                  ('PRICING_VERSION()',2),('policyCount()',len(assets))]:
        put(oracle,sig,(),v)
    for j,item in enumerate(descriptors):
        a=item['address']
        policy=dict(token=a,maxDeviationBps=300,assetDecimals=item['decimals'],reviewHash=_words(100+j))
        for k,key in enumerate(('primary','secondary')):
            src=add_code(50100+j*2+k)
            policy[key]=dict(source=src['address'],expectedCodeHash=src['code_hash'],
                             independenceId=_words(500+j*2+k),maxAge=60,feedDecimals=18)
            put(src['address'],'decimals()',(),18)
        pid=pp.policy_id(oracle,j,policy)
        feeds.append(dict(asset=a,priced_token=a,token_code_hash=item.get('code_hash'),
                          price_policy=dict(policy_id=pid,ordinal=j,policy=policy)))
        put(oracle,'policyAt(uint256)',(j,),pid)
        put(oracle,'activePolicy(address)',(a,),pid)
        put(oracle,'policy(bytes32)',(pid,),*pp.flat(policy))

    def prices(h):
        marks={}
        for j,feed in enumerate(feeds):
            a=feed['asset']
            v=feed['price_policy']
            low=[(2000+h)*10**18, 12345678901234567,10**18,2*10**18,3*10**18,5*10**18][j]
            stale=(a==royalty[-1] and h in (91,92))
            skew=(j==1 and h==91)
            high=low+low*(301 if skew else 300)//10000
            rounds=[]
            for key,answer in (('primary',high),('secondary',low)):
                stamp=s.timestamp(h)-(61 if stale and key=='secondary' else 60)
                record=[h,answer,stamp,stamp,h]
                put(v['policy'][key]['source'],'latestRoundData()',(),*record)
                rounds.extend(record)
            fingerprint=pp.hash_words([pp.DOMAIN,CHAIN,oracle,v['policy_id'],0,*rounds])
            put(oracle,'priceBounds(address)',(a,),low,high,fingerprint)
            marks[a]=None if skew or stale else low
        return marks

    # Construct RPC getters separately from event replay. No financial response
    # sharing between heights, and no fabricated zero for an unavailable mark.
    def prepare(h):
        closed=h>=91
        put('nft','mintedCount()',(),MINTED)
        put('membership','totalEligible()',(),ACTIVE)
        put('vault','bucketTotalShares(uint256)',(7,),TOTAL)
        for sig,v in [('totalWeight()',s.total_weight),('activationCount()',ACTIVE),('mintEnd()',s.end),
                      ('royaltiesOpenAt()',s.end+3600),('royaltiesOpen()',1)]:
            put('royalties',sig,(),v)
        for a in royalty:
            for sig,v in [('eligibleCount(address)',ACTIVE),('effectiveEligibleCount(address)',ACTIVE),
                          ('eligibleWeight(address)',s.total_weight),('allocationCursor(address)',0),
                          ('pending(address)',0),('openingPool(address)',0)]:
                put('royalties',sig,(a,),v)
        for wallet in wallets:
            put('nft','balanceOf(address)',(wallet,),sum(owner(n,h)==wallet for n in ids))
        lp_totals=[0,0]
        pot=1 if h<43 else 4
        for n,i in ids.items():
            pos,weight=shares[n],weights[n]
            bucket=7 if pos else 0
            put('nft','ownerOf(uint256)',(i,),owner(n,h))
            put('vault','nftStatus(uint256)',(i,),3 if not pos else 5 if closed else 1)
            put('vault','contributionUSD(uint256)',(i,),100*10**18 if pos else 0)
            put('vault','sharesOf(uint256)',(i,),pos)
            put('vault','nftBucket(uint256)',(i,),bucket)
            put('rewards','rewardBucket(uint256)',(i,),bucket)
            put('nft','currentLPValue(uint256)',(i,),1,0 if closed else pos*2500*10**18//SHARE)
            put('royalties','weightOf(uint256)',(i,),weight)
            put('royalties','ticketStart(uint256)',(i,),1+sum(weights[j] for j in ids if j<n) if pos else 0)
            put('royalties','activationOrdinal(uint256)',(i,),n if pos else 0)
            for a in royalty:
                r=weight*((7 if h<43 else 16)+3*int(closed and a==ZERO))
                if n==18 and (h>=88 and a==royalty[-1] or h>=92 and a==ZERO):
                    r=0
                put('royalties','eligibleFor(uint256,address)',(i,a),int(pos>0))
                put('royalties','claimable(uint256,address)',(i,a),r)
            for j,a in enumerate(pair):
                qty=0 if (not pos or n==18 and not j and h>=88) else pot*UNIT
                components=(48*qty*(pos//SHARE),8*qty)
                put('rewards','claimableComponents(uint256,address)',(i,a),*components)
                put('rewards','claimable(uint256,address)',(i,a),sum(components))
                if not j:
                    lp_totals[0]+=components[0]
                    lp_totals[1]+=components[1]
            if closed:
                got=(pos*123//SHARE,pos*456//SHARE)
                paid=n<=6 or n==18 and h>=92
                put('principal_exit','principalOf(uint256)',(i,),*got,1,int(paid))
                put('principal_exit','claimablePrincipal(uint256)',(i,),*((0,0) if paid else got))
        put('rewards','allocationTree(uint256)',(7,),TOTAL,lp_totals[0],1152*pot*UNIT)
        put('rewards','allocationTree(uint256)',(0,),ACTIVE,lp_totals[1],144*pot*UNIT)
        for j,a in enumerate(pair):
            put('rewards','liabilities(address)',(a,),1296*pot*UNIT if j else sum(lp_totals))
            put('rewards','directLiabilities(address)',(a,),0)
            put('rewards','orphaned(address)',(a,),0)
            put('fees','dust(uint256,address)',(7,a),0)
        if closed:
            put('access','lpExitStarted()',(),1)
            put('principal_exit','exitPhase()',(),3)
            put('principal_exit','bucketSettlement(uint256)',(7,),TOTAL,2952,10944,TOTAL,2952,10944,1)
            put('vault','group(uint256)',(7,),base.q.pool,0,0,0,10**18,1<<96,0,5)
            put('liquidity','activeSecondaryCount()',(),0)
        return prices(h)

    prepare(21)
    rpc=_Pinned(s,inner,c)
    block=dict(blockHash=s.hash(21),requireCanonical=True)
    cats=out/'catalogue.json'
    from copy import deepcopy
    old=runpy.run_path(str(capsule/TARGET))['reviewed_pins']
    targets={feed['price_policy']['policy'][key]['source']:feed['price_policy']['policy'][key]['expectedCodeHash']
             for feed in feeds for key in ('primary','secondary')}
    original=dict(old(cfg))
    revised=dict(runtime_catalogue.reviewed_pins(cfg))
    need(len(targets)==12 and not set(targets)&set(original) and revised==original|targets,'Feed inventory')
    need(runtime_catalogue.source_identity()[TARGET]==FIXED,'Candidate path')
    nofeeds=deepcopy(cfg)
    nofeeds['earnings_history']['prices']=None
    need(runtime_catalogue.reviewed_pins(nofeeds)==old(nofeeds),'Inactive profile changed')
    addr,expected_hash=next(iter(targets.items()))
    merged=deepcopy(cfg)
    merged['contracts']['duplicate']=dict(address=addr,code_hash=expected_hash)
    need(dict(runtime_catalogue.reviewed_pins(merged))==revised,'Same pin deduplication')
    def refuse(fn,reason):
        try:
            fn()
        except ValueError as exc:
            need(reason in str(exc),'Wrong refusal')
            return
        raise ValueError('Missing refusal')
    merged['contracts']['duplicate']['code_hash']=_words(99)
    refuse(lambda:runtime_catalogue.reviewed_pins(merged),'Conflicting reviewed runtime pins')
    altered=deepcopy(cfg)
    src=altered['earnings_history']['prices']['feeds'][0]['price_policy']['policy']['primary']
    src['expectedCodeHash']=None
    refuse(lambda:runtime_catalogue.reviewed_pins(altered),'Invalid reviewed runtime pin')
    src['expectedCodeHash']=_words(99)
    refuse(lambda:runtime_catalogue.create(altered,rpc,block),'differs from reviewed Ethereum Keccak')
    pin=runtime_catalogue.publish(runtime_catalogue.create(cfg,rpc,block),cats)
    need(runtime_catalogue.check(cfg,cats,pin)['all_ethereum_keccak_recomputed'],'Catalogue')
    cfg['runtime_catalogue']=dict(schema=1,path=str(cats),sha256=pin)
    p=Projection(cfg,rpc,clock=lambda:s.timestamp(98))
    budget=BuildBudget(seconds=300,calls=32768,posts=65536)
    cp=out/'checkpoint.json'
    digest=publish_candidate(cp,build(p.earnings_history,21,budget=budget))
    need(sha(cp)==digest and s.timestamp(90)-s.timestamp(21)>86400,'Full day')
    cfg['earnings_history']['checkpoint']=dict(path=str(cp),sha256=digest)
    print('Fresh checkpoint admitted',flush=True)
    # Recompute the earned amounts from the gross fee schedule, membership
    # and today's owner set. Paid rewards and principal never create income.
    def expected(ids_in_wallet,h,a,period):
        old = period=='all_time'
        day = h<92
        gross=(1*old+3*(old or day))*1440*UNIT if a in pair else 0
        individual=gross*80//100*sum(shares[n] for n in ids_in_wallet)//TOTAL
        shared=gross*10//100*sum(n<=18 for n in ids_in_wallet)//18
        rate=7*old+9*(old or day)+3*(a==ZERO and h>=91)
        return individual,shared,rate*sum(weights[n] for n in ids_in_wallet) if a in royalty else 0

    def due(n,h):
        lp=[sum(expected([n],h,a,'all_time')[:2]) for a in pair]
        roy=[expected([n],h,a,'all_time')[2] for a in royalty]
        paid_lp,paid_roy=dict.fromkeys(assets,0),dict.fromkeys(assets,0)
        if n==18:
            paid_lp[ZERO],lp[0]=lp[0],0
            paid_roy[royalty[-1]],roy[-1]=roy[-1],0
            if h>=92:
                paid_roy[ZERO],roy[0]=roy[0],0
        return lp,roy,paid_lp,paid_roy

    periods=('all_time','last_24h')
    fields=('lp_individual','lp_collective','royalties')
    totals=Counter()
    def verify(report,subset,selected,h,prices_at):
        need(report['available'] and report['window']==dict(after_timestamp_exclusive=s.timestamp(h)-86400,
            through_timestamp_inclusive=s.timestamp(h)),'Wrong day')
        for period in periods:
            need([row['asset'] for row in report[period]]==selected,'Asset page')
            for row in report[period]:
                a=row['asset']
                price=prices_at[a]
                decimals=descriptors[assets.index(a)]['decimals']
                quote=row['current_price']
                need(quote['available']==(price is not None) and
                     quote['usd_per_token_18']==(None if price is None else str(price)),
                     'Unverified quote at '+str((h,assets.index(a),quote['reason'])))
                for k,raw in zip(fields,expected(subset,h,a,period),strict=True):
                    want=0 if not raw else None if price is None else raw*price//10**decimals
                    need(row[k+'_raw']==str(raw) and row['usd_at_current_price_18'][k]==
                         (None if want is None else str(want)), 'Incorrect current-price amount')
                    totals['components']+=1
                    if want is None:
                        totals['unavailable']+=1
                    elif not raw and price is None:
                        totals['known_zero']+=1

    frames=[]
    views=[]
    remaining=[]
    projections=Projection(cfg,rpc,clock=lambda:s.timestamp(rpc.safe))
    for h in (90,91,92,93):
        prices_at=prepare(h)
        rpc.safe=h
        rpc.states[s.hash(h)]=_Batches(inner.responses.copy(),c)
        wallet_ids=set()
        principal=0
        for wallet in wallets:
            started=time.monotonic()
            subset=sorted((n for n in ids if owner(n,h)==wallet),key=ids.__getitem__)
            need(not wallet_ids.intersection(subset) and len(subset)<=8,'Duplicated owner or page overflow')
            wallet_ids.update(subset)
            api=projections
            paths={'/v1/protocol':api.protocol()}
            start='/v1/wallets/'+wallet
            summary=paths[start+'/summary-all/'+str(h)]=api.wallet_summary_all(wallet,h)
            expected_ids=[str(ids[n]) for n in subset]
            need(summary['token_ids']==expected_ids and summary['complete'] and
                 summary['verified_count']==len(subset),'Wrong summary membership')
            lp_value=sum(shares[n]*2500*10**18//SHARE for n in subset) if h==90 else 0
            native=sum(due(n,h)[0][0]+due(n,h)[1][0] for n in subset)
            need(summary['summary']['lp_usd_18']==str(lp_value) and
                 summary['summary']['claimable_eth_wei']==str(native),'Wallet totals')
            target=dict(owner=wallet,block=h,hash=s.hash(h),lp=str(lp_value),eth=str(native),cards=[])
            for label,period in zip(('all','day'),periods,strict=True):
                target[label]=[[a,*map(str,expected(subset,h,a,period)),
                                None if prices_at[a] is None else str(prices_at[a])] for a in assets]
            for offset in range(0,len(assets),4):
                row=paths[start+f'/aggregate/{h}/{offset}']=api.wallet_aggregate(wallet,h,offset)
                need(row['token_ids']==expected_ids and row['complete'],'Incomplete page')
                verify(row['earnings'],subset,assets[offset:offset+4],h,prices_at)
                totals['pages']+=1
            by_id={}
            for n in subset:
                token=str(ids[n])
                card=paths[f'/v1/nfts/{token}/card/at/{h}/{s.hash(h)}']=api.card_at(token,h,s.hash(h))
                status='dormant' if n>18 else 'active' if h==90 else 'exited'
                need(card['position']['status']==status and card['mint_ordinal']==n and card['owner']==wallet,
                     'Position or owner')
                by_id[token]=dict(ordinal=n,traits=card['traits'])
                verify(card['card_earnings'],[n],assets,h,prices_at)
                lp,roy,p_lp,p_roy=due(n,h)
                for payment in card['previously_claimed']['assets']:
                    a=payment['asset']
                    need(payment['lp_raw']==str(p_lp[a]) and payment['royalties_raw']==str(p_roy[a]),'Payout')
                paid=h>90 and (n<=6 or n==18 and h>=92)
                ret=card['principal_return']
                need(ret['paid']==paid and ret['beneficiary']==wallet,'Payment beneficiary')
                for row,per in zip(ret['assets'],(123,456),strict=True):
                    amount=per*shares[n]//SHARE
                    need(row['allocated_raw']==(str(amount) if h>90 else None) and
                         row['remaining_raw']==(str(0 if paid else amount) if h>90 else None),'Principal')
                    if h>90 and not paid and row['asset']==ZERO:
                        principal+=amount
                target['cards'].append(dict(id=token,status=status,lp=list(map(str,lp)),
                    royalty=list(map(str,roy)),paid=paid,principal=str(123*shares[n]//SHARE) if h>90 else None))
                totals['cards']+=1
            pins=dict(chain=CHAIN,confirmations=12,maxAgeSeconds=120,configuration=api.identity,
                    assets=descriptors,lpAssets=pair,royaltyAssets=royalty,checkpoint=digest,artwork=by_id,
                    nft=c['nft'],vault=c['vault'],access=c['access'],owner=wallet)
            need(all(len(json.dumps(v).encode())<=1<<20 for v in paths.values()) and
                 time.monotonic()-started<120,'Wallet envelope')
            frames.append(dict(stamp=s.timestamp(h),paths=paths,pins=pins,expected=target))
            views.append(dict(height=h,wallet=wallets.index(wallet),count=len(subset),lp_usd_18=str(lp_value),
                              native_due=str(native),unavailable_quotes=sum(v is None for v in prices_at.values())))
        need(wallet_ids==set(ids),'Incomplete wallet reconciliation')
        remaining.append(principal)
        print('Block',h,'verified',flush=True)
    need(remaining==[0,1968,1722,1722] and totals['unavailable']>0 and totals['known_zero']>0,'Outage or return')
    # A reviewed body must never authorize different live source bytes.
    # Use the next synthetic height to isolate code change from stale prices.
    prepare(94)
    rpc.safe=94
    rpc.states[s.hash(94)]=_Batches(inner.responses.copy(),c)
    reviewed_code=rpc.codes[addr]
    rpc.codes[addr]='0x60006000'
    marked=projections.wallet_aggregate(wallets[0],94,0)['earnings']['all_time']
    need([v['current_price']['available'] for v in marked]==[False,True,True,True],
         'Feed code drift was not isolated')
    need(int(marked[0]['lp_individual_raw'])>0 and
         marked[0]['usd_at_current_price_18']['lp_individual'] is None,'Missing raw income')
    rpc.codes[addr]=reviewed_code
    recovered_prices=prepare(95)
    rpc.safe=95
    rpc.states[s.hash(95)]=_Batches(inner.responses.copy(),c)
    restored=projections.wallet_aggregate(wallets[0],95,0)
    subset=[n for n in ids if owner(n,95)==wallets[0]]
    need(restored['complete'] and restored['provenance']['block_hash']==s.hash(95) and
         [row['lp_individual_raw'] for row in restored['earnings']['all_time']]==
         [row['lp_individual_raw'] for row in marked],'Recovery changed LP earnings')
    verify(restored['earnings'],subset,assets[:4],95,recovered_prices)
    module_file=out/'reader.mjs'
    with module_file.open('xb') as handle:
        handle.write(reader.read_bytes())
    need(sha(module_file)==reader_hash,'Module pin')
    with (out/'frames.json').open('xb') as handle:
        handle.write(json.dumps(frames,separators=(',',':')).encode())
    js=subprocess.run([str(node),str(bridge),str(module_file),reader_hash],cwd=out,
        input=(out/'frames.json').read_bytes(),stdout=subprocess.PIPE,timeout=60,check=True)
    checks=json.loads(js.stdout)
    need(len(checks['records'])==12 and checks['expired_ms']==120000 and len(checks['refused'])==3,'Reader')
    sources={}
    for name,module in list(sys.modules.items()):
        if not getattr(module,'__file__',None):
            continue
        path=Path(module.__file__).resolve()
        if name.split('.')[0] in ('frontend_api','keeper','indexer','zzz_ops'):
            need(path.is_relative_to(candidate) and
                 proof['service_sha256'][path.relative_to(candidate).as_posix()]==sha(path),
                 'Release import drift')
        if name.split('.')[0]=='tests_python':
            need(path.is_relative_to(checkout/'tests_python'),'Unexpected test import')
            key=path.relative_to(checkout).as_posix()
            need(verified[key]==sha(path),'Test helper drift')
            sources[key]=verified[key]
    need(len(sources)==40 and 'tests_python/test_frontend_history.py' in sources and
         trusted_helpers(checkout)==verified and verified_reader(package)==proof,'Source closure')
    helper_pins=out/'helper-pins.json'
    f['write'](helper_pins,sources)
    need(sha(cp)==digest and sha(cats)==pin and sha(bridge)==CONSUMER and sha(reader)==reader_hash,
         'Input drift')
    fixture_digest=hashlib.sha256(json.dumps(sources,sort_keys=True).encode()).hexdigest()
    f['write'](out/'result.json',dict(script=sha(Path(__file__)),bridge=CONSUMER,source=reader_hash,
        base_release=f['MANIFEST'],history=sha(HERE/'rc_history.py'),support=f['SUPPORT'],
        reader_manifest=PIN,service_map=SERVICE,verifier=BUILDER,fixture_commit=FIXTURES,
        helper_pins_sha256=sha(helper_pins),compared_commit=REVIEW,
        patch=PATCH,source_change=TARGET,before=BASE,after=FIXED,old_targets=len(original),new_targets=len(revised),
        controls=['no feed inventory stable','identical pin folded','conflict refused','null source pin refused',
                  'wrong source digest refused','live source drift isolated at 94',
                  'fresh first page recovered at 95 without lost earnings'],
        helper_count=len(sources),helpers_sha256=fixture_digest,node=NODE,vault_runtime=f['VAULT'],
        checkpoint=digest,catalogue=pin,checkpoint_block=21,day_seconds=86400,cutoff_block=92,
        nft_count=MINTED,active=ACTIVE,owners=3,asset_count=len(assets),heights=4,transfers=3,
        prior_claims=3,remaining_principal_wei=remaining,reader=checks,views=views,checks=totals,
        scope='Synthetic local headers, events, dual feeds, balances and getter replies. One-source RC1 candidate '
              'checkpoint, API projection and JavaScript reader. No live wallet, browser, API listener, '
              'market, network or provider timing verification.',
        submitted_transactions=0,deployment=False,sealing=False,production_approved=False))
    print('Wallet and reader comparisons passed')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--node',type=Path,required=True)
    parser.add_argument('--reader',type=Path,required=True,help='Verified package containing READER.json and service')
    parser.add_argument('--fixtures',type=Path,required=True,help='Clean checkout containing tests_python')
    args=parser.parse_args()
    out=args.output.absolute()
    need(sys.flags.isolated and sys.flags.dont_write_bytecode and out.parent==LAB and
         out.resolve()==out and re.fullmatch('wledger40[a-z0-9-]+',out.name),'New lab only')
    out.mkdir(mode=0o700)
    case=unittest.TestCase()
    try:
        run(out,args.node.resolve(strict=True),case,args.reader.resolve(strict=True),
            args.fixtures.resolve(strict=True))
    finally:
        case.doCleanups()
