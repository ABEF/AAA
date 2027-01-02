"""Reconcile one confirmed Safe 1.4.1 distribution offline, with full Ready inventories.

Two pre-reviewed schema-2 inventories bracket one block. The independent capture
binds the Safe digest, target call, receipt, ordered payment events and ownership.
No RPC, signer, signature verification, trust in relayer success, or retry plan.
"""
from argparse import ArgumentParser
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import runpy
import sys

ROOT = Path(__file__).resolve().parents[2]
direct = runpy.run_path(str(ROOT/'scripts/check-principal-interval.py'))
R = direct['R']
from zzz_ops.abi import address, keccak256
from frontend_api.fixed_artwork import verify_id

# Reviewed SafeProxy / Safe / SafeL2 1.4.1 deployed runtimes, not creation bytecode.
PROXY = '0xd7d408ebcd99b2b70be43e20253d6d92a8ea8fab29bd3be7f55b10032331fb4c'
SAFE = '0x1fe2df852ba3299d6534ef416eefa406e56ced995bca886ab7a553e6d0c5e1c4'
L2 = '0xb1f926978a0f44a2c0ec8fe822418ae969bd8c3f18d61e5103100339894f81ff'
PARAMS = 'address,uint256,bytes,uint8,uint256,uint256,uint256,address,address,bytes'
sig = R['signature']
EXEC = sig('execTransaction('+PARAMS+')')[:10]
ANNOUNCE = sig('SafeMultiSigTransaction('+PARAMS+',bytes)')
SUCCESS = sig('ExecutionSuccess(bytes32,uint256)')
FAILURE = sig('ExecutionFailure(bytes32,uint256)')
TRANSFER = sig('Transfer(address,address,uint256)')
REFRESH = sig('MetadataUpdate(uint256)')
DOMAIN = keccak256(b'EIP712Domain(uint256 chainId,address verifyingContract)')
TYPE = keccak256(b'SafeTx(address to,uint256 value,bytes data,uint8 operation,uint256 safeTxGas,'
                 b'uint256 baseGas,uint256 gasPrice,address gasToken,address refundReceiver,uint256 nonce)')
LIMIT = 1 << 20


class Stop(Exception):
    pass


def require(test, code):
    if not test:
        raise Stop(code)


def uint(value):
    require(type(value) is int and 0 <= value < 2**256, 'uint')
    return value


def word(value):
    return uint(value).to_bytes(32, 'big')


def qty(value):
    require(isinstance(value, str) and re.fullmatch('0x(?:0|[1-9a-f][0-9a-f]{0,63})',value), 'rpc_quantity')
    return int(value,16)


def addr(value):
    require(address(value)==value, 'address')
    return int(value,16)


def hash32(value):
    require(isinstance(value,str) and re.fullmatch('0x[0-9a-f]{64}',value) and int(value,16), 'hash')
    return value


def safe_call(tx, c, target):
    """Accept only a canonical, direct, zero-value CALL without refund or extra tail."""
    data = tx['input']
    require(isinstance(data,str) and data.startswith(EXEC) and
            re.fullmatch(r'0x[0-9a-f]{8}(?:[0-9a-f]{64}){12,512}',data), 'wallet_call')
    raw = bytes.fromhex(data[10:])
    def at(offset):
        require(offset+32<=len(raw), 'abi_bounds')
        return int.from_bytes(raw[offset:offset+32],'big')
    def item(offset):
        size = at(offset)
        end = offset+32+size
        rounded = (end+31)//32*32
        require(0<size and rounded<=len(raw) and not any(raw[end:rounded]), 'abi_padding')
        return raw[offset+32:end],rounded
    head = [at(i*32) for i in range(10)]
    inner,tail = item(320)
    signatures,end = item(tail)
    threshold = uint(c['threshold'])
    require(0<threshold and len(signatures)>=65*threshold and end==len(raw), 'signature_shape')
    gas = head[4]
    require(head==[addr(target),0,320,0,gas,0,0,0,0,tail], 'unexpected_call_or_refund')
    selection = R['decode_selection']('0x'+inner.hex())
    nonce = uint(c['nonce_before'])
    require(nonce+1==uint(c['nonce_after']), 'wallet_nonce')
    domain = keccak256(DOMAIN+word(4663)+word(addr(tx['to'])))
    body = keccak256(TYPE+raw[:64]+keccak256(inner)+raw[96:288]+word(nonce))
    digest = '0x'+keccak256(b'\x19\x01'+domain+body).hex()
    require(digest==c['reviewed_digest'], 'safe_digest')
    # SafeL2 logs the same arguments with one extra dynamic field.
    extra = word(nonce)+word(addr(tx['from']))+word(threshold)
    head[2] += 32
    head[9] += 32
    announcement = b''.join(map(word,head+[end+32]))+raw[320:]+word(len(extra))+extra
    return digest,selection,'0x'+inner.hex(),gas,'0x'+announcement.hex()


