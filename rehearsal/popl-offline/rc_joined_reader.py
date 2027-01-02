"""Build a fresh synthetic checkpoint at an LP + royalty block in the joined RC1 release.

Only the joined source tree is imported for service behavior. The test census,
token amounts and a separately verified earlier wallet projection are fixtures.
No operating databases, network, signer, deployment or installation.
"""
import argparse
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import time
import unittest


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
LAB = ROOT/'cache-popl-release-pub16/vault-rc1'
PRIOR = LAB/'wledger40g'
OLD = LAB/'wledger40c'
VERIFIER = HERE.parent/'popl-complete/rc1_unified_release.py'
VERIFY = '5b5aa5b71326aeed225b4ef280b9e40cadbcfc93f57af703386b01fe813f0729'
MANIFEST = '742999543bce70d7741dc4c6048afe44b55dbce89b5c0292718e0d6ff8a89f91'
TREE = '6b5d79a6b7b6b527ee83b713624d579e04e406983cafa9bb0e467a9dfcf9359b'
SERVICE = '14bca9a8f3dc7ea7c7a5b555461b463cf162d0df3bd6d38e7d79509b08a518c4'
SCENARIO = 'f47e9a6a7d56f3665782304a7c2079c2f69cd227a2cb5ef0bf92c09c19869bbe'
ORIGINAL = '09e9a46fcf994659445a5056db08fb89f5c7c68936d3cf7d6143f5348beb5119'
FRAMES = 'd475d307f2b1f89ff130e6e25f1349b9f293c469327d9b668353ddf70f220101'
OLD_CHECKPOINT = '3838c914fbd65ad7cff96aeef0e6dbc8f955ee1da2a3fd453465ed33b845085d'
HISTORY = 'e59d0cbbee3fd277f73d263994e6cf8489b71721a7bcdaf4c3d142d6db47e8c7'
PREFIXES = ('frontend_api','indexer','zzz_ops','keeper')
CUTOFF = 43


def digest(body):
    return hashlib.sha256(body).hexdigest()


def sha(path):
    return digest(path.read_bytes())


def canonical(data):
    return json.dumps(data,sort_keys=True,allow_nan=False,separators=(',',':')).encode()


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def write(path, raw):
    with path.open('xb') as handle:
        handle.write(raw)


def checked(path, expected):
    need(path.resolve(strict=True)==path and path.stat().st_size<=4<<20,'Bad fixture path')
    raw=path.read_bytes()
    need(digest(raw)==expected,'Fixture digest')
    return raw


def verify(release):
    checked(VERIFIER,VERIFY)
    status=subprocess.run([sys.executable,'-I','-B',str(VERIFIER),'--verify',str(release)],
        check=True,stdin=subprocess.DEVNULL,capture_output=True,timeout=100)
    info=json.loads(status.stdout)
    need(info['mode']=='verified' and info['tree_sha256']==TREE and
         info['manifest_sha256']==MANIFEST and info['service_map_sha256']==SERVICE and
         info['production_approved'] is info['signing_authorized'] is False and
         info['fresh_catalogue_required'] is info['fresh_checkpoint_required'] is True,'Joined assembly')
    pins=json.loads(checked(release/'release/popl.json',MANIFEST))['service_sha256']
    need(digest(json.dumps(pins,sort_keys=True).encode())==SERVICE,'Service pins')
    return pins


