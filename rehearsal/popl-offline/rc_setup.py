"""Reconcile an interrupted RC1 direct-bootstrap setup offline. Never sign, resend or seal.

Fresh sequence only. A matching prefix is evidence about the supplied records,
never a suggested next transaction. Run from a reviewed, private source tree.
"""
import hashlib
import json
from pathlib import Path
import re
import runpy
import sys

GATE = 'c7a94a0c378ef7db3193b8a028638b6ccfc787103af705e535aeab23319b91eb'
CAP = 16 << 20
MARKERS = {
    'setDualFeed': 'DualPolicyActivated(address,bytes32,bytes32)',
    'configureZZZ': 'ZZZConfigured(address,bytes32,bytes32)',
    'addAsset': 'AssetAdded(address)',
    'setExecutionSource': 'ExecutionSourceConfigured(address,bool,bytes32,bytes32,uint64)',
    'configureNative': 'PoolConfigured(bytes32,address,address)',
    'setRangeOrientation': 'RangeOrientationChanged(bytes32,uint8,uint8)',
    'configureExecutionPools': 'ExecutionPoolsConfigured(uint64,bytes32[],bytes32)',
    'addV4Route': 'V4RouteRecorded(bytes32,address,bytes32)',
    'setEnabled': 'Enabled(bool)',
    'setRequireReferenceExit': 'ReferenceExitConfigured(bool,uint64,bytes32)',
    'setBaseURI': 'MetadataBaseChanged(string)',
    'setRoyaltyBalanceGas': 'RoyaltyBalanceGasConfigured(uint32,uint64,bytes32)',
}


class Stop(ValueError):
    """Fixed diagnostic only."""


def need(ok, stage):
    if not ok:
        raise Stop(stage)


def quantity(s):
    need(type(s) is str and re.fullmatch(r'0x(?:0|[1-9a-fA-F][0-9a-fA-F]{0,15})', s), 'RPC quantity')
    return int(s, 16)


def setup_order(plan, first_nonce):
    from zzz_ops import abi, deployment_sequence as seq, deployment_plan as D
    order = seq.derive(plan['bootstrap'], first_nonce, profile=D.FIXED_ARTWORK_PROFILE)
    roles = order['predicted_addresses']
    last = order['transactions'][-1]
    need(last['id'] == 'bind:seadrop_mint' and last['to'] == roles['nft'], 'last binding')
    calls = [('binding', 'setSeaDropMint', last['to'],
              abi.calldata('setSeaDropMint(address)', last['bound_address'])),
             ('pause', 'setPaused', roles['access'], abi.calldata('setPaused(bool)', True)),
             ('pause', 'setMintPaused', roles['nft'], abi.calldata('setMintPaused(bool)', True))]
    for group in plan['steps'] + [plan['optional_royalty_balance_policy']]:
        for row in group['calls']:
            calls.append((group.get('id', 'optional'), row['function'], row['to'], row['calldata']))
    start = int(last['nonce'])
    # Preserve room for a later, separately reviewed seal. No reservation.
    need(start + len(calls) < seq.MAX_ACCOUNT_NONCE, 'insufficient setup nonce capacity')
    return start, calls


def upstream(D, fn, logs, nft, words):
    """Compare the event to this particular decoded and re-encoded setup call."""
    updates = [log for log in logs if log['address'] == D.SEADROP]
    need(len(updates) == 1, 'missing or extra SeaDrop update')
    update = updates[0]
    signatures = {
        'updatePublicDrop': 'PublicDropUpdated(address,(uint80,uint48,uint48,uint16,uint16,bool))',
        'updateAllowList': 'AllowListUpdated(address,bytes32,bytes32,string[],string)',
        'updateDropURI': 'DropURIUpdated(address,string)',
        'updateCreatorPayoutAddress': 'CreatorPayoutAddressUpdated(address,address)',
        'updateAllowedFeeRecipient': 'AllowedFeeRecipientUpdated(address,address,bool)',
        'updatePayer': 'PayerUpdated(address,address,bool)',
    }
    indexed = ['0x'+D.keccak256(signatures[fn].encode('ascii')).hex(), '0x'+nft[2:].zfill(64)]
    data = ''
    if fn == 'updatePublicDrop':
        data = ''.join(words[1:])
    elif fn == 'updateDropURI':
        data = format(32,'064x')+''.join(words[2:])
    elif fn == 'updateAllowList':
        # The tuple's root is indexed in the event. The two remaining
        # offsets are therefore one word smaller than in the input tuple.
        indexed += ['0x'+'0'*64, '0x'+words[2]]
        data = ''.join(format(int(w,16)-32,'064x') for w in words[3:5])+''.join(words[5:])
    else:
        indexed.extend('0x'+w for w in words[1:])
    need(update['topics'] == indexed and update['data'] == '0x'+data, 'SeaDrop update differs from plan')


