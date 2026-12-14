"""Reconcile the two and four test-trade paths from the same day-eight book.

Read only the authenticated sparse prefix and public receipts. Never replay a trade.
"""
from fractions import Fraction
from math import ceil, floor
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from staggered import Cohorts, screen, DAY, DAY8, hash_rows, need, number, record

EVIDENCE = HERE.parents[1]/'evidence'
PRIOR = 'a3b4608e53b9ecac24899971eff09c0d42cbf5b348fffdb2e4c2372f2f27b79d'
CURRENT = 'd70ab4019b2dab4d42986d9bdb114635ce8f6d99c5bd8fc59d8508666d46f34b'


def compare(opening, first_price, previous, current):
    m = current['checks']['market_move']
    start, end = int(m['start_x96']), int(m['target_x96'])
    liquidity = int(m['active_liquidity'])
    need(start == first_price and previous['checks']['reused_day8_sha256'] ==
         current['reused_day8_sha256'] == DAY8, 'Wrong prefix')
    paths = [[start, int(m['reverted_intermediate_x96']), end],
             [start + (end-start)*i//4 for i in range(5)]]
    results = []
    for path, receipt in zip(paths, (current, previous), strict=True):
        # Independent rational arithmetic. Round each individual swap before
        # summing. The pool-wide balance includes third-party market payments.
        zzz = eth = 0
        for a,b in zip(path,path[1:]):
            net = ceil(Fraction(liquidity*(b-a), 2**96))
            zzz += ceil(Fraction(net*1_000_000, 1_000_000-m['fee_ppm']))
            eth += floor(Fraction(liquidity*(b-a)*2**96, a*b))
        if receipt is current:
            fills = m['recovered_fills']
            need(zzz == sum(int(f['zzz_in']) for f in fills) and
                 eth == sum(int(f['eth_out']) for f in fills), 'Rounding vs actual fills')
        event, = [r for r in receipt['maintenance'] if r['elapsed']==10*DAY]
        position, = [r for r in receipt['positions'] if r['elapsed']==10*DAY and r['event']=='replace']
        fees, = event['receipts']
        book = []
        for prior, fee, change in zip(opening, fees, (-eth,zzz), strict=True):
            individual, collective, _, burn, dust, liability, custody = prior
            units, remainder = divmod(dust+int(fee),20)
            # Full replacement releases the compound reserve back into LP.
            book.append([individual+16*units, collective+2*units, 0, burn+units,
                         remainder, liability+18*units, custody+change])
        need(hash_rows(book) == event['backing_sha256'], 'Unexplained ETH or ZZZ movement')
        results.append(dict(trades=len(path)-1,zzz_in=str(zzz),eth_out=str(eth),
                            backing_sha256=hash_rows(book),fee_book_sha256=hash_rows([r[:6] for r in book]),
                            position_sha256=hash_rows(position),rights=event['rights'],harvested=fees))
    new, old = results
    need(all(new[k] == old[k] for k in ('position_sha256','fee_book_sha256','rights','harvested')),
         'Holder or LP outcome differs')
    return dict(day8_sha256=DAY8, current_sha256=CURRENT, previous_sha256=PRIOR,
                paths=results, pool_change_two_minus_four_raw=[
                    str(int(old['eth_out'])-int(new['eth_out'])), str(int(new['zzz_in'])-int(old['zzz_in']))])


if __name__ == '__main__':
    args = screen.parser()
    args.add_argument('--day8',type=Path,required=True)
    opt = args.parse_args()
    prior = screen.load(EVIDENCE/'v12-continuity-20261214/STAGGERED.json',PRIOR)
    latest = screen.load(EVIDENCE/'v12-market-move-20261214/RECOVERY.json',CURRENT)
    opt.output.mkdir(exist_ok=False)
    ctx, info, genesis, _ = screen.state(opt)
    with screen.lab.Lab(opt.anvil,opt.population/'private-genesis.json',opt.output/'lab',
                        number(genesis['timestamp'])) as node:
        session = Cohorts(node,ctx,info,opt.output,opt.day8)
        proof = compare(session.snapshot(),session.spot(),prior,latest)
        record(opt.output/'comparison.json',proof)
        print('Reconciled pool-wide ETH and ZZZ differences',proof['pool_change_two_minus_four_raw'])
