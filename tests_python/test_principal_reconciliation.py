"""Focused operator-side invariants, independent of the local Anvil capture."""
from copy import deepcopy
from pathlib import Path
import runpy
from types import SimpleNamespace
import unittest

T = runpy.run_path(str(Path(__file__).resolve().parents[1]/'scripts/reconcile-principal.py'))
Blocked = T['ManagementBlocked']
A, B = ['0x'+k*40 for k in 'ab']
TX, BLOCK = ['0x'+k*64 for k in '12']
C = '0x'+'c'*40
PARENT, TIP = ['0x'+k*64 for k in '34']


def word(n):
    return f'{n:064x}'


def selection(*ids):
    return T['SELECTOR'] + word(32) + word(len(ids)) + ''.join(map(word, ids))


def example():
    return {
        11: dict(ordinal=1, bucket=99, shares=1, amounts=[1, 0], owner=B, status='paid'),
        22: dict(ordinal=2, bucket=0, shares=0, amounts=[0, 0], owner=A, status='zero'),
        33: dict(ordinal=3, bucket=99, shares=2, amounts=[4, 2], owner=A, status='unpaid'),
        44: dict(ordinal=4, bucket=7, shares=1, amounts=[1, 1], owner=A, status='unpaid'),
    }


def terminal():
    return dict(minted_count=4, remaining_eth='5', remaining_zzz='3', settlement_buckets=[
        dict(bucket='7', total_shares='1', eth_amount='1', zzz_amount='1'),
        dict(bucket='99', total_shares='3', eth_amount='5', zzz_amount='2')])


