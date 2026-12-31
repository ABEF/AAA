"""Offline reconciliation of wallet inventories against a sealed authority comparison.

The comparison file is an independently retained input. A complete inventory
still depends on the operator and wallet providers. No signing or RPC here.
"""
from collections import Counter
import re

from zzz_ops import authority_turnover as turnover, operator_review as docs
from zzz_ops.abi import address, keccak256

LIMIT = 2 * 1024 * 1024
MAX_OPERATIONS = 256
ZERO = turnover.ZERO
CALLS = {
    'access': ('proposeGovernance(address)', 'acceptGovernance()', 'setKeeper(address,bool)',
               'setGuardian(address,bool)', 'setPaused(bool)'),
    'policy': ('proposeMintRecipient(address,bytes32)', 'acceptMintRecipient()', 'setMintPrice(uint128,bytes32)'),
    'nft': ('setMintPaused(bool)',),
}
SELECTORS = {(role, keccak256(sig.encode())[:4].hex()): sig
             for role, signatures in CALLS.items() for sig in signatures}


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def uint(n, bits=256):
    require(type(n) is int and 0 <= n < 1 << bits, 'unsigned integer')
    return n


def digest(value):
    require(type(value) is str and re.fullmatch('[0-9a-f]{64}', value) and int(value, 16), 'digest')
    return value


def blank_wallet(who):
    return dict(wallet=who, kind=None, next_nonce=None, evidence_sha256=None,
                proposals_checked=False, saved_approvals_checked=False,
                pending_checked=False, alternate_paths_checked=False, operations=None)


def _bound(config, comparison_bytes, expected):
    """Derive mandatory wallets from the pinned comparison, including displaced nominees."""
    require(docs.digest(comparison_bytes) == digest(expected), 'comparison pin')
    comparison = docs.decode(comparison_bytes, LIMIT)
    turnover.pins(config)
    interval = {k: config[k] for k in ('chain_id', 'genesis_hash', 'before', 'after')}
    require(uint(comparison['schema']) == 1 and comparison['interval'] == interval
            and comparison['config_sha256'] == docs.digest(docs.canonical(config))
            and comparison['release_approved'] is False
            and comparison['history_complete_verified'] is False, 'comparison scope')
    digest(comparison['witness_sha256'])
    require(type(comparison['attention']) is list and type(comparison['changes']) is list,
            'comparison result')
    accounts = turnover.accounts(comparison['checked_accounts'])
    required = set(turnover.accounts(config['retiring']))
    for state in (comparison['before'], comparison['after'], config['intended']):
        for key in turnover.ROLES:
            required.update(turnover.accounts(state[key]))
        for role, pending in turnover.PENDING.items():
            required.add(address(state[role]))
            if state is not config['intended'] and state[pending] != ZERO:
                required.add(address(state[pending]))
    for event in comparison['changes']:
        for k in ('previous', 'candidate', 'displaced', 'account'):
            if k in event and event[k] != ZERO:
                required.add(address(event[k]))
    require(required == set(accounts), 'comparison principals')
    model = dict(schema=1, comparison_sha256=expected, chain_id=interval['chain_id'],
                 genesis_hash=interval['genesis_hash'], block=interval['after'],
                 wallets=[blank_wallet(who) for who in accounts])
    return model, comparison


def template(config, comparison_bytes, expected):
    return _bound(config, comparison_bytes, expected)[0]


def _direct(role, data):
    """Decode only exact canonical static calldata. Anything else needs manual review."""
    signature = SELECTORS.get((role, data[2:10]))
    if signature is None:
        return None
    name, args = signature[:-1].split('(')
    types = args.split(',') if args else []
    if len(data) != 10 + 64 * len(types):
        return None
    values = []
    for i, typ in enumerate(types):
        word = data[10 + 64*i:74 + 64*i]
        value = int(word, 16)
        if typ == 'address':
            if value >= 1 << 160 or (not value and not name.startswith('propose')):
                return None
            values.append('0x'+word[-40:])
        elif typ == 'bool':
            if value > 1:
                return None
            values.append(bool(value))
        elif typ == 'uint128':
            if not 0 < value < 1 << 128:
                return None
            values.append(value)
        elif typ == 'bytes32' and value:
            values.append('0x'+word)
        else:
            return None
    return name, values


