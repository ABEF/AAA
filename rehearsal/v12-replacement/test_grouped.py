"""V12 grouped-call planning only. Invented progress, no chain access."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import grouped as tool
from test_remaining import DIMS, snapshot


class Grouped(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tool.verify_inputs()

    def test_full_paths_and_distinct_post_funding_abort(self):
        for r, commit, abort in ((17, 963, 970), (65, 2471, 2484)):
            result = tool.grouped(1000, 1, 1, r, 40, seconds_per_call=5)
            self.assertEqual(set(result['paths']), {'commit', 'fully_fund_then_abort'})
            self.assertEqual(result['paths']['commit']['grouped_calls'], commit)
            self.assertEqual(result['paths']['fully_fund_then_abort']['grouped_seconds'], abort * 5)
            self.assertFalse(result['ready_for_submission'] or result['production_approved'])
            self.assertIsNone(result['next_group'])
        self.assertEqual(result['paths']['fully_fund_then_abort']['direct_seconds'], 90930)
        self.assertEqual(result['paths']['fully_fund_then_abort']['grouped_calldata_bytes'], 489680)
        self.assertEqual(result['paths']['commit']['grouped_calldata_bytes'], 485052)
        self.assertEqual([x['exports'] for x in result['slots'].values()], [16, 16, 16, 48, 1033, 1])
        self.assertEqual([x['imports'] for x in result['slots'].values()], [32, 32, 32, 190, 1033, 1])
        funded = snapshot(complete=True, funds=71)
        done = tool.grouped(*DIMS, progress=funded, seconds_per_call=5)
        self.assertEqual(done['paths']['abort_now'], dict(direct_calls=73, grouped_calls=14,
                         direct_calldata_bytes=4836, grouped_calldata_bytes=4632,
                         calls_saved=59, direct_seconds=365, grouped_seconds=70))
        self.assertEqual(done['paths']['commit']['grouped_calls'], 1)
        self.assertEqual(done['stage'], 'governance_decision')
        self.assertIsNone(done['next_group'])

    def test_control_boundaries_do_not_propose_groups(self):
        for progress, stage, calls in (
            (snapshot(settled=4, export=[0]*6), 'settlement_pending', 2466),
            (snapshot(imported=[1001,1005,1001,3026,66066,5]), 'complete_import_pending', 14),
            (snapshot(settled=3, export=[0]*6, returns=0), 'finish_abort_pending', 1),
            (snapshot(complete=True, funds=36, returns=36), 'finish_abort_pending', 1),
        ):
            result = tool.grouped(*DIMS, progress=progress)
            self.assertEqual(result['stage'], stage)
            self.assertIsNone(result['next_group'])
            branch = 'abort_in_progress' if stage == 'finish_abort_pending' else 'commit'
            self.assertEqual(result['paths'][branch]['grouped_calls'], calls)
            self.assertIsNone(result['paths'][branch]['grouped_seconds'])

    def test_uneven_restarts_pin_the_correct_prefix_and_slot(self):
        for importing, position, slot, stop in (
            (False, [1001,999,1,3000,66066,0], 1, 1005),
            (True, [1001,1005,999,2601,2,5], 2, 1001),
            (True, [1001,1005,1001,909,700,1], 3, 925),
            (True, [1001,1005,1001,3026,32064,0], 4, 32128),
        ):
            p = snapshot(imported=position) if importing else snapshot(export=position)
            peer = p['destination' if importing else 'source']
            result = tool.grouped(*DIMS, progress=p)
            self.assertEqual(result['next_group'], dict(method='pages', id=peer['handoff_id'],
                             importing=importing, slot=slot, cursor=position[slot], stop=stop,
                             expectedPrefix=peer['roots'][slot]))
            self.assertEqual(result['paths']['abort_now']['grouped_calls'], 2)
            self.assertEqual(tool.grouped(*DIMS, progress=p, max_rows=1)['next_group']['stop'],
                             position[slot] + 1)

    def test_sparse_flags_are_sorted_and_never_replayed(self):
        p = snapshot(complete=True, funds=71)
        holes = [[4, 52], [4, 6], [4, 30]]
        for pair in holes:
            p['source']['funded'].remove(pair)
            p['destination']['incoming_funded'].remove(pair)
        result = tool.grouped(*DIMS, progress=p, max_legs=2)
        self.assertEqual(result['next_group'], dict(method='backing', id=p['source']['handoff_id'],
                         returning=False, slot=4, indices=[6, 30], expectedStateRoot=p['source']['state_root']))
        self.assertEqual(result['paths']['commit']['grouped_calls'], 3)
        self.assertEqual(result['paths']['abort_now']['grouped_calls'], 36)
        p = snapshot(complete=True, funds=71, returns=0)
        p['source']['returned'] = [x for x in p['source']['funded'] if x not in holes]
        p['destination']['incoming_funded'] = holes
        result = tool.grouped(*DIMS, progress=p)
        self.assertEqual(set(result['paths']), {'abort_in_progress'})
        self.assertEqual(result['paths']['abort_in_progress']['grouped_calls'], 2)
        self.assertEqual(result['paths']['abort_in_progress']['grouped_calldata_bytes'], 296)
        self.assertTrue(result['next_group']['returning'])
        self.assertEqual(result['next_group']['indices'], [6, 30, 52])
        self.assertEqual(result['next_group']['slot'], 4)

    def test_partial_bytes_account_for_each_leg_and_terminal_call(self):
        # All slots but royalties fully funded. One selection of six left to
        # fund and eleven groups to return (three pairs and 59 in royalties).
        p = snapshot(complete=True, funds=71)
        for pair in [[4,i] for i in range(6)]:
            p['source']['funded'].remove(pair)
            p['destination']['incoming_funded'].remove(pair)
        result = tool.grouped(*DIMS, progress=p)['paths']
        self.assertEqual(result['commit']['grouped_calldata_bytes'], 388+4)
        self.assertEqual(result['abort_now']['grouped_calldata_bytes'], 8+3*260+7*452+292)
        self.assertEqual(result['fully_fund_then_abort']['grouped_calldata_bytes'], 388+4632)
        settled = snapshot(export=[0]*6, settled=2)
        after = tool.grouped(*DIMS, progress=settled)['paths']['commit']
        self.assertEqual(after['grouped_calldata_bytes'], 485052-4-2*36)
        self.assertEqual(after['direct_calldata_bytes'], 15100680-4-2*36)

    def test_reduced_limits_and_long_alias_lists(self):
        for dims in ((0,0,0,1,32), (19,3,150,9,65), (1000,4,10**32,65,41)):
            result = tool.grouped(*dims, max_rows=8, max_legs=1)
            for path in result['paths'].values():
                self.assertEqual(path['direct_calls'], path['grouped_calls'])
        for rows, legs in ((0,8), (65,8), (64,0), (64,9), (True,8), (64,1.0)):
            with self.assertRaises(ValueError):
                tool.grouped(*DIMS, max_rows=rows, max_legs=legs)

    def test_disagreeing_state_refuses_candidate(self):
        for key in ('block_hash', 'handoff_id', 'state_root', 'incoming_funded'):
            p = snapshot(complete=True, funds=36)
            p['destination'][key] = [] if key == 'incoming_funded' else '0x' + '99'*32
            with self.assertRaises(ValueError):
                tool.grouped(*DIMS, progress=p)

    def test_restart_at_every_group_boundary(self):
        # Walk the whole maximum plan using invented confirmed prefixes.
        # Each iteration discards the old plan and takes only its next group.
        p = snapshot(export=[0]*6)
        a, b = p['source'], p['destination']
        left = 2484 - 7  # freeze and the six settlements are separate
        size = 489680 - 4 - 6*36
        for _ in range(left):
            result = tool.grouped(*DIMS, progress=p)
            path = result['paths']['abort_in_progress' if a['phase']==6 else 'fully_fund_then_abort']
            self.assertEqual((path['grouped_calls'], path['grouped_calldata_bytes']), (left, size))
            stage, group = result['stage'], result['next_group']
            left -= 1
            if group is None:
                size -= 4
                if stage == 'complete_import_pending':
                    b.update(import_complete=True, phase=2, state_root=a['state_root'])
                elif stage == 'governance_decision':
                    self.assertEqual(result['paths']['commit']['grouped_calls'], 1)
                    self.assertEqual(result['paths']['abort_now']['grouped_calls'], 14)
                    a['phase'], b['phase'] = 6, 7
                else:
                    self.assertEqual(stage, 'finish_abort_pending')
                    self.assertEqual(left, 0)
                continue
            slot = group['slot']
            size -= 196
            if stage in ('export', 'import'):
                peer = b if group['importing'] else a
                self.assertEqual(group['expectedPrefix'], peer['roots'][slot])
                self.assertEqual(group['cursor'], peer['cursor'][slot])
                stop = group['stop']
                peer['cursor'][slot] = stop
                peer['roots'][slot] = '0x'+f'{(slot+1)*100000+stop:064x}'
                if stage == 'export' and a['cursor']==a['record_count']:
                    a['state_root'] = snapshot()['source']['state_root']
            else:
                self.assertEqual(group['returning'], stage == 'return')
                self.assertEqual(group['expectedStateRoot'], b['state_root'])
                for index in group['indices']:
                    size -= 32
                    if stage == 'fund':
                        a['funded'].append([slot,index])
                        b['incoming_funded'].append([slot,index])
                    else:
                        a['returned'].append([slot,index])
                        b['incoming_funded'].remove([slot,index])
        self.assertEqual((left, size), (0, 0))
        self.assertEqual(a['funded'], a['returned'])
        self.assertEqual(len(a['returned']), 71)
        self.assertEqual(b['incoming_funded'], [])


if __name__ == '__main__':
    unittest.main()
