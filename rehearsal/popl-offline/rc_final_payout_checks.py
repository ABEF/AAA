"""New RC1 capture controls only. Two retained real planner outputs, synthetic
read-only records, no network, signing or external state. Historical clock only
inside this exercise. Each negative control varies one fact or one request.
"""
from argparse import ArgumentParser
import copy
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
LAB = HERE.parents[1]/'cache-popl-release-pub16/vault-rc1'
CHECKER = '770bd66eceb677a1ca053f7053b176cf8030ff93efd3b33911bcafb9ef9bfdb3'
PLANS = dict(whole='ecafeee7afe40fdc5fbf9c58e457730549c75043b33223c4392a862800c1220c',
             partial='841a7abc7659e23c49ec02b38eb1a46d5c08598547937f9222af4b6bc988a69b')


def verify(ok, reason):
    if not ok:
        raise ValueError(reason)


def digest(raw):
    return sha256(raw).hexdigest()


verify(digest((HERE/'rc_final_payout.py').read_bytes())==CHECKER,'review source')
sys.path.insert(0,str(HERE))
import rc_final_payout as final


class MemoryFile:
    """Pass synthetic bytes through the real bounded JSON reader without storing a draft."""
    def __init__(self,body):
        self.body = body

    def is_file(self):
        return True

    def is_symlink(self):
        return False

    def open(self,mode):
        verify(mode=='rb','read only')
        return BytesIO(self.body)


def header(snapshot,base=1):
    return dict(number=hex(snapshot['number']),hash=snapshot['hash'],timestamp=hex(snapshot['timestamp']),
                gasLimit=hex(30000000),baseFeePerGas=hex(base))


def fixture(kind,dynamic,advance):
    pin = PLANS[kind]
    source = LAB/'cold33/plans'/(kind+'.json')
    verify(digest(source.read_bytes())==pin,'planner fixture')
    plan = json.loads(source.read_bytes())
    review = plan['next_unsigned_review']
    wallet = dict(review['transaction'],nonce='0x12')
    if dynamic:
        wallet.update(type='0x2',maxFeePerGas='0x2',maxPriorityFeePerGas='0x1',accessList=[])
        wallet['gasLimit'] = wallet.pop('gas')
    else:
        wallet['gasPrice'] = '0x2'
    tip = dict(number=111,timestamp=4002,hash='0x'+'ef'*32) if advance else review['last_head']
    headers = {hex(h['number']):header(h) for h in (review['provenance'],review['final_control_head'],tip)}
    calls, labels = [], []
    for name,method,params,result in final.requests(review,wallet,tip):
        if method=='eth_getBlockByNumber':
            result = header(tip) if params[0]=='latest' else headers[params[0]]
        elif method=='eth_getBalance':
            result = hex(10**18)
        elif method=='eth_estimateGas':
            result = hex(101000)
        elif name=='zzz_backing':
            result = final.word(10**18)
        elif name=='payment_count':
            verify(params[0]['nonce']=='0x12' and params[0]['gas']=='0xf4240' and
                   params[0].get('maxPriorityFeePerGas' if dynamic else 'gasPrice')==('0x1' if dynamic else '0x2')
                   and params[1]['requireCanonical'] is True,'typed call')
            result = final.word(2 if kind=='whole' else 1)
        verify(result is not None,'unmodeled')
        calls.append(copy.deepcopy(dict(method=method,params=params,result=result)))
        labels.append(name)
    verify(labels.count('payment_count')==3 and labels.count('owner')==(2 if kind=='whole' else 1),
           'simulation count')
    raw = final.canonical(wallet)
    capture = dict(schema=1,plan_sha256=pin,draft_sha256=digest(raw),captured_at=4005,calls=calls)
    return source,raw,capture,labels


def check(source,raw,cap,*,nonce='18',override=None,now=4010):
    data = cap if type(cap) is bytes else final.canonical(cap)
    paths = dict(plan=source,draft=MemoryFile(raw),capture=MemoryFile(data))
    pins = dict(plan=PLANS[source.stem],draft=digest(raw),capture=digest(data))
    pins.update(override or {})
    return final.inspect(paths,pins,nonce,clock=lambda:now)


