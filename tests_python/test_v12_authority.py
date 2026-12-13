"""Focused V12 controller history fixtures. No signing, chain or service."""
from copy import deepcopy
from unittest import TestCase

from zzz_ops import production_observer as chain, v12_authority as history
from zzz_ops.abi import calldata, keccak256
from zzz_ops.deployment_sequence import create_address
from zzz_ops.errors import WorkLimit
from zzz_ops.work_budget import Budget, request_scope


MODULES = dict(vault='ZZZVault', nft='ZZZNFT', liquidity='ZZZLiquidityManager', rewards='ZZZRewards',
               membership='ZZZMembership', fees='ZZZFeeController', strategy='ZZZStrategy',
               compounder='ZZZCompounder', buyback='ZZZBuyback', migration='ZZZMigration',
               oracle='ZZZOracle', pools='ZZZPoolRegistry', canonical='ZZZCanonicalHandoff',
               nft_canonical='ZZZNFTCanonical', vault_canonical='ZZZVaultCanonical',
               fees_canonical='ZZZFeesCanonical')


def _addr(i):
    return '0x'+format(i, '040x')


def _word(value):
    return '0x'+format(int(value, 16) if isinstance(value, str) else value, '064x')


def _hash(text):
    return '0x'+keccak256(text.encode()).hex()


class HistoryFixture:
    """Supplement a graph fixture with direct-CREATE and event-block responses."""
    def __init__(self, binding_plan, addresses, access_creation_hex, *, nonce=0):
        self.plan = binding_plan
        self.access = addresses['access']
        self.history = {'events': []}
        self.extra_events = []
        base = binding_plan['policy_plan']
        self.anchor = base['observed_block']
        self.keeper = base['lp_rewards']['keeper']
        self.guardian = binding_plan['guardian']
        self.bootstrap = base['bootstrap']
        self.governance = base['governance']
        self.add(1, 'KeeperChanged(address,bool)', _word(self.keeper), data=_word(1))
        self.add(1, 'GuardianChanged(address,bool)', _word(self.guardian), data=_word(1), index=1)
        first = self.history['events'][0]
        self.tx = {'from': self.bootstrap, 'to': None, 'nonce': hex(nonce), 'value': '0x0',
                   'hash': first['transactionHash'], 'chainId': hex(4663),
                   'transactionIndex': '0x0', 'blockNumber': '0x1', 'blockHash': first['blockHash'],
                   'input': '0x'+access_creation_hex+''.join(_word(a)[2:] for a in
                                                          (self.governance, self.keeper, self.guardian))}
        for i, (role, identifier) in enumerate(MODULES.items(), 2):
            self.add(i, 'ModuleBound(bytes32,address)', _hash(identifier), _word(addresses[role]))
        self.add(18, 'ProtocolPolicyBound(address,bytes32)', _word(addresses['protocol_policy']),
                 data=base['contracts']['protocol_policy']['runtime_keccak256'])
        self.add(19, 'PauseChanged(bool)', data=_word(int(base['protocol_paused'])))
        self.getters = {calldata(k+'()'): _word(v) for k, v in
                        [('bootstrap', self.bootstrap), ('governance', self.governance),
                         ('paused', base['protocol_paused']), ('pendingGovernance', 0), ('isSealed', 0)]}
        self.getters[calldata('keepers(address)', self.keeper)] = _word(1)
        self.getters[calldata('guardians(address)', self.guardian)] = _word(1)
        self.scans = []

    def add(self, height, event, *topics, data='0x', index=0):
        self.history['events'].append(dict(address=self.access, transactionHash=_word(10000+height),
                                          blockHash=_word(20000+height), blockNumber=hex(height),
                                          transactionIndex='0x0', logIndex=hex(index),
                                          topics=[_hash(event), *topics], data=data))

    def call(self, method, params):
        events = self.history['events'] + self.extra_events
        if method == 'eth_getTransactionByHash':
            assert params == [self.tx['hash']]
            return deepcopy(self.tx)
        if method == 'eth_getLogs':
            query, = params
            start, end = int(query['fromBlock'], 16), int(query['toBlock'], 16)
            self.scans.append((start, end))
            targets = query['address']
            if isinstance(targets, str):
                targets = [targets]
            pattern = query.get('topics', [])
            return [dict(e, removed=False) for e in events if e['address'] in targets and
                    start <= int(e['blockNumber'], 16) <= end and len(pattern) <= len(e['topics']) and
                    all(x is None or (y in x if isinstance(x, list) else x == y)
                        for x, y in zip(pattern, e['topics']))]
        if method == 'eth_getBlockByNumber':
            tag, full = params
            assert full is False
            rows = [e for e in events if e['blockNumber'] == tag]
            return dict(number=tag, timestamp=tag, hash=rows[0]['blockHash'],
                        transactions=list(dict.fromkeys(e['transactionHash'] for e in rows)))
        if method == 'eth_getTransactionReceipt':
            rows = [e for e in events if e['transactionHash'] == params[0]]
            first = rows[0]
            creation = params[0] == self.tx['hash']
            return {'transactionHash': params[0], 'status': '0x1', 'blockHash': first['blockHash'],
                    'blockNumber': first['blockNumber'], 'transactionIndex': first['transactionIndex'],
                    'logs': deepcopy(rows), 'from': self.bootstrap, 'to': None if creation else first['address'],
                    'contractAddress': self.access if creation else None}
        assert params[1] == {'blockHash': self.anchor['hash'], 'requireCanonical': True}
        if method == 'eth_getCode':
            assert params[0] == self.access
            return '0x'+b'access'.hex()
        assert method == 'eth_call' and params[0]['to'] == self.access
        data = params[0]['data']
        if data not in self.getters:
            assert data[:10] in {calldata(fn, self.keeper)[:10] for fn in ('keepers(address)', 'guardians(address)')}
        return self.getters.get(data, _word(0))


