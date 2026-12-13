"""Unsigned V12 operator dry runs with a real source catalogue and synthetic RPC."""
import unittest

from frontend_api.service import Projection, ProjectionError
from tests_python import test_management_review as fixtures
from tests_python import test_v12_operator_records as operators
from tests_python.test_v12_preparation import identity, rekey
from tests_python.v12_wallet_fixture import bind_v12
from zzz_ops import management_review as M


class V12UnsignedManagement(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        fixtures.ManagementReviewTests.setUpClass()
        cls.addClassCleanup(operators.V12OperatorRecords.doClassCleanups)
        operators.V12OperatorRecords.setUpClass()
        cls.catalog=operators.V12OperatorRecords.catalog

    def setup(self, action):
        h=fixtures.ManagementReviewTests('runTest')
        self.addCleanup(h.doCleanups)
        h.setUp()
        if action in M.EXIT_ACTIONS:
            h.use_exit(action)
        elif action in ('B','C','D'):
            h=h.h.f
            h.request['action']=action
        else:
            h.request['action']=action
            if action=='resume':
                h.h.parked()
                h.request['parameters']=dict(bucket='7',destination_pool=h.h.q.pool,minimumLiquidity='7')
        c={k:v['address'] for k,v in {**h.config['contracts'],**h.policy['extra_contracts']}.items()}
        inner=h.rpc.inner
        bind_v12(h.config,c,inner.put,inner.codes)
        h.config['chain_id']=inner.chain=4663
        inner.put(c['vault'],'canonicalChainId()',values=(4663,))
        inner.put(c['vault_canonical'],'originChain()',values=(4663,))
        for role in ('oracle','contribution_pricing'):
            inner.put(c[role],'EXECUTION_PRICE_VERSION()',values=(1,))
        inner.put(c['oracle'],'executionActive()',values=(0,))
        inner.put(c['oracle'],'executionSourceRevision()',values=(1,))
        if action in ('allocate_principal','distribute_principal'):
            ids=[identity(c['vault'],n,4663) for n in (1,2,3)]
            for old,new in zip(h.x.ids,ids,strict=True):
                rekey(inner.responses,old,new)
            if action=='distribute_principal':
                h.request['parameters']['nft_ids']=[str(i) for i in ids[:2]]
        h.catalog=self.catalog
        h.policy.update(projection_sha256=Projection(h.config,h.rpc,clock=lambda:4000).identity,
            reference_sha256=self.catalog.reference_sha256,source_snapshot_sha256=self.catalog.source_snapshot_sha256)
        return h

    def test_fixed_source_offline_review_remains_unsigned(self):
        for action in ('B','C','D','park','close_residual','resume',*M.EXIT_ACTIONS):
            with self.subTest(action=action):
                h=self.setup(action)
                result=h.prepare()
                self.assertFalse(result['ready_for_submission'])
                self.assertFalse(result['production_approved'])
                self.assertTrue(self.catalog.check(result['review'])['artifact_matches'])
                self.assertEqual(hex(4663),result['transaction']['chainId'])
                self.assertNotIn('nonce',result['transaction'])
                self.assertEqual(4,len(h.rpc.simulations))
                self.assertEqual(2,len(h.rpc.estimates))
                self.assertFalse(any('send' in method.lower() or 'sign' in method.lower()
                                     for method,_ in h.rpc.calls))

    def test_mixed_catalogue_rejected_before_simulation(self):
        for action in ('B','park'):
            with self.subTest(action=action):
                h=self.setup(action)
                h.catalog=fixtures.O.Catalog()
                h.policy.update(reference_sha256=h.catalog.reference_sha256,
                                source_snapshot_sha256=h.catalog.source_snapshot_sha256)
                with self.assertRaisesRegex(ValueError,'catalogue and deployment profile differ'):
                    h.prepare()
                self.assertEqual([],h.rpc.simulations)

    def test_wrong_origin_rejected_before_principal_return(self):
        for action in ('allocate_principal','distribute_principal'):
            with self.subTest(action=action):
                h=self.setup(action)
                vault=h.config['contracts']['vault']['address']
                correct=identity(vault,1,4663)
                wrong=identity(vault,1,1)
                rekey(h.rpc.inner.responses,correct,wrong)
                if action=='distribute_principal':
                    h.request['parameters']['nft_ids'][0]=str(wrong)
                with self.assertRaisesRegex(ProjectionError,'mint identity'):
                    h.prepare()
                self.assertEqual([],h.rpc.simulations)
