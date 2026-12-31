"""Paired, read-only review of a sealed V12 governance/role transition.

The starting roster needs independent proof back to the constructor. An RPC
cannot enumerate Solidity mappings. No file produced here grants authority.
"""
from copy import deepcopy
from time import time

from zzz_ops import operator_review as docs, production_observer as chain
from zzz_ops import v12_authority as events
from zzz_ops.abi import address, decode_words, keccak256
from zzz_ops.v12_preseal import HistoryReader, consistent_history
from zzz_ops.work_budget import Budget, request_scope

ZERO = chain.ZERO
KINDS = {
    'access': ('KeeperChanged(address,bool)', 'GuardianChanged(address,bool)',
               'GovernanceProposed(address,address)', 'GovernanceAccepted(address,address)',
               'PauseChanged(bool)'),
    'policy': ('MintRecipientProposed(address,address,uint64,bytes32)',
               'MintRecipientAccepted(address,address,uint64)',
               'MintPriceConfigured(uint128,uint128,uint64,bytes32)'),
    'nft': ('MintPauseChanged(bool)',),
}
TOPICS = {'0x'+keccak256(sig.encode()).hex(): (role, sig.split('(')[0])
          for role, signatures in KINDS.items() for sig in signatures}
ROLES = ('keepers', 'guardians')
PROPOSALS = {'GovernanceProposed': 'governance', 'MintRecipientProposed': 'recipient'}
ACCEPTS = {'GovernanceAccepted': 'governance', 'MintRecipientAccepted': 'recipient'}
PENDING = {'governance': 'pending_governance', 'recipient': 'pending_recipient'}


def template():
    return dict(schema=1, chain_id=None, genesis_hash=None, minimum_confirmations=None,
                before=dict(number=None, hash=None), after=dict(number=None, hash=None),
                contracts={k: dict(address=None, runtime_hash=None) for k in KINDS},
                previous=dict(keepers=[], guardians=[]), retiring=[],
                intended=dict(keepers=[], guardians=[], governance=None, recipient=None,
                              mint_price_wei=None, sale_revision=None, paused=None, mint_paused=None))


def check(ok, reason):
    if not ok:
        raise ValueError('Authority review: '+reason)


def number(n, bits=64):
    check(type(n) is int and 0 < n < 1 << bits, 'integer')
    return n


def accounts(values):
    check(type(values) is list and len(values) <= 32, 'role list')
    result = sorted(address(x) for x in values)
    check(len(result) == len(set(result)), 'duplicate account')
    return result


def pins(cfg):
    """No implicit targets or truthy strings in an intended-state comparison."""
    def shape(obj, model):
        check(type(obj) is dict and obj.keys() == model.keys(), 'fields')
        for k, v in model.items():
            if isinstance(v, dict):
                shape(obj[k], v)
    shape(cfg, template())
    check(number(cfg['schema']) == 1, 'profile')
    number(cfg['chain_id'])
    chain._hash(cfg['genesis_hash'])
    check(number(cfg['minimum_confirmations']) <= 1024, 'depth')
    for key in ('before', 'after'):
        chain._hash(cfg[key]['hash'])
        number(cfg[key]['number'])
    check(0 < cfg['after']['number'] - cfg['before']['number'] <= events.PAGE_BLOCKS * 128
          and cfg['before']['hash'].lower() != cfg['after']['hash'].lower(), 'interval')
    addresses = {}
    for key, info in cfg['contracts'].items():
        addresses[key] = address(info['address'])
        chain._hash(info['runtime_hash'])
    check(len(set(addresses.values())) == 3, 'overlapping targets')
    plan = dict(cfg['intended'])
    for k in ROLES:
        plan[k] = accounts(plan[k])
        accounts(cfg['previous'][k])
    accounts(cfg['retiring'])
    for k in PENDING:
        plan[k] = address(plan[k])
    number(plan['mint_price_wei'], 128)
    number(plan['sale_revision'])
    check(type(plan['paused']) is bool and type(plan['mint_paused']) is bool, 'pauses')
    return addresses, plan


def query(target):
    return {'address': sorted(target.values()), 'topics': [sorted(TOPICS)]}


def collect(reader, target, start):
    rows = []
    end = reader.start['number']
    for lo in range(start, end+1, events.PAGE_BLOCKS):
        hi = min(end, lo+events.PAGE_BLOCKS-1)
        batch = reader.request('eth_getLogs', [dict(query(target), fromBlock=hex(lo), toBlock=hex(hi))])
        check(type(batch) is list and len(rows)+len(batch) <= events.MAX_EVENTS, 'history limit')
        for log in batch:
            row = events.normalize(log)
            check(lo <= int(row['blockNumber'], 16) <= hi, 'wrong log page')
            rows.append(row)
    if rows:
        events._review(rows, [query(target)], start, end)
        consistent_history(rows, [])
    return rows