class _Reader(chain.Observer):
    def request(self, method, params):
        if method in ('eth_getTransactionByHash', 'eth_getTransactionReceipt', 'eth_getLogs'):
            return self.rpc.call(method, params)
        return super().request(method, params)


class AuthorityHistoryTests(TestCase):
    def setUp(self):
        self.addresses = {k: _addr(i) for i, k in enumerate(MODULES, 10)}
        self.addresses.update(access=create_address(_addr(1), 0), protocol_policy=_addr(5))
        self.base = dict(governance=_addr(2), bootstrap=_addr(1), protocol_paused=True,
                         lp_rewards=dict(keeper=_addr(3)), observed_block=dict(number=4001, hash=_word(999)),
                         contracts=dict(access=dict(runtime_keccak256=_hash('access')),
                                        protocol_policy=dict(runtime_keccak256=_hash('policy'))))
        self.plan = dict(policy_plan=self.base, guardian=_addr(4))
        self.rpc = HistoryFixture(self.plan, self.addresses, '6080')
        self.events = self.rpc.history['events']

    def run_review(self, *, witness=None, alter=None, calls=256):
        def response(method, params):
            value = self.rpc.call(method, params)
            return alter(method, value) if alter else value
        client = type('Client', (), {'call': staticmethod(response)})()
        reader = _Reader(client, self.base)
        reader.start = self.base['observed_block']
        reader.block = {'blockHash': reader.start['hash'], 'requireCanonical': True}
        with request_scope(Budget(seconds=60, calls=calls, posts=512)):
            return history.observe(reader, self.plan, self.addresses,
                                   self.rpc.history if witness is None else witness, '6080')

    def test_graph_queries_share_one_receipt_with_interleaved_topics(self):
        # A protocol transaction can emit both module logs and NFT-specific
        # SeaDrop logs. Retain the interleaving and exclude other collections.
        a, b = _hash('One(address)'), _hash('Two(address)')
        common = dict(blockNumber='0x14', blockHash=_word(720), transactionHash=_word(721),
                      transactionIndex='0x0', data='0x')
        self.rpc.extra_events = [
            dict(common, address=_addr(51), logIndex='0x0', topics=[a, _word(52)]),
            dict(common, address=_addr(53), logIndex='0x1', topics=[b, _word(52)]),
            dict(common, address=_addr(53), logIndex='0x2', topics=[a, _word(59)]),
            dict(common, address=_addr(54), logIndex='0x3', topics=[b, _word(55)])]
        queries = [{'address': [_addr(51), _addr(54)], 'topics': [[a,b]]},
                   {'address': _addr(53), 'topics': [None, _word(52)]}]
        expected = [self.rpc.extra_events[i] for i in (0, 1, 3)]
        reader = _Reader(self.rpc, self.base)
        reader.start = self.base['observed_block']
        with request_scope(Budget(seconds=60, calls=6, posts=512)):
            self.assertEqual(history.verify_events(reader, expected, queries, 20), expected)
        self.assertEqual(self.rpc.scans, [(20, 2019), (2020, 4001)]*2)
        with self.assertRaisesRegex(ValueError, 'review order'):
            history.verify_events(reader, expected[::-1], queries, 20)
        with self.assertRaisesRegex(ValueError, 'review emitter'):
            history.verify_events(reader, self.rpc.extra_events, queries, 20)

    def test_creation_through_anchor_includes_empty_tail_and_last_block(self):
        self.rpc.add(4001, 'PauseChanged(bool)', data=_word(1))
        self.events[-1]['blockHash'] = _word(999)
        result = self.run_review()
        self.assertEqual(self.rpc.scans, [(1, 2000), (2001, 4000), (4001, 4001)])
        self.assertEqual((result['access_event_count'], result['access_receipt_count']), (21, 20))
        self.assertEqual(result['access_history_end'], 4001)

    def test_temporary_grants_and_cancelled_and_accepted_governance(self):
        self.rpc.add(20, 'KeeperChanged(address,bool)', _word(40), data=_word(1))
        self.rpc.add(21, 'KeeperChanged(address,bool)', _word(40), data=_word(0))
        self.rpc.add(22, 'GuardianChanged(address,bool)', _word(41), data=_word(1))
        self.rpc.add(23, 'GuardianChanged(address,bool)', _word(41), data=_word(0))
        self.rpc.add(24, 'GovernanceProposed(address,address)', _word(2), _word(42))
        self.rpc.add(25, 'GovernanceProposed(address,address)', _word(2), _word(0))
        self.rpc.add(26, 'GovernanceProposed(address,address)', _word(2), _word(43))
        self.rpc.add(27, 'GovernanceAccepted(address,address)', _word(2), _word(43))
        self.base['governance'] = _addr(43)
        self.rpc.getters[calldata('governance()')] = _word(43)
        result = self.run_review()
        self.assertEqual((result['keeper_accounts_seen'], result['guardian_accounts_seen'],
                          result['governance_acceptances']), (2, 2, 1))
        nominee = calldata('keepers(address)', _addr(42))
        self.rpc.getters[nominee] = _word(1)
        with self.assertRaisesRegex(ValueError, 'grant readback'):
            self.run_review()
        del self.rpc.getters[nominee]
        self.rpc.getters[calldata('guardians(address)', _addr(40))] = _word(1)
        with self.assertRaisesRegex(ValueError, 'grant readback'):
            self.run_review()

    def test_unexpected_and_unreviewed_grants_even_when_revoked(self):
        original = deepcopy(self.rpc.history)
        for role in ('Keeper', 'Guardian'):
            self.rpc.add(25, role+'Changed(address,bool)', _word(55), data=_word(1))
            with self.subTest(role=role), self.assertRaisesRegex(ValueError, 'unexpected grants'):
                self.run_review()
            self.rpc.add(26, role+'Changed(address,bool)', _word(55), data=_word(0))
            with self.subTest(role=role), self.assertRaisesRegex(ValueError, 'extra or missing scan'):
                self.run_review(witness=original)
            del self.events[-2:]

    def test_pending_nominee_invalid_previous_and_unproposed_acceptance(self):
        for event, previous, target in [('GovernanceProposed', 2, 44), ('GovernanceProposed', 50, 0),
                                        ('GovernanceAccepted', 2, 44), ('GovernanceAccepted', 2, 0)]:
            self.rpc.add(26, event+'(address,address)', _word(previous), _word(target))
            with self.subTest(event=event, target=target), self.assertRaises(ValueError):
                self.run_review()
            self.events.pop()

    def test_missing_constructor_duplicate_binding_invalid_boolean_or_sealed(self):
        original = deepcopy(self.events)
        for index, field, value in [(0, 'data', _word(0)), (1, 'topics', self.events[0]['topics']),
                                    (3, 'topics', self.events[2]['topics']), (-2, 'data', _word(7)),
                                    (-1, 'data', _word(2)), (-1, 'topics', [_hash('SystemSealed()')]),
                                    (-1, 'removed', True), (-1, 'transactionIndex', '0x00'),
                                    (0, 'topics', [self.events[0]['topics'][0], _word(2**160+3)])]:
            self.events[index][field] = value
            with self.subTest(index=index, field=field), self.assertRaises(ValueError):
                self.run_review()
            self.events[:] = deepcopy(original)
        del self.events[2]
        with self.assertRaisesRegex(ValueError, 'final authority'):
            self.run_review()

    def test_bad_creation_sender_nonce_initcode_or_receipt_refused(self):
        for field, value in [('from', _addr(9)), ('nonce', '0x1'), ('chainId', '0x1'), ('to', self.rpc.access),
                             ('input', self.rpc.tx['input'].replace('6080', '6081', 1)),
                             ('input', self.rpc.tx['input'][:-64]+_word(44)[2:])]:
            with self.subTest(field=field), self.assertRaises(ValueError):
                self.run_review(alter=lambda m, v: dict(v, **{field:value}) if m == 'eth_getTransactionByHash' else v)

    def test_range_omissions_and_bad_receipt_or_canonical_locator(self):
        for method, change in [
                ('eth_getLogs', lambda rows: rows[:-1]),
                ('eth_getLogs', lambda rows: list(reversed(rows))),
                ('eth_getBlockByNumber', lambda r: dict(r, transactions=[_word(66)])),
                ('eth_getBlockByNumber', lambda r: dict(r, hash=_word(66))),
                ('eth_getTransactionReceipt', lambda r: dict(r, status='0x0')),
                ('eth_getTransactionReceipt', lambda r: dict(r, contractAddress=_addr(9))),
                ('eth_getTransactionReceipt', lambda r: dict(r, logs=r['logs']*2)),
                ('eth_getTransactionReceipt', lambda r: dict(r, logs=[])),
                ('eth_getTransactionReceipt', lambda r: dict(r, blockNumber='0x5'))]:
            with self.subTest(method=method), self.assertRaises(ValueError):
                self.run_review(alter=lambda m, v: change(v) if m == method else v)

    def test_empty_oversize_or_nonmonotonic_evidence_and_budget_fail_closed(self):
        for events in [[], self.events*13, self.events[::-1], self.events[:2]*2]:
            with self.subTest(length=len(events)), self.assertRaises(ValueError):
                self.run_review(witness={'events': events})
        with self.assertRaises(WorkLimit):
            self.run_review(calls=10)
        self.rpc.scans.clear()
        self.base['observed_block']['number'] = 1_000_000
        with self.assertRaisesRegex(ValueError, 'history budget'):
            self.run_review()
        self.assertEqual(self.rpc.scans, [])
