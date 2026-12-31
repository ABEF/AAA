"""Only new V12 remaining-work, recovery and fee-sensitivity cases. No RPC."""
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parent))
import remaining as tool

DIMS = (1000,1,1,65,40)


def layout(n,b,l,r,u):
    # Independent ordered records from each of the six canonicalExport bodies.
    return [[160+len(bytes(u)+bytes(-u%32))]+[128]*n,
            [192]+[384]*b+[64]*l+[128]*n+[96,96], [64]*(n+1),
            [256,320,320]+[256]*n+[992]*(2023 if n else 0),
            [160]+[192]*r+([128]+[96]*r)*n, [64,160,160]+[128]*(2*b)]


def snapshot(dims=DIMS, *, settled=6, export=None, imported=None, complete=False,
             funds=0, returns=None):
    """Invented identities and prefix hashes. Never a live progress file."""
    counts = list(map(len,layout(*dims)))
    assets = [0,2,0,2,dims[3],2]
    all_legs = [[slot,i] for slot,total in enumerate(assets) for i in range(total)]
    funded = all_legs[::-1][:funds]
    exported = counts.copy() if export is None else list(export)
    received = list(imported) if imported is not None else counts.copy() if complete else [0]*6
    def peer(source, cursor):
        return dict(chain_id=31337,block_hash='0x'+'33'*32,handoff_id='0x'+'44'*32,
                    controller='0x'+('11' if source else '22')*20,peer='0x'+('22' if source else '11')*20,
                    record_count=counts.copy(),asset_count=assets.copy(),cursor=cursor,
                    roots=['0x'+f'{(i+1)*100000+k:064x}' if k else tool.ZERO for i,k in enumerate(cursor)],
                    state_root=tool.ZERO)
    src, dst = peer(True,exported),peer(False,received)
    src.update(phase=6 if returns is not None else 8 if settled<6 else 1,settlement_cursor=settled,
               funded=funded,returned=funded[:returns or 0])
    dst.update(phase=7 if returns is not None else 2 if complete else 4,
               import_complete=complete,incoming_funded=funded[returns or 0:][::-1])
    if exported==counts:
        # Encode fixed arrays independently as a stream of 19 words.
        words = [src['handoff_id']]+[hex(v) for v in counts+assets]+src['roots']
        src['state_root'] = '0x'+tool.keccak256(bytes.fromhex(''.join(v[2:].zfill(64) for v in words))).hex()
    if complete:
        dst['state_root'] = src['state_root']
    return dict(source=src,destination=dst)


