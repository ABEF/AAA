"""Independent reserve differences and adversarial controls for the offline market."""
from fractions import Fraction
from math import ceil, floor

from market import Market, Unavailable, sqrt

Q = 2 ** 96
UNIT = 10 ** 21
PPM = 10 ** 6


def check(ok, label):
    if not ok:
        raise ValueError(label)


def refuse(fn, error=ValueError):
    try:
        fn()
    except error:
        return
    raise ValueError('Expected refusal')


def put(m, kind, words, legs=()):
    return m.apply(dict(kind=kind, block=m.count+1, index=0, time=10+m.count,
                        words=[w % (2 ** 256) for w in words]), legs)


def book(gap):
    m = Market()
    put(m, 'init', [10020, 200, 0, sqrt(300), 300])
    put(m, 'protocol', [1000 | 750 << 12])
    check(m.fee(True) == 11010 and m.fee(False) == 10763, 'directional fee')
    for lo, hi, size in [(200, 400, UNIT), (600, 800, UNIT * 3)]:
        put(m, 'modify', [lo, hi, size, 1])
    if not gap:
        put(m, 'modify', [400, 600, UNIT * 2, 1])
    return m


def step(start, stop, size):
    # Compute independently from the difference between endpoint virtual reserves.
    a, b = [Fraction(sqrt(t), Q) for t in (start, stop)]
    balances = [size/b - size/a, size*b - size*a]
    net, received = ceil(max(balances)), floor(-min(balances))
    rate, protocol = (11010, 1000) if a > b else (10763, 750)
    gross = ceil(Fraction(net * PPM, PPM-rate))
    tax = floor(Fraction(gross * protocol, PPM))
    return gross, received, gross-net-tax, tax


def down_and_up():
    m = book(False)
    legs = [(200, 400, UNIT), (400, 600, UNIT)]
    a = step(300, 400, UNIT)
    b = step(400, 600, 2 * UNIT)
    gross, out, fees, tax = [sum(pair) for pair in zip(a, b)]
    result = m.quote(False, gross)
    check(result['tick'] == 600 and result['amount_out'] == out and result['lp_fee'] == fees
          and result['protocol_fee'] == tax and result['crossings'] == 2, 'two-boundary quote')
    event = [out, -gross, sqrt(600), 3 * UNIT, 600, 10763]
    for i in (0, 3, 5):
        bad = event.copy()
        bad[i] += 1
        refuse(lambda: put(m, 'swap', bad, legs))
    check(m.tick == 300 and m.liquidity == UNIT, 'failed replay mutated state')
    r = put(m, 'swap', event, legs)
    check(r['lp_fees'] == (0, fees) and r['protocol_fees'] == (0, tax), 'fees')
    for i, charged in enumerate([a[2], b[2]]):
        share = Fraction(charged, 2+i)
        paid = r['per_leg'][i]
        check(paid[0] == 0 and share-2 < paid[1] <= share, 'round-down diluted income')
    gross, out, fees, tax = step(600, 400, 2 * UNIT)
    q = m.quote(True, gross)
    check(q['tick'] == 399 and q['liquidity'] == UNIT and q['amount_out'] == out
          and q['lp_fee'] == fees and q['protocol_fee'] == tax, 'downward edge')
    r = put(m, 'swap', [-gross, out, sqrt(400), UNIT, 399, 11010], legs)
    check(r['funded'][0] > 0 and r['funded'][1] == 0 and r['per_leg'][0] == (0, 0),
          'active directional leg')
    depths = m.depth()
    check(min(depths.values()) > 0 and m.tick == 399, 'depth read')
    for down, direction in [(True, 'eth_in'), (False, 'zzz_in')]:
        price = m.quote(down, depths[direction])['sqrt_x96']
        compare = 100 * m.sqrt_x96**2 - (101 if down else 99) * price**2
        check(compare >= 0 if down else compare <= 0, 'depth orientation')


def gaps():
    m = book(True)
    parts = step(300, 400, UNIT), step(600, 700, 3 * UNIT)
    gross, out, fees, tax = [sum(pair) for pair in zip(*parts)]
    refuse(lambda: m.quote(False, gross), Unavailable)
    r = put(m, 'swap', [out, -gross, sqrt(700), 3 * UNIT, 700, 10763], [(400, 600, UNIT)])
    check(r['gaps'] == 1 and r['funded'] == (0, 0) and r['lp_fees'] == (0, fees)
          and r['protocol_fees'] == (0, tax), 'no income across empty gap')
    put(m, 'modify', [600, 800, -3*UNIT, 1])
    for delta in (0, -1):
        refuse(lambda: put(m, 'modify', [600, 800, delta, 1]))
    check(m.liquidity == 0 and m.depth()['eth_in'] is m.depth()['zzz_in'] is None, 'empty depth')
    refuse(lambda: m.quote(True, UNIT), Unavailable)
    refuse(lambda: put(m, 'protocol', [1001]))
    refuse(lambda: put(m, 'protocol', [0], [(200, 400, m.max_per_tick)]))


if __name__ == '__main__':
    down_and_up()
    gaps()
    print('Directional fees, boundary quotes, depth, dilution, empty gaps and refusals passed.')
