"""Exact static inputs never replace live proof, authority or entitlement checks."""
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from frontend_api import fixed_artwork, read_batch as batch
from frontend_api.checkpoint_admission import freeze
from frontend_api.service import ProjectionError
from zzz_ops.abi import keccak256


def addr(i):
    return f'0x{i:040x}'


class WalletPublicInputs(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.roles = ('nft', 'vault', 'royalties', 'rewards')
        cls.modules = tuple(addr(i) for i in range(1,5))
        cls.pair = [addr(0),addr(7)]
        cls.assets = [addr(0),addr(11),addr(12),addr(13),addr(14)]
        contracts = {k: SimpleNamespace(address=v) for k,v in zip(cls.roles,cls.modules)}
        cls.p = SimpleNamespace(contracts=contracts,chain=4663,assets=set(cls.assets+cls.pair))
        cls.prefix = dict(history=dict(owners={i:addr(30+i%2) for i in range(1,8)}),
                          lp_assets=cls.pair,royalty_assets=cls.assets,shared={'mints':list(range(1,8))},accounts={},
                          collection={},exact_lp={},emitters={})
        cls.ids,cls.pages = batch._static_inputs(cls.p,(freeze(cls.prefix),))

    def test_exact_lookup_and_new_groups(self):
        self.assertEqual((len(self.ids),list(map(len,self.pages))), (1000,[2,2]))
        args = batch._arguments(self.modules,[1,3,5],self.pair,self.assets[:3])
        with batch._public_proofs(self.ids+self.pages[0]):
            with patch.object(batch,'keccak256',wraps=keccak256) as calls:
                self.assertEqual(batch._public_digest(args),keccak256(args))
                calls.assert_not_called()
                for new in (batch._arguments(self.modules,ids,self.pair,assets) for ids,assets in (
                        ([1,3,6],self.assets[:3]),([1,3],self.assets[:3]),([1,3,5],self.assets[3:]))):
                    self.assertEqual(batch._public_digest(new),keccak256(new))
                    calls.assert_called_with(new)
                self.assertEqual(calls.call_count,3)
        self.assertIsNone(batch._PROOFS.get())

    def test_mint_origin_and_bounds(self):
        origin = dict(chain_id=4663,vault=addr(2))
        token = int.from_bytes(keccak256(b''.join(i.to_bytes(32,'big') for i in (4663,2,1000))),'big')
        with batch._public_proofs(self.ids):
            fixed_artwork.verify_id(dict(origin=origin),token,1000,1000)
            for updates,n,count in [({},999,1000),({},1000,999),({'vault':addr(9)},1000,1000),
                                    ({'chain_id':1},1000,1000)]:
                with self.assertRaises(ProjectionError):
                    fixed_artwork.verify_id(dict(origin={**origin,**updates}),token,n,count)

    def test_header_and_failed_getter_still_checked(self):
        ids = [1,3,5]
        assets = self.assets[:3]
        args = batch._arguments(self.modules,ids,self.pair,assets)
        count = len(ids)*(11+len(assets))
        header = batch.MAGIC+batch._word(4663)+keccak256(args)+batch._word(count)
        def parse(prefix, rows):
            return batch._parse('0x'+(prefix+rows).hex(),self.modules,ids,self.pair,assets,args,4663)
        empty = bytes(96*count)
        with batch._public_proofs(self.pages[0]):
            self.assertTrue(all(v is None for _,_,v in parse(header,empty)))
            with self.assertRaisesRegex(ProjectionError,'identity'):
                parse(header[:64]+bytes(32)+header[96:],empty)
            with self.assertRaisesRegex(ProjectionError,'getter status'):
                parse(header,bytes(63)+b'\x01'+empty[64:])

    def test_invalid_or_nested_tables_and_cleanup(self):
        arg,value = self.ids[0]
        for rows in ([self.ids[0]], self.ids[:1]*2, self.ids*2, ((arg,value[:-1]),), ((arg[:-1],value),)):
            with self.assertRaises(ValueError),batch._public_proofs(rows):
                self.fail('accepted invalid input')
        with self.assertRaises(ValueError),batch._public_proofs(self.ids),batch._public_proofs(()):
            self.fail('nested request')
        self.assertIsNone(batch._PROOFS.get())
        self.assertIsNone(batch._static_inputs(self.p,(freeze({**self.prefix,'lp_assets':[addr(0)]}),)))
