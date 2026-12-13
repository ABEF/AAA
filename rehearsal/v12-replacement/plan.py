"""Count V12 direct coordinator calls and calldata offline. No RPC, pricing or authority."""
from __future__ import annotations

import argparse
from dataclasses import dataclass
import gzip
import hashlib
import json
from pathlib import Path
import re


ROOT = Path(__file__).resolve().parents[2]
BUILD = ROOT/'evidence/fixed-artwork-20261212/build'
INPUT = 'eaadc47a303c2bdacf4da4515ec60163ed69e55ca520431e7b026391eeb78cf4'
OUTPUT = 'c720e17e9e41619252d04bd187bea06c6c1c35c763bf18af330aad2725ce7fd9'
SLOTS = ('nft','vault','membership','lp_rewards','royalties','fee_reserves')
FULL = (8,)*6
U256 = (1<<256)-1


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def pinned(path, expected, limit=32<<20):
    with path.open('rb') as f:
        blob = f.read(limit+1)
    need(len(blob)<=limit and hashlib.sha256(blob).hexdigest()==expected,'Unexpected evidence')
    if path.suffix=='.gz':
        blob = gzip.decompress(blob)
        need(len(blob)<=limit,'Compiler output too large')
    return json.loads(blob)


def verify_build():
    """Require the original, exact V12 codec and external signatures before planning."""
    files = pinned(BUILD/'compiler-input.json.gz',INPUT)['sources']
    compiled = pinned(BUILD/'compiler-output.json.gz',OUTPUT)['contracts']
    def source(name):
        return ''.join(files['src/'+name+'.sol']['content'].split())
    handoff = source('ZZZCanonicalHandoff')
    need('ZZZ_CANONICAL_SAME_CHAIN_EXACT_LP_SEADROP_FIXED_ART_V12' in handoff and
         'constantMAX_ROWS=8;' in handoff and 'constantSLOTS=6;' in handoff,'Wrong schema or bounds')
    fixed = {'freeze':(), 'settle':('uint8',), 'exportRows':('uint8','uint256'),
             'importRows':('uint8','bytes[]'), 'completeImport':(), 'fund':('uint8','uint256'),
             'commit':(), 'abort':(), 'returnFunds':('uint8','uint256'), 'finishAbort':()}
    abi = compiled['src/ZZZCanonicalHandoff.sol']['ZZZCanonicalHandoff']['abi']
    for name,args in fixed.items():
        rows = [r for r in abi if r.get('type')=='function' and r.get('name')==name]
        need(len(rows)==1 and tuple(x['type'] for x in rows[0]['inputs'])==args,'Coordinator ABI drift')
    for domain, widths in [('ZZZNFTCanonical',[128]),('ZZZVaultCanonical',[192,384,64,128,96]),
                           ('ZZZRewardsCanonical',[256,320,256,992]),('ZZZRoyaltyRewards',[160,192,128,96]),
                           ('ZZZFeesCanonical',[64,160,128])]:
        need([int(v) for v in re.findall(r'record.length!=(\d+)',source(domain))]==widths,
             'Record widths differ')
    need('nftTotal==0?0:2023' in source('ZZZRewardsCanonical') and
         '1+canonicalAssetTotal+canonicalNFTs*(1+canonicalAssetTotal)' in source('ZZZRoyaltyRewards') and
         'returnabi.encode(id,eligible[id]);' in source('ZZZMembership'),'Changed ledger codec')
    return compiled


@dataclass(frozen=True)
class Domain:
    rows: int
    payload: int
    max_row: int
    legs: int

    def sizes(self, export_page, import_page):
        outgoing = (self.rows+export_page-1)//export_page
        incoming = (self.rows+import_page-1)//import_page
        # importRows(uint8,bytes[]): selector + both arguments + array length,
        # then one offset and length per record. All record bodies are word-aligned.
        return dict(rows=self.rows, record_bytes=self.payload, legs=self.legs,
                    export_calls=outgoing, import_calls=incoming,
                    export_call_bytes=68*outgoing,
                    import_call_bytes=100*incoming+64*self.rows+self.payload,
                    single_import_upper_bytes=100+min(self.rows,import_page)*(64+self.max_row))


