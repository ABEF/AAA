"""NEW bitmap payload admission checks; offline only, no EVM/RPC/deployment.

Real source-owned artifact/compiler checks coexist with explicitly mocked parent
dispatch/observation seams. These do not qualify a live provider or service.
"""
import copy
import gzip
import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from zzz_ops import factory_code_v3 as F3, factory_code_v4 as F4
from zzz_ops import factory_code_v5 as F5, factory_code_v6 as F6, factory_code_v7 as F7
from zzz_ops import production_v15 as P, production_observer_v15 as O
from zzz_ops import royalty_read_policy as R
from zzz_ops import deployment_plan as D
from zzz_ops.abi import keccak256

ROOT = Path(__file__).resolve().parents[1]
HISTORICAL = {
    'config/factory-code-storage-v3.json': '305e85eb23e029a66c57dc3bf8b16b3753b21375eca41bcbc4dd1a9675f48d8c',
    'config/factory-code-storage-v4.json': '8af4d7c07de8200f87c13484f679c40f83d1506aed09bbd6de07e1c54d9fea6e',
    'config/factory-code-storage-v5.json': 'd3273a94c8ffa6347bedec98947d04644a9cc3e6a156ebeceafc3d2ad3c3fd20',
    'config/factory-code-storage-v6.json': '5915f8af2fc10f77e2d6db2cef0ffa6f095304bf648fb3bca59d431479fa5e54',
    'zzz_ops/factory_code_v3.py': '8b27d237a39d81c2b6d3ac7a7186723569f8bef2a59ad811aca39e0b55f6665a',
    'zzz_ops/factory_code_v4.py': 'a10204b8230499f0d4f8380ae4f01b337823a15080cd6d4795c528a3f5fb517c',
    'zzz_ops/factory_code_v5.py': '3e41c39666784e514d35a53e6ed7996b0bd3522126d22c55dcf63dfc943dfb46',
    'zzz_ops/factory_code_v6.py': 'a8596f54f4084fbf17c7a78fa13d7e6ef66cdaae4fcfab9f206fd6f9faa68552',
}


def addr(value):
    return '0x' + f'{value:040x}'


def chain7():
    value = json.loads((ROOT / 'config/production.example.json').read_bytes())['chains'][0]
    value['factory_payload_version'] = 7
    value['modules']['access']['address'] = addr(77)
    value['helpers']['protocol_policy']['address'] = addr(99)
    value['factory_code'] = dict(
        code_storage_version=2, creation_code_length=F7.SPEC.creation_length,
        creation_code_hash=F7.SPEC.creation_hash, review_evidence=None,
        observed_creation_code_length=F7.SPEC.creation_length,
        observed_creation_code_hash=F7.SPEC.creation_hash,
        parts=[dict(index=p.index, address=addr(800+p.index), data_length=p.data_length,
                    runtime_length=p.runtime_length, runtime_hash=p.runtime_hash,
                    observed_data_length=p.data_length, observed_runtime_length=p.runtime_length,
                    observed_runtime_hash=p.runtime_hash, observed_prefix='0x5f5ffd')
               for p in F7.SPEC.parts])
    policy = dict(version=1, policy=addr(99), balance_gas=50_000, gas_revision=1,
                  fingerprint=R.fingerprint(addr(99), 50_000, 1), fingerprint_scope=R.SCOPE)
    value['royalty_read_policy'] = dict(policy, observed=dict(policy), review_evidence=None)
    return value


