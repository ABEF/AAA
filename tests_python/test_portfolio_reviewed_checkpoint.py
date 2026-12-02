"""NEW affected ownership-summary checks; imported fixtures never run old tests.

SQLite/Checkpoint checks retain their injected fresh7 RPC scope. The 16-ID
composition tests isolate unchanged bucket geometry; all selected monetary and
identity getters still use actual static-reader encoding and normal decoders.
Neither fixture is normal F6/provider/performance qualification.
"""
import copy
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from frontend_api import portfolio
from frontend_api.history import HistoryError, ZERO
from frontend_api.service import Projection, ProjectionError
from frontend_api.earnings_checkpoint_build import build
from tests_python import test_earnings_checkpoint_v2 as checkpoint_fixtures
from tests_python.test_wallet_aggregate_v2 import AggregateComposition, WrappedConstructorRPC, ALICE, ZZZ, address, query
from zzz_ops.errors import WorkLimit
from zzz_ops.work_budget import Budget, BudgetedRPC, request_scope


class PortfolioReviewedCheckpointTests(unittest.TestCase):
    def actual(self):
        fixture=checkpoint_fixtures.Checkpoint2APITests('runTest');fixture.setUp()
        self.addCleanup(fixture.doCleanups);fixture.config['wallet_read_batch']=1
        p,_=self.projection(fixture)
        fixture.install(build(p.earnings_history,21));return fixture

    def projection(self,fixture,config=None):
        transport=WrappedConstructorRPC(fixture.rpc,fixture.c)
        return Projection(fixture.config if config is None else config,transport,clock=lambda:fixture.now),transport

    def summary(self,p,owner):
        # This history fixture has a placeholder pool ID. Bucket geometry is
        # unchanged code and separately qualified; retain canonical per-NFT
        # custody plus every actual owner/status/share/LP/claimable getter here.
        with patch('frontend_api.portfolio_v7.read_bucket'),request_scope():
            return portfolio.read(p,owner,99,0,include_history=True)

    def test_new_real_seeded_summary_matches_raw_before_and_after_transfer_growth_and_claim(self):
        f=self.actual()
        for suffix,owner in((False,address(30)),(True,address(32))):
            if suffix:f.suffix()
            seeded,transport=self.projection(f)
            raw_config=copy.deepcopy(f.config);raw_config['earnings_history'].pop('checkpoint')
            raw,_=self.projection(f,raw_config)
            with patch.object(seeded.earnings_history.checkpoint,'seed',wraps=seeded.earnings_history.checkpoint.seed)as seeds:
                result=self.summary(seeded,owner)
            original=self.summary(raw,owner)
            for key in('token_ids','count','offset','next_offset','inventory_sha256','lp_usd_18','claimable_eth_wei','lifecycle','scope'):
                self.assertEqual(original[key],result[key],key)
            for key in('block_number','block_hash','block_timestamp','observed_head','confirmations','finality'):
                self.assertEqual(original['provenance'][key],result['provenance'][key],key)
            for key in('from_block','start_block_hash','start_parent_hash','through_block','block_hash','minted_count'):
                self.assertEqual(original['history'][key],result['history'][key],key)
            self.assertTrue(seeds.call_args_list)
            self.assertTrue(all(call.kwargs=={'history_only':True}for call in seeds.call_args_list))
            self.assertTrue(transport.batch_sizes)
            self.assertEqual([str(f.i)],result['token_ids'])
            for block in (9,10):
                self.assertIn(('eth_getCode',[f.c['nft'],{'blockHash':f.rpc.hash(block),'requireCanonical':True}]),transport.calls)

    def test_new_reviewed_seed_cannot_bypass_before_or_at_creation_proof(self):
        f=self.actual()
        for number in(9,10):
            p,_=self.projection(f);original=f.rpc.call
            def changed(method,params=None):
                if method=='eth_getCode'and params==[f.c['nft'],{'blockHash':f.rpc.hash(number),'requireCanonical':True}]:
                    return '0x6000'
                return original(method,params)
            with self.subTest(block=number),patch.object(f.rpc,'call',side_effect=changed),self.assertRaises((HistoryError,ProjectionError)):
                self.summary(p,address(30))

    def test_new_checkpoint_failure_or_seed_failure_never_falls_back_to_raw_history(self):
        f=self.actual();p,_=self.projection(f)
        with (patch.object(p.earnings_history.checkpoint,'seed',side_effect=HistoryError('controlled failed seed')),
              patch.object(p,'_history_snapshot',side_effect=AssertionError('raw fallback'))as raw):
            with self.assertRaises(HistoryError):self.summary(p,address(30))
            raw.assert_not_called()
        path=f.config['earnings_history']['checkpoint']['path']
        with open(path,'ab')as handle:handle.write(b' ')
        with self.assertRaises(HistoryError):self.projection(f)

    def test_new_initial_and_final_checkpoint_reorg_and_final_expiry_refuse(self):
        f=self.actual();p,_=self.projection(f);f.rpc.reorg=21
        with self.assertRaises(HistoryError):self.summary(p,address(30))
        f.rpc.reorg=None;p,_=self.projection(f)
        original=p.earnings_history.finish_checkpoint
        def reorg():
            f.rpc.reorg=21;original()
        with patch.object(p.earnings_history,'finish_checkpoint',side_effect=reorg):
            with self.assertRaises(HistoryError):self.summary(p,address(30))
        f.rpc.reorg=None;p,_=self.projection(f)
        original=p.earnings_history.finish_checkpoint
        def expire():
            original();f.now+=121
        with patch.object(p.earnings_history,'finish_checkpoint',side_effect=expire):
            with self.assertRaises((WorkLimit,ProjectionError)):self.summary(p,address(30))

    def composed(self):
        f=AggregateComposition(17,royalty_count=65);p=f.p;p.history=True;p.dormant_status=3;p.parked_status=4
        for identifier in f.events.ids:
            active=identifier in f.events.weights
            f.transport.put('vault','nftStatus(uint256)',(identifier,),(1 if active else 3,))
            f.transport.put('nft','currentLPValue(uint256)',(identifier,),(1,100 if active else 0))
        p._history_snapshot=lambda *_args,**_kwargs:copy.deepcopy(f.history)
        p.earnings_history.checkpoint=object()
        p.earnings_history.finish_checkpoint=lambda:None
        return f

    def composed_read(self,f):
        budget=Budget();old=f.p.rpc
        with patch('frontend_api.portfolio.read_custody')as custody,patch('frontend_api.portfolio_v7.read_bucket')as bucket,request_scope(budget):
            result=portfolio.read(f.p,ALICE,99,0)
        self.assertIs(f.p.rpc,old)
        return result,budget,custody,bucket

    def test_new_full16_prefetches_existing_helper_and_consumes_live_selected_money(self):
        f=self.composed();result,budget,custody,bucket=self.composed_read(f)
        selected=sorted(f.events.ids)[:16]
        expected_lp=sum(100 for identifier in selected if identifier in f.events.weights)
        expected_eth=sum((36+f.events.expected((identifier,),ZERO,'royalties'))for identifier in selected if identifier in f.events.weights)
        self.assertEqual(str(expected_lp),result['lp_usd_18']);self.assertEqual(str(expected_eth),result['claimable_eth_wei'])
        self.assertEqual(list(map(str,selected)),result['token_ids'])
        self.assertEqual(16,sum(f.transport.batch_sizes));self.assertTrue(all(size<=3 for size in f.transport.batch_sizes))
        self.assertEqual(16,custody.call_count);bucket.assert_called_once()
        self.assertGreater(budget.calls,0);self.assertGreater(budget.posts,0)

    def test_new_unused_prefetched_getter_reverts_remain_isolated_without_scalar_retry(self):
        for role,signature,args in(('rewards','claimableComponents(uint256,address)',(ZZZ,)),
                                   ('rewards','claimable(uint256,address)',(ZZZ,)),
                                   ('rewards','rewardBucket(uint256)',()),('nft','mintOrdinalOf(uint256)',())):
            f=self.composed();identifier=min(f.events.ids);data=query(signature,identifier,*args)
            f.transport.failures.add((f.transport.roles[role],data))
            with self.subTest(signature=signature,args=args),patch.object(f.transport,'scalar',wraps=f.transport.scalar)as scalar:
                result,*_=self.composed_read(f)
                self.assertIsNotNone(result['claimable_eth_wei']);self.assertIsNotNone(result['lp_usd_18'])
                self.assertEqual(1,sum(call.args==(f.transport.roles[role],data)for call in scalar.call_args_list))

    def test_new_used_failure_is_unavailable_not_zero_and_prefetched_contradictions_refuse(self):
        f=self.composed();identifier=min(f.events.ids);data=query('claimable(uint256,address)',identifier,ZERO)
        f.transport.failures.add((f.transport.roles['rewards'],data))
        result,*_=self.composed_read(f);self.assertIsNone(result['claimable_eth_wei']);self.assertIsNotNone(result['lp_usd_18'])
        for role,signature,value in(('nft','ownerOf(uint256)',int(address(999),16)),('royalties','weightOf(uint256)',4),
                                     ('vault','sharesOf(uint256)',0),('vault','nftStatus(uint256)',3)):
            f=self.composed();identifier=min(f.events.weights);f.transport.put(role,signature,(identifier,),(value,))
            with self.subTest(signature=signature),self.assertRaises((HistoryError,ProjectionError)):
                self.composed_read(f)
        f=self.composed();identifier=min(f.events.ids)
        f.transport.values[f.transport.roles['rewards'],query('claimableComponents(uint256,address)',identifier,ZZZ)]='0x00'
        with self.assertRaises(ProjectionError):self.composed_read(f)

    def test_new_final_current_reorg_and_independent_lp_outage_survive_prefetch(self):
        f=self.composed();identifier=min(f.events.weights)
        f.transport.failures.add((f.transport.roles['nft'],query('currentLPValue(uint256)',identifier)))
        result,*_=self.composed_read(f)
        self.assertIsNone(result['lp_usd_18']);self.assertIsNotNone(result['claimable_eth_wei'])
        f=self.composed()
        def reorg():f.transport.header['hash']='0x'+'cd'*32
        f.p.earnings_history.finish_checkpoint=reorg
        with self.assertRaises(ProjectionError):self.composed_read(f)

    def test_new_legacy_lineage_unseeded_and_nonoptin_paths_remain_raw(self):
        from tests_python.test_wallet_summary import Snapshot,OWNER
        p=Snapshot(1)
        with patch('frontend_api.read_batch.prefetch_accounts',side_effect=AssertionError('legacy helper')):
            self.assertEqual('100',portfolio.read(p,OWNER,90,0)['lp_usd_18'])
        for attribute,value in(('wallet_read_batch',0),('lineage',object()),('checkpoint',None)):
            f=self.composed()
            if attribute=='checkpoint':f.p.earnings_history.checkpoint=value
            else:setattr(f.p,attribute,value)
            with (patch.object(f.p.earnings_history,'history_snapshot',side_effect=AssertionError('not opted seed')),
                  patch('frontend_api.read_batch.prefetch_accounts',side_effect=AssertionError('not opted helper'))):
                result,*_=self.composed_read(f);self.assertEqual(17,result['count'])


if __name__=='__main__':unittest.main()
