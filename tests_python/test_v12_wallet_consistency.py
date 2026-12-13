"""Cross-route wallet failures with real V12 projection and isolated SQLite replay."""
from email.message import Message
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from frontend_api.custody import read as custody
from frontend_api.server import handler
from frontend_api.service import Projection, ProjectionError, ZERO, selected_header
from tests_python import test_v12_backend_wallet as lab
from tests_python.test_v12_earnings_history import fixture
from zzz_ops.errors import RpcError, WorkLimit


class WalletConsistency(unittest.TestCase):
    def make(self, **kw):
        self.case = lab.V12WalletTests()
        self.addCleanup(self.case.doCleanups)
        self.case.fixture(**kw)
        self.p = self.case.p
        self.ids = self.case.ids

    def change(self, role, name, args, value):
        self.case.put(self.case.c[role], name, args, (value,))

    def test_owner_only_inventory_refuses_ids_outside_the_mint_order(self):
        for ordinals in ((2, 1, 3), (1, 2, 1000)):
            self.make(ordinals=ordinals)
            for view in (self.p.wallet, lambda w: self.p.wallet_page(w, 99)):
                with self.subTest(order=ordinals, view=view), self.assertRaisesRegex(ProjectionError, 'V12 Vault'):
                    view(lab.OWNER)

    def test_ownership_preserves_transfers_and_successor_origin(self):
        for source in (None, lab.addr(201)):
            self.make(predecessor_vault=source)
            ids = list(map(str, sorted(self.ids)))
            self.assertEqual(self.p.wallet(lab.OWNER)['token_ids'], ids)
            self.assertEqual(self.p.wallet_page(lab.OWNER, 99)['token_ids'], ids)
            self.assertEqual(self.p.wallet(lab.PREVIOUS)['token_ids'], [])

    def test_reward_failure_does_not_hide_later_dormant_claim(self):
        self.make()
        original = self.p._uint
        seen = []
        def outage(role, name, *args, block):
            if name == 'claimable(uint256,address)':
                seen.append((role, args[0]))
                if role == 'rewards' and args[0] in (min(self.ids), self.ids[-1]):
                    raise RpcError('unreadable')
            return original(role, name, *args, block=block)
        with patch.object(self.p, '_uint', outage):
            result = self.p.wallet_summary(lab.OWNER, 99)
            self.assertEqual(4_000 * lab.USD, int(result['lp_usd_18']))
            self.assertIsNone(result['claimable_eth_wei'])
            self.assertEqual(seen, [(role, i) for i in sorted(self.ids) for role in ('rewards', 'royalties')])
            self.change('royalties', 'claimable(uint256,address)', (self.ids[-1], ZERO), 1)
            with self.assertRaisesRegex(ProjectionError, 'Inactive NFT'):
                self.p.wallet_summary(lab.OWNER, 99)

    def test_royalty_cutoff_keeps_lp_independent(self):
        self.make()
        now = int(self.case.rpc.header(99)['timestamp'], 16)
        def window(at):
            self.change('royalties', 'mintEnd()', (), at - 3600)
            self.change('royalties', 'royaltiesOpenAt()', (), at)
            self.change('royalties', 'royaltiesOpen()', (), int(now >= at))
        window(now)
        total = 2**80 + 2**81 + 4
        self.assertEqual(str(total + 12), self.p.wallet_summary(lab.OWNER, 99)['claimable_eth_wei'])
        window(now + 1)
        with self.assertRaisesRegex(ProjectionError, 'Locked royalty'):
            self.p.wallet_summary(lab.OWNER, 99)
        for i in self.ids:
            self.change('royalties', 'claimable(uint256,address)', (i, ZERO), 0)
        self.assertEqual(str(total), self.p.wallet_summary(lab.OWNER, 99)['claimable_eth_wei'])
        self.change('royalties', 'royaltiesOpen()', (), 1)
        with self.assertRaisesRegex(ProjectionError, 'confirmed timestamp'):
            self.p.wallet_summary(lab.OWNER, 99)

    def test_missing_opening_and_expiry_are_distinct(self):
        self.make()
        with patch.object(self.p.royalty_reporting, 'opening', side_effect=RpcError('missing')):
            view = self.p.wallet_summary(lab.OWNER, 99)
            self.assertIsNone(view['claimable_eth_wei'])
            self.assertEqual(str(4_000 * lab.USD), view['lp_usd_18'])
        with patch.object(self.p.royalty_reporting, 'opening', side_effect=WorkLimit('deadline')):
            with self.assertRaises(WorkLimit):
                self.p.wallet_summary(lab.OWNER, 99)

    def test_closing_may_retain_active_buckets_but_allocating_and_ready_may_not(self):
        self.make()
        self.change('access', 'lpExitStarted()', (), 1)
        self.change('principal_exit', 'exitPhase()', (), 1)
        self.assertEqual(str(4_000 * lab.USD), self.p.wallet_summary(lab.OWNER, 99)['lp_usd_18'])
        for phase in (2, 3):
            self.change('principal_exit', 'exitPhase()', (), phase)
            with self.assertRaisesRegex(ProjectionError, 'collective exit phase'):
                self.p.wallet_summary(lab.OWNER, 99)
        self.case.exit()
        result = self.p.wallet_summary(lab.OWNER, 99)
        self.assertEqual('0', result['lp_usd_18'])
        self.assertEqual(str(2**80 + 2**81 + 16), result['claimable_eth_wei'])
        self.change('access', 'lpExitStarted()', (), 0)
        self.change('principal_exit', 'exitPhase()', (), 0)
        with self.assertRaisesRegex(ProjectionError, 'collective exit phase'):
            self.p.wallet_summary(lab.OWNER, 99)

    def test_no_outbound_or_fifth_bucket_on_fresh_profile(self):
        self.make()
        i = self.ids[0]
        self.change('vault', 'nftStatus(uint256)', (i,), 2)
        self.case.put(self.case.c['nft'], 'currentLPValue(uint256)', (i,), (0, 0))
        for read in (lambda: self.p.wallet_summary(lab.OWNER, 99),
                     lambda: self.p.nft(i), lambda: self.p.collection(99)):
            with self.subTest(reader=read), self.assertRaisesRegex(ProjectionError, 'V12 custody'):
                read()
        with self.assertRaisesRegex(ProjectionError, 'Too many V12'):
            custody(self.p, 1, 5, 1, {}, cache=dict.fromkeys(range(1, 5)))

    def test_same_height_requires_identical_timestamp_and_hash_before_financial_calls(self):
        self.make()
        anchor = self.p._header(hex(99))
        for altered in (dict(anchor, hash=lab.block_hash(71)), dict(anchor, timestamp=anchor['timestamp']-1)):
            with patch.object(self.p, '_header', return_value=altered), self.assertRaises(ProjectionError):
                selected_header(self.p, anchor, 99)
        with patch.object(self.p, '_header', return_value=dict(anchor, number=self.p.start)), self.assertRaises(ProjectionError):
            selected_header(self.p, anchor, self.p.start)
        with self.assertRaisesRegex(ProjectionError, 'quantity'):
            self.p._decode_header('0x63', dict(self.case.rpc.header(99), timestamp=hex(1 << 63)))

    def test_transport_bound_applies_to_decimal_configuration_only_when_selected(self):
        f = fixture(self)
        config = dict(f.config, wallet_read_batch=1, wallet_summary_batch=1, wallet_rpc_batch=1,
                      wallet_proof_batch=1, wallet_royalty_batch=1, wallet_binding_batch=1,
                      wallet_transport_batch=1)
        for age in (1, '120'):
            self.assertEqual(int(age), Projection(dict(config, max_block_age_seconds=age), f.rpc).max_age)
        for age in (121, '86400'):
            with self.assertRaisesRegex(ValueError, '120 seconds'):
                Projection(dict(config, max_block_age_seconds=age), f.rpc)
        self.assertEqual(121, Projection(dict(config, wallet_transport_batch=0,
                                             max_block_age_seconds=121), f.rpc).max_age)


