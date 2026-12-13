"""Reconcile the direct-CREATE V12 Access controller through an unsealed anchor.

The private review supplies the complete ordered logs independently. Compare
them with a bounded range scan, canonical transaction slots and receipts. As
with the other observers, these are RPC observations, not receipt trie proofs.
The caller supplies the request budget and checks both sides of the anchor.
"""
from itertools import groupby
import re

from zzz_ops import deployment_plan as deploy, production_observer as chain
from zzz_ops.abi import address, keccak256
from zzz_ops.deployment_sequence import create_address
from zzz_ops.opensea_drop import canonical


PAGE_BLOCKS = 2_000
MAX_EVENTS = 256
MAX_RECEIPT_LOGS = 1_024
MAX_HISTORY_CALLS = 256
FIELDS = frozenset(('address', 'blockNumber', 'blockHash', 'transactionHash',
                    'transactionIndex', 'logIndex', 'topics', 'data'))


def template():
    return {'events': []}


def _require(ok, label):
    if not ok:
        raise ValueError('V12 authority history: ' + label)


def _number(value):
    _require(isinstance(value, str) and len(value) <= 18, 'quantity')
    return chain._quantity(value)


def _topic(value):
    # Unlike a transaction hash, an indexed word can be zero (cancellation).
    _require(isinstance(value, str) and re.fullmatch('0x[0-9a-fA-F]{64}', value), 'topic')
    return value.lower()


def normalize(event):
    """Canonical RPC fields shared by the reviewed list, range scan and receipt."""
    _require(isinstance(event, dict) and FIELDS <= event.keys()
             and event.get('removed', False) is False, 'invalid or removed log')
    topics, data = event['topics'], event['data']
    _require(isinstance(topics, list) and 1 <= len(topics) <= 4, 'topic count')
    _require(isinstance(data, str) and len(data) <= 2 + 8192*2
             and re.fullmatch('0x(?:[0-9a-fA-F]{2})*', data), 'log data')
    return dict(address=address(event['address']), blockHash=chain._hash(event['blockHash']),
                blockNumber=hex(_number(event['blockNumber'])),
                transactionHash=chain._hash(event['transactionHash']),
                transactionIndex=hex(_number(event['transactionIndex'])),
                logIndex=hex(_number(event['logIndex'])),
                topics=[_topic(t) for t in topics], data=data.lower())


def _matches(event, query):
    if not _emitter(event['address'], query):
        return False
    pattern = query.get('topics', [])
    if len(event['topics']) < len(pattern):
        return False
    for wanted, actual in zip(pattern, event['topics']):
        if wanted is not None and actual not in (wanted if isinstance(wanted, list) else [wanted]):
            return False
    return True


def _emitter(target, query):
    allowed = query['address']
    return target == allowed if isinstance(allowed, str) else target in allowed


def _review(events, queries, start, end):
    _require(type(start) is int and 0 < start <= end and 1 <= len(queries) <= 2, 'range')
    _require(isinstance(events, list) and 0 < len(events) <= MAX_EVENTS, 'event count')
    result = []
    previous_block = previous_index = previous_log = -1
    for event in events:
        _require(isinstance(event, dict) and event.keys() <= FIELDS | {'removed'}, 'review fields')
        row = normalize(event)
        height, txindex, logindex = (_number(row[k]) for k in ('blockNumber', 'transactionIndex', 'logIndex'))
        _require(start <= height <= end and (height > previous_block or
                 (height == previous_block and txindex >= previous_index and logindex > previous_log)),
                 'review order')
        _require(sum(_matches(row, q) for q in queries) == 1, 'review emitter or filter')
        result.append(row)
        previous_block, previous_index, previous_log = height, txindex, logindex
    return result


def _scan(reader, expected, queries, start, end):
    for query in queries:
        wanted = [r for r in expected if _matches(r, query)]
        cursor = 0
        for first in range(start, end + 1, PAGE_BLOCKS):
            last = min(first + PAGE_BLOCKS - 1, end)
            raw = reader.request('eth_getLogs', [dict(query, fromBlock=hex(first), toBlock=hex(last))])
            _require(isinstance(raw, list) and len(raw) <= len(wanted) - cursor, 'extra or missing scan')
            for entry in raw:
                row = normalize(entry)
                _require(first <= _number(row['blockNumber']) <= last and row == wanted[cursor],
                         'scan mismatch')
                cursor += 1
        _require(cursor == len(wanted), 'incomplete scan')


