"""Reconcile holder value at fixed prices, mark each rebalance, stress observed swap sizes.

Offline arithmetic on pinned public measurements. No transaction or trade planning.
"""
from decimal import Decimal, localcontext
from fractions import Fraction
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
TURNS = ROOT / 'evidence/v12-turnover-20261214/TURNOVER.json'
PIN = 'eb39319793aa66c9dfb18d982712a0a451aaf7d4127c518d193f98bc39d5d8ab'
UNIT = 10**18
Q = 1 << 96
ZERO = (0, 0)


def need(ok, what):
    if not ok:
        raise ValueError(what)


def show(value):
    with localcontext() as ctx:
        ctx.prec = 100
        return format(Decimal(value.numerator) / Decimal(value.denominator), '.8f')


def add(*pairs):
    return tuple(map(sum, zip(*pairs, strict=True)))


def sub(x, y):
    return x[0]-y[0], x[1]-y[1]


def raw(row, key):
    a, b = map(int, row[key])
    return a, b


def principal(row):
    return add(*(raw(row, k) for k in ('main', 'residual', 'idle', 'compound')))


def equity(row):
    debt = raw(row, 'liability')
    need(debt == add(raw(row, 'individual'), raw(row, 'collective')), 'LP book')
    return add(principal(row), debt)


def marks(row):
    need(raw(row, 'prices_lo') == raw(row, 'prices_hi'), 'Ambiguous fixture price')
    return tuple(Fraction(p, s*UNIT) for p, s in zip(raw(row, 'prices_lo'), raw(row, 'scales'), strict=True))


def usd(pair, prices):
    return sum(x*p for x, p in zip(pair, prices, strict=True))


def continuity(a, b):
    # Between actions only the clock and synthetic reference rounds advance.
    ignore = {'elapsed', 'prices_lo', 'prices_hi', 'reference_x96'}
    need(a.keys() == b.keys() and all(a[k] == b[k] for k in a.keys()-ignore)
         and a['elapsed'] <= b['elapsed'], 'State discontinuity')


