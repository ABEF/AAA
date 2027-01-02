"""RC1 receipt-pair controls. Replay synthetic receipts at adjacent real L2 headers.

No contract addresses, inventories or test data leave this process or its
offline review subprocess. There was no PoPL payment at either public block.
"""
from argparse import ArgumentParser
from copy import deepcopy
from collections import Counter
import hashlib
import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
from types import SimpleNamespace


HERE = Path(__file__).resolve().parent
PAIR = HERE/'rc_principal_pair.py'
REVIEW = HERE/'rc_review_pair.py'
TRACES = HERE/'rc_safe_settlement_checks.py'
HEADERS = '838a753e09aac6b8786c1bd86d39743e477514509feeccc2db4d72b79d74c404'


def need(value):
    if not value:
        raise AssertionError('Receipt pair fixture')


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def word(n):
    return f'{n:064x}'


def number(n):
    return int(n,16) if isinstance(n,str) and n.startswith('0x') else int(n)


def inputs(args):
    # Load the retained evidence builder in a separate interpreter to avoid
    # importing unpinned project modules into the rollup reader's process.
    old = runpy.run_path(str(TRACES))
    load = old['load']
    samples = load(args.samples/'result.json', old['SAMPLE'])
    rows = load(args.inventory/'private-rows.json', old['ROWS'])
    roles = load(args.roles, samples['roles'])[0]
    group,kind = args.case.rsplit('-',1)
    variant = 'SafeL2' if group.startswith('l2-') else 'Safe'
    probe = samples['cases'][variant][group]['probes'][kind]
    raw = load(args.samples/('private-'+args.case+'.json'),probe['private_comparison_sha256'])
    a,b,c = old['observed'](rows,roles['access'],raw,probe,variant)
    genesis = args.samples/'private-genesis.json'
    need(sha(genesis)==samples['synthetic_state_sha256'])
    code = json.loads(genesis.read_bytes())['alloc'][a['governance']]['code']
    need(sha(args.headers)==HEADERS)
    x,y = json.loads(args.headers.read_bytes())
    need(x['headers']==y['headers'] and x['source']!=y['source'])
    parent,last = x['headers']
    need(last['number']==parent['number']+1 and last['timestamp']==parent['timestamp']
         and last['prev']==parent['hash'])
    for item,h in [(a,parent),(b,last)]:
        item['block']={k:h[k] for k in ('number','hash','timestamp')}
    c['parent_hash']=parent['hash']
    for row in [c['transaction'],c['receipt'],*c['receipt']['logs'],*c['block_logs']]:
        row.update(blockHash=last['hash'],blockNumber=hex(last['number']))
    data = [a,b,c,roles,code,old['M']['review'](a,b,c)]
    with args.fixture.open('xb') as f:
        f.write(json.dumps(data).encode())


