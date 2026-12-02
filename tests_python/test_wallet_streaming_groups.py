"""NEW bounded original-deployment account streaming checks.

Injected getter transcripts are not EVM/provider/performance qualification.
Only these new methods exercise the changed grouping and cleanup behavior.
"""
from contextlib import contextmanager
from copy import deepcopy
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from frontend_api import canonical_cache as cache, wallet_aggregate
from frontend_api.history import HistoryError, ZERO
from tests_python.test_wallet_aggregate_v2 import AggregateComposition, NFT, ROLES, ZZZ, address, query
from zzz_ops.errors import RpcError, WorkLimit
from zzz_ops.work_budget import Budget, BudgetedRPC, consume, request_scope


BLOCK = {'blockHash': '0x' + 'ab' * 32, 'requireCanonical': True}
TARGET = address(50)


class Transport:
    def __init__(self):
        self.calls = []

    def call(self, method, params=None):
        consume('posts')
        self.calls.append((method, deepcopy(params)))
        return '0x' + '01' * 32


def projection():
    transport = Transport()
    return SimpleNamespace(rpc=BudgetedRPC(transport), lineage=None), transport


def params(identifier):
    return [{'to': TARGET, 'data': query('value(uint256)', identifier)}, deepcopy(BLOCK)]


class CompletedAccountGroupTests(unittest.TestCase):
    def test_exact_success_failure_bytes_preserve_global_captures_and_transport(self):
        p, transport = projection()
        budget = Budget()
        with request_scope(budget), cache.scope(p):
            state = cache._current.get()
            global_reply = p.rpc.call('eth_call', params(1))
            cache.prefetch(p, BLOCK, [(TARGET, query('value(uint256)', 2), None)])
            before = (dict(state.replies), set(state.failures), state.retained_bytes)
            original_rpc = p.rpc
            with cache.completed_account_group(p):
                cache.prefetch(p, BLOCK, [(TARGET, query('value(uint256)', 3), '0x' + '03' * 32),
                                           (TARGET, query('value(uint256)', 4), None)])
                self.assertGreater(state.retained_bytes, before[2])
                self.assertEqual(p.rpc.call('eth_call', params(3)), '0x' + '03' * 32)
                for _ in range(2):
                    with self.assertRaises(RpcError):
                        p.rpc.call('eth_call', params(4))
                self.assertIs(p.rpc, original_rpc)
            self.assertEqual((state.replies, state.failures, state.retained_bytes), before)
            self.assertEqual(p.rpc.call('eth_call', params(1)), global_reply)
            self.assertEqual(len(state.transports), 1)
            self.assertEqual(len(transport.calls), 1)
            self.assertEqual((budget.calls, budget.posts), (1023, 2047))

    def test_group_refuses_missing_scope_and_nesting_without_resetting_outer_state(self):
        p, _ = projection()
        with self.assertRaisesRegex(RuntimeError, 'active request budget'):
            with cache.completed_account_group(p):
                pass
        with request_scope():
            with self.assertRaisesRegex(RuntimeError, 'active canonical scope'):
                with cache.completed_account_group(p):
                    pass
        with request_scope(), cache.scope(p):
            with cache.completed_account_group(p):
                p.rpc.call('eth_call', params(1))
                with self.assertRaisesRegex(RuntimeError, 'cannot be nested'):
                    with cache.completed_account_group(p):
                        pass
                self.assertEqual(len(cache._current.get().replies), 1)
            self.assertEqual(cache._current.get().retained_bytes, 0)

    def test_interruption_and_expiry_release_only_group_without_masking_original_error(self):
        for expired in (False, True):
            with self.subTest(expired=expired):
                now = [0.]
                p, _ = projection()
                expected = WorkLimit if expired else ValueError
                with self.assertRaisesRegex(expected, 'deadline' if expired else 'original stop'):
                    with request_scope(Budget(clock=lambda: now[0])), cache.scope(p):
                        p.rpc.call('eth_call', params(1))
                        state = cache._current.get()
                        before = (dict(state.replies), state.retained_bytes)
                        try:
                            with cache.completed_account_group(p):
                                p.rpc.call('eth_call', params(2))
                                if expired:
                                    now[0] = 25.
                                else:
                                    raise ValueError('original stop')
                        except expected:
                            self.assertEqual((state.replies, state.retained_bytes), before)
                            self.assertFalse(state.account_group_active)
                            raise

    def test_cumulative_rpc_budget_is_not_reset_between_completed_groups(self):
        p, transport = projection()
        budget = Budget(calls=2)
        with request_scope(budget), cache.scope(p):
            for identifier in (1, 2):
                with cache.completed_account_group(p):
                    p.rpc.call('eth_call', params(identifier))
            with self.assertRaisesRegex(WorkLimit, 'rpc_budget'):
                with cache.completed_account_group(p):
                    p.rpc.call('eth_call', params(3))
            self.assertEqual(budget.calls, 0)
            self.assertEqual(len(transport.calls), 2)
            self.assertEqual(cache._current.get().retained_bytes, 0)

    def test_group_capacity_refusal_keeps_preexisting_capture_and_exact_bound(self):
        p, _ = projection()
        with request_scope(), cache.scope(p):
            state = cache._current.get()
            p.rpc.call('eth_call', params(1))
            before = (dict(state.replies), state.retained_bytes)
            with patch.object(cache, 'MAX_RETAINED_BYTES', before[1] + 1), \
                    self.assertRaisesRegex(WorkLimit, 'rpc_budget'):
                with cache.completed_account_group(p):
                    cache.prefetch(p, BLOCK, [(TARGET, query('value(uint256)', 2), '0x' + '02' * 32)])
            self.assertEqual((state.replies, state.retained_bytes), before)
            self.assertFalse(state.account_group_active)


