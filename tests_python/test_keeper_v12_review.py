"""V12 LP diagnostics use a separate, read-only profile with no journal or submission."""
from pathlib import Path
import copy
import json
import unittest
from unittest.mock import patch

from keeper import recovery_bundle
from keeper.health import _health_profile_valid
from keeper.monitor import Keeper
from keeper.operation_review import review, ReadOnlyKeeper, _journal_bytes
from tests_python import test_keeper_execution_price as lp3
from tests_python.test_frontend_api import addr
from zzz_ops.abi import calldata, keccak256
from zzz_ops.protocol_policy import observe
from zzz_ops.rpc import RpcError


class FixedArtworkKeeperReview(unittest.TestCase):
    def setUp(self):
        rpc, cfg, replies = lp3.KeeperExecutionPriceTests.fixture(self)
        self.rpc, self.cfg, self.replies = rpc, cfg, replies
        self.path = Path(cfg['state_path'])
        cfg.update(protocol_policy_version=2, mint_artwork_profile=3, canonical_schema=12,
                   reviewed_for_live_use=False)
        for index, role in enumerate(('nft','canonical')):
            rpc.contracts[role] = addr(20000+index)
            cfg['code_hashes'][role] = rpc.pin
        for role, name in [('nft',b'ZZZNFT'),('vault',b'ZZZVault'),('fees',b'ZZZFeeController')]:
            self.put('access','module(bytes32)',int(rpc.contracts[role],16),'0x'+keccak256(name).hex())
        self.put('access','canonicalHandoff()',int(rpc.contracts['canonical'],16))
        self.put('protocol_policy','PROTOCOL_POLICY_VERSION()',2)
        for role in ('nft','canonical','vault','fees'):
            self.put(role,'access()',int(rpc.contracts['access'],16))
        self.put('nft','MINT_ARTWORK_PROFILE()',3)
        self.put('nft','artworkOrderHash()',0x971234fbc413a456b1c55820f805b7e4026206930c37c8bc7ef10a89353f3646)
        self.put('canonical','SCHEMA()',0x61728f911777740a684212aa54db48e62f571653c44f7dd18cdf5b550d780e81)

    def put(self,role,signature,value,*args):
        self.replies[self.rpc.contracts[role],calldata(signature,*args)] = f'{value:064x}'

    def inspect(self):
        with patch('keeper.monitor.time.time',return_value=self.rpc.now),patch('keeper.monitor.run_cast') as signer:
            result = review(self.cfg,[7],rpc=self.rpc)
            signer.assert_not_called()
        return result

    def test_pinned_policy_and_adjustment_status_without_writes(self):
        result = self.inspect()
        self.assertEqual('v12_read_only_no_journal',result['scope'])
        self.assertFalse(result['keeper_service_approved'] or result['journal']['available'])
        rows = {r['operation']: r for r in result['operations']}
        self.assertEqual(set(rows), {'harvest','rebalance','compound'})
        financial = rows['compound']['checks']['financial_limits']['value']
        idle = financial['post_deployment_idle_ceiling']
        self.assertEqual((2,1700,'captured_protocol_policy2'),(idle['policy']['version'],idle['bps'],idle['source']))
        self.assertEqual(['journal_unavailable'],rows['harvest']['reasons'])
        self.assertFalse(self.path.exists())
        k = ReadOnlyKeeper(self.cfg,rpc=self.rpc)
        with patch('keeper.monitor.time.time',return_value=self.rpc.now):
            self.assertEqual(2,k.rebalance_confirmation.status(7)['maintenance_policy']['version'])
            self.assertEqual(2,k._compound_policy_status(7)['maintenance_policy']['version'])

    def test_foreign_code_controller_policy_art_and_schema_fail_closed(self):
        for role, getter in [('nft','MINT_ARTWORK_PROFILE()'),('nft','artworkOrderHash()'),
                             ('protocol_policy','PROTOCOL_POLICY_VERSION()'),('canonical','SCHEMA()'),
                             ('canonical','access()'),('access','canonicalHandoff()')]:
            key = self.rpc.contracts[role],calldata(getter)
            old = self.replies[key]
            self.put(role,getter,int(old,16)^1)
            with self.subTest(role=role,getter=getter),self.assertRaises(RpcError):
                self.inspect()
            self.replies[key] = old
        self.cfg['code_hashes']['canonical']='0x'+'99'*32
        with self.assertRaises(RpcError): self.inspect()

    def test_policy2_is_explicit_and_maintenance_only(self):
        inputs = dict(policy=self.rpc.contracts['protocol_policy'],access=self.rpc.contracts['access'])
        for version,domain in [(1,'maintenance'),(True,'maintenance'),(2,'sale'),(2,'gas'),(2,'metadata')]:
            with self.subTest(version=version,domain=domain), self.assertRaises(ValueError):
                observe(self.rpc.read,**inputs,expected_version=version,domain=domain)
        self.put('protocol_policy','maintenanceFingerprint()',1)
        with self.assertRaisesRegex(ValueError,'fingerprint'):
            observe(self.rpc.read,**inputs,expected_version=2,domain='maintenance')

    def test_explicit_addresses_cannot_be_shadowed_by_contract_aliases(self):
        shadow = addr(42000)
        for role in ('protocol_policy','access'):
            self.cfg['contracts'][self.rpc.contracts[role]] = shadow
        original = self.rpc.call
        def guarded(method,params):
            if method == 'eth_call':
                self.assertNotEqual(shadow,params[0]['to'])
            return original(method,params)
        self.rpc.call = guarded
        result = self.inspect()
        compound = next(r for r in result['operations'] if r['operation']=='compound')
        idle = compound['checks']['financial_limits']['value']['post_deployment_idle_ceiling']
        self.assertEqual(self.rpc.contracts['protocol_policy'],idle['policy']['policy'])
        self.assertEqual(1700,idle['bps'])

    def test_empty_bucket_cannot_hide_unbound_vault_or_fees(self):
        self.replies[self.rpc.contracts['vault'],calldata('group(uint256)',7)] = '0'*512
        self.assertEqual(['not_needed']*3,[r['state'] for r in self.inspect()['operations']])
        for role,label in [('vault',b'ZZZVault'),('fees',b'ZZZFeeController')]:
            for key in [(self.rpc.contracts['access'],calldata('module(bytes32)','0x'+keccak256(label).hex())),
                        (self.rpc.contracts[role],calldata('access()'))]:
                old = self.replies[key]
                self.replies[key] = f'{int(old,16)^1:064x}'
                with self.subTest(role=role,key=key),self.assertRaises(RpcError):
                    self.inspect()
                self.replies[key] = old

    def test_legacy_journal_and_service_cannot_be_adopted(self):
        with self.assertRaises(ValueError): review(self.cfg,[7],rpc=self.rpc,simulate=True)
        for key,value in [('protocol_policy_version',1),('mint_artwork_profile',2),('canonical_schema',11),
                          ('execution_price_version',0),('reviewed_for_live_use',True)]:
            config = copy.deepcopy(self.cfg); config[key]=value
            with self.subTest(key=key):
                self.assertFalse(_health_profile_valid(config))
                with self.assertRaises(ValueError): Keeper(config,rpc=self.rpc)
                with self.assertRaises(ValueError): ReadOnlyKeeper(config,rpc=self.rpc)
        with self.assertRaises(ValueError): Keeper(self.cfg,live=True,rpc=self.rpc)
        self.path.write_bytes(b'unknown-journal')
        with self.assertRaisesRegex(ValueError,'cannot adopt'): self.inspect()
        self.assertEqual(b'unknown-journal',self.path.read_bytes())

    def test_review_journal_size_and_duplicate_fields_refused(self):
        self.path.write_bytes(b'{"pending":null,"pending":null}')
        with patch('keeper.operation_review.MAX_REVIEW_JOURNAL',16),self.assertRaises(ValueError):
            _journal_bytes(self.path)
        self.cfg.pop('mint_artwork_profile')
        self.cfg.pop('canonical_schema')
        self.cfg.update(protocol_policy_version=1)
        with self.assertRaisesRegex(ValueError,'Duplicate JSON state field'): self.inspect()

    def test_backup_cannot_downgrade_either_fixed_artwork_marker(self):
        cfg = copy.deepcopy(self.cfg)
        cfg.pop('mint_artwork_profile')
        cfg.pop('canonical_schema')
        cfg.update(protocol_policy_version=1)
        path = self.path.with_name('offline-config.json')
        def verify(config):
            path.write_text(json.dumps(config),encoding='utf-8')
            return recovery_bundle._configuration(path, recovery_bundle._Budget(5, 1_048_576))[-1]
        self.assertEqual(1,verify(cfg)['protocol_policy_version'])
        for marker in ({'mint_artwork_profile':3},{'canonical_schema':12},{'protocol_policy_version':2}):
            with self.subTest(marker=marker), self.assertRaises(recovery_bundle.RecoveryRefusal):
                verify({**cfg, **marker})
        self.assertFalse(self.path.exists())
