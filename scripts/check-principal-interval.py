"""Compare two reviewed Ready inventories with independent offline direct payout history."""
from __future__ import annotations

import argparse
from collections import Counter
import json
from pathlib import Path
import re
import runpy

# Use the exact same event, amount, selection and rounding rules as the live reader.
R = runpy.run_path(str(Path(__file__).with_name('reconcile-principal.py')))
check, address, quantity, offline = (R[k] for k in ('check', 'address', 'rpc_quantity', 'offline'))
from zzz_ops.manual_lp_review import digest, integer

MAX_BLOCKS = 128
MAX_TRANSACTIONS = 4096
MAX_FILES_BYTES = 16 << 20
IDENTITY = ('chain', 'migration', 'zzz', 'projection_sha256', 'source_sha256')


def canonical_hash(s):
    check(R['rpc_hash'](s, 'hash') == s, 'hash_format')
    return s


def inventory(report):
    """Recheck the accounting fields used here. Both inputs must already be reviewed."""
    check(type(report['schema']) is int and report['schema'] == 2 and
          report['kind'] in ('principal_inventory', 'principal_reconciliation') and
          report['ready_for_submission'] is False and
          report['receipt_scope'] == 'supplied_direct_distributions_and_owner_claims_only' and
          report['columns'] == ['mint_ordinal','token_id','current_owner','bucket_index',
                                'shares','eth_wei','zzz_raw','status'] and
          report['outcome_columns'] == ['mint_ordinal','event','recipient_at_payment'],
          'report_profile')
    check(type(report['chain']) is int and report['chain'] > 0 and
          address(report['migration']) == report['migration'] and
          address(report['zzz']) == report['zzz'] != report['migration'] and
          all(re.fullmatch('[a-f0-9]{64}', report[k]) for k in IDENTITY[-2:]), 'report_identity')
    anchor = report['block']
    canonical_hash(anchor['hash'])
    check(all(type(anchor[k]) is int and 0 <= anchor[k] < 2**63 for k in ('number', 'timestamp')),
          'anchor')
    terminal, backing = report['terminal'], report['backing']
    canonical_hash(terminal['review_hash'])
    buckets = terminal['settlement_buckets']
    count = terminal['minted_count']
    check(type(count) is int and 1 <= count <= R['ex'].MAX_NFTS and
          type(terminal['allocation_cursor']) is int and terminal['allocation_cursor'] == count+1 and
          type(terminal['remaining_buckets']) is int and terminal['remaining_buckets'] == 0 and
          type(buckets) is list and 1 <= len(buckets) <= R['ex'].MAX_BUCKETS and
          len({integer(b['bucket'], positive=True) for b in buckets}) == len(buckets), 'ready_inventory')
    for b in buckets:
        check(b['closed'] is True and integer(b['total_shares'], positive=True) and
              b['allocated_shares'] == b['total_shares'] and
              b['allocated_eth'] == b['eth_amount'] and b['allocated_zzz'] == b['zzz_amount'],
              'incomplete_bucket')
        integer(b['eth_amount'])
        integer(b['zzz_amount'])
    check(backing['prefunds_excluded_from_allocations'] is True and
          integer(backing['native_balance_wei']) >= integer(terminal['remaining_eth']) and
          integer(backing['zzz_balance_raw']) >= integer(terminal['remaining_zzz']), 'shortfall')
    rights = {}
    check(type(report['positions']) is list and len(report['positions']) == count, 'positions')
    for ordinal, token, owner, slot, shares, eth, zzz, status in report['positions']:
        n = integer(token, positive=True)
        weight = integer(shares)
        amounts = [integer(eth), integer(zzz)]
        check(type(ordinal) is int and n not in rights and address(owner) == owner and
              (type(slot) is int and 0 <= slot < len(buckets) if weight else slot is None) and
              (status in ('paid', 'unpaid') if any(amounts) else status == 'zero'), 'position')
        rights[n] = dict(ordinal=ordinal, amounts=amounts, shares=weight, status=status,
                         bucket=int(buckets[slot]['bucket']) if weight else 0)
    R['reconcile_units'](terminal, rights)
    check(digest(report['totals']) == digest(dict(Counter(r['status'] for r in rights.values()))), 'totals')
    return rights


