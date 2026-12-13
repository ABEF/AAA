"""V12 request-local size and checkpoint transfer equivalence."""
import json
from multiprocessing.reduction import ForkingPickler
import unittest
from unittest.mock import patch

from frontend_api import checkpoint_admission as codec
from frontend_api import canonical_cache as cache
from frontend_api.history import HistoryError


class CompactReadTests(unittest.TestCase):
    def test_exact_frozen_types_cross_spawn_and_mutable_cohorts_stay_independent(self):
        members = {2**255 + n for n in range(1000)}
        keys = [('royalties', f'0x{n:040x}') for n in range(65)]
        accounts = {i: {(m, a): i + j for j, (m, a) in enumerate(keys)} for i in members}
        cohorts = [members.copy() for _ in range(64)] + [members - {min(members)}]
        payload = [accounts, cohorts, [True, 1, (1 << 511)]]
        graph = codec.freeze(payload)
        wire = ForkingPickler.dumps(graph)
        self.assertLess(len(wire), 4 * 1024 * 1024)
        other = codec.thaw(ForkingPickler.loads(wire))
        self.assertEqual(payload, other)
        self.assertIs(other[2][0], True)
        self.assertIs(type(other[2][1]), int)
        other[1][0].clear()
        other[0][max(members)].clear()
        self.assertEqual(other[1][1], members)
        self.assertEqual(codec.thaw(graph), payload)

    def test_shared_structure_still_charges_every_visit(self):
        value = [('royalties', '0x' + '1' * 40)] * 100
        with patch.object(codec, 'MAX_NODES', 300):
            with self.assertRaises(HistoryError):
                codec.freeze(value)
        with patch.object(codec, 'MAX_NODES', 301):
            self.assertEqual(codec.thaw(codec.freeze(value)), value)
        with self.assertRaises(HistoryError):
            codec.freeze([set(range(1, 21)), set(range(1, 21)) | {1 << 512}])

    def test_exact_encoded_size_and_boundary_for_wire_keys_and_values(self):
        for text in ('', '\x00"\\\n', '\U0001f34e', 'x'*1024, 'x'*1025, 'x'*65536):
            for value in (text, (2**64-1, 'eth_call', text), (True, 'eth_call', text), [text]):
                size = len(json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=True))
                self.assertEqual(cache._json_size(value, size), size)
                self.assertIsNone(cache._json_size(value, size-1))

    def test_hits_keep_exact_key_bound_and_pin_while_failures_stay_failures(self):
        from zzz_ops.errors import RpcError
        from zzz_ops.work_budget import request_scope
        class Transport:
            calls = 0

            def call(self, method, params):
                self.calls += 1
                return '0x' + '0'*64
        source = Transport()
        rpc = cache._CanonicalRPC(source)
        state = cache._State()
        token = cache._current.set(state)
        try:
            with request_scope():
                args = ['0x'+'1'*40, {'blockHash': '0x'+'2'*64, 'requireCanonical': True}]
                rpc.call('eth_getCode', args)
                charged = state.retained_bytes
                self.assertGreater(charged, 0)
                rpc.call('eth_getCode', args)
                self.assertEqual(state.retained_bytes, charged)
                self.assertEqual(source.calls, 1)
                args[1]['blockHash'] = '0x'+'3'*64
                state.failures.add(cache._key(source,'eth_getCode',args))
                with self.assertRaises(RpcError):
                    rpc.call('eth_getCode', args)
                args[1]['blockHash'] = '0x'+'4'*64
                rpc.call('eth_getCode', args)
                self.assertEqual(source.calls, 2)
                self.assertEqual(state.retained_bytes, 2*charged)
        finally:
            cache._current.reset(token)
