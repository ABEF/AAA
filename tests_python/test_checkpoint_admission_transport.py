"""NEW private-pipe lifecycle checks with disposable spawned Python children.

Targets below isolate IPC/deadline cleanup, not chain/accounting qualification.
No server, signer, environment, journal or old test method is used.
"""
import io
import json
import multiprocessing
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

from frontend_api import worker
from zzz_ops.errors import RpcError, WorkLimit


def _receive(output,config,activation,action,payload,transaction=None,channel=None):
    try:
        value=channel.recv()
    finally:
        channel.close()
    Path(output).write_text(json.dumps({'ok':{'received':len(value),'characters':sum(map(len,value))}}))


def _nonreading(output,config,activation,action,payload,transaction=None,channel=None):
    Path(output+'.ready').write_text('ready')
    time.sleep(20)


def _early_exit(output,config,activation,action,payload,transaction=None,channel=None):
    channel.close()


class _Context:
    def __init__(self,target,*,fail_start=False):
        self.real=multiprocessing.get_context('spawn')
        self.target=target;self.fail_start=fail_start;self.pipes=[];self.processes=[];self.arguments=[];self.threads=[]

    def Pipe(self,duplex):
        if duplex is not False:raise AssertionError('one-way private pipe required')
        value=self.real.Pipe(duplex=False);self.pipes.append(value);return value

    def Process(self,*,target,args,daemon):
        if target is not worker._run or daemon is not True:raise AssertionError('fresh bounded worker expected')
        self.arguments.append(args)
        actual=self.real.Process(target=self.target,args=args,daemon=daemon)
        # A wrapper keeps injected test callbacks OFF the real Process object:
        # Windows spawn pickles that object before the disposable child starts.
        class Tracked:
            def __getattr__(self,name):return getattr(actual,name)
            def start(self):return actual.start()
        p=Tracked()
        if self.fail_start:
            def refuse():raise OSError('controlled disposable spawn refusal')
            p.start=refuse
        self.processes.append(p);return p


class CheckpointAdmissionTransportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Distinct bounded strings prevent pickle memoisation from turning this
        # deliberate8MB pipe-pressure payload into a tiny repeated reference.
        cls.large=tuple(f'{i:06d}'+('x'*994)for i in range(8192))

    def client(self):
        result=object.__new__(worker.WorkerClient)
        result.config={'max_block_age_seconds':120};result.activation_config=None
        result.transaction_config=None;result._checkpoint_admission=self.large
        result._lock=threading.Lock();result._unreaped=None
        return result

    def request(self,client,context,seconds):
        original_send=worker._send_checkpoint_admission
        def tracked_send(*args):
            context.threads.append(threading.current_thread())
            return original_send(*args)
        with (patch.object(worker.multiprocessing,'get_context',return_value=context),
              patch.object(worker,'HARD_SECONDS',seconds),
              patch.object(worker,'_send_checkpoint_admission',tracked_send),redirect_stdout(io.StringIO())):
            return client._request('protocol')

    def assert_reaped(self,context):
        self.assertEqual(len(context.processes),1)
        self.assertTrue(context.processes[0]._closed)
        self.assertTrue(all(receiver.closed and sender.closed for receiver,sender in context.pipes))
        self.assertTrue(all(not thread.is_alive()for thread in context.threads))

    def test_new_large_transfer_occurs_after_tracked_spawn_and_releases_both_handles(self):
        client=self.client();context=_Context(_receive)
        self.assertEqual(self.request(client,context,8),{'received':8192,'characters':8192000})
        self.assert_reaped(context);self.assertIsNone(client._unreaped)
        self.assertEqual(len(context.arguments[0]),7)
        self.assertIs(context.arguments[0][-1],context.pipes[0][0])
        self.assertTrue(all(argument is not self.large for argument in context.arguments[0]))
        self.assertFalse(client._lock.locked())

    def test_new_nonreading_child_cannot_hold_sender_beyond_same_deadline(self):
        client=self.client();context=_Context(_nonreading);started=time.monotonic()
        with self.assertRaisesRegex(WorkLimit,'deadline'):self.request(client,context,2)
        self.assertLess(time.monotonic()-started,6)
        self.assert_reaped(context);self.assertIsNone(client._unreaped)
        self.assertFalse(client._lock.locked())

    def test_new_early_child_exit_and_spawn_failure_close_unused_parent_reader(self):
        client=self.client();context=_Context(_early_exit)
        with self.assertRaises(RpcError):self.request(client,context,5)
        self.assert_reaped(context);self.assertIsNone(client._unreaped)
        client=self.client();context=_Context(_receive,fail_start=True)
        try:
            with self.assertRaises(RpcError):self.request(client,context,5)
            self.assertTrue(all(receiver.closed and sender.closed for receiver,sender in context.pipes))
            self.assertIsNone(client._unreaped);self.assertFalse(client._lock.locked())
        finally:
            context.processes[0].close()

    def test_new_uncertain_sender_cleanup_quarantines_before_lease_reuse(self):
        client=self.client();context=_Context(_nonreading);release=threading.Event()
        def delayed(connection,admission,outcome):
            try:release.wait(5)
            finally:connection.close()
        try:
            with patch.object(worker,'_send_checkpoint_admission',delayed),self.assertRaises(RpcError):
                self.request(client,context,.3)
            self.assertIsNotNone(client._unreaped)
            thread,connection,_=client._unreaped_admission
            self.assertTrue(thread.is_alive());self.assertFalse(connection.closed)
            with patch.object(worker.multiprocessing,'get_context')as spawn,self.assertRaises(RpcError):
                client._request('protocol')
            spawn.assert_not_called();self.assertFalse(client._lock.locked())
        finally:
            release.set()
            if hasattr(client,'_unreaped_admission'):
                client._unreaped_admission[0].join(3)
        self.assert_reaped(context)
        self.assertIsNotNone(client._unreaped)  # No automatic repair/reset.

    def test_new_interrupted_transfer_reaps_child_before_sender_join(self):
        client=self.client();context=_Context(_nonreading);original=threading.Thread.join;interrupted=[]
        def cancel(thread,timeout=None):
            if thread.name=='popl-checkpoint-admission-send' and not interrupted:
                # Cancel an actual established transfer, not Win32's separate
                # spawn-handle duplication/bootstrap. Both remain bounded.
                ready=Path(context.arguments[0][0]+'.ready');until=time.monotonic()+3
                while not ready.exists()and time.monotonic()<until:time.sleep(.01)
                self.assertTrue(ready.exists())
                interrupted.append(True)
                raise KeyboardInterrupt
            return original(thread,timeout)
        with patch.object(threading.Thread,'join',cancel),self.assertRaises(KeyboardInterrupt):
            self.request(client,context,5)
        self.assert_reaped(context);self.assertIsNone(client._unreaped)
        self.assertFalse(client._lock.locked())

    def test_new_interrupted_reaping_or_sender_start_quarantines_and_releases_lock(self):
        client=self.client();context=_Context(_nonreading);factory=context.Process
        def altered_process(**kwargs):
            p=factory(**kwargs)
            def cancel():raise KeyboardInterrupt
            p.terminate=cancel
            return p
        context.Process=altered_process
        try:
            with self.assertRaises(RpcError):self.request(client,context,2)
            self.assertIsNotNone(client._unreaped)
            self.assertFalse(client._lock.locked())
            self.assertIs(client._unreaped,context.processes[0])
            self.assertTrue(hasattr(client,'_unreaped_admission'))
            with patch.object(worker.multiprocessing,'get_context')as spawn,self.assertRaises(RpcError):
                client._request('protocol')
            spawn.assert_not_called()
        finally:
            p=context.processes[0]
            if p.is_alive():p.kill()
            p.join(3)
            if hasattr(client,'_unreaped_admission'):client._unreaped_admission[0].join(3)
            p.close()
            if hasattr(client,'_unreaped_directory'):client._unreaped_directory.cleanup()
        self.assert_reaped(context)
        # A start interruption has an uncertain future writer; the parent must
        # retain its handle instead of racing a concurrent close. This fixture
        # proves no thread actually started, so the TEST may clean it afterward.
        client=self.client();context=_Context(_nonreading);original=threading.Thread.start
        def cancel_start(thread):
            if thread.name=='popl-checkpoint-admission-send':raise KeyboardInterrupt
            return original(thread)
        try:
            with patch.object(threading.Thread,'start',cancel_start),self.assertRaises(RpcError):
                self.request(client,context,5)
            self.assertIsNotNone(client._unreaped);self.assertFalse(client._lock.locked())
            thread,connection,_=client._unreaped_admission
            self.assertIsNone(thread.ident);self.assertFalse(connection.closed)
        finally:
            if hasattr(client,'_unreaped_admission'):client._unreaped_admission[1].close()
        self.assert_reaped(context)

    def test_new_received_admission_reaches_real_projection_after_channel_close(self):
        from tests_python import test_checkpoint_admission_integration as fixtures
        fixture=fixtures.CheckpointAdmissionIntegrationTests('runTest')
        self.addCleanup(fixture.doCleanups)
        f=fixture.fixture();capsule=fixture.prepare(f)
        expected=fixture.projection(f).earnings(str(f.i))
        class Channel:
            closed=False
            def recv(self):return capsule
            def close(self):self.closed=True
        channel=Channel();observations=[]
        def make(config,**kwargs):
            observations.append(channel.closed)
            self.assertIs(kwargs['_checkpoint_admission'],capsule)
            return fixture.projection(f,config,**kwargs)
        output=Path(f.tmp.name)/'actual-child-channel.json'
        with patch.object(worker,'Projection',side_effect=make):
            worker._run(output,f.config,None,'earnings',str(f.i),None,channel)
        self.assertEqual(observations,[True])
        self.assertEqual(json.loads(output.read_text()),{'ok':expected})

    def test_new_very_early_cancel_is_clean_or_explicitly_quarantined_in_isolation(self):
        code=r'''
import json,threading
from unittest.mock import patch
from frontend_api import worker
from zzz_ops.errors import RpcError
from tests_python.test_checkpoint_admission_transport import CheckpointAdmissionTransportTests,_Context,_nonreading
CheckpointAdmissionTransportTests.setUpClass()
fixture=CheckpointAdmissionTransportTests('runTest');client=fixture.client();context=_Context(_nonreading)
original=threading.Thread.join;interrupted=[];kind=None
def cancel(thread,timeout=None):
    if thread.name=='popl-checkpoint-admission-send'and not interrupted:
        interrupted.append(True)
        raise KeyboardInterrupt
    return original(thread,timeout)
try:
    with patch.object(threading.Thread,'join',cancel):
        fixture.request(client,context,5)
except BaseException as error:kind=type(error).__name__
try:
    unlocked=not client._lock.locked()
    clean=(client._unreaped is None and all(p._closed for p in context.processes)and
           all(r.closed and w.closed for r,w in context.pipes)and
           all(not t.is_alive()for t in context.threads))
    refused=False
    if client._unreaped is not None:
        with patch.object(worker.multiprocessing,'get_context')as spawn:
            try:client._request('protocol')
            except RpcError:refused=True
        refused=refused and not spawn.called
    retained=hasattr(client,'_unreaped_admission')or hasattr(client,'_unreaped_directory')
    quarantined=client._unreaped is not None and retained and refused
    result={'complete':bool(interrupted)and kind in('KeyboardInterrupt','RpcError')and unlocked and(clean or quarantined),
            'clean':clean,'quarantined':quarantined,'lock_released':unlocked,
            'new_lease_refused':refused,'exception_kind':kind,'early_cancel_observed':bool(interrupted)}
finally:
    # TEST-only cleanup of known disposable children. Any quarantined daemon
    # writer's uncertain handle dies with this isolated interpreter, not a
    # subsequent test or an adopted service. No automatic production reset.
    for p in context.processes:
        if not p._closed:
            if p.pid is not None:
                if p.is_alive():p.kill()
                p.join(3)
            p.close()
    for t in context.threads:t.join(.3)
    if hasattr(client,'_unreaped_directory'):client._unreaped_directory.cleanup()
print(json.dumps(result,sort_keys=True))
'''
        result=subprocess.run([sys.executable,'-B','-c',code],stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE,timeout=12)
        self.assertEqual(result.returncode,0)
        self.assertLessEqual(len(result.stdout)+len(result.stderr),65536)
        record=json.loads(result.stdout)
        self.assertTrue(record['complete']);self.assertTrue(record['early_cancel_observed'])
        self.assertTrue(record['lock_released'])
        self.assertTrue(record['clean']or(record['quarantined']and record['new_lease_refused']))

    def test_new_bad_channel_or_preparation_never_falls_back_to_full_admission(self):
        class Channel:
            def __init__(self):self.closed=False;self.reads=0
            def recv(self):self.reads+=1;return None
            def close(self):self.closed=True
        with tempfile.TemporaryDirectory()as directory:
            for enabled in (False,True):
                channel=Channel();output=Path(directory)/('prep.json'if enabled else'bad.json')
                with patch.object(worker,'Projection')as projection:
                    worker._run(output,{},{}if enabled else None,'protocol',None,None,channel)
                projection.assert_not_called();self.assertTrue(channel.closed)
                self.assertEqual(channel.reads,0 if enabled else 1)
                self.assertEqual(json.loads(output.read_text()),{'error':'unavailable'})
        self.assertEqual(worker.HARD_SECONDS,30);self.assertEqual(worker.MAX_RESULT,1048576)


if __name__=='__main__':unittest.main()
