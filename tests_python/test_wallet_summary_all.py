"""NEW complete-summary integration checks; no historical test bodies run.

Composition uses actual parser/cache/portfolio/custody code with injected fixed
getter transcripts. Only physical AMM geometry is explicitly isolated there.
The smaller SQLite scope uses the real checkpoint builder/history/suffix replay.
Neither fixture establishes normal F6/provider/performance/gas qualification.
"""
import copy
from email.message import Message
import json
from pathlib import Path
import re
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import Mock,patch

from frontend_api import portfolio
from frontend_api.earnings_checkpoint_build import build
from frontend_api.history import HistoryError,ZERO
from frontend_api.service import Projection,ProjectionError
from tests_python import test_earnings_checkpoint_v2 as cp_fixtures
from tests_python.test_wallet_aggregate_v2 import (AggregateComposition,StaticBatchRPC,WrappedConstructorRPC,
    ALICE,ZZZ,address,query,word)
from zzz_ops.abi import keccak256
from zzz_ops.errors import RpcError,WorkLimit
from zzz_ops.work_budget import Budget,BudgetedRPC,request_scope

ROOT=Path(__file__).resolve().parents[1]


class SummaryConstructor:
    """Independent fixed-record encoder, never production helper parsing."""
    def summary_creation(self):
        artifact=json.loads((ROOT/'frontend_api/read_batch/WalletSummaryBatch.json').read_bytes())
        return bytes.fromhex(artifact['creation_bytecode'][2:])

    def constructor(self,tx):
        raw=bytes.fromhex(tx['data'][2:]);creation=self.summary_creation()
        if not raw.startswith(creation):return super().constructor(tx)
        if set(tx)!={'from','value','gas','data'} or tx['from']!=ZERO or tx['value']!='0x0' or tx['gas']!=hex(24_000_000):
            raise AssertionError('Changed summary constructor envelope')
        arguments=raw[len(creation):];read=lambda offset:int.from_bytes(arguments[offset:offset+32],'big')
        modules=tuple(address(read(i*32)) for i in range(4))
        count=read(160);ids=tuple(read(192+i*32) for i in range(count))
        if (modules!=tuple(self.roles[r] for r in ('nft','vault','royalties','rewards')) or
                read(128)!=160 or not 1<=count<=3 or len(arguments)!=192+count*32):
            raise AssertionError('Changed summary constructor selection')
        rows=[]
        def take(role,signature,*args):
            try:value=self.scalar(self.roles[role],query(signature,*args))
            except RpcError:rows.append((0,0,0));return None
            size=2 if signature=='currentLPValue(uint256)' else 1
            if type(value) is not str or len(value)!=2+size*64:
                rows.append((2,0,0));return None
            words=[int(value[2+i*64:66+i*64],16) for i in range(size)]
            rows.append((1,words[0],words[1] if size==2 else 0));return words[0]
        for identifier in ids:
            take('nft','ownerOf(uint256)',identifier)
            ordinal=take('nft','mintOrdinalOf(uint256)',identifier)
            if ordinal is None:rows.append((0,0,0))
            else:take('nft','tokenAtOrdinal(uint256)',ordinal)
            # Keep order independent of the production parser implementation.
            for role,signature in (('royalties','weightOf(uint256)'),('vault','nftStatus(uint256)'),
                                   ('vault','nftBucket(uint256)'),('vault','sharesOf(uint256)')):
                take(role,signature,identifier)
            take('nft','currentLPValue(uint256)',identifier)
            take('rewards','claimable(uint256,address)',identifier,ZERO)
            take('royalties','claimable(uint256,address)',identifier,ZERO)
        self.summary_sizes.append(count)
        header=(keccak256(b'POPL_WALLET_STATIC_SUMMARY_BATCH_V1')+bytes.fromhex(word(self.chain))+
                keccak256(arguments)+bytes.fromhex(word(len(rows))))
        return '0x'+(header+b''.join(bytes.fromhex(''.join(word(v) for v in row)) for row in rows)).hex()


class SummaryRPC(SummaryConstructor,StaticBatchRPC):
    def __init__(self,events):
        super().__init__(events);self.summary_sizes=[]


class WrappedSummaryRPC(SummaryConstructor,WrappedConstructorRPC):
    def __init__(self,inner,roles):
        super().__init__(inner,roles);self.summary_sizes=[]


