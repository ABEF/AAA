"""Offline refusal cases. No dependency cache or compiler required."""
import base64
import hashlib
import io
import json
from pathlib import Path
import runpy
import tarfile
import tempfile
import unittest
from unittest.mock import patch


CHECK = runpy.run_path(str(Path(__file__).with_name('supply.py')))
PINS = {'A.sol': CHECK['sha'](b'original')}


def fixture(*rows):
    data = io.BytesIO()
    with tarfile.open(fileobj=data, mode='w:gz') as archive:
        package = json.dumps(dict(name='example', version='1')).encode()
        for filename, body in [('package.json', package), *rows]:
            info = tarfile.TarInfo('package/' + filename)
            info.size = len(body)
            archive.addfile(info, io.BytesIO(body))
    return data.getvalue()


class SupplyChecks(unittest.TestCase):
    def test_bad_cache_digest(self):
        with tempfile.TemporaryDirectory() as folder:
            cache = Path(folder).resolve()
            digest = hashlib.sha512(b'reviewed').digest()
            key = digest.hex()
            path = cache/'_cacache'/'content-v2'/'sha512'/key[:2]/key[2:4]/key[4:]
            loader = CHECK['archive_bytes']
            # A sandbox temp prefix plus the SHA-512 key can exceed MAX_PATH.
            with patch.dict(loader.__globals__, read=lambda p, bound: b'changed' if p == path else b'reviewed'):
                with self.assertRaisesRegex(ValueError, 'Archive integrity mismatch'):
                    loader(cache, 'sha512-' + base64.b64encode(digest).decode())

    def test_package_identity(self):
        archive = fixture(('A.sol', b'original'))
        with self.assertRaisesRegex(ValueError, 'identity mismatch'):
            CHECK['compare_members'](archive, 'example', '2', PINS)

    def test_member_paths_and_content(self):
        for rows, reason in [
            ([('lib/A.sol', b'original')], 'Missing package sources'),
            ([('A.sol', b'changed')], 'Input digest mismatch'),
            ([('A.sol', b'original')] * 2, 'Duplicate'),
        ]:
            with self.subTest(reason=reason), self.assertRaisesRegex(ValueError, reason):
                CHECK['compare_members'](fixture(*rows), 'example', '1', PINS)

    def test_modified_installed_source(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder).resolve()/'A.sol'
            path.write_bytes(b'changed')
            with self.assertRaisesRegex(ValueError, 'Input digest mismatch'):
                CHECK['verified'](CHECK['read'](path), PINS['A.sol'])


if __name__ == '__main__':
    unittest.main()
