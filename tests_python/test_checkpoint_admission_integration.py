"""NEW default-off eager admission boundaries; no existing test methods run.

Real SQLite/checkpoint replay uses the existing synthetic typed fresh7 fixture.
It is not a normal-F6, provider, maximum-memory or120s performance qualification.
"""
import copy
import io
import json
import multiprocessing
from contextlib import redirect_stdout
from pathlib import Path
import unittest
from unittest.mock import patch

from frontend_api.earnings_checkpoint import Checkpoint, source_identity
from frontend_api.earnings_checkpoint_build import build
from frontend_api.earnings_exact_lp import ExactReplay
from frontend_api.history import HistoryError, ZERO
from frontend_api.service import Projection, ProjectionError, Contract
from frontend_api import server, worker
from tests_python import test_earnings_checkpoint_v2 as fixtures
from tests_python.test_wallet_aggregate_v2 import WrappedConstructorRPC, query
from tests_python.test_frontend_api import addr
from zzz_ops.abi import keccak256
from zzz_ops.errors import RpcError, WorkLimit
from zzz_ops.work_budget import Budget, request_scope


def _spawn_builtin_probe(output, capsule):
    # Trusted application spawn channel only, not a persisted pickle codec.
    from frontend_api.checkpoint_admission import thaw_payload
    payload=thaw_payload(capsule[8],history_only=True)
    Path(output).write_text(json.dumps({'domain':capsule[0], 'schema':capsule[1],
                                      'owners':len(payload['history']['owners']),
                                      'top_is_tuple':type(capsule) is tuple}))


