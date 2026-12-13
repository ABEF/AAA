"""Only new V12 royalty proof, source identity and transport boundaries."""
import json
import unittest
from unittest.mock import patch

from frontend_api import royalty_batch as reader
from frontend_api.canonical_cache import cached, prefetch, scope
from frontend_api.earnings_checkpoint import identity, source_identity
from frontend_api.service import Projection, ProjectionError
from frontend_api.wallet_rpc_batch import prime_royalties
from tests_python.test_frontend_api import addr, words
from tests_python.test_v12_earnings_history import fixture
from tests_python.test_wallet_aggregate_v2 import query
from zzz_ops.abi import keccak256
from zzz_ops.errors import WorkLimit
from zzz_ops.rpc import Rpc
from zzz_ops.work_budget import Budget, BudgetedRPC, request_scope


class Ledger(unittest.TestCase):
    def setUp(self):
        self.f = fixture(self)
        self.cfg = dict(self.f.config, wallet_read_batch=1, wallet_summary_batch=1,
                        wallet_rpc_batch=1, wallet_proof_batch=1, wallet_royalty_batch=1)
        self.p = Projection(self.cfg, self.f.rpc)
        self.block = dict(blockHash=self.f.rpc.hash(21), requireCanonical=True)
        self.client = Rpc(['https://read.invalid'], self.p.chain, retries=1)
        self.p.rpc = BudgetedRPC(self.client)
        self.target = self.p.contracts['royalties'].address
        self.assets = (addr(0), addr(800), addr(10))
        self.wire = []
        self.correct = None

    def test_requires_full_profile_and_checkpoint_identity(self):
        for flag in (True, 1.0, -1, 2, None, '1'):
            with self.assertRaisesRegex(ValueError, 'Royalty reader'):
                Projection(dict(self.cfg, wallet_royalty_batch=flag), self.f.rpc)
        with self.assertRaisesRegex(ValueError, 'Royalty reader'):
            Projection(dict(self.cfg, wallet_proof_batch=0), self.f.rpc)
        earlier = self.cfg.copy()
        del earlier['wallet_royalty_batch']
        old = Projection(earlier, self.f.rpc)
        self.assertNotIn('wallet_royalty_batch', identity(old.earnings_history))
        self.assertEqual(identity(self.p.earnings_history)['wallet_royalty_batch'], 1)
        pins = source_identity(2)
        self.assertEqual(pins['frontend_api/read_batch/WalletRoyaltyBatch.json'], reader.ARTIFACT_SHA256)
        self.assertEqual(pins['frontend_api/read_batch/WalletRoyaltyBatch.sol'], reader.SOURCE_SHA256)
        self.assertIn('frontend_api/royalty_batch.py', pins)
        self.assertFalse(self.p._rpc_groups)
        with request_scope(), scope(self.p), self.assertRaises(ValueError):
            reader.prime_ledger(self.p, self.block, 3)

    def serve(self, _, body):
        req = json.loads(body)
        self.wire.append(req['method'])
        if req['method'] == 'eth_chainId':
            value = hex(self.p.chain)
        else:
            self.assertEqual(req['method'], 'eth_call')
            tx, anchor = req['params']
            self.assertEqual(anchor, self.block)
            raw = bytes.fromhex(tx.pop('data')[2:])
            self.assertEqual(tx, dict(gas=hex(24_000_000), value='0x0', **{'from':addr(0)}))
            prefix = reader._creation()
            self.assertTrue(raw.startswith(prefix))
            args = raw[len(prefix):]
            mode = int.from_bytes(args[32:64], 'big')
            tail = self.assets if mode else ()
            self.assertEqual(args.hex(), words(self.target, mode, 3, 128, len(tail), *tail)[2:])
            # Deliberately unequal raw and opening cohorts.
            reply = self.assets if not mode else (1, mode, 3, 4, mode, 5, 6, mode, 7)
            header = keccak256(b'PoPL.WalletRoyaltyBatch.v1') + self.p.chain.to_bytes(32, 'big') + keccak256(args)
            self.correct = '0x'+header.hex()+words(len(reply), *reply)[2:]
            value = self.correct
        return json.dumps(dict(id=req['id'], jsonrpc='2.0', result=value)).encode()

    def test_raw_effective_separation_no_duplicate_or_cross_scope(self):
        self.p._rpc_groups = True
        with patch.object(self.client, '_read_http', side_effect=self.serve):
            for _ in range(2):
                budget = Budget()
                with request_scope(budget), scope(self.p):
                    for repeat in range(2):
                        reader.prime_ledger(self.p, self.block, 3)
                        prime_royalties(self.p, self.block, self.assets)
                        reader.prime_ledger(self.p, self.block, 3, assets=self.assets, effective=True)
                    for i, a in enumerate(self.assets):
                        self.assertEqual(self.p._addr('royalties', 'assets(uint256)', i, block=self.block, native=True), a)
                        for name, value in [('eligibleCount',1), ('effectiveEligibleCount',2),
                                            ('allocationCursor',(1,4,6)[i]), ('eligibleWeight',(3,5,7)[i])]:
                            self.assertEqual(self.p._uint('royalties', name+'(address)', a, block=self.block), value)
                    self.assertFalse(cached(self.p, dict(self.block,blockHash=self.f.rpc.hash(22)),
                                            self.target, query('assets(uint256)',0))[0])
                self.assertEqual((1024-budget.calls, 2048-budget.posts), (3,6))
            self.assertEqual(self.wire, ['eth_chainId', 'eth_call']*6)

    def test_bad_reply_never_primes_a_prefix_or_retries(self):
        self.p._rpc_groups = True
        for offset in (2, 66, 130, 194, -1, -2, -3):
            def corrupt(url, raw):
                result = json.loads(self.serve(url, raw))
                if self.wire[-1] == 'eth_call':
                    r = result['result']
                    result['result'] = (r[:-2] if offset == -1 else r+'00' if offset == -2 else r[:-1]+'g'
                                        if offset == -3 else r[:offset]+('0' if r[offset]!='0' else '1')+r[offset+1:])
                return json.dumps(result).encode()
            self.wire.clear()
            with patch.object(self.client, '_read_http', side_effect=corrupt), request_scope(), scope(self.p):
                with self.assertRaises(ProjectionError):
                    reader.prime_ledger(self.p, self.block, 3)
                for i in range(3):
                    self.assertEqual(cached(self.p,self.block,self.target,query('assets(uint256)',i)), (False,None))
                self.assertEqual(self.wire, ['eth_chainId','eth_call'])

    def test_partial_conflict_and_remembered_failure_are_final(self):
        self.p._rpc_groups = True
        with patch.object(self.client, '_read_http', side_effect=self.serve):
            for previous, posts in ((None,0),(words(2),2)):
                with request_scope(), scope(self.p):
                    key = query('assets(uint256)',2)
                    prefetch(self.p,self.block,[(self.target,key,previous)])
                    with self.assertRaises(ProjectionError):
                        reader.prime_ledger(self.p, self.block, 3)
                    self.assertEqual(cached(self.p,self.block,self.target,key), (True,previous))
                    self.assertFalse(cached(self.p,self.block,self.target,query('assets(uint256)',0))[0])
                    self.assertEqual(len(self.wire),posts)

    def test_invalid_selection_or_anchor_never_sends(self):
        self.p._rpc_groups = True
        with patch.object(self.client, '_read_http', side_effect=AssertionError), request_scope(), scope(self.p):
            for args in [(0,()), (66,()), (True,()), (3,self.assets[::-1]), (2,self.assets),
                         (3,(addr(0),addr(7),addr(7)))]:
                with self.assertRaises(ValueError):
                    reader.prime_ledger(self.p,self.block,args[0],assets=args[1])
            for block in ['latest',dict(self.block,requireCanonical=1),dict(self.block,blockNumber='0x15')]:
                with self.assertRaises(ValueError):
                    reader.prime_ledger(self.p,block,3)

    def test_work_limit_and_wrong_chain_stop_before_data(self):
        self.p._rpc_groups = True
        def wrong(url, raw):
            value = json.loads(self.serve(url, raw))
            value['result'] = hex(self.p.chain+1)
            return json.dumps(value).encode()
        for budget, send, kind in [(Budget(posts=1),self.serve,WorkLimit), (Budget(),wrong,ProjectionError)]:
            self.wire.clear()
            with patch.object(self.client,'_read_http',side_effect=send), request_scope(budget), scope(self.p):
                with self.assertRaises(kind):
                    reader.prime_ledger(self.p,self.block,3)
                self.assertEqual(self.wire,['eth_chainId'])
