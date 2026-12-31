"""V12 unsigned entry prefetch. Use real request limits and a wire-only fake."""
import json
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from frontend_api.entry_rpc_batch import _Stage, validate
from zzz_ops.abi import calldata
from zzz_ops.errors import RpcError, WorkLimit
from zzz_ops.rpc import Rpc
from zzz_ops.work_budget import Budget, BudgetedRPC, request_scope


CHAIN = 4663
BLOCK = dict(blockHash='0x' + 'ab' * 32, requireCanonical=True)
TARGET = '0x' + '12' * 20
ACCESS = (TARGET, calldata('access()'))
VAULT = (TARGET, calldata('vault()'))


def getter(call, block=None):
    return [dict(to=call[0], data=call[1]), BLOCK.copy() if block is None else block]


def word(n):
    return '0x' + f'{n:064x}'


class EntryBatchTests(unittest.TestCase):
    def wire(self, amend=None, *, scalar=False):
        rpc = Rpc(['https://read.invalid'], CHAIN, retries=1)
        self.posts, ids = [], set()

        def respond(url, body):
            self.assertEqual(url, 'https://read.invalid')
            sent = json.loads(body)
            self.posts.append(sent)
            batch = type(sent) is list
            self.assertTrue(batch or scalar, 'unexpected scalar retry')
            rows = sent if batch else [sent]
            self.assertTrue(1 <= len(rows) <= 16)
            replies = []
            for i, row in enumerate(rows):
                self.assertIs(type(row['id']), int)
                self.assertNotIn(row['id'], ids)
                ids.add(row['id'])
                self.assertEqual(row['jsonrpc'], '2.0')
                if row['method'] == 'eth_chainId':
                    self.assertEqual(row['params'], [])
                    value = hex(CHAIN)
                else:
                    self.assertEqual(row['params'][1], BLOCK)
                    self.assertIn(row['method'], ('eth_call', 'eth_getCode'))
                    value = ('0x6000' if row['method'] == 'eth_getCode' else
                             word(i + 1) if batch else word(999))
                replies.append(dict(id=row['id'], jsonrpc='2.0', result=value))
            if amend:
                amend(len(self.posts), replies)
            return json.dumps(replies[::-1] if batch else replies[0]).encode()

        rpc._read_http = respond
        return SimpleNamespace(chain=CHAIN, rpc=BudgetedRPC(rpc))

    def test_policy_is_typed_and_excludes_wallet_modes(self):
        p = SimpleNamespace(accounting_version=7, mint_integration_version=3)
        cfg = SimpleNamespace(execution_price_version=1, routing_version=3)
        policy = dict(schema=2, entry_rpc_batch=1)
        validate(p, cfg, policy)
        for flag in (True, False, '1', 1.0, 0, None, 2):
            with self.subTest(flag=flag), self.assertRaises(ValueError):
                validate(p, cfg, dict(policy, entry_rpc_batch=flag))
        with self.assertRaises(ValueError):
            validate(p, cfg, dict(policy, schema=1))
        for obj, key, wrong in ((p, 'accounting_version', 6), (p, 'mint_integration_version', 2),
                                (p, 'wallet_rpc_batch', 1), (p, 'wallet_read_batch', 1),
                                (cfg, 'execution_price_version', 0), (cfg, 'routing_version', 2)):
            with self.subTest(key=key), patch.object(obj, key, wrong, create=True), self.assertRaises(ValueError):
                validate(p, cfg, policy)

    def test_mixed_abi_widths_are_bound_to_response_id(self):
        calls = [ACCESS, (TARGET, calldata('latestRoundData()')),
                 (TARGET, calldata('get(bytes32)', word(3)))]
        for widths in ((1, 5, 14), (1, 14, 5), (1, 4, 14), (1, 5, 15)):
            def amend(post, rows):
                if post == 2:
                    for row, n in zip(rows, widths, strict=True):
                        row['result'] = '0x' + 'ab'*32*n
            with self.subTest(widths=widths), request_scope():
                p = self.wire(amend)
                if widths == (1, 5, 14):
                    stage = _Stage(p, BLOCK, [], calls)
                    for key, n in zip(calls, widths, strict=True):
                        self.assertEqual(stage.call('eth_call', getter(key)), '0x'+'ab'*32*n)
                    stage.finish()
                else:
                    with self.assertRaises(RpcError):
                        _Stage(p, BLOCK, [], calls)
                self.assertEqual(len(self.posts), 2)

    def test_duplicates_keep_their_own_ids_results_and_logical_budget(self):
        calls = [ACCESS, VAULT, ACCESS]
        with request_scope(Budget(calls=3, posts=2)) as b:
            stage = _Stage(self.wire(), BLOCK.copy(), [], calls)
            self.assertEqual((b.calls, b.posts), (0, 0))
            self.assertEqual([r['method'] for r in self.posts[0]], ['eth_chainId'] * 3)
            self.assertEqual([r['params'] for r in self.posts[1]], list(map(getter, calls)))
            for i, call in enumerate(calls):
                self.assertEqual(stage.call('eth_call', getter(call)), word(i + 1))
            stage.finish()
            self.assertEqual(len(self.posts), 2)

    def test_chain_and_response_failures_do_not_fall_back_to_scalar(self):
        for case in ('wrong_chain', 'duplicate', 'missing', 'unknown', 'bool', 'rpc_error',
                     'short', 'long', 'empty_code', 'odd_code', 'oversized_code'):
            with self.subTest(case=case), request_scope():
                def amend(post, rows):
                    if case == 'wrong_chain':
                        rows[-1]['result'] = '0x1'
                    elif case == 'bool':
                        # JSON true compares equal to the first wire ID in Python.
                        rows[0]['id'] = True
                    elif post == 2:
                        if case == 'duplicate':
                            rows[-1]['id'] = rows[0]['id']
                        elif case == 'missing':
                            rows.pop()
                        elif case == 'unknown':
                            rows[-1]['id'] = 999
                        elif case == 'rpc_error':
                            rows[-1].pop('result')
                            rows[-1]['error'] = dict(code=-32000, message='private provider text')
                        else:
                            rows[-1]['result'] = {'short': word(1)[:-2], 'long': word(1)+'00',
                                'empty_code': '0x', 'odd_code': '0x600',
                                'oversized_code': '0x'+'00'*24577}[case]

                code = case.endswith('_code')
                with self.assertRaises(RpcError) as refusal:
                    _Stage(self.wire(amend), BLOCK.copy(), [TARGET] if code else [],
                           [] if code else [ACCESS, VAULT])
                self.assertNotIn('private provider text', str(refusal.exception))
                self.assertEqual(len(self.posts), 1 if case in ('wrong_chain', 'bool') else 2)

    def test_exhaustion_stops_before_unbudgeted_work(self):
        for calls, posts, expected in ((1, 2, 0), (2, 1, 1)):
            with self.subTest(calls=calls), request_scope(Budget(calls=calls, posts=posts)):
                with self.assertRaisesRegex(WorkLimit, 'rpc_budget'):
                    _Stage(self.wire(), BLOCK.copy(), [], [ACCESS, VAULT])
                self.assertEqual(len(self.posts), expected)

    def test_second_group_rechecks_every_chain_row(self):
        def amend(post, rows):
            if post == 3:
                rows[-1]['result'] = '0x1'
        with request_scope(Budget(calls=18, posts=4)) as budget:
            with self.assertRaises(RpcError):
                _Stage(self.wire(amend), BLOCK.copy(), [], [ACCESS] * 18)
            self.assertEqual(list(map(len, self.posts)), [16, 16, 2])
            self.assertEqual((budget.calls, budget.posts), (0, 1))

    def test_no_scope_and_oversized_plans_fail_before_transport(self):
        with self.assertRaises(ValueError):
            _Stage(self.wire(), BLOCK.copy(), [], [ACCESS])
        self.assertFalse(self.posts)
        for codes, calls in (([TARGET] * 97, []), ([], [ACCESS] * 161)):
            with request_scope(), self.assertRaises(ValueError):
                _Stage(self.wire(), BLOCK.copy(), codes, calls)
            self.assertFalse(self.posts)

    def test_snapshot_can_expire_between_prefetch_and_consumption(self):
        now = 100
        with self.assertRaisesRegex(WorkLimit, 'snapshot_expired'), request_scope(Budget(clock=lambda: 0)) as budget:
            budget.expire_at(101, lambda: now)
            stage = _Stage(self.wire(), BLOCK.copy(), [TARGET], [])
            now = 101
            stage.call('eth_getCode', [TARGET, BLOCK.copy()])
            self.fail('Accepted expired result before the scope exit check')
        self.assertEqual(len(self.posts), 2)

    def test_other_block_and_unconsumed_plan_are_refused(self):
        for block in (dict(BLOCK, blockHash=word(2)), dict(BLOCK, requireCanonical=False), 'latest'):
            with self.subTest(block=block), request_scope():
                stage = _Stage(self.wire(), BLOCK.copy(), [], [ACCESS])
                with self.assertRaises(RpcError):
                    stage.call('eth_call', getter(ACCESS, block))
                with self.assertRaises(RpcError):
                    stage.finish()
                self.assertEqual(len(self.posts), 2)

    def test_unplanned_getter_keeps_scalar_checks_across_stages(self):
        with request_scope(Budget(calls=3, posts=6)) as budget:
            p = self.wire(scalar=True)
            first = _Stage(p, BLOCK.copy(), [], [ACCESS])
            self.assertEqual(first.call('eth_call', getter(ACCESS)), word(1))
            first.finish()
            with self.assertRaises(RpcError):
                first.call('eth_call', getter(ACCESS))
            second = _Stage(p, BLOCK.copy(), [TARGET], [])
            self.assertEqual(second.call('eth_call', getter(ACCESS)), word(999))
            self.assertEqual(second.call('eth_getCode', [TARGET, BLOCK.copy()]), '0x6000')
            second.finish()
            self.assertEqual([r['method'] for r in self.posts[-2:]], ['eth_chainId', 'eth_call'])
            self.assertEqual((budget.calls, budget.posts), (0, 0))
