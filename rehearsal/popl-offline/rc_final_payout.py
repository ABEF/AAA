"""Offline final direct-governance payout review, external to RC1.

Capture schema 1 has exactly plan_sha256, draft_sha256, schema, captured_at
(Unix seconds at completion) and calls. calls is the ordered list defined by
requests() below, each record exactly method, params, result. Keep RPC results
unmodified except project block headers to HEADER. Use privately captured data
and independent file pins. No capture is generated, fetched or submitted here.

This checks consistency only. A capture cannot establish provider honesty, prove
fees/inclusion, reserve a nonce, authorize a payment or replace reconciliation.
"""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
SOURCES = {
    '__init__': '01ba4719c80b6fe911b091a7c05124b64eeece964e09c058ef8f9805daca546b',
    'abi': 'c4c755f1a9bf8db70b1ecb81e2b4e6765581961289f6f550502983e375293d91',
    'function_reference': 'dbe5e526d94311efb82b92f572af96c12f9fe905a3493fdd63991e12dc635834',
    'operator_review': 'd73474b2dbeaf8404072206906ef124f635e25cebcf27fcfa3e39c723baff0c8',
    'principal_draft': '4b2bf403d6e76bf50903c808bf926349afe098a55a350ddc55170b443c15f66c',
}
for module, pin in SOURCES.items():
    if sha256((ROOT/'zzz_ops'/(module+'.py')).read_bytes()).hexdigest() != pin:
        raise SystemExit('Wrong reviewed comparison source')
sys.path.insert(0, str(ROOT))
from zzz_ops import principal_draft as draft
from zzz_ops.abi import calldata

need, canonical = draft.need, draft.offline.canonical
HEADER = ('number','hash','timestamp','gasLimit','baseFeePerGas')
MAX_CAPTURE = 512 * 1024
MAX_CALLS = 192


def quantity(value):
    need(type(value) is str and re.fullmatch('0x(?:0|[1-9a-f][0-9a-f]{0,63})',value),
         'bad_rpc_quantity')
    return int(value,16)


def word(value):
    return '0x'+format(value,'064x')


def block(raw):
    need(type(raw) is dict and set(raw)==set(HEADER),'header_fields')
    draft.offline._hex(raw['hash'],32,nonzero=True)
    parsed = {k:quantity(raw[k]) for k in HEADER if k!='hash'}
    need(0<parsed['timestamp']<1<<64 and parsed['number']<1<<64 and
         21000<=parsed['gasLimit']<1<<64 and parsed['baseFeePerGas']>0,'header_values')
    return dict(parsed, hash=raw['hash'])


