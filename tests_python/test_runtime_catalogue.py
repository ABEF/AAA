"""NEW exact-runtime candidate admission and live verification checks."""
from __future__ import annotations

from copy import deepcopy
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from frontend_api import canonical_cache as cache, runtime_catalogue as catalogue
from frontend_api.history import ZERO
from frontend_api.service import Projection, ProjectionError
from zzz_ops.abi import keccak256
from zzz_ops.errors import WorkLimit
from zzz_ops.work_budget import BudgetedRPC, request_scope


A, B = '0x' + '11' * 20, '0x' + '22' * 20
BLOCK = {'blockHash': '0x' + 'ab' * 32, 'requireCanonical': True}
CODE = '0x6001600055'
PIN = '0x' + keccak256(bytes.fromhex(CODE[2:])).hex()


class Wire:
    def __init__(self):
        self.calls = []
        self.codes = {A: CODE, B: CODE}
    def call(self, method, params):
        assert method == 'eth_getCode' and params[1] == BLOCK
        self.calls.append((method, deepcopy(params)))
        return self.codes[params[0]]


def config():
    return {'accounting_version': 7, 'wallet_read_batch': 1,
            'rpc_urls': ['https://secret.invalid/rpc'],
            'contracts': {'a': {'address': A, 'code_hash': PIN},
                          'b': {'address': B, 'code_hash': PIN}},
            'earnings_history': {'prices': None}}


