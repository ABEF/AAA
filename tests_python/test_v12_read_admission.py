"""Fixed artwork, lifecycle and profile refusal at the actual Projection boundary."""
from collections import Counter
import copy
import unittest

from frontend_api import fixed_artwork as art
from frontend_api.service import Projection, ProjectionError
from frontend_api.wallet_view import _same_page
from frontend_api.history import HistoryError
from tests_python.test_exact_lp_profile7 import Fresh7API
from tests_python.test_frontend_api import addr, words
from tests_python.v12_wallet_fixture import ORDER_HASH, V12, artwork, bind_v12, put_artwork
from zzz_ops.abi import calldata, keccak256


class FixedReadTests(unittest.TestCase):
    def setUp(self):
        f = Fresh7API(self)
        self.cfg, self.c, self.rpc = f.config, f.c, f.rpc
        bind_v12(self.cfg, self.c, self.rpc.put, self.rpc.codes)
        self.put('royalties', 'mintEnd()', 4000)
        self.put('royalties', 'mintEndRevision()', 1)
        self.p = Projection(self.cfg, self.rpc, clock=lambda: 4000)

    def put(self, role, method, value):
        self.rpc.put(self.c[role], method, values=(value,))

    def supply(self, count, vault=None):
        self.put('nft', 'mintedCount()', count)
        if count:
            identifier = int.from_bytes(keccak256(bytes.fromhex(
                words(31337, vault or self.c['vault'], count)[2:])), 'big')
            put_artwork(self.c, self.rpc.put, count, identifier)
            return identifier

    def test_artwork_table_and_boundaries(self):
        rows = [art.expected(i) for i in range(1, 1001)]
        self.assertEqual(rows, [artwork(i) for i in range(1, 1001)])
        self.assertEqual(Counter(row[0] for row in rows), {0:600, 1:300, 2:100})
        self.assertEqual(ORDER_HASH, art.ORDER_HASH)
        self.assertEqual(V12, '0x' + keccak256(art.DOMAIN).hex())
        for ordinal in (0, 1001, -1, True, 2.0, '1'):
            with self.subTest(ordinal=ordinal), self.assertRaises(ValueError):
                art.expected(ordinal)

    def test_profile_requires_complete_explicit_markers_before_rpc(self):
        before = len(self.rpc.calls)
        for key in ('mint_integration_version', 'mint_artwork_profile', 'canonical_schema',
                    'execution_price_version', 'protocol_policy_version', 'accounting_version',
                    'custody_version', 'fee_intake_version'):
            for value in (None, True, str(self.cfg[key]), float(self.cfg[key]), 0):
                cfg = copy.deepcopy(self.cfg)
                if value is None:
                    del cfg[key]
                else:
                    cfg[key] = value
                with self.subTest(field=key, bad=value), self.assertRaises(ValueError):
                    Projection(cfg, self.rpc)
        for key, bad in (('mint_integration_version', 2), ('protocol_policy_version', 1),
                         ('mint_artwork_profile', 2), ('canonical_schema', 10), ('canonical_schema', 11)):
            with self.subTest(field=key), self.assertRaises(ValueError):
                Projection({**self.cfg, key:bad}, self.rpc)
        self.assertEqual(before, len(self.rpc.calls))

    def test_pinned_mint_controls_no_draw_or_checkout_inference(self):
        for count in (0, 1, 444, 1000):
            self.supply(count)
            readiness = self.p.mint_readiness()
            protocol = self.p.protocol()
            self.assertEqual(readiness['assignment'], 'fixed_at_mint')
            self.assertEqual(readiness['last_verified_ordinal'], count or None)
            self.assertEqual(readiness['remaining_mint_supply'], 1000 - count)
            self.assertEqual(readiness['new_minting_stopped'], count == 1000)
            self.assertNotIn('coordinator', readiness)
            for report in (readiness, protocol):
                self.assertEqual(report['provenance']['artwork_order_hash'], ORDER_HASH)
                self.assertEqual(report['provenance']['canonical_schema'], 12)
                state = report.get('minting', report)
                self.assertIsNone(state['available'])
                self.assertFalse(state['direct_transaction_preparation_supported'])
                self.assertEqual(state['stage_eligibility'], 'unverified')
        self.put('nft', 'mintedCount()', 1001)
        for read in (self.p.protocol, self.p.mint_readiness):
            with self.assertRaises(ProjectionError):
                read()
        obsolete = {calldata(k) for k in ('nextToFinalize()', 'remainingToReveal()',
                                          'randomnessConfigured()', 'randomnessCoordinator()')}
        for method, params in self.rpc.calls:
            if method == 'eth_call':
                self.assertNotIn(params[0]['data'], obsolete)
                self.assertEqual(params[-1], dict(blockHash=self.rpc.hash, requireCanonical=True))

    def test_inconsistent_mutable_and_immutable_inputs_refused(self):
        self.supply(2)
        for role, method, value in (
                ('handoff', 'SCHEMA()', '0x'+keccak256(b'ZZZ_CANONICAL_SAME_CHAIN_EXACT_LP_SEADROP_V10').hex()),
                ('protocol_policy', 'PROTOCOL_POLICY_VERSION()', 1),
                ('nft', 'artworkOrderHash()', int(ORDER_HASH, 16)^1),
                ('nft', 'MINT_ARTWORK_PROFILE()', 2),
                ('seadrop_mint', 'MINT_INTEGRATION_VERSION()', 3),
                ('royalties', 'mintEndRevision()', 0)):
            key = self.c[role], calldata(method)
            prior = self.rpc.responses[key]
            self.put(role, method, value)
            with self.subTest(method=method), self.assertRaises(ProjectionError):
                self.p.mint_readiness()
            self.rpc.responses[key] = prior
        self.supply(2, addr(711))
        with self.assertRaisesRegex(ProjectionError, 'original V12 Vault'):
            self.p.mint_readiness()

    def test_replacement_retains_origin_and_closed_sale_with_zero_local_revision(self):
        self.put('access', 'canonicalState()', 0)
        self.put('handoff', 'phase()', 5)
        self.put('handoff', 'incomingSource()', addr(710))
        self.put('vault_canonical', 'originVault()', addr(711))
        self.put('royalties', 'mintEnd()', 399)
        self.put('royalties', 'mintEndRevision()', 0)
        self.supply(2, addr(711))
        state = self.p.mint_readiness()
        self.assertTrue(state['new_minting_stopped_by_sale_window'])
        self.assertEqual(state['lifecycle']['origin']['vault'], addr(711))
        self.assertEqual(state['sale_window']['status'], 'closed')
        self.supply(2)
        with self.assertRaises(ProjectionError):
            self.p.mint_readiness()

    def test_partial_import_never_reports_mint_inventory(self):
        self.put('access','canonicalState()',2)
        self.put('handoff','phase()',4)
        self.put('handoff','incomingSource()',addr(752))
        with self.assertRaisesRegex(ProjectionError, 'Importing'):
            self.p.mint_readiness()

    def test_changed_anchor_after_fixed_read_refuses_result(self):
        self.supply(18)
        self.rpc.reorg_after_calls = True
        with self.assertRaises(ProjectionError):
            self.p.mint_readiness()

    def test_page_composition_refuses_profile_mixing_at_identical_hash(self):
        keys = ('schema','chain_id','wallet','nft_contract','count','offset','chunk_size',
                'token_ids','next_offset','inventory_sha256','lifecycle')
        proof = dict(block_number=88, block_hash=self.rpc.hash, block_timestamp=4000,
                     configuration_sha256=self.p.identity, confirmations=12, finality='confirmation_depth_only',
                     **art.provenance(self.p))
        left = dict(dict.fromkeys(keys, 1), provenance=proof)
        for k in art.provenance(self.p):
            right = copy.deepcopy(left)
            del right['provenance'][k]
            with self.subTest(key=k), self.assertRaisesRegex(HistoryError, 'mint identity'):
                _same_page(left, right)
