"""Read-only V12 relay reconciliation after a crash. Never signs, sends or clears an intent.

Before and after are grouped.py snapshots at review and at the receipt block.
Supply --tx-hash from independent submission records. Keep originals immutable.
All files are private JSON. Hex is lowercase with 0x. Outside RPC objects use
unsigned decimal integers (base units) and fixed-width hashes and addresses.

--intent (64 KiB) is the separately preserved pre-submission review:
  dimensions (grouped.py's five-key object), max_rows, max_legs, snapshot_sha256
  (all four from grouped.py), before_number, source_coordinator,
  destination_coordinator, relay, sender, nonce, records, legs.
  records: frozen canonicalExport bytes in exact page order for pages, else [].
  legs: ordered [index,asset,amount,source_holder,destination_holder,
  source_balance,destination_balance] rows for backing, else []. Use actual
  holders, including parent ledgers, and reconcile both canonicalBacking reads.

--evidence (256 KiB) has exactly transaction, receipt, canonical, balances:
  transaction and receipt: unmodified fields from hash lookups for a direct
  zero-value call. Preserve all logs, including transaction and block metadata.
  canonical: chain_id, before_number, before_hash, receipt_number, receipt_hash
  (block hash), finalized_number, finalized_hash, independently re-read on one
  canonical chain under the reviewed finality policy.
  balances: ordered [index,asset,source_holder,destination_holder,source_balance,
  destination_balance] after each selected leg at the receipt block. Else [].

Check trusted sources, ancestry/finality, addresses, runtime pins, escrow, and
asset evidence independently. Files alone cannot authenticate them. A competing
advance, even on a different slot, requires separate reconciliation. No next
action is emitted. Exit 0 = matching success, 2 = matched revert, 1 = unresolved.
"""
import argparse
from copy import deepcopy
import json
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import grouped
from remaining import committed_root, hexword, keccak256, load_progress, need, prefix_bytes, uint, unique


def exact(obj, keys):
    need(type(obj) is dict and set(obj) == set(keys.split()), 'Unexpected fields')


def word(n):
    return n.to_bytes(32, 'big')


def raw(value):
    return bytes.fromhex(value[2:])


def encode(value):
    return '0x' + value.hex()


def quantity(n):
    need(type(n) is str and re.fullmatch('0x(0|[1-9a-f][0-9a-f]{0,63})', n), 'Bad RPC quantity')
    return int(n, 16)


def calldata(g):
    if g['method'] == 'pages':
        sig = b'pages(bytes32,bool,uint8,uint256,uint256,bytes32)'
        args = (word(g['importing']) + word(g['slot']) + word(g['cursor']) +
                word(g['stop']) + raw(g['expectedPrefix']))
    else:
        sig = b'backing(bytes32,bool,uint8,uint256[],bytes32)'
        args = (word(g['returning']) + word(g['slot']) + word(160) + raw(g['expectedStateRoot']) +
                word(len(g['indices'])) + b''.join(map(word, g['indices'])))
    return encode(keccak256(sig)[:4] + raw(g['id']) + args)