class CheckpointAdmissionIntegrationTests(unittest.TestCase):
    def fixture(self):
        f=fixtures.Checkpoint2APITests('runTest');f.setUp();self.addCleanup(f.doCleanups)
        f.config['wallet_read_batch']=1
        p=self.projection(f)
        f.install(build(p.earnings_history,21))
        return f

    def projection(self,f,config=None,**kwargs):
        return Projection(f.config if config is None else config,
                          WrappedConstructorRPC(f.rpc,f.c),clock=lambda:f.now,**kwargs)

    def prepare(self,f):
        p=self.projection(f,_prepare_checkpoint_admission=True)
        return p.earnings_history.checkpoint.worker_admission()

    def model(self,f,identifier=None,*,wallet=None,assets=None,track_all=False):
        model=ExactReplay(f.now-1,identifier,track_all=track_all,
            **({'wallet_ids':wallet,'tracked_assets':assets} if wallet is not None else {}))
        model.begin(f.roles,f.pair,f.royalties,fee_intake_version=1,royalty_settlement_version=4)
        return model

    def test_new_eager_factory_once_and_children_never_semantically_redecode(self):
        f=self.fixture();f.suffix()
        expected=self.projection(f).earnings(str(f.i))
        with patch.object(Checkpoint,'_validate',wraps=Checkpoint._validate)as validation:
            capsule=self.prepare(f)
        self.assertEqual(validation.call_count,1)
        with (patch.object(Checkpoint,'_validate',side_effect=AssertionError('second semantic admission')),
              patch('frontend_api.earnings_checkpoint.decode',side_effect=AssertionError('second tagged decode'))):
            child=self.projection(f,_checkpoint_admission=capsule)
            actual=child.earnings(str(f.i))
        self.assertEqual(expected,actual)
        self.assertTrue(actual['available'])
        self.assertEqual(actual['window']['through_timestamp_inclusive']-86400,
                         actual['window']['after_timestamp_exclusive'])

    def test_new_selected_seeds_preserve_global_trees_and_reject_wrong_consumer(self):
        f=self.fixture();capsule=self.prepare(f)
        cp=self.projection(f,_checkpoint_admission=capsule).earnings_history.checkpoint
        one=self.model(f,f.i);seed=cp.seed(consumer=one)
        full=cp.seed()
        self.assertEqual(set(seed.payload['accounts']),{f.i})
        for field in set(full.payload)-{'accounts'}:
            self.assertEqual(full.payload[field],seed.payload[field],field)
        other=self.model(f,f.j)
        with self.assertRaisesRegex(HistoryError,'selection'):seed.restore(other)
        with self.assertRaisesRegex(HistoryError,'selection'):
            seed.restore(self.model(f,track_all=True))
        seed.restore(one)
        seed.payload['shared']['weights'].clear()
        seed.payload['exact_lp']['owner_trees'][5]['pending'][0].clear()
        fresh=cp.seed(consumer=self.model(f,f.i))
        self.assertEqual(fresh.payload['shared']['weights'],full.payload['shared']['weights'])
        self.assertEqual(fresh.payload['exact_lp'],full.payload['exact_lp'])
        with self.assertRaisesRegex(HistoryError,'History-only'):
            cp.seed(history_only=True).restore(self.model(f,f.i))
        selected=self.model(f,wallet=(f.i,f.j),assets=(ZERO,))
        assets_seed=cp.seed(consumer=selected)
        self.assertTrue(all(key[1]==ZERO for row in assets_seed.payload['accounts'].values() for key in row))
        with self.assertRaisesRegex(HistoryError,'selection'):
            assets_seed.restore(self.model(f,wallet=(f.i,f.j),assets=(f.pair[1],)))

    def test_new_late_mint_activation_currency_transfer_claim_and_collection_match_original(self):
        f=self.fixture();f.suffix()
        late=int.from_bytes(keccak256(b'new admission suffix-only minted NFT'),'big')
        f.ids=(*f.ids,late);f.owners[late]=addr(32)
        f.emit('nft','Transfer(address,address,uint256)',(ZERO,addr(32),late),(),48)
        f.activate(late,303,2,49)
        asset=addr(60);code=b'new admission suffix-only royalty'
        f.config['assets'].append(dict(address=asset,symbol='NEW',decimals=18,
                                       code_hash='0x'+keccak256(code).hex()))
        f.inner.codes[asset]='0x'+code.hex();f.put(asset,'decimals()',values=(18,))
        f.put(f.c['royalties'],'assetCount()',values=(3,));f.put(f.c['royalties'],'assets(uint256)',(2,),(asset,))
        f.royalties.append(asset)
        f.emit('royalties','AssetAdded(address,uint256)',(asset,),(0,),50)
        f.royalty(asset,13,51)
        for currency in f.pair:f.fees(currency,52)
        f.sync_views()
        capsule=self.prepare(f)
        for identifier in (None,str(f.i),str(f.j),str(f.k),str(late)):
            with self.subTest(identifier=identifier):
                original=self.projection(f).earnings(identifier)
                actual=self.projection(f,_checkpoint_admission=capsule).earnings(identifier)
                self.assertEqual(original,actual)
        original=self.projection(f).wallet_aggregate(addr(32),99,0)
        actual=self.projection(f,_checkpoint_admission=capsule).wallet_aggregate(addr(32),99,0)
        self.assertEqual(original,actual)
        self.assertTrue(actual['complete']);self.assertIn(str(late),actual['token_ids'])
        self.assertGreater(int(next(row for row in actual['earnings']['all_time']if row['asset']==asset)['royalties_raw']),0)

    def test_new_raw_source_configuration_path_schema_fail_closed_without_fallback(self):
        f=self.fixture();capsule=self.prepare(f)
        for position,value in ((0,'wrong-domain'),(1,1),(3,'0'*64),(4,'0'*64),(5,())):
            changed=(*capsule[:position],value,*capsule[position+1:])
            with self.subTest(position=position),self.assertRaises(HistoryError):
                self.projection(f,_checkpoint_admission=changed)
        changed=copy.deepcopy(f.config);changed['max_block_age_seconds']-=1
        with self.assertRaises(HistoryError):self.projection(f,changed,_checkpoint_admission=capsule)
        path=Path(f.config['earnings_history']['checkpoint']['path'])
        other=path.with_name('same-reviewed-bytes-new-path.json');other.write_bytes(path.read_bytes())
        changed=copy.deepcopy(f.config);changed['earnings_history']['checkpoint']['path']=str(other)
        with self.assertRaises(HistoryError):self.projection(f,changed,_checkpoint_admission=capsule)
        current=source_identity(2);current[next(iter(current))]='0'*64
        with patch('frontend_api.earnings_checkpoint.source_identity',return_value=current),self.assertRaises(HistoryError):
            self.projection(f,_checkpoint_admission=capsule)
        path.write_bytes(path.read_bytes()+b' ')
        with self.assertRaises(HistoryError):self.projection(f,_checkpoint_admission=capsule)

    def test_new_factory_source_race_and_probe_mutation_cannot_relabel_pristine_state(self):
        f=self.fixture();old=source_identity(2);different=dict(old);different[next(iter(old))]='0'*64
        with patch('frontend_api.earnings_checkpoint.source_identity',side_effect=(old,different)),self.assertRaises(HistoryError):
            self.prepare(f)
        original=Checkpoint._validate
        def mutate_after_validation(payload,anchor,engine):
            original(payload,anchor,engine)
            payload['shared']['weights'][f.i]=3
            payload['exact_lp']['owner_trees'][5]['pending'][0].clear()
        with patch.object(Checkpoint,'_validate',side_effect=mutate_after_validation):
            capsule=self.prepare(f)
        fresh=self.projection(f,_checkpoint_admission=capsule).earnings_history.checkpoint.seed()
        self.assertEqual(fresh.payload['shared']['weights'][f.i],1)
        self.assertEqual(self.projection(f).earnings(str(f.i)),
                         self.projection(f,_checkpoint_admission=capsule).earnings(str(f.i)))

    def test_new_reorg_expiry_and_currency_outage_retain_existing_live_checks(self):
        f=self.fixture();capsule=self.prepare(f)
        p=self.projection(f,_checkpoint_admission=capsule);f.rpc.reorg=21
        with self.assertRaises(HistoryError):p.earnings(str(f.i))
        f.rpc.reorg=None;p=self.projection(f,_checkpoint_admission=capsule)
        original=p.earnings_history.finish_checkpoint
        def reorg():f.rpc.reorg=21;original()
        with patch.object(p.earnings_history,'finish_checkpoint',side_effect=reorg),self.assertRaises(HistoryError):
            p.earnings(str(f.i))
        f.rpc.reorg=None;p=self.projection(f,_checkpoint_admission=capsule)
        original=p.earnings_history.finish_checkpoint
        def expire():original();f.now+=121
        with patch.object(p.earnings_history,'finish_checkpoint',side_effect=expire),self.assertRaises(WorkLimit):
            p.earnings(str(f.i))
        f.now-=121
        # A false current code response must not be hidden by static admission.
        f.inner.codes[f.royalties[1]]='0x6000'
        for admission in (None,capsule):
            with self.subTest(prepared=admission is not None),self.assertRaisesRegex(ProjectionError,'Runtime code differs'):
                self.projection(f,_checkpoint_admission=admission).earnings(str(f.i))

    def test_new_failed_royalty_getter_is_reread_and_matches_unprepared_failure(self):
        f=self.fixture();f.suffix();capsule=self.prepare(f)
        expected_data=query('claimable(uint256,address)',f.i,f.royalties[1])
        original=f.rpc.call;attempts=[];failures=[]
        def faulty(method,params=None):
            if (method=='eth_call' and params[0].get('to')==f.c['royalties'] and
                    params[0].get('data')==expected_data):
                attempts.append(copy.deepcopy(params))
                raise RpcError('controlled royalty getter failure')
            return original(method,params)
        with patch.object(f.rpc,'call',side_effect=faulty):
            for admission in (None,capsule):
                before=len(attempts)
                with self.subTest(prepared=admission is not None),self.assertRaises(RpcError)as caught:
                    self.projection(f,_checkpoint_admission=admission).earnings(str(f.i))
                failures.append(type(caught.exception))
                self.assertGreater(len(attempts),before)
        self.assertEqual(failures[0],failures[1])
        self.assertTrue(all(call[1].get('requireCanonical') is True for call in attempts))

    def test_new_pool_eager_once_default_off_and_preparation_modes_reject(self):
        f=self.fixture();real=Projection;created=[]
        def make(config,**kwargs):
            created.append(kwargs)
            return self.projection(f,config,**kwargs)
        with patch('frontend_api.worker.Projection',side_effect=make):
            pool=worker.WorkerPool(f.config,workers=4,reuse_checkpoint_admission=True)
        self.assertEqual(sum(call.get('_prepare_checkpoint_admission')is True for call in created),1)
        clients=list(pool._available.queue)
        self.assertEqual(len({id(client._checkpoint_admission)for client in clients}),1)
        with patch('frontend_api.worker.Projection',side_effect=make):
            default=worker.WorkerClient(f.config)
        self.assertIsNone(default._checkpoint_admission)
        for cls in (worker.WorkerClient,worker.WorkerPool):
            for selection in ({'activation_config':{}},{'transaction_config':{}}):
                with self.subTest(cls=cls.__name__,selection=selection),self.assertRaises(ValueError):
                    cls(f.config,reuse_checkpoint_admission=True,**selection)
        for field,value in (('wallet_read_batch',0),('accounting_version',6)):
            cfg=copy.deepcopy(f.config);cfg[field]=value
            with self.subTest(field=field),self.assertRaises((ValueError,HistoryError)):
                self.projection(f,cfg,_prepare_checkpoint_admission=True)
        cfg=copy.deepcopy(f.config);cfg['earnings_history'].pop('checkpoint')
        with self.assertRaises(ValueError):self.projection(f,cfg,_prepare_checkpoint_admission=True)
        cfg=copy.deepcopy(f.config);cfg['predecessors']=[]
        # Isolate eligibility from the separately unchanged lineage constructor.
        with patch('frontend_api.lineage.Lineage',return_value=object()),self.assertRaises(ValueError):
            self.projection(f,cfg,_prepare_checkpoint_admission=True)
        cfg=copy.deepcopy(f.config);cfg['checkpoint_admission']={'prepared':True}
        with self.assertRaises(ValueError):self.projection(f,cfg)
        self.assertEqual(worker.HARD_SECONDS,30);self.assertEqual(worker.MAX_RESULT,1048576)
        self.assertEqual((Budget().calls,Budget().posts),(1024,2048))

    def test_new_parent_snapshots_config_and_child_rechecks_parsed_binding(self):
        f=self.fixture();original_config=copy.deepcopy(f.config)
        def make(config,**kwargs):
            p=self.projection(f,config,**kwargs)
            if kwargs.get('_prepare_checkpoint_admission') is True:
                # The caller mutates its own dictionary AFTER the eager review.
                # Pool clients must continue using the captured plain snapshot.
                f.config['max_block_age_seconds']=119
            return p
        with patch('frontend_api.worker.Projection',side_effect=make):
            pool=worker.WorkerPool(f.config,workers=2,reuse_checkpoint_admission=True)
        clients=list(pool._available.queue)
        self.assertEqual(f.config['max_block_age_seconds'],119)
        self.assertTrue(all(client.config==original_config for client in clients))
        capsule=clients[0]._checkpoint_admission
        original_accept=Checkpoint._accept_admission
        def mismatched_parsed_binding(cp,config,engine,admission):
            # A matching opaque hash must not hide a different parsed graph.
            engine.p.identity=capsule[4]
            prior=engine.p.contracts['nft']
            engine.p.contracts['nft']=Contract(addr(999),prior.code_hash)
            return original_accept(cp,config,engine,admission)
        with (patch.object(Checkpoint,'_accept_admission',mismatched_parsed_binding),
              self.assertRaisesRegex(HistoryError,'parsed deployment identity')):
            self.projection(f,original_config,_checkpoint_admission=capsule)

    def test_new_cli_flag_is_default_off_and_spawn_transfers_only_builtin_capsule(self):
        f=self.fixture();capsule=self.prepare(f)
        class FakeServer:
            def __init__(self,*args,**kwargs):pass
            def __enter__(self):return self
            def __exit__(self,*_):return False
            def serve_forever(self,**_):raise KeyboardInterrupt
        for active in (False,True):
            argv=['read-api','--config','unused.json']+(['--reuse-checkpoint-admission']if active else [])
            with (patch('sys.argv',argv),patch.object(server,'read_json',return_value=f.config),
                  patch.object(worker,'WorkerPool',return_value=type('P',(),{'chain':31337})())as pool,
                  patch.object(server,'ReadServer',FakeServer),redirect_stdout(io.StringIO())):
                server.main()
            self.assertEqual(pool.call_args.kwargs.get('reuse_checkpoint_admission',False),active)
        output=Path(f.tmp.name)/'trusted-spawn-metadata.json'
        process=multiprocessing.get_context('spawn').Process(target=_spawn_builtin_probe,args=(str(output),capsule))
        process.start();process.join(10)
        try:
            self.assertFalse(process.is_alive());self.assertEqual(process.exitcode,0)
            self.assertEqual(json.loads(output.read_text()),dict(domain=capsule[0],schema=2,owners=3,top_is_tuple=True))
        finally:
            if process.is_alive():process.kill();process.join(2)
            process.close()


if __name__=='__main__':unittest.main()