def _receipt(reader, tx_hash, rows, queries, creation):
    first = rows[0]
    receipt = reader.request('eth_getTransactionReceipt', [tx_hash])
    _require(isinstance(receipt, dict) and _number(receipt.get('status')) == 1
             and chain._hash(receipt.get('transactionHash')) == tx_hash
             and chain._hash(receipt.get('blockHash')) == first['blockHash']
             and _number(receipt.get('blockNumber')) == _number(first['blockNumber'])
             and _number(receipt.get('transactionIndex')) == _number(first['transactionIndex']),
             'unsuccessful or unrelated receipt')
    if creation:
        controller, bootstrap = creation
        _require(receipt.get('to', '') is None and address(receipt.get('from')) == bootstrap
                 and address(receipt.get('contractAddress')) == controller, 'creation receipt')
    logs = receipt.get('logs')
    _require(isinstance(logs, list) and len(logs) <= MAX_RECEIPT_LOGS, 'receipt logs')
    selected = []
    for item in logs:
        _require(isinstance(item, dict), 'receipt log shape')
        # Ignore unrelated logs, including anonymous events from other emitters.
        emitter = chain._address(item.get('address'), native=True)
        if any(_emitter(emitter, q) for q in queries):
            row = normalize(item)
            if any(_matches(row, q) for q in queries):
                selected.append(row)
    _require(selected == rows, 'receipt event coverage')


