"""V12 wallet, portfolio and per-NFT return, through real local SQLite history.

Contract getters, blocks and events are controlled byte-level fixtures. No
wallet, server, public RPC, live database or deployment is used.
"""
import json
from pathlib import Path
import tempfile
import unittest

from frontend_api.history import HistoryError
from frontend_api.service import Projection, ProjectionError, ZERO
from indexer.monitor import Indexer
from tests_python.test_earnings import native_put
from tests_python.test_earnings_checkpoints import MarketRPC, block_hash
from tests_python.test_exact_lp_profile7 import Fresh7API
from tests_python.test_frontend_api import addr, words
from tests_python.v12_wallet_fixture import ORDER_HASH, artwork, bind_v12, put_artwork
from zzz_ops.abi import calldata, keccak256

OWNER, PREVIOUS = addr(30), addr(31)
ZZZ, USD_TOKEN = addr(20), addr(21)
USD = 10**18
SHARES = 10**36
CLAIM = 'Claimed(uint256,address,address,uint256)'
TRANSFER = 'Transfer(address,address,uint256)'


class Reads(MarketRPC):
    """Only creation proof can use older state. No latest-tag monetary reads."""

    def __init__(self, inner, nft):
        super().__init__(inner, nft)
        self.fail_final = False
        self.reads = []

    def call(self, method, params=None):
        if method not in ('eth_chainId', 'eth_blockNumber', 'eth_getBlockByNumber', 'eth_getCode', 'eth_call'):
            raise AssertionError('Unexpected method ' + method)
        if method in ('eth_call', 'eth_getCode'):
            allowed = [self.hash(99)]
            if method == 'eth_getCode' and params[0] == self.nft:
                allowed.extend((self.hash(9), self.hash(10)))
            if params[1] not in [dict(blockHash=digest, requireCanonical=True) for digest in allowed]:
                raise AssertionError('Mixed or unpinned state')
            if method == 'eth_call':
                self.reads.append((params[0]['to'], params[0]['data']))
        if self.fail_final and method == 'eth_getBlockByNumber' and int(params[0], 16) == 99 and self.reads:
            return {**self.header(99), 'hash': block_hash(1000)}
        return super().call(method, params)