def ledger(before, after):
    for obj in (before,after):
        require(obj['kind']=='principal_inventory' and obj['wallet_scope']=='ready_inventory_only'
                and obj['receipts']==[] and 'for_fresh_review' not in obj and obj['chain']==4663,
                'inventory_only')
    left,right = map(direct['inventory'],(before,after))
    require(all(before[k]==after[k] for k in (*direct['IDENTITY'],'policy_sha256','governance'))
            and re.fullmatch('[a-f0-9]{64}',before['policy_sha256']), 'deployment_or_policy_changed')
    require(list(left)==list(right) and all(
        all(left[n][k]==right[n][k] for k in ('ordinal','shares','amounts','bucket')) for n in left)
        and all(before['terminal'][k]==after['terminal'][k] for k in ('review_hash','settlement_buckets')),
        'allocations_changed')
    for key,book in [('native_balance_wei','remaining_eth'),('zzz_balance_raw','remaining_zzz')]:
        surplus = [int(o['backing'][key])-int(o['terminal'][book]) for o in (before,after)]
        require(surplus[0]==surplus[1], 'unrelated_balance_change')
    return left,right


def project(log, block):
    require(log['removed'] is False and log['blockHash']==block['hash'] and
            qty(log['blockNumber'])==block['number'], 'log_anchor')
    addr(log['address'])
    require(type(log['topics']) is list and 1<=len(log['topics'])<=4 and
            all(re.fullmatch(r'0x[0-9a-f]{64}',v) for v in log['topics']) and
            re.fullmatch(r'0x(?:[0-9a-f]{2})*',log['data']), 'log_layout')
    return (qty(log['transactionIndex']),qty(log['logIndex']),hash32(log['transactionHash']),
            log['address'],log['topics'],log['data'])


