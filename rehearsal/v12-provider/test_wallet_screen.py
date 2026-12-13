"""Only offline V12 ledger and provider selection controls."""
import hashlib
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock, patch
from urllib.error import HTTPError

sys.path.insert(0, str(Path(__file__).resolve().parent))
import screen
import connection_sample
from frontend_api import royalty_batch


def response(row, result):
    return dict(id=row['id'], jsonrpc='2.0', result=result)


class ProviderProfiles(unittest.TestCase):
    def setUp(self):
        self.now = int(screen.time.time())
        self.tip = screen.PAST[0]+3000000
        self.n = 0

    def wire(self, url, data):
        self.n += 1
        row = json.loads(data)
        if row['method'] == 'eth_chainId':
            value = hex(screen.CHAIN)
        else:
            self.assertEqual(row['method'], 'eth_getBlockByNumber')
            tag = row['params'][0]
            number = self.tip if tag == 'latest' else int(tag, 16)
            digest = screen.GENESIS if not number else f'0x{number:064x}'
            stamp = self.now if number == self.tip else self.now-3
            if number == screen.PAST[0]:
                _, digest, stamp = screen.PAST
            value = dict(hash=digest, number=hex(number), timestamp=hex(stamp))
        return json.dumps(response(row, value)).encode()

    def test_header_profiles_cannot_upgrade_or_claim_qualification(self):
        with patch.object(screen.Rpc, '_read_http', side_effect=self.wire), patch.object(screen.time, 'sleep'):
            for name in screen.HEADER_ONLY:
                row = screen.screen(name)
                self.assertEqual(len(row['posts']), 8)
                self.assertTrue(row['sample_passed'])
                self.assertFalse(row['controls_passed'] or row['production_approved'] or row['full_wallet_qualified'])
                for flag in ('proofs', 'wallet'):
                    with self.assertRaises(screen.Refused):
                        screen.screen(name, **{flag:True})
            self.assertEqual(self.n, len(screen.HEADER_ONLY)*8)

    def test_named_probe_stops_on_first_refusal(self):
        def stop(client, url, data):
            self.assertIn(('User-Agent', 'PoPL-Wallet-Reviewer/1.0'), client._opener.addheaders)
            raise HTTPError(url,429,'sensitive',{},None)
        with patch.object(screen.Rpc, '_read_http', stop):
            for name in ('nodeflare','pinax'):
                row = screen.screen(name, wallet=name=='pinax')
                self.assertEqual([x.get('http_error') for x in row['posts']], [429])
                self.assertNotIn('sensitive',json.dumps(row))
                self.assertFalse(row.get('sample_passed') or row['controls_passed'])

    def test_forked_same_height_stops(self):
        def answer(url, data):
            raw = self.wire(url,data)
            if self.n == 8:
                row = json.loads(raw)
                row['result']['hash'] = '0x'+'fe'*32
                raw = json.dumps(row).encode()
            return raw
        with patch.object(screen.Rpc, '_read_http', side_effect=answer), patch.object(screen.time,'sleep'):
            row = screen.screen('drpc')
        self.assertEqual(row['failure'],'tip_regression')
        self.assertFalse(row['sample_passed'])

    def test_persistent_session_stops_on_replacement_or_refusal(self):
        for scenario in ('replaced', 'refused'):
            connection = Mock()
            connection.sock = Mock()
            response = connection.getresponse.return_value
            response.__enter__ = Mock(return_value=response)
            response.__exit__ = Mock(return_value=False)
            response.status = 429 if scenario == 'refused' else 200
            def read(_):
                connection.sock = Mock()
                return b''
            response.read1.side_effect = read
            with patch.object(connection_sample.http.client, 'HTTPSConnection', return_value=connection):
                receipt = connection_sample.run('pinax')
            self.assertFalse(receipt['sample_passed'] or receipt['controls_passed'])
            self.assertEqual(len(receipt['posts']),1)
            self.assertEqual(receipt['failure'], 'invalid_session_or_reply' if scenario=='replaced' else 'http_refusal')
            self.assertEqual(connection.auto_open,0)
            connection.connect.assert_called_once()
            connection.close.assert_called_once()

    def test_private_wallet_cannot_skip_archived_contracts_or_logs(self):
        for fail in ('old_group16','archived_event'):
            def code(client, anchor):
                if anchor == screen.PAST and fail == 'old_group16':
                    raise screen.Refused('code_pin')
            with patch.object(screen, 'private_endpoint', return_value='https://private.invalid/opaque'), \
                    patch.object(screen.Rpc, '_read_http', side_effect=self.wire), patch.object(screen.time,'sleep'), \
                    patch.object(screen, 'check_royalties'), patch.object(screen, 'check_height_decimals'), \
                    patch.object(screen, 'grouped_control'), patch.object(screen, 'check_missing'), \
                    patch.object(screen, 'check_group', side_effect=code), \
                    patch.object(screen, 'check_log', side_effect=screen.Refused('log_identity')):
                row = screen.screen('private', endpoint_file='test', wallet=True)
            self.assertEqual(row['stopped_at'],fail)
            self.assertFalse(row['controls_passed'])
            self.assertNotIn('recheck',row['checks'])

    def test_height_must_match_old_state_in_same_group(self):
        client = screen.Rpc([screen.PROVIDERS['pinax']],screen.CHAIN,retries=1)
        def answer(url,data):
            req = json.loads(data)
            self.assertEqual(len(req),3)
            if req[0]['method']=='eth_chainId':
                vals = [hex(screen.CHAIN)]*3
            else:
                self.assertTrue(all(r['params'][1] == screen.selector(screen.PAST) for r in req))
                vals = [f'0x{v:064x}' for v in expected]
            return json.dumps([response(r,v) for r,v in zip(req,vals)][::-1]).encode()
        with patch.object(client,'_read_http',side_effect=answer), screen.request_scope():
            expected = (screen.PAST[0],18,18)
            screen.check_height_decimals(client,screen.PAST)
            for expected in [(self.tip,18,18),(screen.PAST[0],6,18)]:
                with self.assertRaises(screen.Refused):
                    screen.check_height_decimals(client,screen.PAST)

    def test_ledger_maximum_and_wrong_terminal_word(self):
        client = screen.Rpc([screen.PROVIDERS['pinax']],screen.CHAIN,retries=1)
        def word(v):
            return v.to_bytes(32,'big')
        def answer(url,data):
            req = json.loads(data)
            self.assertEqual(len(req),3)
            if req[0]['method']=='eth_chainId':
                return json.dumps([response(r,hex(screen.CHAIN)) for r in req]).encode()
            result = []
            for mode,r in enumerate(req):
                tx,anchor = r['params']
                self.assertEqual(anchor,screen.selector(screen.PAST))
                self.assertEqual(set(tx),{'from','gas','value','data'})
                self.assertEqual(tx['gas'],hex(24_000_000))
                code = bytes.fromhex(tx['data'][2:])
                args = b''.join(map(word, [2,mode,65,128,65,0,*range(64,0,-1)] if mode else [2,0,65,128,0]))
                self.assertEqual(code,royalty_batch._creation()+args)
                data = [screen.calldata('assets(uint256)',i) for i in range(65)]
                if mode:
                    count = ('eligibleCount' if mode==1 else 'effectiveEligibleCount')+'(address)'
                    data = [screen.calldata(sig,screen.ZZZ)[:10]+word(j).hex()
                            for j in [0,*range(64,0,-1)] for sig in ('allocationCursor(address)',count,'eligibleWeight(address)')]
                body = (screen.keccak256(b'PoPL.WalletRoyaltyBatch.v1') + word(4663) +
                        screen.keccak256(args) + word(len(data)) +
                        b''.join(hashlib.sha256(bytes.fromhex(x[2:])).digest() for x in data))
                if corrupt and mode == 2:
                    body = body[:-1]+bytes([body[-1]^1])
                result.append(response(r,'0x'+body.hex()))
            return json.dumps(result[::-1]).encode()
        with patch.object(client,'_read_http',side_effect=answer), screen.request_scope():
            corrupt=False
            self.assertEqual(len(screen.check_royalties(client,screen.PAST)),64)
            corrupt=True
            with self.assertRaisesRegex(screen.Refused,'royalty_precompile'):
                screen.check_royalties(client,screen.PAST)

    def test_archived_event_empty_removed_or_wrong_fee_stops(self):
        rpc = Mock()
        rpc.call.return_value = []
        with self.assertRaises(screen.Refused):
            screen.check_log(rpc)
        request = rpc.call.call_args.args[1][0]
        self.assertEqual(request['fromBlock'],request['toBlock'])
        event = dict(address=request['address'],blockNumber=request['fromBlock'],removed=False,
                     blockHash='0x'+'11'*32,transactionHash='0x0752dc07e3eb6007b548ec58acdc273bdd6670762ce8f2789a40e64d1c46cd04',
                     topics=request['topics']+['0x'+'0'*64,'0x'+'0'*24+screen.ZZZ[2:]],
                     data='0x'+''.join(f'{x:064x}' for x in (10020,200,0,1,1)))
        rpc.call.return_value=[event]
        self.assertEqual(screen.check_log(rpc),event['blockHash'])
        for delta in [dict(removed=True),dict(data='0x'+'0'*320),dict(transactionHash='0x'+'11'*32),
                      dict(blockHash='0x'+'00'*32)]:
            rpc.call.return_value=[dict(event,**delta)]
            with self.assertRaises(screen.Refused):
                screen.check_log(rpc)


if __name__ == '__main__':
    unittest.main()
