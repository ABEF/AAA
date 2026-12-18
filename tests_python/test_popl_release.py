"""One selected build. Offline negative cases for cross-component drift."""
from copy import deepcopy
import json
from pathlib import Path
import runpy
import unittest


ROOT = Path(__file__).resolve().parents[1]
tools = runpy.run_path(str(ROOT / 'scripts/popl-release.py'))
D = tools['D']


class ReleaseDriftTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        raw = tools['checked'](ROOT, tools['MANIFEST'], tools['PIN'])
        cls.manifest = json.loads(raw)
        cls.files = tools['modules']()
        if tools['hashes'](cls.files) != cls.manifest['service_sha256']:
            raise AssertionError('Service source mismatch')
        # Construct only the website fragments used for this unit check.
        # Full assembly independently verifies the actual website by hash.
        cls.files['src/ZZZClaimRouter.sol'] = (ROOT / 'src/ZZZClaimRouter.sol').read_bytes()
        from zzz_ops.abi import keccak256
        from frontend_api.transactions import CLAIM_SIGNATURE
        cls.files['web/v12/prepare.js'] = ('0x'+keccak256(CLAIM_SIGNATURE.encode())[:4].hex()).encode()
        cls.files['web/v12/transport.js'] = b'/v1/claims/plan /v1/transactions/prepare /v1/activation/prepare'
        tools['agreement'](cls.manifest, cls.files)

    def test_domain_and_work_limits(self):
        for group in ('wire', 'limits'):
            for field in self.manifest[group]:
                with self.subTest(field=field):
                    changed = deepcopy(self.manifest)
                    changed[group][field] += 1
                    with self.assertRaises(ValueError):
                        tools['agreement'](changed, self.files)

    def test_keeper_router_and_website_disagreement(self):
        for path,reason in (
            (next(iter(tools['v12_profile'].SOURCE_FILES)), 'keeper identity'),
            ('src/ZZZClaimRouter.sol', 'router or selector'),
            ('web/v12/prepare.js', 'router or selector'),
            ('web/v12/transport.js', 'route drift'),
        ):
            with self.subTest(path=path), self.assertRaisesRegex(ValueError, reason):
                tools['agreement'](self.manifest, {**self.files, path:b''})

    def test_cannot_substitute_a_different_build_or_path(self):
        manifest = deepcopy(self.manifest)
        manifest['compiler']['profile'] = D.FIXED_ARTWORK_BUILD_PROFILE
        with self.assertRaisesRegex(ValueError, 'compiler identity'):
            tools['contract_inputs'](manifest)
        for path in ('/absolute', '../file', 'dir/../file', 'dir//file', 'sub\\file'):
            with self.subTest(path=path), self.assertRaisesRegex(ValueError, 'unsafe member'):
                tools['checked'](ROOT, path)
