"""New integer kernel vs four pinned full-graph outcomes. No EVM or RPC."""
from hashlib import sha256
import json
from pathlib import Path

from market import Market, sqrt, tick_at
from portfolio import Q, adjust, amounts, initial, threshold_side

ROOT = Path(__file__).resolve().parents[2]
PIN = 'eb39319793aa66c9dfb18d982712a0a451aaf7d4127c518d193f98bc39d5d8ab'


def check(ok, label):
    if not ok:
        raise ValueError(label)


def venue(spot, depth, protocol=0):
    market = Market(protocol_fee=protocol)
    market.apply(dict(kind='init', block=0, time=0, index=0,
                      words=[10020, 200, 0, spot, tick_at(spot) % 2**256]))
    if depth:
        market.apply(dict(kind='modify', block=1, time=1, index=0,
                          words=[(-800000) % 2**256, 800000, depth, 1]))
    return market


def replay():
    path = ROOT/'evidence/v12-turnover-20261214/TURNOVER.json'
    data = path.read_bytes()
    check(sha256(data).hexdigest() == PIN, 'unexpected V12 turnover evidence')
    cycles = json.loads(data)['cycles']
    check(len(cycles) == 4, 'four turnover controls required')
    for cycle in cycles:
        before, after = cycle['before'], cycle['after']
        p, ref = int(before['spot_x96']), int(before['reference_x96'])
        center = int(before['center_x96'])
        check(before['prices_lo'] == before['prices_hi'], 'expected one valuation vector')
        check(all(threshold_side(center, *before['ticks'][0], s) == cycle['side']
                  for s in (p, ref)), 'physical or reference direction')
        # Remove the active portions of both prior legs. The historical control
        # has flat remaining depth through the swap and no crossing.
        depth = int(before['active_liquidity'])
        for (lower, upper), liquidity in zip(before['ticks'], before['liquidity'], strict=True):
            if lower <= tick_at(p) < upper:
                depth -= int(liquidity)
        market = venue(p, depth)
        inventory = tuple(sum(int(before[k][i]) for k in ('main', 'residual', 'compound', 'idle'))
                          for i in range(2))
        result = adjust(inventory, p, ref, market.quote, tick=market.tick,
                        prices=tuple(map(int, before['prices_lo'])))
        check(result['reason'] is None, result['reason'])
        trade, = cycle['swaps']
        cash = tuple(map(int, trade['delta']))
        check(result['swap']['amount_in'] == -min(cash) and result['swap']['amount_out'] == max(cash)
              and result['swap']['zero_for_one'] == (cash[0] < 0), 'exact swap')
        check(result['spot_x96'] == int(after['spot_x96']) and result['tick'] == trade['tick_after']
              and result['center_x96'] == int(after['center_x96']), 'placement mark')
        for i, key in enumerate(('main', 'residual')):
            check(result[key] == (*after['ticks'][i], int(after['liquidity'][i]))
                  and amounts(result[key], result['spot_x96']) == tuple(map(int, after[key])), key)
        check(result['idle'] == tuple(map(int, after['idle'])), 'exact idle')


def edges():
    p = sqrt(71000)+1
    budget = 10*10**18
    main = initial(budget, p)
    for extra in (0, 1):
        x, y = amounts((*main[:2], main[2]+extra), p, True)
        check((x*p*p+y*Q*Q <= budget*p*p) == (extra == 0), 'opening debt maximum')
    check(threshold_side(p, *main[:2], sqrt(main[0])) == 1
          and threshold_side(p, *main[:2], sqrt(main[1])) == 2
          and threshold_side(p, *main[:2], p) == 0, 'trigger boundary')
    m = venue(p, 0)
    inventory = amounts(main, p, True)
    result = adjust(inventory, p, p, m.quote, tick=m.tick)
    check(result['reason'] is None and result['swap'] is None and result['residual'] is None
          and result['authorized'] is False, 'natural single-position allocation')
    for pair, ref, kwargs, expected in (
            ((budget, 0), p, {}, 'quote unavailable'),
            (inventory, p*102//100, {}, 'spot deviation'),
            (inventory, p, {'max_spot_bps': 501}, 'invalid guard'),
            (inventory, p, {'slippage_bps': 100}, 'invalid guard'),
            (inventory, p, {'gas_estimate': 19_200_001}, 'gas cap')):
        out = adjust(pair, p, ref, m.quote, tick=m.tick, **kwargs)
        check(out['reason'] and expected in out['reason'] and out['swap'] is None
              and 'main' not in out, 'failed screen must not replace')
    stale = venue(p+1, 0)
    check(adjust(inventory, p, p, stale.quote, tick=m.tick)['reason'] == 'unbound external market',
          'stale market even with no trade')


if __name__ == '__main__':
    replay()
    edges()
    print('Four full-graph replacements reconciled. Opening, boundary, no-swap and refusal controls passed.')
