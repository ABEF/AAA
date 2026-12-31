"""Read-only, pinned fixed-artwork V12 holder inventory. Never authorizes a handoff."""
from __future__ import annotations

import hashlib
import json
import re
import time

from zzz_ops.abi import address, calldata, decode_words, keccak256
from zzz_ops.rpc import RpcError
from zzz_ops.work_budget import Budget, BudgetedRPC, request_scope

MAX_PAGE = 50
MAX_SUPPLY = 1000
PAGE_SCHEMA = 2
CANONICAL = keccak256(b'ZZZ_CANONICAL_SAME_CHAIN_EXACT_LP_SEADROP_FIXED_ART_V12')
EMPTY_HASH = '0x' + keccak256(b'').hex()
ZERO = '0x' + '00' * 32


def integer(value, minimum=0, maximum=2**256-1):
    if type(value) is not int or not minimum <= value <= maximum:
        raise ValueError('Invalid inventory integer')
    return value


def hash32(value):
    if not isinstance(value, str) or not re.fullmatch(r'0x[0-9a-fA-F]{64}', value):
        raise ValueError('Expected a 32-byte hash')
    return value.lower()


def code_bytes(value):
    if not isinstance(value, str) or not re.fullmatch(r'0x(?:[0-9a-fA-F]{2})*', value):
        raise RpcError('Malformed account code')
    raw = bytes.fromhex(value[2:])
    if len(raw) > 49152:
        raise RpcError('Account code exceeds inventory bound')
    return raw


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def _check_snapshot(snapshot, *, aborting=False):
    """Revalidate the V12 profile/attempt when reading previously stored pages."""
    chain = integer(snapshot['chain_id'], 1)
    integer(snapshot['block_number'])
    integer(snapshot['timestamp'])
    integer(snapshot['minimum_confirmations'], 1, 100000)
    integer(snapshot['minted_count'], 0, MAX_SUPPLY)
    if hash32(snapshot['block_hash']) == ZERO:
        raise ValueError('Missing inventory anchor')
    source, target = snapshot['source'], snapshot['destination']
    parties = set()
    for peer in ([source] if target is None else [source, target]):
        for field in ('controller', 'nft', 'coordinator'):
            who = address(peer[field])
            if who in parties or who != peer[field] or hash32(peer['runtime_hashes'][field]) in (ZERO, EMPTY_HASH):
                raise ValueError('Invalid or overlapping inventory identity')
            parties.add(who)
        integer(peer['phase'], 0, 8)
        integer(peer['canonical_state'], 0, 4 if aborting else 2)
        if (hash32(peer['schema']) != '0x'+CANONICAL.hex() or integer(peer['artwork_profile']) != 3
                or hash32(peer['artwork_order']) == ZERO or hash32(peer['deployment']) == ZERO):
            raise ValueError('Expected fixed-artwork V12')
        hash32(peer['handoff_id'])
    frozen = source['canonical_state'] == 1
    active = source['preparation_active']
    notice = hash32(source['preparation_hash'])
    phases = (6,) if aborting else ((1, 8) if frozen else (0, 5))
    if (source['canonical_state'] not in (0, 1) or (aborting and not frozen)
            or source['phase'] not in phases
            or type(active) is not bool or (active and notice == ZERO)
            or (frozen and (not active or target is None))):
        raise ValueError('Unexpected source or missing frozen peer')
    if target is None:
        return
    targets = (7,) if aborting else ((2, 4) if source['phase'] == 1 else (4,))
    if (target['canonical_state'] != (4 if aborting else 2) or target['incoming_source'] != source['controller']
            or target['artwork_order'] != source['artwork_order']
            or target['phase'] not in targets):
        raise ValueError('Unexpected V12 destination')
    if not frozen:
        # A previous abort or a prior successful import can leave an old
        # handoff ID on the operating source. The unused target must be fresh.
        if target['handoff_id'] != ZERO:
            raise ValueError('Replacement already bound')
        return
    # Mirror freeze()'s eight fixed-width ABI words. Never bind a new
    # attempt to a previous peer just because it has the same schema.
    words = (int.from_bytes(CANONICAL, 'big'), chain, int(source['controller'], 16),
             int(source['coordinator'], 16), int(target['controller'], 16),
             int(target['coordinator'], 16), int(notice, 16), int(target['deployment'], 16))
    expected = '0x' + keccak256(b''.join(n.to_bytes(32, 'big') for n in words)).hex()
    if (source['destination_controller'] != target['controller']
            or source['handoff_id'] != expected or target['handoff_id'] != expected):
        raise ValueError('Mismatched V12 handoff attempt')