def review(before, after, c):
    require(set(c)=={'schema','nft','access','origin','proxy_hash','singleton_hash','threshold',
            'reviewed_digest','nonce_before','nonce_after','parent_hash','transaction','receipt',
            'block_logs'} and uint(c['schema'])==1,'profile')
    state,final = ledger(before,after)
    start,block = before['block'],after['block']
    require(block['number']==start['number']+1 and block['timestamp']>=start['timestamp'] and
            start['hash']==hash32(c['parent_hash'])!=hash32(block['hash']), 'adjacent_anchors')
    safe,target,asset,nft,access = (before['governance'],before['migration'],before['zzz'],
                                    c['nft'],c['access'])
    require(len({addr(v) for v in (safe,target,asset,nft,access)})==5 and
            c['proxy_hash']==PROXY and c['singleton_hash'] in (SAFE,L2),'runtime')
    tx,receipt = c['transaction'],c['receipt']
    txid = hash32(tx['hash'])
    idx = qty(tx['transactionIndex'])
    require(txid==receipt['transactionHash'] and tx['from']==receipt['from'] and
            tx['to']==receipt['to']==safe and qty(tx['chainId'])==4663 and tx['value']=='0x0' and
            all(item['blockHash']==block['hash'] and qty(item['blockNumber'])==block['number']
                and qty(item['transactionIndex'])==idx for item in (tx,receipt)), 'transaction_binding')
    require(receipt['status']=='0x1' and 0<qty(receipt['gasUsed'])<=qty(tx['gas'])<=24000000,
            'outer_status_or_gas')
    digest,ids,inner,gas,announcement = safe_call(tx,c,target)
    require(set(c['origin'])=={'chain_id','vault'} and uint(c['origin']['chain_id'])==4663
            and addr(c['origin']['vault']), 'origin')
    require(all(n in state for n in ids) and len(ids)==len(set(ids)), 'selection')
    for n in ids:
        verify_id(c,n,state[n]['ordinal'],len(state))

    # A complete second source for this block, including transfers outside the batch.
    # This first profile deliberately holds concurrent payouts and authority changes.
    def relevant(row):
        _,_,_,who,topics,_ = row
        return (who in (safe,target,access) or
                who==nft and topics[0] in (TRANSFER,REFRESH) or
                who==asset and topics[0]==TRANSFER and
                ('0x'+word(addr(target)).hex()) in topics[1:])
    def events(logs, whole):
        require(type(logs) is list and len(logs)<=2048,'log_limit')
        previous,prior = -1,-1
        for log in logs:
            row = project(log,block)
            i,num,h,who,topics,_ = row
            require(prior<=i and previous<num and (whole or previous<0 or num==previous+1),
                    'log_order')
            prior,previous = i,num
            require((i==idx)==(h==txid) and (whole or i==idx),'log_transaction')
            if relevant(row):
                require(i==idx or who==nft and topics[0] in (TRANSFER,REFRESH),'concurrent_activity')
                yield row

    all_events = list(events(c['block_logs'],True))
    selected = list(events(receipt['logs'],False))
    require(selected==[r for r in all_events if r[0]==idx],'receipt_disagreement')
    owners = {int(r[1]):r[2] for r in before['positions']}
    def transfers(rows):
        for i,_,_,who,topics,data in rows:
            if who!=nft or topics[0]!=TRANSFER:
                continue
            require(i!=idx and len(topics)==4 and data=='0x','in_call_transfer')
            old,new,n = (int(t,16) for t in topics[1:])
            require(n in owners and old==addr(owners[n]) and 0<new<2**160, 'owner_history')
            owners[n] = f'0x{new:040x}'
    transfers(row for row in all_events if row[0]<idx)
    require(selected and selected[-1][3]==safe and selected[-1][4] in ([SUCCESS,digest],[FAILURE,digest])
            and selected[-1][5]=='0x'+word(0).hex(),'safe_outcome')
    if c['singleton_hash']==L2:
        require(selected[0][3:]==(safe,[ANNOUNCE],announcement),'safe_l2_payload')
        selected = selected[1:]
    success = selected[-1][4][0]==SUCCESS
    payment_logs = [dict(topics=r[4],data=r[5]) for r in selected if r[3]==target]
    # The shared decoder checks recipient, amounts and the ordered owed prefix.
    synthetic = dict(input=inner,
                     hash=txid,blockNumber=tx['blockNumber'],blockHash=block['hash'],
                     transactionIndex=hex(idx))
    synthetic['from'] = safe
    decoded = direct['outcomes'](synthetic,payment_logs,state,final,target)
    require(state==final,'unexplained_ledger_change')
    expected = []
    statuses = []
    paid = [0,0]
    def topic(v):
        return '0x'+word(v).hex()
    for n,(_,kind,recipient) in zip(ids,decoded['outcomes'],strict=True):
        if kind=='paid':
            require(recipient==owners[n],'recipient_at_payment')
            e,z = state[n]['amounts']
            if z:
                expected.append((asset,[TRANSFER,topic(addr(target)),topic(addr(recipient))],topic(z)))
            owner = topic(addr(recipient))
            expected.extend([(target,[R['PAID'],topic(n),owner,owner],topic(e)+word(z).hex()),
                             (nft,[REFRESH],topic(n))])
            paid[0]+=e
            paid[1]+=z
        elif kind=='deferred':
            expected.append((target,[R['DEFERRED'],topic(n)],'0x'))
        else:
            kind='not_attempted' if state[n]['status']=='unpaid' else 'already_settled_or_zero'
        statuses.append([state[n]['ordinal'],kind])
    require((success or not expected) and [r[3:] for r in selected[:-1]]==expected,'unexpected_activity')
    transfers(row for row in all_events if row[0]>idx)
    require(owners=={int(r[1]):r[2] for r in after['positions']},'end_ownership')
    counts = dict(Counter(kind for _,kind in statuses))
    complete = success and counts=={'paid':len(ids)}
    return dict(result='selection_paid' if complete else 'reconcile_before_continuing',
                safe_execution_success=success, reviewed_safe_tx_gas=gas,
                selected_by_ordinal=statuses, counts=counts, eth_wei=str(paid[0]),zzz_raw=str(paid[1]),
                remaining_unpaid=after['totals'].get('unpaid',0),ready_for_submission=False,
                origin_verified=False,signature_verified=False,offline_only=True)


def pinned(path, pin):
    require(path.is_file() and not path.is_symlink() and path.stat().st_nlink==1,'input_file')
    with path.open('rb') as f:
        data = f.read(LIMIT+1)
    require(0<len(data)<=LIMIT and hashlib.sha256(data).hexdigest()==pin,'input_digest')
    return R['offline'].decode(data,LIMIT)


def main():
    parser = ArgumentParser(allow_abbrev=False, description=__doc__)
    names = ('before','after','capture')
    for key in names:
        parser.add_argument('--'+key,type=Path,required=True)
        parser.add_argument('--'+key+'-sha256',required=True)
    a = parser.parse_args()
    try:
        report = review(*(pinned(getattr(a,k),getattr(a,k+'_sha256')) for k in names))
    except (Stop, R['ManagementBlocked']) as exc:
        reason = exc.args[0] if isinstance(exc,Stop) else exc.code
        print(json.dumps(dict(ready_for_submission=False,blocked=reason)))
        return 2
    except Exception:
        print(json.dumps(dict(ready_for_submission=False,blocked='invalid_or_unsupported_capture')))
        return 1
    print(json.dumps(report,sort_keys=True))
    return 0 if report['result']=='selection_paid' else 2


if __name__=='__main__':
    raise SystemExit(main())
