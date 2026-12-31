"""Synthetic V12 direct relay recovery, no external processes beyond the private offline CLI."""
from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import relay_recovery as r
from test_remaining import snapshot, layout, DIMS
from zzz_ops.abi import keccak256


def w(n):
    return f'{n:064x}'


def h(n):
    return '0x'+w(n)


def addr(n):
    return f'0x{n:040x}'


def digest(body):
    return keccak256(bytes.fromhex(body)).hex()


def case(stage, *, tail=False, revert=False):
    pos = [1001,1005,1001,3026,66066,3] if tail else [0]*6
    if stage=='export':
        before = snapshot(export=pos)
    elif stage=='import':
        before = snapshot(imported=pos)
    elif stage=='fund':
        before = snapshot(complete=True)
    else:
        before = snapshot(complete=True,funds=71,returns=0)
    src = before['source']
    after = deepcopy(before)
    for peer in after.values():
        peer['block_hash'] = h(102)
    plan = r.grouped.grouped(*DIMS,progress=before,max_rows=2,max_legs=2)
    intent = dict(dimensions=plan['dimensions'],max_rows=2,max_legs=2,snapshot_sha256=plan['snapshot_sha256'],
                  before_number=100,source_coordinator=addr(1),destination_coordinator=addr(2),
                  relay=addr(3),sender=addr(4),nonce=9,records=[],legs=[])
    tx_hash = h(99)
    base = dict(blockNumber='0x66',blockHash=h(102),transactionIndex='0x1')
    rc = dict(base,transactionHash=tx_hash,status='0x0' if revert else '0x1',logs=[],to=addr(3))
    rc['from'] = addr(4)
    tx = dict(base,hash=tx_hash,nonce='0x9',value='0x0',to=addr(3),chainId=hex(src['chain_id']))
    tx['from'] = addr(4)
    c = dict(chain_id=src['chain_id'],before_number=100,before_hash=src['block_hash'],
             receipt_number=102,receipt_hash=h(102),finalized_number=103,finalized_hash=h(103))
    proof = dict(canonical=c,transaction=tx,receipt=rc,balances=[])
    hid = src['handoff_id']

    def event(sig, *topics, data='0x'):
        if not revert:
            rc['logs'].append(dict(base,address=addr(2 if stage=='import' else 1),removed=False,
                                   topics=['0x'+keccak256(sig.encode()).hex(),hid,*map(h,topics)],data=data,
                                   logIndex=hex(7+len(rc['logs'])),transactionHash=tx_hash))

    if stage in ('export','import'):
        importing = stage=='import'
        peer = after['destination' if importing else 'source']
        slot = 5 if tail else 0
        start = pos[slot]
        prefix = peer['roots'][slot][2:]
        tx['input'] = '0x23212c24'+hid[2:]+w(importing)+w(slot)+w(start)+w(start+2)+prefix
        for row in (start,start+1):
            size = layout(*DIMS)[slot][row]
            record = w(row+3)*(size//32)
            intent['records'].append('0x'+record)
            prefix = digest(hid[2:]+w(slot)+w(row)+prefix+digest(record))
            if importing:
                event('RecordImported(bytes32,uint8,uint256)',slot,row)
            else:
                event('RecordExported(bytes32,uint8,uint256,bytes)',slot,row,data='0x'+w(32)+w(size)+record)
        if not revert:
            peer['cursor'][slot] += 2
            peer['roots'][slot] = '0x'+prefix
            if tail:
                peer['state_root'] = r.committed_root(peer)
                event('SnapshotCommitted(bytes32,bytes32)',data=peer['state_root'])
    else:
        undo = stage=='return'
        tx['input'] = '0x451df607'+hid[2:]+w(undo)+w(1)+w(160)+src['state_root'][2:]+w(2)+w(0)+w(1)
        for i, amount in enumerate((13,0)):
            token = addr(i*123)
            intent['legs'].append([i,token,amount,addr(5),addr(6),80,30])
            delta = 0 if revert else amount if undo else -amount
            proof['balances'].append([i,token,addr(5),addr(6),80+delta,30-delta])
            if revert:
                continue
            if undo:
                event('BackingReturned(bytes32,uint8,uint256)',1,i)
                after['source']['returned'].append([1,i])
                after['destination']['incoming_funded'].remove([1,i])
            else:
                event('BackingTransferred(bytes32,uint8,uint256,address,uint256)',1,i,
                      data='0x'+w(int(token,16))+w(amount))
                after['source']['funded'].append([1,i])
                after['destination']['incoming_funded'].insert(0,[1,i])
    return before,intent,after,proof,tx_hash


class RelayRecovery(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        r.grouped.verify_inputs()

    def test_hash_locked_receipts_across_all_stages(self):
        for stage in ('export','import','fund','return'):
            result = r.reconcile(*case(stage))
            self.assertEqual((result['stage'],result['result']),(stage,'matching_success'))
            self.assertFalse(result['ready_for_submission'] or result['production_approved'])
            self.assertEqual(r.reconcile(*case(stage,revert=True))['result'],'matching_revert')
        args = case('export',tail=True)
        self.assertEqual(r.reconcile(*args)['result'],'matching_success')
        args[3]['receipt']['logs'].pop()
        with self.assertRaises(ValueError):
            r.reconcile(*args)

    def test_unavailable_mismatched_or_not_final(self):
        original = case('export')
        for field,key,value in (
            ('canonical','finalized_number',101), ('canonical','before_hash',h(34)),
            ('canonical','receipt_hash',h(23)), ('transaction','nonce','0xb'),
            ('transaction','hash',h(29)), ('transaction','input','0x23212c24'),
            ('transaction','chainId','0x1'), ('transaction','value','0x1'),
            ('receipt','to',addr(8)), ('receipt','from',addr(8)), ('receipt','transactionHash',h(3)),
            ('receipt','blockHash',h(3)), ('receipt','status','0x0')):
            args = deepcopy(original)
            args[3][field][key] = value
            with self.assertRaises(ValueError,msg=key):
                r.reconcile(*args)
        args = deepcopy(original)
        args[3]['receipt'] = None
        with self.assertRaises(ValueError):
            r.reconcile(*args)

    def test_log_order_identity_prefix_and_competing_advance(self):
        for stage in ('export','import','fund','return'):
            original = case(stage)
            for key, value in (('removed',True), ('address',addr(88)), ('topics',[]),
                               ('data','0xff'), ('logIndex','0x9'),('transactionHash',h(42))):
                args = deepcopy(original)
                args[3]['receipt']['logs'][0][key] = value
                with self.assertRaises(ValueError,msg=key):
                    r.reconcile(*args)
        args = case('import')
        args[1]['records'][0] = '0x'+w(11)*7
        with self.assertRaises(ValueError):
            r.reconcile(*args)
        for reverted in (True,False):
            args = case('export',revert=reverted)
            # Another relayer independently progressed an untouched slot.
            args[2]['source']['cursor'][1] = 8
            args[2]['source']['roots'][1] = h(72)
            with self.assertRaisesRegex(ValueError,'competing'):
                r.reconcile(*args)

    def test_missing_leg_and_unbalanced_principal(self):
        for stage in ('fund','return'):
            args = case(stage)
            args[3]['balances'][0][-1] += 1
            with self.assertRaisesRegex(ValueError,'deltas'):
                r.reconcile(*args)
            args = case(stage)
            args[3]['receipt']['logs'].pop()
            with self.assertRaisesRegex(ValueError,'events'):
                r.reconcile(*args)
            args = case(stage)
            args[3]['balances'][0][2] = addr(55)
            with self.assertRaisesRegex(ValueError,'deltas'):
                r.reconcile(*args)

    def test_process_interruption_and_missing_receipt_leave_inputs_intact(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            args = case('return')
            cmd = []
            for name,obj in zip(('before','intent','after','evidence'),args[:-1],strict=True):
                path = root/(name+'.json')
                path.write_bytes(json.dumps(obj).encode())
                cmd.extend(['--'+name,str(path)])
            cmd.extend(['--tx-hash',args[-1]])
            script = str(HERE/'relay_recovery.py')
            def run(prefix, flags=cmd):
                return subprocess.run([sys.executable,'-I','-B',*prefix,*flags],
                                      capture_output=True,cwd=root,timeout=30)
            def capture():
                return {p.name:p.read_bytes() for p in root.iterdir()}
            saved = capture()
            # Stop the child after reconciliation but before emitting any result.
            injection = ('import sys,os;sys.path.insert(0,'+repr(str(HERE))+');'
                         'import relay_recovery as r; original=r.reconcile;'
                         'r.reconcile=lambda *a: (original(*a),os._exit(73));r.main()')
            killed = run(['-c',injection])
            self.assertEqual((killed.returncode,killed.stdout),(73,b''))
            self.assertEqual(capture(),saved)
            restarted = run([script])
            self.assertEqual(restarted.returncode,0)
            self.assertEqual(json.loads(restarted.stdout)['result'],'matching_success')
            self.assertEqual(capture(),saved)
            missing = root/'missing.json'
            args[3]['receipt'] = None
            missing.write_bytes(json.dumps(args[3]).encode())
            saved = capture()
            unresolved = run([script],[str(missing) if s==str(root/'evidence.json') else s for s in cmd])
            self.assertEqual((unresolved.returncode,unresolved.stdout),(1,b''))
            self.assertEqual(capture(),saved)


if __name__ == '__main__':
    unittest.main()