def _check_owner(info, owner):
    kind = info['kind']
    if info['owner'] != owner or kind not in ('contract', 'delegated_account', 'no_code_at_snapshot'):
        raise ValueError('Malformed owner inventory')
    size = integer(info['code_size'], 0, 49152)
    code = hash32(info['code_hash'])
    if ((size == 0) != (kind == 'no_code_at_snapshot') or (size == 0) != (code == EMPTY_HASH)
            or code == ZERO or ('delegation_target' in info) != (kind == 'delegated_account')):
        raise ValueError('Inconsistent owner code classification')
    if kind == 'delegated_account':
        target = address(info['delegation_target'])
        if size != 23 or code != '0x'+keccak256(bytes.fromhex('ef0100'+target[2:])).hex():
            raise ValueError('Invalid delegation designation')


def scan_page(rpc, config, *, first=1, limit=MAX_PAGE, now=None):
    """Read <=50 ordinals at one explicit canonical block with a 60s work cap.

    Fixed block configuration allows independent pages/retries without silently
    mixing ownership snapshots. A failed page produces no successful inventory.
    """
    return _scan_page(rpc, config, first=first, limit=limit, now=now, aborting=False)


def _scan_page(rpc, config, *, first, limit, now, aborting):
    # A cancelled peer is only admissible for the separate approval review
    # before finishAbort. Ordinary scan and summary continue to reject it.
    first = integer(first, 1, MAX_SUPPLY)
    limit = integer(limit, 1, MAX_PAGE)
    chain = integer(config['chain_id'], 1)
    block = integer(config['block_number'])
    block_hash = hash32(config['block_hash'])
    confirmations = integer(config['minimum_confirmations'], 1, 100000)
    # Configurable chain-specific confirmations are not a proof of finality.
    source = config['source']
    controller, nft = address(source['controller']), address(source['nft'])
    if controller == nft:
        raise ValueError('Distinct controller and NFT required')
    wall_time = time.time if now is None else now
    with request_scope(Budget(seconds=60, calls=256, posts=1024)):
        rpc = BudgetedRPC(rpc)
        if rpc.call('eth_chainId', []) != chain:
            raise RpcError('Inventory chain mismatch')
        header = rpc.call('eth_getBlockByNumber', [hex(block), False])
        if (not isinstance(header, dict) or header.get('number') != hex(block)
                or hash32(header.get('hash')) != block_hash
                or not re.fullmatch(r'0x[0-9a-fA-F]+', header.get('timestamp', ''))
                or int(header['timestamp'], 16) > wall_time() + 60):
            raise RpcError('Invalid inventory anchor')
        selector = {'blockHash': block_hash, 'requireCanonical': True}

        def words(target, signature, *args):
            values = decode_words(rpc.call('eth_call', [
                {'to': target, 'data': calldata(signature, *args)}, selector]))
            return [int(word, 16) for word in values]

        def get(target, signature, *args):
            values = words(target, signature, *args)
            if len(values) != 1:
                raise RpcError('Unexpected inventory getter ABI')
            return values[0]

        def runtime(target):
            raw = code_bytes(rpc.call('eth_getCode', [target, selector]))
            if not raw:
                raise RpcError('Missing inventory runtime')
            return '0x' + keccak256(raw).hex()

        def binding(cfg):
            c, n = address(cfg['controller']), address(cfg['nft'])
            if c == n:
                raise ValueError('Distinct controller and NFT required')
            pins = {'controller': runtime(c), 'nft': runtime(n)}
            if any(value != hash32(cfg[k+'_code_hash']) for k, value in pins.items()):
                raise RpcError('Inventory runtime pin mismatch')
            module = '0x' + keccak256(b'ZZZNFT').hex()
            if (get(c, 'module(bytes32)', module) != int(n, 16)
                    or get(n, 'access()') != int(c, 16)
                    or get(c, 'isSealed()') != 1 or get(c, 'lpExitStarted()') != 0):
                raise RpcError('Inventory deployment binding mismatch')
            coord = address(f"0x{get(c, 'canonicalHandoff()'):040x}")
            pins['coordinator'] = runtime(coord)
            if get(coord, 'access()') != int(c, 16):
                raise RpcError('Wrong handoff controller')
            return {'controller': c, 'nft': n, 'coordinator': coord, 'runtime_hashes': pins,
                    'phase': get(coord, 'phase()'), 'schema': f"0x{get(coord, 'SCHEMA()'):064x}",
                    'handoff_id': f"0x{get(coord, 'handoffId()'):064x}",
                    'deployment': f"0x{get(coord, 'deploymentCommitment()'):064x}",
                    'artwork_profile': get(n, 'MINT_ARTWORK_PROFILE()'),
                    'artwork_order': f"0x{get(n, 'artworkOrderHash()'):064x}",
                    'canonical_state': get(c, 'canonicalState()')}

        observed_source = binding(source)
        if observed_source['canonical_state'] not in (0, 1):
            raise RpcError('Inventory source is not active or frozen')
        preparation = get(controller, 'preparationActive()')
        if preparation not in (0, 1):
            raise RpcError('Invalid preparation boolean')
        observed_source['preparation_active'] = bool(preparation)
        observed_source['preparation_hash'] = '0x' + format(get(controller, 'preparationHash()'), '064x')
        if observed_source['canonical_state'] == 1:
            peer = get(observed_source['coordinator'], 'destinationController()')
            observed_source['destination_controller'] = address(f'0x{peer:040x}')
        destination = None
        if config.get('destination') is not None:
            destination = binding(config['destination'])
            if (destination['canonical_state'] != (4 if aborting else 2)
                    or destination['controller'] == controller
                    or destination['nft'] == nft):
                raise RpcError('Replacement must be a distinct inert importer')
            incoming = get(destination['coordinator'], 'incomingSource()')
            destination['incoming_source'] = address(f'0x{incoming:040x}')
            if preparation:
                notice = words(controller, 'preparationNotice()')
                if (len(notice) != 4 or notice[3] == 0
                        or notice[:3] != [chain, int(destination['controller'], 16), int(destination['deployment'], 16)]
                        or get(controller, 'preparationReadyDestination()') != 1):
                    raise RpcError('Different preparation notice or unready destination')
        count = integer(get(nft, 'mintedCount()'), 0, MAX_SUPPLY)
        snapshot = {'chain_id': chain, 'block_number': block, 'block_hash': block_hash,
                    'timestamp': int(header['timestamp'], 16), 'minimum_confirmations': confirmations,
                    'source': observed_source, 'destination': destination, 'minted_count': count}
        try:
            _check_snapshot(snapshot, aborting=aborting)
        except ValueError as exc:
            raise RpcError('Invalid V12 inventory snapshot') from exc
        if first > max(count, 1):
            raise ValueError('Inventory page starts beyond minted supply')
        rows, owners = [], {}
        for ordinal in range(first, min(count, first + limit - 1) + 1):
            token = get(nft, 'tokenAtOrdinal(uint256)', ordinal)
            if not token or get(nft, 'mintOrdinalOf(uint256)', token) != ordinal:
                raise RpcError('Invalid V12 mint ordinal')
            owner_word = get(nft, 'ownerOf(uint256)', token)
            if not 0 < owner_word < 2**160:
                raise RpcError('Malformed or zero NFT owner')
            owner = '0x' + format(owner_word, '040x')
            if owner not in owners:
                raw = code_bytes(rpc.call('eth_getCode', [owner, selector]))
                kind = ('no_code_at_snapshot' if not raw else
                        'delegated_account' if len(raw) == 23 and raw[:3] == b'\xef\x01\x00'
                        else 'contract')
                owners[owner] = {'owner': owner, 'kind': kind,
                    'code_hash': '0x' + keccak256(raw).hex(), 'code_size': len(raw)}
                if kind == 'delegated_account':
                    owners[owner]['delegation_target'] = '0x' + raw[3:].hex()
                _check_owner(owners[owner], owner)
            rows.append({'ordinal': ordinal, 'token_id': str(token), 'owner': owner})
        if len({r['token_id'] for r in rows}) != len(rows):
            raise RpcError('Duplicate NFT inventory')
        # Recheck after all dependent calls, including confirmation depth.
        if rpc.call('eth_getBlockByNumber', [hex(block), False]) != header:
            raise RpcError('Inventory anchor changed')
        head = rpc.call('eth_getBlockByNumber', ['latest', False])
        if (not isinstance(head, dict) or not re.fullmatch(r'0x[0-9a-fA-F]+', head.get('number', ''))
                or int(head['number'], 16) < block + confirmations):
            raise RpcError('Insufficient inventory confirmations')
        page = {'schema': PAGE_SCHEMA, 'snapshot': snapshot,
            'first': first, 'rows': rows, 'owners': owners}
        page['sha256'] = digest(page)
        return page


