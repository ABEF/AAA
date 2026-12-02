"""NEW CWR07 checks for aggregate-only cost reductions.

These injected getters/history fixtures exercise the real parser/cache/replay,
not a provider or full-wallet performance acceptance claim.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from contextlib import contextmanager
from math import gcd
from types import SimpleNamespace
import json
import time
import unittest
from unittest.mock import patch

from frontend_api.earnings import Earnings, _PaidRoyalties
from frontend_api.earnings_replay import SCALE
from frontend_api.earnings_exact_lp import ExactReplay
from frontend_api.history import HistoryError, ZERO
from tests_python.test_wallet_aggregate_v2 import AggregateComposition, NFT, ROLES, ZZZ, NOW, address, query
from zzz_ops.errors import RpcError, WorkLimit
from zzz_ops.work_budget import request_scope


ASSET = address(31)
BLOCK = {'blockHash': '0x' + 'ab' * 32, 'requireCanonical': True}


def ticket_units(amount, cohort, weights, cursor):
    """Independent literal cyclic-ticket allocation of indivisible units."""
    unit = 0
    for identifier in cohort:
        unit = gcd(unit, weights[identifier])
    tickets = [identifier for identifier in sorted(cohort)
               for _ in range(weights[identifier] // unit)] if unit else []
    result = Counter()
    if tickets:
        quotient, remaining = divmod(amount, len(tickets))
        for identifier in tickets:
            result[identifier] += quotient
        for offset in range(remaining):
            result[tickets[(cursor // unit + offset) % len(tickets)]] += 1
    return result


class PaidFixture:
    def __init__(self, *, schema=5, opened=1, initial=True, opening_count=2,
                 cohort=(1, 2, 3), pending=11, opening_pool=0, weights=None):
        self.weights = dict(weights or {1: 2, 2: 3, 3: 1})
        self.cohorts = {ASSET: set(cohort)}
        self.order = [1, 2, 3]
        self.initial = {ASSET: (1, 2, 3)} if initial else {}
        self.opening = (3700, opening_count, sum(self.weights[i] for i in self.order[:opening_count]))
        self.cursor = 4 if initial and cohort == (1, 2, 3) and len(set(self.weights.values())) > 1 else 0
        self.calls = Counter()
        self.actual = {}
        self.pending, self.opening_pool = pending, opening_pool
        self.opened, self.schema = opened, schema
        self.p = SimpleNamespace(rpc=object(), royalty_reporting=SimpleNamespace(schema=schema),
                                 contracts={'royalties': SimpleNamespace(address=address(50))})
        self.p._uint = self.uint
        self.p._call = self.call
        self.models = {}
        for identifier in self.order:
            offset = sum(self.weights[i] for i in self.order if i < identifier)
            self.models[identifier] = SimpleNamespace(nft_id=identifier,
                totals=defaultdict(int, {('royalties', ASSET): 100 + identifier}),
                scaled=defaultdict(int, {('royalties', ASSET): SCALE // 3}),
                cohorts=self.cohorts, weights=self.weights, activation_order=self.order,
                initial_royalty_allocations=self.initial, royalty_opening=self.opening,
                royalty_cursors={ASSET: self.cursor}, ticket_offsets={identifier: offset})
        effective = set(cohort)
        amount = pending
        if schema >= 4:
            if not opened:
                amount = 0
            elif not initial:
                effective = set(self.order[:opening_count])
                amount += opening_pool
        weight = sum(self.weights[i] for i in effective)
        extras = ticket_units(amount, effective, self.weights, self.cursor) if schema == 5 else {}
        for identifier, model in self.models.items():
            if schema != 5:
                extras[identifier] = ((model.scaled['royalties', ASSET] % SCALE +
                    (amount * SCALE // weight if weight else 0) * self.weights[identifier]) // SCALE
                    if identifier in effective else 0)
            self.actual[identifier] = model.totals['royalties', ASSET] - 7 - 3 + extras[identifier]

    def uint(self, role, signature, *args, block):
        assert role == 'royalties' and block == BLOCK
        self.calls[signature] += 1
        if signature == 'pending(address)':
            return self.pending
        if signature == 'openingPool(address)':
            return self.opening_pool
        if signature == 'claimable(uint256,address)':
            return self.actual[args[0]]
        raise AssertionError(signature)

    def call(self, target, signature, *, block):
        assert target == address(50) and signature == 'royaltiesOpen()' and block == BLOCK
        self.calls[signature] += 1
        return [format(self.opened, '064x')]

    @staticmethod
    def financial():
        return {'previously_claimed': {'assets': [{'asset': ASSET, 'lp_raw': '0', 'royalties_raw': '7'}]},
                'royalty_conversions': {'assets': [{'asset': ASSET, 'source_converted_raw': '3'}],
                                       'total_eth_credited_raw': '0'},
                'lp_conversions': {'assets': [], 'total_eth_credited_raw': '0'}}

    def verify(self, context=None):
        for model in self.models.values():
            Earnings.check_paid(self.p, model, self.financial(), BLOCK, [], [ASSET],
                                royalty_context=context)


class WalletCWR07Tests(unittest.TestCase):
    def test_prepared_pending_matches_literal_unit_allocation_and_legacy_default(self):
        cases = [dict(), dict(initial=False, opening_pool=5), dict(opened=0),
                 dict(cohort=(1, 2)), dict(cohort=(), pending=0),
                 dict(weights={1: 3, 2: 3, 3: 3}, pending=14),
                 dict(schema=3), dict(schema=4, initial=False, opening_pool=5)]
        for case in cases:
            with self.subTest(case=case):
                fixture = PaidFixture(**case)
                # The non-aggregate/card default path keeps its existing inputs.
                fixture.verify()
                self.assertEqual(fixture.calls['pending(address)'], 3)
                fixture.calls.clear()
                context = _PaidRoyalties(fixture.p, fixture.models[1], BLOCK)
                fixture.verify(context)
                self.assertEqual(fixture.calls['pending(address)'], 1)
                self.assertEqual(fixture.calls['claimable(uint256,address)'], 3)

    def test_context_is_bound_to_projection_rpc_block_and_replayed_shared_state(self):
        fixture = PaidFixture()
        context = _PaidRoyalties(fixture.p, fixture.models[1], BLOCK)
        context.get(fixture.p, fixture.models[1], BLOCK, ASSET)
        alternatives = [(SimpleNamespace(**vars(fixture.p)), fixture.models[1], BLOCK),
                        (fixture.p, fixture.models[1], dict(BLOCK, blockHash='0x' + 'cd' * 32))]
        other_model = SimpleNamespace(**vars(fixture.models[1]))
        other_model.weights = dict(fixture.weights)
        alternatives.append((fixture.p, other_model, BLOCK))
        for projection, model, block in alternatives:
            with self.subTest(kind=(projection is fixture.p, block == BLOCK)), self.assertRaisesRegex(
                    HistoryError, 'payment context differs'):
                context.get(projection, model, block, ASSET)
        fixture.p.rpc = object()
        with self.assertRaisesRegex(HistoryError, 'payment context differs'):
            context.get(fixture.p, fixture.models[1], BLOCK, ASSET)

    def test_last_nft_actual_claimable_is_still_checked_after_shared_context_warms(self):
        fixture = PaidFixture()
        context = _PaidRoyalties(fixture.p, fixture.models[1], BLOCK)
        fixture.actual[3] += 1
        with self.assertRaisesRegex(HistoryError, 'actual claims/conversions and entitlement'):
            fixture.verify(context)
        self.assertEqual(fixture.calls['pending(address)'], 1)
        self.assertEqual(fixture.calls['claimable(uint256,address)'], 3)

    def test_invalid_opening_and_late_rpc_fault_remain_failures(self):
        fixture = PaidFixture(opened=2)
        with self.assertRaisesRegex(HistoryError, 'Invalid royalty opening state'):
            fixture.verify(_PaidRoyalties(fixture.p, fixture.models[1], BLOCK))
        fixture = PaidFixture()
        original = fixture.p._uint
        def faulty(role, signature, *args, block):
            if signature == 'claimable(uint256,address)' and args[0] == 3:
                raise RpcError('late NFT getter fault')
            return original(role, signature, *args, block=block)
        fixture.p._uint = faulty
        with self.assertRaisesRegex(RpcError, 'late NFT getter fault'):
            fixture.verify(_PaidRoyalties(fixture.p, fixture.models[1], BLOCK))

    def test_current_aggregate_15_id_grouping_keeps_every_proof_and_1000_exact_accounts(self):
        from frontend_api import wallet_aggregate
        fixture = AggregateComposition(1000, unit_scale=10**21)
        original = wallet_aggregate.prefetch_accounts
        calls = []
        def recording(p, block, ids, lp, royalties):
            calls.append(tuple(ids))
            return original(p, block, ids, lp, royalties)
        started = time.monotonic()
        with patch.object(wallet_aggregate, 'prefetch_accounts', recording):
            output, logical = fixture.read(0)
        elapsed = time.monotonic() - started
        self.assertTrue(output['complete'])
        self.assertEqual(output['verified_count'], 1000)
        self.assertEqual([identifier for chunk in calls for identifier in chunk], sorted(fixture.events.ids))
        self.assertTrue(all(1 <= len(chunk) <= 15 for chunk in calls))
        self.assertEqual(len(fixture.transport.batch_sizes), 334)
        self.assertEqual(sum(fixture.transport.batch_sizes), 1000)
        self.assertLessEqual(max(fixture.transport.batch_sizes), 3)
        self.assertEqual(output['earnings']['window'],
            {'after_timestamp_exclusive': 4100, 'through_timestamp_inclusive': 90500})
        for period in ('all_time', 'last_24h'):
            for row in output['earnings'][period]:
                for metric in NFT:
                    self.assertEqual(int(row[metric + '_raw']), fixture.events.expected(
                        fixture.events.ids, row['asset'], metric, day=period == 'last_24h'))
        self.assertLessEqual(logical, 1024)
        self.assertEqual(fixture.last_post_observation, 0)
        encoded = len(json.dumps({'ok': output}, separators=(',', ':'), allow_nan=False).encode())
        self.assertLessEqual(encoded, 1024 * 1024)
        print('CWR07_NEW_PAGE=' + json.dumps(dict(nfts=1000, selected_assets=4,
            constructor_calls=334, logical_rpc=logical, response_bytes=encoded,
            elapsed_seconds=elapsed, injected_no_http=True), sort_keys=True), flush=True)

    def test_aggregate_late_typed_proof_failure_is_not_skipped_or_retried(self):
        fixture = AggregateComposition(17)
        identifier = sorted(fixture.events.ids)[-2]
        data = query('claimable(uint256,address)', identifier, fixture.events.assets[2])
        fixture.transport.failures.add((fixture.transport.roles['royalties'], data))
        output, _ = fixture.read(0)
        self.assertIsNone(output['earnings'])
        self.assertEqual(output['verified_count'], 0)
        self.assertFalse(output['complete'])
        self.assertEqual(output['earnings_error'], 'earnings_unavailable')
        scalar = [(method, params) for method, params in fixture.transport.calls
                  if method == 'eth_call' and params[0].get('to') == fixture.transport.roles['royalties']
                  and params[0].get('data') == data]
        self.assertEqual(scalar, [])


def checkpoint_fixture(count=17):
    fixture = AggregateComposition(count, unit_scale=10**21)
    model = ExactReplay(NOW, track_all=True)
    model.begin(ROLES, [ZERO, ZZZ], fixture.events.royalties,
                fee_intake_version=1, royalty_settlement_version=4)
    for index, (emitter, topics, data, timestamp, transaction) in enumerate(fixture.events.rows):
        model(emitter, topics, data, index + 1, '0x' + format(index + 1, '064x'),
              timestamp, transaction, index)
    model.finish()
    for identifier in fixture.events.ids:
        fixture.transport.put('royalties', 'ticketStart(uint256)', (identifier,),
            (model.ticket_offsets[identifier] + 1 if identifier in model.weights else 0,))
    history = SimpleNamespace(owners={i: address(9001) for i in fixture.events.ids},
        conversions={}, lp_conversions={}, claimed=lambda _i, assets:
        [dict(asset=asset, lp_raw='0', royalties_raw='0') for asset in sorted(assets)])
    return fixture, model, history


class CheckpointCWR07Tests(unittest.TestCase):
    def test_grouped_checkpoint_reconciles_every_currency_and_releases_finished_cache(self):
        from frontend_api import canonical_cache as cache, read_batch
        from frontend_api.earnings_checkpoint_build import BuildBudget, reconcile_accounts
        fixture, model, history = checkpoint_fixture()
        states, peaks, selections = [], [], []
        original_scope, original_prefetch = cache.scope, read_batch.prefetch_accounts
        @contextmanager
        def recording_scope(p):
            with original_scope(p):
                state = cache._current.get()
                states.append(state)
                yield
            self.assertFalse(state.active)
            self.assertEqual(state.retained_bytes, 0)
            self.assertFalse(state.replies or state.failures or state.transports)
        def recording_prefetch(p, block, ids, lp, royalties):
            selections.append((tuple(ids), tuple(royalties)))
            result = original_prefetch(p, block, ids, lp, royalties)
            peaks.append(cache._current.get().retained_bytes)
            return result
        rpc = fixture.p.rpc
        budget = BuildBudget()
        with request_scope(budget), patch.object(cache, 'scope', recording_scope), \
                patch.object(read_batch, 'prefetch_accounts', recording_prefetch):
            reconcile_accounts(fixture.p.earnings_history, fixture.p, model,
                fixture.transport.block, [ZERO, ZZZ], fixture.events.royalties, history)
        self.assertIs(fixture.p.rpc, rpc)
        self.assertIsNone(cache._current.get())
        self.assertEqual(len(states), 2)
        self.assertIsNot(states[0], states[1])
        self.assertEqual(len(selections), 34)
        self.assertEqual(len(fixture.transport.batch_sizes), 102)
        self.assertTrue(all(1 <= len(ids) <= 15 and len(assets) <= 4 for ids, assets in selections))
        self.assertTrue(all(1 <= size <= 3 for size in fixture.transport.batch_sizes))
        self.assertLess(max(peaks), cache.MAX_RETAINED_BYTES)
        self.assertEqual([len(states), len(fixture.events.ids), len(fixture.events.royalties)], [2, 17, 65])
        print('CWR07_CHECKPOINT_GROUP=' + json.dumps(dict(nfts=17, royalty_currencies=65,
            groups=2, constructor_calls=102, maximum_retained_bytes=max(peaks),
            logical_rpc=4096-budget.calls, injected_no_http=True), sort_keys=True), flush=True)

    def test_checkpoint_group_keeps_outer_budget_and_late_nft_proof_failure(self):
        from frontend_api import canonical_cache as cache
        from frontend_api.earnings_checkpoint_build import BuildBudget, reconcile_accounts
        fixture, model, history = checkpoint_fixture()
        rpc = fixture.p.rpc
        with self.assertRaisesRegex(WorkLimit, 'rpc_budget'), request_scope(BuildBudget(calls=1)):
            reconcile_accounts(fixture.p.earnings_history, fixture.p, model,
                fixture.transport.block, [ZERO, ZZZ], fixture.events.royalties, history)
        self.assertIs(fixture.p.rpc, rpc)
        self.assertIsNone(cache._current.get())
        # A late proof lies in the second fresh group, after the first was freed.
        fixture.transport.calls.clear()
        fixture.transport.failures.add((fixture.transport.roles['royalties'],
            query('ticketStart(uint256)', fixture.events.ids[-1])))
        with self.assertRaisesRegex(RpcError, 'Controlled selected getter unavailable'), request_scope(BuildBudget()):
            reconcile_accounts(fixture.p.earnings_history, fixture.p, model,
                fixture.transport.block, [ZERO, ZZZ], fixture.events.royalties, history)
        self.assertIs(fixture.p.rpc, rpc)
        self.assertIsNone(cache._current.get())

    def test_checkpoint_group_does_not_reset_an_enclosing_canonical_cache(self):
        from frontend_api import canonical_cache as cache
        from frontend_api.earnings_checkpoint_build import BuildBudget, reconcile_accounts
        fixture, model, history = checkpoint_fixture(1)
        with request_scope(BuildBudget()), cache.scope(fixture.p):
            state = cache._current.get()
            with self.assertRaisesRegex(RuntimeError, 'independent canonical scope'):
                reconcile_accounts(fixture.p.earnings_history, fixture.p, model,
                    fixture.transport.block, [ZERO, ZZZ], fixture.events.royalties, history)
            self.assertIs(cache._current.get(), state)
            self.assertTrue(state.active)


if __name__ == '__main__':
    unittest.main()
