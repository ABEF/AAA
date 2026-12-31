"""Offline V12 event replay and independent LP math. Pass an admitted capsule last.

Run with python -I -B rehearsal/popl-integrity/test_asymmetric.py CAPSULE.
Synthetic event and position inputs only. No node, deployment or provider.
"""
from copy import deepcopy
from fractions import Fraction
from pathlib import Path
import sys
import unittest

if __name__ != '__main__':
    raise unittest.SkipTest('Run this isolated check with an admitted capsule')

sys.path.insert(0, str(Path(__file__).resolve().parent))
import buckets  # exercise consumes the final argument and verifies the capsule
from exercise import capsule, sources
from frontend_api.earnings_exact_lp import ExactReplay, EXACT_TOPICS
from frontend_api.earnings_replay import TOPICS, ZERO
from frontend_api.history import HistoryError


ETH, ZZZ = ZERO, '0x'+'ab'*20
ASSETS = (ETH, ZZZ)
IDS = (11, 22, 33)


class Ledger:
    """Deliver ABI-shaped rows to the same exact-unit replay as the wallet."""
    def __init__(self):
        self.model = ExactReplay(86460, selected=IDS)
        roles = ('fees', 'rewards', 'vault', 'membership', 'royalties', 'nft')
        self.model.begin({r:r for r in roles}, ASSETS, [ETH],
                         fee_intake_version=1, royalty_settlement_version=4)
        self.stamp = 40
        self.index = 0
        self.emit('royalties', 'AssetAdded', (0,), (0,))
        self.emit('royalties', 'MintEndConfigured', (), (100, 3700))
        for token in IDS:
            self.emit('nft', 'Transfer', (0, 100, token))
        self.stamp = 50
        self.join(11, 1, 9, 9, 1)
        self.join(22, 2, 7, 7, 2)

    def emit(self, role, name, indexed, values=()):
        topic, = ([h for h, row in EXACT_TOPICS.items() if row[0] == name] or
                  [h for (r, h), row in TOPICS.items() if r == role and row[0] == name])
        self.index += 1
        self.model(role, [topic, *(f'0x{x:064x}' for x in indexed)],
                   '0x'+''.join(f'{v:064x}' for v in values), self.stamp,
                   f'0x{self.stamp:064x}', self.stamp, f'0x{1000+self.stamp:064x}', self.index)

    def join(self, token, bucket, weight, supply, members):
        ordinal = IDS.index(token)+1
        self.emit('rewards', 'ShareWeightSynchronized', (token, bucket), (ordinal, 0, weight, supply))
        self.emit('rewards', 'CollectiveWeightSynchronized', (token,), (ordinal, 0, 1, members))
        self.emit('membership', 'MembershipActivated', (token,))
        self.emit('royalties', 'Activated', (token,), (ordinal,))
        self.emit('vault', 'SharesAdded', (token, bucket), (weight, 100*10**18))

    def allocate(self, bucket, asset, units, dust):
        key = bucket, int(asset,16)
        if units:
            self.emit('rewards', 'PoolRewardsCredited', key, (16*units, 2*units))
        self.emit('fees', 'FeesAllocated', key, (20*units, dust))

    def flush(self, bucket, asset, dust):
        key = bucket, int(asset,16)
        self.emit('rewards', 'PoolRewardsCredited', key, (dust, 0))
        self.emit('fees', 'MembershipDustSettled', key, (dust,))


def snapshot(dust, owners, compound, globals_):
    return ([], {k:dict(dust=list(dust[k-1]), root=[0,*owners[k-1]],
                       compound=list(compound[k-1])) for k in (1,2)}, globals_)