def simulate(r, data, fault=''):
    left,right,c,roles,code,_ = data
    a,b=left['block'],right['block']
    zzz=left['zzz']
    gov=left['governance']
    tx=c['transaction']['hash']
    now=float(b['timestamp']+2)
    mono=1.
    counters=Counter()
    height=b['number']
    start=height-20
    genesis='0x'+word(start)
    books={x['block']['hash']:x for x in (left,right)}
    def rpc(method,args):
        nonlocal now,mono
        counters[method]+=1
        if method=='eth_chainId':
            return 999 if fault=='wrong_chain' else 4663
        if method=='eth_blockNumber':
            return hex(height+(0 if fault=='low_depth' else 14+counters[method]))
        if method=='eth_getTransactionReceipt':
            need(args==[tx])
            rec=deepcopy(c['receipt'])
            if fault=='wrong_slot': rec['transactionIndex']='0x1'
            if fault=='failed_receipt': rec['status']='0x0'
            if fault=='changed_logs' and counters[method]>1: rec['logs'].pop()
            if fault=='missing_receipt': return None
            return rec
        if method=='eth_getBlockByNumber':
            need(args[1] is False)
            n=int(args[0],16)
            if n==height:
                parent=a['hash'] if fault!='parent_disagrees' else genesis
                ids=['0x'+word(1),'0x'+word(2),tx]
                if fault=='duplicated_hash': ids[0]=tx
                return dict(number=hex(n),timestamp=hex(b['timestamp']),hash=b['hash'],
                            parentHash=parent,transactions=ids)
            if n==height-1:
                tag=genesis if fault=='reorg' and counters['eth_call']>=1 else a['hash']
                extra=1 if fault=='time_regression' else 0
                return dict(number=hex(n),timestamp=hex(a['timestamp']+extra),hash=tag)
            need(n==start or n>height or fault=='low_depth' and n==height-11)
            return dict(number=hex(n),timestamp=hex(b['timestamp']+1),hash='0x'+word(n))
        tag=args[-1]
        need(tag==dict(blockHash=tag['blockHash'],requireCanonical=True))
        book=books[tag['blockHash']]
        if method=='eth_getCode':
            need(args[0]==gov)
            return '0x' if fault=='eoa' else code
        if method=='eth_getBalance':
            need(args[0]==book['migration'])
            return hex(int(book['terminal']['remaining_eth']))
        need(method=='eth_call' and args[0]['gas']==hex(24000000))
        payload=bytes.fromhex(args[0]['data'][2:])
        packed=payload[-192:]
        names=['nft','vault','principal_exit']
        need(payload[:-192]==program and all(int.from_bytes(packed[32*i:32*i+32],'big')==
             number(targets[name]) for i,name in enumerate(names)))
        first,count,h=[int.from_bytes(packed[i:i+32],'big') for i in (96,128,160)]
        need(h==book['block']['number'] and 1<=first<=1000 and 1<=count<=32)
        result=magic+word(4663)+r.keccak256(packed).hex()+word(count)
        for ordinal,nft,owner,bucket,shares,e,z,status in book['positions'][first-1:first-1+count]:
            amt=book['terminal']['settlement_buckets'][bucket]['bucket']
            raw=[nft,ordinal,owner,shares,amt,5,e,z,1,int(status=='paid'),
                 e if status=='unpaid' else 0,z if status=='unpaid' else 0]
            if fault=='claim_changed' and ordinal==1: raw[-1]=int(raw[-1])+1
            result+=''.join(word(number(v)) for v in raw)
        if fault=='wall_expired': now+=121
        if fault=='clock_rollback': mono+=121;now-=1
        if fault=='missing_word': result=result[:-64]
        return '0x'+result

    def getter(target,method,*args,block,words):
        counters[method]+=1
        term=books[block['blockHash']]['terminal']
        if method=='bucketSettlement(uint256)':
            row=next(q for q in term['settlement_buckets'] if int(q['bucket'])==args[0])
            return [word(int(row[k])) for k in ('total_shares','eth_amount','zzz_amount',
                                                'allocated_shares','allocated_eth','allocated_zzz','closed')]
        need(words==1)
        if method=='module(bytes32)':
            value=next(roles[k] for k,label in [('oracle','ZZZOracle'),('fees','ZZZFeeController')]
                       if args[0]=='0x'+r.keccak256(label.encode()).hex())
        elif method=='settlementBucketAt(uint256)':value=term['settlement_buckets'][args[0]]['bucket']
        elif method=='balanceOf(address)':
            need(target==zzz and args==(left['migration'],))
            value=int(term['remaining_zzz'])-int(fault=='short_backing')
        else:
            value={'access()':roles['access'],'validation()':roles['custody_validation'],
                   'migration()':left['migration'],'activationAssets()':roles['activation_assets'],
                   'registry()':roles['pools'],'contributionPricing()':roles['contribution_pricing'],
                   'oracle()':roles['oracle'],'RESIDUAL_REINVEST_VERSION()':1,'FEE_INTAKE_VERSION()':1,
                   'isSealed()':1,'canonicalState()':0,'paused()':0,'preparationActive()':0,
                   'exitPhase()':3,'lpExitStarted()':1,'governance()':gov,'canConfigure(address)':1,
                   'currentZZZ()':zzz,'zzz()':zzz,'preparationNonce()':0,'preparationHash()':0,
                   'settlementBucketCount()':len(term['settlement_buckets']),'remainingBuckets()':0,
                   'exitMintedCount()':1000,'allocationCursor()':1001,'mintedCount()':1000,
                   'exitReviewHash()':term['review_hash'],'remainingETH()':term['remaining_eth'],
                   'remainingZZZ()':term['remaining_zzz']}[method]
            if fault=='token_disagrees' and method=='currentZZZ()' and counters[method]==2: value=1
        return [word(number(value))]

    from zzz_ops.principal_page import program as program_bytes, MAGIC
    program=program_bytes()
    magic=MAGIC.hex()
    targets={k:roles[k] for k in ('nft','vault','access','fees','pools','oracle','portfolio_policy',
        'principal_exit','custody_validation','activation_assets','contribution_pricing','budget')}
    need(targets['principal_exit']==left['migration'])
    p=object.__new__(r.Projection)
    p.start,p.start_hash,p.confirmations=start,genesis,12
    p.chain,p.max_age,p.clock=4663,120,lambda:now
    p.accounting_version,p.custody_version,p.fee_intake_version,p.mint_integration_version=7,5,1,3
    p.identity='2'*64
    p.rpc=SimpleNamespace(call=rpc)
    p._call=getter
    p.contracts={k:SimpleNamespace(address=v) for k,v in targets.items()}
    p.assets={zzz:SimpleNamespace(code_hash='synthetic')}
    p._code=lambda asset,pin,tag:need(asset==zzz and pin=='synthetic')
    p._verify_deployment=lambda tag,allow_locked:dict(state_code=0,origin=c['origin'])
    config=dict(projection_sha256=p.identity,extra_contracts={})
    return (p,config,'3'*64,gov,tx,b['hash'],mono,lambda:mono), counters