def quote(p, depth, delta, fee):
    # v4 single active-liquidity interval, exact input, non-binding price limit.
    need(min(delta) < 0 < max(delta) and 0 < fee < 10**6 and depth > 0, 'Swap input')
    net = -min(delta)*(10**6-fee)//10**6
    if delta[0] < 0:
        q = -(-(depth*Q*p)//(depth*Q+net*p))
        out = depth*(p-q)//Q
    else:
        q = p+net*Q//depth
        out = depth*Q*(q-p)//q//p
    return q, out


def stress(a, swap, prices):
    delta = raw(swap, 'delta')
    i = delta.index(min(delta))
    fee = swap['fee_ppm']
    p, depth = int(a['spot_x96']), int(swap['liquidity_after'])
    # In these four exact snapshots only the main was in range. Do not
    # subtract the inactive residual's raw L from active market depth.
    need(swap['target_pool'] and int(a['active_liquidity'])-int(a['liquidity'][0]) == depth,
         'Post-withdrawal depth')
    paid = -delta[i]*prices[i]
    fee_at_rate = paid*fee/10**6
    expected = paid-fee_at_rate
    rows = []
    for percent in (100, 50, 25, 10, 5, 1):
        q, out = quote(p, depth*percent//100, delta, fee)
        if percent == 100:
            need((q, out) == (int(swap['spot_after_x96']), delta[1-i]), 'Measured swap differs')
        received = out*prices[1-i]
        rows.append(dict(depth_pct=percent, output_raw=str(out),
                         total_shortfall_bps=show(10000*(paid-received)/paid),
                         additional_bps_of_post_fee_mark=show(10000*(expected-received)/expected),
                         below_99pct_post_fee_mark=received*100 < expected*99))
    return dict(asset_in=('ETH','ZZZ')[i], input_usd=show(paid), nominal_fee_usd=show(fee_at_rate),
                observed_fee_ppm=fee, depth_screen=rows)


def evaluate(d):
    turns = d['cycles']
    need([x['day'] for x in turns] == [11,12,13,14] and d['trader_is_keeper']
         and not d['entrant_is_trader'], 'Wrong trial')
    origin = previous = turns[0]['move_before']
    base = marks(origin)
    totals = dict.fromkeys(('market', 'interim_net', 'replacement', 'deposits', 'trader'), ZERO)
    rows = []
    for x in turns:
        first, moved, a, b = (x[k] for k in ('move_before', 'move_after', 'before', 'after'))
        mid = x['intervening']
        u, v = mid['before'], mid['after']
        continuity(previous, first)
        continuity(moved, u)
        continuity(v, a)
        for stage in (first, moved, u, v, a, b):
            need(stage['keeper'] == stage['trader'] and raw(stage, 'actor_contract') == ZERO, 'Actor scope')
        paid = sub(raw(u, 'entrant'), raw(v, 'entrant'))
        need(first['entrant'] == u['entrant'] and b['entrant'] == v['entrant']
             and moved['trader'] == b['trader'] and min(paid) >= 0
             and (paid == ZERO) == (mid['kind'] == 'harvest'), 'Cash flow')
        part = dict(market=sub(equity(moved), equity(first)),
                    interim_net=sub(sub(equity(v), equity(u)), paid),
                    replacement=sub(equity(b), equity(a)), deposits=paid,
                    trader=sub(raw(moved, 'trader'), raw(first, 'trader')))
        for key in totals:
            totals[key] = add(totals[key], part[key])
        prices = marks(a)
        need(prices == marks(b) and a['liability'] == b['liability']
             and a['share_total'] == b['share_total'] and a['burn'] == b['burn']
             and a['dust'] == b['dust'] and all(list(map(int,c)) == [0,0] for c in x['collected']),
             'Need separate fee attribution')
        swap, = x['swaps']
        change = part['replacement']
        rounding = sub(raw(swap, 'delta'), change)
        need(rounding == ((2,1) if x['side'] == 1 else (1,2)), 'Mint rounding')
        pre = usd(principal(a), prices)
        cost = -usd(change, prices)
        rows.append(dict(day=x['day'], same_call_mark_principal_usd=show(pre), same_call_cost_usd=show(cost),
                         same_call_cost_bps=show(10000*cost/pre), mint_rounding_raw=rounding,
                         initial_mark_change_usd={k:show(usd(vv,base)) for k,vv in part.items()},
                         **stress(a,swap,prices)))
        previous = b
    change = sub(equity(previous), equity(origin))
    net = sub(change, totals['deposits'])
    need(net == add(totals['market'], totals['interim_net'], totals['replacement'])
         and totals['trader'] == sub(raw(previous,'trader'),raw(origin,'trader')), 'Flow mismatch')
    totals.update(start=equity(origin), end=equity(previous), holder_net=net,
                  principal_net=sub(sub(principal(previous),principal(origin)),totals['deposits']),
                  funded_lp_increase=sub(raw(previous,'liability'),raw(origin,'liability')))
    need(totals['holder_net'] == add(totals['principal_net'], totals['funded_lp_increase']), 'Reconciliation')
    return dict(rows=rows, initial_prices_usd18=origin['prices_lo'], scales=origin['scales'],
                at_initial_marks={k:dict(raw=list(map(str,v)), usd=show(usd(v,base))) for k,v in totals.items()},
                holder_change_bps_at_initial_marks=show(10000*usd(net,base)/usd(totals['start'],base)),
                source_sha256=PIN, scope=[
                    'Holder inventory = principal plus funded LP liabilities, no royalty, gas, burn or dust.',
                    'Market motion changes inventory. Interim net includes new fee credits and deposit execution minus external additions.',
                    'Initial-price attribution is a fixed basket comparison. Per-call losses use distinct pre-call marks and are not additive.',
                    'Trader doubles as keeper. Its trade flows exclude gas. No separate keeper or attack profit inferred.',
                    '100% post-close depth matches raw output and ending sqrt price. Thinner depth assumes fixed size, same fee and no tick crossings.',
                    'Additional shortfall vs post-fee mark is illustrative. No live guard, re-optimization, route or profitability conclusion.'])


if __name__ == '__main__':
    data = TURNS.read_bytes()
    need(sha256(data).hexdigest() == PIN, 'Original turnover evidence required')
    result = evaluate(json.loads(data))
    for key in ('spot_after_x96','fee_ppm','liquidity_after'):
        trial = json.loads(data)
        swap = trial['cycles'][0]['swaps'][0]
        swap[key] = int(swap[key])+1
        try:
            evaluate(trial)
        except ValueError as exc:
            need(str(exc) in ('Measured swap differs','Post-withdrawal depth'), 'Wrong mutation refusal')
        else:
            raise ValueError('Accepted changed execution')
    result['mutation_refusals'] = ['spot_after_x96','fee_ppm','liquidity_after']
    sys.stdout.buffer.write((json.dumps(result, indent=2, sort_keys=True)+'\n').encode())
