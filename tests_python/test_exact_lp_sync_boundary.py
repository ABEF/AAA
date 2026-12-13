"""Atomic contribution replay, including the actual exact7 event ordering."""
import hashlib
import unittest

from frontend_api.history import HistoryError, ZERO
from tests_python import test_exact_lp_source_wire as wire
from tests_python.test_exact_lp_backend import Feed, IDS, OWNER, ZZZ


SHARES = 'ShareWeightSynchronized(uint256,uint256,uint256,uint256,uint256,uint256)'
MEMBER = 'CollectiveWeightSynchronized(uint256,uint256,uint256,uint256,uint256)'
ADDED = 'SharesAdded(uint256,uint256,uint256,uint256)'


def activation(identifier=IDS[0], ordinal=1):
    return (
        ('rewards', SHARES, [identifier, 7], [ordinal, 0, 101, 101]),
        ('rewards', MEMBER, [identifier], [ordinal, 0, 1, 1]),
        ('membership', 'MembershipActivated(uint256)', [identifier], []),
        ('royalties', 'Activated(uint256,uint256)', [identifier], [2]),
        ('vault', ADDED, [identifier, 7], [101, 100*10**18]),
    )


class ExactSyncBoundaryTests(unittest.TestCase):
    def test_literal_activation_and_growth_acknowledge_in_their_own_frames(self):
        self.assertEqual(hashlib.sha256(wire.FIXTURE.read_bytes()).hexdigest(), wire.FIXTURE_SHA256)
        frames = wire.frames()
        model = wire.model_for()
        updates = 0
        for stage, logs, witness in frames:
            updates += sum(row['topics'][0] == wire.SYNC for row in logs)
            wire.apply(model, stage, logs)
            self.assertEqual(wire.actual_state(model, witness), witness[12:26])
            self.assertFalse(model.pending_share_sync or model.pending_member_sync)
        self.assertGreaterEqual(updates, 2)

    def test_activation_cannot_cross_transactions_at_any_step(self):
        rows = activation()
        for split in range(1, len(rows)):
            with self.subTest(split=split):
                f = Feed()
                f.mint(IDS[0])
                for row in rows[:split]:
                    f.emit(*row)
                f.tx += 1
                with self.assertRaisesRegex(HistoryError, 'crossed block or transaction'):
                    f.emit(*rows[split])

    def test_growth_rejects_split_anchor_with_matching_shares(self):
        f = Feed()
        f.mint(IDS[0])
        f.activate(IDS[0], 101)
        f.tx += 1
        f.emit('rewards', SHARES, [IDS[0], 7], [1, 101, 106, 106])
        ack = Feed()
        ack.mint(IDS[0])
        ack.activate(IDS[0], 101)
        ack.emit('rewards', SHARES, [IDS[0], 7], [1, 101, 106, 106])
        row = ack.emit('vault', ADDED, [IDS[0], 7], [5, 5*10**18])
        anchor = [1, '0x'+'aa'*32, 100, '0x'+format(f.tx, '064x')]
        for k, other in enumerate((2, '0x'+'bb'*32, 101, '0x'+format(f.tx+1, '064x'))):
            with self.subTest(field=k):
                altered = anchor.copy()
                altered[k] = other
                with self.assertRaisesRegex(HistoryError, 'crossed block or transaction'):
                    f.model(f.roles['vault'], row['topics'], row['data'], *altered, f.index+1)
                self.assertEqual(f.model.shares[IDS[0]], (7, 101))
        f.emit('vault', ADDED, [IDS[0], 7], [5, 5*10**18])
        f.model.finish()

    def test_activation_cannot_borrow_or_interleave_other_nft_updates(self):
        first = activation()
        other = activation(IDS[1], 2)
        for rows in ((first[1],), (first[0], other[1]), (first[0], first[1], other[2]),
                     (first[0], first[1], first[2], other[3]), (first[0], first[1], first[2], first[4]),
                     (first[0], ('rewards', SHARES, [IDS[1], 7], [2, 0, 101, 202]))):
            with self.subTest(rows=rows):
                f = Feed()
                for i in IDS:
                    f.mint(i)
                for row in rows[:-1]:
                    f.emit(*row)
                with self.assertRaises(HistoryError):
                    f.emit(*rows[-1])

    def test_faulty_currency_then_sequential_contributions_in_one_transaction(self):
        f = Feed()
        f.model.royalty_assets.add(ZZZ)
        f.emit('royalties', 'AssetAdded(address,uint256)', [ZZZ], [0])
        for i in IDS:
            f.mint(i)
        rows = activation()
        for row in rows[:3]:
            f.emit(*row)
        f.emit('royalties', 'RoyaltyAssetDeferred(uint256,address)', [IDS[0], ZZZ], [])
        f.emit(*rows[3])
        f.emit('nft', 'MetadataUpdate(uint256)', [], [IDS[0]])
        f.emit(*rows[4])
        f.emit('royalties', 'RoyaltyEligibilityRecovered(address,uint256,uint256)', [ZZZ], [1, 1])
        f.activate(IDS[1], 201)
        f.grow(IDS[0], 5)
        f.fees()
        f.model.finish()
        self.assertEqual(f.model.supply[7], 307)
        self.assertEqual(f.model.cohorts[ZZZ], set(IDS))
        self.assertEqual(sum(sum(f.model.components(i, ZERO)) for i in IDS), 18)

    def test_canonical_import_keeps_old_rights_without_a_new_contribution(self):
        f = Feed()
        f.mint(IDS[0])
        f.activate(IDS[0], 101)
        f.fees()
        f.tx += 1
        f.emit('handoff', 'Frozen(bytes32,address)', [99, OWNER], [])
        f.tx += 1
        f.emit('handoff', 'Retired(bytes32,address,bytes32)', [99, OWNER], [75])
        f.model.finish()
        lower = (1, *('0x'+format(n, '064x') for n in (f.tx, 99, 75)))
        f.roles = {role: '0x'+format(n, '040x') for n, role in enumerate(f.roles, 501)}
        f.model.begin(f.roles, [ZERO, ZZZ], [ZERO], lower=lower, fee_intake_version=1,
                      royalty_settlement_version=4)
        f.mint(IDS[0])  # Successor import Transfer before the cutover log.
        f.emit('handoff', 'Activated(bytes32,address,bytes32)', [99, OWNER], [75])
        f.tx += 1
        f.grow(IDS[0], 5)
        f.model.finish()
        self.assertEqual(f.model.mints, [IDS[0]])
        self.assertEqual(f.model.shares[IDS[0]], (7, 106))
        self.assertEqual(f.model.components(IDS[0], ZERO), (16, 2))
