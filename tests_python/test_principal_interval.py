"""Offline independent direct payout-interval comparisons. No chain, wallet or journals."""
from copy import deepcopy
from pathlib import Path
import json
import runpy
import subprocess
import sys
import tempfile
import unittest

TOOL = Path(__file__).resolve().parents[1]/'scripts/check-principal-interval.py'
M = runpy.run_path(str(TOOL))
R = M['R']
A, B, EXIT, ZZZ = ('0x'+k*40 for k in 'abcd')


def word(number):
    return '0x'+f'{number:064x}'


def ledger(count=3):
    rows = [[n,str(2**255+n),A,0,'1','1','2','unpaid'] for n in range(1, count+1)]
    settlement = dict(bucket='7', closed=True, total_shares=str(count), allocated_shares=str(count),
                      eth_amount=str(count), allocated_eth=str(count), zzz_amount=str(count*2),
                      allocated_zzz=str(count*2))
    return dict(schema=2, kind='principal_inventory', ready_for_submission=False, chain=4663,
                projection_sha256='1'*64, source_sha256='2'*64, migration=EXIT, zzz=ZZZ,
                block=dict(number=10,hash=word(10),timestamp=50), totals={'unpaid':count},
                terminal=dict(minted_count=count, allocation_cursor=count+1, remaining_buckets=0,
                              remaining_eth=str(count), remaining_zzz=str(count*2), review_hash=word(33),
                              settlement_buckets=[settlement]),
                backing=dict(prefunds_excluded_from_allocations=True, native_balance_wei=str(count+1),
                             zzz_balance_raw=str(count*2)),
                receipt_scope='supplied_direct_distributions_and_owner_claims_only',
                columns=['mint_ordinal','token_id','current_owner','bucket_index','shares',
                         'eth_wei','zzz_raw','status'],
                outcome_columns=['mint_ordinal','event','recipient_at_payment'],positions=rows,receipts=[])


