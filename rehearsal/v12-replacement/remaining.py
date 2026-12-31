"""Offline V12 direct-call sizing from reviewed, same-block coordinator reads."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1])]
import plan
from plan import need
from zzz_ops.abi import keccak256

ZERO = '0x'+'0'*64
COMMON = {'chain_id','block_hash','controller','peer','handoff_id','phase',
          'record_count','asset_count','cursor','roots','state_root'}
SOURCE = COMMON | {'settlement_cursor','funded','returned'}
TARGET = COMMON | {'import_complete','incoming_funded'}


def verify_release():
    plan.verify_build()
    release = json.loads((plan.ROOT/'release/popl.json').read_bytes())
    original = plan.pinned(plan.BUILD/'compiler-input.json.gz',plan.INPUT)['sources']
    for name in ('ZZZCanonicalHandoff','ZZZNFTCanonical','ZZZVaultCanonical','ZZZMembership',
                 'ZZZRewardsCanonical','ZZZRoyaltyRewards','ZZZFeesCanonical'):
        key = 'src/'+name+'.sol'
        path = plan.ROOT/release['sources'].get(key,key)
        need(path.read_bytes() == original[key]['content'].encode(), 'Review changed canonical sources')


def unique(pairs):
    need(len(dict(pairs)) == len(pairs), 'Duplicate JSON key')
    return dict(pairs)


def load_progress(path):
    need(path.is_file() and not path.is_symlink(), 'Use a regular snapshot file')
    with path.open('rb') as f:
        raw = f.read(65537)
    need(len(raw) <= 65536, 'Snapshot exceeds 64 KiB')
    return json.loads(raw.decode('utf-8'),object_pairs_hook=unique)


def uint(n, maximum=plan.U256):
    return type(n) is int and 0 <= n <= maximum


def hexword(value, size=32, *, nonzero=True):
    return (type(value) is str and re.fullmatch('0x[0-9a-f]{'+str(size*2)+'}',value)
            and (not nonzero or int(value,16) != 0))


def legs(pairs, assets):
    need(type(pairs) is list and len(pairs)<=sum(assets), 'Invalid leg list')
    seen = set()
    for pair in pairs:
        need(type(pair) is list and len(pair)==2 and uint(pair[0],5)
             and uint(pair[1]) and pair[1]<assets[pair[0]] and tuple(pair) not in seen,
             'Invalid or duplicate backing leg')
        seen.add(tuple(pair))
    return seen


def check_peer(peer, fields, records, assets):
    need(type(peer) is dict and set(peer)==fields, 'Incomplete coordinator fields')
    need(uint(peer['chain_id']) and peer['chain_id'] and uint(peer['phase'],8)
         and all(hexword(peer[k]) for k in ('block_hash','handoff_id'))
         and all(hexword(peer[k],20) for k in ('controller','peer'))
         and peer['controller'] != peer['peer'], 'Invalid identity')
    for key, counts in (('record_count',records),('asset_count',assets)):
        need(peer[key]==counts and all(uint(n) for n in peer[key]), 'Wrong frozen dimensions')
    cursor, roots = peer['cursor'], peer['roots']
    need(type(cursor) is list and type(roots) is list and len(cursor)==len(roots)==6,
         'Expected six cursors and six roots')
    for i, count in enumerate(records):
        need(uint(cursor[i],count) and hexword(roots[i],nonzero=False)
             and (cursor[i]==0)==(roots[i]==ZERO), 'Impossible cursor or root')


def committed_root(source):
    # abi.encode(bytes32,uint256[6],uint256[6],bytes32[6]) contains only fixed-width fields.
    raw = bytes.fromhex(source['handoff_id'][2:])
    raw += b''.join(v.to_bytes(32,'big') for v in source['record_count']+source['asset_count'])
    raw += b''.join(bytes.fromhex(r[2:]) for r in source['roots'])
    return '0x'+keccak256(raw).hex()


def check_progress(snapshot, records, assets):
    need(type(snapshot) is dict and set(snapshot)=={'source','destination'}, 'Expected one peer pair')
    src, dst = snapshot['source'], snapshot['destination']
    check_peer(src,SOURCE,records,assets)
    check_peer(dst,TARGET,records,assets)
    need(all(src[key]==dst[key] for key in ('chain_id','block_hash','handoff_id'))
         and src['controller']==dst['peer'] and dst['controller']==src['peer'], 'Different peers or snapshot')
    sc, done = src['settlement_cursor'], dst['import_complete']
    need(uint(sc,6) and type(done) is bool, 'Invalid settlement/import flags')
    exported, imported = src['cursor'], dst['cursor']
    aborting = src['phase']==6
    need(src['phase']==(6 if aborting else 8 if sc<6 else 1)
         and dst['phase']==(7 if aborting else 2 if done else 4), 'Not an in-progress phase pair')
    need(sc==6 or not any(exported), 'Export before settlement')
    need(exported==records or not any(imported), 'Import before complete export')
    need(not done or imported==records, 'Premature completeImport')
    for i in range(6):
        if imported[i]==records[i]:
            need(dst['roots'][i]==src['roots'][i], 'Completed slot root mismatch')
    root = committed_root(src) if exported==records else ZERO
    need(src['state_root']==root and dst['state_root']==(root if done else ZERO), 'Wrong snapshot root')
    funded = legs(src['funded'], assets)
    returned = legs(src['returned'], assets)
    received = legs(dst['incoming_funded'], assets)
    need((done or not funded) and (aborting or not returned)
         and returned<=funded and received==funded-returned, 'Unmatched funding or return flags')
    return sc, exported, imported, done, len(funded), len(returned), aborting


def prefix_bytes(done,n,b,l,r,u):
    """Payload already imported. Avoid allocating per-alias or per-URI byte arrays."""
    def runs(count,*segments):
        total = 0
        for size,width in segments:
            take = min(count,size)
            total += take*width
            count -= take
        need(count==0,'Unmapped cursor')
        return total

    # Royalties interleave one 128-byte NFT row with its r 96-byte currency rows.
    tail = max(0, done[4]-1-r)
    royalties = runs(done[4]-tail,(1,160),(r,192)) + tail*96 + 32*((tail+r)//(1+r))
    return (runs(done[0],(1,160+32*((u+31)//32)),(n,128)),
            runs(done[1],(1,192),(b,384),(l,64),(n,128),(2,96)),
            done[2]*64,
            runs(done[3],(1,256),(2,320),(n,256),(2023 if n else 0,992)),
            royalties,
            runs(done[5],(1,64),(2,160),(2*b,128)))

def remaining(minted,buckets,aliases,royalty_currencies,base_bytes,*,progress=None,
              export_page=plan.FULL,import_page=plan.FULL,fee_wei=None,seconds_per_call=None,retry_calls=0):
    dims = minted,buckets,aliases,royalty_currencies,base_bytes
    base = plan.plan(*dims,export_page=export_page,import_page=import_page)
    spec = plan.dimensions(*dims)
    records, assets = [s.rows for s in spec], [s.legs for s in spec]
    need(all(uint(x) for x in records) and uint(retry_calls)
         and all(x is None or uint(x) and x>0 for x in (fee_wei,seconds_per_call)), 'Invalid bounds')
    fresh = progress is None
    if fresh:
        settled, exported, imported, complete, funded, returned, aborting = 0,[0]*6,[0]*6,False,0,0,False
    else:
        settled, exported, imported, complete, funded, returned, aborting = check_progress(progress,records,assets)

    def cost(count, size):
        return dict(calls=count, calldata_bytes=size,
                    scenario_wei=None if fee_wei is None else str(count*fee_wei),
                    scenario_seconds=None if seconds_per_call is None else count*seconds_per_call)

    result = dict(production_approved=False, ready_for_submission=False, from_freeze=fresh,
                  dimensions=dict(zip(('minted','buckets','aliases','royalty_currencies','base_bytes'),dims)),
                  export_page=export_page,import_page=import_page,fee_wei=fee_wei,
                  seconds_per_call=seconds_per_call,retry_calls=retry_calls,
                  scope='Direct coordinator calls only. Supplied scenario inputs, no live fees, '
                        'receipt verification, balance proof, page gas approval or authority.')
    if not fresh:
        result['snapshot_sha256'] = hashlib.sha256(json.dumps(progress,sort_keys=True,separators=(',',':')).encode()).hexdigest()
    pending = funded-returned
    if aborting:
        paths = dict(abort_in_progress=cost(pending+1,68*pending+4))
    else:
        slots = {}
        # A new page starts at the confirmed cursor, including mid-page interruptions.
        used = prefix_bytes(imported,*dims)
        for i,key in enumerate(plan.SLOTS):
            e, m = records[i]-exported[i], records[i]-imported[i]
            out, inc = (e+export_page[i]-1)//export_page[i], (m+import_page[i]-1)//import_page[i]
            slots[key] = dict(export_rows=e,import_rows=m,export_calls=out,import_calls=inc,
                              import_bytes=100*inc+64*m+spec[i].payload-used[i])
        result['slots'] = slots
        unfunded = sum(assets)-funded
        settle = 6-settled
        milestones = int(fresh)+int(not complete)  # freeze and completeImport, never Access sealing
        calls = milestones+settle+unfunded+sum(x['export_calls']+x['import_calls'] for x in slots.values())
        size = 4*milestones+36*settle+68*unfunded+sum(68*x['export_calls']+x['import_bytes'] for x in slots.values())
        result['through_funding'] = dict(freeze=int(fresh),settle=settle,
                                         complete_import=int(not complete),fund=unfunded)
        paths = dict(commit=cost(calls+1,size+4),
                     fully_fund_then_abort=cost(calls+2+sum(assets),size+8+68*sum(assets)))
        if not fresh:
            paths['abort_now'] = cost(2+funded,8+68*funded)
        else:
            for label,old in [('commit','commit'),('fully_fund_then_abort','funded_abort')]:
                need(all(paths[label][k]==v for k,v in base[old].items()), 'Full plan mismatch')
    result['paths'] = paths
    # Paths are mutually exclusive. Include separate operator-defined allowance
    # for failed attempts, e.g. a reverted commit before a complete return.
    reserve = max(x['calls'] for x in paths.values()) + retry_calls
    result['scenario_reserve'] = dict(calls=reserve,wei=None if fee_wei is None else str(reserve*fee_wei),
                                      seconds=None if seconds_per_call is None else reserve*seconds_per_call)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    for name in ('minted','buckets','aliases','royalty-currencies','base-bytes'):
        parser.add_argument('--'+name, type=plan.decimal, required=True)
    for name in ('export-page','import-page'):
        parser.add_argument('--'+name,type=plan.pages,default=plan.FULL)
    parser.add_argument('--progress',type=Path,help='Reviewed private same-block JSON snapshot')
    parser.add_argument('--fee-wei',type=plan.decimal,help='Scenario cost per complete outer call in wei')
    parser.add_argument('--seconds-per-call',type=plan.decimal)
    parser.add_argument('--retry-calls',type=plan.decimal,default=0)
    opts = parser.parse_args()
    try:
        verify_release()
        if opts.progress is not None:
            opts.progress = load_progress(opts.progress)
            need(type(opts.progress) is dict, 'Invalid progress file')
        result = remaining(**vars(opts))
    except (ValueError,TypeError,OSError,KeyError,RecursionError) as exc:
        parser.error('Review V12 pins, dimensions, progress and settings. '+(str(exc) if type(exc) is ValueError else 'Invalid input.'))
    print(json.dumps(result,indent=2))


if __name__ == '__main__':
    main()
