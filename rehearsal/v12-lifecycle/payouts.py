"""Resume a fully allocated maximum-population simulation and reconcile each receiver."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from session import run, need, number, screen, record, hash_rows, rights
from fanout import restart, owners
from maximum import generated, FANOUT
from terminal import principal
from contextlib import contextmanager

READY = '0976642286ce972f6286168ddee86575131e2f90b59eb3e26edc34f9c9a4807b'


@contextmanager
def resume(s):
    genesis = generated(s)
    holders = owners(s)
    s.state = screen.load(Path('cache-lifecycle-fanout-1/private-fanout.json'),FANOUT)
    receipt = screen.load(Path('cache-lifecycle-maximum-1/private-ready.json'),READY)
    with restart(s, genesis, 'grown'):
        need(s.node.head()['hash']==receipt['header'],'Different transfer branch')
        s.state = receipt['overlay']
        with restart(s, genesis, 'ready'):
            need(s.one('migration','exitPhase()')==3 and s.one('migration','allocationCursor()')==1001 and
                 receipt['totals']==[s.cash('migration',i) for i in s.legs] and
                 s.one('access','lpExitStarted()')==s.one('access','paused()')==1,'Incomplete restore')
            yield holders,receipt


def payouts(s,holders,receipt):
    tokens = s.accounts[s.a['zzz']]['storage']
    remaining = receipt['totals'][:]
    rows = {}
    for i,(id_,who,amt) in enumerate(zip(s.ids,holders,receipt['ordered'],strict=True)):
        need(who not in s.accounts and not rights._get(tokens,0,number(who)) and
             principal(s,id_)==amt+[1] and min(amt)>0,'Unfunded, prefunded, or already paid')
        rows[id_] = who,amt
    paid = []
    order = list(reversed(s.ids))
    for k in range(0,len(order),32):
        ids = order[k:k+32]
        tx = s.tx(s.gov,'migration','distributePrincipal(uint256[])',32,len(ids),*ids)
        result,tr = s.step('distribute',tx,distribution=True)
        events = s.events(tr,'migration','PrincipalPaid(uint256,address,address,uint256,uint256)')
        need(result==[len(ids)] and len(events)==len(ids) and
             not s.events(tr,'migration','PrincipalDeferred(uint256)'),'Unexpected deferral')
        slots = s.state[s.a['zzz']]['stateDiff']
        for id_,event in zip(ids,events,strict=True):
            who,amt = rows[id_]
            need(event==[id_,number(who),number(who),*amt] and principal(s,id_)==amt+[257] and
                 s.cash(who,0)==amt[0] and rights._get(slots,0,number(who))==amt[1],'Receiver discrepancy')
            remaining = [a-b for a,b in zip(remaining,amt,strict=True)]
            paid.append(event)
        last,value = rows[ids[-1]]
        need(s.cash(last,s.legs[1])==value[1] and s.get('migration','claimablePrincipal(uint256)',ids[-1])==[0,0]
             and remaining==[s.cash('migration',x) for x in s.legs]==
             [s.one('migration',name+'()') for name in ('remainingETH','remainingZZZ')], 'Unpaid backing')
        if k%256==0:
            print('Checked exact payouts',len(paid),flush=True)
    need(len(paid)==len(set(holders))==1000 and remaining==[0,0],'Incomplete distribution')
    s.results['distribution'] = dict(receivers=1000,reverse_ordinal=True,batches=32,
        confirmed_by_trace_and_balance_sha256=hash_rows(paid),remaining=remaining,source_sha256=READY)


if __name__=='__main__':
    with run() as s, resume(s) as source:
        payouts(s,*source)
