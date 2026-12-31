"""V12 closed pre-seal composition. Injected RPC, no running service or signing."""
from contextlib import redirect_stderr
from copy import deepcopy
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tests_python import test_fixed_mint_observation as fixtures
from tests_python.test_v12_authority import HistoryFixture
from zzz_ops import deployment_plan as deploy, v12_preseal as review, v12_policy_history as policy
from zzz_ops.abi import calldata, keccak256
from zzz_ops.deployment_sequence import create_address


observer = fixtures.readback


def word(value):
    return '0x' + format(int(value, 16) if isinstance(value, str) else value, '064x')


def words(*values):
    return '0x' + ''.join(word(v)[2:] for v in values)


def signature(text):
    return '0x' + keccak256(text.encode()).hex()


class Composition(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        class Fixture(fixtures.V12Observation):
            pass
        Fixture.setUpClass()
        cls.addClassCleanup(Fixture.doClassCleanups)
        Fixture.binding_build()
        cls.fixture = Fixture()
        cls.source = Fixture.source
        cls.manifest = Fixture.manifest
        cls.build = deploy.Artifacts(build_profile=deploy.FIXED_ARTWORK_BUILD_PROFILE, source_capsule=cls.source)
        parent = Fixture.plan
        parent['observed_block']['number'] = 50
        parent['contracts']['access']['address'] = create_address(parent['bootstrap'], 0)
        parent.update(mint_paused=True, protocol_paused=True, sale_revision=1)

    def setUp(self):
        graph, rpc, _ = self.fixture.graph(feed=True)
        self.rpc = rpc
        self.a = a = rpc.by_role
        self.plan = plan = observer['preseal_template']()
        plan.update(bindings_plan=graph, buyback=dict(initial_maximum_usd_18=str(50*10**18),
                                                       maximum_usd_18=str(50*10**18),
                                                       operating_usd_18=str(20*10**18)))
        self.base = base = graph['policy_plan']
        abi = base['policy2']
        recipient = self.manifest['request']['creator_payout_address']
        abi.update(configuration_hash=policy.genesis_hash(a, recipient),
                   configuration_revision='0', royalty_balance_gas='50000')
        abi['entry'].update(minimum_activation_usd_18=str(100*10**18), maximum_idle_bps='500', revision='1')
        abi['gas'].update(revision='1')
        abi['metadata'].update(enhanced_usd_18=str(1000*10**18), revision='1')
        # Populate scoped getter responses from the existing sale fixture. New
        # controls and every historical event below are independently supplied.
        for role, _, data, result in observer['expected'](base, self.manifest, a):
            rpc.rows[a[role], data] = result
        for role, getter, value in (
                ('royalty_rewards', 'assetCount', 1), ('royalty_rewards', 'assetCapacity', 16),
                ('vault', 'bucketCount', 0), ('liquidity', 'activeSecondaryCount', 0),
                ('buyback', 'maxTradeUSD', 50*10**18), ('buyback', 'operatingTradeUSD', 20*10**18),
                ('rebalance_confirmation', 'duration', 600), ('rebalance_confirmation', 'maxObservationGap', 300),
                ('rebalance_confirmation', 'requireReferenceExit', 1), ('strategy', 'activeKeeperRangePolicies', 0),
                ('rebalance_confirmation', 'policyRevision', 4), ('rebalance_confirmation', 'reviewHash', 7),
                ('rebalance_confirmation', 'referenceReviewHash', 9)):
            rpc.rows[a[role], calldata(getter+'()')] = word(value)
        rpc.rows[a['royalty_rewards'], calldata('assets(uint256)',0)] = word(0)
        rpc.rows[a['royalty_rewards'], signature('isAsset(address)')[:10]+word(0)[2:]] = word(1)
        del rpc.headers['0xa']  # Old sale-only anchor. Block ten now contains a real grant fixture.
        rpc.headers['0x32'] = (50, base['observed_block']['hash'], 50)
        rpc.headers['latest'] = (52, word(52), 60)
        creation = self.build.contract('ZZZAccessController')[1]['evm']['bytecode']['object']
        self.logs = HistoryFixture(graph, a, creation)
        plan['authority_history'] = deepcopy(self.logs.history)
        self.populate()
        plan['module_history'] = dict(initial_mint_recipient=recipient, events=deepcopy(self.logs.extra_events))
        self.wire = []

    def populate(self):
        a, rows = self.a, self.logs.extra_events
        def emit(n, role, name, *topics, data='0x', index=0):
            rows.append(dict(address=a[role], transactionHash=word(10000+n), blockHash=word(20000+n),
                             blockNumber=hex(n), transactionIndex='0x0', logIndex=hex(index),
                             topics=[signature(name), *map(word, topics)], data=data))
        emit(20, 'rewards', 'AssetAdded(address)', 0)
        emit(21, 'rewards', 'ConverterBound(address)', a['lp_converter'])
        emit(22, 'rewards', 'AssetAdded(address)', a['zzz'])
        emit(22, 'royalty_rewards', 'AssetAdded(address,uint256)', 0, data=word(0), index=1)
        emit(23, 'nft', 'SeaDropMintBound(address)', a['seadrop_mint'])
        emit(24, 'nft', 'MintPauseChanged(bool)', data=word(1))
        emit(25, 'royalty_rewards', 'MintEndConfigured(uint64,uint256)', data=words(399,3999))
        # Independently encode the 15 static MintConfig fields. Six subsequent
        # upstream updates advance the live helper to revision seven.
        cfg = self.manifest['mint_config']
        fields = [int(cfg[k]) for k in ('teamAllocation','allowlistAllocation','publicWalletLimit',
                  'feeBps','maxBatch','teamStart','teamEnd','allowlistStart','allowlistEnd','publicStart','publicEnd')]
        encoded = words(a['seadrop_mint'],a['access'],a['nft'],deploy.SEADROP,deploy.SEADROP_HASH,
                        *fields,int(cfg['releaseUnusedTeamToPublic']),cfg['merkleRoot'],cfg['feeRecipient'],
                        cfg['allowedPayersHash'],5*10**16,1,self.manifest['review_hash'])
        commitment = '0x'+keccak256(bytes.fromhex(encoded[2:])).hex()
        emit(26, 'seadrop_mint', 'MintConfigurationReviewed(uint64,bytes32,bytes32)',
             data=words(1,commitment,self.manifest['review_hash']))
        for i in range(6):
            emit(27+i, 'seadrop_mint', 'SeaDropConfigurationChanging(uint64)', data=word(i+2))
            if i == 0:
                emit(27, 'seadrop', 'PublicDropUpdated(address,(uint80,uint48,uint48,uint16,uint16,bool))',
                     a['nft'], data=words(5*10**16,300,399,4,250,1), index=1)
            elif i == 1:
                emit(28, 'seadrop', 'AllowListUpdated(address,bytes32,bytes32,string[],string)',
                     a['nft'],0,self.manifest['allowlist_root'],data=words(64,96,0,0),index=1)
            elif i == 2:
                emit(29, 'seadrop', 'CreatorPayoutAddressUpdated(address,address)', a['nft'],102,index=1)
            elif i == 3:
                emit(30, 'seadrop', 'AllowedFeeRecipientUpdated(address,address,bool)', a['nft'],103,1,index=1)
            else:
                emit(27+i, 'seadrop', 'PayerUpdated(address,address,bool)', a['nft'],103+i,1,index=1)
        pin = self.base['contracts']['zzz']['runtime_keccak256']
        emit(33, 'activation_assets', 'ZZZIdentityConfigured(address,bytes32,bytes32)', a['zzz'], data=words(pin,7))
        emit(34, 'migration', 'ZZZConfigured(address,bytes32,bytes32)', a['zzz'], data=words(pin,8))
        emit(35, 'buyback', 'OperatingTradeLimitChanged(uint256,uint256)', data=words(50*10**18,20*10**18))
        emit(36, 'rebalance_confirmation', 'ConfirmationConfigured(uint32,uint32,uint64,bytes32)', 7,
             data=words(600,300,1))
        emit(37, 'rebalance_confirmation', 'ReferenceExitConfigured(bool,uint64,bytes32)', 8, data=words(0,2))
        emit(38, 'rebalance_confirmation', 'ConfirmationInvalidated(uint64)', data=word(3))
        emit(39, 'rebalance_confirmation', 'ReferenceExitConfigured(bool,uint64,bytes32)', 9, data=words(1,4))

    def call(self, method, params):
        self.wire.append(method)
        if method in ('eth_getLogs', 'eth_getTransactionByHash', 'eth_getTransactionReceipt'):
            return self.logs.call(method, params)
        if method == 'eth_getBlockByNumber' and params[0] not in self.rpc.headers:
            return self.logs.call(method, params)
        if method == 'eth_getBlockByNumber' and params[0] == '0x32' and self.rpc.reorg and self.rpc.head_reads == 8:
            return dict(self.rpc.call(method, params), hash=word(99))
        return self.rpc.call(method, params)

    def execute(self):
        return observer['observe_preseal'](self.plan, self.manifest, self.source, self)

    def royalty_log(self, index, topic, *args, data):
        row = dict(self.logs.extra_events[-1], address=self.a['royalty_rewards'],
                   topics=[signature(topic), *map(word,args)], logIndex=hex(index), data=data)
        self.logs.extra_events.append(row)
        self.plan['module_history']['events'].append(deepcopy(row))

    def test_full_royalty_capacity_split_across_original_four_passes(self):
        ledger = self.a['royalty_rewards']
        self.royalty_log(1,'AssetCapacityIncreased(uint8,bytes32)',data=words(64,7))
        for i in range(1,65):
            self.royalty_log(1+i,'AssetAdded(address,uint256)',8000+i,data=word(17*i))
            self.rpc.rows[ledger,calldata('assets(uint256)',i)] = word(8000+i)
        self.rpc.rows[ledger,calldata('assetCount()')] = word(65)
        self.rpc.rows[ledger,calldata('assetCapacity()')] = word(64)
        result = self.execute()
        self.assertEqual((result['passes'],result['royalty_inventory_count'],result['instance_count']),(4,65,39))
        self.assertFalse(result['sealing_authorized'])
        self.assertLessEqual(max(result['sale_and_control_getters'], result['binding_getters'])+
                             result['runtime_count']+8,256)

    def test_duplicate_native_and_premature_expansion_are_rejected(self):
        self.royalty_log(1,'AssetAdded(address,uint256)',0,data=word(123))
        with self.assertRaises(ValueError):
            self.execute()
        self.assertFalse(self.wire)
        events = self.plan['module_history']['events']
        row = events.pop()
        for i in range(1,18):
            events.append(dict(row,topics=[row['topics'][0],word(i)],logIndex=hex(i)))
        events.append(dict(row,topics=[signature('AssetCapacityIncreased(uint8,bytes32)')],
                           logIndex='0x12',data=words(64,7)))
        with self.assertRaisesRegex(ValueError,'royalty asset history'):
            review.royalty_inventory(events, self.a['royalty_rewards'])

    def test_inconsistent_last_erc20_and_count_are_not_accepted(self):
        ledger = self.a['royalty_rewards']
        self.royalty_log(1,'AssetAdded(address,uint256)',8001,data=word(123))
        key = ledger,calldata('assets(uint256)',1)
        self.rpc.rows[key] = word(8002)
        with self.assertRaisesRegex(ValueError,'assets'):
            self.execute()
        self.rpc.rows[key] = word(8001)
        with self.assertRaisesRegex(ValueError,'royalty assetCount'):
            self.execute()

    def test_authority_and_module_histories_must_agree_on_shared_block(self):
        access = self.plan['authority_history']['events']
        modules = self.plan['module_history']['events']
        row = dict(modules[-1],logIndex='0x1',address=self.a['access'])
        review.consistent_history(access+[row],modules)
        for delta in [dict(logIndex='0x0'),dict(blockHash=word(77)),dict(transactionHash=word(88)),
                      dict(transactionIndex='0x1'),dict(transactionHash=access[0]['transactionHash'])]:
            with self.subTest(delta=delta),self.assertRaisesRegex(ValueError,'conflicting history'):
                review.consistent_history(access+[dict(row,**delta)],modules)

    def test_graph_policy_and_both_creation_histories_compose(self):
        proof = self.execute()
        self.assertEqual((proof['instance_count'],proof['module_count'],proof['runtime_count']), (39,16,46))
        self.assertEqual(proof['upstream_updates'],6)
        self.assertEqual(self.logs.scans,[(1,50)]*3)
        self.assertEqual(self.wire.count('eth_getTransactionByHash'),1)
        self.assertEqual(self.rpc.head_reads,8)
        self.assertEqual(self.wire.count('eth_getCode'), 46*2+1)
        self.assertEqual(proof['access_event_count'],20)
        self.assertEqual(proof['module_event_count'],27)
        self.assertEqual(proof['sampling_revision'],4)
        for key in ('full_inventory_verified','external_dependency_powers_verified','market_configuration_verified',
                    'production_approved','ready_for_submission','opensea_accepted','sealing_authorized'):
            self.assertIs(proof[key],False)
        for key in ('binding_graph_matched','protocol_policy_history_matched','access_permission_history_matched',
                    'seadrop_permission_history_matched','module_event_history_matched'):
            self.assertIs(proof[key],True)
        for role, sig, _ in review.control_reads(self.plan):
            self.assertIn(sig,[f['name']+'()' for f in self.fixture.graph_abi[role]
                               if f.get('type')=='function' and not f['inputs']])

    def test_cli_template_exclusive_no_rpc_or_overwrite(self):
        with tempfile.TemporaryDirectory() as folder, redirect_stderr(io.StringIO()), \
                patch.dict(observer['main'].__globals__,Rpc=None):
            path = Path(folder)/'empty.json'
            cli = observer['main']
            args = ['--template','--preseal','--output',str(path)]
            self.assertEqual(cli(args),0)
            self.assertEqual(json.loads(path.read_bytes()),observer['preseal_template']())
            path.write_bytes(b'preserve')
            self.assertEqual(cli(args),1)
            self.assertEqual(cli(args+['--with-policy']),1)
            self.assertEqual(path.read_bytes(),b'preserve')

    def test_offline_filters_derive_coverage_and_never_ask_the_review_provider(self):
        with tempfile.TemporaryDirectory() as folder, redirect_stderr(io.StringIO()), \
                patch.dict(observer['main'].__globals__,Rpc=None):
            root = Path(folder)
            (root/'input').write_text(json.dumps(self.plan['bindings_plan']))
            (root/'manifest').write_text(json.dumps(self.manifest))
            args = ['--history-filters','--input',str(root/'input'),'--source-capsule',str(self.source),
                    '--manifest',str(root/'manifest'),'--output',str(root/'result')]
            cli = observer['main']
            self.assertEqual(cli(args+['--rpc-env','POPL_READ_RPC']),1)
            self.assertEqual(cli(args+['--template']),1)
            self.assertEqual(cli(args),0)
            result = json.loads((root/'result').read_bytes())
            self.assertEqual(result['authority_history'],[{'address':self.a['access']}])
            rest, upstream = result['module_history']
            self.assertEqual(set(rest['address']),{self.a[r] for r in observer['INSTANCES'] if r!='access'})
            self.assertEqual(upstream,dict(address=self.a['seadrop'],topics=[None,word(self.a['nft'])]))
            self.assertIn(signature('ZZZIdentityConfigured(address,bytes32,bytes32)'),rest['topics'][0])
            self.assertNotIn(signature('ApprovalForAll(address,address,bool)'),rest['topics'][0])
            self.assertFalse(result['history_verified'] or result['sealing_authorized'])

    def test_closure_and_deadline_required_without_rpc(self):
        for key in ('mint_end_revision','mint_paused','protocol_paused'):
            with self.subTest(key=key):
                bad = deepcopy(self.plan)
                bad['bindings_plan']['policy_plan'][key] = 0 if key.endswith('revision') else False
                with self.assertRaises(ValueError):
                    review.control_reads(bad)
        self.plan['buyback']['operating_usd_18'] = str(51*10**18)
        with self.assertRaises(ValueError):
            review.control_reads(self.plan)
        self.assertEqual(self.wire,[])

    def test_extra_receipt_rejected_even_with_unchanged_final_grants(self):
        self.plan['module_history']['events'].pop()
        with self.assertRaisesRegex(ValueError,'scan'):
            self.execute()

    def test_matching_logs_cannot_substitute_another_payer_or_recipient(self):
        section = self.plan['module_history']
        def check():
            self.logs.extra_events = deepcopy(section['events'])
            return review._history_module_pass(self.logs_reader(), self.plan, self.a, self.manifest,
                                               review.module_queries(self.build,self.a,observer['INSTANCES']),
                                               dict(access_history_start=1))
        payer = next(e for e in section['events'] if e['blockNumber'] == hex(32)
                     and e['address'] == self.a['seadrop'])
        payer['topics'][2] = word(109)
        with self.assertRaisesRegex(ValueError,'SeaDrop final'):
            check()
        payer['topics'][2] = word(108)
        section['initial_mint_recipient'] = fixtures.addr(109)
        with self.assertRaisesRegex(ValueError,'sale state|commitment'):
            check()

    def test_mint_commitment_uses_local_revision_even_when_upstream_changes_later(self):
        rows = self.plan['module_history']['events']
        row = next(r for r in rows if r['blockNumber'] == hex(26))
        self.assertEqual(review._mint_events(rows,self.a,self.base,self.manifest),6)
        for invalid in (word(90), review.mint_commitments(self.a, self.manifest, 7)[0]):
            with self.subTest(commitment=invalid):
                row['data'] = words(1,invalid,self.manifest['review_hash'])
                with self.assertRaisesRegex(ValueError, 'mint event commitment'):
                    review._mint_events(rows,self.a,self.base,self.manifest)

    def test_canonical_uri_event_offsets_lengths_and_padding(self):
        # ABI ([b'a', b'bc'], b'd') using offsets relative to the array tail.
        a, bc, d = (int.from_bytes(x.ljust(32,b'\0'),'big') for x in (b'a',b'bc',b'd'))
        good = [64,288,2,64,128,1,a,2,bc,1,d]
        review._uri_data({'data':words(*good)},allowlist=True)
        review._uri_data({'data':words(32,0)},allowlist=False)
        for i,bad in ((0,32),(1,256),(2,2**256-1),(3,96),(4,64),(5,1000),(6,a+1),(9,33)):
            with self.subTest(word=i):
                wrong = good.copy()
                wrong[i] = bad
                with self.assertRaisesRegex(ValueError,'URI'):
                    review._uri_data({'data':words(*wrong)},allowlist=True)
        for data in ('0x',words(0,0),words(32,0,0),words(32,1,a+1)):
            with self.assertRaisesRegex(ValueError,'URI'):
                review._uri_data({'data':data},allowlist=False)

    def test_superseded_public_terms_and_malformed_proof_metadata_are_checked(self):
        rows = self.plan['module_history']['events']
        events = [r for r in rows if r['address'] == self.a['seadrop']]
        extra = deepcopy(events[0])
        extra['data'] = words(1,1,1,1,1,2)
        with self.assertRaisesRegex(ValueError, 'noncanonical public sale'):
            review._market_events([extra]+events,self.a,self.manifest)
        events[1]['data'] = words(64,96,0,0,0)
        with self.assertRaisesRegex(ValueError, 'trailing URI'):
            review._mint_events(rows,self.a,self.base,self.manifest)

    def test_control_history_refuses_wrong_debt_asset_limits_and_control_revisions(self):
        events = self.plan['module_history']['events']
        for n, data, message in [(33, words(0,7), 'ZZZ code'), (34, words(42,0), 'ZZZ code'),
                                 (35, words(51*10**18,20*10**18), 'buyback operating'),
                                 (36, words(600,0,1), 'sampling policy'), (37,words(0,1), 'revision'),
                                 (39, words(0,4), 'sampling policy')]:
            with self.subTest(height=n):
                by_address = review.defaultdict(list)
                for event in events:
                    row = dict(event, data=data) if event['blockNumber'] == hex(n) else event
                    by_address[row['address']].append(row)
                with self.assertRaisesRegex(ValueError,message):
                    review._control_events(self.logs_reader(), self.plan, self.a, by_address)
        self.rpc.rows[self.a['rebalance_confirmation'],calldata('referenceReviewHash()')] = word(6)
        with self.assertRaisesRegex(ValueError,'sampling commitment'):
            self.execute()

    def logs_reader(self):
        reader = review.HistoryReader(self,self.base)
        reader.anchor()
        return reader

    def test_final_pass_ends_before_team_and_cannot_regress(self):
        before = dict(number=51,timestamp=80,hash=word(1))
        for changed in [dict(timestamp=100),dict(hash=word(2)),dict(number=50),dict(timestamp=79)]:
            with self.assertRaises(ValueError):
                review._next_head(before,dict(before,**changed),100)
        self.rpc.reorg = True
        with self.assertRaisesRegex(ValueError,'anchor changed'):
            self.execute()

    def test_mismatch_refuses_at_control_and_at_last_deployed_child(self):
        self.rpc.rows[self.a['rebalance_confirmation'],calldata('maxObservationGap()')] = word(0)
        with self.assertRaisesRegex(ValueError,'maxObservationGap'):
            self.execute()
        self.rpc.rows[self.a['rebalance_confirmation'],calldata('maxObservationGap()')] = word(300)
        self.rpc.code[self.a['royalty_data_part1']] = '0x01'
        with self.assertRaisesRegex(ValueError,'royalty_data_part1'):
            self.execute()