def marker(D, row, logs, addresses, revisions, sale):
    """Check primary event provenance. Full history and getters still require schema 4."""
    group, fn, target, payload = row
    if fn in ('setPaused', 'setMintPaused'):
        event = 'PauseChanged(bool)' if fn == 'setPaused' else 'MintPauseChanged(bool)'
    elif fn == 'setSeaDropMint':
        event = 'SeaDropMintBound(address)'
    elif fn == 'configureZZZ' and group == 'configure:fixed_zzz':
        event = 'ZZZIdentityConfigured(address,bytes32,bytes32)'
    elif fn == 'configure':
        event = ('MintConfigurationReviewed(uint64,bytes32,bytes32)' if group == 'configure:seadrop_terms'
                 else 'ConfirmationConfigured(uint32,uint32,uint64,bytes32)')
    elif fn == 'setMintEnd':
        target, event = addresses['royalty_rewards'], 'MintEndConfigured(uint64,uint256)'
    elif group == 'configure:seadrop_upstream':
        target, event = addresses['seadrop_mint'], 'SeaDropConfigurationChanging(uint64)'
    else:
        event = MARKERS[fn]
    sig = '0x' + D.keccak256(event.encode('ascii')).hex()
    matches = [log for log in logs if log['address'] == target and log['topics'][0] == sig]
    need(len(matches) == 1, 'missing or duplicate primary event')
    log = matches[0]
    topics, data = log['topics'][1:], log['data'][2:]
    args = payload[10:]
    words = [args[i:i+64] for i in range(0, len(args), 64)]
    zero = '0x'+'0'*64
    if group == 'configure:seadrop_terms':
        from zzz_ops.v12_preseal import mint_commitments
        revisions['helper'] = 1
        expected = mint_commitments(addresses, sale, 1)[0]
        need(not topics and data == format(1,'064x')+expected[2:]+sale['review_hash'][2:],
             'initial mint commitment')
    if group == 'configure:seadrop_upstream':
        revisions['helper'] += 1
        need(not topics and data == format(revisions['helper'],'064x'), 'upstream revision')
        upstream(D, fn, logs, addresses['nft'], words)
    if fn in ('configureZZZ', 'addAsset'):
        need(topics == ['0x'+words[0]] and data == args[64:], 'asset binding')
    if fn == 'setDualFeed':
        need(len(topics) == 3 and topics[:2] == ['0x'+words[0], zero] and
             topics[2] != zero and not data, 'initial price policy')
    if fn == 'setExecutionSource':
        revisions['source'] += 1
        need(topics == ['0x'+words[0]] and data == args[64:]+format(revisions['source'], '064x'),
             'execution source')
    if fn == 'configureNative':
        pool = '0x'+D.keccak256(bytes.fromhex(args[:5*64])).hex()
        need(topics == [pool, '0x'+words[0], '0x'+words[1]] and not data, 'pool key')
    if fn == 'setRangeOrientation':
        revisions['confirmation'] += 1
        need(topics == ['0x'+words[0]] and data == '0'*64+words[1], 'orientation')
        invalidated = '0x'+D.keccak256(b'ConfirmationInvalidated(uint64)').hex()
        need([r['data'] for r in logs if r['address'] == addresses['rebalance_confirmation']
              and r['topics'] == [invalidated]] == ['0x'+format(revisions['confirmation'], '064x')],
             'strategy revision')
    if group == 'configure:confirmation':
        revisions['confirmation'] += 1
        need(topics == ['0x'+words[-1]] and data == args[:-64]+format(revisions['confirmation'], '064x'),
             'confirmation settings')
    if fn == 'configureExecutionPools':
        need(topics == ['0x'+format(1, '064x'), '0x'+words[1]] and
             data == format(32, '064x')+args[128:], 'execution venues')
    if fn == 'addV4Route':
        need(len(topics) == 2 and topics[0] != zero and topics[1] == '0x'+words[0] and data == words[-1],
             'conversion route')
    if fn in ('setEnabled', 'setBaseURI'):
        need(not topics and data == args, 'converter or artwork')
    if fn in ('setPaused', 'setMintPaused'):
        need(len(logs) == 1 and len(log['topics']) == 1 and log['data'] == '0x'+format(1, '064x'),
             'pause result')
    if fn == 'setSeaDropMint':
        need(log['topics'][1:] == ['0x'+payload[10:]] and log['data'] == '0x', 'bound mint helper')
    if fn == 'setMintEnd':
        end = int(payload[10:], 16)
        need(len(log['topics']) == 1 and log['data'] == f'0x{end:064x}{end+3600:064x}', 'royalty opening')
    if fn == 'setRoyaltyBalanceGas':
        need(len(log['topics']) == 1 and log['data'] == '0x'+payload[10:74]+format(2, '064x')+payload[74:],
             'royalty read allowance or revision')


