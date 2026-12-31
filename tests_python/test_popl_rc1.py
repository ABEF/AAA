"""New RC1-specific release checks. No contracts, external Git operations or imports from capsules."""
from pathlib import Path
import runpy
import tempfile
import unittest
from unittest.mock import patch

CHECK = runpy.run_path(str(Path(__file__).resolve().parents[1]/'rehearsal/popl-complete/rc1.py'))
C = CHECK['C']
COMPARE, SNAPSHOT, VERIFY = (CHECK[k] for k in ('compare','snapshot','verify'))


def tree_reply(*rows):
    data = b''.join(mode+b' blob '+b'a'*40+b'\t'+name+b'\0' for mode,name in rows)
    return [b'\n', b'main\n', b'f'*40+b'\n', data]


class RC1Review(unittest.TestCase):
    def test_base_cannot_supply_a_candidate(self):
        names = CHECK['RC_INPUTS']
        self.assertEqual(len(names),6)
        companion = 'scripts/check-v12-construction.py'
        self.assertNotEqual(names[companion],CHECK['GENERATED'][companion])
        self.assertNotEqual(names['release/vault-rc1/popl.json'],C['PIN'])
        self.assertNotEqual(C['GENERATED']['POPL.json'],CHECK['GENERATED']['POPL.json'])
        with patch.dict(C, blobs=lambda *_: [(companion,b'wrong version')]):
            row = COMPARE(None,names,(None,{companion:'d'*40}))
        self.assertEqual(row['differing'],[companion])
        self.assertEqual(set(row['missing']),names.keys()-{companion})

    def test_committed_tree_filters_unrelated_and_rejects_duplicate_or_link(self):
        test = (b'100644', b'rc/one')
        def select(*rows):
            with patch.dict(SNAPSHOT.__globals__, git=lambda *a: next(responses)):
                responses = iter(tree_reply(*rows))
                return SNAPSHOT(None,{'rc/one':'pin'},'head')
        self.assertEqual(select(test,(b'100644',b'other')),('f'*40,{'rc/one':'a'*40}))
        for invalid in [(test,test), ((b'120000',b'rc/one'),), ((b'160000',b'rc/one'),)]:
            with self.assertRaises(ValueError):
                select(*invalid)

    def test_refuse_unrelated_repo_or_branch(self):
        for answers in ([b'subdir/'], [b'',b'other'], [b'',b'main',b'not-an-object']):
            data = iter(answers)
            with patch.dict(SNAPSHOT.__globals__, git=lambda *a: next(data)), self.assertRaises(ValueError):
                SNAPSHOT(None,{},'head')

    def test_missing_website_image_blocks_execution(self):
        report = self.verify_case(missing='art')
        self.assertFalse(report['matches'])
        self.assertFalse(report['rebuilt'])
        self.assertEqual(report['website']['missing'],['art'])
        self.assertFalse(report['production_approved'])

    def test_cross_repository_change_stops_review(self):
        for side in ('source','website'):
            with self.subTest(side=side), self.assertRaisesRegex(ValueError,'Selection changed'):
                self.verify_case(changed=side)

    def test_no_build_outside_the_selected_output(self):
        with self.assertRaisesRegex(ValueError,'Unsafe destination'):
            self.verify_case(nested=True)

    def test_changed_assembly_fails_the_pair(self):
        with self.assertRaisesRegex(ValueError,'Reproduction mismatch'):
            self.verify_case(mismatch=True)

    def verify_case(self, missing=None, changed=None, nested=False, mismatch=False):
        from types import SimpleNamespace
        calls = {}
        def select(repo,pins,mode):
            calls[repo.name] = calls.get(repo.name,0)+1
            oid = 'b' if changed == repo.name and calls[repo.name]>1 else 'a'
            return None,{k:oid*40 for k in pins if k!=missing}
        def build(*args):
            if missing:
                self.fail('Incomplete pair reached build')
            return 'changed' if mismatch else 'same'
        def blobs(repo,members):
            return [(k,k.encode()) for k in members]
        def inventory(root):
            return {},{'core':C['sha'](b'core')},{'art':C['sha'](b'art')},{}
        with tempfile.TemporaryDirectory() as working:
            root = Path(working).resolve()
            opts = SimpleNamespace(mode='index',output=root/'out')
            for name in ('source','website','reference'):
                setattr(opts,name,root/name)
                (root/name).mkdir()
            if nested:
                opts.output = opts.reference/'new'
            with patch.dict(VERIFY.__globals__,snapshot=select,inventory=inventory,build=build), \
                 patch.dict(C,verify_tree=lambda *_:'same',blobs=blobs), patch.dict('os.environ',{},clear=True):
                return VERIFY(opts)
