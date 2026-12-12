"""Source-bound V12 sale observations with an injected canonical RPC."""
from contextlib import redirect_stdout
from copy import deepcopy
import io
from pathlib import Path
import runpy
import tempfile
import unittest

from zzz_ops import deployment_plan as D, opensea_drop as drop
from zzz_ops.abi import calldata, keccak256


readback = runpy.run_path(str(D.ROOT / 'scripts/observe-fixed-artwork-mint.py'))


def addr(i):
    return '0x' + f'{i:040x}'


def digest(raw):
    return '0x' + keccak256(raw).hex()


class Snapshot:
    def __init__(self, plan, manifest):
        self.by_role = {k: v['address'] for k, v in plan['contracts'].items()}
        self.by_role['seadrop'] = D.SEADROP
        self.code = {a: '0x' + role.encode().hex() for role, a in self.by_role.items()}
        root = D.ROOT / 'reports/opensea-integration-20261109/official-seadrop/derived'
        self.code[D.SEADROP] = '0x' + (root / 'deployed-runtime.hex').read_text().strip().removeprefix('0x')
        self.rows = {(self.by_role[role], data): result for role, _, data, result
                     in readback['expected'](plan, manifest, self.by_role)}
        self.anchor = dict(blockHash=plan['observed_block']['hash'], requireCanonical=True)
        self.headers = {'0x0': (0, plan['genesis_hash'], 1), '0xa': (10, self.anchor['blockHash'], 50),
                        'latest': (12, '0x' + '66'*32, 60)}
        self.reorg = False
        self.head_reads = 0

    def call(self, method, params):
        if method == 'eth_chainId':
            return hex(4663)
        if method == 'eth_getBlockByNumber':
            tag, full = params
            if full is not False:
                raise AssertionError
            n, block_hash, stamp = self.headers[tag]
            if tag == 'latest':
                self.head_reads += 1
            if tag == '0xa' and self.reorg and self.head_reads > 1:
                block_hash = '0x' + 'aa'*32
            return dict(number=hex(n), hash=block_hash, timestamp=hex(stamp))
        if params[1:] != [self.anchor]:
            raise AssertionError('All state reads must use the same canonical hash')
        if method == 'eth_getCode':
            return self.code[params[0]]
        if method != 'eth_call' or set(params[0]) != {'to', 'data', 'gas'} or int(params[0]['gas'], 16) != 1000000:
            raise AssertionError('Only bounded reads allowed')
        return self.rows[params[0]['to'], params[0]['data']]