def verify_events(reader, events, queries, start_block, *, creation=None):
    """Compare all relevant logs, including additional events inside the same tx.

    Queries are supplied by the observer, never by the operator. They must be
    disjoint and use normalized addresses and topic words.
    """
    end = reader.start['number']
    expected = _review(events, queries, start_block, end)
    pages = ((end - start_block) // PAGE_BLOCKS + 1) * len(queries)
    # Refuse an impossible range before spending the provider's quota. The
    # caller's shared budget additionally counts anchors, runtime and getters.
    _require(pages + len({e['blockNumber'] for e in expected})
             + len({e['transactionHash'] for e in expected}) <= MAX_HISTORY_CALLS, 'history budget')
    _scan(reader, expected, queries, start_block, end)
    seen_blocks, seen_txs = set(), set()
    for height, group in groupby(expected, key=lambda e: e['blockNumber']):
        header = reader.request('eth_getBlockByNumber', [height, False])
        _require(isinstance(header, dict) and _number(header.get('number')) == _number(height),
                 'event block height')
        block_hash = chain._hash(header.get('hash'))
        transactions = header.get('transactions')
        _require(isinstance(transactions, list) and block_hash not in seen_blocks
                 and ((_number(height) == end) == (block_hash == reader.start['hash'])), 'event block')
        seen_blocks.add(block_hash)
        for tx_hash, batch in groupby(group, key=lambda e: e['transactionHash']):
            rows = list(batch)
            index = _number(rows[0]['transactionIndex'])
            _require(tx_hash not in seen_txs and index < len(transactions)
                     and chain._hash(transactions[index]) == tx_hash and
                     all(e['blockHash'] == block_hash and _number(e['transactionIndex']) == index
                         for e in rows), 'canonical transaction position')
            _receipt(reader, tx_hash, rows, queries, creation if not seen_txs else None)
            seen_txs.add(tx_hash)
    return expected


def _indexed_address(topic, *, zero=False):
    _require(topic[2:26] == '0'*24, 'noncanonical address')
    return chain._address('0x' + topic[-40:], native=zero)


def _boolean(data):
    _require(data in ('0x' + chain._word(0), '0x' + chain._word(1)), 'event boolean')
    return data[-1] == '1'


def _initial_roles(reader, first, access, bootstrap, creation):
    tx = reader.request('eth_getTransactionByHash', [first['transactionHash']])
    _require(isinstance(tx, dict) and tx.get('to', '') is None and address(tx.get('from')) == bootstrap
             and _number(tx.get('chainId')) == 4663 and _number(tx.get('value')) == 0
             and _number(tx.get('blockNumber')) == _number(first['blockNumber'])
             and chain._hash(tx.get('blockHash')) == first['blockHash']
             and chain._hash(tx.get('hash')) == first['transactionHash']
             and _number(tx.get('transactionIndex')) == _number(first['transactionIndex'])
             and create_address(bootstrap, _number(tx.get('nonce'))) == access, 'creation identity')
    raw = tx.get('input')
    _require(isinstance(raw, str) and 0 < len(creation) <= 2*(49152-96)
             and len(raw) == 2 + len(creation) + 3*64
             and raw[:-192].lower() == '0x' + creation.lower(), 'creation bytecode')
    return tuple(_indexed_address(_topic('0x' + raw[i:i+64])) for i in range(len(raw)-192, len(raw), 64))


def _hash(text):
    return '0x' + keccak256(text.encode()).hex()


def _replay(reader, plan, addresses, events, initial):
    base = plan['policy_plan']
    access = addresses['access']
    governance, initial_keeper, initial_guardian = initial
    _require(governance != access, 'constructor governance')
    principals = {governance, address(base['bootstrap'])}
    keepers, guardians = {}, {}
    pending, paused, accepts = chain.ZERO, False, 0
    modules = {_hash(chain.MODULE_IDS[role]): addresses[role] for role in deploy.MODULES}
    policy_hash = chain._hash(base['contracts']['protocol_policy']['runtime_keccak256'])
    policy_bound = False
    keeper = _hash('KeeperChanged(address,bool)')
    guardian = _hash('GuardianChanged(address,bool)')
    proposed = _hash('GovernanceProposed(address,address)')
    accepted = _hash('GovernanceAccepted(address,address)')
    pause = _hash('PauseChanged(bool)')
    module = _hash('ModuleBound(bytes32,address)')
    policy = _hash('ProtocolPolicyBound(address,bytes32)')
    _require(len(events) >= 2 and events[0]['transactionHash'] == events[1]['transactionHash']
             and (len(events) == 2 or events[2]['transactionHash'] != events[0]['transactionHash']),
             'constructor grants')
    for i, event in enumerate(events):
        topic, *args = event['topics']
        data = event['data']
        if i < 2:
            signature, who = ((keeper, initial_keeper), (guardian, initial_guardian))[i]
            _require(topic == signature and args == ['0x'+chain._word(who)] and _boolean(data),
                     'constructor grant mismatch')
        if topic in (keeper, guardian):
            _require(len(args) == 1, 'role event')
            grants = keepers if topic == keeper else guardians
            grants[_indexed_address(args[0])] = _boolean(data)
        elif topic in (proposed, accepted):
            _require(len(args) == 2 and data == '0x' and _indexed_address(args[0]) == governance,
                     'governance predecessor')
            target = _indexed_address(args[1], zero=True)
            if topic == proposed:
                _require(target not in (access, governance), 'invalid nomination')
                if target != chain.ZERO:
                    principals.add(target)
                pending = target
            else:
                _require(target != chain.ZERO and target == pending, 'governance acceptance')
                governance, pending = target, chain.ZERO
                accepts += 1
        elif topic == pause:
            _require(not args, 'pause event')
            paused = _boolean(data)
        elif topic == module:
            _require(len(args) == 2 and data == '0x'
                     and modules.pop(args[0], None) == _indexed_address(args[1]), 'module binding')
        elif topic == policy:
            _require(not policy_bound and len(args) == 1 and data == policy_hash
                     and _indexed_address(args[0]) == addresses['protocol_policy'], 'policy binding')
            policy_bound = True
        else:
            raise ValueError('Unexpected Access event before sealing')
    _require(not modules and policy_bound and pending == chain.ZERO
             and governance == address(base['governance']) and paused == base['protocol_paused'],
             'final authority')
    for grants, wanted in ((keepers, base['lp_rewards']['keeper']), (guardians, plan['guardian'])):
        _require({a for a, yes in grants.items() if yes} == {address(wanted)}, 'unexpected grants')
    # Even an account revoked long before the snapshot must agree with the
    # live mapping. Read both roles for every touched principal.
    for who in sorted(keepers.keys() | guardians.keys() | principals):
        for role, grants in (('keepers', keepers), ('guardians', guardians)):
            _require(reader.read(access, role+'(address)', who) == [chain._word(int(grants.get(who, False)))],
                     'grant readback')
    for key, value in (('governance', governance), ('bootstrap', base['bootstrap']),
                       ('pendingGovernance', 0), ('paused', int(paused)), ('isSealed', 0)):
        _require(reader.read(access, key+'()')[0].lower() == chain._word(value), 'authority readback')
    return dict(keeper_accounts_seen=len(keepers), guardian_accounts_seen=len(guardians),
                governance_acceptances=accepts)


def observe(reader, binding_plan, addresses, history, access_creation_hex):
    """Read inside one caller-owned canonical observation and request budget."""
    _require(isinstance(history, dict) and set(history) == {'events'}, 'history shape')
    events = history['events']
    _require(isinstance(events, list) and events and isinstance(events[0], dict), 'missing creation')
    start = _number(events[0].get('blockNumber'))
    access = addresses['access']
    base = binding_plan['policy_plan']
    bootstrap = address(base['bootstrap'])
    _require(reader.code(access) == chain._hash(base['contracts']['access']['runtime_keccak256']),
             'Access runtime')
    rows = verify_events(reader, events, [{'address': access}], start, creation=(access, bootstrap))
    initial = _initial_roles(reader, rows[0], access, bootstrap, access_creation_hex)
    counts = _replay(reader, binding_plan, addresses, rows, initial)
    return dict(access_event_count=len(rows), access_receipt_count=len({e['transactionHash'] for e in rows}),
                access_event_history_sha256=deploy.sha(canonical(rows)),
                access_history_start=start, access_history_end=reader.start['number'], **counts)