def anchored(item, block, index, txid):
    check(item['blockHash'] == block['hash'] and item['blockNumber'] == block['number'] and
          item['transactionIndex'] == hex(index) and item['transactionHash'] == txid, 'receipt_anchor')


def outcomes(tx, receipt, state, final, target):
    """Replay only successful direct calls. Validate skipped IDs using state at this call."""
    data = tx['input']
    claim = None
    if data.startswith(R['CLAIM']):
        check(re.fullmatch(R['CLAIM']+'[0-9a-f]{64}0{24}[0-9a-f]{40}', data), 'claim_input')
        ids = [int(data[10:74], 16)]
        claim = (tx['from'], address('0x'+data[-40:]))
        check(claim[1] != target, 'claim_target')
    else:
        ids = R['decode_selection'](data)
    check(all(n in state for n in ids), 'unknown_token')
    decoded = [R['decoder'](log, final, claim) for log in receipt]
    # Every owed ID reached emits exactly one result, until the gas guard stops a suffix.
    owed = [n for n in ids if state[n]['status'] == 'unpaid']
    check([n for n, _, _ in decoded] == owed[:len(decoded)], 'impossible_payment_sequence')
    if claim:
        check(len(decoded) == 1 and decoded[0][1] == 'paid', 'claim_missing_payment')
    events = {}
    for n, kind, recipient in decoded:
        if kind == 'paid':
            state[n]['status'] = 'paid'
        events[n] = kind, recipient
    return dict(transaction=tx['hash'], block=quantity(tx['blockNumber'], 'height'),
                block_hash=tx['blockHash'], index=quantity(tx['transactionIndex'], 'index'),
                sender=tx['from'], operation='owner_claim' if claim else 'distribution',
                outcomes=[[state[n]['ordinal'], *events.get(n, ('no_event', None))] for n in ids])


