"""Verify every recovered ticket, successful holder payouts and LP coverage."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from settle import (Aging, STAMP, DAY, screen, need, rights, merge, number, hash_rows,
                    components, selected, OLD, SECOND, RECEIPT)

PREFIX = '4ca0db34f985c2775fa1aeaae664231c98b07140d6aa41faebde7b4a72018e28'
NEW = 3001


def restored(s, path):
    snap = screen.load(path,PREFIX)
    s.advance(snap['stamp']-STAMP,False)
    s.state,s.active,s.results = snap['overlay'],snap['active'],snap['results']
    s.costs,s.entries,s.series = snap['costs'],snap['entries'],snap['positions']
    s.maintenance,s.rejections = snap['upkeep'],snap['refusals']
    s.last_rights = s.full_rights()
    need(s.last_rights==snap['rights'] and s.active==1000 and
         s.legs_now()==s.current==tuple(s.series[-1]['ids']) and s.spot()==int(s.series[-1]['sqrt_x96'])
         and s.stamp==STAMP+365*DAY and s.snapshot()[0][4]==s.snapshot()[1][4]==0,
         'Aged checkpoint or LP entry barrier')
    s.origin.update(prefix_sha256=PREFIX,prior_cost_rows=len(s.costs),calls_scope='Resumed instance only')


def sync(s, amount, balance, cursor):
    asset = s.fault
    def read(name):
        return s.one('royalties',name+'(address)',asset)
    need(read('pending')==amount and s.cash('royalties',asset)==balance,'Missing raw receipt')
    result,_ = s.step('sync recovered royalty',s.tx(s.gov,'royalties','sync(address)',asset))
    need(result==[amount] and read('eligibleCount')==1000 and read('eligibleWeight')==1500 and
         read('allocationCursor')==cursor and read('liabilities')==read('accounted')==balance and
         read('pending')==read('orphaned')==read('openingPool')==0, 'Unallocated or missing receipt')


def verify_royalty(s):
    # Recreate ticket ownership directly from public mint order and the
    # fixture's activation sequence. Do not copy contract book arithmetic.
    weights = [(n>>11)+1 for n in rights._order()]
    tickets = [i for i in [*range(998,-1,-1),999] for _ in range(weights[i])]
    need(len(tickets)==1500 and weights[-1]==1 and
         s.one('royalties','eligibleCount(address)',s.fault)==999 and
         s.one('royalties','eligibleWeight(address)',s.fault)==1499, 'Recovery cohort')
    previous = RECEIPT+OLD+SECOND
    turns,cursor = divmod(previous,len(tickets)-1)
    expected = [w*turns for w in weights[:-1]]+[0]
    for i in tickets[:cursor]:
        expected[i] += 1
    sync(s,OLD+SECOND,previous,cursor)
    slots = merge(s.accounts,s.state)[s.a['royalties']]['storage']
    book = rights._key(1,rights._key(s.fault,8))
    need(rights._get(slots,book)>>255 and rights._get(slots,book+1)==turns,
         'Missing wide allocation rounds')
    def balance(i):
        return s.one('royalties','claimable(uint256,address)',s.ids[i],s.fault)
    need(balance(999)==0 and sum(expected)==previous, 'Late NFT took pre-enrollment royalties')
    s.fund(NEW)
    for i in range(NEW):
        expected[tickets[(cursor+i)%len(tickets)]] += 1
    preview = [balance(i) for i in [0,998,999]]
    sync(s,NEW,previous+NEW,(cursor+NEW)%len(tickets))
    actual = [balance(i) for i in range(1000)]
    need(actual==expected and sum(actual)==previous+NEW and preview==[actual[i] for i in [0,998,999]],
         'Royalty unit or pending preview mismatch')
    values = selected(s,s.ids[0],s.gov,[(s.legs[1],0),(s.fault,1)])
    need(values[1]==actual[0] and selected(s,s.ids[999],s.other,[(s.fault,1)])==[actual[999]],
         'Owner or late member payout')
    left = previous+NEW-values[1]-actual[999]
    s.results['royalties'].append(dict(old_enrollment=999,old_weight=1499,new_weight=1500,
        wide_round_bits=turns.bit_length(),prior_receipts=str(previous),future_receipts=NEW,
        entrant_before=0,entrant_after=actual[999],checked=len(actual),raw_sha256=hash_rows(actual),
        after_selected=str(left)))
    return left


def final_check(s, left):
    before = components(s,s.ids[0])
    need(before[1]==[0,0], 'Unpaid LP')
    s.fees(730,compound=True)
    need(all(a>b for a,b in zip(sum(components(s,s.ids[0]),[]),sum(before,[]),strict=True)),
         'No entitlement after partial claims')
    lp = s.snapshot()
    all_components = [components(s,nft) for nft in s.ids]
    for i,row in enumerate(lp):
        own,shared = (sum(x) for x in zip(*(v[i] for v in all_components),strict=True))
        need((own,shared)==row[:2] and own+shared==row[5],'LP individual sum or shared sum')
    assets = [0]+[number(s.a['currency_'+str(i)]) for i in range(64)]
    need(len(set(assets))==65,'Currency list')
    paid = int(s.results['claims'][0]['units'][1])
    for asset in assets:
        expected = left if asset==s.fault else RECEIPT-paid if asset==s.healthy else RECEIPT
        need(s.cash('royalties',asset)==s.one('royalties','liabilities(address)',asset)==
             s.one('royalties','accounted(address)',asset)==expected and
             s.one('royalties','eligibleCount(address)',asset)==1000, 'Royalty book backing')
    s.results['checks'].append(dict(day=730,lp_ids_checked=len(all_components),lp_legs=list(s.current),
        lp_components_sha256=hash_rows(all_components),royalty_books_fully_backed=len(assets),
        outstanding_eth_zzz=[[str(x) for x in row[:2]] for row in lp],
        compound_burn_dust_eth_zzz=[[str(x) for x in row[2:5]] for row in lp]))


if __name__ == '__main__':
    parser=screen.parser()
    parser.add_argument('--prefix',type=Path,required=True)
    args=parser.parse_args()
    args.output.mkdir(exist_ok=False)
    ctx,info,accounts,owned = screen.restart(args,args.output)
    with owned as node:
        s=Aging(node,ctx,info,accounts,args.output)
        s.begin()
        restored(s,args.prefix)
        left=verify_royalty(s)
        s.checkpoint('paid')
        final_check(s,left)
        s.finish()
