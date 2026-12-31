"""RC1 distinct receivers and small gas false success. Call-only local projections."""
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
from rc_payout import (MANIFEST, BOUND_SHA, POP, Scenario, candidate, hash_rows, need,
                       number, record, rights, screen, terminal)
from fanout import restart, owners
from maximum import FANOUT, generated
from revenue import mixed


def distribute(s,holders,amounts,rows):
    remaining = amounts[:]
    address = dict(zip(s.ids,holders,strict=True))
    paid = []
    order = list(reversed(s.ids))
    zzz = s.accounts[s.a['zzz']]['storage']
    batch = lambda ids:s.tx(s.gov,'migration','distributePrincipal(uint256[])',32,len(ids),*ids)
    s.reject('oversized payout',batch(order[:33]),'InvalidState')
    s.reject('external self call',s.tx(s.gov,'migration','payCurrentOwner(uint256)',order[0]),'Unauthorized')
    stipend = s.one('protocol_policy','payoutGas()')
    for start in range(0,len(order),32):
        ids = order[start:start+32]
        tx = batch(ids)
        if start==0:
            estimate = number(s.call('eth_estimateGas',tx))
            padded = (estimate*125+99)//100
            low = dict(tx,gas=hex(padded))
            tr = s.trace(low)
            need(21000<=estimate<=padded<stipend+60000 and not tr.get('error') and
                 not tr.get('logs') and number(tr['output'])==0 and set(s.trace(low,True)['post'])<={s.gov},
                 'Changed low-gas stop')
            s.results['low_gas'] = dict(entries=32,estimate=estimate,padded=padded,stipend=stipend,
                                         returned=0,logs=0,threshold=stipend+60000)
        result,tr = s.step('distribute',tx,distribution=True)
        events = s.events(tr,'migration','PrincipalPaid(uint256,address,address,uint256,uint256)')
        need(result==[len(ids)] and len(events)==len(ids) and
             not s.events(tr,'migration','PrincipalDeferred(uint256)'),'Unexpected deferral')
        slots = s.state[s.a['zzz']]['stateDiff']
        for id_,event in zip(ids,events,strict=True):
            who,amt = address[id_],rows[id_]
            need(who not in s.accounts and not rights._get(zzz,0,number(who)) and min(amt)>0 and
                 event==[id_,number(who),number(who),*amt] and terminal.principal(s,id_)==amt+[257] and
                 s.cash(who,0)==amt[0] and rights._get(slots,0,number(who))==amt[1],'Receiver discrepancy')
            remaining = [a-b for a,b in zip(remaining,amt,strict=True)]
            paid.append(event)
        last=ids[-1]
        need(s.cash(address[last],s.legs[1])==rows[last][1] and
             s.get('migration','claimablePrincipal(uint256)',last)==[0,0] and
             remaining==[s.cash('migration',x) for x in s.legs]==
             [s.one('migration',name+'()') for name in ('remainingETH','remainingZZZ')],'Unpaid backing')
        if start%256==0:
            print('Checked exact payouts',len(paid),flush=True)
    need(len(paid)==len(set(holders))==1000 and remaining==[0,0],'Incomplete distribution')
    s.results['distribution'] = dict(receivers=1000,reverse_ordinal=True,batches=32,
        confirmed_by_trace_and_balance_sha256=hash_rows(paid),remaining=remaining)


def run():
    cli=screen.parser()
    cli.add_argument('--capsule',type=Path,required=True)
    opt=cli.parse_args()
    out=opt.output.resolve()
    out.mkdir(exist_ok=False)
    screen.load(opt.population/'population.json',POP)
    ctx,info,accounts,node=screen.restart(opt,out)
    with node as local:
        s=Scenario(local,ctx,info,accounts,out)
        body=candidate(opt.capsule.resolve(strict=True),s)
        genesis=generated(s)
        holders=owners(s)
        code=s.state
        # The old overlay supplies only a funded growth + transfer predecessor.
        # Neither the old closure, allocation, payouts nor any old receipt is reused.
        s.state=screen.load(Path('cache-lifecycle-fanout-1/private-fanout.json'),FANOUT)
        with restart(s,genesis,'grown'):
            grown=s.node
            s.state=code
            s.group=s.get('vault','group(uint256)',s.bucket)
            need(s.group[:2]==[s.pool,s.main] and s.one('liquidity','secondaryId(uint256)',s.main)==s.residual,
                 'Grown custody')
            slots=s.accounts[s.a['nft']]['storage']
            need(all(rights._get(slots,2,id_)==number(who) and rights._get(slots,3,number(who))==1
                     for id_,who in zip(s.ids,holders,strict=True)),'Fanout ownership')
            need(s.one('royalties','activationCount()')==1000 and s.one('royalties','totalWeight()')==1500,
                 'Grown cohort')
            total,amounts=terminal.close(s)
            rows=terminal.allocate(s,total,amounts,1000)
            need(s.state[s.a['vault']]['code']==body,'Vault code drift')
            s.state={k:{x:y for x,y in v.items() if x!='code'} for k,v in s.state.items()}
            s.results['allocated_projection']=hash_rows(s.state)
            with restart(s,genesis,'ready'):
                ready=s.node
                s.state=code
                need(s.one('migration','exitPhase()')==3 and s.one('migration','allocationCursor()')==1001 and
                     amounts==[s.cash('migration',i) for i in s.legs] and
                     all(terminal.principal(s,entry)==row+[1] for entry,row in rows.items()),'Allocated projection')
                distribute(s,holders,amounts,rows)
                mixed(s,holders[0],s.ids[0])
                need(s.state[s.a['vault']]['code']==body and not any(s.cash('migration',x) for x in s.legs),
                     'Runtime or principal drift')
        need(local.head()==s.head and not local.reconstruct,'Synthetic anchor')
    need(all(n.child.poll() is not None for n in (local,grown,ready)),'Unclosed process')
    req=sum(n.calls for n in (local,grown,ready))
    record(out/'result.json',dict(manifest=MANIFEST,bound_vault=BOUND_SHA,anvil=screen.lab.ANVIL,
        base_graph=screen.GRAPH_SHA,base_anchor=s.head['hash'],fanout=FANOUT,costs=s.costs,
        rejections=s.rejections,checks=s.results,requests=req,deployment=False,submitted_transactions=0,
        sealing=False,production_approved=False))
    print('RC1 all holders complete',len(s.costs),len(s.rejections),req)


if __name__=='__main__':
    run()