def snapshot(reader, cfg, target):
    a, p, n = (target[k] for k in ('access', 'policy', 'nft'))
    for key, who in target.items():
        check(reader.code(who) == chain._hash(cfg['contracts'][key]['runtime_hash']), 'runtime')

    def get(who, sig):
        return int(reader.read(who, sig)[0], 16)

    def toggle(who, sig):
        return chain._decode(reader.read(who, sig)[0], False)

    def account(who, sig):
        return chain._decode(reader.read(who, sig)[0], ZERO).lower()

    check(get(a, 'GOVERNANCE_VERSION()') == 2 and get(p, 'PROTOCOL_POLICY_VERSION()') == 2
          and get(n, 'MINT_ARTWORK_PROFILE()') == 3 and toggle(a, 'isSealed()')
          and account(a, 'bootstrap()') == ZERO and account(a, 'protocolPolicy()') == p
          and account(p, 'access()') == account(n, 'access()') == a
          and int(reader.read(a, 'module(bytes32)', events._hash('ZZZNFT'))[0], 16) == int(n, 16),
          'sealed bindings')
    price, current, pending, revision = reader.read(p, 'salePolicy()', count=4)
    return dict(governance=address(account(a, 'governance()')), pending_governance=account(a, 'pendingGovernance()'),
                paused=toggle(a, 'paused()'), mint_paused=toggle(n, 'mintPaused()'),
                recipient=address(chain._decode(current, ZERO)), pending_recipient=chain._decode(pending, ZERO).lower(),
                mint_price_wei=number(int(price, 16), 128), sale_revision=number(int(revision, 16)),
                canonical_state=get(a, 'canonicalState()'), preparation=toggle(a, 'preparationActive()'),
                lp_exit=toggle(a, 'lpExitStarted()'))


def replay(before, rows, target):
    state = deepcopy(before)
    touched = {v for k in PENDING for v in (state[k], state[PENDING[k]])}
    withdrawn = {k: set() for k in PENDING}
    warnings, timeline = set(), []
    for row in rows:
        topic, *params = row['topics']
        role, action = TOPICS[topic]
        check(target[role] == row['address'], 'wrong emitter')
        data = [int(x, 16) for x in decode_words(row['data'])]
        item = dict(action=action, block=int(row['blockNumber'], 16), log=int(row['logIndex'], 16),
                    transaction=row['transactionHash'])
        if role == 'policy':
            needs_review = action != 'MintRecipientAccepted'
            count = 2 if action == 'MintPriceConfigured' else 0
            check(len(data) == count+1+int(needs_review), 'sale event length')
            if needs_review:
                item['review_hash'] = '0x'+format(number(data.pop(), 256), '064x')
            revision = number(data.pop())
            check(revision == state['sale_revision']+1, 'sale revision')
            item['sale_revision'] = state['sale_revision'] = revision
        if action in ('KeeperChanged', 'GuardianChanged'):
            check(len(params) == 1 and data in ([0], [1]), 'role event')
            key = 'keepers' if action == 'KeeperChanged' else 'guardians'
            who = events._indexed_address(params[0])
            touched.add(who)
            roster = set(state[key])
            (roster.add if data[0] else roster.discard)(who)
            state[key] = sorted(roster)
            item.update(account=who, enabled=bool(data[0]))
        elif action in ('PauseChanged', 'MintPauseChanged'):
            check(not params and data in ([0], [1]), 'pause event')
            key = 'paused' if role == 'access' else 'mint_paused'
            item['enabled'] = state[key] = bool(data[0])
        elif action == 'MintPriceConfigured':
            check(not params and data[0] == state['mint_price_wei'], 'previous price')
            item['mint_price_wei'] = state['mint_price_wei'] = number(data[1], 128)
        else:
            check(len(params) == 2 and not data, 'nomination event')
            key = PROPOSALS.get(action) or ACCEPTS[action]
            pending = PENDING[key]
            old = events._indexed_address(params[0])
            new = events._indexed_address(params[1], zero=True)
            check(old == state[key] and new not in (old, target['access']), 'nomination predecessor')
            touched.update((old, new))
            item.update(previous=old, candidate=new)
            if action in PROPOSALS:
                if state[pending] != ZERO and state[pending] != new:
                    item['displaced'] = state[pending]
                    withdrawn[key].add(state[pending])
                    if new != ZERO:
                        warnings.add(key+'_proposal_replaced')
                if new == ZERO:
                    # A zero nomination does not commit to which pending
                    # address it will remove when the wallet executes it.
                    warnings.add(key+'_cancellation_check_queue')
                if new in withdrawn[key]:
                    warnings.add(key+'_renominated')
                state[pending] = new
            else:
                check(new != ZERO and new == state[pending], 'acceptance')
                if key == 'governance' and state['pending_recipient'] != ZERO:
                    warnings.add('recipient_nomination_at_handover')
                state[key], state[pending] = new, ZERO
        timeline.append(item)
    return state, touched - {ZERO}, warnings, timeline