class Coverage(unittest.TestCase):
    def setUp(self):
        self.before = ledger()
        self.after = deepcopy(self.before)
        self.files = {}
        self.block(11)
        self.tx(11, 101, [1,2,3], ['paid','deferred'])
        self.tx(11, 102, [1,2,3], [])  # silent success
        self.block(12)
        self.tx(12, 103, [2], ['paid'], claim=True)
        self.tx(12, 104, [3], [], reverted=True)
        self.after['positions'][0][2] = B  # transfer after payment
        self.after['receipts'].reverse()

    def block(self, n):
        self.after['block'] = dict(number=n,hash=word(n),timestamp=n+40)
        for kind in ('block','header'):
            self.files[f'{n}.{kind}.json'] = dict(number=hex(n),hash=word(n),parentHash=word(n-1),
                                                 timestamp=hex(n+40),transactions=[])
        self.files[f'{n}.logs.json'] = []

    def tx(self, height, no, selection, events, claim=False, reverted=False):
        txid = word(no)
        slots = self.files[f'{height}.block.json']['transactions']
        data = R['CLAIM'] if claim else R['SELECTOR'] + word(32)[2:] + word(len(selection))[2:]
        data += ''.join(word(2**255+n)[2:] for n in selection)
        if claim:
            data += word(int(B,16))[2:]
        slot = dict(blockNumber=hex(height),blockHash=word(height),transactionIndex=hex(len(slots)))
        header = {'from':A,'to':EXIT,**slot}
        slots.append(dict(header,chainId=hex(4663),input=data,value='0x0',hash=txid))
        self.files[f'{height}.header.json']['transactions'].append(txid)
        rec = dict(header,transactionHash=txid,logs=[],status='0x0' if reverted else '0x1')
        self.files[txid+'.json'] = rec
        if reverted:
            return
        outcomes = []
        block_logs = self.files[f'{height}.logs.json']
        for j,n in enumerate(selection):
            event = events[j] if j < len(events) else 'no_event'
            recipient = (B if claim else A) if event == 'paid' else None
            outcomes.append([n,event,recipient])
            if event == 'no_event':
                continue
            topics, raw = [R[event.upper()], word(2**255+n)], '0x'
            if recipient:
                topics += [word(int(A,16)),word(int(recipient,16))]
                raw = word(1)+word(2)[2:]
                self.after['positions'][n-1][-1] = 'paid'
                totals = self.after['totals']
                totals['paid'] = totals.get('paid',0)+1
                totals['unpaid'] -= 1
                self.after['terminal'].update(remaining_eth=str(totals['unpaid']),
                                              remaining_zzz=str(2*totals['unpaid']))
                if totals['unpaid'] == 0:
                    del totals['unpaid']
            log = dict(slot,transactionHash=txid,topics=topics,address=EXIT,data=raw,
                       logIndex=hex(len(block_logs)),removed=False)
            block_logs.append(log)
            rec['logs'].append(deepcopy(log))
        self.after['receipts'].append(dict(transaction=txid, block=height,block_hash=word(height),
                                           index=len(slots)-1, sender=A, outcomes=outcomes,
                                           operation='owner_claim' if claim else 'distribution'))

    def compare(self, reverted=(word(104),)):
        return M['check_interval'](self.before,self.after,self.files.__getitem__,reverted)

    def test_paid_deferred_transferred_fallback_and_silent_reverted(self):
        result = self.compare()
        self.assertEqual(result['outstanding'],1)
        self.assertEqual(result['direct_outcomes'], dict(distribution=2,owner_claim=1,
                                                       paid=2,deferred=1,no_event=4))
        self.assertEqual(result['reviewed_reverts'],1)
        self.assertFalse(result['ready_for_submission'])

    def test_missing_direct_receipts_including_zero_event_and_status_zero(self):
        hashes = self.after['receipts']
        for row in hashes:
            self.after['receipts'] = [r for r in hashes if r != row]
            with self.assertRaises(R['ManagementBlocked']) as caught:
                self.compare()
            self.assertEqual(caught.exception.code,'omitted_direct_call')
        self.after['receipts'] = hashes
        with self.assertRaises(ValueError):
            self.compare(())
        self.files[word(104)+'.json']['status'] = '0x1'
        with self.assertRaises(ValueError):
            self.compare()

    def test_truncated_block_and_reorganization(self):
        self.files['11.block.json']['transactions'].pop()
        with self.assertRaises(ValueError):
            self.compare()
        self.files['11.header.json']['transactions'].pop()
        for key in ('12.block.json','12.header.json'):
            self.files[key]['parentHash'] = word(99)
        with self.assertRaises(R['ManagementBlocked']) as caught:
            self.compare()
        self.assertEqual(caught.exception.code,'discontinuous_history')

    def test_inconsistent_log_removed_or_extra_event_and_reordered_calls(self):
        for action in ('removed','omit','extra','reordered','amount'):
            prior = deepcopy(self.files)
            logs = self.files['11.logs.json']
            if action == 'removed': logs[0]['removed'] = True
            if action == 'omit': logs.pop()
            if action == 'extra': logs.append(logs[0])
            if action == 'reordered': logs.reverse()
            if action == 'amount': logs[0]['data'] = word(2)+word(1)[2:]
            with self.subTest(action=action),self.assertRaises(ValueError):
                self.compare()
            self.files = prior

    def test_hidden_owed_id_before_a_deferral_in_both_channels_and_receipt(self):
        self.files['11.logs.json'].pop(0)
        self.files[word(101)+'.json']['logs'].pop(0)
        self.after['receipts'][-1]['outcomes'][0] = [1,'no_event',None]
        with self.assertRaises(R['ManagementBlocked']) as caught:
            self.compare()
        self.assertEqual(caught.exception.code,'impossible_payment_sequence')

    def test_ledger_change_without_any_logs_and_backing_shortfall(self):
        self.after['backing']['zzz_balance_raw'] = '1'
        with self.assertRaises(ValueError):
            self.compare()
        self.after['backing']['zzz_balance_raw'] = '6'
        self.after['positions'][2][-1] = 'paid'
        self.after['terminal'].update(remaining_eth='0',remaining_zzz='0')
        self.after['totals'] = {'paid':3}
        with self.assertRaises(R['ManagementBlocked']) as caught:
            self.compare()
        self.assertEqual(caught.exception.code,'unexplained_ledger_change')

    def test_tampered_fallback_and_selection_and_interval_limit(self):
        for which in ('recipient','selection','limit','source','stamp'):
            before, after = deepcopy(self.before), deepcopy(self.after)
            if which == 'recipient': self.after['receipts'][0]['outcomes'][0][-1] = A
            if which == 'selection': self.after['receipts'][1]['outcomes'].reverse()
            if which == 'limit': self.after['block']['number'] = 139
            if which == 'source': self.before['source_sha256'] = 'f'*64
            if which == 'stamp': self.after['block']['timestamp'] += 1
            with self.subTest(which=which),self.assertRaises(ValueError):
                self.compare()
            self.before, self.after = before, after

    def test_maximum_population_and_receipts(self):
        self.before = ledger(1000)
        self.after = deepcopy(self.before)
        for index in range(32):
            ids = list(range(1+index*32,min(1001,33+index*32)))
            self.block(11+index)
            self.tx(11+index, 100+index, ids,['paid']*len(ids))
        sizes = [len(json.dumps(x)) for x in [self.before,self.after,*self.files.values()]]
        self.assertLessEqual(max(sizes),M['offline'].MAX_ARTIFACT)
        self.assertLessEqual(sum(sizes),M['MAX_FILES_BYTES'])
        result = self.compare(())
        self.assertEqual(result['direct_outcomes']['paid'],1000)
        self.assertEqual(result['outstanding'],0)
        with self.assertRaises(ValueError):
            self.compare((word(999),))

    def test_cli_capture_and_duplicate_field_refusal(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            for name,data in {**self.files,'start':self.before,'end':self.after}.items():
                (root/name).write_text(json.dumps(data),encoding='utf-8')
            def execute():
                return subprocess.run([sys.executable,'-I','-B',str(TOOL),'--before',str(root/'start'),
                                       '--after',str(root/'end'),'--history',folder,'--reverted',word(104)],
                                      capture_output=True,check=False,text=True,timeout=15)
            result = execute()
            self.assertEqual(result.returncode,0,(result.stdout,result.stderr))
            self.assertEqual(json.loads(result.stdout)['outstanding'],1)
            hashes = {name:M['digest'](data) for name,data in self.files.items()}
            self.assertEqual(json.loads(result.stdout)['history_sha256'],M['digest'](hashes))
            (root/'11.block.json').write_text('{"hash":0,"hash":1}',encoding='utf-8')
            self.assertEqual(execute().returncode,2)

    def test_inventory_scalar_types_and_time_bound(self):
        self.after['totals']['unpaid'] = True
        with self.assertRaises(R['ManagementBlocked']) as caught:
            M['inventory'](self.after)
        self.assertEqual(caught.exception.code,'totals')
        self.before['block']['number'] = 2**63
        with self.assertRaises(R['ManagementBlocked']) as caught:
            M['inventory'](self.before)
        self.assertEqual(caught.exception.code,'anchor')


if __name__ == '__main__':
    unittest.main()