class AggregateStreamingTests(unittest.TestCase):
    def test_thousand_accounts_finish_each_group_before_releasing_raw_proofs(self):
        fixture = AggregateComposition(1000, unit_scale=10**21)
        original_group = wallet_aggregate.completed_account_group
        original_prefetch = wallet_aggregate.prefetch_accounts
        original_paid = fixture.p.earnings_history.check_paid
        completed, groups, peaks, selections = [], [], [], []

        @contextmanager
        def group(p):
            before = cache._current.get().retained_bytes
            start = len(completed)
            with original_group(p):
                yield
                peaks.append(cache._current.get().retained_bytes)
                self.assertTrue(1 <= len(completed) - start <= 15)
            self.assertEqual(cache._current.get().retained_bytes, before)
            groups.append(tuple(completed[start:]))

        def prefetch(p, block, ids, lp, royalties):
            selections.append(tuple(ids))
            return original_prefetch(p, block, ids, lp, royalties)

        def paid(p, model, *args, **kwargs):
            original_paid(p, model, *args, **kwargs)
            completed.append(model.nft_id)

        fixture.p.earnings_history.check_paid = paid
        with patch.object(wallet_aggregate, 'completed_account_group', group), \
                patch.object(wallet_aggregate, 'prefetch_accounts', prefetch):
            output, logical = fixture.read(0)
        self.assertTrue(output['complete'])
        self.assertEqual(output['verified_count'], 1000)
        self.assertEqual(completed, sorted(fixture.events.ids))
        self.assertEqual(selections, groups)
        self.assertEqual(len(groups), 67)
        self.assertEqual(len(fixture.transport.batch_sizes), 334)
        self.assertLessEqual(logical, 1024)
        self.assertLess(max(peaks), cache.MAX_RETAINED_BYTES)
        for period in ('all_time', 'last_24h'):
            for row in output['earnings'][period]:
                for metric in NFT:
                    self.assertEqual(int(row[metric + '_raw']), fixture.events.expected(
                        fixture.events.ids, row['asset'], metric, day=period == 'last_24h'))
        self.assertEqual(output['earnings']['window'],
                         {'after_timestamp_exclusive': 4100, 'through_timestamp_inclusive': 90500})
        self.assertEqual(fixture.final_reads, 1)

    def test_finished_groups_do_not_skip_late_owner_rights_or_monetary_failures(self):
        cases = [('nft', 'ownerOf(uint256)', (), 'owner differs'),
                 ('vault', 'sharesOf(uint256)', (), 'rights differ'),
                 ('vault', 'nftBucket(uint256)', (), 'rights differ'),
                 ('royalties', 'weightOf(uint256)', (), 'rights differ'),
                 ('rewards', 'rewardBucket(uint256)', (), 'LP bucket differs'),
                 ('rewards', 'claimableComponents(uint256,address)', (ZERO,), 'LP components differ'),
                 ('rewards', 'claimable(uint256,address)', (ZERO,), 'LP earnings do not reconcile'),
                 ('royalties', 'claimable(uint256,address)', (ZERO,), 'Royalty earnings do not reconcile')]
        for role, signature, extra, message in cases:
            with self.subTest(signature=signature, role=role):
                fixture = AggregateComposition(17)
                identifier = sorted(fixture.events.ids)[-1]
                data = query(signature, identifier, *extra)
                target = fixture.transport.roles[role]
                original = fixture.transport.values[target, data]
                fixture.transport.values[target, data] = '0x' + format(int(original[2:66], 16) + 1, '064x') + original[66:]
                with self.assertRaisesRegex(HistoryError, message):
                    fixture.read(0)
                self.assertIsNone(cache._current.get())
                self.assertEqual(fixture.final_reads, 0)

    def test_late_failed_prefetch_refuses_finances_without_scalar_retry(self):
        fixture = AggregateComposition(17)
        identifier = sorted(fixture.events.ids)[-1]
        data = query('claimable(uint256,address)', identifier, ZERO)
        target = fixture.transport.roles['royalties']
        fixture.transport.failures.add((target, data))
        output, _ = fixture.read(0)
        self.assertFalse(output['complete'])
        self.assertEqual(output['verified_count'], 0)
        self.assertIsNone(output['earnings'])
        self.assertFalse(any(method == 'eth_call' and params[0].get('to') == target and
                             params[0].get('data') == data for method, params in fixture.transport.calls))
        self.assertIsNone(cache._current.get())


if __name__ == '__main__':
    unittest.main()