class AsymmetricFees(unittest.TestCase):
    def test_wrapped_growth_rounds_each_leg_each_interval(self):
        q = buckets.Q128
        # Both subunit legs lose their own fraction before the next checkpoint.
        prior = {1:(3, (), (2**256-q//4,0), (0,2*q)),
                 2:(1, (), (9,2**256-2*q), (9+3*q//4,0))}
        self.assertEqual(buckets.owed(prior), [[0,6],[0,2]])
        after = {1:(3, (), prior[1][3], (q//4,2*q)),
                 2:(1, (), prior[2][3], (9+2*q,q-1))}
        self.assertEqual(buckets.owed(after), [[0,0],[1,0]])

    def test_opposite_inventories_round_debt_up_and_value_down(self):
        q = 2**96
        legs = [((q//2, 3*q//4), 701), ((5*q//4, 2*q), 103)]
        for price in (q//3, q//2, 2*q//3, q, 5*q//4, 7*q//4, 2*q, 3*q):
            for bounds, size in legs:
                lo, hi = (Fraction(x,q) for x in bounds)
                mid = min(hi, max(lo, Fraction(price,q)))
                inventory = (size*(1/mid-1/hi), size*(mid-lo))
                for up in (False,True):
                    expected = tuple(-(-a//1) if up else a//1 for a in inventory)
                    self.assertEqual(buckets.accounting._amounts(bounds, price, size, up), expected)

    def test_carry_day_boundary_and_partial_claim(self):
        log = Ledger()
        m = log.model
        log.stamp = 60
        log.allocate(1, ETH, 0, 19)
        log.allocate(2, ZZZ, 0, 19)
        log.stamp = 61
        log.allocate(1, ETH, 1, 0)
        self.assertEqual(m.day['lp_processed', ETH], 1)
        self.assertEqual(m.totals['lp_processed', ETH], 20)
        self.assertEqual(m.fee_dust[2, ZZZ], 19)
        self.assertEqual([m.components(i, ETH) for i in IDS], [(16,1),(0,1),(0,0)])
        log.stamp = 62
        log.emit('rewards','Claimed',(11,0,100),(17,))
        self.assertEqual([m.components(i, ETH) for i in IDS], [(0,0),(0,1),(0,0)])
        self.assertEqual(m.account_totals[11]['lp_individual', ETH],16)
        self.assertEqual(m.account_totals[11]['lp_collective', ETH],1)
        m.finish()

    def test_two_bucket_barrier_and_fees_before_new_member(self):
        log = Ledger()
        m = log.model
        log.stamp = 60
        old = ((19,1),(7,19))
        for b, amounts in enumerate(old,1):
            for asset, dust in zip(ASSETS, amounts):
                log.allocate(b, asset, 0, dust)
        log.stamp = 61
        for b, amounts in enumerate(old,1):
            for asset, dust in zip(ASSETS, amounts):
                log.flush(b, asset, dust)
        # Both entry harvests must settle separately before weights change.
        for asset, remainder in zip(ASSETS,(1,18)):
            log.allocate(1, asset, 1, remainder)
            log.flush(1, asset, remainder)
        for asset, remainder in zip(ASSETS,(19,2)):
            log.allocate(1, asset, 0, remainder)
            log.flush(1, asset, remainder)
        log.join(33, 1, 3, 12, 3)
        self.assertEqual([m.components(i, ETH) for i in IDS], [(55,1),(7,1),(0,0)])
        self.assertEqual([m.components(i, ZZZ) for i in IDS], [(37,1),(19,1),(0,0)])
        for asset, processed in zip(ASSETS,(66,60)):
            self.assertEqual(m.totals['lp_processed',asset],processed)
            self.assertEqual(m.totals['lp_compounding_allocated',asset],1)
            self.assertEqual(m.totals['lp_buyback_allocated',asset],1)
            self.assertEqual(sum(sum(m.components(i,asset)) for i in IDS),processed-2)
        self.assertFalse(any(m.fee_dust.values()))
        zeros = ((0,0),(0,0))
        pre = snapshot(old,zeros,zeros,[[0]*3,[0]*3])
        post = snapshot(zeros,((55,37),(7,19)),zeros,[[1,64,2],[1,58,2]])
        self.assertEqual(buckets.split(pre,post,1,[[21,38],[19,2]],entry=True),
                         [[1,46,0],[1,40,0]])
        log.stamp = 62
        log.allocate(1, ETH, 3, 0)
        self.assertEqual([m.components(i,ETH) for i in IDS], [(91,3),(7,3),(12,2)])
        m.finish()

    def test_compound_distinguishes_existing_and_new_reserves(self):
        # First settlement releases the old reserve. Second settlement starts a fresh one.
        pre = snapshot(((19,2),(4,7)),((5,6),(2,3)),((10,12),(1,4)),[[2,11,4],[8,13,4]])
        post = snapshot(((19,0),(4,7)),((37,54),(2,3)),((1,1),(1,4)),[[4,47,8],[11,67,10]])
        gross = [[1,39],[39,19]]
        self.assertEqual(buckets.split(pre,post,1,gross,compound=True),[[2,0,19],[3,0,0]])
        for path in ((1,1,'compound',1),(1,2,'compound',0),(1,1,'root',1),
                     (1,2,'dust',0),(2,0,0),(2,0,1),(2,1,2)):
            bad = deepcopy(post)
            target = bad
            for part in path[:-1]:
                target = target[part]
            target[path[-1]] += 1
            with self.assertRaises(ValueError):
                buckets.split(pre,bad,1,gross,compound=True)

    def test_wrong_credit_and_unfunded_dust_are_rejected(self):
        for credit in ((15,3),(18,0),(16,1)):
            log = Ledger()
            log.emit('rewards','PoolRewardsCredited',(1,0),credit)
            with self.assertRaises(HistoryError):
                log.emit('fees','FeesAllocated',(1,0),(20,0))
        log = Ledger()
        log.allocate(1, ETH, 0, 19)
        with self.assertRaises(HistoryError):
            log.flush(2, ETH, 19)


sources(capsule)
unittest.main()