def _describe(row, current, sender, targets):
    docs._keys(row, ('source', 'nonce', 'kind', 'to', 'value_wei', 'data'))
    require(row['source'] in ('pending', 'proposal', 'saved'), 'operation source')
    require(row['kind'] in ('call', 'other'), 'operation type')
    nonce = row['nonce']
    if nonce is not None:
        uint(nonce)
    item = dict(source=row['source'], nonce=nonce, action='manual_review')
    if row['kind'] == 'other':
        require(all(row[k] is None for k in ('to', 'value_wei', 'data')), 'opaque operation')
        return item
    target = address(row['to'])
    role = targets.get(target)
    data = row['data']
    require(type(data) is str and re.fullmatch('0x(?:[a-fA-F0-9]{2}){0,4096}', data), 'call bytes')
    decoded = _direct(role, data.lower()) if uint(row['value_wei']) == 0 else None
    if decoded is None:
        return item
    name, values = decoded
    item.update(action=name, module=role)
    if name.startswith(('propose', 'accept')):
        key = 'governance' if role == 'access' else 'recipient'
        pending = current[turnover.PENDING[key]]
        item.update(current_pending=pending)
        if name.startswith('propose'):
            item.update(candidate=values[0], clears_pending=values[0] == ZERO,
                        hazard='unbound_cancellation' if values[0] == ZERO else 'unbound_nomination')
        else:
            item.update(sender_matches_nominee=sender == pending, hazard='acceptance_can_match_later')
    elif name in ('setKeeper', 'setGuardian'):
        item.update(account=values[0], enabled=values[1], hazard='grant_may_change')
    elif name == 'setMintPrice':
        item.update(price_wei=values[0], hazard='sale_terms_may_change')
    else:
        item.update(paused=values[0], hazard='pause_may_change')
    return item


def review(config, comparison_bytes, expected, inventory):
    model, comparison = _bound(config, comparison_bytes, expected)
    docs._keys(inventory, model)
    required = {entry['wallet'] for entry in model.pop('wallets')}
    require(all(docs.canonical(inventory[k]) == docs.canonical(v) for k, v in model.items()),
            'inventory anchor')
    targets = {address(v['address']): key for key, v in config['contracts'].items()}
    rows = inventory['wallets']
    require(type(rows) is list and len(rows) <= 32, 'wallet count')
    seen, findings, nominees = set(), [], set()
    for entry in rows:
        docs._keys(entry, blank_wallet(None))
        who = address(entry['wallet'])
        require(who not in seen and entry['kind'] in ('eoa', 'contract'), 'wallet identity')
        seen.add(who)
        require(all(entry[k] is True for k in entry if k.endswith('_checked')), 'unreviewed queue')
        digest(entry['evidence_sha256'])
        confirmed = uint(entry['next_nonce'])
        operations = entry['operations']
        require(type(operations) is list and len(operations) + len(findings) <= MAX_OPERATIONS,
                'operation count')
        items = [_describe(row, comparison['after'], who, targets) for row in operations]
        counts = Counter(item['nonce'] for item in items)
        for index, item in enumerate(items):
            nonce = item['nonce']
            state = ('unknown' if nonce is None else 'earlier' if nonce < confirmed
                     else 'current' if nonce == confirmed else 'future')
            item.update(wallet=who, index=index, nonce_state=state,
                        competing_nonce=nonce is not None and counts[nonce] > 1)
            if item.get('candidate') not in (None, ZERO):
                nominees.add(item['candidate'])
            findings.append(item)
    require(required <= seen, 'missing affected wallet')
    # Never infer approval from a spent-looking nonce or from the current role.
    issues = set()
    if findings:
        issues.add('outstanding_operations')
    if comparison['attention']:
        issues.add('authority_review_required')
    if nominees - seen:
        issues.add('additional_nominees')
    return dict(**model, inventory_sha256=docs.digest(docs.canonical(inventory)),
                wallet_count=len(seen), attention=sorted(issues),
                authority_attention=comparison['attention'], operations=findings,
                additional_nominees=sorted(nominees - seen), completeness_verified=False,
                signer_control_verified=False, ready_for_submission=False, production_approved=False)