class RuntimeCatalogueTests(unittest.TestCase):
    def setUp(self):
        self.directory = TemporaryDirectory(prefix='popl-exact-runtime-')
        self.addCleanup(self.directory.cleanup)
        self.path = Path(self.directory.name) / 'candidate.json'
        self.config = config()
        self.wire = Wire()
        candidate = catalogue.create(self.config, self.wire, BLOCK)
        self.raw = candidate.raw
        catalogue.publish(candidate, self.path)
        self.digest = hashlib.sha256(self.raw).hexdigest()
        self.config['runtime_catalogue'] = {'schema': 1, 'path': str(self.path), 'sha256': self.digest}
        self.spec = catalogue.configured(self.config)

    def projection(self):
        p = object.__new__(Projection)
        p.accounting_version = 7
        p.wallet_read_batch = 1
        p.runtime_catalogue = self.spec
        p.rpc = BudgetedRPC(self.wire)
        p.lineage = None
        self.wire.calls.clear()
        return p

    def replace_payload(self, mutate):
        payload = json.loads(self.raw)
        mutate(payload)
        raw = (json.dumps(payload, sort_keys=True, separators=(',', ':')) + '\n').encode()
        self.path.write_bytes(raw)
        return catalogue.Catalogue(str(self.path), hashlib.sha256(raw).hexdigest(),
                                   self.spec.configuration_sha256, self.spec.pins)

    def test_candidate_checker_recomputes_all_keccak_and_rejects_false_claimed_runtime(self):
        result = catalogue.check(self.config, self.path, self.digest)
        self.assertEqual(result['runtime_count'], 2)
        self.assertTrue(result['all_ethereum_keccak_recomputed'])
        self.assertFalse(result['approval_or_adoption'])
        false_body = bytes.fromhex('6002')
        false_sha = hashlib.sha256(false_body).hexdigest()
        (catalogue.body_directory(self.path) / (false_sha + '.bin')).write_bytes(false_body)
        bad = self.replace_payload(lambda payload: payload['rows'][0].update(body_sha256=false_sha))
        with self.assertRaisesRegex(ValueError, 'Ethereum Keccak differs'):
            catalogue.check(self.config, self.path, bad.sha256)
        self.wire.codes[A] = '0x6002'
        with self.assertRaisesRegex(ValueError, 'reviewed Ethereum Keccak pin'):
            catalogue.create(self.config, self.wire, BLOCK)

    def test_profile_and_config_binding_excludes_only_transport_and_review_pointers(self):
        baseline = catalogue.configuration_identity(self.config)
        changed = deepcopy(self.config)
        changed['rpc_urls'] = ['https://another-secret.invalid/rpc']
        changed['earnings_history']['checkpoint'] = {'path': 'new-source-checkpoint', 'sha256': 'a' * 64}
        changed['runtime_catalogue']['path'] = 'another-file'
        self.assertEqual(catalogue.configuration_identity(changed), baseline)
        changed['contracts']['a']['code_hash'] = '0x' + '34' * 32
        self.assertNotEqual(catalogue.configuration_identity(changed), baseline)
        for value in (None, {}, {'schema': True, 'path': 'x', 'sha256': self.digest}):
            with self.subTest(value=value), self.assertRaises(ValueError):
                catalogue.configured({**self.config, 'runtime_catalogue': value})
        for field, value in (('wallet_read_batch', 0), ('wallet_read_batch', True), ('accounting_version', 6),
                             ('accounting_version', 7.0)):
            with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                catalogue.configured({**self.config, field: value})
        self.assertIsNone(catalogue.configured({'accounting_version': 7}))

    def test_each_target_has_own_live_code_and_own_expected_pin_and_fresh_scope(self):
        p = self.projection()
        with request_scope(), cache.scope(p):
            p._code(A, PIN, BLOCK)
            p._code(B, PIN, BLOCK)
            self.assertEqual([params[0] for _, params in self.wire.calls], [A, B])
            with self.assertRaisesRegex(ProjectionError, 'deployment pin'):
                p._code(B, '0x' + '56' * 32, BLOCK)
            state = cache._current.get()
            self.assertGreater(state.retained_bytes, len(self.raw) // 2)
            self.assertLessEqual(state.retained_bytes, cache.MAX_RETAINED_BYTES)
        self.assertFalse(state.active)
        self.assertFalse(state.replies)
        self.assertEqual(state.retained_bytes, 0)
        with request_scope(), cache.scope(p):
            p._code(A, PIN, BLOCK)
        self.assertEqual(len(self.wire.calls), 3)

    def test_changed_live_code_missing_target_bad_sha_and_sources_fail_closed(self):
        p = self.projection()
        self.wire.codes[B] = '0x6002'
        with request_scope(), cache.scope(p), self.assertRaisesRegex(ProjectionError, 'catalogue'):
            p._code(B, PIN, BLOCK)
        self.wire.codes[B] = CODE
        # A same-byte peer must not borrow a valid target's digest entry.
        p.runtime_catalogue = catalogue.Catalogue(str(self.path), self.digest,
            self.spec.configuration_sha256, (self.spec.pins[0],))
        with request_scope(), cache.scope(p), self.assertRaisesRegex(ProjectionError, 'catalogue'):
            p._code(B, PIN, BLOCK)
        p.runtime_catalogue = catalogue.Catalogue(str(self.path), '0' * 64,
            self.spec.configuration_sha256, self.spec.pins)
        with request_scope(), self.assertRaisesRegex(ProjectionError, 'catalogue'):
            p._code(A, PIN, BLOCK)
        p.runtime_catalogue = self.replace_payload(lambda payload: payload['sources'].update(
            {'frontend_api/runtime_catalogue.py': '0' * 64}))
        with request_scope(), cache.scope(p), self.assertRaisesRegex(ProjectionError, 'catalogue'):
            p._code(A, PIN, BLOCK)

    def test_catalogue_cache_quota_is_atomic_and_unchanged_default_still_hashes(self):
        p = self.projection()
        with request_scope(), cache.scope(p), patch.object(cache, 'MAX_RETAINED_BYTES', 1):
            state = cache._current.get()
            with self.assertRaisesRegex(WorkLimit, 'rpc_budget'):
                p._code(A, PIN, BLOCK)
            self.assertEqual(state.retained_bytes, 0)
            self.assertFalse(state.replies)
        p.runtime_catalogue = None
        self.wire.calls.clear()
        with request_scope(), cache.scope(p), patch.object(cache, 'keccak256', wraps=keccak256) as actual:
            p._code(A, PIN, BLOCK)
            self.assertEqual(actual.call_count, 1)
        self.assertEqual(len(self.wire.calls), 1)

    def test_same_file_in_other_projection_cannot_borrow_configuration_admission(self):
        p = self.projection()
        other = self.projection()
        other.runtime_catalogue = catalogue.Catalogue(str(self.path), self.digest,
            'f' * 64, self.spec.pins)
        with request_scope(), cache.scope([p, other]):
            p._code(A, PIN, BLOCK)
            with self.assertRaisesRegex(ProjectionError, 'catalogue'):
                other._code(A, PIN, BLOCK)

    def test_checkpoint_identity_binds_opt_in_and_default_identity_stays_unchanged(self):
        from frontend_api.earnings_checkpoint import identity, source_identity
        p = self.projection()
        del p.runtime_catalogue
        p.custody_version, p.fee_intake_version = 5, 1
        p.royalty_reporting = SimpleNamespace(schema=5)
        p.chain, p.start, p.start_hash = 31337, 1, '0x' + 'cd' * 32
        p.contracts = {'access': SimpleNamespace(address=A, code_hash=PIN)}
        p.assets = {ZERO: SimpleNamespace(symbol='ETH', decimals=18, code_hash=None)}
        p.history = SimpleNamespace(start=1, parent='0x' + 'ef' * 32,
                                    contracts=[A, B], nft=A, rewards=B, royalties=A)
        engine = SimpleNamespace(p=p, profiles={A: {'fees': SimpleNamespace(address=B, code_hash=PIN)}})
        original = identity(engine)
        p.runtime_catalogue = None
        self.assertEqual(identity(engine), original)
        p.runtime_catalogue = self.spec
        bound = identity(engine)
        self.assertEqual(bound.pop('runtime_catalogue'), self.spec.identity())
        self.assertEqual(bound, original)
        sources = source_identity(2)
        self.assertIn('frontend_api/runtime_catalogue.py', sources)
        self.assertIn('scripts/build-runtime-catalogue.py', sources)

    def test_catalogue_file_row_and_duplicate_key_bounds_are_enforced(self):
        body_sha = json.loads(self.raw)['rows'][0]['body_sha256']
        (catalogue.body_directory(self.path) / (body_sha + '.bin')).write_bytes(b'\x00' * 24577)
        with self.assertRaisesRegex(ValueError, 'body size or SHA-256 differs'):
            catalogue._read(self.spec)
        duplicate = b'{"schema":1,"schema":1}'
        self.path.write_bytes(duplicate)
        bad = catalogue.Catalogue(str(self.path), hashlib.sha256(duplicate).hexdigest(),
                                   self.spec.configuration_sha256, self.spec.pins)
        with self.assertRaisesRegex(ValueError, 'Duplicate'):
            catalogue._read(bad)
        self.path.write_bytes(b' ' * (catalogue.MAX_BYTES + 1))
        with self.assertRaisesRegex(ValueError, 'SHA-256 differs'):
            catalogue._read(bad)

    def test_body_dedup_and_exclusive_publication_preserve_existing_and_failed_bundles(self):
        rows, bodies = catalogue._read(self.spec)
        self.assertEqual(len(rows), 2)
        self.assertEqual(len(bodies), 1)
        original = self.path.read_bytes()
        candidate = catalogue.create(self.config, self.wire, BLOCK)
        with self.assertRaises(FileExistsError):
            catalogue.publish(candidate, self.path)
        self.assertEqual(self.path.read_bytes(), original)
        other = Path(self.directory.name) / 'failed.json'
        malformed = catalogue.Candidate(candidate.raw, {'f' * 64: b'wrong'})
        with self.assertRaisesRegex(ValueError, 'body changed'):
            catalogue.publish(malformed, other)
        self.assertTrue(catalogue.body_directory(other).is_dir())
        self.assertFalse(other.exists())
        with self.assertRaises(FileExistsError):
            catalogue.publish(candidate, other)


if __name__ == '__main__':
    unittest.main()
