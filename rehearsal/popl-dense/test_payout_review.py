"""Offline guarded V12 payout planner against synthetic two-anchor RPC responses.

Run with python -I -B rehearsal/popl-dense/test_payout_review.py CAPSULE.
Requires a reviewed, assembled release. No network, signature, chain or journal.
"""
from pathlib import Path
import runpy
import sys
import unittest
from unittest.mock import patch


@unittest.skipUnless(__name__ == '__main__', 'Run standalone with -I -B and the reviewed capsule path')
class PayoutReview(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = operator_review.FixedArtworkCatalog(capsule, guarded_only=True)
        for fixture in (manual.ManualLPReviewTests, exit_fixture.ManagementExitTests):
            # Supply only the assembled catalogue to the synthetic state builders.
            binding = patch.object(fixture, 'catalog', cls.catalog, create=True)
            binding.start()
            cls.addClassCleanup(binding.stop)
        cls.addClassCleanup(sources, capsule)

    def setUp(self):
        # Both payable ordinals belong to the same address, with unequal rights.
        self.h = fixture.V12UnsignedManagement.setup(self, 'distribute_principal')
        self.rpc = self.h.rpc
        self.ids = self.h.request['parameters']['nft_ids']
        self.rpc.gas = 100000  # 125k padded, below payoutGas (180k) + 60k.
        self.cap = int(self.h.policy['fee_policy']['max_gas_limit'])
        self.assertEqual(self.cap, 1000000)
        self.attempts = []
        self.rejected = None
        self.partial_tip = self.drop_cap = self.transfer = False
        self.addCleanup(self.unsigned)
        delegate = self.rpc.call

        def model(method, params):
            if method == 'eth_getBlockByNumber':
                header = delegate(method, params)
                if self.drop_cap and header['hash'] == self.rpc.latest_hash:
                    return dict(header, gasLimit=hex(self.cap-1))
                return header
            if (method == 'eth_call' and params[0]['data'].startswith(decoder['SELECTOR'])):
                tx, block = params
                self.assertIs(block['requireCanonical'], True)
                tip = block['blockHash'] == self.rpc.latest_hash
                self.assertIn(block['blockHash'], (self.rpc.inner.hash, self.rpc.latest_hash))
                ids = tuple(map(str, decoder['decode_selection'](tx['data'])))
                gas = int(tx['gas'],16)
                self.attempts.append((ids, tip, gas))
                paid = sum(n != self.rejected for n in ids)
                if self.partial_tip and tip:
                    paid -= 1
                self.rpc.output = words(paid if gas >= 240000 else 0)
            if (self.transfer and method == 'eth_call' and
                    params[-1].get('blockHash') == self.rpc.latest_hash and
                    params[0]['to'] == self.h.x.c['nft'] and
                    params[0]['data'] == calldata('ownerOf(uint256)', int(self.ids[0]))):
                return words(addr(88))
            return delegate(method, params)

        self.rpc.call = model

    def unsigned(self):
        self.assertFalse(any('send' in method.lower() or 'sign' in method.lower()
                             for method, _ in self.rpc.calls))

    def plan(self):
        return planner['plan'](self.h.config, self.h.policy, self.h.request, self.catalog,
                               rpc=self.rpc, clock=lambda: self.h.now)

    def test_partial_probe_isolates_first_failure_and_reviews_only_the_second(self):
        self.rejected = self.ids[0]
        report = self.plan()
        self.assertEqual(report['count_probes'], [dict(size=2,paid=1), dict(size=1,paid=0), dict(size=1,paid=1)])
        self.assertEqual(report['isolated_no_progress'], self.ids[:1])
        self.assertEqual(report['later_groups_for_fresh_review'], [])
        review = report['next_unsigned_review']
        self.assertFalse(report['ready_for_submission'] or review['ready_for_submission'])
        self.assertEqual(review['arguments']['ids'], self.ids[1:])
        self.assertEqual(self.attempts[3:], [(tuple(self.ids[1:]), tip, self.cap)
                                            for tip in (False,False,True,True)])
        self.assertEqual(len(self.rpc.estimates), 2)
        for stage in ('initial','final'):
            sim = review['simulation'][stage]
            self.assertEqual(sim['minimum_25_percent_padded_gas'], '125000')
            self.assertEqual(sim['transaction_gas'], str(self.cap))
            self.assertEqual(sim['maximum_network_fee_wei'], str(self.cap * self.rpc.price))
            self.assertEqual(sim['result']['paid_count'], 1)
            self.assertFalse(sim['result']['partial'] or sim['result']['per_nft_success_proven'])
        self.assertEqual(int(review['transaction']['gas'],16), self.cap)
        row, = review['final_snapshot']['controls']['payout']['selected_entries']
        self.assertEqual((row['principal']['eth_amount'], row['principal']['zzz_amount']), ('750','1500'))

    def test_positive_partial_final_count_refuses_the_whole_draft(self):
        self.partial_tip = True
        with self.assertRaises(ManagementBlocked) as caught:
            self.plan()
        self.assertEqual(caught.exception.code, 'payout_changed_reconcile_again')
        self.assertEqual(len(self.rpc.estimates), 2)
        self.assertEqual(self.attempts[-2:], [(tuple(self.ids), True, self.cap)]*2)

    def test_owner_changed_after_split_requires_reconciliation(self):
        self.rejected = self.ids[1]
        self.transfer = True
        with self.assertRaises(ManagementBlocked) as caught:
            self.plan()
        self.assertEqual(caught.exception.code, 'custody_or_controls_changed')
        self.assertEqual(caught.exception.management_stage, 'final_snapshot')
        self.assertEqual(len(self.rpc.estimates), 1)
        self.assertFalse(any(tip for _,tip,_ in self.attempts))

    def test_smaller_tip_limit_cannot_replace_the_frozen_budget(self):
        self.drop_cap = True
        with self.assertRaises(ManagementBlocked) as caught:
            self.plan()
        self.assertEqual(caught.exception.code, 'frozen_gas_insufficient')
        self.assertEqual(caught.exception.management_stage, 'final_simulation')
        self.assertEqual(self.attempts[-1], (tuple(self.ids), True, self.cap-1))
        self.assertEqual(len(self.rpc.estimates), 2)


if __name__ == '__main__':
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'popl-integration'))
    from bundle import admit, sources
    capsule = Path(sys.argv.pop(1)).resolve(strict=True)
    admit(capsule)
    # Pin packages before the fixture exporters add their checkout to sys.path.
    import frontend_api, keeper, indexer, zzz_ops
    from tests_python import test_v12_management as fixture
    from tests_python import test_manual_lp_review as manual, test_management_exit as exit_fixture
    from tests_python.test_frontend_api import addr, words
    from zzz_ops import operator_review
    from zzz_ops.abi import calldata
    from zzz_ops.management_base import ManagementBlocked
    planner = runpy.run_path(str(capsule/'scripts/plan-principal.py'))
    decoder = runpy.run_path(str(capsule/'scripts/reconcile-principal.py'))
    sources(capsule)
    unittest.main()
