"""Compare the new page program with saved scalar results on a mixed, mined cut."""
from pathlib import Path
import sys
import time
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'popl-dense'))
sys.path.insert(0,str(Path(__file__).resolve().parent))
from forks import parent_chain,Archive,ACCOUNTS,cli,need,screen,sha
from review import tool,capsule,claim_config,digest,EXTRAS,offline,Projection

REFERENCE='5484f2fab8e35ae9197c84eeb0bfc56ba15ca8f9f63b31c1bab1894a0f6bf3c6'


def run(args):
    prior=screen.load(args.prefix/'op2/private-review.json',REFERENCE)
    with parent_chain(args) as (s,tape):
        s.node.reconstruct=False
        s.head=s.node.head()
        s.accounts=screen.load(args.prefix/'chain1/private-accounts.json',ACCOUNTS)
        rpc=Archive(s,tape)
        rpc.state_height=51
        cfg,_=claim_config(s)
        cfg.update(deployment_block_hash=rpc.blocks[1]['hash'],assets=cfg['assets'][:3])
        catalog=offline.FixedArtworkCatalog(capsule,guarded_only=True)
        extras={name:dict(address=s.a[name],code_hash=digest(bytes.fromhex(s.accounts[s.a[name]]['code'][2:])))
                for name in sorted(EXTRAS)}
        policy=dict(schema=1,projection_sha256=Projection(cfg,rpc,clock=lambda:s.stamp).identity,
                    reference_sha256=catalog.reference_sha256,source_snapshot_sha256=catalog.source_snapshot_sha256,
                    extra_contracts=extras,governance=s.gov,fee_policy=claim_config(s)[1])
        tx,=[h for h,item in rpc.bodies.items() if item['input'].startswith(tool['SELECTOR'])]
        start=time.monotonic()
        result=tool['reconcile'](cfg,policy,catalog,[tx],rpc=rpc,batch_reads=True,
                                 clock=lambda:s.stamp+int(time.monotonic()-start))
        out=s.folder/'private-review.json'
        tool['write_exclusive'](out,tool['serialize'](result))
        need(result.pop('principal_read_profile')=='static_page_1' and result==prior and
             result['totals']==dict(paid=3,zero=3,unpaid=4),'Receipt or mixed inventory changed')
        print('Mined cut, all rows and receipt identical',sha(out))


if __name__=='__main__':run(cli())