def verify_receipt(before, intent, after, evidence, tx_hash, g):
    exact(evidence, 'canonical transaction receipt balances')
    c, tx, rc = (evidence[k] for k in ('canonical', 'transaction', 'receipt'))
    exact(c, 'chain_id before_number before_hash receipt_number receipt_hash finalized_number finalized_hash')
    need(all(uint(c[k]) for k in ('chain_id','before_number','receipt_number','finalized_number'))
         and uint(intent['before_number']) and c['before_number'] == intent['before_number']
         and c['chain_id'] == before['chain_id'] and c['before_hash'] == before['block_hash']
         and c['receipt_hash'] == after['block_hash'] and c['receipt_hash'] != c['before_hash']
         and hexword(c['finalized_hash']) and c['finalized_hash'] != c['before_hash']
         and c['before_number'] < c['receipt_number'] <= c['finalized_number']
         and (c['receipt_number'] == c['finalized_number']) == (c['receipt_hash'] == c['finalized_hash']),
         'Canonical or finality evidence disagrees')
    need(type(tx) is dict and type(rc) is dict and hexword(tx_hash) and tx['hash'] == tx_hash
         and uint(intent['nonce']) and quantity(tx['nonce']) == intent['nonce']
         and quantity(tx['chainId']) == c['chain_id'] and quantity(tx['value']) == 0
         and tx['input'] == calldata(g), 'Transaction or receipt missing or different')
    for item in (tx, rc):
        need(item['from'] == intent['sender'] and item['to'] == intent['relay']
             and item['blockHash'] == c['receipt_hash'] and quantity(item['blockNumber']) == c['receipt_number'],
             'Different sender, target or block')
    need(rc['transactionHash'] == tx_hash and quantity(tx['transactionIndex']) == quantity(rc['transactionIndex'])
         and rc['status'] in ('0x0','0x1') and type(rc['logs']) is list, 'Incomplete receipt')
    logs = []
    last = -1
    for log in rc['logs']:
        index = quantity(log['logIndex'])
        need(log['removed'] is False and index > last and hexword(log['address'],20)
             and all(log[k] == rc[k] for k in ('transactionHash','blockHash','blockNumber','transactionIndex')),
             'Detached or unordered log')
        last = index
        if log['address'] in (intent['source_coordinator'], intent['destination_coordinator']):
            logs.append((log['address'], log['topics'], log['data']))
    success = rc['status'] == '0x1'
    need(success or not rc['logs'], 'Logs on revert')
    return success, logs


def page_effect(g, intent, proof, expected, success, emit):
    slot, importing = g['slot'], g['importing']
    peer = expected['destination' if importing else 'source']
    records = intent['records']
    need(type(records) is list and len(records) == g['stop']-g['cursor']
         and intent['legs'] == proof['balances'] == [], 'Missing expected records')
    prefix = raw(g['expectedPrefix'])
    dims = [intent['dimensions'][k] for k in ('minted','buckets','aliases','royalty_currencies','base_bytes')]
    offsets = peer['cursor'].copy()
    prior = prefix_bytes(offsets,*dims)[slot]
    for row, record in enumerate(records,g['cursor']):
        need(type(record) is str and re.fullmatch('0x[0-9a-f]+',record)
             and (len(record)-2)%64 == 0, 'Invalid frozen record')
        body = raw(record)
        offsets[slot] = row + 1
        end = prefix_bytes(offsets,*dims)[slot]
        need(len(body)==end-prior,'Unexpected canonical width')
        prior = end
        prefix = keccak256(raw(g['id']) + word(slot) + word(row) + prefix + keccak256(body))
        if importing:
            emit('destination', b'RecordImported(bytes32,uint8,uint256)', row)
        else:
            emit('source', b'RecordExported(bytes32,uint8,uint256,bytes)',row,word(32)+word(len(body))+body)
    if success:
        peer['cursor'][slot] = g['stop']
        peer['roots'][slot] = encode(prefix)
        if not importing and peer['cursor'] == peer['record_count']:
            peer['state_root'] = committed_root(peer)
            emit('source', b'SnapshotCommitted(bytes32,bytes32)', None,raw(peer['state_root']))


