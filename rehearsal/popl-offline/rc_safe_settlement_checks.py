"""Independent Safe settlement projections using the RC1 loopback captures.

Receipts and RPC envelopes here are synthetic. Events, call input and selected
balances are retained trace outputs. Never send these objects to any wallet.
"""
from argparse import ArgumentParser
from collections import Counter
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile

TOOL = Path(__file__).with_name('rc_safe_settlement.py')
M = runpy.run_path(str(TOOL))
SAMPLE = 'a8762ece0b54775cacfa98e8aa7ad9674e5b851cdec681ffe26b2a42fdb733bf'
ROWS = '0be0d585b2ccb2fe818223f672563ca5f0ab0c9e19f04dde0cc3d3d758f77235'


def need(ok):
    if not ok:
        raise ValueError('Safe comparison result')


def sha(path):
    return sha256(path.read_bytes()).hexdigest()


def load(p, pin):
    need(p.stat().st_size<=1<<20 and sha(p)==pin)
    return json.loads(p.read_bytes())


def hx(n):
    return '0x'+M['word'](n).hex()


def observed(inputs, payer, raw, case, variant):
    base = inputs['positions']
    safe = raw['safe']
    def inventory(state,height):
        pos = deepcopy(base)
        term = deepcopy(inputs['terminal'])
        need(len(state['rows'])==32)
        for i,row in enumerate(state['rows']):
            need(pos[i][1]==str(row['id']) and pos[i][5:7]==[str(row['eth']),str(row['zzz'])])
            pos[i][2]=row['owner']
            pos[i][7]='paid' if row['paid'] else 'unpaid'
        e,z = map(str,state['remaining'])
        term.update(remaining_eth=e,remaining_zzz=z)
        return dict(schema=2,kind='principal_inventory',wallet_scope='ready_inventory_only',
            chain=4663,governance=safe['address'],ready_for_submission=False,policy_sha256='1'*64,
            projection_sha256='2'*64,source_sha256='3'*64,terminal=term,
            block=dict(number=height,hash=hx(height),timestamp=height+500),
            migration=inputs['migration'],zzz=inputs['zzz'],receipts=[],
            backing=dict(native_balance_wei=e,zzz_balance_raw=z,prefunds_excluded_from_allocations=True),
            positions=pos,totals=dict(Counter(r[7] for r in pos)),
            columns=['mint_ordinal','token_id','current_owner','bucket_index','shares','eth_wei','zzz_raw','status'],
            outcome_columns=['mint_ordinal','event','recipient_at_payment'],
            receipt_scope='supplied_direct_distributions_and_owner_claims_only')
    before,after = inventory(raw['pre'],800),inventory(raw['post'],801)
    wallet = raw['tx']
    anchor = dict(blockNumber=hex(801),blockHash=hx(801),transactionIndex='0x2')
    tx = dict(anchor,to=wallet['to'],input=wallet['data'],hash=hx(222),value='0x0',
              chainId=hex(4663),gas=wallet['gas'])
    tx['from']=wallet['from']
    anchor['transactionHash']=tx['hash']
    # Retain trace order. Reverted frames may leave gaps in trace indexes.
    logs = [dict(anchor,address=log['address'],data=log['data'],topics=log['topics'],
                  logIndex=hex(i+7),removed=False) for i,log in enumerate(raw['logs'])]
    receipt = dict(anchor,status='0x1',to=tx['to'],gasUsed=hex(case['trace_gas']),logs=logs)
    receipt['from']=tx['from']
    c = dict(schema=1,nft=inputs['nft'],access=payer,origin=inputs['origin'],proxy_hash=M['PROXY'],
             singleton_hash=M['SAFE'] if variant=='Safe' else M['L2'],threshold=safe['threshold'],
             reviewed_digest=safe['digest'],nonce_before=raw['pre']['nonce'],nonce_after=raw['post']['nonce'],
             parent_hash=hx(800),transaction=tx,receipt=receipt,block_logs=deepcopy(logs))
    return before,after,c


