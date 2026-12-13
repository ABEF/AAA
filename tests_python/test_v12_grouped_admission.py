"""Only new grouped wallet-worker boundaries, using synthetic read-only RPC."""
import json
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from frontend_api import canonical_cache as cache
from frontend_api.service import Projection, ProjectionError, ZERO
from frontend_api.worker import WorkerClient
from zzz_ops.abi import calldata, keccak256
from zzz_ops.errors import RpcError, WorkLimit
from zzz_ops.rpc import Rpc
from zzz_ops.work_budget import Budget, BudgetedRPC, request_scope


def addr(i):
    return '0x'+f'{i:040x}'


BLOCK = {'blockHash': '0x'+'ef'*32, 'requireCanonical': True}


class AdmissionTests(unittest.TestCase):
    def setUp(self):
        self.rpc = Rpc(['https://read.invalid'], 31337, retries=1)
        self.p = SimpleNamespace(_rpc_groups=True, rpc=BudgetedRPC(self.rpc), lineage=None)
        self.calls = []

    def test_listener_requires_private_read_worker_and_original_v12(self):
        from tests_python.test_v12_earnings_history import fixture
        f = fixture(self)
        config = dict(f.config, wallet_read_batch=1, wallet_summary_batch=1, wallet_rpc_batch=1)
        with self.assertRaisesRegex(ValueError, 'original V12'):
            Projection(dict(config, wallet_summary_batch=0), f.rpc)
        with self.assertRaisesRegex(ValueError, 'original V12'):
            legacy = dict(config, mint_integration_version=2, protocol_policy_version=1)
            del legacy['mint_artwork_profile'], legacy['canonical_schema']
            Projection(legacy, f.rpc)
        self.assertFalse(Projection(config, f.rpc)._rpc_groups)
        for value in (True, '1', 2, None):
            with self.assertRaisesRegex(ValueError, 'original V12'):
                Projection(dict(config, wallet_rpc_batch=value), f.rpc)
        with self.assertRaisesRegex(ValueError, 'read-only checkpoint'):
            WorkerClient(config)
        with self.assertRaises(ValueError):
            WorkerClient(config, activation_config={}, reuse_checkpoint_admission=True)

    def test_late_group_error_and_retention_limits_publish_no_partial_replies(self):
        items = [addr(i) for i in range(1, 18)]
        with request_scope(), cache.scope(self.p):
            state = cache._current.get()
            with patch('frontend_api.wallet_rpc_batch.read',
                       side_effect=[('0x60',)*16, RpcError('missing final reply')]):
                with self.assertRaises(ProjectionError):
                    cache.prime(self.p, BLOCK, 'eth_getCode', items)
            with patch('frontend_api.wallet_rpc_batch.read', return_value=('0x60',)), \
                    patch.object(cache, 'MAX_RETAINED_BYTES', 1):
                with self.assertRaises(WorkLimit):
                    cache.prime(self.p, BLOCK, 'eth_getCode', [items[0]])
            self.assertEqual((state.replies, state.failures, state.retained_bytes), ({},set(),0))

    def test_missing_currency_code_cannot_trigger_decimals_or_erase_other_currency(self):
        p = object.__new__(Projection)
        p.rpc, p._rpc_groups, p.lineage = self.p.rpc, True, None
        p.wallet_read_batch, p.accounting_version = 1, 7
        p.royalty_reporting = SimpleNamespace(schema=5)
        p.contracts = {k: SimpleNamespace(address=addr(i)) for i, k in
                       enumerate(('rewards','royalties','principal_exit'), 1)}
        expected = '0x'+keccak256(b'\x60').hex()
        p.assets = {a: SimpleNamespace(address=a, decimals=18, code_hash=expected)
                    for a in (ZERO, addr(20), addr(21), addr(22))}
        values = {(addr(3),calldata('currentZZZ()')):20}
        for role, ids in ((1,(0,20)), (2,(0,21,22))):
            values[addr(role),calldata('assetCount()')] = len(ids)
            for i, token in enumerate(ids):
                values[addr(role),calldata('assets(uint256)',i)] = token
        def respond(row):
            method = row['method']
            if method == 'eth_chainId':
                result = '0x7a69'
            else:
                tx, block = row['params']
                self.assertEqual(BLOCK, block)
                if method == 'eth_getCode':
                    result = '0x' if tx == addr(21) else '0x60'
                else:
                    if tx['data'] == calldata('decimals()'):
                        self.calls.append(tx['to'])
                        self.assertNotEqual(tx['to'], addr(21))
                        result = '0x' if tx['to']==addr(22) else '0x'+f'{18:064x}'
                    else:
                        result = '0x'+f"{values[tx['to'],tx['data']]:064x}"
            return dict(id=row['id'],jsonrpc='2.0',result=result)
        def transport(url, data):
            req = json.loads(data)
            return json.dumps([respond(r) for r in reversed(req)] if type(req) is list else respond(req)).encode()
        with patch.object(self.rpc, '_read_http', side_effect=transport), request_scope(), cache.scope(p):
            health = {}
            self.assertEqual(p._admitted(BLOCK, asset_health=health),
                             ([ZERO,addr(20)], [ZERO,addr(21),addr(22)]))
            self.assertEqual(health,{ZERO:True, addr(20):True,addr(21):False,addr(22):False})
            with self.assertRaises(RpcError):
                p._admitted(BLOCK)
            self.assertCountEqual(self.calls,[addr(20),addr(22)])

    def test_same_block_duplicate_reads_do_not_reset_the_budget(self):
        budget = Budget(calls=1, posts=2)
        def transport(url, data):
            req, = json.loads(data)
            result = '0x7a69' if req['method']=='eth_chainId' else '0x60'
            return json.dumps([dict(id=req['id'],jsonrpc='2.0',result=result)]).encode()
        with patch.object(self.rpc, '_read_http',side_effect=transport), request_scope(budget), cache.scope(self.p):
            for _ in range(2):
                cache.prime(self.p, BLOCK, 'eth_getCode', [addr(1),addr(1)])
                self.assertEqual(self.p.rpc.call('eth_getCode',[addr(1), BLOCK]), '0x60')
            self.assertEqual((budget.calls,budget.posts), (0,0))
            with self.assertRaises(WorkLimit):
                cache.prime(self.p, dict(BLOCK,blockHash='0x'+'1'*64), 'eth_getCode', [addr(1)])
