"""An abort restores the original rights only for the matching frozen attempt."""
import unittest

from frontend_api.history import HistoryError, ZERO
from tests_python.test_exact_lp_backend import Feed, IDS, OWNER, OTHER, ZZZ


class HandoffIdentity(unittest.TestCase):
    def frozen(self):
        f = Feed()
        f.mint(IDS[0])
        f.activate(IDS[0], 101)
        f.fees()
        f.emit('handoff','Frozen(bytes32,address)',[7,OWNER],[])
        return f

    def test_invalid_frozen_destination(self):
        for dest, reason in [(ZERO, 'Missing frozen destination'),
                             (1 << 160, 'Malformed indexed history address')]:
            with self.subTest(dest=dest):
                f = Feed()
                with self.assertRaisesRegex(HistoryError, reason):
                    f.emit('handoff', 'Frozen(bytes32,address)', [7, dest], [])

    def test_incomplete_or_unrelated_terminal_event(self):
        for event, indexed, values, reason in [
            ('Aborted(bytes32)', [8], [], 'Abort differs from frozen handoff'),
            ('Retired(bytes32,address,bytes32)', [8,OWNER], [11], 'Retirement differs from frozen handoff'),
            ('Retired(bytes32,address,bytes32)', [7,OTHER], [11], 'Retirement differs from frozen handoff'),
            (None, [], [], 'Missing canonical abort or retirement'),
        ]:
            with self.subTest(event=event, indexed=indexed):
                f = self.frozen()
                with self.assertRaisesRegex(HistoryError, reason):
                    if event:
                        f.emit('handoff', event, indexed, values)
                    f.model.finish()

    def test_retirement_must_match_each_verified_receipt_field(self):
        for key, wrong in dict(number=2, transaction='0x'+'fe'*32, handoff='0x'+'cc'*32,
                               root='0x'+'ee'*32, block_hash='0x'+'ab'*32, timestamp=101,
                               destination=OTHER, retired_index=90).items():
            with self.subTest(field=key):
                f = self.frozen()
                f.emit('handoff','Retired(bytes32,address,bytes32)',[7,OWNER],[11])
                f.model.finish()
                boundary = f.boundary(OTHER,OWNER,7,11)._replace(**{key: wrong})
                with self.assertRaisesRegex(HistoryError, 'Indexed retirement'):
                    f.model.begin(f.roles, [ZERO, ZZZ], [ZERO], boundary,
                                  fee_intake_version=1, royalty_settlement_version=4)

    def test_successor_cannot_substitute_an_activation(self):
        for key, wrong in dict(number=2, tx='0x'+'ee'*32, block_hash='0x'+'ab'*32, timestamp=101,
                               source=ZERO, index=0, root=12, handoff=8).items():
            with self.subTest(field=key):
                f = self.frozen()
                f.emit('handoff','Retired(bytes32,address,bytes32)',[7,OWNER],[11])
                f.model.finish()
                b = f.boundary(OTHER,OWNER,7,11)
                f.model.begin(f.roles, [ZERO, ZZZ], [ZERO], b, fee_intake_version=1, royalty_settlement_version=4)
                row = dict(number=b.number, tx=b.transaction, block_hash=b.block_hash, timestamp=b.timestamp,
                           source=b.source, index=b.activated_index, root=11, handoff=7)
                row[key] = wrong
                from zzz_ops.abi import keccak256
                topics = ['0x'+keccak256(b'Activated(bytes32,address,bytes32)').hex(),
                          '0x'+format(row['handoff'], '064x'), '0x'+format(int(row['source'], 16), '064x')]
                with self.assertRaises(HistoryError):
                    f.model(f.roles['handoff'], topics, '0x'+format(row['root'], '064x'),
                            row['number'], row['block_hash'], row['timestamp'], row['tx'], row['index'])

    def test_independent_retry_preserves_original_credits(self):
        f = self.frozen()
        f.emit('handoff','Aborted(bytes32)',[7],[])
        f.model.finish()
        before = f.model.components(IDS[0], ZERO)
        self.assertEqual(before, (16, 2))
        f.emit('handoff','Frozen(bytes32,address)',[8,OTHER],[])
        f.emit('handoff','Retired(bytes32,address,bytes32)',[8,OTHER],[11])
        f.model.finish()
        lower = f.boundary(OWNER,OTHER,8,11)
        f.model.begin(f.roles, [ZERO, ZZZ], [ZERO], lower, fee_intake_version=1, royalty_settlement_version=4)
        f.emit('handoff','Activated(bytes32,address,bytes32)', [8,OWNER], [11])
        f.model.finish()
        self.assertEqual(f.model.components(IDS[0], ZERO), before)
