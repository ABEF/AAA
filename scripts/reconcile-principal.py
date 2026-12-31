"""Reconcile a complete PoPL terminal exit. No signing, sending or journal writes."""
from __future__ import annotations

import argparse
from collections import Counter
import json
import os
from pathlib import Path
import re
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from frontend_api.fixed_artwork import verify_id
from frontend_api.service import Projection
from keeper.monitor import rpc_hash, rpc_quantity
from zzz_ops import management_exit as ex, operator_review as offline
from zzz_ops.abi import address, keccak256
from zzz_ops.principal_page import PrincipalPage
from zzz_ops.management_base import ManagementBlocked, ManagementReader
from zzz_ops.management_review import MAX_CALLS, MAX_SECONDS
from zzz_ops.manual_lp_review import digest, validate_catalog_projection, validate_policy, write_exclusive
from zzz_ops.work_budget import Budget, expire_at, request_scope


def check(ok, code):
    if not ok:
        raise ManagementBlocked(code, 'Terminal reconciliation stopped')


def signature(text):
    return '0x' + keccak256(text.encode()).hex()


PAID = signature('PrincipalPaid(uint256,address,address,uint256,uint256)')
DEFERRED = signature('PrincipalDeferred(uint256)')
SELECTOR = signature('distributePrincipal(uint256[])')[:10]
CLAIM = signature('claimPrincipal(uint256,address)')[:10]
ACCEPTED = signature('GovernanceAccepted(address,address)')
MAX_RECEIPTS = 32


def decode_selection(data):
    check(isinstance(data, str) and data.startswith(SELECTOR) and
          202 <= len(data) <= 10 + 64*(2 + ex.MAX_BATCH) and
          (len(data)-10) % 64 == 0 and re.fullmatch('0x[0-9a-f]+', data), 'distribution_input')
    words = [int(data[i:i+64], 16) for i in range(10, len(data), 64)]
    check(words[:2] == [32, len(words)-2], 'distribution_layout')
    return ex.validate('distribute_principal', {'nft_ids': [str(n) for n in words[2:]]})['nft_ids']


def distribution_sender(p, header, canonical, index, current):
    """Check direct authority at the call, including rotation elsewhere in its block."""
    controller = p.contracts['access']
    block = dict(blockHash=canonical['hash'], requireCanonical=True)
    p._code(controller.address, controller.code_hash, block)
    final = p._addr('access', 'governance()', block=block)
    if canonical['hash'] == header['hash']:
        check(final == current, 'inconsistent_governance')
    check(p._uint('access', 'canConfigure(address)', final, block=block) == 1, 'historical_authority')
    changes = p.rpc.call('eth_getLogs', [dict(blockHash=canonical['hash'], address=controller.address,
                                             topics=[ACCEPTED])])
    check(type(changes) is list, 'authority_history')
    sender = final
    if changes:
        # Access emits both indexed addresses on every acceptance. Follow the
        # parent state forward and require the complete chain to meet the end state.
        parent = dict(blockHash=rpc_hash(canonical['parentHash'], 'parent'), requireCanonical=True)
        previous = sender = p._addr('access', 'governance()', block=parent)
        last_index = last_pos = -1
        for log in changes:
            i = rpc_quantity(log['transactionIndex'], 'transaction index')
            pos = rpc_quantity(log['logIndex'], 'log index')
            topics = log['topics']
            check(log['removed'] is False and log['address'] == controller.address and
                  log['blockHash'] == canonical['hash'] and log['blockNumber'] == canonical['number'] and
                  last_index <= i < len(canonical['transactions']) and last_pos < pos and i != index and
                  rpc_hash(log['transactionHash'], 'handover') == canonical['transactions'][i] and
                  type(topics) is list and len(topics) == 3 and topics[0] == ACCEPTED and log['data'] == '0x',
                  'authority_history')
            before, after = [rpc_hash(v, 'authority') for v in topics[1:]]
            check(int(before, 16) == int(previous, 16) and before != after and int(after, 16) < 1 << 160,
                  'authority_transition')
            previous = '0x' + after[-40:]
            if i < index:
                sender = previous
            last_index, last_pos = i, pos
        check(previous == final, 'authority_endpoint')
    check(p.rpc.call('eth_getCode', [sender, block]) == '0x', 'historical_wallet_envelope')
    return sender


