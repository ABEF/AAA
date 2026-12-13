"""Terminal holder return on both genuine LP legs. State changes exist only in traces."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from session import run, accounting, hash_rows, need, number, rights, hx, digest


def close(s):
    v, g, b = s.one, s.get, s.bucket
    assets = s.legs
    old = s.group
    units = [v('fees','compoundBalance(uint256,address)',b,i) for i in assets]
    dust = [v('fees','dust(uint256,address)',b,i) for i in assets]
    burns = [v('fees','buybackBalance(address)',i) for i in assets]
    liabilities = [v('rewards','liabilities(address)',i) for i in assets]
    spot = g('state_view','getSlot0(bytes32)',s.pool)[0]
    floors = [old[2+i]+units[i] for i in range(2)]
    for pos in (s.main, s.residual):
        ticks = g('liquidity','ticks(uint256)',pos)
        bounds = [accounting._sqrt(x if x < 2**23 else x-2**256) for x in ticks]
        amounts = accounting._amounts(bounds, spot, v('position_manager','getPositionLiquidity(uint256)',pos))
        floors = [x+y for x,y in zip(floors,amounts,strict=True)]
    need(min(floors)>0 and all(s.cash('migration',i)==0 for i in assets), 'Close fixture')
    pause = s.tx(s.gov,'access','setPaused(bool)',1)
    begin = lambda who: s.tx(who,'migration','beginCollectiveExit(bytes32)',
                             number(digest(b'isolated terminal scenario')))
    s.reject('live start',begin(s.gov),'InvalidState')
    s.step('pause',pause)
    s.reject('unauthorized start',begin(s.other),'Unauthorized')
    s.step('begin',begin(s.gov))
    need(v('access','lpExitStarted()')==v('migration','remainingBuckets()')==1,'Begin')
    s.reject('repeat start',begin(s.gov),'InvalidState')
    make = lambda x,y: s.tx(s.gov,'migration','closeBucket(uint256,uint256,uint256,uint256)',b,x,y,s.until)
    s.reject('insufficient return',make(2**256-1,floors[1]),'Slippage')
    _,tr = s.step('close',make(*floors))
    event, = s.events(tr,'vault','FeesCollected(uint256,uint256,uint256)')
    shares,eth,zzz,*end = g('migration','bucketSettlement(uint256)',b)
    need(end==[0,0,0,1] and event[0]==b and v('migration','remainingBuckets()')==0 and
         v('migration','exitPhase()')==2 and v('liquidity','activeSecondaryCount()')==0 and
         g('vault','group(uint256)',b)[-1]==5,'Held or unclosed bucket')
    for pos in (s.main,s.residual):
        need(v('position_manager','getPositionLiquidity(uint256)',pos)==0,'Open position')
    for i,asset in enumerate(assets):
        count,left = divmod(dust[i]+event[i+1],20)
        need((eth,zzz)[i]==floors[i]+count==s.cash('migration',asset) and
             v('fees','buybackBalance(address)',asset)==burns[i]+count==s.cash('fees',asset) and
             v('rewards','liabilities(address)',asset)==liabilities[i]+18*count+left==s.cash('rewards',asset)
             and v('fees','compoundBalance(uint256,address)',b,asset)==0 and
             v('fees','dust(uint256,address)',b,asset)==0 and s.cash('vault',asset)==0,
             'Principal, reserves, final fees or backing')
    s.results['close'] = dict(principal_wei_raw=[str(eth),str(zzz)],final_fees=list(map(str,event[1:])),
                              shares=str(shares), physical_positions_closed=2)
    return shares,[eth,zzz]


def principal(s,identifier):
    # Mapping slot on the reviewed compiler layout. Cross-check public getters at
    # every batch boundary, all other rows against complete diffs and events.
    slots = s.state.get(s.a['migration'],{}).get('stateDiff',{})
    prior = s.accounts[s.a['migration']]['storage']
    key = rights._key(identifier,12)
    return [number(slots.get(hx(key+i),prior.get(hx(key+i),'0x0'))) for i in range(3)]


def allocate(s,total,amounts,active=999):
    need(active in (999,1000),'Unexpected participant count')
    alloc = lambda who,n: s.tx(who,'migration','allocatePrincipal(uint256)',n)
    s.reject('unauthorized allocation',alloc(s.other,32),'Unauthorized')
    s.reject('oversized allocation',alloc(s.gov,33),'InvalidState')
    vault = s.accounts[s.a['vault']]['storage']
    assigned = [0,0]
    prefix = 0
    rows = {}
    for start in range(0,1000,32):
        ids = s.ids[start:start+32]
        _,tr = s.step('allocate',alloc(s.gov,32))
        expected = []
        for id_ in ids:
            shares = rights._get(vault,4,id_)
            prefix += shares
            nxt = [x*prefix//total for x in amounts]
            row = [x-y for x,y in zip(nxt,assigned,strict=True)]
            assigned = nxt
            need(principal(s,id_)==row+[1] and bool(shares)==(len(rows)<active),'Individual allocation')
            rows[id_] = row
            if shares:
                expected.append([id_,s.bucket,*row])
        emitted = s.events(tr,'migration','PrincipalAllocated(uint256,uint256,uint256,uint256)')
        need(expected==emitted and s.one('migration','allocationCursor()')==len(rows)+1 and
             s.get('migration','principalOf(uint256)',ids[-1])==rows[ids[-1]]+[1,0] and
             s.get('migration','bucketSettlement(uint256)',s.bucket)==[total,*amounts,prefix,*assigned,1],
             'Ordinal, prefix or totals')
        if start%256==0:
            print('Allocated',len(rows),flush=True)
    need(prefix==total and len(rows)==1000 and assigned==amounts and
         (any(rows[s.ids[-1]])==(active==1000)) and
         s.one('migration','exitPhase()')==3, 'Incomplete allocation')
    s.results['allocation'] = dict(ordered_units_sha256=hash_rows(list(rows.items())),batches=32,
                                   funded=active,dormant=1000-active,distinct_shares=len({rights._get(vault,4,i) for i in rows}))
    return rows


def distribute(s,rows,totals):
    batch = lambda who,ids: s.tx(who,'migration','distributePrincipal(uint256[])',32,len(ids),*ids)
    def transfer(id_,to):
        s.step('transfer',s.tx(s.gov,'nft','transferFrom(address,address,uint256)',number(s.gov),number(to),id_))
    first,second,third = s.ids[:3]
    s.reject('unauthorized distribution',batch(s.other,[first]),'Unauthorized')
    low = batch(s.gov,[first])
    low['gas'] = hex(65_000)
    tr = s.trace(low)
    need(not tr.get('error') and number(tr['output'])==0 and not tr.get('logs') and
         set(s.trace(low,True)['post']) <= {s.gov},'Silent low gas stop')
    # Separate rejecting contract branch. Never transfer an actual NFT here.
    saved = s.state
    transfer(first,s.a['nft'])
    result,tr = s.step('rejecting receiver',batch(s.gov,[first,second]),distribution=True)
    need(result==[1] and s.events(tr,'migration','PrincipalDeferred(uint256)')==[[first]] and
         s.get('migration','claimablePrincipal(uint256)',first)==rows[first] and
         s.get('migration','claimablePrincipal(uint256)',second)==[0,0] and
         all(s.cash('migration',z)==totals[j]-rows[second][j] for j,z in enumerate(s.legs)),
         'Receiver isolation')
    s.state = saved
    # Transfer after allocation. An approved former owner still cannot redirect.
    transfer(first,s.other)
    s.step('approve',s.tx(s.other,'nft','approve(address,uint256)',number(s.gov),first))
    claim = lambda who,id_: s.tx(who,'migration','claimPrincipal(uint256,address)',id_,number(who))
    s.reject('operator redirect',claim(s.gov,first),'Unauthorized')
    remaining = totals[:]
    owners = (s.gov,s.other)
    paid = set()
    def balances():
        return {who:[s.cash(who,x) for x in s.legs] for who in owners}
    def verify(ids,tr,before):
        expected = []
        for id_ in ids:
            if id_ in paid or not any(rows[id_]):
                continue
            who = s.other if id_==first else s.gov
            expected.append([id_,number(who),number(who),*rows[id_]])
            for j,n in enumerate(rows[id_]):
                before[who][j] += n
                remaining[j] -= n
            need(principal(s,id_)==rows[id_]+[257],'Payment flags')
            paid.add(id_)
        need(expected==s.events(tr,'migration','PrincipalPaid(uint256,address,address,uint256,uint256)') and
             not s.events(tr,'migration','PrincipalDeferred(uint256)') and before==balances(),'Owner payout')
        need(remaining==[s.cash('migration',x) for x in s.legs]==
             [s.one('migration',fn+'()') for fn in ('remainingETH','remainingZZZ')], 'Unpaid backing')
        return len(expected)
    before = balances()
    _,tr = s.step('owner fallback',claim(s.gov,third))
    verify([third],tr,before)
    for start in range(0,1000,32):
        ids = s.ids[start:start+32]
        before = balances()
        result,tr = s.step('distribute',batch(s.gov,ids),distribution=True)
        need(result==[verify(ids,tr,before)],'Distribution count')
        if start%256==0:
            print('Paid',len(paid),flush=True)
    need(len(paid)==999 and remaining==[0,0],'Unpaid principal')
    before = balances()
    result,tr = s.step('repeat',batch(s.gov,[first,first,third,s.ids[-1]]),distribution=True)
    need(result==[0] and not verify([first,first,third,s.ids[-1]],tr,before),'Duplicate payout')
    s.reject('paid fallback',claim(s.other,first),'InvalidState')
    s.step('unpause',s.tx(s.gov,'access','setPaused(bool)',0))
    s.reject('terminal resume',s.tx(s.gov,'migration','resume(uint256,bytes32,uint128,uint256)',
                                    s.bucket,s.pool,1,s.until),'LPExitLocked')
    s.reject('terminal harvest',s.tx(s.gov,'vault','collectFees(uint256,uint256)',s.bucket,s.until),'LPExitLocked')
    s.results['distribution'] = dict(automatic=998,owner_fallback=1,remaining=remaining,batches=32,
        transfer_after_allocation=True,partial_stop_no_event=True,rejecting_receiver_isolated_branch=True)
    return first


if __name__ == '__main__':
    with run() as s:
        total,amounts = close(s)
        print('Two positions closed',flush=True)
        rows = allocate(s,total,amounts)
        distribute(s,rows,amounts)