def backing_effect(g, intent, proof, expected, success, emit):
    slot, undo = g['slot'], g['returning']
    rows, balances = intent['legs'], proof['balances']
    need(intent['records'] == [] and type(rows) is list and type(balances) is list
         and len(rows) == len(balances) == len(g['indices']), 'Missing backing evidence')
    assets = set()
    for i, row, post in zip(g['indices'],rows,balances,strict=True):
        index, asset, amount, src, dst, x, y = row
        need(uint(index) and index==i and uint(amount) and uint(x) and uint(y)
             and hexword(asset,20,nonzero=False) and asset not in assets and hexword(src,20) and hexword(dst,20)
             and src!=dst and type(post) is list and len(post)==6 and all(uint(post[j]) for j in (0,4,5)),
             'Bad backing leg')
        assets.add(asset)
        delta = (amount if undo else -amount) if success else 0
        need(post == [i,asset,src,dst,x+delta,y-delta], 'Both balance deltas must match')
        if not success:
            continue
        incoming = expected['destination']['incoming_funded']
        if undo:
            expected['source']['returned'].append([slot,i])
            incoming.remove([slot,i])
            emit('source', b'BackingReturned(bytes32,uint8,uint256)',i)
        else:
            expected['source']['funded'].append([slot,i])
            incoming.append([slot,i])
            emit('source', b'BackingTransferred(bytes32,uint8,uint256,address,uint256)',i,
                 bytes(12)+raw(asset)+word(amount))


def reconcile(before, intent, after, evidence, tx_hash):
    exact(intent, 'dimensions max_rows max_legs snapshot_sha256 before_number source_coordinator '
                  'destination_coordinator relay sender nonce records legs')
    dims = intent['dimensions']
    exact(dims,'minted buckets aliases royalty_currencies base_bytes')
    opts = dict(max_rows=intent['max_rows'], max_legs=intent['max_legs'])
    plan = grouped.grouped(**dims, **opts, progress=before)
    current = grouped.grouped(**dims, **opts, progress=after)
    g = plan['next_group']
    need(g and intent['snapshot_sha256'] == plan['snapshot_sha256'], 'Wrong review or control stage')
    roles = [intent[k] for k in ('relay','source_coordinator','destination_coordinator','sender')]
    roles.extend(before[k]['controller'] for k in ('source','destination'))
    need(all(hexword(x,20) for x in roles) and len(set(roles)) == len(roles), 'Invalid identities')
    success, logs = verify_receipt(before['source'],intent,after['source'],evidence,tx_hash,g)
    expected, events = deepcopy(before), []
    for peer in expected.values():
        peer['block_hash'] = after['source']['block_hash']

    def emit(side, signature, index, data=b''):
        topics = [encode(keccak256(signature)),g['id']]
        if index is not None:
            topics.extend([encode(word(g['slot'])),encode(word(index))])
        events.append((intent[side+'_coordinator'],topics,encode(data)))

    effect = page_effect if g['method']=='pages' else backing_effect
    effect(g,intent,evidence,expected,success,emit)
    need(logs == (events if success else []), 'Coordinator events disagree')
    actual = deepcopy(after)
    for obj in (expected,actual):
        for side,key in (('source','funded'),('source','returned'),('destination','incoming_funded')):
            obj[side][key].sort()
    need(actual == expected, 'Unexpected or competing progress')
    return dict(result='matching_success' if success else 'matching_revert',
                stage=plan['stage'], confirmed_snapshot_sha256=current['snapshot_sha256'],
                ready_for_submission=False, production_approved=False)


def main():
    parser = argparse.ArgumentParser(description='Offline check of one saved relay group',allow_abbrev=False)
    for key in ('before','intent','after','evidence'):
        parser.add_argument('--'+key,type=Path,required=True)
    parser.add_argument('--tx-hash', required=True)
    args = parser.parse_args()
    try:
        grouped.verify_inputs()
        need(args.evidence.is_file() and not args.evidence.is_symlink(), 'Invalid file')
        with args.evidence.open('rb') as f:
            data = f.read(262145)
        need(len(data)<=262144, 'Evidence too large')
        evidence = json.loads(data.decode('utf-8'),object_pairs_hook=unique)
        result = reconcile(load_progress(args.before),load_progress(args.intent),
                           load_progress(args.after),evidence,args.tx_hash)
    except (ValueError,TypeError,OSError,KeyError,AttributeError,RecursionError,OverflowError):
        print('Unresolved relay. Preserve the review and reconcile independently.',file=sys.stderr)
        return 1
    print(json.dumps(result,sort_keys=True))
    return 0 if result['result']=='matching_success' else 2


if __name__ == '__main__':
    sys.exit(main())
