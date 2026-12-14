"""New offline controls for alternate-venue book reconstruction and depth."""
from fractions import Fraction
from math import ceil, floor
import unittest

from depth import ZERO, Q96, build, capacity, diagnose, sqrt

UNIT = 10**18
L = 10**24
WHO = '0x' + '1'*40


def pool(**values):
    p = dict(id='0x'+'a'*64, hook=ZERO, spacing=10, fee=3000, protocol_fee=1000+(500 << 12),
             sqrt_x96=Q96, tick=0, liquidity=L)
    return {**p, **values}


def row(lo, hi, delta=L, *, index=0, salt=7):
    return [12, index, WHO, lo, hi, delta, salt]


class DepthChecks(unittest.TestCase):
    def test_exact_capacity_to_discontinuity(self):
        # A second funded range beyond a gap is excluded, even when reachable
        # by a permissive external quoter.
        m = build(pool(), [row(-20, 20), row(-300, -40, index=1), row(40, 300, index=2)])
        for down, protocol in ((True, 1000), (False, 500)):
            end = sqrt(-20 if down else 20)
            a = Fraction(L * abs(Q96-end), end)
            b = Fraction(L * abs(Q96-end), Q96)
            net, output = (ceil(a), floor(b)) if down else (ceil(b), floor(a))
            ppm = 3000 + protocol - 3000*protocol//1000000
            gross = ceil(Fraction(net * 1000000, 1000000-ppm))
            self.assertEqual(capacity(m, down),
                             dict(amount_in=gross, amount_out=output, sqrt_x96=end, stop='gap'))
            self.assertIsNone(diagnose(m, down, gross)['reason'])
            self.assertEqual(diagnose(m, down, gross+1)['reason'], 'Insufficient continuous depth')

    def test_last_safe_integer_inside_band(self):
        # Independent endpoint check using Solidity's exact two truncations.
        for spacing in (1, 200, 32767):
            edge = max(600, spacing)
            m = build(pool(spacing=spacing), [row(-edge, edge)])
            for down in (True, False):
                result = capacity(m, down)
                self.assertEqual(result['stop'], 'band')
                for step in (0, 1):
                    q = m.quote(down, result['amount_in'] + step)
                    relative = (q['sqrt_x96'] * UNIT // Q96)**2 // UNIT
                    self.assertEqual(abs(relative-UNIT) <= 2*10**16, step == 0)
                self.assertIn('spot', diagnose(m, down, result['amount_in']+1)['reason'])

    def test_boundary_state_preserved(self):
        rows = [row(-100, 0), row(0, 100, 2*L, index=1), row(0, 100, 0, index=2)]
        at = build(pool(liquidity=2*L), rows)
        crossed = build(pool(tick=-1), rows)
        for down in (True, False):
            self.assertEqual(capacity(at, down), capacity(crossed, down))
        removed = build(pool(liquidity=0), [*rows, row(0, 100, -2*L, index=3)])
        self.assertEqual(capacity(removed, True)['stop'], 'no_active')

    def test_distinct_fee_screens(self):
        high = build(pool(fee=25000), [row(-1200, 1200)])
        self.assertEqual(diagnose(high, False, UNIT)['reason'], 'gross')
        low = build(pool(fee=0, protocol_fee=0), [row(-1200, 1200)])
        end = capacity(low, True)['amount_in']
        self.assertEqual(diagnose(low, True, end)['reason'], 'additional')

    def test_signed_limit_before_farther_price_boundary(self):
        size = 1 << 110
        m = build(pool(tick=400001, sqrt_x96=sqrt(400001), spacing=200, liquidity=size),
                  [row(399400, 401000, size)])
        for down in (True, False):
            room = capacity(m, down)
            self.assertEqual(room['stop'], 'raw_limit')
            self.assertTrue(0 < room['amount_out'] < 1 << 127)
            with self.assertRaises(ValueError):
                m.quote(down, room['amount_in'] + 1)

    def test_reject_inconsistent_books(self):
        for p, rows in (
            (pool(), []), (pool(hook=WHO), [row(-10, 10)]), (pool(fee=100000), []),
            (pool(lp_fee=1), []), (pool(tick=1), [row(-10, 10)]),
            (pool(tick=0, sqrt_x96=sqrt(1)), [row(-10, 10)]),
            (pool(), [row(-2, 10)]), (pool(), [row(-10, 10, salt=-1)]),
            (pool(), [row(-10, 10), row(-10, 10, 0)]),
            (pool(), [row(-10, 10), row(-10, 10, -1, index=1, salt=8)]),
            (pool(liquidity=0), [row(-10, 10, 0)]),
            (pool(liquidity=1 << 126), [row(-10, 10, 1 << 126)]),
        ):
            with self.assertRaises(ValueError):
                build(p, rows)


if __name__ == '__main__':
    unittest.main()