class RequestValidation(unittest.TestCase):
    def test_cursor_address_snapshot_and_token_errors_before_worker_dispatch(self):
        cls = handler(None)
        request = object.__new__(cls)
        request.server = SimpleNamespace(server_address=('127.0.0.1', 4060))
        request.headers = Message()
        request.headers['Host'] = '127.0.0.1:4060'
        request.begin_work = lambda: self.fail('unexpected worker dispatch')
        root = '/v1/wallets/'
        bad = {root+lab.OWNER+'/'+suffix:'invalid_cursor' for suffix in
               ('summary/99/1', 'earnings/99/1', 'nfts/99/1', 'view/99/0/1', 'aggregate/99/2048')}
        bad.update({root+ZERO+'/'+suffix:'invalid_wallet_address' for suffix in
                    ('summary/99/0', 'earnings/99/0', 'nfts/99/0', 'view/99/0/0', 'aggregate/99/4')})
        bad['/v1/nfts/1/at/0/'+lab.block_hash(10)] = 'invalid_snapshot'
        bad['/v1/nfts/'+str(1 << 256)+'/at/10/'+lab.block_hash(10)] = 'invalid_token_id'
        for path, error in bad.items():
            responses = []
            request._json = lambda status, obj: responses.append((status, obj))
            request.path = path
            request.do_GET()
            self.assertEqual(responses, [(400, {'error': error})], path)
