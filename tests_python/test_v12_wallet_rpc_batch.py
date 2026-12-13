"""V12 static read batches, exercising the real RPC client with no network."""
import copy
import json
import unittest
from unittest.mock import patch

from frontend_api.wallet_rpc_batch import read
from zzz_ops.abi import calldata
from zzz_ops.errors import RpcError, WorkLimit
from zzz_ops.rpc import Rpc
from zzz_ops.work_budget import Budget, request_scope


TARGET = '0x' + 'ab' * 20
BLOCK = {'blockHash': '0x' + 'ac' * 32, 'requireCanonical': True}
CHAIN = 4663


def getter(signature, *args):
    return 'eth_call', [dict(to=TARGET, data=calldata(signature, *args)), BLOCK.copy()]


def inputs():
    return [getter('decimals()'), getter('assets(uint256)', 2),
            ('eth_getCode', [TARGET, BLOCK.copy()]),
            *(getter(name + '(address)', TARGET) for name in
              ('eligibleCount', 'eligibleWeight', 'allocationCursor'))]


def expected(query, index):
    return '0x60006000' if query[0] == 'eth_getCode' else '0x' + f'{index+1:064x}'


class WalletStaticBatch(unittest.TestCase):
    def exercise(self, queries, amend=None, *, budget=None):
        rpc = Rpc(['https://read.invalid'], CHAIN, retries=1)
        self.sent = []
        self.ids = set()
        original = copy.deepcopy(queries)

        def transport(url, data):
            self.assertEqual('https://read.invalid', url)
            batch = json.loads(data)
            phase = len(self.sent)
            self.sent.append(batch)
            self.assertLess(phase, 2, 'Never fall back to a scalar request')
            self.assertIs(type(batch), list)
            self.assertEqual(len(original), len(batch))
            replies = []
            for index, row in enumerate(batch):
                self.assertIs(type(row['id']), int)
                self.assertNotIn(row['id'], self.ids)
                self.ids.add(row['id'])
                method, params = original[index] if phase else ('eth_chainId', [])
                self.assertEqual(dict(method=method, params=params, jsonrpc='2.0', id=row['id']), row)
                result = expected(original[index], index) if phase else hex(CHAIN)
                replies.append(dict(jsonrpc='2.0', id=row['id'], result=result))
            if amend:
                override = amend(phase, replies)
                if override is not None:
                    return override
            return json.dumps(replies[::-1]).encode()

        with patch.object(rpc, '_read_http', side_effect=transport), request_scope(budget):
            result = read(rpc, queries)
        self.assertEqual(original, queries)
        return result

    def test_out_of_order_exact_results_and_shared_budget(self):
        for size in (1, 6, 16):
            with self.subTest(count=size):
                queries = inputs() + [getter('assets(uint256)', n + 3) for n in range(10)]
                queries = queries[:size]
                budget = Budget(calls=size, posts=2)
                with request_scope(budget):
                    result = self.exercise(queries)
                self.assertEqual(tuple(expected(q, i) for i, q in enumerate(queries)), result)
                self.assertEqual((0, 0), (budget.calls, budget.posts))
                self.assertEqual(2, len(self.sent))

    def test_per_row_revert_is_unavailable_without_changing_other_results(self):
        def revert(phase, rows):
            if phase:
                rows[3].pop('result')
                rows[3]['error'] = dict(code=-32000, message='execution reverted')
        queries = inputs()
        self.assertEqual(tuple(None if i == 3 else expected(q, i) for i, q in enumerate(queries)),
                         self.exercise(queries, revert))

    def test_exact_card_getters_and_rejected_padding(self):
        queries = [getter('claimable(uint256,address)', 2**256-1, TARGET),
                   getter('eligibleFor(uint256,address)', 1, TARGET),
                   getter('pending(address)', TARGET), getter('effectiveEligibleCount(address)', TARGET)]
        self.assertEqual(self.exercise(queries), tuple(expected(q,i) for i,q in enumerate(queries)))
        for data in (queries[0][1][0]['data'][:74]+'f'*64,
                     queries[1][1][0]['data'][:10]+'0'*128,
                     calldata('assets(uint256)', 65)):
            with self.assertRaises(ValueError):
                self.exercise([('eth_call', [dict(to=TARGET,data=data),BLOCK])])
            self.assertEqual(self.sent, [])

    def test_only_bounded_approved_calls_at_one_canonical_hash(self):
        bad = [[], [getter('assets(uint256)', i) for i in range(17)],
               [getter('balanceOf(address)', TARGET)], [('eth_blockNumber', [])]]
        for tag in ('latest', dict(BLOCK, blockHash='0x'+'af'*32),
                    dict(BLOCK, requireCanonical=False), dict(BLOCK, requireCanonical=1),
                    dict(BLOCK, blockHash='0x'+'AC'*32), dict(BLOCK, blockNumber='0x1')):
            queries = inputs()
            queries[2][1][1] = tag
            bad.append(queries)
        for override in (dict(value='0x0'), {'from': TARGET}, dict(to='0xabc'),
                         dict(data=calldata('assets(uint256)', 1)[:10]),
                         dict(data=calldata('decimals()')+'00'*32)):
            queries = inputs()
            queries[0][1][0].update(override)
            bad.append(queries)
        for n, queries in enumerate(bad):
            with self.subTest(case=n):
                with self.assertRaises((RpcError, ValueError)):
                    self.exercise(queries)
                self.assertEqual([], self.sent)

    def test_malformed_envelopes_never_admit_a_partial_batch(self):
        def broken(rows, fault):
            if fault == 'duplicates':
                rows[0]['id'] = rows[1]['id']
            elif fault == 'missing':
                rows.pop()
            elif fault == 'extra':
                rows.append(dict(rows[0], id=9999))
            elif fault == 'unknown':
                rows[0]['id'] = 9999
            elif fault == 'type':
                rows[0]['id'] = True
            elif fault == 'version':
                rows[0]['jsonrpc'] = '1.0'
            elif fault == 'empty':
                rows[0].pop('result')
            elif fault == 'ambiguous':
                rows[0]['error'] = dict(code=-32000, message='execution reverted')
            elif fault == 'bad_error':
                rows[0].pop('result')
                rows[0]['error'] = dict(code=True, message='execution reverted')
            elif fault == 'duplicate_field':
                return json.dumps(rows).replace('"id":', '"id":0,"id":', 1).encode()
            elif fault == 'object':
                return json.dumps(rows[0]).encode()
            else:
                raise AssertionError(fault)
        for target in (0, 1):
            for fault in ('duplicates','missing','extra','unknown','type','version',
                          'empty','ambiguous','bad_error','duplicate_field','object'):
                with self.subTest(phase=target, fault=fault):
                    def amend(phase, rows):
                        if phase == target:
                            return broken(rows, fault)
                    with self.assertRaises((RpcError, ValueError)):
                        self.exercise(inputs(), amend)
                    self.assertEqual(target+1, len(self.sent))

    def test_wrong_chain_and_noncanonical_or_oversized_results(self):
        for target, index, values in (
                (0, 4, ['0x1', '0x0'+hex(CHAIN)[2:], CHAIN, None]),
                (1, 0, ['0x', '0x00', '0x'+'00'*33, '0x'+'gg'*32, 0, None]),
                (1, 2, ['0x', '0x123', '0x'+'00'*24577, '0xgg', None])):
            for n, value in enumerate(values):
                with self.subTest(phase=target, index=index, case=n):
                    def amend(phase, rows):
                        if phase == target:
                            rows[index]['result'] = value
                    with self.assertRaises((RpcError, ValueError)):
                        self.exercise(inputs(), amend)
                    self.assertEqual(target+1, len(self.sent))

    def test_budget_and_transport_failures_never_continue(self):
        for calls, posts in ((5,2), (6,1)):
            with self.subTest(calls=calls, posts=posts), self.assertRaises(WorkLimit):
                self.exercise(inputs(), budget=Budget(calls=calls, posts=posts))
            self.assertLess(len(self.sent), 2)
        for target in (0, 1):
            def timeout(phase, rows):
                if phase == target:
                    raise TimeoutError('synthetic timeout')
            with self.subTest(phase=target), self.assertRaises(RpcError):
                self.exercise(inputs(), timeout)
            self.assertEqual(target+1, len(self.sent))