def dimensions(n,b,l,r,u):
    need(all(type(v) is int for v in (n,b,l,r,u)),'Dimensions must be exact integers')
    need(0<=n<=1000 and 0<=b<=4 and 1<=r<=65 and 1<=u<=U256-191,'Unsupported dimensions')
    # A reservation registers a bucket and one alias. Reusing an existing bucket
    # for another same-pair pool grows the alias list independently.
    need(b<=l<=U256-3-b-n and (b>0 or l==0),'Inconsistent bucket or alias count')
    a = 2  # This planner is for the reviewed ETH + fixed ZZZ release only.
    k = 2023 if n else 0
    header = 160+32*((u+31)//32)  # dynamic struct head, fields, string length and bytes
    return (Domain(1+n,header+128*n,header,0),
            Domain(1+b+l+n+a,192+384*b+64*l+128*n+96*a,384 if b else 192,a),
            Domain(1+n,64*(1+n),64,0),
            Domain(1+a+n+k,256+320*a+256*n+992*k,992 if k else 320,a),
            Domain(1+r+n*(1+r),160+192*r+128*n+96*n*r,192,r),
            Domain(1+a+b*a,64+160*a+128*b*a,160,a))


def plan(minted,buckets,aliases,royalty_currencies,base_bytes,export_page=FULL,import_page=FULL,
         after_import_funded=None,abort_returned=None):
    spec = dimensions(minted,buckets,aliases,royalty_currencies,base_bytes)
    for pages in (export_page,import_page):
        need(type(pages) is tuple and len(pages)==6 and
             all(type(x) is int and 1<=x<=8 for x in pages),'Six pages in 1..8 required')
    details = {name:d.sizes(e,i) for name,d,e,i in zip(SLOTS,spec,export_page,import_page,strict=True)}
    def total(key):
        return sum(d[key] for d in details.values())
    legs = total('legs')
    # freeze + settle(0..5) + completeImport. Peer callbacks are internal.
    prefix = 8+total('export_calls')+total('import_calls')
    prefix_bytes = 4+6*36+4+total('export_call_bytes')+total('import_call_bytes')
    result = dict(scope='Frozen V12 schema, direct calls from freeze, ETH + fixed ZZZ. No wrapper, preparation, parking, signing, intrinsic gas, posting, fee or timing estimate.',
                  minted=minted, buckets=buckets, aliases=aliases, base_bytes=base_bytes,
                  royalty_currencies=royalty_currencies, export_page=export_page, import_page=import_page,
                  domains=details, total_rows=total('rows'), record_bytes=total('record_bytes'),
                  export_calls=total('export_calls'), import_calls=total('import_calls'), funding_legs=legs,
                  commit=dict(calls=prefix+legs+1,calldata_bytes=prefix_bytes+68*legs+4),
                  funded_abort=dict(calls=prefix+2*legs+2,calldata_bytes=prefix_bytes+136*legs+8),
                  production_approved=False)
    if after_import_funded is not None:
        f=after_import_funded
        need(type(f) is int and 0<=f<=legs,'Invalid funded count')
        # A recorded return count, including zero, means abort has already succeeded.
        if abort_returned is None:
            result['remaining'] = dict(stage='import_complete', commit_calls=legs-f+1, abort_calls=f+2,
                                       commit_bytes=68*(legs-f)+4, abort_bytes=f*68+8)
        else:
            t=abort_returned
            need(type(t) is int and 0<=t<=f,'Impossible return count')
            result['remaining'] = dict(stage='aborting',commit_calls=None,abort_calls=f-t+1,
                                       commit_bytes=None,abort_bytes=68*(f-t)+4)
    else:
        need(abort_returned is None,'Require the actual funded count')
    return result


def decimal(s):
    if not re.fullmatch(r'0|[1-9][0-9]{0,77}',s):
        raise argparse.ArgumentTypeError('Expected unsigned decimal')
    return int(s)


def pages(s):
    if not re.fullmatch('[1-8](,[1-8]){5}',s):
        raise argparse.ArgumentTypeError('Expected six comma-separated row limits 1..8')
    return tuple(map(int,s.split(',')))


if __name__=='__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    for key in ('minted','buckets','aliases','royalty-currencies','base-bytes'):
        cli.add_argument('--'+key,type=decimal,required=True)
    for key in ('export-page','import-page'):
        cli.add_argument('--'+key,type=pages,default=FULL)
    cli.add_argument('--after-import-funded',type=decimal)
    cli.add_argument('--abort-returned',type=decimal)
    options = cli.parse_args()
    try:
        verify_build()
        print(json.dumps(plan(**vars(options)),indent=2))
    except (ValueError,OSError,KeyError,TypeError):
        raise SystemExit('Refused. Check the reviewed V12 source, dimensions, phase and page sizes.') from None