def verify(D, plan, graph, sale, first_nonce, witness):
    from zzz_ops import v12_authority, v12_preseal
    start, calls = setup_order(plan, first_nonce)
    base = graph['policy_plan']
    roles = {k:D._address(v['address']) for k,v in (base['contracts'] | graph['contracts']).items()}
    D._keys(witness, ('schema', 'review_sha256', 'anchor', 'records'))
    need(type(witness['schema']) is int and witness['schema'] == 1 and
         witness['review_sha256'] == D.sha(D.render(plan)), 'setup review identity')
    head, records = witness['anchor'], witness['records']
    D._keys(head, ('chain_id', 'number', 'hash', 'timestamp', 'bootstrap', 'sender_code',
                   'confirmed_nonce', 'pending_nonce', 'can_configure', 'sealed', 'minted',
                   'protocol_paused', 'mint_paused'))
    sender = plan['bootstrap']
    n, h, when = quantity(head['number']), D._hash(head['hash']), quantity(head['timestamp'])
    need(quantity(head['chain_id']) == 4663 and D._address(head['bootstrap']) == sender
         and head['sender_code'] == '0x' and head['can_configure'] is True and head['sealed'] is False
         and quantity(head['minted']) == 0 and n > 0 and 0 < when < int(sale['mint_config']['teamStart']),
         'fresh closed pre-TEAM state')
    need(type(records) is list and 1 <= len(records) <= len(calls), 'missing binding or extra setup calls')
    seen, by_number, by_hash, history = set(), {}, {}, []
    previous, last_log, last_time = (0, -1), -1, 0
    revisions = dict(source=0, confirmation=0, helper=0)
    included = set()
    for i, record in enumerate(records):
        row = calls[i]
        try:
            D._keys(record, ('transaction', 'receipt', 'block', 'sender_code'))
            tx, receipt, block = (record[k] for k in ('transaction', 'receipt', 'block'))
            key, block_id = D._hash(tx['hash']), D._hash(tx['blockHash'])
            height, slot = quantity(tx['blockNumber']), quantity(tx['transactionIndex'])
            need(key not in seen and previous < (height, slot) and 0 < height <= n and
                 (height == n) == (block_id == h), 'transaction order or anchor')
            need(record['sender_code'] == '0x' and quantity(tx['chainId']) == 4663 and
                 quantity(tx['type']) in (0,1,2) and 'authorizationList' not in tx and
                 quantity(tx['nonce']) == start + i and quantity(tx['value']) == 0 and
                 tx['input'].lower() == row[3], 'sender type, chain, nonce, value or calldata')
            need(receipt is not None, 'unresolved receipt')
            need(quantity(receipt['status']) == 1, 'reverted transaction')
            need(D._hash(receipt['transactionHash']) == key and D._hash(receipt['blockHash']) == block_id and
                 quantity(receipt['blockNumber']) == height and quantity(receipt['transactionIndex']) == slot and
                 quantity(receipt['type']) == quantity(tx['type']) and receipt['contractAddress'] is None and
                 all(D._address(r['from']) == sender and D._address(r['to']) == row[2] for r in (tx, receipt)),
                 'receipt, caller or target')
            hashes = block['transactions']
            stamp = quantity(block['timestamp'])
            need(0 < stamp <= when and stamp >= last_time and
                 (height != n or stamp == when) and (height != previous[0] or stamp == last_time),
                 'block timestamp')
            last_time = stamp
            need(quantity(block['number']) == height and D._hash(block['hash']) == block_id and
                 type(hashes) is list and slot < len(hashes) and D._hash(hashes[slot]) == key,
                 'canonical block slot')
            ids = tuple(D._hash(v) for v in hashes)
            need(len(set(ids)) == len(ids) and by_number.setdefault(height, (block_id, ids)) == (block_id, ids)
                 and by_hash.setdefault(block_id, height) == height, 'conflicting block')
            if previous[0] != height:
                need(included.isdisjoint(ids), 'repeated transaction across blocks')
                included.update(ids)
                last_log = -1
            previous = (height, slot)
            seen.add(key)
            raw = receipt['logs']
            need(type(raw) is list and 1 <= len(raw) <= v12_authority.MAX_RECEIPT_LOGS, 'receipt logs')
            logs = [v12_authority.normalize(log) for log in raw]
            for log in logs:
                index = quantity(log['logIndex'])
                need(log['blockHash'] == block_id and quantity(log['blockNumber']) == height and
                     log['transactionHash'] == key and quantity(log['transactionIndex']) == slot and
                     index > last_log, 'log position')
                last_log = index
            marker(D, row, logs, roles, revisions, sale)
            history.extend(logs)
        except Exception as exc:
            detail = str(exc) if isinstance(exc, Stop) else 'malformed or missing record'
            raise Stop(f"record {i+1} ({row[1]}), {detail}") from exc
    need(head['protocol_paused'] is (len(records) >= 2) and head['mint_paused'] is (len(records) >= 3),
         'pause readback')
    need(quantity(head['confirmed_nonce']) == start + len(records), 'unexpected confirmed nonce')
    need(quantity(head['pending_nonce']) == start + len(records), 'unresolved pending nonce')
    complete = len(records) == len(calls)
    if complete:
        try:
            v12_preseal._mint_events(history, roles, base, sale)
        except Exception as exc:
            raise Stop('sale commitment, revision, deadline or upstream events') from exc
    return dict(status='receipts_matched' if complete else 'incomplete', setup_receipts=len(records)-1,
                expected_setup_receipts=len(calls)-1, separate_pause_calls=2,
                matched_through=calls[len(records)-1][1], sale_events_checked=complete,
                ready_for_submission=False, history_verified=False, production_approved=False,
                sealing_authorized=False, rpc_performed=False)