def run(args):
    with tempfile.TemporaryDirectory() as work:
        folder=Path(work)
        def fixture(case):
            file=folder/(case+'.json')
            subprocess.run([sys.executable,'-I','-B',__file__,*sys.argv[1:],'--fixture',str(file),
                            '--case',case],check=True,timeout=40)
            return json.loads(file.read_bytes())
        data=fixture('mixed-padded')
        initial=data[5]['counts']
        need(initial=={'not_attempted':32})
        api=runpy.run_path(str(PAIR))
        r=api['load'](args.package)
        catalogue=r.offline.FixedArtworkCatalog(args.capsule.resolve(),guarded_only=True)
        protected=[]
        for root in (args.package,args.capsule):
            try:api['check_output'](SimpleNamespace(output=root/'new-proof',package=args.package,
                                                     fixed_artwork_source=args.capsule))
            except api['PairHold'] as exc:
                need(str(exc)=='unsafe_output')
                protected.append(root.name)
            else:raise AssertionError('input tree')
        api['check_output'](SimpleNamespace(output=folder/'proof',package=args.package,
                                             fixed_artwork_source=args.capsule))
        base,count=simulate(r,data)
        result=api['capture'](r,*base)
        for actual,expected in zip(result[:2],data[:2],strict=True):
            for k in ('positions','terminal','block','totals','backing','migration','governance','zzz'):
                if actual[k]!=expected[k]:raise AssertionError(k)
        need(count['eth_call']==64 and count['eth_getTransactionReceipt']==2)
        out=folder/'proof'
        tx=data[2]['transaction']['hash']
        pin=api['save'](r,out,tx,result)
        need(pin==sha(out/'PAIR.json'))
        capture=folder/'record.json'
        capture.write_bytes(r.serialize(data[2]))
        def review(status,alternate=None):
            p=subprocess.run([sys.executable,'-I','-B',str(REVIEW),'--pair',str(out),
                '--pair-sha256',alternate or pin,'--capture',str(capture),'--capture-sha256',sha(capture)],
                capture_output=True,timeout=30)
            if p.returncode!=status:raise AssertionError(p.stderr[:128])
            if status in (0,2):need(json.loads(p.stdout)==data[5])
        review(2)
        holds={}
        for name in ('wrong_chain','low_depth','wrong_slot','failed_receipt','changed_logs',
                     'missing_receipt','duplicated_hash','parent_disagrees','time_regression','reorg',
                     'eoa','token_disagrees','short_backing','claim_changed','missing_word',
                     'wall_expired','clock_rollback'):
            case,calls=simulate(r,data,name)
            try:
                api['capture'](r,*case)
            except Exception as e:
                reason=getattr(e,'code',str(e))
                if not isinstance(e,(ValueError,r.ManagementBlocked)) and type(e).__name__ not in (
                        'ProjectionError','WorkLimit'):raise
                if len(reason)>120 or '0x' in reason:raise
                holds[name]=reason
                if name=='token_disagrees':need(calls['balanceOf(address)']==0)
            else:raise AssertionError(name)
        try:
            api['save'](r,out,tx,result)
        except FileExistsError:need(pin==sha(out/'PAIR.json'))
        else:raise AssertionError('reuse')
        review(1,'0'*64)
        record=deepcopy(data[2])
        record['access']=record['origin']['vault']
        capture.write_bytes(r.serialize(record))
        review(1)
        record=deepcopy(data[2])
        record['receipt']['logs'].pop()
        capture.write_bytes(r.serialize(record))
        review(1)
        capture.write_bytes(r.serialize(data[2]))
        raw=result[0]
        raw['principal_read_profile']='static_page_1'
        (out/'parent.json').write_bytes(r.serialize(raw))
        review(1)
        marker=json.loads((out/'PAIR.json').read_bytes())
        marker['inventory_sha256']['parent.json']=sha(out/'parent.json')
        (out/'PAIR.json').write_bytes(r.serialize(marker))
        review(1,sha(out/'PAIR.json'))
        cases={}
        for name,status in [('l2-mixed-full',2),('ordinary-full',0)]:
            data=fixture(name)
            case,calls=simulate(r,data)
            other=api['capture'](r,*case)
            for actual,expected in zip(other[:2],data[:2],strict=True):
                need(all(actual[key]==expected[key] for key in
                         ('positions','terminal','block','totals','backing','migration','governance','zzz')))
            need(calls['eth_call']==64)
            out=folder/name
            pin=api['save'](r,out,data[2]['transaction']['hash'],other)
            capture.write_bytes(r.serialize(data[2]))
            review(status)
            cases[name]=dict(outcome=data[5]['counts'],remaining=data[5]['remaining_unpaid'],
                             pages=calls['eth_call'],review_exit=status)
    report=dict(script=sha(Path(__file__)),tool=sha(PAIR),review=sha(REVIEW),
        controls=sha(TRACES),source_package=api['PACKAGE'],scope='Synthetic receipts derived from retained '
        'Safe simulations. Real adjacent block headers only. Scripted RPC, projection setup, runtime and '
        'deployment stubs. Real fixed header checks, management bindings, principal page decoder, all '
        '1,000 ordinal and accounting checks per block, pinned evidence and independent Safe replay. '
        'No real payment, independent provider log, wallet, live PoPL, adoption or throughput proof.',
        headers_sha256=HEADERS,samples_sha256=sha(args.samples/'result.json'),
        rows_sha256=sha(args.inventory/'private-rows.json'),blocks=[x['block']['number'] for x in data[:2]],
        elapsed_block_seconds=data[1]['block']['timestamp']-data[0]['block']['timestamp'],
        inventories=2,rows_each=1000,pages=count['eth_call'],confirmations=12,
        outcome=initial,remaining=result[1]['totals']['unpaid'],holds=holds,
        additional_cases=cases,protected_outputs=len(protected),
        catalog_source=catalogue.source_snapshot_sha256,catalog_reference=catalogue.reference_sha256,
        local_refusals=['existing_directory','marker_digest','wrong_access','receipt_differs',
                        'book_digest','profile_downgrade'],
        production_approved=False,sealing=False,deployment=False,submitted_transactions=0)
    args.output.mkdir(mode=0o700,exist_ok=False)
    with (args.output/'result.json').open('xb') as f:
        f.write((json.dumps(report,indent=2,sort_keys=True)+'\n').encode())
    print('Pages per pair',count['eth_call'],'capture holds',len(holds),'outcomes',initial,cases)


if __name__=='__main__':
    cli=ArgumentParser(allow_abbrev=False)
    for name in ('package','samples','roles','inventory','headers','output','capsule'):
        cli.add_argument('--'+name,required=True,type=Path)
    cli.add_argument('--fixture',type=Path)
    cli.add_argument('--case',choices=('mixed-padded','l2-mixed-full','ordinary-full'))
    opts=cli.parse_args()
    if opts.fixture:inputs(opts)
    else:run(opts)
