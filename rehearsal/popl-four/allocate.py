"""Reconstruct cumulative shares per bucket at every restart, including dormant ordinals."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from four import cli, project_at, resume, checkpoint, need, principal, number, hash_rows
from exit4 import backing
from ledger4 import transfer

CLOSED='e8ce056df0e4d614815d833e61a45c1c095559ee9d71cc9d9a283c3aa0251e25'


def calculate(s):
    keys=s.book['keys']
    shares=[0]*4
    for b,q in s.book['entries'].values():shares[b]+=q
    assigned=[0]*4
    amounts={}; rows=[]; states=[]
    gross=[s.book['gross'][str(k)] for k in range(4)]
    for i,token in enumerate(s.ids):
        n=str(i+1)
        if n in s.book['entries']:
            b,q=s.book['entries'][n]
            x=assigned[b]
            amounts[n]=[(x+q)*v//shares[b]-x*v//shares[b] for v in gross[b]]
            assigned[b]+=q
            need(min(amounts[n])>0,'Expected a funded pair')
            row=[token,keys[b],*amounts[n]]
        else:
            amounts[n]=[0,0]
            row=None
        rows.append(row)
        states.append([[shares[k],*legs,assigned[k],*[v*assigned[k]//shares[k] for v in legs],1]
                      for k,legs in enumerate(gross)])
    need(assigned==shares and len(amounts)==len(set(s.ids))==1000,'Partition')
    return amounts,rows,states


def verify(s,upto):
    amounts,_,states=calculate(s)
    for i,token in enumerate(s.ids):
        want=[0,0,0] if i>=upto else [*amounts[str(i+1)],257 if i+1 in s.book.get('paid',[]) else 1]
        need(principal(s,token)==want,'Incorrect principal flag or amount '+str(i+1))
    need(s.one('migration','allocationCursor()')==upto+1 and
         s.one('migration','exitPhase()')==(3 if upto==1000 else 2),'Cursor after restart')
    for k,b in enumerate(s.book['keys']):
        want=states[upto-1][k] if upto else [*states[-1][k][:3],0,0,0,1]
        need(s.get('migration','bucketSettlement(uint256)',b)==want,'Settlement after restart')
    backing(s)
    return amounts


def run(args):
    seed=resume(args.prefix,'closed',CLOSED)
    for start in range(0,1000,256):
        with project_at(args,seed,'allocation'+str(start)) as s:
            verify(s,start)
            amounts,rows,states=calculate(s)
            send=lambda who,n:s.tx(who,'migration','allocatePrincipal(uint256)',n)
            if not start:
                s.reject('unauthorized allocation',send(s.other,32),'Unauthorized')
                s.reject('allocation overflow',send(s.gov,33),'InvalidState')
            if start==256:
                transfer(s,32,s.other)
                transfer(s,513,s.other)
                s.reject('early payout',s.tx(s.gov,'migration','distributePrincipal(uint256[])',32,1,s.ids[0]),'InvalidState')
            for n in range(start,min(1000,start+256),32):
                _,tr=s.step('allocate',send(s.gov,32))
                end=min(1000,n+32)
                need([r for r in rows[n:end] if r]==s.events(tr,'migration',
                     'PrincipalAllocated(uint256,uint256,uint256,uint256)'),'Wrong allocation logs')
                need(s.get('migration','principalOf(uint256)',s.ids[end-1])==amounts[str(end)]+[1,0],
                     'Incorrect tail')
                verify(s,end)
            if end==1000:
                s.reject('already allocated',send(s.gov,1),'InvalidState')
                s.book['due']=amounts
                s.book['paid']=[]
                s.results['allocation']=dict(active=len(s.book['entries']),dormant=1000-len(s.book['entries']),
                    checkpoints=32,reloads=3,all_ordinal_amounts_sha256=hash_rows(amounts),by_bucket=states[-1])
            seed=checkpoint(s,'through'+str(end))


if __name__=='__main__':run(cli())
