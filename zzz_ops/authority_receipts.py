"""Compare consecutive authority queues with an independent, unsigned receipt capture.

The only automatic explanation is consumption of an ordinary EOA nonce by
a successful, empty self-transfer. Keep every other outcome visible. This
checks consistency of supplied files, never chain authenticity or finality.
"""
import re

from zzz_ops import authority_queue as queue, operator_review as docs
from zzz_ops.abi import address
from zzz_ops.authority_queue import require

MAX_BLOCKS = 128
MAX_HASHES = 4096
MAX_BYTES = 2 << 20


def _read(path, bound):
    require(path.is_file() and not path.is_symlink(), 'regular file')
    with path.open('rb') as stream:
        raw = stream.read(bound+1)
    require(0 < len(raw) <= bound, 'file size')
    return raw


def _bundle(directory, pin):
    """The separately retained review digest binds config, comparison and inventory."""
    def read(name, limit=queue.LIMIT):
        return _read(directory/(name+'.json'), limit)

    review = read('review')
    require(docs.digest(review) == queue.digest(pin), 'review digest')
    config = docs.decode(read('config', docs.MAX_DOCUMENT))
    inventory = docs.decode(read('inventory'), queue.LIMIT)
    raw = read('comparison')
    result = queue.review(config, raw, docs.digest(raw), inventory)
    require(docs.canonical(result) == docs.canonical(docs.decode(review, queue.LIMIT)), 'queue mismatch')
    wallets = {address(row['wallet']):row for row in inventory['wallets']}
    return config, docs.decode(raw, queue.LIMIT), wallets, result


def _hash(value):
    return docs._hex(value, 32, nonzero=True)


