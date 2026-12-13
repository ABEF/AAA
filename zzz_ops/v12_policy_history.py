"""Reconstruct the V12 Policy2 commitment for one confirmed pre-sale review.

The caller authenticates the constructor, bounds and orders receipts, and reads
the schema 2 plan at the same anchor. No RPC, transaction or mutable history.
"""
import re

from zzz_ops.abi import address, keccak256
from zzz_ops.deployment_plan import encode_constructor
from zzz_ops.protocol_policy import DOMAINS


def _topic(signature):
    return '0x' + keccak256(signature.encode('ascii')).hex()


# Domain tuple, bytes32 hash-chain tag and widths of non-indexed fields.
# Only recipient events index arguments. Acceptance has no review hash.
_EVENTS = {
    _topic('EntryPolicyConfigured(uint128,uint128,uint16,uint64,bytes32)'):
        ('entry', b'ENTRY', (128, 128, 16, 64, 256)),
    _topic('MaintenancePolicyConfigured(uint16,uint64,bytes32)'):
        ('maintenance', b'MAINTENANCE', (16, 64, 256)),
    _topic('GasPolicyConfigured(uint32,uint32,uint32,uint64,bytes32)'):
        ('gas', b'GAS', (32, 32, 32, 64, 256)),
    _topic('RoyaltyBalanceGasConfigured(uint32,uint64,bytes32)'):
        ('gas', b'ROYALTY_BALANCE', (32, 64, 256)),
    _topic('MintPriceConfigured(uint128,uint128,uint64,bytes32)'):
        ('sale', b'MINT_PRICE', (128, 128, 64, 256)),
    _topic('MintRecipientProposed(address,address,uint64,bytes32)'):
        ('sale', b'MINT_RECIPIENT_PROPOSE', (64, 256)),
    _topic('MintRecipientAccepted(address,address,uint64)'):
        ('sale', b'MINT_RECIPIENT_ACCEPT', (64,)),
    _topic('EvolutionThresholdsConfigured(uint128,uint128,uint64,bytes32)'):
        ('metadata', b'METADATA', (128, 128, 64, 256)),
}


def _require(condition, label):
    if not condition:
        raise ValueError('Policy2 history: ' + label)


def _initial(recipient):
    return dict(entry=(100 * 10**18, 5 * 10**18, 500, 1), maintenance=(500, 1),
                gas=(180000, 500000, 1000000, 1), royalty_balance_gas=50000,
                sale=(5 * 10**16, int(address(recipient), 16), 0, 1),
                metadata=(1000 * 10**18, 10000 * 10**18, 1))


def genesis_hash(addresses, initial_recipient):
    """Recreate the original constructor hash, including the dynamic string."""
    state = _initial(initial_recipient)
    policy, controller = address(addresses['protocol_policy']), address(addresses['access'])
    _require(policy != controller and address(initial_recipient) not in
             {address(target) for target in addresses.values()}, 'constructor collision')
    # Each static tuple member occupies exactly one ABI word, including addresses.
    words = (*state['entry'], *state['maintenance'], *state['gas'],
             state['royalty_balance_gas'], *state['sale'], *state['metadata'])
    encoded = encode_constructor(
        ('string', 'uint256', 'address', 'address') + ('uint256',) * len(words),
        ('ZZZ_PROTOCOL_POLICY_V2', '4663', policy, controller, *map(str, words)))
    return '0x' + keccak256(encoded).hex()


