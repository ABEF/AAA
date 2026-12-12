"""V12 source/ABI admission and evidence records. No RPC, wallet or deployment."""
from copy import deepcopy
from pathlib import Path
import runpy
import tempfile
import unittest

from zzz_ops import operator_review as O


def addr(i):
    return '0x'+f'{i:040x}'


def synthetic(item):
    typ=item['type']
    if typ.endswith(']'):
        base, length=typ[:-1].rsplit('[',1)
        return [synthetic(dict(item,type=base)) for _ in range(int(length or '1'))]
    if typ=='tuple':
        return {p['label']:synthetic(p) for p in item['components']}
    if typ=='bool':return False
    if typ=='address':return addr(4)
    if typ=='string':return 'example'
    if typ=='bytes32' and item['label'] in ('reviewed','reviewHash'):return O.MARKER
    if typ.startswith('bytes'):return '0x'+'ab'*int(typ[5:] or '1')
    if typ.startswith('uint'):return '1'
    if typ.startswith('int'):return '-1'
    raise AssertionError(typ)


class V12OperatorRecords(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp=tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.capsule=Path(temp.name)
        assembly=runpy.run_path(str(O.ROOT/'scripts/prepare-fixed-artwork-source.py'))
        data,_=assembly['verified_sources'](assembly['load_manifest']())
        for name,raw in data.items():
            dest=cls.capsule/name
            dest.parent.mkdir(parents=True,exist_ok=True)
            dest.write_bytes(raw)
        cls.catalog=O.FixedArtworkCatalog(cls.capsule)

    def request(self,name='ZZZPortfolioPolicy',method='setMode'):
        fn,=[f for c in self.catalog.data['contracts'] if c['name']==name
             for f in c['functions'] if f['name']==method]
        identity=self.catalog.identity()
        identity.pop('boundaries')
        return dict(**identity,
            chain=dict(id='4663',controller=addr(1),governance=addr(2),
                       target=addr(1 if name=='ZZZAccessController' else 3),target_runtime_keccak256='0x'+'1'*64),
            snapshot=dict(block_number='42',block_hash='0x'+'2'*64,timestamp='1793448000'),
            contract=name,signature=fn['signature'],arguments={p['label']:synthetic(p) for p in fn['inputs']},
            review_notes_sha256='3'*64,evidence_sha256=['4'*64])

    def test_all_management_argument_layouts_and_order(self):
        # ABI representation only. Values deliberately do not model execution policy.
        seen=set()
        for contract in self.catalog.data['contracts']:
            for fn in contract['functions']:
                k=contract['name'],fn['signature']
                req=self.request(contract['name'],fn['name'])
                self.assertNotIn(k,seen)
                seen.add(k)
                artifact=self.catalog.prepare(req)
                self.assertEqual(req['signature'],fn['signature'])
                self.assertEqual(artifact['explorer']['argument_order'],list(req['arguments']))
                self.assertNotIn(O.MARKER,str(artifact['explorer']['arguments']))
                self.assertFalse(artifact['boundaries']['ready_for_submission'])
        self.assertEqual(80,len(seen))

    def test_domain_and_scope_do_not_cross(self):
        artifact=self.catalog.prepare(self.request())
        self.assertTrue(self.catalog.check(artifact)['artifact_matches'])
        self.assertEqual(artifact['review_hash'],artifact['explorer']['arguments'][-1])
        self.assertNotEqual(O.DOMAIN.decode(),artifact['hash_domain'])
        for key,value in [('profile',O.PROFILE),('signature','artworkAtOrdinal(uint256)'),
                          ('contract','ZZZSeaDropMint'),('contract','ZZZVault')]:
            with self.subTest(key=key,value=value),self.assertRaises(ValueError):
                self.catalog.prepare({**self.request(),key:value})
        self.assertNotIn('ZZZSeaDropMint',[c['name'] for c in self.catalog.data['contracts']])
        altered=deepcopy(artifact)
        altered['explorer']['arguments'][1]=True
        with self.assertRaises(ValueError):self.catalog.check(altered)

    def test_wrong_chain_role_and_tuple_refused(self):
        from zzz_ops.deployment_plan import NATIVE, SEADROP
        for key,value in [('id','1'),('target',addr(1)),('target',addr(2)),('governance',addr(1)),
                          ('target',SEADROP),('governance',NATIVE['zzz']),('controller',NATIVE['pool_manager'])]:
            req=self.request()
            req['chain'][key]=value
            with self.subTest(key=key),self.assertRaises(ValueError):self.catalog.prepare(req)
        req=self.request('ZZZMigration','consolidateResidual')
        req['arguments']['request']['reviewHash']='0x'+'f'*64
        with self.assertRaises(ValueError):self.catalog.prepare(req)

    def test_capsule_change_refused_even_after_catalog_load(self):
        path=self.capsule/'src/ZZZNFT.sol'
        original=path.read_bytes()
        try:
            path.write_bytes(original+b' ')
            with self.assertRaisesRegex(ValueError,'Capsule mismatch'):
                self.catalog.prepare(self.request())
        finally:
            path.write_bytes(original)