def main():
    need(sys.flags.isolated and sys.dont_write_bytecode, 'use -I -B')
    helper = Path(__file__).with_name('rc_preseal.py')
    need(not helper.is_symlink() and hashlib.sha256(helper.read_bytes()).hexdigest() == GATE, 'RC1 checker')
    gate = runpy.run_path(str(helper))
    parser = gate['Parser'](description=__doc__, allow_abbrev=False)
    for name in ('source-capsule', 'input', 'review', 'bindings', 'manifest', 'captures'):
        parser.add_argument('--'+name, type=Path, required=True)
    parser.add_argument('--starting-nonce', required=True)
    opts = parser.parse_args()
    summary = gate['review'](opts)
    from zzz_ops import deployment_plan as D
    raw = gate['bounded'](opts.captures, CAP)
    docs = []
    for path, digest in [(opts.review, 'review_sha256'), (opts.bindings, 'bindings_sha256'),
                         (opts.manifest, 'sale_sha256')]:
        body = gate['bounded'](path, CAP)
        need(D.sha(body) == summary[digest], 'input drift')
        docs.append(D.decode(body, CAP))
    result = verify(D, *docs, opts.starting_nonce, D.decode(raw, CAP))
    need(gate['bounded'](opts.captures, CAP) == raw, 'capture drift')
    result.update(review_sha256=summary['review_sha256'], captures_sha256=D.sha(raw))
    print(json.dumps(result, sort_keys=True))
    return 0 if result['status'] == 'receipts_matched' else 2


if __name__ == '__main__':
    try:
        sys.exit(main())
    except Stop as exc:
        sys.exit('Stop. RC1 setup evidence refused at '+str(exc)+'.')
    except Exception:
        sys.exit('Stop. Check the RC1 assembly, original plan, bindings, manifest and private captures.')
