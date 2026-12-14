"""Independent single-range quotes for a destination distinct from the venue."""
from fractions import Fraction
from math import ceil, floor

from demand import matched, project, screen
from market import sqrt
from portfolio import amounts
from tape import add, value

Q = 2 ** 96
P = sqrt(124000) + 1
FEE = 10009
PACKED = 4097000


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


class _Venue:
    """Analytic test double. Deep local interval, symmetric protocol fees."""
    lp_fee = FEE
    protocol_fee = PACKED
    sqrt_x96 = P

    def __init__(self, fault=None):
        self.fault = fault
        if fault == 'pre':
            self.sqrt_x96 = 2*P

    def fee(self, direction):
        return 10999

    def quote(self, direction, gross):
        if self.fault == 'gap':
            raise ValueError('depth gap')
        if self.fault == 'missing':
            return None
        net = gross*989001//1000000
        L = 10 ** 28
        x, y = Fraction(L*Q, P), Fraction(L*P, Q)
        if direction:
            after = ceil(L*Q/(x+net))
            out = floor(y-Fraction(L*after, Q))
        else:
            after = floor((y+net)*Q/L)
            out = floor(x-Fraction(L*Q, after))
        if self.fault == 'post':
            after = 2*P
        if self.fault == 'short':
            gross -= 1
        if self.fault == 'floor':
            out //= 2
        return dict(amount_in=gross, amount_out=out, fee_ppm=10999, sqrt_x96=after)


def scenarios():
    cases = matched(P, 124000)
    check(len(cases) == len({(c['scenario'], c['budget_eth']) for c in cases}) == 12,
          'matched case coverage')
    for ctx in cases:
        label, budget = ctx['scenario'], ctx['budget_eth']*10**18
        inventory = ctx['inventory']
        check(0 <= budget-value(inventory, P) <= 2 and inventory == amounts(ctx['old_main'], P),
              'opening inventory')
        is_edge = label.startswith('edge')
        check((8500 <= ctx['distance_bps'] < 10000) == is_edge == (min(inventory) > 0),
              'old geometry')
        deep = project(ctx, FEE, PACKED)
        result = screen(ctx, _Venue())
        for outcome in (deep, result):
            check(outcome['reason'] is None and not outcome['authorized'] and
                  not outcome['gas_verified'] and 0 < len(outcome['attempts']) <= 8,
                  'no executable authority')
            trade = outcome['swap']
            check(trade['zero_for_one'] == label.endswith('eth') and
                  trade['amount_out'] >= trade['minimum_out'] > 0 and
                  trade['sqrt_x96'] == outcome['spot_x96'] == P and
                  (trade['venue_after_x96'] == P) == (outcome is deep), 'two markets')
            a, b = trade['amount_in'], trade['amount_out']
            user = int(not trade['zero_for_one'])
            actual = list(inventory)
            actual[user] -= a
            actual[1-user] += b
            check(tuple(actual) == add(amounts(outcome['main'], P, True),
                                       amounts(outcome['residual'], P, True), outcome['idle']),
                  'gross debt and unused amounts')
            check(0 < trade['amount_in_wei'] < budget//2 and
                  outcome['retained_wei']*100 >= outcome['before_wei']*97, 'capital limits')
    for fault in ('pre', 'post', 'short', 'floor', 'gap', 'missing'):
        failure = screen(cases[0], _Venue(fault))
        check(failure['reason'] and failure['swap'] is None and 'main' not in failure,
              'invalid alternate quote')
    check(project(cases[0], FEE, 1001)['reason'] == 'Invalid venue fee', 'packed fee')
    check(project(dict(cases[0], reference_x96=P*2), FEE, PACKED)['reason'],
          'target/reference mismatch')


if __name__ == '__main__':
    scenarios()
    print('Twelve matched inventories, separate venue quotes, LP debts and refusal controls passed.')