class FactoryBitmapV7Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        bundle = ROOT / 'evidence/activation-q03-20261202/build'
        cls.output = json.loads(gzip.decompress((bundle / 'compiler-output.json.gz').read_bytes()))
        cls.compiled_input = json.loads(gzip.decompress((bundle / 'compiler-input.json.gz').read_bytes()))
        cls.creation = bytes.fromhex(cls.output['contracts']['src/ZZZRoyaltyRewards.sol']
                                     ['ZZZRoyaltyRewards']['evm']['bytecode']['object'])
        cls.parts = ['0x'+p.hex() for p in F7.split_creation(cls.creation)]

    def test_exact_bitmap_creation_parts_and_complete_source_pins(self):
        self.assertTrue(F7.verify_compiler_output(self.output))
        observed, whole = F7.verify_runtime_parts(self.parts)
        self.assertEqual(whole['observed_creation_code_length'], len(self.creation))
        self.assertEqual(whole['observed_creation_code_hash'], '0x'+keccak256(self.creation).hex())
        self.assertEqual([x['observed_runtime_length'] for x in observed], [24576, 883])
        sources = dict(F7.SPEC.source_sha256)
        self.assertEqual(set(sources), set(self.compiled_input['sources']))
        self.assertEqual(len(sources), 100)
        for name, pin in sources.items():
            self.assertEqual(hashlib.sha256((ROOT/name).read_bytes()).hexdigest(), pin)
            self.assertEqual(self.compiled_input['sources'][name]['content'].encode(), (ROOT/name).read_bytes())

    def test_historical_payloads_and_files_remain_exact_and_reject_bitmap_bytes(self):
        for name, pin in HISTORICAL.items():
            self.assertEqual(hashlib.sha256((ROOT/name).read_bytes()).hexdigest(), pin)
        for version, module in ((3,F3), (4,F4), (5,F5), (6,F6)):
            with self.subTest(version=version):
                self.assertIs(P.factory_module({'factory_payload_version': version}), module)
                self.assertNotEqual(module.SPEC.creation_hash, F7.SPEC.creation_hash)
                with self.assertRaises(ValueError):
                    module.verify_compiler_output(self.output)
        self.assertIs(P.factory_module({}), F3)

    def test_new_build_selection_preserves_f6_and_rejects_source_relabelling(self):
        self.assertEqual(D.DEFAULT_BUILD_PROFILE, 'activation-bitmap-20261202')
        self.assertEqual(D.FINAL_SIX_BUILD_PROFILE, 'activation-final-six-20261118')
        old = D.trusted_build(D.FINAL_SIX_BUILD_PROFILE)
        self.assertEqual(old['directory'], 'reports/activation-final-six-20261118/build/final')
        self.assertEqual(old['files'], {
            'compiler-input.json.gz':'279eba80e69c65d9085196ff4bd0fd9753881363517686dd20b2cedc769a5b0c',
            'compiler-output.json.gz':'aceb5510485a5a0c28945cb4b4df71c66305dff7f1cb058435a464ff42df4a89',
            'normal-size-evidence.json':'4c321ea3783eaede93bdf39d8de77254b5cdf3e99ea4126d726134c8cd4ceac2',
            'START.json':'de5303ec7485f4bd15b6b5adee6198d9858d276aefadc0b9a39a53bc5ff604d7'})
        current = D.Artifacts(build_profile='activation-bitmap-20261202')
        self.assertEqual(current.output, self.output)
        self.assertEqual(len(current.source_pins), 100)
        current.check_sources()
        altered = copy.copy(current); altered.source_pins = dict(current.source_pins)
        altered.source_pins['src/libraries/ExactRoyaltyAllocation.sol'] = dict(F6.SPEC.source_sha256)[
            'src/libraries/ExactRoyaltyAllocation.sol']
        with self.assertRaisesRegex(D.PlanError, 'source_changed'):
            altered.check_sources()
        with self.assertRaisesRegex(D.PlanError, 'source_changed'):
            D.Artifacts(build_profile=D.FINAL_SIX_BUILD_PROFILE)

    def test_corrupt_mixed_or_relabelled_artifacts_fail_exact_admission(self):
        bad = list(self.parts)
        bad[0] = bad[0][:-2] + ('00' if bad[0][-2:] != '00' else '01')
        with self.assertRaises(ValueError):
            F7.verify_runtime_parts(bad)
        with self.assertRaises(ValueError):
            F6.verify_runtime_parts(self.parts)
        with self.assertRaises(ValueError):
            F7.load_artifact(ROOT/'config/factory-code-storage-v6.json')
        artifact = json.loads(F7.ARTIFACT.read_bytes())
        for mutate in (lambda x: x.update(profile='royalty_factory_code_storage_payload_v6'),
                       lambda x: x.update(creation_code_hash=F6.SPEC.creation_hash),
                       lambda x: x['source_sha256'].update({'src/libraries/ExactRoyaltyAllocation.sol': '0'*64})):
            value = copy.deepcopy(artifact); mutate(value)
            with tempfile.TemporaryDirectory() as folder:
                path = Path(folder)/'altered.json'; path.write_text(json.dumps(value), encoding='utf-8')
                with self.assertRaises(ValueError):
                    F7.load_artifact(path)

    def test_explicit_typed_selector_and_balance_policy_remain_required(self):
        value = chain7()
        self.assertIs(P.factory_module(value), F7)
        self.assertEqual(P.precheck_chain(value), value['factory_code'])
        for selector in (True, 7.0, '7', None, 0, 8, [], {}):
            bad = copy.deepcopy(value); bad['factory_payload_version'] = selector
            with self.subTest(selector=repr(selector)), self.assertRaises(ValueError):
                P.precheck_chain(bad)
        for mutate in (lambda x: x.pop('royalty_read_policy'),
                       lambda x: x['royalty_read_policy'].update(balance_gas=9999),
                       lambda x: x['royalty_read_policy'].update(balance_gas=True),
                       lambda x: x['royalty_read_policy'].update(gas_revision=0)):
            bad = copy.deepcopy(value); mutate(bad)
            with self.assertRaises(ValueError):
                P.precheck_chain(bad)
        bad = copy.deepcopy(value); bad['factory_code']['creation_code_hash'] = F6.SPEC.creation_hash
        with self.assertRaises(ValueError):
            P.precheck_chain(bad)

    def test_payload7_validation_and_expected_bindings_keep_policy_gates(self):
        value = chain7()
        result = P.expected_bindings(value)
        self.assertEqual(result['helpers']['royalty_factory']['royaltyCodeHash'], F7.SPEC.creation_hash)
        self.assertEqual(result['helpers']['protocol_policy']['royaltyBalanceGas'], 50_000)
        self.assertEqual(result['helpers']['royalty_rewards']['ROYALTY_ALLOCATION_VERSION'], 2)
        with patch.object(P.H, 'factory_code', return_value=[]) as factory, patch.object(R, 'validate') as policy:
            self.assertEqual(P.factory_code(object(), value, 'chain', []), [])
            self.assertIs(factory.call_args.kwargs['factory_module'], F7)
            policy.assert_called_once()
        with patch.object(P.BASE, '_validate', return_value={}) as validate:
            P.validate({'chains':[value]})
            self.assertIn('royalty_read_policy', validate.call_args.kwargs['chain_fields'])

    def test_payload7_observer_attempts_policy_read_and_preserves_unavailability(self):
        observer = object.__new__(O.Observer)
        observer.chain = chain7(); observer.read = Mock(); observer.errors = []
        failures = []
        def attempt(path, code, function):
            try: return function()
            except ValueError:
                failures.append((path,code)); return None
        observer.attempt = attempt
        wanted = {k:observer.chain['royalty_read_policy'][k] for k in R.VALUE_FIELDS}
        with patch.object(O.H.Observer, 'observe_chain_extension'), patch.object(R, 'observe', return_value=wanted) as read:
            observer.observe_chain_extension()
            read.assert_called_once_with(observer.read, policy=addr(99), access=addr(77))
            self.assertEqual(observer.chain['royalty_read_policy']['observed'], wanted)
        with patch.object(O.H.Observer, 'observe_chain_extension'), patch.object(R, 'observe', side_effect=ValueError('fixture')):
            observer.observe_chain_extension()
        self.assertIsNone(observer.chain['royalty_read_policy']['observed'])
        self.assertEqual(failures, [('royalty_read_policy','royalty.read.unavailable')])
        observer.read.assert_not_called()


if __name__ == '__main__':
    unittest.main()
