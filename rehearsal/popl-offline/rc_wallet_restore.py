"""CLI and reader restore across a pinned dual-price RC1 wallet replay.

The prior scratch directory is read as sealed files only. Source SQLite,
journals, comparison frames and catalogues never open for writes. The
rehearsal has no provider or signer.
"""
import argparse
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time
import unittest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
LAB = ROOT/'cache-popl-release-pub16/vault-rc1'
PRIOR = LAB/'wledger40g'
OLD = LAB/'wledger40c'
SYNTHETIC = 'f47e9a6a7d56f3665782304a7c2079c2f69cd227a2cb5ef0bf92c09c19869bbe'
ORIGINAL = '09e9a46fcf994659445a5056db08fb89f5c7c68936d3cf7d6143f5348beb5119'
FRAMES = 'd475d307f2b1f89ff130e6e25f1349b9f293c469327d9b668353ddf70f220101'
DATABASE = 'be5d2a1104b96033cfd431d8ec4801e4f1445f5d06998a9d29d0b28e2064e55d'
PREVIOUS = '3838c914fbd65ad7cff96aeef0e6dbc8f955ee1da2a3fd453465ed33b845085d'
OLD_INDEX = '2590a17129bff1a01d7b86a1899d95024f8c4d6b80a53971ec73f8c79225e298'
REVIEWER = 'a1d968377f71a03c9f8430a7ad265b65c1b8f5977f73f01db557f71abb7c325e'
LEGACY = '362cf2313d03f5fe933a7a8185f566487b3b6253de4f6f34ca589fab2a419130'
SHARED = 'd40dbf10bf38bf21b5e686941503136cf935c93de766929ab6ac2c47392d0b11'


def need(valid, message):
    if not valid:
        raise ValueError(message)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def inventory(folder):
    files={}
    for path in folder.rglob('*'):
        need(not path.is_symlink() and path.resolve()==path,'File alias')
        if path.is_file():
            files[path.relative_to(folder).as_posix()]=sha(path)
    return files


def copy(source,target):
    with target.open('xb') as handle:
        handle.write(source.read_bytes())
    need(sha(source)==sha(target),'File copy mismatch')


def fixture(folder,node,case,reader,checkout):
    """Reuse only the independently pinned synthetic definitions. Stop before
    creation of any prior checkpoint, catalogue, reviewer or test workload."""
    file=HERE/'rc_wallet_ledger.py'
    raw=file.read_bytes()
    need(hashlib.sha256(raw).hexdigest()==SYNTHETIC,'Fixture pin')
    source,sep,_=raw.partition(b'\n    prepare(21)\n')
    need(sep and raw.count(sep)==1,'Fixture boundary')
    ns=dict(__file__=str(file),__name__='fixture')
    # The fixture producer is local trusted code. No archive bytes are executable.
    inputs=b'\n    return cfg,s,inner,c,prepare,_Pinned,_Batches,proof\n'
    exec(compile(source+inputs,str(file),'exec'),ns)
    folder.mkdir()
    return ns['run'](folder,node,case,reader,checkout)


def canonical(record):
    return json.dumps(record,allow_nan=False,sort_keys=True,separators=(',',':')).encode()


def files_equal(expected,actual,old_identity,new_identity):
    """Only the verified file-location-sensitive configuration pin may change."""
    def bound(value,identity):
        if type(value) is dict:
            if 'configuration_sha256' in value:
                need(value['configuration_sha256']==identity,'Unreviewed view identity')
                value['configuration_sha256']='independently verified'
            for item in value.values():
                bound(item,identity)
        elif type(value) is list:
            for item in value:
                bound(item,identity)
    left,right=deepcopy(expected),deepcopy(actual)
    bound(left,old_identity)
    bound(right,new_identity)
    need(canonical(left)==canonical(right),'Restored response differs')
    return hashlib.sha256(canonical(right)).hexdigest()


