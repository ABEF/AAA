"""Read-only V12 transfer grants, independent of the ordinary holder inventory.

A cancelled peer is accepted only in the explicit pre-finishAbort review.
Log discovery is a list of candidates, never proof that no other grants exist.
"""
import re
import time

from zzz_ops.abi import address, calldata, keccak256, uint_result
from zzz_ops.holder_preflight import _scan_page, _summary, digest, hash32, integer, ZERO
from zzz_ops.v12_authority import normalize, PAGE_BLOCKS
from zzz_ops.v12_preseal import consistent_history
from zzz_ops.work_budget import Budget, BudgetedRPC, request_scope

TOPIC = '0x'+keccak256(b'ApprovalForAll(address,address,bool)').hex()
PAGE = 15
PAIR_LIMIT = 25
MAX_EVENTS = 3000
ZERO_ADDRESS = '0x'+'0'*40


def need(ok):
    if not ok:
        raise ValueError('Inconsistent V12 transfer approval evidence')


def anchor(rpc, ref, now):
    number = integer(ref['block_number'])
    depth = integer(ref['minimum_confirmations'], 1, 100000)
    need(rpc.call('eth_chainId', []) == integer(ref['chain_id'], 1))
    block = rpc.call('eth_getBlockByNumber', [hex(number), False])
    head = rpc.call('eth_getBlockByNumber', ['latest', False])
    need(isinstance(block, dict) and isinstance(head, dict) and block['number'] == hex(number)
         and hash32(block['hash']) == hash32(ref['block_hash']) != ZERO)
    for value in (block['timestamp'], head['number']):
        need(isinstance(value, str) and re.fullmatch(r'0x(?:0|[1-9a-fA-F][0-9a-fA-F]{0,15})', value))
    stamp = int(block['timestamp'], 16)
    need(stamp <= (now or time.time)()+60 and int(head['number'], 16) >= number+depth)
    return stamp


def identities(ref):
    a, b = [address(ref[k]['nft']) for k in ('source', 'destination')]
    need(a != b)
    return dict(chain_id=integer(ref['chain_id'], 1), block_number=integer(ref['block_number']),
                block_hash=hash32(ref['block_hash']), source=a, destination=b)


def replay(history, ref):
    """Last known grants plus revoked operators for both peers at the same anchor."""
    ids = identities(ref)
    start = integer(history['first_block'], 0, ids['block_number'])
    events = history['events']
    need(type(events) is list and len(events) <= MAX_EVENTS)
    body = dict(schema=1, **ids, first_block=start, events=events)
    need(digest(history) == digest(body))
    last, grants = (-1, -1), {}
    for raw in events:
        event = normalize(raw)
        height, index = int(event['blockNumber'], 16), int(event['logIndex'], 16)
        need(start <= height <= ids['block_number'] and (height, index) > last and
             (height == ids['block_number']) == (event['blockHash'] == ids['block_hash']))
        last = height, index
        nft = event['address']
        need(nft in (ids['source'], ids['destination']))
        topic, owner, operator = event['topics']
        need(topic == TOPIC and owner[2:26] == operator[2:26] == '0'*24)
        value = uint_result(event['data'])
        need(value in (0, 1))
        pair = address('0x'+owner[-40:]), address('0x'+operator[-40:])
        grants.setdefault(pair, {})[nft] = bool(value)
    consistent_history(events, [])
    return grants


