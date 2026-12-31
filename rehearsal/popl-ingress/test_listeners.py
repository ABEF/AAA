"""Paired worker admission, explicit configuration differences and unsigned routing."""
import copy
import http.client
import json
from pathlib import Path
import sys
import threading
import unittest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE),str(ROOT),str(HERE.parent/'v12-backend')]
import listeners
from frontend_api.activation_server import handler as entry_handler
from frontend_api.admission import ClientAdmission
from frontend_api.server import ReadServer, handler
from frontend_api.worker import WorkerClient
from tests_python.test_frontend_transactions import transaction_config
from tests_python.test_v12_earnings_history import fixture, install_catalogue, batched, build
from split import Marker


class SplitTests(unittest.TestCase):
    def test_exact_worker_pair(self):
        f = fixture(self)
        scalar = copy.deepcopy(f.config)
        f.config.update(dict.fromkeys(listeners.BATCH,1))
        install_catalogue(f)
        f.install(build(batched(f).earnings_history,21))
        fast = WorkerClient(f.config,reuse_checkpoint_admission=True)
        tx = transaction_config(f.projection(scalar))
        standard = WorkerClient(scalar,transaction_config=tx)
        self.assertEqual(fast.chain,standard.chain)
        pair = listeners.pair(f.config,scalar)
        self.assertEqual(pair,dict(reader=f.projection().identity,projection=tx['projection_sha256']))
        with self.assertRaises(ValueError):
            WorkerClient(scalar,transaction_config=dict(tx,projection_sha256=pair['reader']))
        with self.assertRaises(ValueError):
            WorkerClient(f.config,transaction_config=tx,reuse_checkpoint_admission=True)
        with self.assertRaises(ValueError):
            WorkerClient(f.config,transaction_config=tx)
        for key,value in [('rpc_urls',['http://127.0.0.1:1234']),('confirmations',True),
                          ('wallet_rpc_batch',0),('runtime_catalogue',f.config['runtime_catalogue']),
                          ('earnings_history',f.config['earnings_history']),('assets',[])]:
            with self.subTest(key=key),self.assertRaises(ValueError):
                listeners.pair(f.config,dict(scalar,**{key:value}))
        for key in listeners.BATCH:
            with self.assertRaises(ValueError):
                listeners.pair(dict(f.config,**{key:True}),scalar)
        with self.assertRaises(ValueError):
            listeners.pair(scalar,scalar)

    def test_paths_and_ports(self):
        for kind,prefix in (('root',''),('prefixed','/api')):
            previous = (ROOT/'config/nginx'/listeners.TEMPLATES[kind][0]).read_bytes()
            updated = listeners.routes(kind)
            self.assertEqual(updated.replace(b':8789',b':8787'),previous)
            self.assertEqual(updated.count(b':8789'),4)
            self.assertEqual(updated.count(b':8787'),2)
            for path,port in (('activation/prepare',8788),('transactions/prepare',8789),('claims/plan',8789)):
                label = 'location = '+prefix+'/v1/'+path+' {'
                block = updated.decode().split(label)[1].split('\n}')[0]
                self.assertIn('if ($request_method != POST)',block)
                self.assertIn(f'proxy_set_header Host 127.0.0.1:{port};',block)
                self.assertIn(f'proxy_pass http://127.0.0.1:{port};',block)
                self.assertEqual('rewrite ^/api(/v1/.*)$ $1 break;' in block,bool(prefix))

    def test_real_loopback_handlers(self):
        site = 'https://localhost'
        for role in ('reader','transactions','entry'):
            worker = Marker(role)
            adapter = (handler(worker) if role=='reader' else
                       handler(worker,worker) if role=='transactions' else entry_handler(worker,worker))
            with ReadServer(('127.0.0.1',0), adapter,admission=ClientAdmission(),proxy_origin=site) as server:
                thread = threading.Thread(target=server.serve_forever,args=(.05,),daemon=True)
                thread.start()
                def post(path,origin=site):
                    c = http.client.HTTPConnection(*server.server_address,timeout=4)
                    try:
                        c.request('POST','/v1/'+path,b'{"probe":7}',{'Origin':origin,'Sec-Fetch-Site':'same-origin',
                                'Content-Type':'application/json','X-PoPL-Client-IP':'127.0.0.2'})
                        r = c.getresponse()
                        return r.status,json.loads(r.read(4096))
                    finally:
                        c.close()
                try:
                    for path,target,action in (('transactions/prepare','transactions','prepare'),
                             ('claims/plan','transactions','plan'),('activation/prepare','entry','prepare')):
                        if role==target:
                            self.assertEqual(post(path),(200,dict(listener=role,body={'probe':7},action=action)))
                            self.assertEqual(post(path,'https://different.example')[0],403)
                        else:
                            self.assertEqual(post(path)[0],405 if role=='reader' else 404)
                    self.assertEqual(worker.calls,dict(reader=[],transactions=['prepare','plan'],entry=['prepare'])[role])
                finally:
                    server.shutdown()
                    thread.join(2)
                    self.assertFalse(thread.is_alive())