def exercise():
    positives = []
    for kind,dynamic,advance in (('partial',False,True),('whole',True,False),('whole',True,True)):
        source,raw,cap,labels = fixture(kind,dynamic,advance)
        result = check(source,raw,cap)
        verify(result['selected_ids']==(2 if kind=='whole' else 1) and result['maximum_execution_fee_wei']=='2000000'
               and result['transaction_gas']=='1000000' and result['valid_until']==4120
               and result['observed_block']==(111 if advance else 110) and result['simulations']==3
               and not any(result[k] for k in ('submission_enabled','actual_payment_verified',
                                               'production_approved','ready_for_submission')),'positive output')
        positives.append(dict(plan=kind,dynamic=dynamic,advanced=advance,count=result['selected_ids'],
                              calls=result['calls'],gas=result['transaction_gas'],fee_cap=result['maximum_execution_fee_wei']))
    refusals = {}

    def refuse(label,reason,alternate=cap,**kwargs):
        try:
            check(source,raw,alternate,**kwargs)
        except final.draft.Refused as error:
            verify(str(error)==reason,'unexpected refusal '+label+' '+str(error))
        else:
            raise ValueError('accepted '+label)
        refusals[label]=reason

    def alter(name,value,reason=None,*,index=0,label=None):
        copy_cap=copy.deepcopy(cap)
        pos = [i for i,k in enumerate(labels) if k==name][index]
        copy_cap['calls'][pos]['result']=value
        refuse(label or name,reason or name,copy_cap)

    for name in ('plan','draft','capture'):
        refuse(name+'_pin',name+'_digest',override={name:'0'*64})
    refuse('substitute_capture','capture_binding',dict(cap,draft_sha256='0'*64))
    refuse('missing_read','record_count',dict(cap,calls=cap['calls'][:-1]))
    refuse('stale','stale_plan',now=4120)
    refuse('late_capture','capture_time',dict(cap,captured_at=4011))
    refuse('nonce_source','nonce_changed',nonce='17')
    for index,name in enumerate(('initial','final','tip')):
        alter('payment_count',final.word(1 if index!=1 else 0),index=index,label=name+'_short')
        alter(name+'_estimate',hex(800001),'estimate_headroom')
    for name,value in [('network','0x1'),('nonce','0x11'),('latest_nonce','0x13'),
                       ('sender','0xef0100'),('governance',final.word(1)),('paused',final.word(0)),
                       ('authorized',final.word(0)),('phase',final.word(2)),('asset',final.word(4)),
                       ('exit',final.word(0)),('stipend',final.word(300000)),('owner',final.word(3)),
                       ('remaining_eth',final.word(999)),('remaining_zzz',final.word(1999)),
                       ('eth_backing',hex(999)),('zzz_backing',final.word(1999))]:
        alter(name,value)
    alter('pending','0x13',index=-1,label='late_pending')
    alter('owed',final.word(1)+'0'*64,index=1,label='second_owner_allocation')
    alter('tip_funds','0x1','insufficient_gas_balance')
    alter('canonical',dict(cap['calls'][2]['result'],hash='0x'+'ac'*32),'canonical_change',index=-1)
    for field,repl,reason in [('baseFeePerGas','0x3','below_base_fee'),('gasLimit',hex(999999),'block_gas')]:
        changed = copy.deepcopy(cap)
        for i,k in enumerate(labels):
            if k in ('latest','tip_header'):
                changed['calls'][i]['result'][field]=repl
        refuse(field,reason,changed)
    for name,field,repl in [('payment_count','maxFeePerGas','0x1'),('payment_count','nonce','0x11'),
                            ('payment_count','type','0x0'),('tip_estimate','gas','0x186a0')]:
        changed = copy.deepcopy(cap)
        changed['calls'][labels.index(name)]['params'][0][field]=repl
        refuse('rpc_'+field,'request_mismatch',changed)
    for label,field in (('latest_alias','latest'),('no_canonical',dict(requireCanonical=False))):
        changed=copy.deepcopy(cap)
        changed['calls'][labels.index('payment_count')]['params'][1]=field
        refuse(label,'request_mismatch',changed)
    return dict(schema=1,reviewer_sha256=CHECKER,driver_sha256=digest(Path(__file__).read_bytes()),
                dependencies=final.SOURCES,plans=PLANS,positive=positives,refusals=refusals,
                scope='Offline synthetic captures with retained RC1 planner outputs at fixture time. No provider, '
                      'fee, wallet, signature, canonicality, receipt or actual payment proof.',
                production_approved=False,submitted_transactions=0,deployment=False,sealing=False)


if __name__=='__main__':
    parser = ArgumentParser(allow_abbrev=False)
    parser.add_argument('--output',type=Path,required=True)
    target=parser.parse_args().output.resolve()
    verify(sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode,'use -I -S -B')
    verify(target.parent==LAB and re.fullmatch('finalpay43[a-z0-9-]+',target.name),'scratch path')
    target.mkdir(mode=0o700)
    result = exercise()
    with (target/'result.json').open('xb') as f:
        f.write((json.dumps(result,indent=2,sort_keys=True)+'\n').encode())
    print(json.dumps(dict(receipt_sha256=digest((target/'result.json').read_bytes()),
                          positive=len(result['positive']),refusals=len(result['refusals']))))
