"""NEW pool ownership regressions; synthetic clients, no RPC or child process.

These isolate the actual WorkerPool constructor/dispatch resource ownership.
They do not repeat WorkerClient IPC, financial, HTTP or Ubuntu qualification.
"""
import gc
from pathlib import Path
import tempfile
import threading
import unittest
from unittest.mock import patch
import weakref

from frontend_api import worker
from frontend_api.http_runtime import ServiceBusy
from zzz_ops.errors import RpcError


class WorkerPoolQuarantineOwnershipTests(unittest.TestCase):
    def test_new_poisoned_client_and_temp_resource_remain_owned(self):
        refs=[];paths=[]
        class PoisonedClient:
            def __init__(self,*args,**kwargs):
                self.chain=4663;self._unreaped=None;refs.append(weakref.ref(self))
            def protocol(self):
                self._unreaped_directory=tempfile.TemporaryDirectory(prefix='popl-pool-quarantine-test-')
                paths.append(Path(self._unreaped_directory.name))
                self._unreaped=object()
                raise RpcError('Injected uncertain cleanup')
        pool=None
        try:
            with patch.object(worker,'WorkerClient',PoisonedClient):
                pool=worker.WorkerPool({},workers=1)
            try:pool.protocol()
            except RpcError:pass
            else:self.fail('Poisoned request unexpectedly succeeded')
            gc.collect()
            self.assertIsNotNone(refs[0]())
            self.assertTrue(paths[0].is_dir())
            self.assertEqual(pool._available.qsize(),0)
            with self.assertRaises(ServiceBusy):pool.protocol()
            self.assertEqual(len(paths),1,'Quarantined slot must not be leased again')
            # A bounded pool owner, rather than a global leak, retains the state.
            pool=None;gc.collect()
            self.assertIsNone(refs[0]())
            self.assertFalse(paths[0].exists())
        finally:
            for ref in refs:
                client=ref()
                if client is not None and hasattr(client,'_unreaped_directory'):
                    client._unreaped_directory.cleanup()

    def test_new_concurrent_poisoned_slots_preserve_both_resources(self):
        refs=[];paths=[];errors=[];guard=threading.Lock();barrier=threading.Barrier(2)
        class PoisonedClient:
            def __init__(self,*args,**kwargs):
                self.chain=4663;self._unreaped=None;refs.append(weakref.ref(self))
            def protocol(self):
                self._unreaped_directory=tempfile.TemporaryDirectory(prefix='popl-pool-quarantine-test-')
                with guard:paths.append(Path(self._unreaped_directory.name))
                barrier.wait(timeout=2)
                self._unreaped=object()
                raise RpcError('Injected uncertain cleanup')
        with patch.object(worker,'WorkerClient',PoisonedClient):
            pool=worker.WorkerPool({},workers=2)
        def request():
            try:pool.protocol()
            except BaseException as error:
                # Never keep an exception/traceback that would retain a client.
                with guard:errors.append(type(error).__name__)
        threads=[threading.Thread(target=request)for _ in range(2)]
        try:
            for thread in threads:thread.start()
            for thread in threads:thread.join(3)
            self.assertTrue(all(not thread.is_alive()for thread in threads))
            self.assertEqual(sorted(errors),['RpcError','RpcError'])
            gc.collect()
            self.assertEqual(len(refs),2)
            self.assertTrue(all(ref()is not None for ref in refs))
            self.assertEqual(len(paths),2)
            self.assertTrue(all(path.is_dir()for path in paths))
            self.assertEqual(pool._available.qsize(),0)
            with self.assertRaises(ServiceBusy):pool.protocol()
        finally:
            barrier.abort()
            for thread in threads:
                if thread.ident is not None:thread.join(1)
            for ref in refs:
                client=ref()
                if client is not None and hasattr(client,'_unreaped_directory'):
                    client._unreaped_directory.cleanup()

    def test_new_clean_error_and_healthy_result_return_same_slot(self):
        refs=[]
        class HealthyClient:
            def __init__(self,*args,**kwargs):
                self.chain=4663;self._unreaped=None;self.calls=0;refs.append(weakref.ref(self))
            def protocol(self):
                self.calls+=1
                if self.calls==1:raise RpcError('Injected fully cleaned request failure')
                return {'chain_id':4663,'call':self.calls}
        with patch.object(worker,'WorkerClient',HealthyClient):
            pool=worker.WorkerPool({},workers=1)
        with self.assertRaises(RpcError):pool.protocol()
        self.assertEqual(pool._available.qsize(),1)
        self.assertEqual(pool.protocol(),{'chain_id':4663,'call':2})
        self.assertEqual(pool._available.qsize(),1)
        self.assertEqual(len(refs),1)
        self.assertEqual(refs[0]().calls,2)
        self.assertIsNone(refs[0]()._unreaped)


if __name__=='__main__':
    unittest.main()