class CompleteWalletSummaryTests(unittest.TestCase):
    def composed(self,count=17,*,currencies=2):
        f=AggregateComposition(count,royalty_count=currencies)
        f.transport=SummaryRPC(f.events);p=f.p;p.rpc=BudgetedRPC(f.transport)
        p.wallet_summary_batch=1;p.history=True;p.dormant_status=3;p.parked_status=4
        p._history_snapshot=lambda *_a,**_k:copy.deepcopy(f.history)
        p.earnings_history.checkpoint=object();p.earnings_history.finish_checkpoint=lambda:None
        for identifier in f.events.ids:
            active=identifier in f.events.weights
            f.transport.put('vault','nftStatus(uint256)',(identifier,),(1 if active else 3,))
            f.transport.put('nft','currentLPValue(uint256)',(identifier,),(1,(identifier%997+1) if active else 0))
        f.transport.put('vault','group(uint256)',(5,),(1,123,0,0,0,1,0,1))
        return f

    def read(self,f):
        budget=Budget();old=f.p.rpc
        with patch('frontend_api.portfolio_v7.read_bucket')as physical,request_scope(budget):
            result=portfolio.read_all(f.p,ALICE,99)
        self.assertIs(f.p.rpc,old)
        return result,budget,physical

    def test_new_sizes_and_actual_per_nft_floor_totals_use_one_complete_inventory(self):
        for count in (0,1,16,17,999,1000):
            f=self.composed(count,currencies=65 if count==1000 else 2)
            with self.subTest(count=count):
                result,budget,physical=self.read(f)
                self.assertEqual(list(map(str,sorted(f.events.ids))),result['token_ids'])
                self.assertEqual(count,result['count']);self.assertEqual(count,result['verified_count'])
                self.assertTrue(result['complete']);self.assertTrue(result['available'])
                self.assertEqual('fixed_block_complete_wallet_summary',result['kind'])
                self.assertEqual(str(sum(i%997+1 for i in f.events.weights)),result['summary']['lp_usd_18'])
                self.assertEqual(str(sum(36+f.events.expected((i,),ZERO,'royalties') for i in f.events.weights)),
                                 result['summary']['claimable_eth_wei'])
                self.assertEqual(count,sum(f.transport.summary_sizes))
                self.assertTrue(all(n<=3 for n in f.transport.summary_sizes))
                self.assertLessEqual(budget.calls,1024);self.assertLessEqual(budget.posts,2048)
                self.assertLess(len(json.dumps(result).encode()),1024*1024)
                self.assertEqual(1,f.history_reads)
                self.assertEqual(1 if f.events.active else 0,physical.call_count)
                self.assertNotIn('offset',result);self.assertNotIn('next_offset',result)

    def test_new_full1000_last_group_identity_and_custody_corruption_refuse(self):
        variants=(('nft','ownerOf(uint256)',(address(2),)),('nft','mintOrdinalOf(uint256)',(1001,)),
                  ('royalties','weightOf(uint256)',(4,)),('vault','nftStatus(uint256)',(3,)),
                  ('vault','sharesOf(uint256)',(0,)),('vault','nftBucket(uint256)',(0,)))
        for role,signature,value in variants:
            f=self.composed(1000);identifier=max(f.events.ids)
            f.transport.put(role,signature,(identifier,),value)
            if signature=='mintOrdinalOf(uint256)':
                # Public mapping getter: an unminted ordinal returns actual0.
                f.transport.put('nft','tokenAtOrdinal(uint256)',(1001,),(0,))
            with self.subTest(signature=signature),self.assertRaises((HistoryError,ProjectionError)):
                self.read(f)
            self.assertEqual(1000,sum(f.transport.summary_sizes))
        f=self.composed(1000);ordinal=1
        f.transport.put('nft','tokenAtOrdinal(uint256)',(ordinal,),(123,))
        with self.assertRaises(HistoryError):self.read(f)

    def test_new_custody_denominator_and_physical_cache_span_all_1000_groups(self):
        f=self.composed(1000)
        # Every individual numerator is valid; only their combined sum fails.
        f.transport.put('vault','bucketTotalShares(uint256)',(5,),(f.events.active-1,))
        with self.assertRaisesRegex(ProjectionError,'denominator'):self.read(f)
        self.assertEqual(1000,sum(f.transport.summary_sizes))
        f=self.composed(1000);result,_,physical=self.read(f)
        physical.assert_called_once()
        key=(f.transport.roles['vault'],query('group(uint256)',5))
        self.assertEqual(1,sum(m=='eth_call' and p[0].get('to')==key[0] and p[0].get('data')==key[1]
                               for m,p in f.transport.calls))
        self.assertEqual(1000,result['verified_count'])

    def test_new_lp_and_native_unavailability_are_independent_without_skipping_later_getters(self):
        for role,signature,args in (('nft','currentLPValue(uint256)',()),
                                    ('rewards','claimable(uint256,address)',(ZERO,)),
                                    ('royalties','claimable(uint256,address)',(ZERO,))):
            f=self.composed(17);first=min(f.events.ids);last=max(f.events.ids)
            f.transport.failures.add((f.transport.roles[role],query(signature,first,*args)))
            with self.subTest(role=role),patch.object(f.transport,'scalar',wraps=f.transport.scalar)as scalar:
                result,_,_=self.read(f)
                affected='lp_usd_18' if role=='nft' else 'claimable_eth_wei'
                other='claimable_eth_wei' if role=='nft' else 'lp_usd_18'
                self.assertIsNone(result['summary'][affected]);self.assertIsNotNone(result['summary'][other])
                for r,method,a in (('nft','currentLPValue(uint256)',()),
                                  ('rewards','claimable(uint256,address)',(ZERO,)),
                                  ('royalties','claimable(uint256,address)',(ZERO,))):
                    self.assertEqual(1,sum(c.args==(f.transport.roles[r],query(method,last,*a)) for c in scalar.call_args_list))

    def test_new_prior_outages_cannot_hide_final_dormant_native_or_lp_contradictions(self):
        for bad_role in ('rewards','royalties','nft'):
            f=self.composed(1000);first=min(f.events.ids);last=max(f.events.ids)
            f.transport.failures.add((f.transport.roles['rewards'],query('claimable(uint256,address)',first,ZERO)))
            f.transport.failures.add((f.transport.roles['nft'],query('currentLPValue(uint256)',first)))
            for role,signature,value in (('royalties','weightOf(uint256)',0),('vault','nftStatus(uint256)',3),
                                         ('vault','nftBucket(uint256)',0),('vault','sharesOf(uint256)',0)):
                f.transport.put(role,signature,(last,),(value,))
            f.transport.put('nft','currentLPValue(uint256)',(last,),(1,1 if bad_role=='nft' else 0))
            for role in ('rewards','royalties'):
                f.transport.put(role,'claimable(uint256,address)',(last,ZERO),(1 if role==bad_role else 0,))
            with self.subTest(role=bad_role),self.assertRaises(ProjectionError):self.read(f)
            self.assertEqual(1000,sum(f.transport.summary_sizes))

    def test_new_false_lp_values_bad_bool_and_malformed_abi_fail_as_expected(self):
        f=self.composed();identifier=max(f.events.ids)
        f.transport.put('nft','currentLPValue(uint256)',(identifier,),(0,0))
        result,_,_=self.read(f);self.assertIsNone(result['summary']['lp_usd_18'])
        self.assertIsNotNone(result['summary']['claimable_eth_wei'])
        for value in ((0,1),(2,0)):
            f=self.composed();f.transport.put('nft','currentLPValue(uint256)',(max(f.events.ids),),value)
            with self.subTest(value=value),self.assertRaises(ProjectionError):self.read(f)
        for role,signature,args in (('nft','currentLPValue(uint256)',()),('rewards','claimable(uint256,address)',(ZERO,)),
                                    ('vault','nftStatus(uint256)',())):
            f=self.composed();i=max(f.events.ids)
            f.transport.values[f.transport.roles[role],query(signature,i,*args)]='0x00'
            with self.subTest(signature=signature),self.assertRaises(ProjectionError):self.read(f)

    def test_new_four_bucket_active_parked_exited_and_dormant_states_use_actual_views(self):
        f=self.composed(17);f.life['lp_exit_started']=True;denominators={}
        for ordinal,identifier in enumerate(f.events.ids):
            if identifier not in f.events.weights:continue
            bucket=ordinal%4+1;status={1:1,2:4,3:5,4:1}[bucket]
            denominators[bucket]=denominators.get(bucket,0)+1
            f.transport.put('vault','nftStatus(uint256)',(identifier,),(status,))
            f.transport.put('vault','nftBucket(uint256)',(identifier,),(bucket,))
            f.transport.put('nft','currentLPValue(uint256)',(identifier,),
                            (1,identifier%997+1) if status==1 else (1,0) if status==5 else (0,0))
            f.transport.put('vault','group(uint256)',(bucket,),(bucket,100+bucket if status==1 else 0,0,0,0,1,0,status))
        for bucket,total in denominators.items():f.transport.put('vault','bucketTotalShares(uint256)',(bucket,),(total,))
        result,_,physical=self.read(f)
        self.assertIsNone(result['summary']['lp_usd_18']);self.assertIsNotNone(result['summary']['claimable_eth_wei'])
        self.assertEqual({1,4},{call.args[1] for call in physical.call_args_list})

    def real(self):
        f=cp_fixtures.Checkpoint2APITests('runTest');f.setUp();self.addCleanup(f.doCleanups)
        f.config['wallet_read_batch']=1;f.config['wallet_summary_batch']=1
        # One MintEndConfigured event exists in this fixture; expose its actual
        # revision for the independent protocol-capability read.
        f.put(f.c['royalties'],'mintEndRevision()',values=(1,))
        return f

    def projection(self,f,config=None):
        transport=WrappedSummaryRPC(f.rpc,f.c)
        return Projection(f.config if config is None else config,transport,clock=lambda:f.now),transport

    def test_new_flag_preparation_build_matching_checkpoint_and_native_suffix_rights(self):
        f=self.real();before,_=self.projection(f)
        self.assertIsNone(portfolio.complete_engine(before))
        self.assertNotIn('complete_wallet_summary_profile',before.protocol())
        with self.assertRaises(HistoryError):before.wallet_summary_all(address(30),99)
        f.install(build(before.earnings_history,21));p,_=self.projection(f)
        self.assertEqual(1,p.protocol()['complete_wallet_summary_profile'])
        for suffix,owner in ((False,address(30)),(True,address(32))):
            if suffix:f.suffix()
            p,transport=self.projection(f)
            # This controlled fixture's placeholder pool geometry is isolated.
            with patch('frontend_api.portfolio_v7.read_bucket'):
                total=p.wallet_summary_all(owner,99)
                old=p.wallet_summary(owner,99,0)
            self.assertEqual(old['token_ids'],total['token_ids'])
            self.assertEqual(old['lp_usd_18'],total['summary']['lp_usd_18'])
            self.assertEqual(old['claimable_eth_wei'],total['summary']['claimable_eth_wei'])
            self.assertEqual(old['inventory_sha256'],total['inventory_sha256'])
            self.assertEqual(old['provenance']['block_hash'],total['provenance']['block_hash'])
            self.assertEqual(99,total['history']['through_block'])
            self.assertEqual(old['provenance']['block_hash'],total['history']['block_hash'])
            for number in (9,10):
                self.assertIn(('eth_getCode',[f.c['nft'],{'blockHash':f.rpc.hash(number),'requireCanonical':True}]),transport.calls)

    def test_new_bad_flags_incompatible_profiles_missing_cp_and_no_raw_fallback(self):
        f=self.real()
        for flag in (True,False,None,'1',-1,2):
            config=copy.deepcopy(f.config);config['wallet_summary_batch']=flag
            with self.subTest(flag=flag),self.assertRaises(ValueError):self.projection(f,config)
        for key,value in (('wallet_read_batch',0),('accounting_version',6),('predecessors',[])):
            config=copy.deepcopy(f.config);config[key]=value
            with self.subTest(key=key),self.assertRaises(ValueError):self.projection(f,config)
        p,_=self.projection(f)
        with patch.object(p,'_history_snapshot',side_effect=AssertionError('raw fallback')):
            with self.assertRaises(HistoryError):p.wallet_summary_all(address(30),99)
        config=copy.deepcopy(f.config);config.pop('wallet_summary_batch');p,_=self.projection(f,config)
        self.assertEqual(0,p.wallet_summary_batch)
        with self.assertRaises(HistoryError):p.wallet_summary_all(address(30),99)

    def test_new_malformed_mint_count_and_same_checkpoint_different_flag_are_refused(self):
        for count in (True,None,-1,18,1001):
            f=self.composed(17);f.history.provenance['minted_count']=count
            with self.subTest(count=count),self.assertRaises(HistoryError):self.read(f)
        for key,value in (('available',False),('through_block',98),('block_hash','0x'+'cd'*32)):
            f=self.composed(17);f.history.provenance[key]=value
            with self.subTest(history=key),self.assertRaises(HistoryError):self.read(f)
        f=self.real();original=copy.deepcopy(f.config);original.pop('wallet_summary_batch')
        p,_=self.projection(f,original);f.install(build(p.earnings_history,21))
        # The same immutable artifact cannot acquire a new enabled flag.
        with self.assertRaises(HistoryError):self.projection(f)
        f.config.pop('wallet_summary_batch');p,_=self.projection(f)
        self.assertEqual(0,p.wallet_summary_batch)

    def test_new_reorg_expiry_budget_corrupt_checkpoint_and_failed_seed_stay_closed(self):
        f=self.real();p,_=self.projection(f);path=f.install(build(p.earnings_history,21));p,_=self.projection(f)
        with patch.object(p.earnings_history.checkpoint,'seed',side_effect=HistoryError('controlled failed seed')):
            with self.assertRaises(HistoryError):p.wallet_summary_all(address(30),99)
        with path.open('ab')as handle:handle.write(b' ')
        with self.assertRaises(HistoryError):self.projection(f)
        for mode in ('reorg','expiry','budget'):
            c=self.composed()
            if mode=='reorg':c.p.earnings_history.finish_checkpoint=lambda:c.transport.header.update(hash='0x'+'cd'*32)
            if mode=='expiry':c.p.earnings_history.finish_checkpoint=lambda:setattr(c.p,'clock',lambda:10**20)
            if mode=='budget':c.p._finish=lambda _h:(_ for _ in ()).throw(WorkLimit('rpc_budget'))
            with self.subTest(mode=mode),self.assertRaises((ProjectionError,WorkLimit)):self.read(c)

    def test_new_actual_nginx_template_allows_only_the_exact_summary_route_and_get(self):
        template=(ROOT/'config/nginx/popl-api-locations.conf').read_text()
        patterns=re.findall(r'location ~ "([^"]+)" \{',template)
        self.assertEqual(1,len(patterns));pattern=re.compile(patterns[0])
        path='/v1/wallets/'+ALICE+'/summary-all/'
        self.assertIsNotNone(pattern.fullmatch(path+'99'))
        self.assertIsNotNone(pattern.fullmatch(path+'9999999999999999'))
        for suffix in ('099','-1','99/','99/0','99?x=1','99999999999999999'):
            with self.subTest(suffix=suffix):self.assertIsNone(pattern.fullmatch(path+suffix))
        # Nginx strips query arguments before location matching. The backend
        # handler test separately proves those original request targets refuse.
        first=template[template.index('location ~ '):template.index('location = ')]
        self.assertIn('if ($request_method != GET) { return 405; }',first)

    def test_new_old_sixteen_wire_and_helper_remain_separate_and_unsupported_route_is_sanitized(self):
        from frontend_api.server import handler
        from frontend_api.worker import WorkerClient,WorkerPool,_run,MAX_RESULT
        f=self.composed(17)
        with patch('frontend_api.portfolio_v7.read_bucket'),request_scope():
            old=portfolio.read(f.p,ALICE,99,0)
        self.assertEqual(16,len(old['token_ids']));self.assertEqual(16,old['chunk_size'])
        self.assertEqual([],f.transport.summary_sizes);self.assertTrue(f.transport.batch_sizes)
        p=SimpleNamespace(wallet_summary_all=Mock(return_value={'summary':True}));Handler=handler(p)
        def request(path):
            req=object.__new__(Handler);req.server=SimpleNamespace(server_address=('127.0.0.1',8787))
            req.headers=Message();req.headers['Host']='127.0.0.1:8787';req.path=path
            req.begin_work=Mock();req._json=Mock();req.do_GET();return req
        req=request('/v1/wallets/'+ALICE+'/summary-all/99')
        p.wallet_summary_all.assert_called_once_with(ALICE,99);req._json.assert_called_once_with(200,{'summary':True})
        for end in ('099','-1','99/0','99?x=1','99999999999999999'):
            p.wallet_summary_all.reset_mock();req=request('/v1/wallets/'+ALICE+'/summary-all/'+end)
            p.wallet_summary_all.assert_not_called();req.begin_work.assert_not_called()
            self.assertEqual(404,req._json.call_args.args[0])
        client=object.__new__(WorkerClient);client._request=Mock(return_value={'ok':True})
        client.wallet_summary_all(ALICE,99);client._request.assert_called_once_with('wallet_summary_all',[ALICE,99])
        pool=object.__new__(WorkerPool);pool._dispatch=Mock(return_value={'ok':True})
        pool.wallet_summary_all(ALICE,99);pool._dispatch.assert_called_once_with('wallet_summary_all',ALICE,99)
        for value,expected in (({'complete':True},{'ok':{'complete':True}}),
                               ({'oversized':'x'*MAX_RESULT},{'error':'result_limit'})):
            with TemporaryDirectory()as d,patch('frontend_api.worker.Projection',return_value=SimpleNamespace(wallet_summary_all=Mock(return_value=value))):
                output=Path(d)/'result.json';_run(output,{},None,'wallet_summary_all',[ALICE,99])
                self.assertEqual(expected,json.loads(output.read_bytes()))
        p.wallet_summary_all.side_effect=HistoryError('controlled secret endpoint')
        req=request('/v1/wallets/'+ALICE+'/summary-all/99')
        req._json.assert_called_once_with(503,{'error':'confirmed_projection_unavailable'})


if __name__=='__main__':unittest.main()
