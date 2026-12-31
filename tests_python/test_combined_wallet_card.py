"""Focused controls for the fixed-block position plus earnings route."""
from copy import deepcopy
from pathlib import Path
import re
from types import SimpleNamespace
import unittest

from frontend_api.service import Projection, ProjectionError
from zzz_ops.errors import WorkLimit
from zzz_ops.work_budget import Budget, BudgetedRPC, consume, request_scope


class CombinedCard(unittest.TestCase):
    def setUp(self):
        p = self.p = object.__new__(Projection)
        p.rpc = self.original = BudgetedRPC(None)
        p.mint_integration_version = 3
        p.wallet_transport_batch = 1
        p.accounting_version = 7
        p.lineage = None
        p.history = object()
        self.snapshot = object()
        self.anchor = (99, '0x' + 'a' * 64)
        self.calls = []
        self.position = dict(token_id='5', owner='0x' + '1' * 40, lifecycle=dict(paused=False),
                             provenance=dict(block_number=99, block_hash=self.anchor[1],
                                             block_timestamp=1000, configuration_sha256='5' * 64))
        self.earnings = deepcopy(self.position)

        def at(*where):
            self.assertEqual(self.anchor, where)
            self.calls.append('anchor')
            return self.snapshot

        def part(name, row):
            def read(identifier, *, snapshot):
                self.assertEqual(identifier, 5)
                self.assertIs(snapshot, self.snapshot)
                self.calls.append(name)
                consume('calls')
                return row
            return read
        p._snapshot_at = at
        p._nft = part('position', self.position)
        p.earnings_history = SimpleNamespace(_read=part('earnings', self.earnings))

    def test_one_snapshot_budget_even_when_second_leg_fails(self):
        with request_scope(Budget(calls=1)), self.assertRaises(WorkLimit):
            self.p.card_at(5, *self.anchor)
        self.assertIs(self.p.rpc, self.original)
        self.assertEqual(self.calls, ['anchor', 'position', 'earnings'])
        self.calls.clear()
        item = self.p.card_at('5', *self.anchor)
        self.assertEqual(self.calls, ['anchor', 'position', 'earnings'])
        self.assertEqual(item, dict(self.position, card_earnings=self.earnings))
        self.assertNotIn('card_earnings', self.position)
        self.assertIs(self.p.rpc, self.original)

    def test_mismatch_discards_both_halves(self):
        for row in (self.earnings, self.earnings['provenance']):
            for key in set(row) - {'provenance'}:
                with self.subTest(key=key):
                    original = row[key]
                    row[key] = None
                    with self.assertRaisesRegex(ProjectionError, 'identity differs'):
                        self.p.card_at('5', *self.anchor)
                    self.assertIs(self.p.rpc, self.original)
                    row[key] = original

    def test_no_profile_or_invalid_identifier_starts_no_reads(self):
        for field, value in [('mint_integration_version', 2), ('lineage', object()), ('wallet_transport_batch', 0)]:
            original = getattr(self.p, field)
            setattr(self.p, field, value)
            with self.assertRaisesRegex(ProjectionError, 'unavailable'):
                self.p.card_at('5', *self.anchor)
            setattr(self.p, field, original)
        for token in ('05', '0x5', True, str(1 << 256)):
            with self.assertRaises(ValueError):
                self.p.card_at(token, *self.anchor)
        self.assertFalse(self.calls)

    def test_ingress_allowlist_is_narrow(self):
        for prefix, suffix in (('', ''), ('/api', 'prefixed-')):
            path = Path(__file__).resolve().parents[1] / 'config/nginx' / ('popl-api-' + suffix + 'locations.conf')
            route = re.search('location ~ "([^"]+)"', path.read_text()).group(1)
            base = prefix + '/v1/nfts/5'
            anchor = '/at/99/' + self.anchor[1]
            for part in ('', '/earnings', '/card'):
                self.assertRegex(base + part + anchor, route)
            for path in ('/card', '/card/earnings' + anchor, '/card' + anchor + '?',
                         '/card' + anchor.replace('/99/', '/099/'), '/card' + anchor.upper()):
                self.assertNotRegex(base + path, route)
