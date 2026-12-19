"""Cross both ranges, race a harvest, break one mock currency, transfer and settle.

Isolated verified V12 genesis only. Project call/trace results without signing
or submitting transactions. No live chain connectivity or existing state files.
"""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'popl-integration'))
from bundle import admit, sources
root = Path(sys.argv.pop()).resolve(strict=True)
release = admit(root)
# Import service packages before the fixture helpers add their source paths.
import frontend_api, zzz_ops, keeper, indexer
sys.path.insert(0,str(HERE.parent/'v12-lifecycle'))
from session import run, need, number, hash_rows, walk
from closing_fees import crosses


sources(root)


def check(s):
    v, g = s.one, s.get
    token, sibling, dormant = s.ids[0], s.ids[1], s.ids[-1]
    pool = s.bucket
    mock = 'currency_63'
    asset = number(s.a[mock])
    owner, buyer = s.gov, s.other
    need(v('nft','ownerOf(uint256)',token) == number(owner) and
         v('nft','ownerOf(uint256)',dormant) == number(buyer), 'Ownership')
    need(v('access','keepers(address)',number(buyer)) == 0, 'Expected non-keeper')

    def custody():
        return [g('vault','group(uint256)',pool),
                v('liquidity','secondaryId(uint256)',s.main),
                [[v('position_manager','getPositionLiquidity(uint256)',i),
                  v('position_manager','ownerOf(uint256)',i),g('liquidity','ticks(uint256)',i)]
                 for i in (s.main,s.residual)]]

    def ledger(key):
        return [v('fees','dust(uint256,address)',pool,key),
                v('fees','compoundBalance(uint256,address)',pool,key),
                v('fees','buybackBalance(address)',key),
                v('rewards','liabilities(address)',key),
                s.cash('rewards',key),s.cash('fees',key)]

    def trees():
        return [g('rewards','allocationTree(uint256)',bucket) for bucket in (pool,0)]

    def batch(user, rows):
        return s.tx(user,'claim_router','claimBatch((uint256,address,bool)[])',
                    32,len(rows),*(x for row in rows for x in row),gas=12_000_000)

    def amounts(rows):
        return [v('royalties' if royalty else 'rewards','claimable(uint256,address)',i,key)
                for i,key,royalty in rows]

    def fault(enabled):
        reader = number(s.a['royalties']) if enabled else 0
        s.step('mock outage' if enabled else 'mock recovery',s.tx(owner,mock,'failFor(address)',reader))
        need(v(mock,'failingReader()') == reader,'Fault control')

    def harvest(user):
        _, tr = s.step('public harvest' if user == buyer else 'keeper follow-up',
                       s.tx(user,'vault','collectFees(uint256,uint256)',pool,s.until))
        rows = s.events(tr,'vault','FeesCollected(uint256,uint256,uint256)')
        need(len(rows)==1 and rows[0][0]==pool,'Wrong bucket')
        return rows[0][1:]

    physical = custody()
    before = list(map(ledger,s.legs))
    prior = trees()
    crosses(s)
    need(trees()==prior and list(map(ledger,s.legs))==before,'Unharvested change')
    weight = v('royalties','eligibleWeight(address)',asset)
    tickets = [v('royalties','weightOf(uint256)',i) for i in (token,sibling,dormant)]
    need(weight > 0 and min(tickets[:2])>0 and tickets[2]==0,'Active cohort')
    pending = [(i,asset,1) for i in (token,sibling,dormant)]
    seen = amounts(pending)
    fault(True)
    s.step('royalty receipt while unreadable',s.tx(owner,mock,'mint(address,uint256)',
           number(s.a['royalties']),weight))
    paid = harvest(buyer)
    need(len(paid)==2 and min(paid)>0,'Both fee assets required')
    funded = list(map(ledger,s.legs))
    after = trees()
    splits = []
    for i,(fee,old,new) in enumerate(zip(paid,before,funded,strict=True)):
        units, carry = divmod(fee+old[0],20)
        need(new == [carry,old[1]+units,old[2]+units,old[3]+18*units,
                     old[4]+18*units,old[5]+fee-18*units],'Fee reserve or backing drift')
        need([a[i+1]-p[i+1] for a,p in zip(after,prior,strict=True)] == [16*units,2*units],
             'Incorrect individual or collective credit')
        splits.append(dict(gross=str(fee),prior_dust=old[0],dust=carry,individual=str(16*units),
                           collective=str(2*units),compound=str(units),buyback=str(units)))
    need(harvest(owner)==[0,0] and list(map(ledger,s.legs))==funded and trees()==after,
         'Duplicate collection')
    healthy = [(token,0,0),(token,s.legs[1],0)]
    claim = amounts(healthy)
    need(min(claim)>0,'No LP credit')
    frozen = batch(owner,healthy+pending[:1])
    failure = s.trace(frozen)
    need(failure.get('error') and any(c.get('to')==s.a[mock] and c.get('error')
         for c in walk(failure)), 'Expected failed currency after LP claims')
    earlier = [c for c in failure['calls'] if c.get('to') == s.a['rewards']]
    need(len(earlier) == 2 and all(not c.get('error') for c in earlier)
         and [number(c['output']) for c in earlier] == claim, 'Failed before the two LP payouts')
    diff = s.trace(frozen,True)
    need(set(diff['post']) <= {owner} and set(diff['pre']) <= {owner}
         and set(diff['post'].get(owner,{})) <= {'nonce'}, 'Failed claim changed funds')
    s.step('ownership change',s.tx(owner,'nft','transferFrom(address,address,uint256)',
                                   number(owner),number(buyer),token))
    s.reject('previous owner stale selection',batch(owner,healthy),'Unauthorized')
    s.reject('buyer mixed with retained NFT',batch(buyer,healthy+[(sibling,0,0)]),'Unauthorized')
    start = [s.cash(buyer,k) for k in s.legs]
    actual,_ = s.step('new owner healthy LP claims',batch(buyer,healthy),claim=True)
    need(actual == [32,2,*claim] and amounts(healthy)==[0,0], 'Healthy claim failed')
    for key, old, credit, cash in zip(s.legs,funded,claim,start,strict=True):
        expected = old.copy()
        expected[3] -= credit
        expected[4] -= credit
        need(ledger(key)==expected and s.cash(buyer,key)==cash+credit,'Incorrect LP payout')
    fault(False)
    dues = amounts(pending)
    need(dues==[x+y for x,y in zip(seen,tickets,strict=True)],'Wrong recovery cohort')
    start = s.cash(buyer,asset)
    actual,_ = s.step('royalty after recovery',batch(buyer,pending[:1]),claim=True)
    need(actual==[32,1,dues[0]] and amounts(pending)==[0,dues[1],0] and
         s.cash(buyer,asset)==start+dues[0] and
         s.cash('royalties',asset)==v('royalties','liabilities(address)',asset),
         'Wrong recovered royalty payout')
    need(physical==custody(),'Principal, positions or ticks changed')
    sources(root)
    s.results.update(release=release,population=1000,active=999,positions=2,split_eth_zzz=splits,
                     repeat_harvest=[0,0],failed_batch_rolled_back=True,
                     paid_lp_raw=list(map(str,claim)),cohort_weight=weight,
                     new_royalty_units=tickets,paid_royalty_raw=str(dues[0]),
                     principal_sha256=hash_rows(physical),scope='Isolated call and trace projections, synthetic depth and currency.')


if __name__ == '__main__':
    with run() as scenario:
        check(scenario)