def cli_check(rows, saved):
    with tempfile.TemporaryDirectory() as folder:
        def command(three, flip=False):
            args=[sys.executable,'-I','-B',str(TOOL)]
            for name,obj in zip(('before','after','capture'),three,strict=True):
                p=Path(folder)/(name+'.json')
                p.write_bytes(json.dumps(obj,separators=(',',':')).encode())
                pin='0'*64 if name=='capture' and flip else sha(p)
                args.extend(['--'+name,str(p),'--'+name+'-sha256',pin])
            result=subprocess.run(args,capture_output=True,timeout=30)
            need(not result.stderr)
            return result.returncode,json.loads(result.stdout)
        for k,rc in (('ordinary-full',0),('mixed-full',2),('ordinary-padded',2)):
            need(command(saved[k])==(rc,rows[k]))
        code,msg=command(saved['ordinary-full'],True)
        need(code==2 and msg['blocked']=='input_digest')
    return ['all_paid','deferred','silent','bad_pin']


def run(args):
    samples = load(args.samples/'result.json',SAMPLE)
    rows = load(args.inventory/'private-rows.json',ROWS)
    roles = load(args.roles,samples['roles'])[0]
    need(roles['migration']==rows['migration'] and roles['nft']==rows['nft'] and roles['zzz']==rows['zzz'])
    results, saved = {},{}
    for variant,groups in samples['cases'].items():
        for group,record in groups.items():
            for kind,probe in record['probes'].items():
                need((variant=='SafeL2')==group.startswith('l2-'))
                label = group+'-'+kind
                raw = load(args.samples/('private-'+label+'.json'),probe['private_comparison_sha256'])
                triple = observed(rows,roles['access'],raw,probe,variant)
                result = M['review'](*triple)
                need(result['safe_execution_success'] and result['reviewed_safe_tx_gas']==record['safeTxGas'])
                need(all(result['counts'].get(k,0)==probe[k] for k in ('paid','deferred','not_attempted')))
                need(result['remaining_unpaid']==1000-probe['paid'])
                saved[label],results[label] = triple,result
    need(len(results)==28)
    controls = {}
    def hold(label, reason, edit, sample='ordinary-full'):
        triple=deepcopy(saved[sample])
        edit(*triple)
        try:
            M['review'](*triple)
        except (M['Stop'],M['R']['ManagementBlocked']) as exc:
            value = exc.args[0] if isinstance(exc,M['Stop']) else exc.code
            if value!=reason:
                raise ValueError((label,reason,value))
            controls[label]=value
        else:
            raise ValueError('Accepted '+label)
    hold('chain','transaction_binding',lambda a,b,c:c['transaction'].update(chainId='0x1'))
    hold('replacement','adjacent_anchors',lambda a,b,c:c.update(parent_hash=hx(713)))
    hold('mixed policy','deployment_or_policy_changed',lambda a,b,c:a.update(policy_sha256='e'*64))
    hold('wrong runtime','runtime',lambda a,b,c:c.update(proxy_hash=hx(9)))
    hold('nonce','wallet_nonce',lambda a,b,c:c.update(nonce_after=3))
    hold('competing approval','safe_digest',lambda a,b,c:c.update(reviewed_digest=hx(909)))
    hold('reverted receipt','outer_status_or_gas',lambda a,b,c:c['receipt'].update(status='0x0'))
    hold('nonce domain','safe_digest',lambda a,b,c:c.update(nonce_before=10,nonce_after=11))
    hold('lost event','receipt_disagreement',lambda a,b,c:c['block_logs'].pop(1))
    hold('removed','log_anchor',lambda a,b,c:c['receipt']['logs'][1].update(removed=True))
    hold('misordered','log_order',lambda a,b,c:c['receipt']['logs'].reverse())
    hold('owner typo','end_ownership',lambda a,b,c:b['positions'][777].__setitem__(2,b['positions'][0][2]))
    hold('historic owner','recipient_at_payment',lambda a,b,c:a['positions'][0].__setitem__(2,a['positions'][1][2]))
    hold('unbacked','shortfall',lambda a,b,c:b['backing'].update(native_balance_wei='0'))
    hold('unexplained surplus','unrelated_balance_change',
         lambda a,b,c:b['backing'].update(zzz_balance_raw=str(int(b['backing']['zzz_balance_raw'])+1)))
    def txword(i,num):
        def edit(a,b,c):
            tx=c['transaction']
            data=tx['input']
            at=10+64*i
            tx['input']=data[:at]+hx(num)[2:]+data[at+64:]
        return edit
    hold('gas mismatch','safe_digest',txword(4,123))
    hold('delegate','unexpected_call_or_refund',txword(3,1))
    hold('refund','unexpected_call_or_refund',txword(6,1))
    hold('wrong target','unexpected_call_or_refund',txword(0,456))
    def event(i,**fields):
        def edit(a,b,c):
            for group in (c['receipt']['logs'],c['block_logs']):
                group[i].update(fields)
        return edit
    hold('wrong ZZZ','unexpected_activity',event(0,data=hx(1)))
    hold('wrong amount','payout_amount',event(1,data=hx(1)+hx(2)[2:]))
    hold('refresh','unexpected_activity',event(2,data=hx(4)))
    hold('wrong digest log','safe_outcome',event(-1,topics=[M['SUCCESS'],hx(55)]))
    hold('changed announcement','safe_l2_payload',event(0,data='0x'),'l2-floor-mixed-full')
    hold('hidden other payout','unexplained_ledger_change',
         lambda a,b,c:b.update(deepcopy(saved['ordinary-full'][1])),'ordinary-padded')
    def transfer(index):
        a,b,c = deepcopy(saved['ordinary-full'])
        current = a['positions'][0][2]
        old = '0x'+'15'*20
        if index==1:
            a['positions'][0][2]=old
        else:
            b['positions'][0][2]=old
        addresses = (old,current) if index==1 else (current,old)
        moved=dict(c['block_logs'][0],address=c['nft'],transactionIndex=hex(index),
                   transactionHash=hx(880+index),logIndex=hex(6 if index==1 else 120),
                   topics=[M['TRANSFER'],*[hx(int(i,16)) for i in addresses],
                           hx(int(a['positions'][0][1]))],data='0x')
        c['block_logs'].insert(0 if index==1 else len(c['block_logs']),moved)
        need(M['review'](a,b,c)==results['ordinary-full'])
    transfer(1)
    transfer(3)
    a,b,c = deepcopy(saved['ordinary-padded'])
    for group in (c['receipt']['logs'],c['block_logs']):
        group[-1]['topics'][0]=M['FAILURE']
    failed=M['review'](a,b,c)
    need(not failed['safe_execution_success'] and failed['counts']=={'not_attempted':32}
         and failed['result']=='reconcile_before_continuing')
    command = cli_check(results,saved)
    report = dict(script=sha(Path(__file__)),tool=sha(TOOL),sample_receipt=SAMPLE,
        rows_sha256=ROWS,retained_simulations=len(results),holds=controls,cli=command,
        extra_projections=['transfer_before','transfer_after','inner_failure'],
        results={key:{k:v for k,v in row.items() if k not in ('selected_by_ordinal','signature_verified',
                 'origin_verified','ready_for_submission','offline_only')} for key,row in results.items()},
        deployment=False,sealing=False,production_approved=False,submitted_transactions=0,
        scope='Original RC1 Ready rows and Safe simulation traces. Synthetic parent/block, transaction, '
              'receipt, service pins and corroboration. No signature, live history, provider or delivery proof.')
    args.output.mkdir(mode=0o700,exist_ok=False)
    with (args.output/'result.json').open('xb') as f:
        f.write((json.dumps(report,indent=2,sort_keys=True)+'\n').encode())
    print('Traces',len(results),'holds',len(controls),'CLI',len(command))


if __name__=='__main__':
    cli = ArgumentParser(allow_abbrev=False)
    for name in ('inventory','samples','roles','output'):
        cli.add_argument('--'+name,required=True,type=Path)
    run(cli.parse_args())