def decoder(log, rights, owner_claim=None):
    topics = log['topics']
    data = log['data']
    check(type(topics) is list and len(topics) in (2, 4), 'event_structure')
    event, raw_id, *addresses = [rpc_hash(x, 'event topic') for x in topics]
    token = int(raw_id, 16)
    check(token in rights, 'unknown_event_token')
    row = rights[token]
    check(row['status'] != 'zero', 'unexpected_zero_payment')
    if event == DEFERRED:
        check(not addresses and data == '0x', 'deferred_payload')
        return token, 'deferred', None
    check(event == PAID and len(addresses) == 2 and all(0 < int(a, 16) < 1 << 160 for a in addresses),
          'payout_recipient')
    owner, recipient = ['0x'+a[-40:] for a in addresses]
    check((owner, recipient) == owner_claim if owner_claim else owner == recipient, 'payout_recipient')
    check(row['status'] == 'paid' and data == '0x' + ''.join(f'{a:064x}' for a in row['amounts']),
          'payout_amount')
    return token, 'paid', recipient


def receipt(p, header, target, governance, txid, rights, *, owner_claim=False):
    call = p.rpc.call
    tx = call('eth_getTransactionByHash', [txid])
    rec = call('eth_getTransactionReceipt', [txid])
    check(isinstance(tx, dict) and isinstance(rec, dict), 'receipt_unavailable')
    check(tx['hash'] == rec['transactionHash'] == txid and
          rpc_quantity(rec['status'], 'status') == 1 and
          tx['from'] == rec['from'] == address(tx['from']) and tx['to'] == rec['to'] == target and
          rpc_quantity(tx['value'], 'value') == 0 and
          rpc_quantity(tx['chainId'], 'chain') == p.chain, 'distribution_identity')
    height = rpc_quantity(rec['blockNumber'], 'receipt block')
    index = rpc_quantity(rec['transactionIndex'], 'transaction index')
    block = rpc_hash(rec['blockHash'], 'receipt hash')
    check(p.start <= height <= header['number'] and tx['blockHash'] == block and
          tx['blockNumber'] == rec['blockNumber'] and tx['transactionIndex'] == rec['transactionIndex'],
          'distribution_anchor')
    canonical = call('eth_getBlockByNumber', [hex(height), False])
    check((height != header['number'] or header['hash'] == block) and
          canonical['hash'] == block and canonical['number'] == rec['blockNumber'] and
          type(canonical['transactions']) is list and index < len(canonical['transactions']) and
          canonical['transactions'][index] == txid, 'distribution_not_canonical')
    migration = p.contracts['principal_exit']
    check(migration.address == target, 'migration_identity')
    at = dict(blockHash=block, requireCanonical=True)
    p._code(target, migration.code_hash, at)
    claim = None
    if owner_claim:
        raw = tx['input']
        check(isinstance(raw, str) and re.fullmatch(CLAIM + '[0-9a-f]{64}0{24}[0-9a-f]{40}', raw),
              'owner_claim_input')
        ids = [int(raw[10:74], 16)]
        claim = (tx['from'], address('0x'+raw[-40:]))
        check(claim[1] != target and call('eth_getCode', [claim[0], at]) == '0x', 'owner_claim_envelope')
    else:
        ids = decode_selection(tx['input'])
        check(tx['from'] == distribution_sender(p, header, canonical, index, governance),
              'distribution_authority')
    check(all(n in rights for n in ids), 'unknown_selection')
    # Match the canonical filter independently. Ignore vendor-specific auxiliary fields.
    logs = call('eth_getLogs', [{'blockHash': block, 'address': target}])
    check(type(logs) is list and type(rec['logs']) is list, 'receipt_logs')

    def validate(items):
        result = []
        last = -1
        for log in items:
            pos = rpc_quantity(log['logIndex'], 'log index')
            check(log['removed'] is False and log['address'] == target and log['blockHash'] == block and
                  log['transactionHash'] == txid and log['blockNumber'] == rec['blockNumber'] and
                  log['transactionIndex'] == rec['transactionIndex'] and last < pos, 'event_anchor')
            result.append((pos, *decoder(log, rights, claim)))
            last = pos
        return result

    events = validate(l for l in rec['logs'] if l['address'] == target)
    check(events == validate(l for l in logs if l['transactionHash'] == txid), 'inconsistent_logs')
    reported = [e[1] for e in events]
    check([n for n in ids if n in reported] == reported, 'unexpected_payout_order')
    if owner_claim:
        check(len(events) == 1 and events[0][2] == 'paid', 'owner_claim_event')
    by_id = {n: (kind, who) for _, n, kind, who in events}
    # A missing log can mean already paid, zero value or a stop at the gas guard.
    # Only the anchored current ledger determines whether to propose a retry.
    return dict(transaction=txid, block=height, block_hash=block, index=index, sender=tx['from'],
                operation='owner_claim' if owner_claim else 'distribution',
                outcomes=[[rights[n]['ordinal'], *by_id.get(n, ('no_event', None))] for n in ids])