def fixture(out, release, checkout, case):
    # Extract the pinned synthetic producer only. It imports the candidate
    # directly, without invoking the previous reader launcher or any old checks.
    source=HERE/'rc_wallet_ledger.py'
    raw=checked(source,SCENARIO)
    pre,sep,_=raw.partition(b'\ndef verified_reader(')
    helpers=raw[raw.index(b'def trusted_helpers('):raw.index(b'def run(')]
    body=raw[raw.index(b'    from rpc import '):raw.index(b'\n    prepare(21)\n')]
    need(sep and body and helpers,'Fixture boundaries')
    content=(pre+helpers+b'def prepare_fixture(out,case,f):\n'+body+
             b'\n    return cfg,s,inner,c,prepare,_Pinned,_Batches\n')
    ns=dict(__file__=str(source),__name__='synthetic')
    exec(compile(content,str(source),'exec'),ns)
    verified=ns['trusted_helpers'](checkout)
    support=HERE/'rc_history.py'
    meta=dict(__file__=str(support),__name__='support')
    exec(compile(checked(support,HISTORY),str(support),'exec'),meta)
    fixtures=checkout/'rehearsal/v12-backend'
    need(all(sha(fixtures/k)==v for k,v in meta['SUPPORT'].items()),'Helper mismatch')
    need(not any(k.split('.')[0] in PREFIXES for k in sys.modules),'Preloaded service')
    sys.path[:0]=[str(release),str(fixtures),str(checkout)]
    return ns['prepare_fixture'](out,case,meta),digest(canonical(verified))


def inventory(root):
    return {f.relative_to(root).as_posix():sha(f) for f in root.rglob('*') if f.is_file()}


def recover(out, release, cfg, pins):
    script=release/'scripts/history-recovery.py'
    need(sha(script)==pins['scripts/history-recovery.py'],'History CLI')
    def cli(*args):
        reply=subprocess.run([sys.executable,'-I','-B',str(script),*map(str,args)],
            cwd=out,stdin=subprocess.DEVNULL,capture_output=True,timeout=100,check=True)
        matches=re.findall(rb'SHA-256: ([0-9a-f]{64})',reply.stdout)
        need(len(matches)==1 and not reply.stderr,'CLI digest')
        return matches[0].decode()
    source=out/'input.json'
    write(source,canonical(cfg))
    archive,restored=out/'archive',out/'restored'
    manifest=cli('backup','--config',source,'--output',archive)
    backup=inventory(archive)
    need(manifest==backup['manifest.json']==cli('verify','--bundle',archive,
        '--manifest-sha256',manifest),'Archive verification')
    receipt=cli('restore','--bundle',archive,'--manifest-sha256',manifest,'--output',restored)
    frozen=inventory(restored)
    need(receipt==frozen['restore.json'] and manifest==cli('verify','--bundle',restored,
        '--manifest-sha256',manifest) and archive!=restored,'Restore verification')
    return manifest,receipt,backup,frozen


def compare(view, prior, source, at, cfg_id, cp, s):
    # Check every byte after binding the changed, independently proved
    # checkpoint, file locations, and count of log rows read from the suffix.
    expected=deepcopy(prior['paths'])
    old=prior['pins']['configuration']
    prefix=sum(1 for row in s._events() if row[0]<=CUTOFF)
    suffix=sum(1 for row in s._events() if CUTOFF<row[0]<=at)
    need(prefix==150 and suffix==7+int(at==93),'Event inventory')
    def update(data):
        if type(data) is dict:
            if 'configuration_sha256' in data:
                need(data['configuration_sha256']==old!=cfg_id,'Unrecognized view')
                data['configuration_sha256']=cfg_id
            if 'checkpoint' in data:
                ref=data['checkpoint']
                need(ref['block_number']==21 and ref['block_hash']==s.hash(21)
                     and ref['sha256']==source['checkpoint'] and data['through_block']==at,'Prior window')
                ref.update(block_number=CUTOFF,block_hash=s.hash(CUTOFF),sha256=cp)
                data.update(logs_examined=prefix+suffix,suffix_logs_examined=suffix)
            for value in data.values():
                update(value)
        elif type(data) is list:
            for value in data:
                update(value)
    update(expected)
    need(canonical(expected)==canonical(view),'Wallet differs from pinned earlier replay')
    return digest(canonical(view))


