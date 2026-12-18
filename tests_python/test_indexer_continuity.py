"""Reorgs without a log to disclose the branch change, and cursor-only loss."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from indexer.monitor import Indexer, IndexerSafetyError
from tests_python.test_indexer import A, B, C, Chain, h
from zzz_ops.errors import RpcError


class Continuity(unittest.TestCase):
    def setUp(self):
        root = TemporaryDirectory()
        self.addCleanup(root.cleanup)
        self.rpc = Chain()
        self.root = Path(root.name)
        self.idx = self.index('isolated', h(0))

    def index(self, name, parent):
        idx = Indexer(dict(chain_id=1, start_block=1, start_parent_hash=parent,
                           contracts=[A], confirmations=2, block_chunk=5,
                           database=str(self.root/(name+'.sqlite'))), self.rpc)
        self.addCleanup(idx.close)
        return idx

    def test_log_query_switches_branch(self):
        # A reorg can leave the entire result empty, or retain an identical
        # prefix. There is then no wrong blockHash in any returned log.
        for prefix, start, chunk in [(False, 5, 5), (True, 4, 5), (True, 2, 2)]:
            with self.subTest(prefix=prefix, start=start, chunk=chunk):
                self.rpc = Chain()
                original = self.rpc.call
                idx = self.index('range'+str(start), h(0))
                self.rpc.max_range = chunk
                if prefix:
                    self.rpc.transfer(1, B)
                before = list(idx.db.iterdump())

                def call(method, params):
                    result = original(method, params)
                    if method == 'eth_getLogs':
                        self.rpc.fork(start)
                        self.rpc.transfer(start, C)
                    return result

                with patch.object(self.rpc, 'call', call):
                    with self.assertRaises(RpcError):
                        idx.step()
                self.assertEqual(list(idx.db.iterdump()), before)
                self.assertEqual(idx.step(), chunk)
                self.assertEqual(idx.nft_owners(A), {'7': C})
                self.assertEqual(idx.db.execute('SELECT COUNT(*) FROM logs').fetchone()[0], 1+int(prefix))

    def test_lost_all_blocks_cannot_skip_past_cursor(self):
        self.idx = self.index('without-parent', None)
        self.rpc.transfer(3, C)
        self.idx.step()
        with self.idx.db:
            self.idx.db.execute('DELETE FROM blocks')
        before = list(self.idx.db.iterdump())
        self.rpc.head = 8
        with self.assertRaises(IndexerSafetyError) as error:
            self.idx.step()
        self.assertEqual(error.exception.code, 'database_boundary')
        self.assertEqual(before, list(self.idx.db.iterdump()))

    def test_pin_has_no_extra_round_trip_on_stable_range(self):
        with patch.object(self.rpc, 'call', wraps=self.rpc.call) as captured:
            self.assertEqual(self.idx.step(), 5)
        calls = [(m, params) for (m,params), _ in captured.call_args_list]
        self.assertEqual(calls[1], ('eth_getBlockByNumber',['0x5',False]))
        self.assertEqual(calls[2][0], 'eth_getLogs')
        self.assertEqual(calls[-1],calls[1])
        self.assertEqual(len(calls), 9)
