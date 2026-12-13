"""Validate V12 count/ABI arithmetic against pinned sources and private fixture dimensions."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
import plan as p


CAST = '610eab893dfb497ad358f7c99b81f4fb0001a5ee8f4f02c0a0ea0a7ec35c90a8'
THREE = '977120911c39244aedd507dfb46706e57af7df0fce68953e15508faf6356d94a'
ACCOUNTS = '54c191dc558962327ac8eedb418a4a948b822782ac4c4acfbbd0072f5ff827a8'
CONTEXT = '5ebcb098407e6a13f7738a843aa8badf21cf3952011ccb40e30fa5905debe6b0'


def fixture(args, compiled):
    accounts = p.pinned(args.accounts,ACCOUNTS)
    roles = p.pinned(args.context,CONTEXT)['contracts']
    def slot(role,name,label):
        layout = compiled['src/'+name+'.sol'][name]['storageLayout']['storage']
        field, = [v for v in layout if v['label']==label]
        p.need(field['offset']==0,'Packed field')
        key = '0x'+format(int(field['slot']),'064x')
        return int(accounts[roles[role]]['storage'][key],16)
    n = slot('nft','ZZZNFT','mintedCount')
    b = slot('vault','ZZZVault','buckets')
    l = slot('vault_canonical','ZZZVaultCanonical','aliases')
    r = slot('royalty_rewards','ZZZRoyaltyRewards','assets')
    u = slot('nft','ZZZNFT','metadataBase')
    u = (u if u&1 else u&255)//2
    p.need(n==slot('vault','ZZZVault','sequence') and slot('rewards','ZZZRewards','assets')==2 and
           slot('royalty_rewards','ZZZRoyaltyRewards','activationCount')==999 and
           (n,b,l,r,u)==(1000,1,1,65,40),'Population mismatch')
    return n,b,l,r,u


def encode_controls(cast):
    with cast.open('rb') as binary:
        raw = binary.read(48<<20)
        p.need(not binary.read(1) and hashlib.sha256(raw).hexdigest()==CAST,'Wrong Cast')
    def length(*words):
        res=subprocess.run([str(cast),*words],env={k:os.environ[k] for k in ('SystemRoot','WINDIR')
            if k in os.environ},stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,
            stdin=subprocess.DEVNULL,timeout=10,check=True)
        blob=res.stdout.strip()
        p.need(len(blob)<20000 and re.fullmatch(b'0x(?:[a-fA-F0-9]{2})+',blob),'Bad ABI result')
        return (len(blob)-2)//2
    def size(runs):
        return length('calldata','importRows(uint8,bytes[])','3',
                      '['+','.join('0x'+'ff'*n for n in runs)+']')
    widths = {}
    for n in (1,31,32,33,40,64,65):
        width=length('abi-encode','h((uint256,bytes32,string))','(3,0x'+'11'*32+','+'a'*n+')')
        p.need(width==p.dimensions(0,0,0,1,n)[0].payload,'Dynamic header length')
        widths[n]=width
    worst=size([992]*8)
    p.need(worst==p.plan(1000,1,1,65,40)['domains']['lp_rewards']['single_import_upper_bytes'] and
           size([160,192,128,96])==100+4*64+160+192+128+96 and
           length('calldata','exportRows(uint8,uint256)','3','8')==68 and
           length('calldata','fund(uint8,uint256)','1','1')==68 and
           length('calldata','settle(uint8)','4')==36 and length('calldata','commit()')==4,
           'Coordinator calldata sizes')
    return dict(cast_sha256=CAST,nft_header_bytes=widths,full_node_import_bytes=worst,
                mixed_row_import_checked=True,static_calls_checked=4)


def historic():
    folder = p.ROOT/'rehearsal/fixed-artwork-v12'
    review = p.pinned(folder/'RESULT.json',THREE)
    src = (folder/'FixedArtworkHandoff.t.sol').read_bytes()
    p.need(hashlib.sha256(src).hexdigest()==review['test_sha256'] and
           src.count(b'ipfs://TEST-ONLY-FULL-HANDOFF/')==1 and
           len(review['methods'])==2 and all(r['status']=='Success' for r in review['methods'].values()),
           'Fixture provenance')
    for row in review['calculated_only']['examples']:
        result=p.plan(row['minted'],1,1,row['royalty_currencies'],len(b'ipfs://TEST-ONLY-FULL-HANDOFF/'))
        p.need(result['total_rows']==row['rows'] and result['funding_legs']==row['funding_legs'] and
               [r['rows'] for r in result['domains'].values()]==row['row_counts'] and
               result['export_calls']==result['import_calls']==row['batches_each_direction'] and
               result['commit']['calls']==row['minimum_direct_calls_commit'] and
               result['funded_abort']['calls']==row['minimum_direct_calls_fully_funded_abort'],
               'Different historical planning scope')
    return dict(result_sha256=THREE,matched_existing_examples=len(review['calculated_only']['examples']),
                original_receipt_scope='Three NFTs, successful commit and funded abort in Forge. No complete fee or per-transaction gas series.',
                original_internal_step_peaks=[row['local_peak_measured_step_gas'] for row in review['methods'].values()])


def exercise(args):
    compiled=p.verify_build()
    dims=fixture(args,compiled)
    examples={'guarded_dimensions':p.plan(*dims),
              'all_single_rows':p.plan(*dims,(1,)*6,(1,)*6),
              'smaller_imports':p.plan(*dims,import_page=(8,8,8,1,4,8)),
              'four_buckets_17_aliases':p.plan(1000,4,17,65,40),
              'partial_sale':p.plan(20,1,1,17,40),
              'empty':p.plan(0,0,0,1,40)}
    for r in (1,17):
        examples[f'currencies_{r}']=p.plan(1000,1,1,r,40)
    for result in examples.values():
        n=result['minted']
        b=result['buckets']
        r=result['royalty_currencies']
        p.need(result['total_rows']==12+5*n+n*r+3*b+r+result['aliases']+(2023 if n else 0)
               and result['funded_abort']['calls']-result['commit']['calls']==7+r,
               'Total or terminal discrepancy')
    # At every possible partial funding or return boundary, no replay of a paid leg.
    progress=0
    for f in range(72):
        pending=p.plan(*dims,after_import_funded=f)['remaining']
        p.need(pending['commit_calls']==72-f and pending['abort_calls']==f+2,'Fund progress')
        progress+=1
        for t in range(f+1):
            partial=p.plan(*dims,after_import_funded=f,abort_returned=t)['remaining']
            p.need(partial['commit_calls'] is None and partial['abort_calls']==f-t+1 and
                   partial['abort_bytes']==4+(f-t)*68,'Abort progress')
            progress+=1
    # Page size affects ABI array framing only. Total coverage stays fixed.
    for i in range(1,9):
        for j in range(1,9):
            result=p.plan(*dims,(i,)*6,(j,)*6)
            need_rows=result['total_rows']
            expected_export=sum(len(range(0,row['rows'],i)) for row in result['domains'].values())
            expected_import=sum(len(range(0,row['rows'],j)) for row in result['domains'].values())
            p.need(result['record_bytes']==examples['guarded_dimensions']['record_bytes'] and
                   need_rows==72104 and result['commit']['calls']==expected_export+expected_import+80,
                   'Coverage changed under smaller batch')
    invalid=[{'minted':True},{'minted':1001},{'buckets':5},{'aliases':0},{'buckets':0},
             {'aliases':p.U256},{'royalty_currencies':66},{'royalty_currencies':0},{'base_bytes':0},
             {'export_page':(9,)*6},{'import_page':(0,)*6},{'import_page':(1,)*5},
             {'after_import_funded':72},{'after_import_funded':0,'abort_returned':1},{'abort_returned':0}]
    for override in invalid:
        values=dict(zip(('minted','buckets','aliases','royalty_currencies','base_bytes'),dims,strict=True))
        try: p.plan(**{**values,**override})
        except ValueError: pass
        else: raise ValueError('Accepted malformed workload')
    return dict(schema=1, fixed_artwork_input_sha256=p.INPUT, fixed_artwork_output_sha256=p.OUTPUT,
        accounts_sha256=ACCOUNTS, context_sha256=CONTEXT,
        code_sha256={f:hashlib.sha256(Path(__file__).with_name(f).read_bytes()).hexdigest()
                     for f in ('plan.py','verify.py')},
        public_transactions=0, deployment=False, sealing=False, production_approved=False,
        boundaries_checked=progress, page_combinations=64, malformed_inputs_refused=len(invalid),
        historical=historic(), independent_abi_checks=encode_controls(args.cast.resolve()),
        planning_only='The guarded lab dimensions come from unfrozen state. Operator must park, finalize royalty opening and prove each real call and backing before any handoff. No gas, fees or activation approval inferred.',
        examples=examples)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('accounts','context','cast','output'):
        parser.add_argument('--'+name,type=Path,required=True)
    opt=parser.parse_args()
    res=exercise(opt)
    with opt.output.open('xb') as f:
        f.write((json.dumps(res,sort_keys=True,indent=2)+'\n').encode())
    print('Guarded dimensions reviewed',res['examples']['guarded_dimensions']['commit'])
