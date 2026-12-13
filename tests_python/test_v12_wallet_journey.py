"""V12 consumer composition at a single hash, after a transfer and LP exit."""
import unittest

from frontend_api.earnings_checkpoint_build import build
from frontend_api.service import Projection, ZERO
from tests_python.test_frontend_api import addr
from tests_python.test_v12_earnings_history import fixture, install_catalogue
from tests_python.test_wallet_summary_all import WrappedSummaryRPC
from tests_python.v12_wallet_fixture import ORDER_HASH


class FixedWalletJourney(unittest.TestCase):
    def test_summary_cards_and_replay_keep_returned_principal_out_of_earnings(self):
        # Real SQLite events and checkpoint. The getter and read-only constructor
        # transport is synthetic. No deployment, transaction or physical swap.
        f = fixture(self)
        f.config['wallet_summary_batch'] = 1
        install_catalogue(f)
        rpc = WrappedSummaryRPC(f.rpc, f.c)

        def projection():
            return Projection(f.config, rpc, clock=lambda: f.now)

        f.install(build(projection().earnings_history, 21))
        f.suffix()
        f.put(f.c['royalties'], 'mintEndRevision()', values=(1,))
        f.put(f.c['access'], 'lpExitStarted()', values=(1,))
        f.put(f.c['principal_exit'], 'exitPhase()', values=(3,))
        f.put(f.c['vault'], 'group(uint256)', (5,), (77, 0, 0, 0, 0, 1, 0, 5))
        # Mint order 199, 200, 0 shares. The first owner is paid, the second is waiting.
        f.put(f.c['principal_exit'], 'bucketSettlement(uint256)', (5,), (399, 19, 201, 399, 19, 201, 1))
        for asset in f.royalties:
            f.put(f.c['royalties'], 'effectiveEligibleCount(address)', (asset,), (2,))
        for i, identifier in enumerate(f.ids):
            for asset in f.royalties:
                f.put(f.c['royalties'], 'eligibleFor(uint256,address)', (identifier, asset), (int(i != 2),))
            f.put(f.c['royalties'], 'activationOrdinal(uint256)', (identifier,), ((1, 2, 0)[i],))
            f.put(f.c['vault'], 'nftStatus(uint256)', (identifier,), (3 if i == 2 else 5,))
            f.put(f.c['vault'], 'contributionUSD(uint256)', (identifier,), ((200, 100, 0)[i]*10**18,))
            f.put(f.c['nft'], 'currentLPValue(uint256)', (identifier,), (1, 0))
            pair = ((9, 100), (10, 101), (0, 0))[i]
            f.put(f.c['principal_exit'], 'principalOf(uint256)', (identifier,), (*pair, 1, int(i == 0)))
            f.put(f.c['principal_exit'], 'claimablePrincipal(uint256)', (identifier,), pair if i == 1 else (0, 0))

        p = projection()
        protocol = p.protocol()
        self.assertEqual(1, protocol['complete_wallet_summary_profile'])
        self.assertFalse(protocol['minting']['available_by_controls'])
        block_hash = protocol['provenance']['block_hash']
        self.assertEqual(99, protocol['provenance']['block_number'])
        for wallet, ids in ((addr(30), ()), (addr(31), (f.j, f.k)), (addr(32), (f.i,))):
            inventory = p.wallet_page(wallet, 99)
            page = p.wallet_view(wallet, 99)
            total = p.wallet_summary_all(wallet, 99)
            earnings = p.wallet_aggregate(wallet, 99)
            self.assertEqual(sorted(map(int, total['token_ids'])), sorted(ids))
            self.assertEqual(page['summary']['claimable_eth_wei'], total['summary']['claimable_eth_wei'])
            self.assertEqual('0', total['summary']['lp_usd_18'])
            for result in (inventory, page, total, earnings):
                self.assertEqual(block_hash, result['provenance']['block_hash'])
                self.assertEqual(ORDER_HASH, result['provenance']['artwork_order_hash'])
                self.assertEqual(inventory['inventory_sha256'], result['inventory_sha256'])
            native = 0
            for identifier in ids:
                card = p.nft_at(str(identifier), 99, block_hash)
                earned = p.earnings_at(str(identifier), 99, block_hash)
                self.assertEqual(wallet, card['owner'])
                self.assertEqual(wallet, earned['owner'])
                self.assertEqual(ORDER_HASH, earned['provenance']['artwork_order_hash'])
                for stream in ('lp', 'royalties'):
                    native += sum(int(x['raw']) for x in card['claimable'][stream] if x['asset'] == ZERO)
                self.assertEqual('dormant' if identifier == f.k else 'lp_exited', card['position']['evolution'])
                self.assertEqual(identifier == f.j, card['principal_return']['holder_claim_available_by_lifecycle'])
                self.assertEqual(identifier == f.i, card['principal_return']['paid'])
                self.assertEqual('10' if identifier == f.j else '0',
                                 card['principal_return']['assets'][0]['remaining_raw'])
                expected = {f.i:13, f.j:3, f.k:0}[identifier]
                self.assertEqual(expected, int(next(row['royalties_raw'] for row in earned['all_time']
                                                    if row['asset'] == ZERO)))
            self.assertEqual(str(native), total['summary']['claimable_eth_wei'])
