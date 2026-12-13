"""Offline refusal checks for the provider screen. Never open a socket."""
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch
from urllib.error import HTTPError

sys.path.insert(0, str(Path(__file__).resolve().parent))
import screen


class ProviderControls(unittest.TestCase):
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
