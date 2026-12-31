"""Only simulated reads and calls on the saved 384-paid cut. Never submit a payout."""
from pathlib import Path
import runpy
import sys
import time
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'popl-dense'))
from dense import project_at,restore,sha,need,number,record,screen,transfer,owner
from review import tool,capsule,claim_config,digest,EXTRAS,offline,Projection
from joined import snapshot
from progress import PIN

planner=runpy.run_path(str(capsule/'scripts/plan-principal.py'))
REFERENCE='2299fd85064a9090018077e686accc966d103fcd26c20468e4c087f20bb93ef5'


def run(args):
    with project_at(args,restore(args.prefix/'term1/private-paid384.gz',PIN),'progress') as s:
        if args.stage=='mixed':
            transfer(s,385,s.a['access'])
            transfer(s,386,s.other if owner(s,386)!=s.other else s.gov)
        cfg,fee=claim_config(s)
        rpc=snapshot(s)
        catalog=offline.FixedArtworkCatalog(capsule,guarded_only=True)
        identity=Projection(cfg,rpc,clock=lambda:s.stamp).identity
        extras={name:dict(address=s.a[name],code_hash=digest(bytes.fromhex(s.accounts[s.a[name]]['code'][2:])))
                for name in sorted(EXTRAS)}
        policy=dict(schema=1,projection_sha256=identity,reference_sha256=catalog.reference_sha256,
                    source_snapshot_sha256=catalog.source_snapshot_sha256,extra_contracts=extras,governance=s.gov,
                    fee_policy=fee)
        start=time.monotonic()
        def clock():return s.stamp+int(time.monotonic()-start)
        if args.stage=='read':
            ref=screen.load(args.prefix/'rev1/private-review.json',REFERENCE)
            report=tool['reconcile'](cfg,policy,catalog,[],rpc=rpc,clock=clock,batch_reads=True)
            out=args.output/'private-review.json'
            tool['write_exclusive'](out,tool['serialize'](report))
            print('Different keys',[k for k in ref if report.get(k)!=ref[k]],s.node.calls,sha(out))
            need(report.pop('principal_read_profile')=='static_page_1' and ref==report and
                 len(report['positions'])==1000 and report['totals']==dict(paid=384,unpaid=616),
                 'Reconciliation differs')
            print('Identical report',s.node.calls,round(time.monotonic()-start,3))
            return
        mixed=args.stage=='mixed'
        if args.stage=='partial':fee['max_gas_limit']='750000'
        ids=[str(s.ids[i-1]) for i in ([1,385,386,387] if mixed else range(385,417))]
        selection=dict(schema=1,action='distribute_principal',parameters={'nft_ids':ids},
                       expires_at=str(s.stamp+240),review_notes_sha256='aa'*32,evidence_sha256=['bb'*32])
        if args.stage=='drift':
            # Model a changed response between the group probe and normal dual review.
            # Only the lab overlay moves. No chain transaction or downstream review.
            class Shift:
                active=rpc
                changed=False
                def call(self,method,params=None):
                    res=self.active.call(method,params)
                    if method=='eth_call' and not self.changed and params[0]['data'].startswith(tool['SELECTOR']):
                        transfer(s,386,s.other if owner(s,386)!=s.other else s.gov)
                        self.active=snapshot(s)
                        self.changed=True
                    return res
            moved=Shift()
            try:planner['plan'](cfg,policy,selection,catalog,rpc=moved,clock=clock)
            except planner['ManagementBlocked'] as e:
                need(moved.changed and e.code=='state_changed_reconcile_again','Unexpected blocker '+e.code)
                print('Changed recipient refused',e.code,s.node.calls)
                return
            raise ValueError('Accepted substituted recipient')
        result=planner['plan'](cfg,policy,selection,catalog,rpc=rpc,clock=clock)
        out=args.output/'private-plan.json'
        tool['write_exclusive'](out,offline.render(result))
        review=result['next_unsigned_review']
        print('Trials',result['count_probes'][:4],len(result['count_probes']),flush=True)
        entries=review['snapshot']['controls']['payout']['selected_entries']
        first=[r['token_id'] for r in entries]
        later=result['later_groups_for_fresh_review']
        need(first+[i for g in later for i in g]==(ids[2:] if mixed else ids) and
             result['skipped']==([[ids[0],'already_paid']] if mixed else []) and
             result['isolated_no_progress']==([ids[1]] if mixed else []) and
             not result['ready_for_submission'] and all(owner(s,r['ordinal'])==r['owner'] for r in entries)
             and (mixed or 0<len(first)<32 and len(later)>0),'Wrong split or recipient')
        print('Reviewed',len(first),'later',list(map(len,later)),s.node.calls,sha(out),round(time.monotonic()-start,3))


if __name__=='__main__':
    parser=screen.parser()
    parser.add_argument('--prefix',type=Path,required=True)
    parser.add_argument('--stage',choices=['read','mixed','partial','drift'],required=True)
    args=parser.parse_args()
    args.output.mkdir(exist_ok=False)
    run(args)
