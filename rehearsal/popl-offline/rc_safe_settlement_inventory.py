"""Collect an independent 1,000-row RC1 Ready inventory at the frozen lab anchor.

Read-only Anvil loopback, no submission, fee model, wallet execution or signing.
The private rows feed separate Safe receipt controls, never a production plan.
"""
from argparse import ArgumentParser
import hashlib
import json
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE), str(ROOT)]
from rc_cold_payout import PRIOR, Scenario, address, need, number, screen, sha
from zzz_ops.principal_page import program, parse
from frontend_api.fixed_artwork import verify_id

READER = runpy.run_path(str(ROOT/'scripts/reconcile-principal.py'))


def run(args):
    prior = screen.load(args.fixture.parent/'result.json', PRIOR)
    seed = args.fixture/'private-genesis.json'
    allocation = screen.load(seed, prior['observed']['candidate']['seed'])
    roles = screen.load(args.roles,prior['roles'])[0]
    args.output.mkdir(mode=0o700,exist_ok=False)
    with screen.lab.Lab(args.anvil.resolve(),seed.resolve(),args.output.resolve()/'node',
                        number(allocation['timestamp'])) as node:
        node.reconstruct = False
        state = object.__new__(Scenario)
        state.node, state.a, state.state = node, roles, {}
        state.legs = (0,number(roles['zzz']))
        head = node.head()
        height = number(head['number'])
        first = state.one('migration','settlementBucketCount()')
        need(1<=first<=4 and state.one('migration','exitPhase()')==3
             and state.one('migration','exitMintedCount()')==1000
             and state.one('migration','allocationCursor()')==1001
             and state.one('migration','remainingBuckets()')==0,'Ready')
        settlements = []
        for i in range(first):
            b = state.one('migration','settlementBucketAt(uint256)',i)
            a,e,z,x,y,w,closed = state.get('migration','bucketSettlement(uint256)',b)
            need(a and (a,e,z,1)==(x,y,w,closed),'closed totals')
            settlements.append(dict(bucket=str(b),total_shares=str(a),eth_amount=str(e),
                               zzz_amount=str(z),allocated_shares=str(x),allocated_eth=str(y),
                               allocated_zzz=str(w),closed=True))
        review = '0x%064x' % state.one('migration','exitReviewHash()')
        totals = [state.one('migration','remaining'+asset+'()') for asset in ('ETH','ZZZ')]
        vault = roles['vault']
        origin = dict(chain_id=4663,vault=vault)
        backing = [state.cash('migration',k) for k in state.legs]
        need(totals==backing and min(totals)>0,'backing')
        term = dict(minted_count=1000,allocation_cursor=1001,remaining_buckets=0,
            review_hash=review,settlement_buckets=settlements,
            remaining_eth=str(totals[0]),remaining_zzz=str(totals[1]))
        slots = {int(row['bucket']):i for i,row in enumerate(settlements)}
        rows, rights = [], {}
        code = program()
        targets = [int(roles[k],16) for k in ('nft','vault','migration')]
        for offset in range(0,1000,32):
            count = min(32,1000-offset)
            parameters = b''.join(v.to_bytes(32,'big') for v in (*targets,offset+1,count,height))
            result = node.call('eth_call',dict(data='0x'+(code+parameters).hex(),gas=hex(24000000)),'latest')
            words = [int(w,16) for w in parse(result,parameters,count,4663)]
            for j in range(count):
                n,back,owner,units,bucket,status,e,z,allocated,paid,ce,cz = words[12*j:12*j+12]
                ordinal = offset+j+1
                verify_id({'origin':origin},n,ordinal,1000)
                need(n not in rights and ordinal==back and allocated==1 and paid==0 and
                     status==5 and units>0 and (e,z)==(ce,cz) and min(e,z)>0,'ordinal ledger')
                rows.append([ordinal,str(n),address(owner),slots[bucket],str(units),str(e),str(z),'unpaid'])
                rights[n] = dict(ordinal=ordinal,bucket=bucket,shares=units,status='unpaid',amounts=[e,z])
        READER['reconcile_units'](term,rights)
        need(head==node.head() and not node.reconstruct,'drift')
        calls=node.calls
    obj=dict(positions=rows,terminal=term,migration=roles['migration'],zzz=roles['zzz'],
             nft=roles['nft'],origin=origin)
    raw=(json.dumps(obj,sort_keys=True,separators=(',',':'))+'\n').encode()
    with (args.output/'private-rows.json').open('xb') as f:
        f.write(raw)
    report=dict(script=sha(Path(__file__)),rows_sha256=hashlib.sha256(raw).hexdigest(),
        calls=calls,positions=len(rows),owners=len({r[2] for r in rows}),pages=32,
        seed=sha(seed),roles=sha(args.roles),program=hashlib.sha256(code).hexdigest(),
        anvil=sha(args.anvil),aggregate_units=list(map(str,totals)),buckets=first,
        scope='Initial synthetic RC1 Ready block. All 12 getter words per ordinal. No provider or fee evidence.',
        submitted_transactions=0,deployment=False,sealing=False,production_approved=False)
    with (args.output/'result.json').open('xb') as f:
        f.write((json.dumps(report,indent=2,sort_keys=True)+'\n').encode())
    print('Reconciled',len(rows),'positions,',report['owners'],'owners in',calls,'calls.')


if __name__=='__main__':
    parser = ArgumentParser(allow_abbrev=False)
    for name in ('anvil','fixture','roles','output'):
        parser.add_argument('--'+name,required=True,type=Path)
    run(parser.parse_args())
