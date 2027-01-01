"""Focused RC1 claim event comparison. Synthetic capture files only."""
from argparse import ArgumentParser
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import runpy
import subprocess
import sys

HERE = Path(__file__).resolve().parent
CLAIMED = '0xce3bcb6e219596cf26007ffdfaae8953bc3f76e3f36c0a79b23e28020da3222e'
BATCH = '0x6798b16963626b4e151e09277cfe1d068e55f63f8a5fef33f171e9415af99a94'


def need(value):
    if not value:
        raise ValueError('Receipt verification control failed')


def store(folder, name, obj):
    path = folder/name
    with path.open('x', encoding='ascii', newline='\n') as f:
        f.write(json.dumps(obj,sort_keys=True,indent=2)+'\n')
    return hashlib.sha256(path.read_bytes()).hexdigest()


def case(folder, n):
    def addr(i):
        return f'0x{i:040x}'
    def abi(*items):
        return ''.join(f'{item:064x}' for item in items)
    def word(i):
        return '0x'+abi(i)
    owner, lp, roy, router = [addr(i) for i in range(811,815)]
    common = dict(transactionHash=word(71), blockHash=word(72),blockNumber='0xc',transactionIndex='0x1')
    logs, rows, amounts = [], [], []
    def emit(target, topics, amount):
        logs.append(dict(common,address=target,topics=topics,data=word(amount),logIndex=hex(7+len(logs)),
                         removed=False))
    payload = '0xbbeaec93'+abi(32,n)
    for i in range(n):
        token = 2**255 + i//2
        asset = 9001 if i%4 >= 2 else 0
        royalty = i%2 == 1
        amount = 2**125+i
        amounts.append(amount)
        rows.append(dict(token_id=str(token),asset=addr(asset),royalty=royalty,view_raw=str(amount),
                         simulated_raw=str(amount),symbol='TEST',decimals=18))
        payload += abi(token,asset,int(royalty))
        emit(roy if royalty else lp, [CLAIMED,word(token),word(asset),word(811)],amount)
    emit(router,[BATCH,word(811)],n)
    draft = dict(schema=2,action='claim',kind='unsigned_transaction_draft',approvals_required=False,
                 wallet_revalidation_required=True,simulation=dict(succeeded=True,balance_overrides=False),
                 transaction={'from':owner,'to':router,'chainId':'0x1237','data':payload,'value':'0x0'},
                 claim_operations=rows,provenance=dict(eip1898_require_canonical=True,canonical_schema=12,
                 protocol_policy_version=2,mint_integration_version=3,mint_artwork_profile=3,block_number=10,
                 artwork_order_hash='0x971234fbc413a456b1c55820f805b7e4026206930c37c8bc7ef10a89353f3646'))
    capture = dict(schema=1,chain_id=4663,owner=owner,router=router,rewards=lp,royalties=roy,
                   draft_sha256=store(folder,f'draft{n}.json',draft), transaction_hash=word(71),block_hash=word(72),
                   receipt=dict(common,status='0x1',logs=logs),
                   router_call={'from':owner,'type':'CALL','to':router,'value':'0x0','input':payload,
                                'output':'0x'+abi(32,n,*amounts)})
    return draft,capture


