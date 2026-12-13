"""V12 account window transport through both codecs, budgets and cache."""
import json
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from frontend_api import canonical_cache as cache, read_batch, summary_batch
from frontend_api.service import ProjectionError, ZERO
from frontend_api.wallet_http import WalletHTTP
from frontend_api.wallet_transport import transport
from tests_python.test_wallet_aggregate_v2 import ExactEvents, ZZZ, query
from tests_python.test_wallet_summary_all import SummaryRPC
from zzz_ops.errors import WorkLimit
from zzz_ops.rpc import Rpc
from zzz_ops.work_budget import Budget, BudgetedRPC, request_scope


class Windows(unittest.TestCase):
    def setUp(self):
        events = ExactEvents(54, royalty_count=4, unit_scale=2**72 + 1)
        self.chain = SummaryRPC(events)
        self.ids = tuple(sorted(events.ids))
        for i in self.ids:
            self.chain.put('vault', 'nftStatus(uint256)', (i,), (1,))
            self.chain.put('nft', 'currentLPValue(uint256)', (i,), (1, i//3))
        self.client = Rpc(['https://read.invalid'], self.chain.chain, retries=1)
        self.p = SimpleNamespace(
            rpc=BudgetedRPC(self.client), _rpc_groups=True, wallet_proof_batch=1,
            wallet_transport_batch=1, wallet_binding_batch=1, lineage=None, canonical_schema=12,
            mint_integration_version=3, chain=self.chain.chain, assets=set(events.assets),
            contracts={key: SimpleNamespace(address=v) for key, v in self.chain.roles.items()})
        self.at = self.chain.block
        self.posts = []
        self.failure = None

    def send(self, url, data):
        self.assertEqual('https://read.invalid',url)
        self.assertLessEqual(len(data),65536)
        payload = json.loads(data)
        batch = type(payload) is list
        rows = payload if batch else [payload]
        peer = rows[0]['id'] >= 1 << 32
        self.posts.append((peer,rows[0]['method'],len(rows)))
        self.assertLessEqual(len(rows),6)
        replies = []
        for row in rows:
            if row['method'] == 'eth_chainId':
                value = hex(self.chain.chain + int(peer and self.failure=='chain'))
            else:
                self.assertEqual(row['method'],'eth_call')
                tx, tag = row['params']
                self.assertEqual(tag,self.at)
                value = self.chain.constructor(tx)
            replies.append(dict(jsonrpc='2.0', id=row['id'], result=value))
        if peer and rows[0]['method']=='eth_call':
            if self.failure=='digest':
                last = replies[-1]
                last['result'] = last['result'][:130]+'0'*64+last['result'][194:]
            if self.failure=='revert':
                replies[-1].pop('result')
                replies[-1]['error'] = dict(code=-32000,message='revert')
        raw = json.dumps(replies[::-1] if batch else replies[0]).encode()
        self.assertLessEqual(len(raw),65536)
        return raw

    def exercise(self, n, earnings):
        ids = self.ids[:n]
        args = ((ZERO, ZZZ),self.chain.events.royalties) if earnings else None
        seen=[]
        for chunk, rows in read_batch.account_groups(self.p, self.at, ids, earnings=args):
            with cache.completed_account_group(self.p):
                if rows is None:
                    if earnings:
                        read_batch.prefetch_accounts(self.p,self.at,chunk,*args)
                    else:
                        summary_batch.prefetch_accounts(self.p,self.at,chunk)
                else:
                    self.assertLessEqual(len(rows),135)
                    cache.prefetch(self.p,self.at,rows)
                    for target, data, value in rows:
                        self.assertEqual(value,self.chain.values[target,data])
                for i in chunk:
                    key = (self.chain.roles['nft'],query('ownerOf(uint256)',i))
                    self.assertEqual(cache.cached(self.p,self.at,*key),(True,self.chain.values[key]))
                    seen.append(i)
            self.assertEqual(cache.cached(self.p,self.at,*key),(False,None))
        self.assertEqual(tuple(seen),ids)

    def test_exact_windows_partial_tails_and_reverse_ids(self):
        for earnings in (False,True):
            for n,groups in ((15,[5]), (16,[6]), (18,[6]), (19,[6,1]), (33,[6,5]),
                             (34,[6,6]), (36,[6,6]), (46,[6,6,4]), (54,[6,6,6])):
                self.posts.clear()
                budget = Budget(calls=(n+2)//3, posts=2*len(groups))
                with self.subTest(n=n,earnings=earnings), request_scope(budget), \
                        patch.object(WalletHTTP,'read',side_effect=self.send), transport(self.p), cache.scope(self.p):
                    self.exercise(n,earnings)
                    self.assertEqual((budget.calls,budget.posts),(0,0))
                    self.assertEqual([x[2] for x in self.posts if x[1]=='eth_call'],groups)
                    if n>=34:
                        self.assertTrue(any(x[0] for x in self.posts))
                        self.assertEqual([x[1] for x in self.posts[:2]],['eth_chainId']*2)

    def test_bad_sibling_never_yields_the_first_group(self):
        for fault in ('chain','digest','revert'):
            self.failure=fault
            self.posts.clear()
            with self.subTest(fault=fault), request_scope(), patch.object(WalletHTTP,'read',side_effect=self.send), \
                    transport(self.p), cache.scope(self.p):
                with self.assertRaises(ProjectionError):
                    next(read_batch.account_groups(self.p,self.at,self.ids[:36]))
                self.assertFalse(any(x[1]=='eth_call' for x in self.posts) if fault=='chain' else len(self.posts)!=4)
                key=(self.chain.roles['nft'],query('ownerOf(uint256)',self.ids[0]))
                self.assertEqual(cache.cached(self.p,self.at,*key),(False,None))

    def test_refuse_cross_window_duplicates_and_shared_budget_exhaustion(self):
        with request_scope(Budget(calls=11)), patch.object(WalletHTTP,'read',side_effect=self.send), \
                transport(self.p), cache.scope(self.p):
            with self.assertRaises(ValueError):
                next(read_batch.account_groups(self.p,self.at,self.ids[:18]+self.ids[17:35]))
            self.assertFalse(self.posts)
            with self.assertRaises(WorkLimit):
                next(read_batch.account_groups(self.p,self.at,self.ids[:36]))
            self.assertFalse(any(x[1]=='eth_call' for x in self.posts))

    def test_preexisting_exact_account_remains_in_scope(self):
        with request_scope(), patch.object(WalletHTTP,'read',side_effect=self.send), \
                transport(self.p), cache.scope(self.p):
            summary_batch.prefetch_accounts(self.p,self.at,self.ids[:3])
            self.posts.clear()
            first,rows=next(read_batch.account_groups(self.p,self.at,self.ids[:36]))
            self.assertIsNone(rows)
            self.assertEqual(first,self.ids[:15])
            self.assertFalse(self.posts)
            self.assertEqual(summary_batch.prefetch_accounts(self.p,self.at,first),4)
            self.assertEqual([x[2] for x in self.posts],[4,4])
