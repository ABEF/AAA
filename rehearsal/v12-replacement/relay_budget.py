"""Size one direct V12 relay call from an offline, reviewed snapshot and inclusive estimates.

--review fields (64 KiB, lowercase hex, unsigned decimal JSON integers):
dimensions, snapshot_sha256, max_rows and max_legs from grouped.py,
chain_id, block_hash, relay, relay_code_hash, sender, block_gas_limit,
provider_gas_limit, operator_gas_limit, max_fee_per_gas_wei, fee_cap_wei,
quotes. Begin with quotes=[]. Append only successful, independently verified
quotes for the requested prefix, in order. Each object has request_sha256,
inclusive_gas (exact eth_estimateGas including posting), simulation_ok (true).
An offline digest binds inputs together. It cannot authenticate an RPC.
Only direct zero-value relay calls. No wallet wrapping, RPC, signing or sending.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
import grouped
from relay_recovery import calldata, exact
from remaining import hexword, load_progress, need, uint

MAX_GAS = 24_000_000


def size(progress, review):
    exact(review, 'dimensions snapshot_sha256 max_rows max_legs chain_id block_hash relay '
                  'relay_code_hash sender block_gas_limit provider_gas_limit operator_gas_limit '
                  'max_fee_per_gas_wei fee_cap_wei quotes')
    dims = review['dimensions']
    exact(dims, 'minted buckets aliases royalty_currencies base_bytes')
    values = ('chain_id','block_gas_limit','provider_gas_limit','operator_gas_limit',
              'max_fee_per_gas_wei','fee_cap_wei')
    need(all(uint(review[k]) and review[k]>0 for k in values), 'Invalid limits')
    need(hexword(review['relay_code_hash']) and all(hexword(review[k],20) for k in ('sender','relay'))
         and review['sender'] != review['relay'], 'Invalid relay identity')
    bounds = {k:review[k] for k in ('max_rows','max_legs')}
    plan = grouped.grouped(**dims,progress=progress,**bounds)
    need(plan['next_group'] is not None, 'Governance or other separate step required')
    source = progress['source']
    need(all(review[k]==source[k] for k in ('block_hash','chain_id'))
         and plan['snapshot_sha256']==review['snapshot_sha256'], 'Different snapshot')
    # A shorter prefix never changes the reviewed attempt, slot or phase.
    # Rebuild through the original planner instead of slicing raw calldata.
    quotes = review['quotes']
    need(type(quotes) is list and len(quotes)<=7, 'Too many quotes')
    context = {k:v for k,v in review.items() if k!='quotes'}
    cap = min(MAX_GAS, *(review[k] for k in values[1:4]))
    reductions = []
    for step in range(7):
        g = plan['next_group']
        pages = g['method']=='pages'
        count = g['stop']-g['cursor'] if pages else len(g['indices'])
        data = calldata(g)
        raw = json.dumps([context,bounds,data],sort_keys=True,separators=(',',':')).encode('ascii')
        fingerprint = hashlib.sha256(raw).hexdigest()
        result = dict(ready_for_submission=False,production_approved=False,stage=plan['stage'],
                      request_sha256=fingerprint,gas_limit=cap,reductions=reductions,
                      max_rows=bounds['max_rows'],max_legs=bounds['max_legs'],next_group=g)
        if len(quotes)==step:
            return dict(result,status='needs_estimate')
        q = quotes[step]
        exact(q,'request_sha256 inclusive_gas simulation_ok')
        est = q['inclusive_gas']
        need(q['request_sha256']==fingerprint and q['simulation_ok'] is True
             and uint(est) and est>=21000, 'Missing, stale or unsuccessful estimate')
        padded = (5*est+3)//4
        if padded > cap and count>1:
            reductions.append(dict(count=count,estimate=est,padded=padded))
            bounds['max_rows' if pages else 'max_legs'] = count//2
            plan = grouped.grouped(**dims,progress=progress,**bounds)
            continue
        need(step+1==len(quotes), 'Unexpected extra evidence')
        fee = padded * review['max_fee_per_gas_wei']
        status = ('single_item_over_limit' if padded>cap else
                  'fee_limit_exceeded' if fee>review['fee_cap_wei'] else 'fits_reviewed_limits')
        if status!='fits_reviewed_limits':
            result['next_group'] = None
        return dict(result,status=status,padded_gas=padded,maximum_fee_wei=str(fee))
    raise ValueError('Group size did not converge')


def main():
    parser = argparse.ArgumentParser(description='Offline V12 relay budget review',allow_abbrev=False)
    for name in ('progress','review'):
        parser.add_argument('--'+name,required=True,type=Path)
    args = parser.parse_args()
    try:
        grouped.verify_inputs()
        result = size(load_progress(args.progress),load_progress(args.review))
    except (ValueError,TypeError,OSError,KeyError,AttributeError,RecursionError,OverflowError):
        print('Unresolved relay budget. Verify the snapshot, limits and exact quote sequence.',file=sys.stderr)
        return 1
    print(json.dumps(result,sort_keys=True,indent=2))
    return 0 if result['status']=='fits_reviewed_limits' else 2


if __name__ == '__main__':
    sys.exit(main())