def exercise(out, release, checkout, case):
    pins=verify(release)
    (cfg,s,inner,c,prepare,Headers,Batches),helpers=fixture(out,release,checkout,case)
    from frontend_api import history_recovery as recovery, runtime_catalogue as runtime
    from frontend_api.earnings_checkpoint_build import BuildBudget, build, publish_candidate
    from frontend_api.earnings_checkpoint import Checkpoint, decode
    from frontend_api.history import HistoryError
    from frontend_api.service import Projection

    source=json.loads(checked(PRIOR/'result.json',ORIGINAL))
    frames=json.loads(checked(PRIOR/'frames.json',FRAMES))
    need(sha(OLD/'checkpoint.json')==OLD_CHECKPOINT,'Old source fixture')
    prepare(21)
    rpc=Headers(s,inner,c)
    block=dict(blockHash=s.hash(CUTOFF),requireCanonical=True)
    prepare(CUTOFF)
    rpc.states[s.hash(CUTOFF)]=Batches(inner.responses.copy(),c)
    cats=out/'catalogue.json'
    pin=runtime.publish(runtime.create(cfg,rpc,block),cats)
    check=runtime.check(cfg,cats,pin)
    need(check['all_ethereum_keccak_recomputed'] and check['runtime_count']==46,'Runtime catalogue')
    targets={feed['price_policy']['policy'][key]['source']:feed['price_policy']['policy'][key]['expectedCodeHash']
             for feed in cfg['earnings_history']['prices']['feeds'] for key in ('primary','secondary')}
    actual=dict(runtime.reviewed_pins(cfg))
    need(len(targets)==12 and targets.items()<=actual.items(),'Missing dual feed')
    cfg['runtime_catalogue']=dict(schema=1,path=str(cats),sha256=pin)
    model=Projection(cfg,rpc,clock=lambda:s.timestamp(rpc.safe))
    cp=out/'checkpoint.json'
    budget=BuildBudget(seconds=300,calls=32768,posts=65536)
    cp_hash=publish_candidate(cp,build(model.earnings_history,CUTOFF,budget=budget))
    record=json.loads(checked(cp,cp_hash))
    need(record['schema']==2 and decode(record['anchor'])['number']==CUTOFF and
         cp_hash!=source['checkpoint'],'Fresh checkpoint')
    try:
        Checkpoint(dict(path=str(OLD/'checkpoint.json'),sha256=OLD_CHECKPOINT),model.earnings_history)
    except HistoryError as exc:
        need('semantic source changed' in str(exc),'Old source did not stop at identity')
    else:
        raise ValueError('Original checkpoint was admitted')
    cfg['earnings_history']['checkpoint']=dict(path=str(cp),sha256=cp_hash)
    bodies=inventory(runtime.body_directory(cats))
    manifest,receipt,backup,frozen=recover(out,release,cfg,pins)
    print('Fresh checkpoint, archive and restore verified.',flush=True)
    # Reopen an isolated database copy, keeping the backup and restored
    # artifacts immutable throughout admission and wallet reconciliation.
    restored=out/'restored'
    config=recovery._materialize(recovery.load_config(restored/'profile.json'),restored)
    work=out/'working.sqlite'
    write(work,(restored/'databases/000.sqlite').read_bytes())
    config['history']['database']=str(work)
    config['rpc_urls']=cfg['rpc_urls']
    config['runtime_catalogue']['path']=str(cats)
    api=Projection(config,rpc,clock=lambda:s.timestamp(rpc.safe))
    need(api.identity==digest(canonical({k:v for k,v in config.items() if k!='rpc_urls'})),
         'Restored configuration')
    # At block 91 a checkpoint at 43 would hide the last LP credit by
    # one second. At 92 the exact cutoff excludes it. At 93 another
    # transfer changes who can claim, without creating any new income.
    hashes=[]
    cards=pages=responses=0
    for at in (91,92,93):
        prepare(at)
        rpc.safe=at
        rpc.states[s.hash(at)]=Batches(inner.responses.copy(),c)
        need(s.timestamp(at)-s.timestamp(CUTOFF)==86400+at-92,'Clock')
        if at==91:
            try:
                api.wallet_aggregate(frames[3]['pins']['owner'],at,0)
            except HistoryError as exc:
                need('complete rolling day' in str(exc),'Wrong refusal')
            else:
                raise ValueError('Shorter day was accepted')
            continue
        for frame in frames:
            if frame['expected']['block']!=at:
                continue
            wallet=frame['pins']['owner']
            started=time.monotonic()
            base='/v1/wallets/'+wallet
            view={'/v1/protocol':api.protocol()}
            summary=view[base+'/summary-all/'+str(at)]=api.wallet_summary_all(wallet,at)
            for offset in (0,4):
                page=view[base+f'/aggregate/{at}/{offset}']=api.wallet_aggregate(wallet,at,offset)
                need(page['complete'] and page['earnings']['window']=={
                    'after_timestamp_exclusive':s.timestamp(at)-86400,
                    'through_timestamp_inclusive':s.timestamp(at)},'Day window')
                pages+=1
            for token in summary['token_ids']:
                view[f'/v1/nfts/{token}/card/at/{at}/{s.hash(at)}']=api.card_at(token,at,s.hash(at))
                cards+=1
            responses+=len(view)
            hashes.append(compare(view,frame,source,at,api.identity,cp_hash,s))
            need(time.monotonic()-started<120 and all(len(json.dumps(v).encode())<=1<<20
                 for v in view.values()),'Wallet envelope')
    need((len(hashes),cards,pages,responses)==(6,40,12,64),'Replay inventory')
    count=0
    for name,module in list(sys.modules.items()):
        if name.split('.')[0] in PREFIXES:
            path=Path(module.__file__).resolve(strict=True)
            need(sha(path)==pins[path.relative_to(release).as_posix()],'Unexpected imported file')
            count+=1
    need(inventory(out/'archive')==backup and inventory(restored)==frozen
         and sha(cats)==pin and sha(cp)==cp_hash and inventory(runtime.body_directory(cats))==bodies
         and sha(restored/'checkpoint.json')==cp_hash and sha(OLD/'checkpoint.json')==OLD_CHECKPOINT
         and sha(VERIFIER)==VERIFY and sha(PRIOR/'frames.json')==FRAMES,'Source changed')
    result=dict(script=sha(Path(__file__)),verifier=VERIFY,manifest_sha256=MANIFEST,service_map_sha256=SERVICE,
        tree_sha256=TREE,service_imports=count,helper_sha256=helpers,scenario=SCENARIO,source_history=HISTORY,
        earlier_frames=FRAMES,earlier_receipt=ORIGINAL,old_checkpoint_refused=OLD_CHECKPOINT,
        checked_runtime_pins=46,dual_price_sources=12,catalogue_sha256=pin,checkpoint_sha256=cp_hash,
        checkpoint_block=CUTOFF,checkpoint_sources=len(record['sources']),backup_sha256=manifest,
        restore_sha256=receipt,restored_database_sha256=sha(restored/'databases/000.sqlite'),
        eligibility_seconds=dict(held=86399,accepted=[86400,86401]),synthetic_blocks=[91,92,93],
        wallet_views=len(hashes),wallets=3,cards=cards,pages=pages,responses=responses,
        comparison_sha256=digest(canonical(hashes)),preserved_archives=True,
        scope='Isolated synthetic RPC and fresh checkpoint at a credit block. All restored responses '
              'matched the earlier independently pinned block-21 wallet fixture after verified file binding, '
              'checkpoint and log count changes. No real provider, HTTP, operating state or finality.',
        deployment=False,submitted_transactions=0,sealing=False,production_approved=False)
    write(out/'result.json',(json.dumps(result,sort_keys=True,indent=2)+'\n').encode())
    print('Restored wallets match at both day cutoffs.',flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    for key in ('candidate','fixtures','output'):
        parser.add_argument('--'+key,type=Path,required=True)
    opt=parser.parse_args()
    target=opt.output.absolute()
    need(sys.flags.isolated and sys.flags.dont_write_bytecode and not sys.flags.optimize and
         target.resolve()==target and target.parent==LAB/'work46' and
         re.fullmatch('reader[A-Z][a-z0-9-]*',target.name),'New isolated lab only')
    target.mkdir(mode=0o700,exist_ok=False)
    case=unittest.TestCase()
    try:
        exercise(target,opt.candidate.absolute(),opt.fixtures.absolute(),case)
    finally:
        case.doCleanups()