class V12Observation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.source = Path(tmp.name) / 'source'
        assemble = runpy.run_path(str(D.ROOT / 'scripts/prepare-fixed-artwork-source.py'))
        with redirect_stdout(io.StringIO()):
            if assemble['main'](['--output', str(cls.source)]):
                raise RuntimeError('Source capsule unavailable')
        cls.plan = p = readback['template']()
        for i, (role, record) in enumerate(p['contracts'].items(), 1):
            record.update(address=addr(i), runtime_keccak256=digest(role.encode()))
        p.update(genesis_hash='0x'+'11'*32, minimum_confirmations=2, bootstrap=addr(100),
                 governance=addr(101), mint_paused=True, protocol_paused=False, content_uri='ar://'+'A'*43+'/test/',
                 observed_block=dict(number=10, hash='0x'+'33'*32, timestamp=50),
                 sale_revision=2, helper_revision=7, mint_end_revision=1)
        cls.manifest = drop.prepare(dict(
            schema=1, chain_id='4663', nft_contract=p['contracts']['nft']['address'],
            seadrop=D.SEADROP, seadrop_runtime_keccak256=D.SEADROP_HASH,
            creator_payout_address=addr(102), fee_bps='250', fee_recipient=addr(103),
            mint_price_wei='50000000000000000', public_wallet_limit='4', max_batch='4',
            allowed_payers=[addr(107), addr(108)], team=[dict(address=addr(105), quantity='20')],
            allowlist=[addr(106)], team_window=dict(start='100', end='199'),
            allowlist_window=dict(start='200', end='299'), public_window=dict(start='300', end='399'),
            release_unused_team_to_public=False, review_notes_sha256='3'*64,
            source_sha256=drop.source_identity(source_capsule=cls.source)), source_capsule=cls.source)
        p['manifest_review_hash'] = cls.manifest['review_hash']

    def run_read(self, rpc, plan=None):
        return readback['observe'](plan or self.plan, self.manifest, self.source, rpc)

    def operating_plan(self):
        contracts = deepcopy(self.plan['contracts'])
        for i, role in enumerate(readback['LP_ROLES'], 20):
            target = D.NATIVE['zzz'] if role == 'zzz' else addr(i)
            contracts[role] = dict(address=target, runtime_keccak256=digest(role.encode()))
        return dict(self.plan, schema=2, contracts=contracts, lp_rewards=dict(
            keeper=addr(202), converter_enabled=False, conversion_loss_bps='100', zzz_decimals='18'),
            policy2=dict(
            configuration_hash='0x'+'88'*32, configuration_revision='4', royalty_balance_gas='51000',
            entry=dict(minimum_activation_usd_18=str(105*10**18), minimum_growth_usd_18=str(5*10**18),
                       maximum_idle_bps='600', revision='2'),
            maintenance=dict(maximum_idle_bps='500', revision='1'),
            gas=dict(payout_gas='180000', source_call_gas='500000', royalty_sync_gas='1000000', revision='2'),
            metadata=dict(enhanced_usd_18=str(1100*10**18), singularity_usd_18=str(10000*10**18), revision='2')))

    def operating_rpc(self):
        # Build the additional responses without calling the new expectations.
        rpc = Snapshot(self.plan, self.manifest)
        target = rpc.by_role['protocol_policy']
        address_word = int(target, 16).to_bytes(32, 'big')
        for domain, values in (
            ('entry', (105*10**18, 5*10**18, 600, 2)), ('maintenance', (500, 1)),
            ('gas', (180000, 500000, 1000000, 2)), ('metadata', (1100*10**18, 10000*10**18, 2)),
        ):
            raw = b''.join(v.to_bytes(32, 'big') for v in values)
            rpc.rows[target, calldata(domain+'Policy()')] = '0x'+raw.hex()
            rpc.rows[target, calldata(domain+'Fingerprint()')] = digest(address_word + raw)
        for sig, value in (('payoutGas()', 180000), ('sourceCallGas()', 500000), ('royaltySyncGas()', 1000000),
                           ('royaltyBalanceGas()', 51000), ('configurationRevision()', 4)):
            rpc.rows[target, calldata(sig)] = '0x'+value.to_bytes(32, 'big').hex()
        rpc.rows[target, calldata('configurationHash()')] = '0x'+'88'*32
        # Use the actual public getter signatures and raw ABI words independently
        # of the observer's LP call builder and its module identifier map.
        plan = self.operating_plan()
        a = rpc.by_role
        for role in readback['LP_ROLES']:
            a[role] = plan['contracts'][role]['address']
            rpc.code[a[role]] = '0x'+role.encode().hex()

        def getter(role, signature, result, *args):
            raw = keccak256(signature.encode())[:4] + b''.join(v.to_bytes(32, 'big') for v in args)
            value = int(result,16) if isinstance(result,str) else result
            rpc.rows[a[role], '0x'+raw.hex()] = '0x'+value.to_bytes(32,'big').hex()
        getter('access','keepers(address)',1,202)
        getter('access','keeperAuthorized(address)',0,202)
        getter('access','canConfigure(address)',0,101)
        for role, name in (('pools','ZZZPoolRegistry'), ('rewards','ZZZRewards'),
                           ('buyback','ZZZBuyback'), ('migration','ZZZMigration')):
            module = int(digest(name.encode()),16)
            getter('access','module(bytes32)',a[role],module)
            getter('access','moduleAuthorized(bytes32,address)',0,module,int(a[role],16))
        for role in ('pools','rewards','buyback','migration','activation_assets_factory',
                     'activation_assets','lp_converter','rewards_canonical'):
            getter(role,'access()',a['access'])
        getter('access','activationAssetsFactory()',a['activation_assets_factory'])
        getter('activation_assets_factory','assetsOf(address)',a['activation_assets'],int(a['pools'],16))
        getter('pools','activationAssets()',a['activation_assets'])
        getter('activation_assets','registry()',a['pools'])
        getter('activation_assets','zzz()',a['zzz'])
        getter('buyback','zzz()',a['zzz'])
        getter('migration','currentZZZ()',a['zzz'])
        getter('migration','zzzCodeHash()',digest(b'zzz'))
        getter('zzz','decimals()',18)
        getter('rewards','LP_ALLOCATION_VERSION()',1)
        getter('rewards','MAX_ASSETS()',2)
        getter('rewards','canonicalModule()',a['rewards_canonical'])
        getter('canonical','moduleAt(uint8)',a['rewards_canonical'],3)
        getter('rewards_canonical','rewards()',a['rewards'])
        getter('rewards','assetCount()',2)
        getter('rewards','assets(uint256)',0,0)
        getter('rewards','assets(uint256)',a['zzz'],1)
        getter('rewards','isAsset(address)',1,0)
        getter('rewards','isAsset(address)',1,int(a['zzz'],16))
        getter('rewards','converter()',a['lp_converter'])
        getter('lp_converter','ledger()',a['rewards'])
        getter('lp_converter','wrapper()',0)
        getter('lp_converter','v4Executor()',a['lp_v4_executor'])
        getter('lp_v4_executor','parent()',a['lp_converter'])
        getter('lp_converter','enabled()',0)
        getter('lp_converter','conversionLossBps()',100)
        getter('zzz','allowance(address,address)',0,int(a['rewards'],16),int(a['lp_converter'],16))
        return rpc

    def test_policy2_snapshot_matches_at_one_anchor_without_live_admission(self):
        rpc = self.operating_rpc()
        result = readback['observe'](self.operating_plan(), self.manifest, self.source, rpc, with_policy=True)
        self.assertEqual(result['schema'], 2)
        self.assertEqual(result['protocol_policy_version'], 2)
        self.assertEqual(result['scope'], 'unsealed_v12_configured_sale_policy_and_lp_bindings_only')
        self.assertTrue(result['policy_snapshot_matched'])
        self.assertTrue(result['lp_reward_bindings_matched'])
        self.assertEqual(result['runtime_count'], 19)
        self.assertEqual(result['configuration_revision'], '4')
        self.assertEqual(result['getter_count'], len(rpc.rows))
        self.assertFalse(any(result[k] for k in ('full_inventory_verified', 'production_approved',
                                                 'configuration_history_verified', 'sealing_authorized',
                                                 'lp_conversion_routes_verified', 'keeper_service_approved',
                                                 'ready_for_submission', 'opensea_accepted')))

    def test_policy2_template_and_downgrade_refusal(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/'new.json'
            self.assertEqual(readback['main'](['--template','--with-policy','--output',str(path)]), 0)
            skeleton = drop.decode(path.read_bytes())
            self.assertEqual(skeleton['schema'], 2)
            self.assertEqual(skeleton['lp_rewards'], dict.fromkeys(self.operating_plan()['lp_rewards']))
            self.assertEqual(set(skeleton['contracts']),set(self.operating_plan()['contracts']))
            expected = self.operating_plan()['policy2']
            self.assertEqual(skeleton['policy2'], {k:dict.fromkeys(v) if isinstance(v,dict) else None
                                                   for k,v in expected.items()})
        for plan, flag in ((self.plan, True), (self.operating_plan(), False),
                           (dict(self.operating_plan(), schema=1), True)):
            with self.assertRaises(ValueError):
                readback['observe'](plan, self.manifest, self.source, None, with_policy=flag)

    def test_policy2_refuses_wrong_revision_or_unreviewed_terms(self):
        for domain, key, value in (
            ('entry','maximum_idle_bps','4001'), ('entry','minimum_activation_usd_18',str(1<<128)),
            ('entry','minimum_growth_usd_18',str(106*10**18)), ('entry','revision',True),
            ('gas','payout_gas','99999'), ('gas','revision','1'),
            ('maintenance','revision','0'), ('metadata','enhanced_usd_18',str(10000*10**18)),
            (None,'configuration_revision','3'), (None,'royalty_balance_gas','1000001'),
            (None,'configuration_hash','0x'+'00'*32), (None,'royalty_balance_gas','051000'),
            (None,'vrf_revision','1')):
            with self.subTest(domain=domain, field=key, bad=value):
                plan = self.operating_plan()
                section = plan['policy2']
                (section[domain] if domain else section)[key] = value
                with self.assertRaises(ValueError):
                    readback['policy_terms'](plan)

    def test_sale_only_still_refuses_known_role_collisions(self):
        # A fee is nonzero in this manifest. Dropping LP checks cannot
        # turn a known protocol child into a viable fee recipient.
        fee = self.manifest['request']['fee_recipient']
        for role, value in (('metadata_renderer', fee), ('vault', D.NATIVE['pool_manager']),
                            ('bootstrap', D.NATIVE['zzz']), ('governance', D.NATIVE['permit2'])):
            p = deepcopy(self.plan)
            if role in p['contracts']:
                p['contracts'][role]['address'] = value
            else:
                p[role] = value
            with self.subTest(role=role), self.assertRaisesRegex(ValueError, 'collision'):
                readback['validate'](p,self.manifest,self.source)

    def test_policy2_refuses_child_and_external_payment_collisions(self):
        for field, role in (('creator_payout_address','royalty_rewards'), ('fee_recipient','royalty_rewards'),
                            ('fee_recipient','metadata_renderer'),('fee_recipient','lp_v4_executor'),
                            ('creator_payout_address','rewards')):
            with self.subTest(field=field, role=role):
                plan = deepcopy(self.operating_plan())
                plan['contracts'][role]['address'] = self.manifest['request'][field]
                with self.assertRaisesRegex(ValueError,'collision|sale identity'):
                    readback['observe'](plan, self.manifest, self.source, None, with_policy=True)
        for role in ('bootstrap','governance'):
            plan = dict(self.operating_plan(), **{role:D.NATIVE['pool_manager']})
            with self.assertRaisesRegex(ValueError,'authority collision'):
                readback['observe'](plan, self.manifest, self.source, None, with_policy=True)
        shared = self.manifest['request']['creator_payout_address']
        plan = dict(self.operating_plan(), governance=shared, bootstrap=shared)
        readback['validate'](plan, self.manifest, self.source, with_policy=True)

    def test_lp_refuses_missing_or_mixed_plan_and_bad_keeper(self):
        for issue in ('missing','hash','token','runtime','keeper','enabled','loss','decimals'):
            with self.subTest(issue=issue):
                plan = self.operating_plan()
                contracts = plan['contracts']
                if issue=='missing': del contracts['lp_converter']
                if issue=='hash': del contracts['lp_v4_executor']['runtime_keccak256']
                if issue=='token': contracts['zzz']['address']=addr(903)
                if issue=='runtime': contracts['rewards_canonical']['runtime_keccak256']=digest(b'wrong')
                if issue=='keeper': plan['lp_rewards']['keeper']=contracts['rewards']['address']
                if issue=='enabled': plan['lp_rewards']['converter_enabled']=0
                if issue=='loss': plan['lp_rewards']['conversion_loss_bps']='1001'
                if issue=='decimals': plan['lp_rewards']['zzz_decimals']='19'
                with self.assertRaises(ValueError):
                    readback['observe'](plan, self.manifest, self.source,
                                        self.operating_rpc() if issue=='runtime' else None, with_policy=True)

    def test_initial_zero_end_stays_interim_even_with_lp_bindings(self):
        rpc = self.operating_rpc()
        plan = dict(self.operating_plan(), mint_end_revision=0)
        for sig in ('mintEnd()', 'mintEndRevision()', 'royaltiesOpenAt()'):
            rpc.rows[rpc.by_role['royalty_rewards'], calldata(sig)] = '0x'+'00'*32
        result = readback['observe'](plan, self.manifest, self.source, rpc, with_policy=True)
        self.assertTrue(result['interim_without_deadline'])
        self.assertFalse(result['mint_end_set'] or result['ready_for_submission'] or result['sealing_authorized'])
        rpc.rows[rpc.by_role['canonical'], calldata('moduleAt(uint8)',3)] = '0x'+'00'*32
        with self.assertRaisesRegex(ValueError, 'canonical.moduleAt'):
            readback['observe'](plan, self.manifest, self.source, rpc, with_policy=True)

    def test_lp_listing_parentage_permissions_and_allowance(self):
        rpc = self.operating_rpc()
        a = rpc.by_role
        for role, sig, args in (
            ('rewards','assetCount()',()), ('rewards','assets(uint256)',(1,)),
            ('rewards','isAsset(address)',(a['zzz'],)), ('rewards','converter()',()),
            ('lp_converter','ledger()',()), ('lp_converter','access()',()),
            ('lp_v4_executor','parent()',()), ('migration','zzzCodeHash()',()),
            ('activation_assets','zzz()',()), ('access','keeperAuthorized(address)',(addr(202),)),
            ('zzz','allowance(address,address)',(a['rewards'],a['lp_converter']))):
            key = a[role], calldata(sig,*args)
            raw = rpc.rows[key]
            with self.subTest(role=role, signature=sig):
                rpc.rows[key] = '0x'+format(int(raw,16)^1,'064x')
                with self.assertRaisesRegex(ValueError, role+'.'+sig.split('(')[0]):
                    readback['observe'](self.operating_plan(), self.manifest, self.source, rpc, with_policy=True)
                rpc.rows[key] = raw

    def test_policy2_refuses_same_block_mismatch_before_success(self):
        rpc = self.operating_rpc()
        target = rpc.by_role['protocol_policy']
        for sig in ('gasFingerprint()', 'royaltyBalanceGas()', 'payoutGas()', 'entryPolicy()',
                    'configurationHash()', 'configurationRevision()'):
            key = target, calldata(sig)
            raw = rpc.rows[key]
            with self.subTest(signature=sig):
                rpc.rows[key] = '0x'+format(int(raw,16)^1, f'0{len(raw)-2}x')
                with self.assertRaisesRegex(ValueError, 'protocol_policy.'+sig.split('(')[0]):
                    readback['observe'](self.operating_plan(), self.manifest, self.source, rpc, with_policy=True)
                rpc.rows[key] = raw

    def test_exact_pins_sale_and_royalty_deadline_without_approval(self):
        for revision in (0, 1):
            plan = dict(self.plan, mint_end_revision=revision)
            rpc = Snapshot(plan, self.manifest)
            key = D.SEADROP, calldata('getPayers(address)', rpc.by_role['nft'])
            data = rpc.rows[key]
            rpc.rows[key] = data[:-128] + data[-64:] + data[-128:-64]
            result = self.run_read(rpc, plan)
            self.assertEqual(result['runtime_count'], 9)
            self.assertEqual(result['getter_count'], len(rpc.rows))
            self.assertIs(result['mint_end_set'], bool(revision))
            self.assertIs(result['interim_without_deadline'], not bool(revision))
            self.assertTrue(result['mint_paused'])
            self.assertFalse(result['protocol_paused'])
            self.assertFalse(any(result[k] for k in ('full_inventory_verified','production_approved',
                                                     'sealing_authorized','ready_for_submission','opensea_accepted')))
            for role, sig, val in (('royalty_rewards','royaltiesOpenAt()',3999 if revision else 0),
                                   ('nft','MINT_ARTWORK_PROFILE()',3), ('protocol_policy','PROTOCOL_POLICY_VERSION()',2)):
                self.assertEqual(int(rpc.rows[rpc.by_role[role],calldata(sig)],16), val)

    def graph(self, *, feed=False):
        plan = readback['bindings_template']()
        plan.update(policy_plan=self.operating_plan(), guardian=addr(203),
                    sequencer=dict(address=addr(204) if feed else D.ZERO,
                                   runtime_keccak256=digest(b'sequencer') if feed else None))
        raw = self.royalty_code
        code = {'royalty_data_part0':b'\x5f\x5f\xfd'+raw[:24573],
                'royalty_data_part1':b'\x5f\x5f\xfd'+raw[24573:]}
        rpc = self.operating_rpc()
        if feed:
            rpc.by_role['sequencer'] = addr(204)
            rpc.code[addr(204)] = '0x'+b'sequencer'.hex()
        for i, (role, record) in enumerate(plan['contracts'].items(), 500):
            value = code.get(role, role.encode())
            target = D.NATIVE.get(role, addr(i))
            record.update(address=target, runtime_keccak256=digest(value))
            rpc.by_role[role] = target
            rpc.code[target] = '0x'+value.hex()
        calls = readback['binding_calls'](plan, rpc.by_role, raw)
        for role, sig, data, result in calls:
            rpc.rows.setdefault((rpc.by_role[role], data), result)
        return plan, rpc, calls

    @classmethod
    def binding_build(cls):
        if not hasattr(cls, 'royalty_code'):
            build = D.Artifacts(build_profile=D.FIXED_ARTWORK_BUILD_PROFILE, source_capsule=cls.source)
            cls.royalty_code = bytes.fromhex(build.contract('ZZZRoyaltyRewards')[1]['evm']['bytecode']['object'])
            cls.graph_abi = {role:build.contract(name)[1]['abi'] for role, name,*_ in D.TOP + D.INTERNAL}
            interfaces = build.output['contracts']['src/interfaces/IZZZ.sol']
            for role, name in (('position_manager','IPositionManagerMinimal'),('state_view','IStateViewMinimal')):
                cls.graph_abi[role] = interfaces[name]['abi']

    def test_graph_abi_and_independent_module_set(self):
        self.binding_build()
        plan, rpc, calls = self.graph(feed=True)
        a = rpc.by_role
        self.assertEqual(len(a), 46)
        self.assertLessEqual(len(calls)+len(a)+8, 256)
        self.assertEqual(len({(r,d) for r,_,d,_ in calls}), len(calls))
        for role, signature, data, result in calls:
            matches = [f for f in self.graph_abi[role] if f.get('type')=='function' and
                       f['name']+'('+','.join(t['type'] for t in f['inputs'])+')' == signature]
            self.assertEqual(len(matches),1,(role,signature))
            self.assertIn(matches[0]['stateMutability'],('pure','view'))
            self.assertEqual(len(matches[0]['outputs']),1)
            self.assertEqual(len(result),66)
            self.assertEqual(data[:10], digest(signature.encode())[:10])
        # Every ID derives from the concrete implementation in the constructor
        # graph. Resolve ownership independently of the observer's MODULE_IDS.
        def check(role, sig, value, *args):
            expected = int(a[value],16) if isinstance(value,str) else value
            self.assertIn((role, sig, calldata(sig,*args), '0x'+f'{expected:064x}'), calls)
        for role, name, _ in D.TOP:
            if role in D.MODULES:
                check('access','module(bytes32)',role,digest(name.encode()))
        for i, role in enumerate(('nft_canonical','vault_canonical','membership',
                                  'rewards_canonical','royalty_rewards','fees_canonical')):
            check('canonical','moduleAt(uint8)',role,i)
        check('access','guardians(address)',1,plan['guardian'])
        check('access','keepers(address)',0,plan['guardian'])
        check('claim_router','royalties()','royalty_rewards')
        check('liquidity','executionStrategy()','lp_balance_math')
        check('lp_position_executor','liquidityManager()','liquidity')
        check('oracle','sequencerFeed()','sequencer')
        check('position_manager','permit2()','permit2')
        check('royalty_factory','royaltyCodeHash()',int(digest(self.royalty_code),16))

    def test_graph_only_links_companion_without_admission(self):
        self.binding_build()
        for feed in (False, True):
            plan, rpc, calls = self.graph(feed=feed)
            result = readback['observe_bindings'](plan, self.manifest, self.source, rpc)
            self.assertEqual(result['runtime_count'],45+feed)
            self.assertEqual(result['getter_count'],len(calls))
            self.assertEqual(result['instance_count'],39)
            self.assertEqual(result['module_count'],16)
            self.assertTrue(result['binding_graph_matched'])
            self.assertEqual(result['policy_plan_sha256'],D.sha(drop.canonical(plan['policy_plan'])))
            for key in ('prelaunch_snapshot_matched','complete_authority_history_verified','production_approved',
                        'full_inventory_verified','ready_for_submission','opensea_accepted','sealing_authorized'):
                self.assertIs(result[key], False)

    def test_graph_refuses_confused_roles_stale_pins_and_downgrade(self):
        self.binding_build()
        plan, rpc, _ = self.graph()
        child = rpc.by_role['migration_budget']
        for field, update in (
                ('guardian',child), ('guardian',addr(202)), ('schema',2),
                ('sequencer',dict(address=D.ZERO, runtime_keccak256=digest(b'sequence'))),
                ('sequencer',dict(address=child,runtime_keccak256=digest(b'sequence'))),
                ('contracts',{**plan['contracts'],'pool_manager':dict(address=addr(990),runtime_keccak256=digest(b'bad'))}),
                ('contracts',{**plan['contracts'],'royalty_data_part1':dict(address=addr(991),runtime_keccak256=digest(b'old'))})):
            with self.subTest(field=field), self.assertRaises(ValueError):
                readback['observe_bindings']({**plan,field:update}, self.manifest, self.source, rpc)
        self.assertEqual(rpc.head_reads,0)
        with self.assertRaises(ValueError):
            readback['observe'](plan,self.manifest,self.source,rpc,with_policy=True)

    def test_graph_rejects_bad_module_link_child_or_grant(self):
        self.binding_build()
        plan, rpc, _ = self.graph()
        for role, sig, args in (
                ('access','module(bytes32)',(digest(b'ZZZLiquidityManager'),)),
                ('access','guardians(address)',(addr(203),)),
                ('canonical','moduleAt(uint8)',(5,)),
                ('vault_canonical','originVault()',()),
                ('royalty_factory','part1CodeHash()',()),
                ('state_view','poolManager()',())):
            with self.subTest(role=role,sig=sig):
                key = (rpc.by_role[role], calldata(sig,*args))
                wrong = deepcopy(rpc)
                wrong.rows[key] = '0x'+'00'*32
                with self.assertRaises(readback['Mismatch']) as err:
                    readback['observe_bindings'](plan,self.manifest,self.source,wrong)
                self.assertEqual(str(err.exception),role+'.'+sig)
        rpc.reorg = True
        with self.assertRaisesRegex(ValueError,'anchor changed'):
            readback['observe_bindings'](plan,self.manifest,self.source,rpc)

    def test_actual_compiler_abi_contains_all_expected_reads(self):
        build = D.Artifacts(build_profile=D.FIXED_ARTWORK_BUILD_PROFILE, source_capsule=self.source)
        names = {role:name for role,name,_ in D.TOP}
        names.update({role:name for role,name,*_ in D.INTERNAL})
        abis = {role:build.contract(names[role])[1]['abi'] for role in
                self.operating_plan()['contracts'] if role!='zzz'}
        abis['zzz']=next(file['IERC20Metadata']['abi'] for file in build.output['contracts'].values()
                         if 'IERC20Metadata' in file)
        abis['seadrop']=build.output['contracts']['src/interfaces/IZZZSeaDrop.sol']['IZZZSeaDrop']['abi']
        rpc = self.operating_rpc()
        for role, signature, data, result in readback['expected'](self.operating_plan(),self.manifest,rpc.by_role):
            possible = [a for a in abis[role] if a.get('type')=='function' and
                        a['name']+'('+','.join(t['type'] for t in a['inputs'])+')' == signature]
            self.assertEqual(len(possible),1,(role,signature))
            self.assertIn(possible[0]['stateMutability'],('pure','view'))
            outputs=possible[0]['outputs']
            if not any(t['type'] in ('address[]','string') for t in outputs):
                words = sum(len(t['components']) if t['type']=='tuple' else 1 for t in outputs)
                self.assertEqual(len(result), 2+64*words, signature)

    def test_drift_reorg_expiry_and_duplicate_payers_refuse(self):
        for issue in ('runtime','royalty','reorg','start','mixed','payer','sale','manifest','sealed','pending','pause'):
            with self.subTest(issue=issue):
                p=deepcopy(self.plan)
                rpc=Snapshot(p,self.manifest)
                if issue=='runtime': rpc.code[rpc.by_role['canonical']]='0x01'
                if issue=='royalty': p['mint_end_revision']=0
                if issue=='reorg': rpc.reorg=True
                if issue=='start': rpc.headers['latest']=(12,'0x'+'66'*32,100)
                if issue=='mixed': p['build']=D.DEFAULT_BUILD_PROFILE
                if issue=='payer':
                    key=D.SEADROP,calldata('getPayers(address)',rpc.by_role['nft'])
                    rpc.rows[key]=rpc.rows[key][:-64]+f'{107:064x}'
                if issue=='sale': rpc.rows[D.SEADROP,calldata('getPublicDrop(address)',rpc.by_role['nft'])]='0x'+'00'*192
                if issue=='manifest': p['manifest_review_hash']='0x'+'55'*32
                if issue=='sealed': rpc.rows[rpc.by_role['access'],calldata('isSealed()')]='0x'+f'{1:064x}'
                if issue=='pending': rpc.rows[rpc.by_role['access'],calldata('pendingGovernance()')]='0x'+f'{99:064x}'
                if issue=='pause': p['protocol_paused']=True
                with self.assertRaises(ValueError):
                    self.run_read(rpc,p)