def run(capsule, folder):
    folder.mkdir(exist_ok=False,mode=0o700)
    cli = HERE/'rc_claim_receipt.py'
    module = runpy.run_path(str(cli))
    loader = HERE/'rc_proof.py'
    module['raw'](loader,module['LOADER'],65536)
    runpy.run_path(str(loader))['load'](capsule.resolve(strict=True))
    review = module['review']
    for n in (1,32):
        draft, capture = case(folder,n)
        need(review(draft,capture)==dict(result='events_match',entries=n,changed_indexes=[],zero_indexes=[]))

    malformed, holds = [], []
    def refuse(label, path, value, reason=None):
        d,c = deepcopy((draft,capture))
        obj = {'draft':d,'capture':c}
        for field in path[:-1]:
            obj = obj[field]
        obj[path[-1]] = value
        try:
            review(d,c)
        except module['Hold'] as failure:
            need(str(failure) == reason)
            holds.append(label)
        except ValueError:
            need(reason is None)
            malformed.append(label)
        else:
            raise ValueError('Unexpected match for '+label)

    log = ['capture','receipt','logs']
    call = ['capture','router_call']
    row = ['draft','claim_operations']
    refuse('outer reverted',['capture','receipt','status'],'0x0','outer_not_successful')
    refuse('caught failure',call+['error'],'reverted','inner_failed_or_missing')
    refuse('inner owner',call+['from'],capture['rewards'],'different_inner_operation')
    refuse('other calldata',call+['input'],'0x11223344','different_inner_operation')
    refuse('transfer with claim',call+['value'],'0x1','different_inner_operation')
    refuse('router event missing',log,capture['receipt']['logs'][:-1],'ledger_or_router_events_differ')
    refuse('fake issuer',log+[0,'address'],capture['royalties'],'ledger_or_router_events_differ')
    refuse('owner topic',log+[1,'topics',3],'0x'+'0'*64,'ledger_or_router_events_differ')
    refuse('currency topic',log+[2,'topics',2],'0x'+'0'*64,'ledger_or_router_events_differ')
    refuse('receipt value',log+[0,'data'],'0x'+'0'*64,'ledger_or_router_events_differ')
    refuse('wrong count',log+[-1,'data'],'0x'+'0'*64,'ledger_or_router_events_differ')
    refuse('orphan log',log+[0,'removed'],True)
    refuse('foreign tx',log+[1,'transactionHash'],'0x'+'c'*64)
    refuse('log hole',log+[4,'logIndex'],'0x3')
    refuse('malformed token',row+[0,'token_id'],'0001')
    refuse('non-boolean type',row+[0,'royalty'],0)
    refuse('duplicated operation',row+[1],draft['claim_operations'][0])
    refuse('view mismatch',row+[0,'simulated_raw'],'1')
    refuse('stale profile',['draft','provenance','canonical_schema'],10)
    refuse('different draft target',['draft','transaction','to'],capture['royalties'])
    refuse('wrong network',['capture','chain_id'],1)
    refuse('zero input',['draft','claim_operations'],[])
    refuse('extra row',['draft','claim_operations'],draft['claim_operations']*2)
    drift = deepcopy(capture)
    drift['receipt']['logs'][0]['data'] = '0x'+'0'*64
    drift['receipt']['logs'][31]['data'] = '0x'+'a'*64
    drift['router_call']['output'] = ('0x'+f'{32:064x}'*2+
        ''.join(e['data'][2:] for e in drift['receipt']['logs'][:-1]))
    need(review(draft,drift)==dict(result='amounts_changed',entries=32,changed_indexes=[0,31],zero_indexes=[0]))
    def invoke(tag, obj, code, reason):
        h = store(folder,tag+'.json',obj)
        result = subprocess.run([sys.executable,'-I','-B',str(cli),'--capsule',str(capsule),
              '--draft',str(folder/'draft32.json'),'--capture',str(folder/(tag+'.json')),
              '--capture-sha256',h],capture_output=True,timeout=60)
        need(result.returncode == code)
        if code==1:
            need(not result.stdout and result.stderr.startswith(b'Invalid release'))
        else:
            out=json.loads(result.stdout)
            need(not result.stderr and out['result']==reason and out['retry_authorized'] is False
                 and out['balances_verified'] is False and out['origin_authenticated'] is False)
    invoke('matched',capture,0,'events_match')
    invoke('drift',drift,2,'amounts_changed')
    invoke('wrong-draft',dict(capture,draft_sha256='e'*64),1,None)
    store(folder,'result.json',dict(
        script=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        checker=hashlib.sha256(cli.read_bytes()).hexdigest(),loader=module['LOADER'],
        matched_sizes=[1,32], changed_indexes=[0,31], zero_indexes=[0], invalid=malformed, held=holds,
        cli=[0,2,1],scope='Constructed transaction draft projections and synthetic receipts. Actual RC1 '
        'ABI encoder and result decoder. No wallet, provider, signing or chain proof.',
        deployment=False,sealing=False,submitted_transactions=0,production_approved=False))
    print('Matches',2,'held',len(holds),'refused',len(malformed),'amount drift',2)


if __name__ == '__main__':
    parser = ArgumentParser()
    for name in ('capsule','output'):
        parser.add_argument('--'+name, type=Path, required=True)
    parsed = parser.parse_args()
    run(parsed.capsule,parsed.output)