def read_ordinal(reader, base, ordinal, minted):
    token = reader.uint('nft', 'tokenAtOrdinal(uint256)', ordinal)
    check(token and reader.uint('nft', 'mintOrdinalOf(uint256)', token) == ordinal, 'mint_order')
    verify_id(base, token, ordinal, minted)
    owner = ex._owner(reader, token)
    shares = reader.uint('vault', 'sharesOf(uint256)', token)
    bucket = reader.uint('vault', 'nftBucket(uint256)', token)
    status = reader.uint('vault', 'nftStatus(uint256)', token)
    check(status == (5 if shares else reader.p.dormant_status) and bool(shares) == bool(bucket),
          'unexpected_position')
    principal = ex._principal(reader, token)
    check(principal['allocated'], 'incomplete_allocation')
    amounts = [int(principal[k]) for k in ('eth_amount', 'zzz_amount')]
    remaining = [int(x, 16) for x in reader.read('principal_exit', 'claimablePrincipal(uint256)', token, count=2)]
    check(remaining == ([0, 0] if principal['paid'] else amounts), 'claimable_disagreement')
    state = 'paid' if principal['paid'] else 'unpaid' if any(amounts) else 'zero'
    return token, dict(ordinal=ordinal, owner=owner, shares=shares, bucket=bucket, amounts=amounts, status=state)


def reconcile_units(terminal, rights):
    buckets = {int(r['bucket']): r for r in terminal['settlement_buckets']}
    prior = dict.fromkeys(buckets, 0)
    left = [0, 0]
    check(len(rights) == terminal['minted_count'], 'incomplete_inventory')
    for ordinal, row in enumerate(rights.values(), 1):
        key, weight = row['bucket'], row['shares']
        check(row['ordinal'] == ordinal, 'mint_order_gap')
        if not weight:
            check(not key and not any(row['amounts']), 'dormant_allocation')
            continue
        check(key in buckets and prior[key] + weight <= int(buckets[key]['total_shares']), 'bucket_overflow')
        check(row['amounts'] == ex._allocation(buckets[key], prior[key], weight), 'incorrect_allocation')
        prior[key] += weight
        if row['status'] == 'unpaid':
            for i, amount in enumerate(row['amounts']):
                left[i] += amount
    check(all(prior[k] == int(buckets[k]['total_shares']) for k in buckets), 'incomplete_shares')
    check(left == [int(terminal[k]) for k in ('remaining_eth', 'remaining_zzz')], 'unpaid_mismatch')