def requests(review, wallet, tip):
    """Ordered projection. Every indexed read and simulation uses EIP-1898.

    Supply the decoded third result (latest header) as tip. Normalize the
    wallet's gasLimit alias to gas, preserving all other admitted EOA fields.
    The fourth output is an expected constant, or None for measured results.
    """
    tx = dict(wallet)
    if 'gasLimit' in tx:
        tx['gas'] = tx.pop('gasLimit')
    sender = tx['from']
    nonce = tx['nonce'].lower()
    yield 'network','eth_chainId',[],'0x1237'
    yield 'pending','eth_getTransactionCount',[sender,'pending'],nonce
    yield 'latest','eth_getBlockByNumber',['latest',False],None
    for stage,h in (('initial',review['provenance']), ('final',review['final_control_head']), ('tip',tip)):
        anchor = dict(blockHash=h['hash'],requireCanonical=True)
        yield stage+'_header','eth_getBlockByNumber',[hex(h['number']),False],None
        yield 'sender','eth_getCode',[sender,anchor],'0x'
        yield 'nonce','eth_getTransactionCount',[sender,anchor],nonce
        yield stage+'_funds','eth_getBalance',[sender,anchor],None
        yield stage+'_estimate','eth_estimateGas',[tx,anchor],None
        yield 'payment_count','eth_call',[tx,anchor],word(len(review['arguments']['ids']))
    # An advancing head requires fresh ownership, authority, backing and
    # payout controls even if the same number of transfers would still succeed.
    ctrl = review['snapshot']['controls']
    payout, terminal = ctrl['payout'],ctrl['terminal']
    pins = review['runtime_pins']
    migration = tx['to']
    zzz = ctrl['fixed_zzz']

    def view(label, addr, signature, result, *args):
        return label,'eth_call',[dict(to=addr,data=calldata(signature,*args)),anchor],result

    access = pins['access']['address']
    yield view('governance',access,'governance()',word(int(sender,16)))
    yield view('authorized',access,'canConfigure(address)',word(1),sender)
    yield view('paused',access,'paused()',word(int(ctrl['base']['paused'])))
    yield view('exit',access,'lpExitStarted()',word(1))
    yield view('phase',migration,'exitPhase()',word(3))
    yield view('asset',migration,'currentZZZ()',word(int(zzz,16)))
    yield view('stipend',pins['protocol_policy']['address'],'payoutGas()',word(payout['payout_gas']))
    yield view('remaining_eth',migration,'remainingETH()',word(int(terminal['remaining_eth'])))
    yield view('remaining_zzz',migration,'remainingZZZ()',word(int(terminal['remaining_zzz'])))
    yield 'eth_backing','eth_getBalance',[migration,anchor],None
    yield view('zzz_backing',zzz,'balanceOf(address)',None,migration)
    for row in payout['selected_entries']:
        token = int(row['token_id'])
        principal = row['principal']
        amounts = word(int(principal['eth_amount']))+word(int(principal['zzz_amount']))[2:]
        yield view('owner',pins['nft']['address'],'ownerOf(uint256)',word(int(row['owner'],16)),token)
        yield view('owed',migration,'claimablePrincipal(uint256)',amounts,token)
    for h in (review['provenance'],review['final_control_head'],review['last_head'],tip):
        yield 'canonical','eth_getBlockByNumber',[hex(h['number']),False],None
    yield 'latest_nonce','eth_getTransactionCount',[sender,'latest'],nonce
    yield 'pending','eth_getTransactionCount',[sender,'pending'],nonce
    yield 'network','eth_chainId',[],'0x1237'


