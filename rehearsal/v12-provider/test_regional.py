"""Focused offline checks for the V12 historical route and persistent controls."""
from email.message import Message
import json
import os
from pathlib import Path
import sys
import threading
from types import SimpleNamespace
import unittest
from unittest.mock import patch, Mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import connection_sample
import screen
from frontend_api.wallet_http import WalletHTTP, TransportRefused


class Regional(unittest.TestCase):
    def setUp(self):
        self.now = int(screen.time.time())
        self.tip = screen.PAST[0]+3000000
        self.fault = ''
        self.closed = False

    def reply(self, body):
        raw = json.loads(body)
        def one(r):
            if r['method']=='eth_chainId':
                value=hex(screen.CHAIN)
            elif r['method']=='eth_getBlockByNumber':
                tag=r['params'][0]
                n=self.tip if tag=='latest' else int(tag,16)
                h=(screen.PAST if n==screen.PAST[0] else
                   (n, screen.GENESIS if not n else f'0x{n:064x}', self.now-2))
                value=dict(number=hex(h[0]), hash=h[1], timestamp=hex(h[2]))
            else:
                self.assertEqual(r['method'],'eth_call')
                tx, selector = r['params']
                self.assertEqual(selector,screen.selector(screen.PAST))
                v=screen.PAST[0] if tx['to']==screen.MODULES[0] else 18
                value=f'0x{v+int(self.fault=="wrong_height"):064x}'
            return dict(jsonrpc='2.0', id=r['id'], result=value)
        return json.dumps([one(r) for r in reversed(raw)] if type(raw) is list else one(raw)).encode()

    def route(self, label):
        conn = Mock()
        response = Mock(status=200, headers=Message())
        response.headers['nf-region'] = label
        response.__enter__ = Mock(return_value=response)
        response.__exit__ = Mock(return_value=False)
        conn.getresponse.return_value=response
        def post(method,path,body,headers):
            self.assertEqual(headers['User-Agent'],'PoPL-Wallet-Reviewer/1.0')
            response.read1.side_effect=[self.reply(body),b'']
        conn.request.side_effect=post
        with patch.object(connection_sample.http.client,'HTTPSConnection',return_value=conn), patch.object(screen.time,'sleep'):
            result=connection_sample.run('nodeflare',route=True)
        conn.close.assert_called_once()
        self.assertFalse(result['regional_capacity_qualified'] or result['full_wallet_qualified']
                         or result['production_approved'] or result['controls_passed'])
        return result

    def test_route_reports_only_successful_historical_labels(self):
        for label in ('fra','cache','fallback','opaque-value'):
            res=self.route(label)
            self.assertTrue(res['sample_passed'])
            self.assertEqual(res['historical_route'],'unknown' if label=='opaque-value' else label)
            self.assertNotIn('opaque-value',json.dumps(res))
            self.assertEqual(len(res['posts']),8)
            self.assertEqual(sum(p['rows'] for p in res['posts']),12)
        headers=Message()
        headers['nf-region']='fra'
        headers['nf-region']='ord'
        self.assertEqual(connection_sample.route_label(headers),'unknown')

    def test_bad_historical_group_cannot_claim_a_route(self):
        self.fault='wrong_height'
        out=self.route('fra')
        self.assertFalse(out['sample_passed'])
        self.assertNotIn('historical_route',out)
        self.assertEqual(out['stopped_at'],'archived_state')
        self.assertEqual(len(out['posts']),6)

    def test_profiles_cannot_upgrade_other_endpoints(self):
        for name in screen.HEADER_ONLY:
            with self.assertRaises(screen.Refused):
                screen.screen(name,wallet=True,transport=True)
        with self.assertRaises(screen.Refused):
            screen.screen('pinax',transport=True)
        with self.assertRaises(screen.Refused):
            connection_sample.run('pinax',route=True)

    def test_descriptor_owner_permissions_are_exact(self):
        data=b'https://archive.invalid/opaque'
        for mode in (0o400,0o600,0o700,0o4600,0o200):
            info=SimpleNamespace(st_mode=0o100000|mode,st_uid=8,st_size=len(data),st_nlink=1)
            with patch.object(os,'open',return_value=9), patch.object(os,'close') as close, \
                    patch.object(os,'fstat',return_value=info), patch.object(os,'geteuid',return_value=8,create=True), \
                    patch.object(os,'O_NOFOLLOW',8,create=True), patch.object(os,'O_NONBLOCK',4,create=True), \
                    patch.object(os,'read',return_value=data):
                if mode in (0o400,0o600):
                    self.assertEqual(screen.private_endpoint('unused'),data.decode())
                else:
                    with self.assertRaises(screen.Refused):
                        screen.private_endpoint('unused')
                close.assert_called_once_with(9)

    def test_http_refusal_stops_closes_and_redacts(self):
        with patch.object(screen,'private_endpoint',return_value='https://archive.invalid/opaque'), \
                patch.object(WalletHTTP,'read',side_effect=TransportRefused('opaque')) as r, \
                patch.object(WalletHTTP,'close') as close:
            receipt=screen.screen('private',wallet=True,transport=True,endpoint_file='fake')
        self.assertFalse(receipt['persistent_sample_passed'] or receipt['controls_passed'])
        self.assertEqual(receipt['failure'],'TransportRefused')
        self.assertNotIn('opaque',json.dumps(receipt))
        self.assertEqual(r.call_count,1)
        close.assert_called_once()

    def test_new_socket_never_counts_as_reuse(self):
        sessions=[]
        for replace in (False,True):
            def send(session,url,body):
                slot=threading.current_thread()
                if replace or not session._lanes:
                    session._lanes[slot]=(url,object())
                sessions.append(session)
                return self.reply(body)
            def two_posts(client,*_):
                # Exercise the new transport flag and bookkeeping without a provider.
                client.call('eth_getBlockByNumber',['latest',False])
            def two_wrapped(rpc,*_):
                two_posts(rpc.inner)
            with patch.object(WalletHTTP,'read',send), patch.object(WalletHTTP,'close') as close, \
                    patch.object(screen.time,'sleep'), patch.object(screen,'check_group',two_posts), \
                    patch.object(screen,'check_height_decimals',two_posts),patch.object(screen,'check_royalties',two_posts), \
                    patch.object(screen,'grouped_control',two_posts),patch.object(screen,'check_log',two_wrapped), \
                    patch.object(screen,'check_missing',two_wrapped):
                row=screen.screen('pinax',wallet=True,transport=True)
            self.assertTrue(row['controls_passed'],row.get('stopped_at'))
            self.assertEqual(row['persistent_sample_passed'],not replace)
            self.assertEqual(row['reused_posts'],0 if replace else 31)
            self.assertFalse(row['regional_capacity_qualified'] or row['production_approved'] or row['full_wallet_qualified'])
            close.assert_called_once()


if __name__ == '__main__':
    unittest.main()