def summarize(pages):
    """Combine locally produced pages; report unresolved cases, never approval.

    SHA256 catches accidental edits, not forged RPC/local evidence. No receiver
    callback/interface probe can establish withdrawal compatibility.
    """
    return _summary(pages, aborting=False)


def _summary(pages, *, aborting):
    if not isinstance(pages, list) or not 1 <= len(pages) <= MAX_SUPPLY:
        raise ValueError('Invalid inventory pages')
    snapshot, rows, owners = None, {}, {}
    token_ids, held = set(), {}
    for page in pages:
        if (not isinstance(page, dict) or type(page.get('schema')) is not int
                or page['schema'] != PAGE_SCHEMA or not isinstance(page.get('owners'), dict)
                or page.get('sha256') != digest({k: v for k, v in page.items() if k != 'sha256'})):
            raise ValueError('Inventory page checksum mismatch')
        _check_snapshot(page['snapshot'], aborting=aborting)
        if snapshot is None:
            snapshot = page['snapshot']
        if snapshot != page['snapshot']:
            raise ValueError('Mixed inventory snapshots')
        first = integer(page['first'], 1, max(snapshot['minted_count'], 1))
        if (not isinstance(page['rows'], list) or len(page['rows']) > MAX_PAGE
                or (not page['rows'] and (snapshot['minted_count'] or len(pages) != 1))):
            raise ValueError('Invalid inventory page size')
        used = set()
        for offset, row in enumerate(page['rows']):
            ordinal = integer(row['ordinal'], 1, snapshot['minted_count'])
            if ordinal != first + offset or ordinal in rows:
                raise ValueError('Duplicate or unordered inventory ordinal')
            token = row['token_id']
            if not isinstance(token, str) or not re.fullmatch(r'[1-9][0-9]{0,77}', token) or int(token) >= 2**256 or token in token_ids:
                raise ValueError('Duplicate or invalid inventory token')
            owner = address(row['owner']); info = page['owners'][owner]
            if row['owner'] != owner:
                raise ValueError('Noncanonical owner address')
            if owner in owners and owners[owner] != info:
                raise ValueError('Conflicting owner observations')
            if owner not in owners:
                _check_owner(info, owner)
            owners[owner] = info; used.add(owner); rows[ordinal] = row; token_ids.add(token)
            held.setdefault(owner, []).append((ordinal, token))
        if used != set(page['owners']):
            raise ValueError('Unreferenced owner observations')
    missing = sorted(set(range(1, snapshot['minted_count'] + 1)) - set(rows))
    unresolved = [dict(info, token_ids=[token for _, token in sorted(held[owner])])
                  for owner, info in sorted(owners.items()) if info['kind'] != 'no_code_at_snapshot']
    return {'schema': PAGE_SCHEMA, 'snapshot': snapshot, 'complete': not missing,
            'inventoried_nfts': len(rows), 'missing_ordinals': missing,
            'unresolved_contract_holders': unresolved, 'release_approved': False,
            'requires_frozen_rescan': snapshot['source']['canonical_state'] != 1,
            'replacement_not_supplied': snapshot['destination'] is None,
            'page_checksums': [p['sha256'] for p in pages],
            'limitations': ['Snapshot evidence only; not a finality proof or authorization.',
                'All code-bearing owners require a release/claim rehearsal for the exact replacement.',
                'No code at this block does not prove key control or future EOA behavior.',
                'Runtime hashes do not pin proxy implementation, admin or delegated-account behavior.',
                'Recheck canonical freeze, snapshot and all reviews immediately before commit.']}