def exercise(out,node,case,reader,checkout):
    before=inventory(PRIOR)
    need(before['result.json']==ORIGINAL and before['frames.json']==FRAMES and
         before['history.sqlite']==DATABASE and before['history.sqlite-wal']==hashlib.sha256(b'').hexdigest(),
         'Unknown history inputs or nonempty WAL')
    recorded=json.loads((PRIOR/'result.json').read_bytes())
    need(before['checkpoint.json']==recorded['checkpoint'] and before['catalogue.json']==recorded['catalogue']
         and before['helper-pins.json']==recorded['helper_pins_sha256'],'Prior records differ')
    need(sha(OLD/'checkpoint.json')==PREVIOUS and sha(OLD/'catalogue.json')==OLD_INDEX,'Old refusal inputs')
    corrected=HERE/'rc_wallet_restore_review.py'
    legacy=ROOT/'scripts/review-history-restore.py'
    need(sha(corrected)==REVIEWER and sha(legacy)==LEGACY and
         sha(ROOT/'zzz_ops/history_restore_review.py')==SHARED,'Review source pin')
    cfg,s,inner,c,prepare,Headers,Batches,proof=fixture(out/'generated',node,case,reader,checkout)
    from frontend_api import history_recovery as recovery, runtime_catalogue as runtime
    from frontend_api.service import Projection
    service=reader/'service'
    script=service/'scripts/history-recovery.py'
    need(sha(script)==proof['service_sha256']['scripts/history-recovery.py'] and
         sha(reader/'READER.json')==recorded['reader_manifest'] and sha(Path(runtime.__file__))==recorded['after'],
         'Corrected service differs')
    # This retained, stationary lab fixture has no uncheckpointed WAL bytes.
    # An operator must use the backup CLI on any active database.
    db=out/'source.sqlite'
    copy(PRIOR/'history.sqlite',db)
    cp=out/'checkpoint.json'
    copy(PRIOR/'checkpoint.json',cp)
    external=out/'outside.json'
    copy(PRIOR/'catalogue.json',external)
    shutil.copytree(runtime.body_directory(PRIOR/'catalogue.json'),runtime.body_directory(external))
    cfg['history']['database']=str(db)
    cfg['earnings_history']['checkpoint']=dict(path=str(cp),sha256=recorded['checkpoint'])
    cfg['runtime_catalogue']=dict(schema=1,path=str(external),sha256=recorded['catalogue'])
    need(runtime.check(cfg,external,recorded['catalogue'])['runtime_count']==46,'Source price pins')
    config=out/'input.json'
    with config.open('xb') as handle:
        handle.write(canonical(cfg))
    archive,restored=out/'archive',out/'restored'
    successes,refused=[],[]

    def invoke(label,entry,args,failure=None):
        result=subprocess.run([sys.executable,'-I','-B',str(entry),*map(str,args)],
                 cwd=out,stdin=subprocess.DEVNULL,capture_output=True,timeout=95)
        if failure is not None:
            need(result.returncode==1 and not result.stdout and failure.encode() in result.stderr,
                 'Wrong refusal at '+label)
            refused.append(label)
            return
        need(result.returncode==0 and not result.stderr,'Operation failed at '+label)
        successes.append(label)
        return result.stdout.decode()

    def history(args,label,failed=False):
        result=invoke(label,script,args,'History recovery failed.' if failed else None)
        if not failed:
            values=re.findall(r'SHA-256: ([0-9a-f]{64})',result)
            need(len(values)==1,'Missing CLI pin')
            return values[0]
    manifest=history(['backup','--config',config,'--output',archive],'backup')
    need(sha(archive/'manifest.json')==manifest,'Archive pin')
    old_archive=inventory(archive)
    def common(path):
        return ['--bundle',path,'--manifest-sha256',manifest]
    need(history(['verify',*common(archive)],'verify archive')==manifest,'Backup verify')
    receipt=history(['restore',*common(archive),'--output',restored],'restore')
    need(sha(restored/'restore.json')==receipt,'Restore pin')
    frozen=inventory(restored)
    expected=inventory(runtime.body_directory(external))
    need(history(['verify',*common(restored)],'verify restored')==manifest,'Restore verify')
    print('Archive, verified snapshot and restore receipt matched.',flush=True)
    data=dict(restored=restored,manifest_sha256=manifest,receipt_sha256=receipt,
              catalogue=external,vault=c['vault'],vault_code_hash=recorded['vault_runtime'])
    def joint(label,failure=None,old=False,package=reader,**kwargs):
        options=[] if old else ['--reader',package]
        for key,value in {**data,**kwargs}.items():
            options.extend(['--'+key.replace('_','-'),value])
        result=invoke(label,legacy if old else corrected,options,
                      None if failure is None else 'Restore review stopped at '+failure+'.')
        if result is not None:
            summary=json.loads(result)
            need(summary['files_match'] and not any(summary[k] for k in ('installed','production_approved',
                 'canonical_state_verified','ready_for_submission')) and summary['offline_only'] and
                 summary['catalogue_sha256']==recorded['catalogue'] and
                 summary['checkpoint_sha256']==recorded['checkpoint'] and summary['window_seconds']==86400 and
                 summary['runtime_count']==46 and summary['reader_manifest_sha256']==recorded['reader_manifest']
                 and summary['service_map_sha256']==recorded['service_map'] and
                 summary['manifest_sha256']==manifest and summary['receipt_sha256']==receipt,
                 'Unexpected joined review')
            return summary
    review=joint('joined corrected review')
    print('Joined corrected review passed.',flush=True)
    joint('original review imports old reader','history verification',old=True)
    joint('unassembled package','reader admission',package=out/'generated')
    joint('archive has no receipt','restore receipt',restored=archive)
    joint('receipt digest','restore receipt',receipt_sha256='1'*64)
    joint('Vault identity','Vault identity',vault_code_hash='0x'+'1'*64)
    joint('prior catalogue','external catalogue',catalogue=OLD/'catalogue.json')
    broken=out/'partial.json'
    copy(external,broken)
    bodies=runtime.body_directory(broken)
    bodies.mkdir()
    # Omit exactly one required feed body from a new copy.
    price=cfg['earnings_history']['prices']['feeds'][0]['price_policy']['policy']['primary']
    name=hashlib.sha256(bytes.fromhex(inner.codes[price['source']][2:])).hexdigest()+'.bin'
    need(name in expected,'Missing feed body')
    for key in expected:
        if key!=name:
            copy(runtime.body_directory(external)/key,bodies/key)
    joint('missing source body','missing catalogue body',catalogue=broken)
    with (bodies/name).open('xb') as handle:
        handle.write(bytes.fromhex('60006000'))
    joint('altered source body','catalogue body digest',catalogue=broken)
    mismatch=out/'inconsistent'
    shutil.copytree(restored,mismatch,ignore=shutil.ignore_patterns('checkpoint.json'))
    copy(OLD/'checkpoint.json',mismatch/'checkpoint.json')
    history(['verify',*common(mismatch)],'old checkpoint',True)
    history(['restore',*common(archive),'--output',restored],'existing restore target',True)
    joint('checkpoint mismatch','history verification',restored=mismatch)
    print('Adverse controls rejected',len(refused),flush=True)


    # Restore receipts are sealed. Reopen *only* a separate copy of their
    # SQLite contents. Never substitute a current live URL into this lab.
    cfg2=recovery._materialize(recovery.load_config(restored/'profile.json'),restored)
    need(not Path(cfg2['runtime_catalogue']['path']).exists(),'Unexpected embedded catalogue')
    work=out/'working.sqlite'
    copy(restored/'databases/000.sqlite',work)
    cfg2['history']['database']=str(work)
    cfg2['runtime_catalogue']['path']=str(external)
    cfg2['rpc_urls']=cfg['rpc_urls']
    need(sha(restored/'checkpoint.json')==recorded['checkpoint'],'Restored checkpoint')
    def identity(obj):
        return hashlib.sha256(canonical({k:v for k,v in obj.items() if k!='rpc_urls'})).hexdigest()
    prior=deepcopy(cfg)
    prior['history']['database']=str(PRIOR/'history.sqlite')
    prior['runtime_catalogue']['path']=str(PRIOR/'catalogue.json')
    prior['earnings_history']['checkpoint']['path']=str(PRIOR/'checkpoint.json')
    old=identity(prior)
    prepare(21)
    rpc=Headers(s,inner,c)
    api=Projection(cfg2,rpc,clock=lambda:s.timestamp(rpc.safe))
    need(old!=api.identity==identity(cfg2),'Configuration rebinding')
    frames=json.loads((PRIOR/'frames.json').read_bytes())
    hashes=[]
    cards=pages=views=0
    current=None
    for frame in frames:
        h=frame['expected']['block']
        wallet=frame['pins']['owner']
        if h!=current:
            prepare(h)
            rpc.safe=current=h
            rpc.states[s.hash(h)]=Batches(inner.responses.copy(),c)
        started=time.monotonic()
        base='/v1/wallets/'+wallet
        paths={'/v1/protocol':api.protocol()}
        summary=paths[base+'/summary-all/'+str(h)]=api.wallet_summary_all(wallet,h)
        for offset in (0,4):
            paths[base+f'/aggregate/{h}/{offset}']=api.wallet_aggregate(wallet,h,offset)
            pages+=1
        for token in summary['token_ids']:
            paths[f'/v1/nfts/{token}/card/at/{h}/{s.hash(h)}']=api.card_at(token,h,s.hash(h))
            cards+=1
        need(frame['stamp']==s.timestamp(h) and frame['pins']['configuration']==old,'Unmatched baseline')
        hashes.append(files_equal(frame['paths'],paths,old,api.identity))
        views+=len(paths)
        need(all(len(json.dumps(v).encode())<=1<<20 for v in paths.values()) and
             time.monotonic()-started<120,'Wallet envelope')
    need((len(hashes),cards,pages,views)==(12,80,24,128),'Response scope')
    need(review==joint('post-read corrected review'),'Recheck')
    need(before==inventory(PRIOR) and inventory(archive)==old_archive and inventory(restored)==frozen and
         expected==inventory(runtime.body_directory(external)) and sha(db)==DATABASE and
         sha(cp)==recorded['checkpoint'] and sha(external)==recorded['catalogue'] and
         sha(OLD/'checkpoint.json')==PREVIOUS and sha(OLD/'catalogue.json')==OLD_INDEX,'Input drift')
    result=dict(script=sha(Path(__file__)),reviewer=REVIEWER,old_reviewer=LEGACY,checker=SHARED,previous=ORIGINAL,
        producer=SYNTHETIC,reader_manifest=recorded['reader_manifest'],service_map=recorded['service_map'],
        helper_pins=recorded['helper_pins_sha256'],recovery_cli=sha(script),manifest_sha256=manifest,
        receipt_sha256=receipt,catalogue=recorded['catalogue'],checkpoint=recorded['checkpoint'],
        history_database=DATABASE,restored_database=sha(restored/'databases/000.sqlite'),prior_frames=FRAMES,
        prior_checkpoint_refused=PREVIOUS,prior_index_refused=OLD_INDEX,checkpoint_block=review['checkpoint_block'],
        tip=review['restored_tip']['number'],runtime_count=review['runtime_count'],window_seconds=review['window_seconds'],
        wallets=3,heights=[90,91,92,93],wallet_views=len(hashes),cards=cards,pages=pages,verified_responses=views,
        response_digest=hashlib.sha256(canonical(hashes)).hexdigest(),refused=refused,successes=successes,
        preserved_files=len(before),
        scope='Offline stationary mixed-owner wallet fixture. Exact every response except verified configuration '
              'rebinding. Synthetic getter/header replies. No external service, live RPC, lineage, concurrency, '
              'full-scale, host-loss or production qualification.',
        production_approved=False,sealing=False,deployment=False,submitted_transactions=0)
    with (out/'result.json').open('xb') as handle:
        handle.write((json.dumps(result,sort_keys=True,indent=2)+'\n').encode())
    print('Restored wallet view comparisons passed.',flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--node',type=Path,required=True)
    parser.add_argument('--reader',type=Path,required=True,help='Verified package containing READER.json and service')
    parser.add_argument('--fixtures',type=Path,required=True,help='Clean checkout containing tests_python')
    args=parser.parse_args()
    out=args.output.absolute()
    need(sys.flags.isolated and sys.flags.dont_write_bytecode and out.parent==LAB and
         out.resolve()==out and re.fullmatch('wrestore41[a-z0-9-]+',out.name),'New lab only')
    out.mkdir(mode=0o700)
    case=unittest.TestCase()
    try:
        exercise(out,args.node.resolve(strict=True),case,args.reader.resolve(strict=True),
            args.fixtures.resolve(strict=True))
    finally:
        case.doCleanups()