def _decode(event, policy):
    _require(isinstance(event, dict) and address(event.get('address')) == policy
             and event.get('removed', False) is False, 'log origin')
    topics, data = event.get('topics'), event.get('data')
    _require(isinstance(topics, list) and len(topics) in (1, 3) and
             all(isinstance(t, str) and re.fullmatch('0x[0-9a-f]{64}', t) for t in topics)
             and topics[0] in _EVENTS, 'event signature')
    domain, tag, widths = _EVENTS[topics[0]]
    indexed = tuple(int(t, 16) for t in topics[1:])
    _require(len(indexed) == (2 if tag.startswith(b'MINT_RECIPIENT_') else 0)
             and all(v < 2**160 for v in indexed), 'indexed fields')
    _require(isinstance(data, str) and len(data) == 2 + 64 * len(widths)
             and re.fullmatch('0x[0-9a-f]+', data), 'log data')
    values = tuple(int(data[i:i+64], 16) for i in range(2, len(data), 64))
    _require(all(v < 1 << bits for v, bits in zip(values, widths, strict=True)), 'field width')
    if tag == b'MINT_RECIPIENT_ACCEPT':
        return domain, tag, indexed, values[0], ()
    _require(values[-1] != 0, 'empty review hash')
    return domain, tag, indexed + values[:-2], values[-2], (values[-1],)


def _apply(state, event, policy, reserved):
    domain, tag, values, revision, review = _decode(event, policy)
    old = state[domain]
    _require(revision == old[-1] + 1, 'domain revision')
    updated = (*values, revision)
    if tag == b'ENTRY':
        _require(10**18 <= values[1] <= values[0] and values[2] <= 4000, 'entry terms')
    elif tag == b'MAINTENANCE':
        _require(values[0] <= 4000, 'maintenance terms')
    elif tag == b'METADATA':
        _require(0 < values[0] < values[1], 'metadata terms')
    elif tag == b'GAS':
        _require(all(100000 <= v <= 1000000 for v in values), 'gas terms')
    elif tag == b'ROYALTY_BALANCE':
        _require(10000 <= values[0] <= 1000000, 'royalty gas terms')
        # This setter increments GasPolicy.revision but hashes only cap + review.
        state['royalty_balance_gas'] = values[0]
        updated = (*old[:-1], revision)
    elif tag == b'MINT_PRICE':
        _require(values[0] == old[0] and values[1] > 0, 'mint price transition')
        updated = (values[1], old[1], old[2], revision)
    elif tag == b'MINT_RECIPIENT_PROPOSE':
        current, pending = values
        _require(current == old[1] and pending != current and pending not in reserved,
                 'recipient proposal')
        updated = (old[0], current, pending, revision)  # Zero cancels.
    elif tag == b'MINT_RECIPIENT_ACCEPT':
        _require(values == old[1:3] and old[2] != 0, 'recipient acceptance')
        updated = (old[0], old[2], 0, revision)
    else:
        raise ValueError('Policy2 history: unsupported domain')
    state[domain] = updated
    fields = values if tag == b'ROYALTY_BALANCE' else updated
    return tag, keccak256(b''.join(v.to_bytes(32, 'big') for v in fields + review))


def verify(events, addresses, base, manifest, initial_recipient):
    """Match all revisions, final values and ordered event commitment to schema 2."""
    section = base['policy2']
    _require(base['schema'] == 2 and base['chain_id'] == 4663, 'profile')
    _require(section['configuration_revision'] == str(len(events)), 'event count')
    rolling = bytes.fromhex(genesis_hash(addresses, initial_recipient)[2:])
    policy = address(addresses['protocol_policy'])
    reserved = {int(target, 16) for target in addresses.values()}
    state = _initial(initial_recipient)
    for revision, event in enumerate(events, 1):
        tag, value = _apply(state, event, policy, reserved)
        rolling = keccak256(rolling + tag.ljust(32, b'\x00') + revision.to_bytes(32, 'big') + value)
    for domain in ('entry', 'maintenance', 'gas', 'metadata'):
        expected = dict(zip(DOMAINS[domain][2], map(str, state[domain]), strict=True))
        _require(section[domain] == expected, domain + ' state')
    _require(section['royalty_balance_gas'] == str(state['royalty_balance_gas']), 'royalty balance gas')
    price, recipient, pending, revision = state['sale']
    sale = manifest['request']
    _require(sale['mint_price_wei'] == str(price) and
             int(address(sale['creator_payout_address']), 16) == recipient and pending == 0 and
             type(base['sale_revision']) is int and base['sale_revision'] == revision, 'sale state')
    _require(section['configuration_hash'].lower() == '0x' + rolling.hex(), 'commitment')
    return len(events)
