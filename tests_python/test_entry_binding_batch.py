"""Affected Entry-only checks with the real readers and synthetic V12 responses."""
import json
from pathlib import Path
import runpy
import unittest
from unittest.mock import patch

from frontend_api.activation import ActivationTransactions
from frontend_api.entry_binding_batch import Proof, _plan
from frontend_api.service import Projection, ProjectionError
from frontend_api.wallet_http import WalletHTTP
from tests_python.test_v12_preparation import setup, addr, data
from zzz_ops.errors import RpcError, WorkLimit
from zzz_ops.work_budget import Budget, request_scope

decode = runpy.run_path(str(Path(__file__).resolve().parents[1]/'rehearsal/popl-browser/entry_proof.py'))['decode']


def builder(f):
    p = Projection(dict(f.config, rpc_urls=['https://read.invalid']), clock=lambda:4000)
    fee = dict(f.activation_config['fee_policy'], max_gas_limit='32000000', max_network_fee_wei=str(10**18))
    return p, dict(f.activation_config, projection_sha256=p.identity, fee_policy=fee,
                   schema=2, entry_rpc_batch=1, entry_http_reuse=1)


class EntryBindings(unittest.TestCase):
    def preview(self, f, *, compact=True, change=None, budget=None):
        p, cfg = builder(f)
        if compact:
            cfg['entry_binding_batch'] = 1
        entry = ActivationTransactions(p, cfg)
        self.groups, self.getters = [], []
        anchor = None

        def direct(tx, at):
            self.getters.append((tx['to'],tx['data']))
            return f.call('eth_call', [tx,at])

        def response(method, params):
            nonlocal anchor
            if method == 'eth_chainId':
                return hex(p.chain)
            if method == 'eth_getBlockByHash':
                self.assertEqual(params,[anchor['hash'],False])
                return dict(anchor,gasLimit=hex(40_000_000))
            if method == 'eth_call':
                tx, at = params
                self.assertEqual(at, dict(blockHash=anchor['hash'],requireCanonical=True))
                if 'to' not in tx:
                    rows, prefix = decode(tx)
                    self.groups.append(len(rows))
                    values = [direct(row, at) for row in rows]
                    raw = prefix+''.join(v[2:] for v in values)
                    return change(rows,raw) if change else raw
                if 'from' not in tx:
                    return direct(tx, at)
            value = f.call(method,params)
            if method == 'eth_getBlockByNumber':
                anchor = value
            return value

        def read(url, raw):
            self.assertEqual(url,'https://read.invalid')
            rows = json.loads(raw)
            batch = type(rows) is list
            replies = [dict(id=row['id'],jsonrpc='2.0',result=response(row['method'],row['params']))
                       for row in (rows if batch else [rows])]
            return json.dumps(replies[::-1] if batch else replies[0]).encode()

        with patch.object(WalletHTTP,'read',side_effect=read), request_scope(budget) as b:
            draft = entry.prepare(f.request)
            self.assertEqual(draft['provenance'].pop('activation_configuration_sha256'),entry.config.identity)
            return draft, self.getters, b.calls

    def test_explicit_config_and_exact_membership(self):
        p, cfg = builder(setup(self))
        old = ActivationTransactions(p,cfg)
        self.assertFalse(old.config.entry_binding_batch)
        for flag in (0, True, False, '1', 1.0, None, 2):
            with self.assertRaises(ValueError):
                ActivationTransactions(p,dict(cfg, entry_binding_batch=flag))
        cfg['entry_binding_batch'] = 1
        self.assertNotEqual(old.config.identity, ActivationTransactions(p,cfg).config.identity)
        del cfg['entry_http_reuse']
        with self.assertRaises(ValueError):
            ActivationTransactions(p,cfg)
        roles, plan, _ = _plan('portfolio')
        pins = {k:addr(i+1) for i,k in enumerate(roles)}
        rows = [(pins[roles[i]],selector) for i,selector in plan]
        for mismatch in (rows[:-1], rows+[rows[0]], list(dict.fromkeys(rows))):
            with self.assertRaises(RpcError):
                Proof('portfolio',pins,mismatch)

    def test_two_legs_exact_getters_and_work_charges(self):
        for growth in (False,True):
            f = setup(self,increase=growth,residual=True)
            before, direct, budget = self.preview(f,compact=False)
            after, expanded, remaining = self.preview(f)
            self.assertEqual(self.groups,[105,125,71])
            self.assertCountEqual(direct,expanded)
            self.assertEqual((before,budget),(after,remaining))
            legs = after['liquidity_context']['portfolio']['physical_legs']
            self.assertEqual([x['lp_token_id'] for x in legs],['123','124'])
            self.assertEqual(f.trace_count,4)

    def test_opening_approval_does_not_read_an_invented_portfolio(self):
        f = setup(self,asset=addr(20),approval=True)
        f.put(f.c['vault'],'poolBucket(bytes32)',(f.pool,),(0,))
        f.put(f.c['vault_canonical'],'bucketIdentity(bytes32)',(f.pool,),(f.bucket,))
        f.put(f.c['strategy'],'target(bytes32)',(f.pool,),(f.q.lower % 2**256,f.q.upper,2**96))
        before, direct, budget = self.preview(f,compact=False)
        after, expanded, remaining = self.preview(f)
        self.assertEqual(self.groups,[105,125])
        self.assertCountEqual(direct,expanded)
        self.assertEqual((before,budget),(after,remaining))
        self.assertEqual(after['kind'],'approval_required')
        self.assertEqual(f.trace_count,0)

    def test_reject_proof_mismatch_without_retry(self):
        for count in (105,125,71):
            f = setup(self,increase=True)
            def damage(rows, raw):
                if len(rows) == count:
                    return raw[:130]+'f'*64+raw[194:]
                return raw
            with self.assertRaises((RpcError,ProjectionError)):
                self.preview(f,change=damage)
            self.assertEqual(self.groups,[105,125,71][:[105,125,71].index(count)+1])
            self.assertEqual(f.trace_count,0)

    def test_repeated_execution_binding_and_residual_owner_still_checked(self):
        f = setup(self,increase=True)
        def alter(rows, raw):
            if len(rows) == 125:
                indices = [i for i,row in enumerate(rows) if row['data']==data('executionStrategy()')]
                self.assertEqual(len(indices),2)
                offset = 258+64*indices[1]
                return raw[:offset]+'0'*64+raw[offset+64:]
            return raw
        with self.assertRaises(ProjectionError):
            self.preview(f,change=alter)
        self.assertEqual(self.groups,[105,125])
        self.assertEqual(f.trace_count,0)
        f = setup(self,increase=True,residual=True)
        f.put(f.c['position_manager'],'ownerOf(uint256)',(124,),(addr(888),))
        with self.assertRaisesRegex(ProjectionError,'aggregate principal'):
            self.preview(f)
        self.assertEqual(self.groups,[105,125,71])
        self.assertEqual(f.trace_count,0)

    def test_short_budget_stops_before_constructor_and_unsealed_cannot_start(self):
        f = setup(self)
        with self.assertRaises(WorkLimit):
            self.preview(f,budget=Budget(calls=100))
        self.assertFalse(self.groups)
        f.put(f.c['access'],'isSealed()',values=(0,))
        with self.assertRaisesRegex(ProjectionError,'not sealed'):
            self.preview(f)
        self.assertFalse(self.groups)
        self.assertEqual(f.trace_count,0)
