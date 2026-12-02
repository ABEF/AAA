"""Affected checks for single-capture canonical wire inputs, not old suites."""
import copy
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from frontend_api import canonical_cache as cache
from zzz_ops.errors import WorkLimit
from zzz_ops.work_budget import Budget, BudgetedRPC, request_scope


TARGET = '0x' + '12' * 20
BLOCK = {'blockHash': '0x' + '34' * 32, 'requireCanonical': True}


class Wire:
    def __init__(self):
        self.calls = []
        self.callback = None

    def call(self, method, params):
        self.calls.append((method, copy.deepcopy(params)))
        if self.callback:
            self.callback()
        return '0x' + '00' * 31 + '01'


class FlatCaptureTests(unittest.TestCase):
    def projection(self):
        wire = Wire()
        return SimpleNamespace(rpc=BudgetedRPC(wire), lineage=None), wire

    def test_complete_wire_identity_one_encoding_and_fresh_scope(self):
        p, wire = self.projection()
        shapes = [('eth_call', [{'to': TARGET, 'data': '0x12345678', **extra}, dict(BLOCK)])
                  for extra in ({}, {'gas': '0x100'}, {'from': TARGET},
                                {'value': '0x0'}, {'custom': None}, {'custom': False},
                                {'custom': 2**256 - 1})]
        shapes.append(('eth_getCode', [TARGET, dict(BLOCK)]))
        with request_scope(), cache.scope(p), patch.object(cache, '_key', wraps=cache._key) as keys:
            for method, params in shapes:
                original = copy.deepcopy(params)
                self.assertEqual(p.rpc.call(method, params), p.rpc.call(method, original))
                self.assertEqual(params, original)
            self.assertEqual(keys.call_count, len(shapes) * 2)
            self.assertEqual(len(wire.calls), len(shapes))
            self.assertLessEqual(cache._current.get().retained_bytes, cache.MAX_RETAINED_BYTES)
        self.assertIsNone(cache._current.get())
        with request_scope(), cache.scope(p):
            p.rpc.call(*shapes[0])
        self.assertEqual(len(wire.calls), len(shapes) + 1)

    def test_caller_mutation_cannot_rebind_captured_query(self):
        p, wire = self.projection()
        params = [{'to': TARGET, 'data': '0x12345678'}, dict(BLOCK)]
        original = copy.deepcopy(params)
        def mutate():
            params[0]['data'] = '0x87654321'
            params[1]['blockHash'] = '0x' + '56' * 32
        wire.callback = mutate
        with request_scope(), cache.scope(p):
            p.rpc.call('eth_call', params)
            wire.callback = None
            p.rpc.call('eth_call', original)
            self.assertEqual(len(wire.calls), 1)
            p.rpc.call('eth_call', params)
            self.assertEqual(len(wire.calls), 2)
        self.assertEqual(wire.calls[0][1], original)
        self.assertNotEqual(wire.calls[0][1], wire.calls[1][1])

    def test_unusual_and_noncanonical_inputs_keep_original_path(self):
        class Text(str):
            pass
        values = [[{'to': TARGET, 'custom': {'nested': [1]}}, dict(BLOCK)],
                  [{'to': TARGET, 'data': Text('0x12345678')}, dict(BLOCK)]]
        p, wire = self.projection()
        with request_scope(), cache.scope(p):
            for params in values:
                self.assertIsNone(cache._flat_capture('eth_call', params))
                p.rpc.call('eth_call', params)
                p.rpc.call('eth_call', copy.deepcopy(params))
            self.assertEqual(len(wire.calls), len(values))
            for params in ([TARGET, 'latest'], [TARGET, {'blockHash': BLOCK['blockHash']}],
                           [TARGET, {**BLOCK, 'extra': 0}]):
                p.rpc.call('eth_getCode', params)
                p.rpc.call('eth_getCode', params)
            p.rpc.call('eth_blockNumber', [])
            p.rpc.call('eth_blockNumber', [])
        self.assertEqual(len(wire.calls), len(values) + 8)

    def test_cache_hit_still_checks_deadline_and_retention_limits(self):
        p, wire = self.projection()
        now = [0.0]
        budget = Budget(clock=lambda: now[0])
        with self.assertRaisesRegex(WorkLimit, 'deadline'):
            with request_scope(budget), cache.scope(p):
                p.rpc.call('eth_getCode', [TARGET, dict(BLOCK)])
                now[0] = 26.0
                p.rpc.call('eth_getCode', [TARGET, dict(BLOCK)])
        self.assertIsNone(cache._current.get())
        self.assertEqual(len(wire.calls), 1)
        p, wire = self.projection()
        with request_scope(), cache.scope(p), patch.object(cache, 'MAX_ENTRY_BYTES', 1):
            p.rpc.call('eth_getCode', [TARGET, dict(BLOCK)])
            p.rpc.call('eth_getCode', [TARGET, dict(BLOCK)])
            self.assertEqual(cache._current.get().retained_bytes, 0)
        self.assertEqual(len(wire.calls), 2)

    def test_large_container_fast_path_refuses_before_copying(self):
        # Preserve streaming validation before deepcopy for unusual huge maps.
        tx = {f'field{i}': i for i in range(17)}
        self.assertIsNone(cache._flat_capture('eth_call', [tx, dict(BLOCK)]))
        self.assertIsNone(cache._flat_capture('eth_getCode',
            [TARGET, {**BLOCK, 'extra': 0}]))
        self.assertIsNotNone(cache._flat_capture('eth_call',
            [{f'field{i}': i for i in range(16)}, dict(BLOCK)]))


if __name__ == '__main__':
    unittest.main()
