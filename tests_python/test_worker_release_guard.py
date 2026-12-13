"""Worker release timing, using simulated child outputs and real private files."""
import json
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import unittest
from unittest.mock import patch

from frontend_api import worker
from tests_python.test_frontend_api import configuration
from zzz_ops.errors import RpcError, WorkLimit


class ReleaseGuardTests(unittest.TestCase):
    def test_concurrent_supervisors_preserve_each_json_line(self):
        pieces = []
        start = threading.Barrier(4)

        def split_print(line, *, flush):
            self.assertTrue(flush)
            pieces.append(line)
            time.sleep(.001)  # Yield between the message and newline.
            pieces.append('\n')

        def emit(i):
            start.wait(timeout=3)
            for n in range(10):
                worker._log_record(dict(event='api_request' if i else 'api_worker_quarantined',
                                        sequence=10*i+n))

        with patch('builtins.print', split_print), ThreadPoolExecutor(max_workers=4) as pool:
            list(pool.map(emit, range(4)))
        records = [json.loads(line) for line in ''.join(pieces).splitlines()]
        self.assertEqual(sorted(row['sequence'] for row in records), list(range(40)))
        self.assertEqual(sum(row['event'] == 'api_worker_quarantined' for row in records), 10)

    def setUp(self):
        config = configuration()
        config['max_block_age_seconds'] = '120'  # Valid decimal configuration.
        self.client = worker.WorkerClient(config)
        self.wall = 1000.
        self.mono = 0.
        self.result = {'provenance': {'block_timestamp': 881}, 'count': 8}
        self.events = []

    def advance(self, elapsed, wall=None):
        self.mono += elapsed
        self.wall += elapsed if wall is None else wall

    def request(self, *, cleanup=None, flush=None, decode=None):
        def log(message, **options):
            self.events.append(json.loads(message)['outcome'])
            if flush:
                flush()

        def emit(*, target, args, daemon):
            self.assertIs(target, worker._run)
            self.assertTrue(daemon)
            self.path = Path(args[0])
            process.start.side_effect = lambda: self.path.write_bytes(
                json.dumps({'ok': self.result}).encode())
            return process

        original_read = Path.read_bytes

        def read(path):
            value = original_read(path)
            if path == self.path and decode:
                decode()
            return value

        with (patch.object(worker, 'time') as clock,
              patch.object(worker.multiprocessing, 'get_context') as context,
              patch.object(Path, 'read_bytes', read), patch('builtins.print', log)):
            clock.monotonic.side_effect = lambda: self.mono
            clock.time.side_effect = lambda: self.wall
            process = context.return_value.Process.return_value
            process.pid = 1
            process.exitcode = 0
            process.is_alive.return_value = False
            process.close.side_effect = cleanup
            context.return_value.Process.side_effect = emit
            return self.client.protocol()

    def test_numeric_config_and_just_unexpired_result(self):
        self.assertEqual(self.request(cleanup=lambda: self.advance(.999)), self.result)
        self.assertEqual(self.events, ['ok'])
        self.assertFalse(self.path.parent.exists())
        self.assertFalse(self.client._lock.locked())

    def test_cleanup_reaches_the_age_limit_and_next_read_can_recover(self):
        with self.assertRaisesRegex(WorkLimit, 'snapshot_expired'):
            self.request(cleanup=lambda: self.advance(1))
        self.assertEqual(self.events, ['snapshot_expired'])
        self.assertIsNone(self.client._unreaped)
        self.result['provenance']['block_timestamp'] = 999
        self.assertEqual(self.request(), self.result)

    def test_wall_jump_in_either_direction_cannot_extend_draft_or_snapshot(self):
        self.result['expires_at'] = 1001
        self.result['provenance']['block_timestamp'] = 990
        with self.assertRaisesRegex(WorkLimit, 'snapshot_expired'):
            self.request(cleanup=lambda: self.advance(.2, wall=1))
        self.result.pop('expires_at')
        self.result['provenance']['block_timestamp'] = 882
        with self.assertRaisesRegex(WorkLimit, 'snapshot_expired'):
            self.request(cleanup=lambda: self.advance(1, wall=-2))
        self.assertEqual(self.events, ['snapshot_expired'] * 2)

    def test_future_timestamp_after_rollback_refuses(self):
        self.result['provenance']['block_timestamp'] = 1030
        with self.assertRaisesRegex(WorkLimit, 'snapshot_expired'):
            self.request(cleanup=lambda: self.advance(.1, wall=-1))

    def test_output_read_and_cleanup_count_towards_hard_deadline(self):
        self.result['provenance']['block_timestamp'] = 1000
        for stage in ('decode', 'cleanup'):
            with self.subTest(stage=stage), self.assertRaisesRegex(WorkLimit, 'deadline'):
                self.request(**{stage: lambda: self.advance(30)})
        self.assertEqual(self.events, ['deadline'] * 2)

    def test_delayed_log_flush_does_not_release_stale_success(self):
        with self.assertRaisesRegex(WorkLimit, 'snapshot_expired'):
            self.request(flush=lambda: self.advance(1))

    def test_failed_cleanup_precedes_expiry_and_quarantines(self):
        def fail():
            self.advance(30)
            raise OSError('private cleanup details')

        with self.assertRaisesRegex(RpcError, 'worker cleanup failed'):
            self.request(cleanup=fail)
        self.addCleanup(self.client._unreaped_directory.cleanup)
        self.assertEqual(self.events, ['worker_cleanup_failed'])
        self.assertIsNotNone(self.client._unreaped)
        self.assertFalse(self.client._lock.locked())
        with patch.object(worker.multiprocessing, 'get_context') as spawn:
            with self.assertRaises(RpcError):
                self.client.protocol()
            spawn.assert_not_called()

    def test_malformed_child_expiry_cannot_disable_release_guard(self):
        for result in ({'expires_at': None}, {'expires_at': True},
                       {'provenance': {'block_timestamp': 999.5}}):
            self.result = result
            with self.subTest(result=result), self.assertRaisesRegex(RpcError, 'unavailable'):
                self.request()
