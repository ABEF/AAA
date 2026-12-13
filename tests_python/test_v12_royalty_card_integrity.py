"""V12 card consistency at the one-hour cutoff and during currency outages."""
from itertools import accumulate, product
import unittest

from frontend_api.royalty_reporting import _check_ticket_prefix
from frontend_api.service import ProjectionError, ZERO
from tests_python import test_v12_backend_wallet as wire
from zzz_ops.abi import calldata


class RoyaltyCardIntegrity(unittest.TestCase):
    def setUp(self):
        # Reuse the V12 byte-level RPC fixture, including its immutable
        # ordinal assignment, transfer, two active NFTs and one dormant NFT.
        self.f = wire.V12WalletTests()
        self.addCleanup(self.f.doCleanups)
        self.f.fixture()
        self.token = self.f.ids[1]

    def put(self, sig, *args, value):
        self.f.put(self.f.c['royalties'], sig, args, (value,))

    def test_deferred_token_cannot_pay_until_eligible(self):
        asset = wire.USD_TOKEN
        self.put('effectiveEligibleCount(address)', asset, value=1)
        self.put('eligibleWeight(address)', asset, value=2)
        self.put('eligibleFor(uint256,address)', self.token, asset, value=0)
        with self.assertRaisesRegex(ProjectionError, 'Deferred royalty'):
            self.f.p.nft(self.token)
        self.put('claimable(uint256,address)', self.token, asset, value=0)
        eth, token = self.f.p.nft(self.token)['claimable']['royalties']
        self.assertEqual((eth['raw'], token['eligibility'], token['raw']), ('4', 'deferred', '0'))
        self.f.inner.codes[asset] = '0x'
        self.f.rpc.reads.clear()
        eth, token = self.f.p.nft(self.token)['claimable']['royalties']
        self.assertEqual((eth['raw'], token['eligibility'], token['raw']), ('4', 'deferred', None))
        self.assertNotIn((self.f.c['royalties'], calldata('claimable(uint256,address)', self.token, asset)),
                         self.f.rpc.reads)

    def test_native_supply_and_ticket_suffix_must_fit_the_activation_order(self):
        self.put('eligibleWeight(address)', ZERO, value=2)
        with self.assertRaisesRegex(ProjectionError, 'ticket supply'):
            self.f.p.nft(self.token)
        self.put('eligibleWeight(address)', ZERO, value=3)
        self.put('ticketStart(uint256)', self.token, value=2)
        with self.assertRaisesRegex(ProjectionError, 'ticket suffix'):
            self.f.p.nft(self.token)
        # Last NFT corrected. Remaining tickets cannot fit a fourth weight.
        self.put('ticketStart(uint256)', self.token, value=3)
        self.put('totalWeight()', value=6)
        with self.assertRaisesRegex(ProjectionError, 'ticket suffix'):
            self.f.p.nft(self.f.ids[0])

    def test_opening_cohort_preview_precedes_materialized_tickets(self):
        asset = wire.USD_TOKEN
        self.put('eligibleWeight(address)', asset, value=0)
        self.put('allocationCursor(address)', asset, value=0)
        result = self.f.p.nft(self.token)['claimable']['royalties'][1]
        self.assertEqual((result['eligible'], result['raw']), (True, '22'))
        # Cursor movement proves the initial allocation already ran.
        self.put('eligibleWeight(address)', asset, value=2)
        self.put('allocationCursor(address)', asset, value=1)
        with self.assertRaisesRegex(ProjectionError, 'ticket supply'):
            self.f.p.nft(self.token)
        # An ERC-20 prefix may lag. It cannot stop inside a Rare NFT.
        self.put('eligibleWeight(address)', asset, value=1)
        self.put('allocationCursor(address)', asset, value=0)
        with self.assertRaisesRegex(ProjectionError, 'splits'):
            self.f.p.nft(self.f.ids[0])

    def test_preopening_zero_rewards_cannot_hide_cursor_movement(self):
        block = dict(blockHash=self.f.rpc.hash(99), requireCanonical=True)
        assets = [ZERO, wire.USD_TOKEN]
        self.put('royaltiesOpen()', value=0)
        for asset in assets:
            self.put('claimable(uint256,address)', self.token, asset, value=0)
            self.put('allocationCursor(address)', asset, value=0)
        def locked():
            return self.f.p.royalty_reporting.read(
                self.token, 1, assets, dict.fromkeys(assets, True), block, timestamp=1020399)
        self.assertFalse(locked()['opening']['claims_open'])
        self.put('allocationCursor(address)', wire.USD_TOKEN, value=1)
        with self.assertRaisesRegex(ProjectionError, 'ticket supply'):
            locked()


class AllocationGeometry(unittest.TestCase):
    def test_all_short_rarity_orders_and_deferred_cutoffs(self):
        for total in range(1, 6):
            for weights in product((1, 2, 3), repeat=total):
                sums = list(accumulate(weights, initial=0))
                for ordinal, weight in enumerate((0, *weights)):
                    first = sums[ordinal-1]+1 if ordinal else 0
                    for count in range(total+1):
                        # A lagging currency can first settle its raw prefix
                        # after the initial cohort has become effective.
                        for raw in range(count+1):
                            _check_ticket_prefix(total, sums[-1], ordinal, first, weight,
                                                 count, sums[raw], 0, native=False, opened=True)
                        _check_ticket_prefix(total, sums[-1], ordinal, first, weight,
                                             count, sums[count], 0, native=False, opened=False)
