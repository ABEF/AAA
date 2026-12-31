"""One interrupted projected exit. Compare all retry IDs against independent raw allocations."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from dense import restore,project_at,cli,need,number,record,owner
from joined import snapshot,claim_config
from review import assess
from allocate import calculate

PIN='925487fb1a79c73e9a092ff069b4442cab9dffe6b4d9d101946b50dd99c146d1'


def verify(args):
    with project_at(args,restore(args.prefix/'private-paid384.gz',PIN),'progress') as s:
        cfg,_=claim_config(s)
        p=assess(s,snapshot(s),cfg)
        groups=p['for_fresh_review']['standard']
        need([v for group in groups for v in group]==list(map(str,s.ids[384:])) and
             [len(g) for g in groups]==[32]*19+[8] and not p['receipts'] and
             p['totals']==dict(paid=384,unpaid=616),'Incomplete reconciliation')
        due,_,_=calculate(s)
        for i,row in enumerate(p['positions'],1):
            n,token,who,b,q,eth,zzz,status=row
            key,shares=s.book['entries'][str(i)]
            need(i==n and str(s.ids[n-1])==token and who==owner(s,n) and int(q)==shares and
                 int(p['terminal']['settlement_buckets'][b]['bucket'])==s.book['keys'][key] and
                 [int(eth),int(zzz)]==due[str(n)] and status==('paid' if n<=384 else 'unpaid'),'Wrong row')
        print('Checked 1000 cards, 616 candidate IDs across 20 reviews',s.node.calls)


if __name__=='__main__':verify(cli())
