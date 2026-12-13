"""Offline refusal checks for the provider screen. Never open a socket."""
import json
import os
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from urllib.error import HTTPError

sys.path.insert(0, str(Path(__file__).resolve().parent))
import screen


class ProviderControls(unittest.TestCase):
    def test_private_requires_old_state_even_when_both_helpers_succeed(self):
        # A provider may supply headers and precompiles but lack the old trie.
        def fake(url, body):
            row = json.loads(body)
            if row['method'] == 'eth_chainId':
                value = hex(screen.CHAIN)
            else:
                tag = row['params'][0]
                height = screen.PAST[0]+1000 if tag == 'latest' else int(tag, 16)
                h = screen.PAST if height == screen.PAST[0] else (height, screen.GENESIS, int(screen.time.time()))
                value = dict(hash=h[1], number=hex(height), timestamp=hex(h[2]))
            return json.dumps(dict(id=row['id'], jsonrpc='2.0', result=value)).encode()

        def code(client, block):
            if block == screen.PAST:
                raise screen.Refused('code_pin')

        with patch.object(screen, 'private_endpoint', return_value='https://archive.invalid'), \
                patch.object(screen.Rpc, '_read_http', side_effect=fake), patch.object(screen.time, 'sleep'), \
                patch.object(screen, 'check_missing'), patch.object(screen, 'check_height'), \
                patch.object(screen, 'check_decimals'), patch.object(screen, 'check_group', side_effect=code), \
                patch.object(screen, 'grouped_control', return_value='simulated') as groups:
            result = screen.screen('private', endpoint_file='test')
            self.assertEqual(groups.call_count, 2)
            self.assertEqual(result['stopped_at'], 'old_group16')
            self.assertFalse(result['controls_passed'])

    def test_private_provider_requires_exclusive_owner_and_https(self):
        # Model the Linux descriptor even on non-POSIX development hosts.
        def attempt(raw, **change):
            fields = dict(st_uid=42, st_mode=0o100600, st_nlink=1, st_size=len(raw))
            fields.update(change)
            with patch.object(os, 'O_NOFOLLOW', 8, create=True), patch.object(os, 'O_NONBLOCK', 4, create=True), \
                    patch.object(os, 'geteuid', return_value=42, create=True), patch.object(os, 'open', return_value=9), \
                    patch.object(os, 'read', return_value=raw), patch.object(os, 'close') as close, \
                    patch.object(os, 'fstat', return_value=SimpleNamespace(**fields)):
                try:
                    return screen.private_endpoint('unused')
                finally:
                    close.assert_called_once_with(9)
        value = b'https://archive.invalid/opaque'
        self.assertEqual(value.decode(), attempt(value+b'\n'))
        for kwargs in ({'st_mode': 0o100640}, {'st_mode': 0o10600}, {'st_nlink': 2},
                       {'st_uid': 41}, {'st_size': 4097}, {'st_size': len(value)+1}):
            with self.assertRaisesRegex(screen.Refused, '^private_endpoint_unavailable$'):
                attempt(value, **kwargs)
        for raw in (b'http://archive.invalid', value+b'\nsecond', value+b'#bad', b'https://user@archive.invalid'):
            with self.assertRaises(screen.Refused):
                attempt(raw)

    def test_private_access_error_is_sanitized_without_fallback(self):
        url = 'https://archive.invalid/opaque'
        with patch.object(screen, 'private_endpoint', return_value=url), patch.object(
                screen.Rpc, '_read_http', side_effect=HTTPError(url, 403, 'opaque', {}, None)) as wire:
            result = screen.screen('private', endpoint_file='test')
            self.assertEqual(wire.call_count, 1)
            self.assertEqual(result['failure'], 'http_refusal')
            self.assertNotIn('opaque', json.dumps(result))
            with self.assertRaises(screen.Refused):
                screen.screen('pinax', endpoint_file='test')

    def attempt(self, handler):
        with patch.object(screen.Rpc, '_read_http', side_effect=handler), patch.object(screen.time, 'sleep'):
            result = screen.screen('pinax')
        self.assertFalse(result['production_approved'] or result['full_wallet_qualified']
                         or result['controls_passed'])
        return result

    def test_refusal_stops_without_retry_or_body(self):
        for status in (401, 403, 429):
            result = self.attempt(HTTPError('private', status, 'sensitive', {}, None))
            self.assertEqual(len(result['posts']), 1)
            self.assertEqual(result['posts'][0]['http_error'], status)
            self.assertNotIn('private', json.dumps(result))
            self.assertNotIn('sensitive', json.dumps(result))

    def test_mismatch_and_expiry_stop_before_wallet_reads(self):
        for case in ('chain', 'genesis', 'expired'):
            def answer(url, body):
                row = json.loads(body)
                if row['method'] == 'eth_chainId':
                    value = hex(screen.CHAIN + (case == 'chain'))
                else:
                    tag = row['params'][0]
                    height = 999 if tag == 'latest' else int(tag, 16)
                    stamp = int(screen.time.time()) - (120 if height == 988 else 0)
                    value = dict(hash=screen.GENESIS if case != 'genesis' else '0x'+'aa'*32,
                                 number=hex(height), timestamp=hex(stamp))
                return json.dumps(dict(id=row['id'], jsonrpc='2.0', result=value)).encode()

            result = self.attempt(answer)
            self.assertEqual(len(result['posts']), {'chain': 1, 'genesis': 2, 'expired': 6}[case])
            self.assertNotIn('height', result['checks'])

    def test_historical_latest_substitution_is_rejected(self):
        def answer(url, body):
            row = json.loads(body)
            value = hex(screen.CHAIN) if row['method'] == 'eth_chainId' else f'0x{screen.PAST[0]+1:064x}'
            return json.dumps(dict(id=row['id'], jsonrpc='2.0', result=value)).encode()

        with patch.object(screen.Rpc, '_read_http', side_effect=answer), screen.request_scope():
            with self.assertRaisesRegex(screen.Refused, 'wrong_height'):
                screen.check_height(screen.Rpc([screen.PROVIDERS['pinax']], screen.CHAIN), screen.PAST)

    def test_generic_refusal_cannot_prove_hash_support(self):
        for reply in ({'result': '0x'}, {'error': {'code': -32000, 'message': 'execution reverted'}},
                      {'error': {'code': -32005, 'message': 'rate limit'}},
                      {'error': {'code': -32602, 'message': 'unsupported'}}):
            def answer(url, body):
                row = json.loads(body)
                fields = dict(result=hex(screen.CHAIN)) if row['method'] == 'eth_chainId' else reply
                return json.dumps(dict(id=row['id'], jsonrpc='2.0', **fields)).encode()

            with patch.object(screen.Rpc, '_read_http', side_effect=answer), screen.request_scope():
                for method in ('eth_call', 'eth_getCode'):
                    with self.assertRaises((screen.Refused, screen.RpcError)):
                        screen.check_missing(screen.Rpc([screen.PROVIDERS['pinax']], screen.CHAIN), method)

    def test_wrong_code_or_extra_contract_fails(self):
        # One small synthetic positive pin isolates the expected missing-code controls.
        pin = screen.keccak256(b'\x01').hex()
        with patch.dict(screen.PINS, {screen.ZZZ: pin}, clear=True):
            for codes in [('0x02',) + (None,) * 9, ('0x01',) * 2 + (None,) * 8]:
                with patch.object(screen.wallet_rpc_batch, 'read', return_value=codes):
                    with self.assertRaises(screen.Refused):
                        screen.check_group(None, screen.PAST)


if __name__ == '__main__':
    unittest.main()