class Tail(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tool.verify_release()

    def test_two_capacities_and_reserve(self):
        for r,commit,abort in ((17,6054,6078),(65,18114,18186)):
            x=tool.remaining(1000,1,1,r,40,fee_wei=10**12,seconds_per_call=5,retry_calls=1)
            self.assertEqual(x['paths']['commit']['calls'],commit)
            self.assertEqual(x['paths']['fully_fund_then_abort']['calls'],abort)
            self.assertEqual(x['scenario_reserve'],dict(calls=abort+1,wei=str((abort+1)*10**12),
                                                        seconds=(abort+1)*5))
            self.assertFalse(x['ready_for_submission'] or x['production_approved'])

    def test_variable_width_prefixes(self):
        for dims in ((0,0,0,1,32),(5,4,17,3,33),(1000,1,1,65,40)):
            for slot,records in enumerate(layout(*dims)):
                cursors=[0]*6
                prefix = 0
                for index,width in enumerate(records,1):
                    prefix += width
                    cursors[slot]=index
                    self.assertEqual(tool.prefix_bytes(cursors,*dims)[slot],prefix)
        huge = 10**32
        self.assertEqual(tool.prefix_bytes([0,2+huge,0,0,0,0],1,1,huge,1,40)[1],
                         192+384+64*huge)

    def test_uneven_midpage_restarts(self):
        dims = (13,3,16,7,65)
        rows = layout(*dims)
        for sizes in ((8,)*6,(1,8,2,3,4,5)):
            for pos in ([1,3,4,1,2,0],[4,7,9,10,57,3],[14,20,14,2030,112,8]):
                for exporting in (True,False):
                    args = {'export':pos} if exporting else {'imported':pos}
                    x=tool.remaining(*dims,progress=snapshot(dims,**args),export_page=sizes,import_page=sizes)
                    total_calls, total_bytes = 1+13+1, 4+13*68+4
                    for i, records in enumerate(rows):
                        if exporting:
                            for _ in range(pos[i],len(records),sizes[i]):
                                total_calls += 1
                                total_bytes += 68
                        for j in range(0 if exporting else pos[i],len(records),sizes[i]):
                            total_calls += 1
                            total_bytes += 100+sum(64+b for b in records[j:j+sizes[i]])
                    self.assertEqual(x['paths']['commit']['calls'],total_calls)
                    self.assertEqual(x['paths']['commit']['calldata_bytes'],total_bytes)
                    self.assertEqual(x['paths']['abort_now']['calls'],2)

    def test_settlement_and_import_boundary(self):
        for n in range(7):
            x=tool.remaining(*DIMS,progress=snapshot(settled=n,export=[0]*6))
            self.assertEqual(x['paths']['commit']['calls'],18113-n)
            self.assertEqual(x['paths']['abort_now']['calls'],2)
        x=tool.remaining(*DIMS,progress=snapshot(imported=list(map(len,layout(*DIMS)))))
        self.assertEqual(x['paths']['commit']['calls'],73)
        self.assertEqual(x['through_funding']['complete_import'],1)
        self.assertIsNone(x['scenario_reserve']['wei'])

    def test_matching_individual_funds_and_returns(self):
        for n in (0,1,36,70,71):
            s=snapshot(complete=True,funds=n)
            paths=tool.remaining(*DIMS,progress=s)['paths']
            self.assertEqual(paths['abort_now']['calls'],n+2)
            self.assertEqual(paths['commit']['calls'],72-n)
            self.assertEqual(paths['fully_fund_then_abort']['calls'],144-n)
            for returned in {0,n//2,n}:
                s=snapshot(complete=True,funds=n,returns=returned)
                paths=tool.remaining(*DIMS,progress=s)['paths']
                self.assertEqual(set(paths),{'abort_in_progress'})
                self.assertEqual(paths['abort_in_progress']['calls'],n-returned+1)
        x=tool.remaining(*DIMS,progress=snapshot(settled=1,export=[0]*6,returns=0))
        self.assertEqual(x['paths']['abort_in_progress']['calls'],1)

    def test_mismatch_and_impossible_stage_rejections(self):
        for key,value in [('block_hash','0x'+'55'*32),('chain_id',4663),('peer','0x'+'66'*20),
                          ('phase',5),('handoff_id','0x'+'77'*32),('state_root',tool.ZERO),
                          ('import_complete',1),('record_count',[1]*6),('asset_count',[0]*6),
                          ('cursor',[0]*6),('roots',[tool.ZERO]*6),
                          ('incoming_funded',[[1,0],[1,1]]),('incoming_funded',[[5,1],[5,1]])]:
            s=snapshot(complete=True,funds=2)
            s['destination'][key]=value
            with self.assertRaises(ValueError,msg=key):
                tool.remaining(*DIMS,progress=s)
        for s in (snapshot(export=[1]*6,imported=[1]*6),snapshot(funds=1),
                  snapshot(settled=5,export=[1]*6),snapshot(export=[1002,0,0,0,0,0]),
                  snapshot(complete=True,imported=[0]*6)):
            with self.assertRaises(ValueError):
                tool.remaining(*DIMS,progress=s)
        s=snapshot(complete=True,funds=2,returns=1)
        s['source']['returned']=[[1,0]]
        with self.assertRaises(ValueError):
            tool.remaining(*DIMS,progress=s)

    def test_bounded_snapshot_and_scenario_inputs(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'snapshot.json'
            p.write_text(json.dumps(snapshot()),encoding='utf-8')
            self.assertEqual(tool.load_progress(p),snapshot())
            for value in ('{"source":1,"source":2}', ' '*65537+'{}'):
                p.write_text(value,encoding='utf-8')
                with self.assertRaises(ValueError):
                    tool.load_progress(p)
        for opts in (dict(fee_wei=0),dict(seconds_per_call=True),dict(retry_calls=-1)):
            with self.assertRaises(ValueError):
                tool.remaining(*DIMS,**opts)


if __name__ == '__main__':
    unittest.main()