def discover(rpc, config, first_block, *, last_block=None, now=None):
    """Fetch both collections in bounded ranges. A missing page fails the whole scan."""
    ids = identities(config)
    stop = ids['block_number'] if last_block is None else integer(last_block, 0, ids['block_number'])
    first_block = integer(first_block, 0, stop)
    # Reserve two three-call anchor checks. Longer ranges use explicit parts.
    need(stop-first_block < 250*PAGE_BLOCKS)
    with request_scope(Budget(seconds=60, calls=256, posts=1024)):
        rpc = BudgetedRPC(rpc)
        before = anchor(rpc, config, now)
        events = []
        for start in range(first_block, stop+1, PAGE_BLOCKS):
            end = min(start+PAGE_BLOCKS-1, stop)
            rows = rpc.call('eth_getLogs', [dict(address=[ids['source'], ids['destination']],
                                                topics=[TOPIC], fromBlock=hex(start), toBlock=hex(end))])
            need(type(rows) is list and len(rows) <= MAX_EVENTS-len(events))
            for row in rows:
                event = normalize(row)
                need(start <= int(event['blockNumber'], 16) <= end)
                events.append(event)
        history = dict(schema=1, **ids, first_block=first_block, events=events)
        replay(history, config)
        need(anchor(rpc, config, now) == before)
        if last_block is None:
            return history
        segment = dict(kind='approval_segment', last_block=stop, **history)
        return dict(segment, sha256=digest(segment))


def join(segments, config, first_block):
    """Combine contiguous time slices. A segment alone is never a full history."""
    ids = identities(config)
    cursor = integer(first_block, 0, ids['block_number'])
    need(type(segments) is list and 1 <= len(segments) <= 1000)
    events = []
    for piece in segments:
        end = integer(piece['last_block'], cursor, ids['block_number'])
        rows = piece['events']
        need(type(rows) is list and len(rows) <= MAX_EVENTS - len(events))
        body = dict(kind='approval_segment', schema=1, **ids, first_block=cursor,
                    last_block=end, events=rows)
        need(end-cursor < 250*PAGE_BLOCKS and digest(piece) == digest(dict(body, sha256=digest(body))))
        for event in rows:
            need(cursor <= int(normalize(event)['blockNumber'], 16) <= end)
        events.extend(rows)
        cursor = end + 1
    need(cursor == ids['block_number'] + 1)
    history = dict(schema=1, **ids, first_block=first_block, events=events)
    replay(history, config)
    return history