def check_interval(before, after, load, reverted=()):
    state, final = inventory(before), inventory(after)
    first, end = before['block'], after['block']
    check(all(before[k] == after[k] for k in IDENTITY) and
          all(before['terminal'][k] == after['terminal'][k] for k in ('review_hash', 'settlement_buckets')) and
          1 <= end['number'] - first['number'] <= MAX_BLOCKS, 'interval_identity')
    check(list(state) == list(final) and all(
        all(state[n][k] == final[n][k] for k in ('ordinal', 'shares', 'amounts', 'bucket'))
        for n in state), 'allocation_changed')
    supplied = after['receipts']
    check(type(supplied) is list and len(supplied)+len(reverted) <= R['MAX_RECEIPTS'], 'receipt_limit')
    missing = {canonical_hash(row['transaction']): row for row in supplied}
    failed = {canonical_hash(h) for h in reverted}
    check(len(missing) == len(supplied) and len(failed) == len(reverted) and not failed.intersection(missing),
          'duplicate_receipt')
    target, parent, stamp = before['migration'], first['hash'], first['timestamp']
    blocks, transactions = {parent}, set()
    counts = Counter()
    for height in range(first['number']+1, end['number']+1):
        block, header, logs = (load(f'{height}.{kind}.json') for kind in ('block','header','logs'))
        h = canonical_hash(block['hash'])
        check(block['number'] == hex(height) and block['parentHash'] == parent and h not in blocks and
              quantity(block['timestamp'], 'timestamp') >= stamp and
              all(block[k] == header[k] for k in ('number', 'hash', 'parentHash', 'timestamp')),
              'discontinuous_history')
        blocks.add(h)
        stamp, parent = int(block['timestamp'],16), h
        txs = block['transactions']
        check(type(txs) is list and len(transactions)+len(txs) <= MAX_TRANSACTIONS and
              [tx['hash'] for tx in txs] == header['transactions'], 'block_transactions')
        expected_logs, last = [], -1
        for i, tx in enumerate(txs):
            txid = canonical_hash(tx['hash'])
            check(txid not in transactions and tx['blockNumber'] == hex(height) and
                  tx['transactionIndex'] == hex(i) and tx['blockHash'] == h and
                  (tx['to'] is None or re.fullmatch('0x[0-9a-f]{40}', tx['to'])), 'transaction_binding')
            transactions.add(txid)
            if tx['to'] != target:
                continue
            check(re.fullmatch('0x(?:[0-9a-f]{2})*', tx['input']), 'input_format')
            if tx['input'][:10] not in (R['SELECTOR'], R['CLAIM']):
                continue
            check(txid in missing or txid in failed, 'omitted_direct_call')
            rec = load(txid+'.json')
            anchored(rec, block, i, txid)
            check(rec['to'] == target and rec['from'] == tx['from'] == address(tx['from']) and
                  quantity(tx['chainId'], 'chain') == before['chain'] and type(rec['logs']) is list,
                  'receipt_identity')
            if txid in failed:
                check(rec['status'] == '0x0' and not rec['logs'], 'invalid_revert')
                failed.remove(txid)
                continue
            check(rec['status'] == '0x1' and tx['value'] == '0x0', 'unsuccessful_direct_call')
            selected = []
            for log in rec['logs']:
                check(re.fullmatch('0x[0-9a-f]{40}', log['address']), 'log_address')
                if log['address'] != target:
                    continue
                anchored(log, block, i, txid)
                index = quantity(log['logIndex'], 'log index')
                check(log['removed'] is False and index > last, 'event_order')
                last = index
                selected.append(log)
            expected_logs.extend(selected)
            row = outcomes(tx, selected, state, final, target)
            check(digest(row) == digest(missing.pop(txid)), 'receipt_mismatch')
            counts[row['operation']] += 1
            counts.update(kind for _, kind, _ in row['outcomes'])
        check(type(logs) is list and len(logs) == len(expected_logs), 'unmatched_payment_logs')
        fields = ('blockHash','blockNumber','transactionIndex','transactionHash','logIndex',
                  'address','topics','data')
        for actual, expected in zip(logs, expected_logs):
            check(actual['removed'] is False and all(actual[k] == expected[k] for k in fields),
                  'inconsistent_payment_logs')
    check(parent == end['hash'] and stamp == end['timestamp'], 'wrong_end_anchor')
    check(not missing and not failed, 'unmatched_receipt')
    check(state == final, 'unexplained_ledger_change')
    return dict(kind='offline_direct_payout_interval', ready_for_submission=False,
                before_sha256=digest(before), after_sha256=digest(after),
                blocks=len(blocks)-1, transactions=len(transactions), reviewed_reverts=len(reverted),
                direct_outcomes=dict(counts), outstanding=after['totals'].get('unpaid',0))


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    for name in ('before','after','history'):
        parser.add_argument('--'+name, type=Path, required=True)
    parser.add_argument('--reverted', action='append', default=[], metavar='HASH')
    args = parser.parse_args()
    remaining = MAX_FILES_BYTES
    captures = {}

    def load(path):
        nonlocal remaining
        limit = min(remaining, offline.MAX_ARTIFACT)
        check(path.is_file() and not path.is_symlink(), 'missing_capture')
        with path.open('rb') as stream:
            data = stream.read(limit+1)
        remaining -= len(data)
        return offline.decode(data,limit)

    def capture(name):
        body = load(args.history/name)
        captures[name] = digest(body)
        return body

    try:
        report = check_interval(load(args.before), load(args.after), capture, args.reverted)
        report['history_sha256'] = digest(captures)
    except Exception as exc:
        reason = exc.code if isinstance(exc, R['ManagementBlocked']) else 'invalid_or_incomplete_capture'
        print(json.dumps(dict(ready_for_submission=False, blocked=reason)))
        return 2
    print(json.dumps(report, sort_keys=True))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
