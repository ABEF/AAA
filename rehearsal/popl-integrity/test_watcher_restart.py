"""New archive and anchor controls. Invoke with python -I -B and the capsule last."""
from copy import deepcopy
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch

if __name__ != '__main__':
    raise unittest.SkipTest('Use the isolated capsule runner')

here = Path(__file__).resolve().parent
sys.path[:0] = [str(here), str(here.parent/'popl-integration')]
import watcher_restart as tool
import bundle
capsule = Path(sys.argv.pop())
release = bundle.admit(capsule)['release']
from zzz_ops import operator_review as offline


def word(n):
    return '0x'+format(n, '064x')


def addr(n):
    return '0x'+format(n, '040x')


def block(n):
    return dict(number=n, hash=word(n))


class Archive(unittest.TestCase):
    def setUp(self):
        self.obs = dict(identity=dict(chain_id=4663, controller=addr(1), nft=addr(2),
                        metadata_lifecycle_version=2, renderer=addr(3), renderer_code_hash=word(10)),
                        observed_number=1, observed_hash=word(1), first_ordinal=10, last_ordinal=11,
                        maximum_age=3, records=[dict(ordinal=i, token_id=str(i+22), available=True,
                        traits_ready=True, stage=1, lifecycle_fingerprint=word(i)) for i in [10,11]])
        self.tip = 4
        self.headers = {hex(i):block(i) for i in range(1,5)}
        self.p = SimpleNamespace(chain=4663, mint_integration_version=3, accounting_version=7,
                 custody_version=5, max_age=120, start=1, identity='0'*64,
                 contracts=dict(access=SimpleNamespace(address=addr(1)), nft=SimpleNamespace(address=addr(2))),
                 _snapshot=lambda:(block(4),4,None), _finish=lambda h:self.assertIn(h,self.headers.values()),
                 _header=self.headers.__getitem__,
                 rpc=SimpleNamespace(call=lambda m,p:hex(self.tip) if m=='eth_blockNumber' else self.fail(m)))
        self.receipt = dict(read_config_sha256=self.p.identity, block=2, block_hash=word(2),
                            token_ids=['32','33'], confirmed_anchor=block(3))
        self.samples = {word(1):[word(10),word(11)], word(2):[word(20),word(11)], word(4):[word(20),word(11)]}

    def save(self):
        return tool.request(self.p,release,self.obs,addr(4),word(5))

    def check_review(self):
        with patch.object(tool.runpy,'run_path',return_value={'verify':lambda *a,**k:self.receipt}), \
             patch.object(tool,'fingerprints',side_effect=lambda p,i,b,ids:self.samples[b]):
            return tool.reconcile({},self.p,self.save(),'1'*64)

    def test_expiry_counts_latest_head_even_when_confirmed_block_is_younger(self):
        self.assertEqual(self.check_review()['rescan_ordinals'],[])
        self.tip = 5
        result = self.check_review()
        self.assertTrue(result['observation_expired'])
        self.assertEqual(result['rescan_ordinals'],[10,11])
        self.assertFalse(result['checkpoint_authorized'])

    def test_historical_reorg(self):
        for n in (1,2):
            with self.subTest(n=n), patch.dict(self.headers,{hex(n):block(9)}), \
                 self.assertRaisesRegex(tool.Stop,'canonical_anchor'):
                self.check_review()

    def test_changed_payload_fingerprint(self):
        self.obs['records'][0]['lifecycle_fingerprint'] = word(13)
        with self.assertRaisesRegex(tool.Stop,'observation_mismatch'):
            self.check_review()

    def test_changed_inventory(self):
        self.receipt['token_ids'].reverse()
        with self.assertRaisesRegex(tool.Stop,'changed_inventory'):
            self.check_review()

    def test_refuse_unrelated_fields_or_noncanonical_ordinal(self):
        for update in ({'extra':0},{'ordinal':False},{'token_id':'032'}):
            with self.subTest(update=update), patch.dict(self.obs['records'][0],update), self.assertRaises(ValueError):
                self.save()
        self.obs['identity']['controller']=addr(9)
        with self.assertRaisesRegex(tool.Stop,'watcher_identity'):
            self.save()

    def test_wrong_code_or_renderer(self):
        from zzz_ops.abi import keccak256
        self.p.contracts['nft'].code_hash = '0x'+keccak256(b'z').hex()
        self.p.rpc.call = lambda m,p:'0x7a'
        with self.assertRaisesRegex(tool.Stop,'runtime'):
            tool.fingerprints(self.p,self.obs['identity'],word(1),['32'])
        self.obs['identity']['renderer_code_hash']=self.p.contracts['nft'].code_hash
        self.p._call = lambda *a,**k:['0'*64]
        with self.assertRaisesRegex(tool.Stop,'renderer_binding'):
            tool.fingerprints(self.p,self.obs['identity'],word(1),['32'])

    def test_disk_mismatch_and_existing_output(self):
        from tempfile import TemporaryDirectory
        with TemporaryDirectory() as tmp:
            path = Path(tmp)
            opts = SimpleNamespace(capsule=capsule, read_config=path/'test.json', action='recover',
                                   saved=path/'saved.json',saved_sha256='0'*64,output=path/'output.json')
            opts.read_config.write_bytes(b'{}')
            saved = deepcopy(self.save())
            saved['read_config_sha256']='9'*64
            opts.saved.write_bytes(offline.canonical(saved)+b'\n')
            with patch('frontend_api.service.Projection',return_value=self.p):
                with self.assertRaisesRegex(tool.Stop,'saved_digest'):
                    tool.execute(opts)
                opts.saved_sha256 = offline.digest(opts.saved.read_bytes())
                with self.assertRaisesRegex(tool.Stop,'saved_identity'):
                    tool.execute(opts)
                self.assertFalse(opts.output.exists())
                opts.output.write_bytes(b'existing')
                with self.assertRaisesRegex(tool.Stop,'existing_output'):
                    tool.execute(opts)
                self.assertEqual(opts.output.read_bytes(),b'existing')
                self.assertEqual(opts.saved_sha256,offline.digest(opts.saved.read_bytes()))


bundle.sources(capsule)
unittest.main()