class V12WalletTests(unittest.TestCase):
    def fixture(self, *, ordinals=(1, 2, 3), predecessor_vault=None):
        base = Fresh7API(self)
        self.inner, self.q, self.c, config = base.rpc, base.q, base.c, base.config
        c = self.c
        bind_v12(config, c, self.put, self.inner.codes)
        self.rpc = Reads(self.inner, c['nft'])
        if predecessor_vault:
            self.put(c['vault_canonical'], 'originVault()', (), (predecessor_vault,))
            self.put(c['handoff'], 'incomingSource()', (), (addr(202),))
            self.put(c['handoff'], 'phase()', (), (5,))
        vault = predecessor_vault or c['vault']
        self.ids = tuple(int.from_bytes(keccak256(bytes.fromhex(words(31337, vault, n)[2:])), 'big')
                         for n in ordinals)
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        history = dict(database=str(Path(tmp.name) / 'new.sqlite'), start_block=10, start_parent_hash=block_hash(9),
                       contracts=sorted(c[r] for r in ('nft', 'rewards', 'royalties')))
        config['history'] = dict(history, max_events=100)
        index = Indexer(dict(history, chain_id=31337, rpc_urls=['http://127.0.0.1:1']), self.rpc)
        self.addCleanup(index.db.close)
        with index.db:
            for n in range(10, 100):
                header = self.rpc.header(n)
                index.db.execute('INSERT INTO blocks VALUES(?,?,?,?,?)',
                                 (31337, n, header['hash'], header['parentHash'], int(header['timestamp'], 16)))
            index.db.execute('UPDATE cursors SET next_block=100')
            for n, token_id in enumerate(self.ids, 1):
                self.log(index, 10 + n, 'nft', TRANSFER, [ZERO, PREVIOUS if n == 1 else OWNER, token_id])
            self.log(index, 21, 'rewards', CLAIM, [self.ids[0], ZERO, PREVIOUS], 31)
            self.log(index, 22, 'royalties', CLAIM, [self.ids[0], USD_TOKEN, PREVIOUS], 17)
            self.log(index, 23, 'nft', TRANSFER, [PREVIOUS, OWNER, self.ids[0]])
        self.put(c['nft'], 'mintedCount()', (), (3,))
        self.put(c['nft'], 'balanceOf(address)', (OWNER,), (3,))
        self.put(c['nft'], 'balanceOf(address)', (PREVIOUS,), (0,))
        self.put(c['royalties'], 'activationCount()', (), (2,))
        self.put(c['royalties'], 'totalWeight()', (), (3,))
        self.put(c['royalties'], 'mintEnd()', (), (1016800,))
        self.put(c['royalties'], 'mintEndRevision()', (), (1,))
        self.put(c['royalties'], 'royaltiesOpenAt()', (), (1020400,))
        for asset in (ZERO, USD_TOKEN):
            self.put(c['royalties'], 'effectiveEligibleCount(address)', (asset,), (2,))
            self.put(c['royalties'], 'eligibleWeight(address)', (asset,), (3,))
        for n, token_id in enumerate(self.ids, 1):
            put_artwork(c, self.put, ordinals[n - 1], token_id)
            self.put(c['nft'], 'ownerOf(uint256)', (token_id,), (OWNER,))
            self.put(c['nft'], 'currentLPValue(uint256)', (token_id,),
                     (1, (1000, 3000, 0)[n - 1] * USD))
            for role, name, amounts in (
                    ('vault', 'nftStatus', (1, 1, 3)), ('vault', 'nftBucket', (7, 7, 0)),
                    ('vault', 'sharesOf', (5 * SHARES, 15 * SHARES, 0)),
                    ('vault', 'contributionUSD', (100 * USD, 300 * USD, 0)),
                    ('royalties', 'weightOf', (2, 1, 0)), ('royalties', 'activationOrdinal', (1, 2, 0)),
                    ('royalties', 'ticketStart', (1, 3, 0))):
                self.put(c[role], name + '(uint256)', (token_id,), (amounts[n - 1],))
            for role, asset, amounts in (
                    ('rewards', ZERO, (2**80 + 1, 2**81 + 3, 0)), ('rewards', ZZZ, (11, 33, 0)),
                    ('royalties', ZERO, (8, 4, 0)), ('royalties', USD_TOKEN, (27, 22, 0))):
                self.put(c[role], 'claimable(uint256,address)', (token_id, asset), (amounts[n - 1],))
                if role == 'royalties':
                    self.put(c[role], 'eligibleFor(uint256,address)', (token_id, asset), (int(n != 3),))
            self.put(c['principal_exit'], 'principalOf(uint256)', (token_id,), (0, 0, 0, 0))
        self.q.secondary, self.q.secondary_count, self.q.summed = 124, 1, (130, 240)
        self.p = Projection(config, self.rpc, clock=lambda: 1118801)

    def put(self, target, signature, args, values):
        native_put(self.inner, target, signature, args, values)

    def log(self, index, block, role, signature, indexed, *data):
        raw = dict(address=self.c[role], blockNumber=hex(block), blockHash=self.rpc.hash(block),
                   transactionHash=block_hash(1000 + block), logIndex='0x0', removed=False,
                   topics=['0x' + keccak256(signature.encode()).hex(), *[words(v) for v in indexed]],
                   data=words(*data))
        index.db.execute('INSERT INTO logs VALUES(?,?,?,?,?,?,?,?,?)',
                         (31337, block, raw['blockHash'], raw['transactionHash'], 0,
                          raw['address'], None, None, json.dumps(raw)))

    def exit(self):
        self.put(self.c['access'], 'lpExitStarted()', (), (1,))
        self.put(self.c['principal_exit'], 'exitPhase()', (), (3,))
        self.q.position[1] = self.q.position[2] = self.q.position[3] = 0
        self.q.position[7] = 5
        self.q.secondary = self.q.secondary_count = 0
        for token_id in self.ids[:2]:
            self.put(self.c['vault'], 'nftStatus(uint256)', (token_id,), (5,))
            self.put(self.c['nft'], 'currentLPValue(uint256)', (token_id,), (1, 0))
        self.put(self.c['principal_exit'], 'bucketSettlement(uint256)', (7,),
                 (20 * SHARES, 11, 101, 20 * SHARES, 11, 101, 1))
        self.pay(self.ids[0], 2, 25, paid=True)
        self.pay(self.ids[1], 9, 76)
        self.pay(self.ids[2], 0, 0)

    def pay(self, token_id, eth, zzz, paid=False):
        self.put(self.c['principal_exit'], 'principalOf(uint256)', (token_id,), (eth, zzz, 1, int(paid)))
        self.put(self.c['principal_exit'], 'claimablePrincipal(uint256)', (token_id,),
                 (0, 0) if paid else (eth, zzz))

    def test_owner_after_transfer_two_legs_and_original_currencies(self):
        self.fixture()
        protocol = self.p.protocol()
        self.assertEqual('opensea', protocol['minting']['channel'])
        self.assertIsNone(protocol['minting']['available'])
        self.assertFalse(protocol['minting']['direct_transaction_preparation_supported'])
        self.assertEqual([], self.p.wallet(PREVIOUS)['token_ids'])
        wallet = self.p.wallet(OWNER)
        page = self.p.wallet_page(OWNER, 99)
        summary = self.p.wallet_summary(OWNER, 99)
        collection = self.p.collection(99)
        card = self.p.nft(self.ids[0])
        for result in (wallet, page, summary, collection, card, protocol):
            self.assertEqual(self.rpc.hash(99), result['provenance']['block_hash'])
            self.assertEqual(self.p.identity, result['provenance']['configuration_sha256'])
            self.assertEqual(ORDER_HASH, result['provenance']['artwork_order_hash'])
            self.assertEqual(12, result['provenance']['canonical_schema'])
        for result in (wallet, page, summary):
            self.assertEqual(list(map(str, sorted(self.ids))), result['token_ids'])
        self.assertEqual(2, collection['chunk_activated'])
        self.assertEqual(str(4000 * USD), summary['lp_usd_18'])
        self.assertEqual(collection['chunk_lp_usd_18'], summary['lp_usd_18'])
        self.assertEqual(str(2**80 + 2**81 + 16), summary['claimable_eth_wei'])
        by_id = {int(r['token_id']): r for r in collection['positions']}
        self.assertEqual(['activated', 'enhanced', 'dormant'],
                         [by_id[i]['position']['evolution'] for i in self.ids])
        self.assertEqual(card['traits'], by_id[self.ids[0]]['traits'])
        self.assertEqual(OWNER, card['owner'])
        self.assertEqual({'rarity': 'Rare', 'palette': 1, 'pattern': 0}, card['traits'])
        self.assertEqual(2, card['position']['royalty_weight'])
        custody = card['position']['local_custody']
        self.assertEqual(('123', '124'), (custody['lp_token_id'], custody['portfolio']['secondary_lp_token_id']))
        self.assertEqual(str(5 * SHARES), custody['share_numerator_raw'])
        self.assertEqual(str(20 * SHARES), custody['share_denominator_raw'])
        for ledger, expected in (('lp', {ZERO: 2**80 + 1, ZZZ: 11}), ('royalties', {ZERO: 8, USD_TOKEN: 27})):
            self.assertEqual(expected, {r['asset']: int(r['raw']) for r in card['claimable'][ledger]})
        self.assertTrue(all(not r['conversion_required'] for r in card['claimable']['royalties']))
        self.assertEqual(3600, card['royalty_reporting']['opening']['activation_window_seconds'])
        claimed = {r['asset']: r for r in card['previously_claimed']['assets']}
        self.assertEqual('31', claimed[ZERO]['lp_raw'])
        self.assertEqual('17', claimed[USD_TOKEN]['royalties_raw'])

    def test_principal_distribution_and_reward_rights_are_independent(self):
        self.fixture()
        self.exit()
        rows = {int(r['token_id']): r for r in self.p.collection(99)['positions']}
        self.assertEqual(1, self.rpc.reads.count((self.c['principal_exit'], calldata('bucketSettlement(uint256)', 7))))
        for i, amounts in enumerate((['0', '0'], ['9', '76'], ['0', '0'])):
            token_id = self.ids[i]
            row, card = rows[token_id], self.p.nft(token_id)
            result = card['principal_return']
            self.assertEqual(row['principal_return'], result)
            self.assertEqual(OWNER, result['beneficiary'])
            self.assertEqual(i == 0, result['paid'])
            self.assertEqual(i == 1, result['holder_claim_available_by_lifecycle'])
            self.assertEqual(amounts, [a['claimable_raw'] for a in result['assets']])
            self.assertEqual('dormant' if i == 2 else 'lp_exited', card['position']['evolution'])
            self.assertEqual('0', card['position']['current_lp_value']['raw'])
            self.assertEqual((2, 1, 0)[i], card['position']['royalty_weight'])
            self.assertEqual(str((8, 4, 0)[i]), card['claimable']['royalties'][0]['raw'])
        balances = self.p.wallet_summary(OWNER, 99)
        self.assertEqual('0', balances['lp_usd_18'])
        self.assertEqual(str(2**80 + 2**81 + 16), balances['claimable_eth_wei'])
        self.pay(self.ids[0], 3, 25, paid=True)
        self.pay(self.ids[1], 8, 76)
        with self.assertRaises(ProjectionError):
            self.p.collection(99)

    def test_mismatched_traits_even_when_ordinal_and_token_getters_agree(self):
        self.fixture()
        token_id = self.ids[0]
        self.put(self.c['nft'], 'colorOf(uint256)', (token_id,), (2,))
        self.put(self.c['nft'], 'artworkAtOrdinal(uint256)', (1,), (*artwork(1)[:3], 2))
        for read in (lambda: self.p.nft(token_id), lambda: self.p.collection(99)):
            with self.subTest(read=read), self.assertRaises(ProjectionError):
                read()

    def test_weight_mismatch_on_detail_collection_and_summary(self):
        self.fixture()
        self.put(self.c['royalties'], 'weightOf(uint256)', (self.ids[0],), (1,))
        for read in (lambda: self.p.nft(self.ids[0]), lambda: self.p.collection(99),
                     lambda: self.p.wallet_summary(OWNER, 99)):
            with self.subTest(read=read), self.assertRaises(ProjectionError):
                read()

    def test_assignment_beyond_minted_supply_cannot_survive_consistent_getters(self):
        # #1000 and #2 are both Commun. The entire fabricated assignment
        # and both mapping directions can agree while only three NFTs exist.
        self.fixture(ordinals=(1, 1000, 3))
        for read in (lambda: self.p.nft(self.ids[1]), lambda: self.p.collection(99),
                     lambda: self.p.wallet_summary(OWNER, 99)):
            with self.subTest(read=read), self.assertRaises((ProjectionError, HistoryError)):
                read()

    def test_swapped_identifiers_with_matching_weights_traits_and_owners(self):
        self.fixture()
        # Both ordinals have the same owner and Commun rarity. Keep the
        # swapped ordinal and token trait views consistent in both directions.
        put_artwork(self.c, self.put, 3, self.ids[1])
        put_artwork(self.c, self.put, 2, self.ids[2])
        for read in (lambda: self.p.nft(self.ids[1]), lambda: self.p.collection(99),
                     lambda: self.p.wallet_summary(OWNER, 99)):
            with self.subTest(read=read), self.assertRaises((ProjectionError, HistoryError)):
                read()

    def test_replacement_uses_original_vault_without_guessing_lifetime_claims(self):
        self.fixture(predecessor_vault=addr(201))
        card = self.p.nft(self.ids[0])
        self.assertEqual('active_replacement', card['lifecycle']['handoff_phase'])
        self.assertEqual(addr(201), card['lifecycle']['origin']['vault'])
        self.assertEqual('Rare', card['traits']['rarity'])
        self.assertEqual(OWNER, card['owner'])
        self.assertFalse(card['previously_claimed']['available'])
        self.assertIsNone(card['previously_claimed']['assets'])
        self.assertEqual(str(2**80 + 1), card['claimable']['lp'][0]['raw'])
        self.put(self.c['vault_canonical'], 'originVault()', (), (self.c['vault'],))
        with self.assertRaisesRegex(ProjectionError, 'mint identity'):
            self.p.nft(self.ids[0])

    def test_unavailable_price_and_one_unreadable_token_do_not_erase_funded_eth(self):
        self.fixture()
        self.put(self.c['nft'], 'currentLPValue(uint256)', (self.ids[1],), (0, 0))
        self.inner.codes[USD_TOKEN] = '0x'
        card = self.p.nft(self.ids[1])
        summary = self.p.wallet_summary(OWNER, 99)
        self.assertIsNone(summary['lp_usd_18'])
        self.assertEqual(str(2**80 + 2**81 + 16), summary['claimable_eth_wei'])
        self.assertIsNone(card['position']['current_lp_value']['raw'])
        self.assertFalse(card['royalty_reporting']['balances_complete'])
        self.assertEqual('4', card['claimable']['royalties'][0]['raw'])
        self.assertIsNone(card['claimable']['royalties'][1]['raw'])
        self.assertEqual('asset_verification_unavailable', card['claimable']['royalties'][1]['reason'])

    def test_broken_second_lp_ownership_invalidates_active_position(self):
        self.fixture()
        self.q.fail_leg_owner = True
        for read in (lambda: self.p.nft(self.ids[0]), lambda: self.p.collection(99),
                     lambda: self.p.wallet_summary(OWNER, 99)):
            with self.subTest(read=read), self.assertRaises(ProjectionError):
                read()

    def test_owner_disagreement_blocks_historical_and_current_reconciliation(self):
        self.fixture()
        self.put(self.c['nft'], 'ownerOf(uint256)', (self.ids[0],), (PREVIOUS,))
        for read in (lambda: self.p.wallet(OWNER), lambda: self.p.nft(self.ids[0]),
                     lambda: self.p.collection(99), lambda: self.p.wallet_summary(OWNER, 99)):
            with self.subTest(read=read), self.assertRaises(HistoryError):
                read()

    def test_reorg_at_final_read_refuses_completed_rows(self):
        self.fixture()
        self.rpc.fail_final = True
        for read in (lambda: self.p.wallet_page(OWNER, 99), lambda: self.p.nft(self.ids[0]),
                     lambda: self.p.collection(99), lambda: self.p.wallet_summary(OWNER, 99)):
            self.rpc.reads.clear()
            with self.subTest(read=read), self.assertRaisesRegex(ProjectionError, 'Canonical chain changed'):
                read()
            self.assertIn((self.c['nft'], calldata('ownerOf(uint256)', self.ids[0])), self.rpc.reads)
