"""Small offline checks for the exact release and its two-source index gate."""
from pathlib import Path
import runpy
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch


CLEAN = runpy.run_path(str(Path(__file__).resolve().parents[1]/'rehearsal/popl-complete/clean.py'))
CHECK = CLEAN['verify_tree']
INPUTS = CLEAN['inputs']
SHA = CLEAN['sha']


class CleanRelease(unittest.TestCase):
    def setUp(self):
        private = tempfile.TemporaryDirectory()
        self.addCleanup(private.cleanup)
        self.root = Path(private.name).resolve()/'reference'
        self.root.mkdir()
        self.names = {'POPL.json': b'proof', 'keeper/health.py': b'pass\n',
                      'web/assets/nfts/egg.svg': b'<svg/>'}
        for name, data in self.names.items():
            CLEAN['write'](self.root, name, data)
        self.pins = {name: SHA(data) for name, data in self.names.items()}

    def test_exact_inventory_then_reject_stale_image(self):
        self.assertEqual(CHECK(self.root,self.pins), CLEAN['digest'](self.pins))
        (self.root/'web/assets/nfts/egg.svg').write_bytes(b'<SVG/>')
        with self.assertRaisesRegex(ValueError,'Member mismatch'):
            CHECK(self.root,self.pins)

    def test_missing_receipt_and_extraneous_directories(self):
        (self.root/'POPL.json').unlink()
        with self.assertRaisesRegex(ValueError,'Missing member'):
            CHECK(self.root,self.pins)
        (self.root/'keeper/__pycache__').mkdir()
        with self.assertRaisesRegex(ValueError,'Unexpected member'):
            CHECK(self.root,self.pins)

    def test_unexpected_packages_refused_without_loading_them(self):
        (self.root/'keeper/__init__.py').write_text('raise RuntimeError("should never be imported")')
        with self.assertRaisesRegex(ValueError,'Unexpected member'):
            CHECK(self.root,self.pins)

    def test_bad_release_pin_stops_before_git_or_subprocess(self):
        (self.root/'release').mkdir()
        (self.root/'release/popl.json').write_bytes(b'{}')
        with patch.object(CLEAN['subprocess'], 'run') as invoked:
            with self.assertRaisesRegex(ValueError,'Member mismatch'):
                CLEAN['verify'](SimpleNamespace(reference=self.root))
            invoked.assert_not_called()

    def test_staged_bytes_cannot_fall_back_to_worktree(self):
        # The local file is valid. The selected index is both incomplete and stale.
        paths = {'keeper/health.py':'a'*40}
        with patch.dict(INPUTS.__globals__, selected_index=lambda *a: paths,
                        blobs=lambda *a:[('keeper/health.py',b'pass\r\n')]):
            row = INPUTS(self.root,self.pins)
        self.assertEqual(row['missing'],['POPL.json','web/assets/nfts/egg.svg'])
        self.assertEqual(row['differing'],['keeper/health.py'])

    def test_changed_index_stops_even_when_old_blobs_match(self):
        old = {n:'b'*40 for n in self.pins}
        calls = iter([old,{**old,'POPL.json':'c'*40}])
        with patch.dict(INPUTS.__globals__, selected_index=lambda *a: next(calls),
                        blobs=lambda *a:self.names.items()):
            with self.assertRaisesRegex(ValueError,'Index changed'):
                INPUTS(self.root,self.pins)

    def test_oversized_blob_and_bad_object_frame(self):
        oid = 'c'*40
        for size in (2**21+1, 3):
            meta = f'{oid} blob {size}\n'.encode()
            replies = iter([meta,meta+b'1234\n'])
            with self.subTest(size=size), patch.dict(INPUTS.__globals__,git=lambda *a,**k:next(replies)):
                with self.assertRaises(ValueError):
                    list(CLEAN['blobs'](self.root,{'POPL.json':oid}))

    def test_no_build_for_index_mismatch_or_existing_output(self):
        opts = SimpleNamespace(website=self.root,reference=self.root,output=self.root.parent/'new',
                               check_index=False,worktree=False,inspect=False)
        plan = lambda _: (self.pins,self.pins,self.pins,{})
        with patch.dict(INPUTS.__globals__,plan=plan,selected_index=lambda *a:{}), \
                patch.object(CLEAN['subprocess'],'run') as invoked:
            self.assertFalse(CLEAN['verify'](opts)['index_matches'])
            self.assertFalse((opts.output/'checkout.json').exists())
            with self.assertRaises(FileExistsError):
                CLEAN['verify'](opts)
            invoked.assert_not_called()
