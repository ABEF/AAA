"""Run the packaged operator tool on the isolated exit captures."""
from pathlib import Path
import runpy
import sys
import time
sys.path.insert(0,str(Path(__file__).resolve().parent))
from tape import captured,cli,Projection,sha,need,record,json,number,claim_config,digest,capsule
from zzz_ops import operator_review as offline
from zzz_ops.manual_lp_review import EXTRAS

tool=runpy.run_path(str(capsule/'scripts/reconcile-principal.py'))


def assess(s,rpc,cfg,hashes=()):
    catalog=offline.FixedArtworkCatalog(capsule,guarded_only=True)
    identity=Projection(cfg,rpc,clock=lambda:s.stamp).identity
    extras={name:dict(address=s.a[name],code_hash=digest(bytes.fromhex(s.accounts[s.a[name]]['code'][2:])))
            for name in sorted(EXTRAS)}
    policy=dict(schema=1,projection_sha256=identity,reference_sha256=catalog.reference_sha256,
                source_snapshot_sha256=catalog.source_snapshot_sha256,extra_contracts=extras,governance=s.gov,
                fee_policy=claim_config(s)[1])
    start=time.monotonic()
    report=tool['reconcile'](cfg,policy,catalog,hashes,rpc=rpc,clock=lambda:s.stamp+int(time.monotonic()-start))
    data=tool['serialize'](report)
    dest=s.folder/'private-review.json'
    tool['write_exclusive'](dest,data)
    try:tool['write_exclusive'](dest,b'overwrite')
    except FileExistsError:need(dest.read_bytes()==data,'Overwritten review')
    else:raise ValueError('Reused review name')
    print('Reconciled',report['totals'],len(data),sha(dest),round(time.monotonic()-start,2),flush=True)
    return report


def run(args):
    with captured(args) as (s,rpc,cfg):
        batch,=[h for h,item in rpc.bodies.items() if item['input'].startswith(tool['SELECTOR'])]
        cfg.pop('history')
        cfg.pop('earnings_history')
        cfg.pop('wallet_summary_batch')
        cfg.pop('wallet_read_batch')
        report=assess(s,rpc,cfg,[batch])
        events=report['receipts'][0]['outcomes']
        need(events==[[1,'paid',s.gov],[2,'paid',s.other],[4,'no_event',None],[5,'paid',s.gov]] and
            report['positions'][0][2]==s.other and report['totals']==dict(paid=3,zero=3,unpaid=4)
            and report['for_fresh_review']==dict(standard=[[str(s.ids[i-1]) for i in [3,6,9,10]]],
                                                  previously_deferred=[]),'Payment or transfer confusion')
        print('Actual batch outcomes and new ownership confirmed')

if __name__=='__main__':run(cli())