def _quantity(value, bits=64):
    require(type(value) is str and re.fullmatch('0x(0|[1-9a-f][0-9a-f]*)', value)
            and len(value) <= 2+bits//4, 'quantity')
    return int(value, 16)


def _headers(blocks, start, end):
    """Only hashes are needed for transactions unrelated to these wallet nonces."""
    count = end['number']-start['number']
    require(type(blocks) is list and 1 <= count <= MAX_BLOCKS and len(blocks)==count, 'interval length')
    parent = _hash(start['hash'])
    seen = {parent}
    positions = {}
    for height, header in enumerate(blocks, start['number']+1):
        docs._keys(header, ('number','hash','parentHash','transactions'))
        h = _hash(header['hash'])
        require(header['number']==hex(height) and header['parentHash']==parent and h not in seen,
                'header sequence')
        seen.add(h)
        parent = h
        hashes = header['transactions']
        require(type(hashes) is list and len(positions)+len(hashes)<=MAX_HASHES, 'block size')
        for index, txid in enumerate(hashes):
            require(_hash(txid) not in positions, 'duplicate transaction')
            positions[txid] = (height, h, index)
    require(parent==end['hash'], 'wrong end')
    return positions


def _tracked(old, new):
    # A proposal, delegated account or stored authorization has other ways
    # to execute. A normal EOA nonce observation cannot clear it.
    return {who for who, row in old.items()
            if row['kind']==new[who]['kind']=='eoa' and
            any(op['source']=='pending' and op['kind']=='call' and op['nonce'] is not None
                for op in row['operations'])}


def _event_order(changes, positions):
    """Block membership alone can miss a reversal of two authority actions."""
    events = set()
    previous = (-1,-1)
    last_log = -1
    for event in changes:
        txid = event['transaction']
        require(txid in positions, 'authority transaction missing')
        height, _, index = positions[txid]
        log = queue.uint(event['log'],64)
        require(height==event['block'] and previous<=(height,index) and
                (height!=previous[0] or last_log<log), 'authority event order')
        events.add(txid)
        previous,last_log = (height,index),log
    return events


def _mined(history, config, old, new, tracked, changes):
    docs._keys(history, ('schema','chain_id','genesis_hash','before','after','blocks','transactions'))
    require(queue.uint(history['schema'])==1 and all(
        docs.canonical(history[k])==docs.canonical(config[k])
        for k in ('chain_id','genesis_hash','before','after')), 'capture identity')
    positions = _headers(history['blocks'], config['before'], config['after'])
    events = _event_order(changes,positions)
    # Bind every ordinary EOA nonce in this interval, in canonical order.
    expected = {who:queue.uint(old[who]['next_nonce'],64) for who in tracked}
    rows = history['transactions']
    require(type(rows) is list and len(rows)<=queue.MAX_OPERATIONS, 'transaction count')
    result = {}
    previous = (-1,-1)
    for row in rows:
        docs._keys(row, ('transaction','receipt'))
        tx, receipt = row['transaction'], row['receipt']
        common = ('from','to','blockNumber','blockHash','transactionIndex','type')
        docs._keys(tx, (*common,'hash','nonce','value','input','chainId'))
        docs._keys(receipt, (*common,'transactionHash','status','log_count'))
        txid = _hash(tx['hash'])
        require(txid in positions and receipt['transactionHash']==txid and
                all(tx[k]==receipt[k] for k in common), 'wrong receipt')
        height, block, index = positions[txid]
        require(tx['blockHash']==block and tx['blockNumber']==hex(height) and
                tx['transactionIndex']==hex(index) and previous<(height,index), 'transaction order')
        previous = height,index
        who, nonce = address(tx['from']), _quantity(tx['nonce'])
        require(who in tracked and tx['from']==who and expected[who]==nonce and
                _quantity(tx['chainId'])==config['chain_id'] and tx['type'] in ('0x0','0x2'),
                'transaction identity')
        expected[who]+=1
        require(address(tx['to'])==tx['to'] and type(tx['input']) is str and
                re.fullmatch('0x(?:[a-f0-9]{2}){0,4096}', tx['input']), 'direct call')
        _quantity(tx['value'],256)
        require(receipt['status'] in ('0x0','0x1'), 'receipt fields')
        logs = queue.uint(receipt['log_count'],32)
        ok = receipt['status']=='0x1'
        if not ok:
            require(not logs and txid not in events, 'reverted events')
        empty = tx['to']==who and tx['input']=='0x' and tx['value']=='0x0'
        if empty:
            require(not logs and txid not in events, 'unexpected self-transfer effects')
        result[who,nonce] = (tx,ok,empty)
    require(all(n==queue.uint(new[who]['next_nonce'],64) for who,n in expected.items()), 'missing nonce')
    return result


def compare(before, before_sha256, after, after_sha256, capture):
    first, earlier, old, prior = _bundle(before, before_sha256)
    second, later, new, current = _bundle(after, after_sha256)
    require(all(first[k]==second[k] for k in ('chain_id','genesis_hash','contracts'))
            and first['after']==second['before'] and
            second['minimum_confirmations']>=first['minimum_confirmations'] and
            docs.canonical(earlier['after'])==docs.canonical(later['before']), 'handover discontinuity')
    require(old.keys()<=new.keys(), 'missing previous wallet')
    raw = _read(capture,MAX_BYTES)
    tracked = _tracked(old,new)
    mined = _mined(docs.decode(raw,MAX_BYTES),second,old,new,tracked,later['changes'])
    flags = set(current['attention'])
    if not prior['operations']:
        flags.add('no_prior_operation_to_reconcile')
    if set(mined)-{(item['wallet'],item['nonce']) for item in prior['operations']}:
        flags.add('other_nonce_activity')
    if prior['authority_attention']:
        flags.add('earlier_authority_warning')
    if prior['additional_nominees']:
        flags.add('incomplete_previous_nominees')
    for who in old:
        if old[who]['kind']!=new[who]['kind'] or (
                who not in tracked and old[who]['next_nonce']!=new[who]['next_nonce']):
            flags.add('wallet_identity_or_nonce_changed')
    rows = []
    for item in prior['operations']:
        who, index, nonce = item['wallet'],item['index'],item['nonce']
        op = old[who]['operations'][index]
        match = mined.get((who,nonce))
        status = 'needs_independent_review'
        txid = None
        if match and op['source']=='pending' and item['action']!='manual_review':
            tx,ok,empty = match
            txid = tx['hash']
            if empty and ok:
                status = 'nonce_used_by_empty_self_transfer'
            elif (tx['to']==address(op['to']) and tx['input']==op['data'].lower()
                  and int(tx['value'],16)==op['value_wei']):
                status = 'matching_call_succeeded' if ok else 'matching_call_reverted'
            else:
                status = 'different_call_at_nonce'
        if status!='nonce_used_by_empty_self_transfer':
            flags.add('check_previous_operation')
        rows.append(dict(wallet=who,index=index,action=item['action'],nonce=nonce,
                         transaction=txid,outcome=status))
    return dict(schema=1,kind='authority_queue_receipts',previous_review_sha256=before_sha256,
                current_review_sha256=after_sha256,capture_sha256=docs.digest(raw),
                compared_transactions=len(mined),outcomes=rows,attention=sorted(flags),
                completeness_verified=False,signer_control_verified=False,
                finality_verified=False,ready_for_submission=False,production_approved=False)