def _pairs(grants, page, part):
    part = integer(part, 1, MAX_EVENTS)
    pairs = sorted(pair for pair in grants if pair[0] in page['owners'])
    parts = max(1, (len(pairs)+PAIR_LIMIT-1)//PAIR_LIMIT)
    need(part <= parts)
    return parts, pairs[(part-1)*PAIR_LIMIT:part*PAIR_LIMIT]


def _progress(ref, cursor):
    count = ref['minted_count']
    integer(cursor, 0, count+1)
    if ref['source']['phase'] in (0, 5, 8):
        need(cursor == 0)
    if ref['destination']['phase'] == 2:
        need(cursor == count+1)
    # Row zero declares mintedCount for the whole collection before any
    # individual NFT exists on the destination.
    return max(0, cursor-1)


def scan(rpc, config, history, *, first=1, limit=PAGE, part=1, aborting=False, now=None):
    integer(limit, 1, PAGE)
    need(type(aborting) is bool)
    with request_scope(Budget(seconds=60, calls=256, posts=1024)):
        grants = replay(history, config)
        page = _scan_page(rpc, config, first=first, limit=limit, now=now, aborting=aborting)
        ref = page['snapshot']
        rpc = BudgetedRPC(rpc)
        selector = dict(blockHash=ref['block_hash'], requireCanonical=True)
        a, b = ref['source']['nft'], ref['destination']['nft']

        def get(target, signature, *args):
            result = rpc.call('eth_call', [dict(to=target, data=calldata(signature, *args)), selector])
            return uint_result(result)

        def approved(nft, token):
            raw = get(nft, 'getApproved(uint256)', token)
            need(raw < 2**160)
            return f'0x{raw:040x}'

        cursor = get(ref['destination']['coordinator'], 'importCursor(uint256)', 0)
        imported = _progress(ref, cursor)
        need(get(b, 'mintedCount()') == (ref['minted_count'] if cursor else 0))
        tokens = []
        for item in page['rows']:
            ordinal, token = item['ordinal'], int(item['token_id'])
            exists = ordinal <= imported
            need(get(b, 'tokenAtOrdinal(uint256)', ordinal) == (token if exists else 0))
            need(get(b, 'mintOrdinalOf(uint256)', token) == (ordinal if exists else 0))
            if exists:
                need(get(b, 'ownerOf(uint256)', token) == int(item['owner'], 16))
            tokens.append(dict(ordinal=ordinal, source=approved(a, token),
                               destination=approved(b, token) if exists else None))
        parts, pairs = _pairs(grants, page, part)
        operators = []
        for owner, operator in pairs:
            states = []
            for nft in (a, b):
                value = get(nft, 'isApprovedForAll(address,address)', owner, operator)
                need(value in (0, 1) and bool(value) == grants[owner, operator].get(nft, False))
                states.append(bool(value))
            operators.append(dict(owner=owner, operator=operator, source=states[0], destination=states[1]))
        need(anchor(rpc, ref, now) == ref['timestamp'])
        out = dict(schema=1, kind='transfer_grants', aborting=aborting, history_sha256=digest(history),
                   inventory=page, import_cursor=cursor, tokens=tokens, part=part, parts=parts,
                   operators=operators, release_approved=False)
        return dict(out, sha256=digest(out))


def summarize(pages, history, *, aborting=False):
    """Require all operator slices for every supplied ordinal range. No authority follows."""
    need(type(pages) is list and 1 <= len(pages) <= 1000 and type(aborting) is bool)
    ref = pages[0]['inventory']['snapshot']
    grants = replay(history, ref)
    pin = digest(history)
    cursor = pages[0]['import_cursor']
    imported = _progress(ref, cursor)
    inventory, chunks, individual, global_grants = {}, {}, [], {}
    for p in pages:
        need(p['sha256'] == digest({k: v for k, v in p.items() if k != 'sha256'}) and
             p['kind'] == 'transfer_grants' and integer(p['schema']) == 1 and p['aborting'] is aborting
             and p['release_approved'] is False and p['history_sha256'] == pin
             and integer(p['import_cursor']) == cursor)
        group, part = p['inventory'], p['part']
        start = integer(group['first'], 1, 1000)
        need(type(p['tokens']) is list and type(p['operators']) is list and
             len(group['rows']) <= PAGE and len(group['rows']) == len(p['tokens']))
        parts, pairs = _pairs(grants, group, part)
        need(integer(p['parts']) == parts and len(pairs) == len(p['operators']))
        identity = digest([group, p['tokens']])
        if start not in chunks:
            chunks[start] = identity, set(range(1, parts+1))
            inventory[start] = group
            for row, token in zip(group['rows'], p['tokens'], strict=True):
                need(integer(token['ordinal']) == row['ordinal'])
                for side in ('source', 'destination'):
                    who = token[side]
                    if side == 'destination' and row['ordinal'] > imported:
                        need(who is None)
                    elif who != ZERO_ADDRESS:
                        need(address(who) == who)
                        individual.append(dict(row, collection=side, approved=who))
        fingerprint, remaining = chunks[start]
        need(identity == fingerprint and part in remaining)
        remaining.remove(part)
        for pair, item in zip(pairs, p['operators'], strict=True):
            need(pair == (item['owner'], item['operator']))
            for side in ('source', 'destination'):
                need(item[side] is grants[pair].get(ref[side]['nft'], False))
            if item['source'] or item['destination']:
                global_grants[pair] = item
    need(all(not remaining for _, remaining in chunks.values()))
    owners = _summary([inventory[k] for k in sorted(inventory)], aborting=aborting)
    held = {owner for inv in inventory.values() for owner in inv['owners']}
    return dict(schema=1, kind='transfer_grant_review', aborting=aborting, inventory=owners,
                history_sha256=pin, import_cursor=cursor, imported_nfts=imported,
                first_block=history['first_block'], events_seen=len(history['events']),
                owner_operator_pairs_checked=sum(owner in held for owner, _ in grants),
                per_token=sorted(individual, key=lambda item: (item['ordinal'], item['collection'])),
                collection_wide=[global_grants[k] for k in sorted(global_grants)],
                page_checksums=[p['sha256'] for p in pages], history_complete_verified=False,
                release_approved=False, requires_independent_review=True)