class PayoutTest(unittest.TestCase):
    def setUp(self):
        same = dict(blockNumber='0x9', blockHash=BLOCK, transactionIndex='0x0')
        call = dict(same, to=B, **{'from': A})
        evidence = dict(same, address=B, removed=False, transactionHash=TX)
        payee = '0x'+word(int(A, 16))
        logs = [
            dict(evidence, logIndex='0x0', data='0x'+word(1)+word(0),
                 topics=[T['PAID'],'0x'+word(11),payee,payee]),
            dict(evidence, logIndex='0x1', data='0x', topics=[T['DEFERRED'],'0x'+word(33)])]
        self.tx = dict(call, chainId='0x1237', value='0x0', hash=TX, input=selection(11,22,33,44))
        self.rec = dict(call, status='0x1', transactionHash=TX, logs=logs)
        self.block = dict(hash=BLOCK, parentHash=PARENT, number='0x9', transactions=[TX])
        self.authority = {BLOCK:A, PARENT:A}
        self.handover = []
        self.wallet_code = '0x'
        self.logs = deepcopy(logs)

    def read(self, *, current=A, owner=False):
        def call(method, params):
            if method == 'eth_getCode':
                self.assertEqual(params[1], dict(blockHash=BLOCK, requireCanonical=True))
                return self.wallet_code
            if method == 'eth_getLogs' and params[0]['address'] == C:
                self.assertEqual(params, [dict(address=C, blockHash=BLOCK, topics=[T['ACCEPTED']])])
                return self.handover
            return {'eth_getTransactionByHash':self.tx, 'eth_getTransactionReceipt':self.rec,
                    'eth_getBlockByNumber':self.block, 'eth_getLogs':self.logs}[method]
        def verify(target, expected, block):
            self.assertEqual(block, dict(blockHash=BLOCK, requireCanonical=True))
            self.assertIn((target,expected), [(C,'access'),(B,'exit')])
        p = SimpleNamespace(start=2, chain=4663, rpc=SimpleNamespace(call=call),
            contracts=dict(access=SimpleNamespace(address=C,code_hash='access'),
                           principal_exit=SimpleNamespace(address=B,code_hash='exit')),
            _code=verify, _addr=lambda *args,block:self.authority[block['blockHash']],
            _uint=lambda role,method,who,block:int(who==self.authority[block['blockHash']]))
        return T['receipt'](p, {'number':10,'hash':TIP}, B, current, TX, example(),owner_claim=owner)

    def test_partial_payment_after_transfer_and_silent_tail(self):
        batch = self.read()
        self.assertEqual(batch['outcomes'], [[1,'paid',A],[2,'no_event',None],
                                             [3,'deferred',None],[4,'no_event',None]])
        self.assertEqual(T['plan'](example(), [batch]), dict(standard=[['44']], previously_deferred=[['33']]))

    def test_cumulative_rounding_and_remaining_one_unit(self):
        T['reconcile_units'](terminal(), example())
        bad = example()
        bad[11]['amounts'][0] += 1
        bad[33]['amounts'][0] -= 1
        with self.assertRaises(Blocked):
            T['reconcile_units'](dict(terminal(), remaining_eth='4'), bad)
        with self.assertRaises(Blocked):
            T['reconcile_units'](dict(terminal(), remaining_zzz='2'), example())

    def test_missing_ordinal_and_zero_share(self):
        bad = example()
        bad[22]['amounts'][0] = 1
        with self.assertRaises(Blocked):T['reconcile_units'](terminal(), bad)
        del bad[22]
        with self.assertRaises(Blocked):T['reconcile_units'](terminal(), bad)

    def test_later_payment_supersedes_deferral_even_in_reverse_input_order(self):
        first = self.read()
        later = dict(first, block=10, block_hash=TIP, outcomes=[[3,'paid',A]])
        rights = example()
        rights[33]['status'] = 'paid'
        self.assertEqual(T['plan'](rights, [later, first]), dict(standard=[['44']], previously_deferred=[]))
        with self.assertRaises(Blocked):T['plan'](rights, [first, later, later])

    def test_no_success_assumption_from_a_hash(self):
        self.rec = None
        with self.assertRaises(Blocked):self.read()

    def test_receipt_must_be_canonical(self):
        self.block['transactions'] = [BLOCK]
        with self.assertRaises(Blocked):self.read()

    def test_failure_means_stop(self):
        self.rec['status'] = '0x0'
        with self.assertRaises(Blocked):self.read()

    def test_missing_and_removed_events(self):
        self.logs[0]['removed'] = True
        with self.assertRaises(Blocked):self.read()
        self.logs.pop(0)
        with self.assertRaises(Blocked):self.read()

    def test_bad_recipient_amount_or_order(self):
        for kind in ('recipient','amount','order'):
            with self.subTest(kind=kind), self.assertRaises(Blocked):
                if kind=='recipient':
                    self.rec['logs'][0]['topics'][3]='0x'+word(int(B,16))
                elif kind=='amount':
                    self.rec['logs'][0]['topics'][3]=self.rec['logs'][0]['topics'][2]
                    self.rec['logs'][0]['data']='0x'+word(1)+word(1)
                else:
                    self.rec['logs'][0]['data']='0x'+word(1)+word(0)
                    self.tx['input']=selection(33,22,11,44)
                self.logs=deepcopy(self.rec['logs'])
                self.read()

    def test_selection_rejects_noncanonical_or_duplicate_input(self):
        self.assertEqual(len(T['decode_selection'](selection(*range(1,33)))),32)
        for payload in [selection(),selection(0),selection(1,1),selection(1)+'00',selection(1)+word(1),
                        selection(*range(1,34)),T['SELECTOR']+word(0)+word(1)+word(3)]:
            with self.subTest(size=len(payload)), self.assertRaises(ValueError):
                T['decode_selection'](payload)

    def test_unrelated_operation_or_sender(self):
        for key,value in [('from',B),('to',A),('value','0x1'),('chainId','0x1'),('input','0x')]:
            before = self.tx[key]
            self.tx[key] = value
            with self.subTest(key=key), self.assertRaises(Blocked):self.read()
            self.tx[key] = before

    def test_output_is_bounded(self):
        with self.assertRaises(Blocked):
            T['serialize']({'huge':'x'*(512*1024)})

    def test_receipt_requires_historical_authority_not_current_sender(self):
        self.assertEqual(self.read(current=C)['sender'], A)
        self.authority[BLOCK] = C
        with self.assertRaises(Blocked): self.read()
        self.authority[BLOCK] = A
        self.wallet_code = '0x6000'
        with self.assertRaises(Blocked): self.read()

    def test_rotation_on_both_sides_of_payment(self):
        before, after = '0x'+'5'*64, '0x'+'6'*64
        self.block['transactions'] = [before, TX, after]
        self.tx['transactionIndex'] = self.rec['transactionIndex'] = '0x1'
        for log in self.logs + self.rec['logs']:
            log.update(transactionIndex='0x1', logIndex=hex(int(log['logIndex'],16)+1))
        def change(i, pos, src, dst):
            return dict(self.logs[0],transactionIndex=hex(i),transactionHash=self.block['transactions'][i],
                        address=C,logIndex=hex(pos),data='0x',
                        topics=[T['ACCEPTED'],'0x'+word(int(src,16)),'0x'+word(int(dst,16))])
        self.authority = {PARENT:C,BLOCK:C}
        self.handover = [change(0,0,C,A),change(2,3,A,C)]
        self.assertEqual(self.read(current=C)['sender'], A)
        for bad in ([self.handover[0]], [self.handover[1]], self.handover[::-1],
                    [change(1,0,C,A),change(2,3,A,C)], [dict(self.handover[0],removed=True),self.handover[1]]):
            self.handover = bad
            with self.assertRaises(Blocked): self.read(current=C)

    def test_direct_fallback_recipient_bound_to_owner_and_input(self):
        self.tx['input'] = T['CLAIM']+word(11)+word(int(C,16))
        self.rec['logs'] = [self.logs[0]]
        self.logs = self.rec['logs']
        self.logs[0]['topics'][3] = '0x'+word(int(C,16))
        self.assertEqual(self.read(owner=True)['outcomes'], [[1,'paid',C]])
        with self.assertRaises(Blocked): self.read()
        self.logs[0]['topics'][2] = '0x'+word(int(C,16))
        with self.assertRaises(Blocked): self.read(owner=True)
        self.logs[0]['topics'][2] = '0x'+word(int(A,16))
        self.tx['input'] = T['CLAIM']+word(11)+word(int(A,16))
        with self.assertRaises(Blocked): self.read(owner=True)
        self.logs.clear()
        with self.assertRaises(Blocked): self.read(owner=True)

    def test_no_silent_hole_before_later_payment_or_deferral(self):
        self.tx['input'] = selection(44,11,22,33)
        first = self.read()
        with self.assertRaises(Blocked): T['plan'](example(), [first])
        rights = example()
        rights[44]['status'] = 'paid'
        T['plan'](rights, [first])  # Could have been paid before the batch.
        later = dict(first,block=10,block_hash=TIP,outcomes=[[4,'paid',A]])
        with self.assertRaises(Blocked): T['plan'](rights, [later, first])

    def test_conflicting_slots_heights_and_combined_cap(self):
        first = self.read()
        for bad in [dict(first),dict(first,index=1,block_hash=TIP),dict(first,block=10)]:
            bad['outcomes'] = [[4,'no_event',None]]
            with self.assertRaises(Blocked): T['plan'](example(), [first,bad])
        for hashes in [[TX], ['0x'+word(n+10) for n in range(32)]]:
            with self.assertRaises(Blocked) as exc:
                T['reconcile'](None,None,None,hashes,owner_claims=[TX])
            self.assertEqual(exc.exception.code,'receipt_list')

    def test_contract_wallet_inventory_is_ready_only_and_never_authorizes_a_direct_call(self):
        from tests_python.test_management_exit import ManagementExitTests
        from zzz_ops.manual_lp_review import UnsupportedGovernanceEnvelope
        ManagementExitTests.setUpClass()
        h = ManagementExitTests('runTest')
        h.setUp()
        self.addCleanup(h.doCleanups)
        with self.assertRaises(Blocked):
            h.reader.ready_inventory(h.gov)
        h.terminal(3)
        h.rpc.governance_code = '0x6000'
        view = h.reader.ready_inventory(h.gov)
        self.assertEqual(view['governance_wallet_scope'], 'ready_inventory_only')
        with self.assertRaises(Blocked):
            h.reader.ready_inventory(C)
        with self.assertRaises(UnsupportedGovernanceEnvelope):
            h.reader.base(h.gov, paused=None, phase=3)


if __name__ == '__main__':unittest.main()