def plan(rights, receipts):
    paid, deferred = set(), set()
    ordered = sorted(receipts, key=lambda x: (x['block'], x['index']))
    blocks, heights, slots = {}, {}, set()
    # Work backwards. An NFT still owed now, or seen paying/deferring later,
    # was owed at every earlier attempt. Gas can stop a suffix, never a hole.
    owed = {r['ordinal'] for r in rights.values() if r['status'] == 'unpaid'}
    for entry in reversed(ordered):
        slot = entry['block'], entry['index']
        check(slot not in slots and blocks.setdefault(slot[0], entry['block_hash']) == entry['block_hash']
              and heights.setdefault(entry['block_hash'], slot[0]) == slot[0],
              'conflicting_receipt_history')
        slots.add(slot)
        reached = False
        for ordinal, outcome, _ in reversed(entry['outcomes']):
            if outcome == 'no_event':
                check(not reached or ordinal not in owed, 'missing_payout_event')
            else:
                owed.add(ordinal)
                reached = True
    for entry in ordered:
        for ordinal, outcome, _ in entry['outcomes']:
            if outcome == 'no_event':
                continue
            check(ordinal not in paid, 'event_after_payment')
            (paid if outcome == 'paid' else deferred).add(ordinal)
    normal, isolated = [], []
    for token, row in rights.items():
        check(row['ordinal'] not in paid or row['status'] == 'paid', 'paid_conflict')
        if row['status'] == 'unpaid':
            if row['ordinal'] in deferred:
                isolated.append([str(token)])
            else:
                normal.append(str(token))
    return dict(standard=[normal[i:i+ex.MAX_BATCH] for i in range(0, len(normal), ex.MAX_BATCH)],
                previously_deferred=isolated)


def reconcile(config, policy, catalog, hashes, *, rpc=None, clock=time.time, batch_reads=False,
              owner_claims=(), inventory_only=False):
    check(type(batch_reads) is bool and type(inventory_only) is bool, 'invalid_read_mode')
    check(len(hashes) + len(owner_claims) <= MAX_RECEIPTS, 'receipt_list')
    transactions = (*hashes, *owner_claims)
    check(len(set(transactions)) == len(transactions) and
          all(rpc_hash(h, 'transaction') == h for h in transactions), 'receipt_list')
    check(isinstance(catalog, offline.FixedArtworkCatalog), 'expected_fixed_catalogue')
    gov, _ = validate_policy(policy, catalog)

    def page():
        return request_scope(Budget(seconds=MAX_SECONDS, calls=MAX_CALLS, posts=3072))

    with page():
        p = Projection(config, rpc=rpc, clock=clock)
        validate_catalog_projection(p, catalog)
        check((p.accounting_version, p.custody_version, p.fee_intake_version) == (7, 5, 1)
              and p.identity == policy['projection_sha256'] and p.max_age <= 120, 'projection_identity')
        extra = policy['extra_contracts']
        addresses = [t.address for t in p.contracts.values()] + [t['address'] for t in extra.values()]
        check(len(set(addresses)) == len(addresses), 'duplicate_role')
        header, _, block = p._snapshot()
        expiry = header['timestamp'] + p.max_age
        expire_at(expiry, clock)
        deadline = time.monotonic() + min(p.max_age, expiry-clock())
        reader = ManagementReader(p, extra, block)
        base = reader.ready_inventory(gov) if inventory_only else reader.base(gov, paused=None, phase=3)
        terminal, backing = ex._terminal(reader, 3, ex._asset(reader))
        target = reader.targets['principal_exit']
        minted = terminal['minted_count']
        p._finish(header)

    def renew():
        # Bound each page and retain the original absolute expiry across pages.
        expire_at(expiry, clock)
        expire_at(deadline, time.monotonic)
        check(p._snapshot_at(header['number'], header['hash'])[0] == header, 'anchor_changed')

    rights = {}
    for first in range(1, minted+1, ex.MAX_BATCH):
        with page():
            renew()
            end = min(first+ex.MAX_BATCH, minted+1)
            source = PrincipalPage(reader, header, first, end-first) if batch_reads else reader
            for ordinal in range(first, end):
                token, row = read_ordinal(source, base, ordinal, minted)
                check(token not in rights, 'duplicate_token')
                rights[token] = row
            if batch_reads:
                source.finish()
            p._finish(header)
    reconcile_units(terminal, rights)
    with page():
        renew()
        history = [receipt(p, header, target, gov, h, rights, owner_claim=h in owner_claims)
                   for h in transactions]
        groups = plan(rights, history)
        report = dict(schema=2, kind='principal_inventory' if inventory_only else 'principal_reconciliation',
                      ready_for_submission=False, wallet_scope=base['governance_wallet_scope'],
                      chain=p.chain, block=header, valid_until=expiry, governance=gov, migration=target,
                      zzz=base['fixed_zzz'], policy_sha256=digest(policy), projection_sha256=p.identity,
                      source_sha256=catalog.source_snapshot_sha256, terminal=terminal, backing=backing,
                      totals=dict(Counter(r['status'] for r in rights.values())),
                      columns=['mint_ordinal','token_id','current_owner','bucket_index','shares',
                               'eth_wei','zzz_raw','status'],
                      receipt_scope='supplied_direct_distributions_and_owner_claims_only',
                      outcome_columns=['mint_ordinal','event','recipient_at_payment'],
                      receipts=history)
        if not inventory_only:
            report['for_fresh_review'] = groups
        if batch_reads:
            report['principal_read_profile'] = 'static_page_1'
        index = {int(b['bucket']): i for i,b in enumerate(terminal['settlement_buckets'])}
        report['positions'] = [[r['ordinal'],str(n),r['owner'],index.get(r['bucket']),str(r['shares']),
                                *map(str,r['amounts']),r['status']] for n,r in rights.items()]
        p._finish(header)
        return report