def verify_grants(reader, access, state, candidates):
    for who in sorted(candidates):
        for role in ROLES:
            value = reader.read(access, role+'(address)', who)[0]
            check(chain._decode(value, False) == (who in state[role]), 'role readback')


def temporary_grants(timeline):
    """Flag privileges enabled then removed, or removed then restored."""
    seen, changes = {}, set()
    for item in timeline:
        if item['action'] not in ('KeeperChanged', 'GuardianChanged'):
            continue
        key = item['action'], item['account']
        enabled = item['enabled']
        if key in seen and seen[key] != enabled:
            changes.add('keeper_grant_reversed' if key[0] == 'KeeperChanged' else 'guardian_grant_reversed')
        seen[key] = enabled
    return changes


def compare(start, end, cfg, target, plan, rows):
    before = snapshot(start, cfg, target)
    actual = snapshot(end, cfg, target)
    for k in ROLES:
        before[k] = accounts(cfg['previous'][k])
    state, seen, flags, timeline = replay(before, rows, target)
    flags.update(temporary_grants(timeline))
    retiring = set(accounts(cfg['retiring']))
    for k in ROLES:
        seen.update(before[k]+plan[k])
    seen.update(retiring | {plan[k] for k in PENDING})
    check(len(seen) <= 32, 'too many principals')
    verify_grants(start, target['access'], before, seen)
    verify_grants(end, target['access'], state, seen)
    # These three context flags are snapshots, not part of event replay.
    for key in ('canonical_state', 'preparation', 'lp_exit'):
        state[key] = actual[key]
    check(all(state[k] == v for k, v in actual.items()), 'replay disagrees with final reads')
    for key in PENDING.values():
        if state[key] != ZERO:
            flags.add(key)
    if any(s['canonical_state'] or s['preparation'] or s['lp_exit'] for s in (before, actual)):
        flags.add('lifecycle_requires_separate_review')
    if not rows:
        flags.add('no_change_receipts')
    if before['pending_recipient'] != ZERO and state['recipient'] != before['recipient']:
        flags.add('initial_recipient_changed')
    for key in PENDING:
        if sum(item['action'] in ACCEPTS and ACCEPTS[item['action']] == key for item in timeline) > 1:
            flags.add(key+'_multiple_acceptances')
    if state['governance'] in state['keepers']:
        flags.add('governance_has_keeper_grant')
    for key in ROLES:
        if not state[key]:
            flags.add('no_'+key)
    for key, wanted in plan.items():
        if state[key] != wanted:
            flags.add('unexpected_'+key)
    previous = {before['governance']}
    previous.update(r['previous'] for r in timeline if r['action'] == 'GovernanceAccepted')
    previous.discard(state['governance'])
    for role in ROLES:
        if previous.intersection(state[role]):
            flags.add('outgoing_governor_retains_'+role)
    for key in (*ROLES, *PENDING, *PENDING.values()):
        active = state[key] if key in ROLES else [state[key]]
        if retiring.intersection(active):
            flags.add('retiring_'+key)
    return dict(before=before, after=state, checked_accounts=sorted(seen), changes=timeline,
                attention=sorted(flags), history_complete_verified=False, release_approved=False)


def inspect(rpc, cfg, witness=None):
    """First capture an interval. Independently re-read it and verify all receipts."""
    targets, plan = pins(cfg)
    readers = [HistoryReader(rpc, dict(cfg, observed_block=cfg[k])) for k in ('before', 'after')]
    fingerprint = docs.digest(docs.canonical(cfg))
    with request_scope(Budget(seconds=60, calls=256, posts=1024)):
        start, end = readers
        for reader in readers:
            reader.anchor()
        check(start.start['timestamp'] <= end.start['timestamp'] <= int(time())+60, 'chronology')
        first = start.start['number']+1
        if witness is None:
            rows = collect(end, targets, first)
            report = dict(schema=1, config_sha256=fingerprint, events=rows)
        else:
            check(type(witness) is dict and set(witness) == {'schema','config_sha256','events'}
                  and number(witness['schema']) == 1 and witness['config_sha256'] == fingerprint,
                  'witness')
            if witness['events'] == []:
                check(not collect(end, targets, first), 'missing events')
                rows = []
            else:
                rows = events.verify_events(end, witness['events'], [query(targets)], first)
                consistent_history(rows, [])
            report = compare(start, end, cfg, targets, plan, rows)
            report.update(schema=1, config_sha256=fingerprint, witness_sha256=docs.digest(docs.canonical(witness)),
                          interval={k: cfg[k] for k in ('chain_id','genesis_hash','before','after')})
        for reader in readers:
            reader.finish()
    return report