def review_capture(plan, wallet, capture, nonce, plan_pin, draft_pin, *, clock=time.time):
    summary = draft.compare(plan,wallet,nonce,clock=clock)
    review = plan['next_unsigned_review']
    ctrl = review['snapshot']['controls']
    stipend = ctrl['payout']['payout_gas']
    need(type(stipend) is int and 100000<=stipend<=1000000 and type(ctrl['base']['paused']) is bool
         and ctrl['base']['canonical_state']==0 and ctrl['base']['preparation_active'] is False
         and ctrl['fixed_zzz']==ctrl['base']['fixed_zzz'],'payout_controls')
    need(type(capture) is dict and set(capture)=={'schema','plan_sha256','draft_sha256','captured_at','calls'}
         and type(capture['schema']) is int and capture['schema']==1 and capture['plan_sha256']==plan_pin
         and capture['draft_sha256']==draft_pin,'capture_binding')
    records = capture['calls']
    need(type(records) is list and 3<=len(records)<=MAX_CALLS,'record_count')
    tip = block(records[2]['result'])
    last = review['last_head']
    stamp = capture['captured_at']
    need(type(stamp) is int and last['timestamp']<=tip['timestamp']<=stamp<=clock()<summary['valid_until'],
         'capture_time')
    need(last['number']<=tip['number'] and (last['number']!=tip['number'] or
         (last['hash'],last['timestamp'])==(tip['hash'],tip['timestamp'])),'head_retreat')
    calls = list(requests(review,wallet,tip))
    need(len(records)==len(calls),'record_count')
    gas = int(summary['transaction_gas'])
    price = draft.quantity(wallet.get('gasPrice', wallet.get('maxFeePerGas')))
    terminal = review['snapshot']['controls']['terminal']
    anchors = dict(initial=review['provenance'],final=review['final_control_head'],tip=tip)
    headers = {}
    seen_hashes = {}
    observations = {}
    for rec,(name,method,params,expected) in zip(records,calls):
        need(type(rec) is dict and set(rec)=={'method','params','result'} and rec['method']==method
             and canonical(rec['params'])==canonical(params),'request_mismatch')
        result = rec['result']
        if expected is not None:
            need(result==expected,name)
        elif name=='latest':
            continue  # parsed above, rechecked below
        elif name.endswith('_header') or name=='canonical':
            h = block(result)
            n = h['number']
            if name=='canonical':
                need(params[0]==hex(n) and headers.setdefault(n,h)==h and
                     seen_hashes.setdefault(h['hash'],n)==n and (n!=last['number'] or
                     (last['hash'],last['timestamp'])==(h['hash'],h['timestamp'])),'canonical_change')
                continue
            stage = name.split('_')[0]
            ref = anchors[stage]
            need(all(h[k]==ref[k] for k in ('number','hash','timestamp')),'anchor_mismatch')
            if stage=='tip':
                need(tip==h,'tip_mismatch')
            else:
                need(h['gasLimit']==int(review['simulation'][stage]['block_gas_limit']),'block_limit')
            need(gas<=h['gasLimit'],'block_gas')
            need(price>=h['baseFeePerGas'],'below_base_fee')
            need(headers.setdefault(n,h)==h and seen_hashes.setdefault(h['hash'],n)==n,'anchor_conflict')
        elif name.endswith('_funds'):
            balance = quantity(result)
            need(balance>=int(summary['maximum_execution_fee_wei']),'insufficient_gas_balance')
            stage = name.split('_')[0]
            if stage!='tip':
                need(balance==int(review['simulation'][stage]['governance_balance_wei']),'balance_mismatch')
            need(observations.setdefault((method,params[1]['blockHash']),balance)==balance,'balance_mismatch')
        elif name.endswith('_estimate'):
            estimate = quantity(result)
            need(21000<=estimate and (estimate*125+99)//100<=gas,'estimate_headroom')
            need(observations.setdefault((method,params[1]['blockHash']),estimate)==estimate,'estimate_changed')
        elif name=='eth_backing':
            need(quantity(result)>=int(terminal['remaining_eth']),'eth_backing')
        elif name=='zzz_backing':
            need(type(result) is str and re.fullmatch('0x[0-9a-f]{64}',result)
                 and int(result,16)>=int(terminal['remaining_zzz']),'zzz_backing')
        else:
            raise draft.Refused('unexpected_result')
    need(stamp<=clock()<summary['valid_until'],'expired_capture')
    return dict(summary,kind='offline_rc1_direct_payout_envelope_review',
                observed_block=tip['number'],calls=len(records),simulations=3,
                signatures_checked=False,actual_payment_verified=False,
                submission_enabled=False,receipt_reconciliation_required=True)


def inspect(paths, pins, nonce, *, clock=time.time):
    data = {}
    for name,bound in (('plan',draft.offline.MAX_ARTIFACT),('draft',draft.MAX_DRAFT),('capture',MAX_CAPTURE)):
        raw = draft.read_bounded(paths[name],bound)
        need(sha256(raw).hexdigest()==pins[name],name+'_digest')
        data[name] = draft.offline.decode(raw,bound)
    report = review_capture(data['plan'],data['draft'],data['capture'],nonce,pins['plan'],pins['draft'],clock=clock)
    return dict(report,source_pins=SOURCES,files_sha256=dict(pins))


def main():
    parser = ArgumentParser(allow_abbrev=False)
    names = ('plan','draft','capture')
    for name in names:
        parser.add_argument('--'+name,required=True,type=Path)
        parser.add_argument('--'+name+'-sha256',required=True)
    parser.add_argument('--expected-nonce',required=True)
    args = parser.parse_args()
    try:
        result = inspect({n:getattr(args,n) for n in names},{n:getattr(args,n+'_sha256') for n in names},
                         args.expected_nonce)
    except (OSError,ValueError,TypeError,KeyError,AttributeError,OverflowError,RecursionError) as exc:
        reason = str(exc) if isinstance(exc,draft.Refused) else 'invalid_or_unavailable_input'
        print(json.dumps(dict(error=reason,ready_for_submission=False)),file=sys.stderr)
        return 1
    print(json.dumps(result,sort_keys=True))
    return 0


if __name__=='__main__':
    sys.exit(main())