def serialize(report):
    raw = json.dumps(report, separators=(',', ':'), sort_keys=True, allow_nan=False).encode() + b'\n'
    check(len(raw) <= offline.MAX_ARTIFACT, 'report_too_large')
    return raw


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    for name in ('fixed-artwork-source', 'read-config', 'policy', 'output'):
        parser.add_argument('--'+name, type=Path, required=True)
    parser.add_argument('--batch-reads', action='store_true', help='Use the pinned static page reader')
    parser.add_argument('--batch', action='append', default=[], metavar='TRANSACTION_HASH')
    parser.add_argument('--owner-claim', action='append', default=[], metavar='TRANSACTION_HASH',
                        help='Direct claimPrincipal receipt, counted within the shared 32-hash limit')
    parser.add_argument('--inventory-only', action='store_true',
                        help='Ready ledger only, including contract governance. Never suggest next batches.')
    args = parser.parse_args()
    try:
        check(not os.path.lexists(args.output), 'existing_output')
        catalog = offline.FixedArtworkCatalog(args.fixed_artwork_source, guarded_only=True)
        report = reconcile(offline.load(args.read_config), offline.load(args.policy), catalog, args.batch,
                           batch_reads=args.batch_reads, owner_claims=args.owner_claim,
                           inventory_only=args.inventory_only)
        raw = serialize(report)
        check(time.time() < report['valid_until'], 'expired_snapshot')
        write_exclusive(args.output, raw)
    except Exception as exc:
        # Never include provider exceptions, configuration values or request bodies.
        code = exc.code if isinstance(exc, ManagementBlocked) else 'invalid_input_or_incomplete_read'
        print(json.dumps(dict(ready_for_submission=False, error=code)), file=sys.stderr)
        return 1
    print(json.dumps(dict(ready_for_submission=False, totals=report['totals'])))
    return 0


if __name__ == '__main__':
    sys.exit(main())
