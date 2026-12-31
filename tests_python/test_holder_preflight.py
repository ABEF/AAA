import copy
import unittest
from unittest.mock import patch

from zzz_ops.abi import calldata, keccak256
from zzz_ops.holder_preflight import digest, scan_page, summarize
from zzz_ops.rpc import RpcError
from zzz_ops.errors import WorkLimit


def addr(n): return '0x' + format(n, '040x')
def encoded(n): return '0x' + format(n, '064x')
def code_hash(raw): return '0x' + keccak256(bytes.fromhex(raw[2:])).hex()


class FakeRPC:
    def __init__(self, count=3):
        self.calls = []
        self.header = {'number': '0x64', 'hash': encoded(987), 'timestamp': '0x3e8'}
        self.chain, self.head, self.reorg, self.header_reads = 42, 112, False, 0
        self.cfg = {'chain_id': 42, 'block_number': 100, 'block_hash': self.header['hash'],
                    'minimum_confirmations': 12, 'source': self.binding(1, 2), 'destination': None}
        self.codes = {addr(1): '0x6001', addr(2): '0x6002', addr(3): '0x6001', addr(4): '0x6002',
                      addr(5): '0x6005', addr(6): '0x6006',
                      addr(10): '0x', addr(11): '0x60806040', addr(12): '0xef0100' + addr(77)[2:]}
        self.values = {}
        self.schema = int.from_bytes(keccak256(b'ZZZ_CANONICAL_SAME_CHAIN_EXACT_LP_SEADROP_FIXED_ART_V12'), 'big')
        for c, n, state, h in ((1, 2, 0, 5), (3, 4, 2, 6)):
            for sig, value, args in (
                ('module(bytes32)', n, ('0x' + keccak256(b'ZZZNFT').hex(),)),
                ('isSealed()', 1, ()), ('canonicalState()', state, ()),
                ('preparationActive()', 0, ()), ('preparationHash()', 0, ())):
                self.set(addr(c), sig, value, *args)
            self.set(addr(n), 'access()', c)
            self.set(addr(c), 'lpExitStarted()', 0)
            self.set(addr(c), 'canonicalHandoff()', h)
            self.set(addr(n), 'MINT_ARTWORK_PROFILE()', 3)
            self.set(addr(n), 'artworkOrderHash()', 1234)
            self.set(addr(h), 'access()', c)
            self.set(addr(h), 'SCHEMA()', self.schema)
            self.set(addr(h), 'phase()', 4 if state == 2 else 0)
            self.set(addr(h), 'handoffId()', 0)
            self.set(addr(h), 'deploymentCommitment()', 100+h)
        self.set(addr(6), 'incomingSource()', 1)
        self.set(addr(2), 'mintedCount()', count)
        for ordinal in range(1, count + 1):
            self.set(addr(2), 'tokenAtOrdinal(uint256)', ordinal * 100, ordinal)
            self.set(addr(2), 'mintOrdinalOf(uint256)', ordinal, ordinal * 100)
            self.set(addr(2), 'ownerOf(uint256)', 10 + (ordinal - 1) % 3, ordinal * 100)

    def freeze(self):
        self.cfg['destination'] = self.binding(3, 4)
        self.set(addr(1), 'canonicalState()', 1)
        self.set(addr(1), 'preparationActive()', 1)
        self.set(addr(1), 'preparationReadyDestination()', 1)
        self.set(addr(1), 'preparationHash()', 777)
        self.values[addr(1), calldata('preparationNotice()')] = '0x'+''.join(
            encoded(v)[2:] for v in (self.chain, 3, 106, 888))
        self.set(addr(5), 'phase()', 1)
        self.set(addr(5), 'destinationController()', 3)
        data = ''.join(encoded(i)[2:] for i in (self.schema, self.chain, 1, 5, 3, 6, 777, 106))
        for h in (5, 6):
            self.set(addr(h), 'handoffId()', int.from_bytes(keccak256(bytes.fromhex(data)), 'big'))

    @staticmethod
    def binding(c, n):
        return {'controller': addr(c), 'nft': addr(n),
                'controller_code_hash': code_hash('0x6001'), 'nft_code_hash': code_hash('0x6002')}

    def set(self, target, sig, value, *args):
        self.values[(target, calldata(sig, *args))] = encoded(value)

    def call(self, method, args):
        self.calls.append((method, args))
        if method == 'eth_chainId': return self.chain
        if method == 'eth_getBlockByNumber':
            if args[0] == 'latest': return {'number': hex(self.head)}
            self.header_reads += 1
            return dict(self.header, hash=encoded(998)) if self.reorg and self.header_reads > 1 else self.header.copy()
        if method in ('eth_call', 'eth_getCode'):
            assert args[1] == {'blockHash': self.cfg['block_hash'], 'requireCanonical': True}
            if method == 'eth_getCode': return self.codes[args[0]]
            return self.values[(args[0]['to'], args[0]['data'])]
        raise AssertionError('Unexpected or non-read method: ' + method)


class HolderPreflightTest(unittest.TestCase):
    def scan(self, rpc=None, **kwargs):
        rpc = rpc or FakeRPC()
        return scan_page(rpc, rpc.cfg, now=lambda: 1001, **kwargs)

    def test_inventory_flags_contract_and_delegated_owners_without_approving(self):
        rpc = FakeRPC(); page = self.scan(rpc); report = summarize([page])
        self.assertTrue(report['complete']); self.assertFalse(report['release_approved'])
        self.assertTrue(report['requires_frozen_rescan'])
        self.assertEqual([v['kind'] for v in report['unresolved_contract_holders']], ['contract', 'delegated_account'])
        self.assertEqual(report['unresolved_contract_holders'][1]['delegation_target'], addr(77))
        self.assertEqual(report['unresolved_contract_holders'][0]['token_ids'], ['200'])
        self.assertTrue(all(m in ('eth_chainId', 'eth_getBlockByNumber', 'eth_call', 'eth_getCode') for m, _ in rpc.calls))

    def test_empty_collection_is_complete_but_never_release_approval(self):
        report = summarize([self.scan(FakeRPC(0))])
        self.assertTrue(report['complete']); self.assertEqual(report['inventoried_nfts'], 0)
        self.assertFalse(report['release_approved'])

    def test_pages_detect_missing_and_complete_all_1000_without_supply_change(self):
        rpc = FakeRPC(1000)
        pages = [self.scan(rpc, first=i, limit=50) for i in range(1, 1001, 50)]
        report = summarize(pages)
        self.assertTrue(report['complete']); self.assertEqual(report['inventoried_nfts'], 1000)
        self.assertEqual(summarize(pages[:-1])['missing_ordinals'], list(range(951, 1001)))

    def test_frozen_source_and_explicit_inert_replacement_still_require_review(self):
        rpc = FakeRPC(); rpc.freeze()
        report = summarize([self.scan(rpc)])
        self.assertEqual(report['schema'], 2)
        self.assertEqual(report['snapshot']['source']['coordinator'], addr(5))
        self.assertEqual(report['snapshot']['destination']['incoming_source'], addr(1))
        self.assertFalse(report['requires_frozen_rescan']); self.assertFalse(report['replacement_not_supplied'])
        self.assertFalse(report['release_approved']); self.assertEqual(len(report['unresolved_contract_holders']), 2)

    def test_v12_attempt_and_peer_mismatches_refuse_before_inventoring(self):
        for target, signature, value in (
            (1, 'lpExitStarted()', 1), (2, 'MINT_ARTWORK_PROFILE()', 2),
            (4, 'artworkOrderHash()', 1235), (5, 'SCHEMA()', 99), (6, 'access()', 1),
            (5, 'destinationController()', 8), (6, 'incomingSource()', 7),
            (1, 'preparationReadyDestination()', 0), (1, 'preparationActive()', 0),
            (1, 'preparationHash()', 778), (6, 'deploymentCommitment()', 107),
            (5, 'handoffId()', 11), (6, 'handoffId()', 11), (6, 'phase()', 7), (5, 'phase()', 6)
        ):
            with self.subTest(signature=signature):
                rpc = FakeRPC(); rpc.freeze(); rpc.set(addr(target), signature, value)
                with self.assertRaises(RpcError):
                    self.scan(rpc)
                self.assertFalse(any(m=='eth_getCode' and a[0]==addr(10) for m,a in rpc.calls))
        rpc = FakeRPC(); rpc.freeze(); rpc.cfg['destination'] = None
        with self.assertRaises(RpcError): self.scan(rpc)
        rpc = FakeRPC(); rpc.freeze()
        for h in (5, 6):
            rpc.set(addr(h), 'handoffId()', 11)
        with self.assertRaises(RpcError): self.scan(rpc)

    def test_v12_preparation_settling_and_imported_phases(self):
        rpc = FakeRPC(); rpc.cfg['destination'] = rpc.binding(3, 4)
        # A previously imported source may retain the prior ID.
        rpc.set(addr(5), 'phase()', 5); rpc.set(addr(5), 'handoffId()', 101)
        self.assertTrue(summarize([self.scan(rpc)])['requires_frozen_rescan'])
        rpc.set(addr(6), 'handoffId()', 101)
        with self.assertRaises(RpcError): self.scan(rpc)
        rpc.freeze(); rpc.set(addr(5), 'phase()', 8)
        self.assertFalse(summarize([self.scan(rpc)])['release_approved'])
        rpc.set(addr(6), 'phase()', 2)
        with self.assertRaises(RpcError): self.scan(rpc)
        rpc.set(addr(5), 'phase()', 1)
        self.assertTrue(summarize([self.scan(rpc)])['complete'])

    def test_v12_owner_review_keeps_every_id_across_out_of_order_pages(self):
        rpc = FakeRPC(53); rpc.freeze()
        for i in range(1,54):
            owner = 1000+i
            rpc.codes[addr(owner)] = '0x'
            rpc.set(addr(2), 'ownerOf(uint256)', owner, i*100)
        # Wallet, multisig, incompatible escrow and delegated account must
        # remain flagged even when a later page arrives first.
        for owner in (1002,1003,1004):
            rpc.codes[addr(owner)] = '0x60806040' + addr(owner)[2:]
        rpc.codes[addr(1005)] = '0xef0100'+addr(77)[2:]
        for i in (51,52,53):
            rpc.set(addr(2), 'ownerOf(uint256)', 1004 if i != 52 else 1005, i*100)
        p = self.scan(rpc, limit=50)
        self.assertLessEqual(len(rpc.calls),256)
        q = self.scan(rpc, first=51)
        report = summarize([q,p])
        self.assertTrue(report['complete']); self.assertFalse(report['release_approved'])
        self.assertEqual([x['token_ids'] for x in report['unresolved_contract_holders']],
                         [['200'],['300'],['400','5100','5300'],['500','5200']])
        self.assertEqual(report['unresolved_contract_holders'][-1]['delegation_target'], addr(77))

    def test_v12_invalid_ordinal_and_zero_token_fail_closed(self):
        for sig, value, arg in [('tokenAtOrdinal(uint256)', 0, 1),
                                ('mintOrdinalOf(uint256)', 2, 100)]:
            rpc = FakeRPC(); rpc.set(addr(2), sig, value, arg)
            with self.assertRaises(RpcError): self.scan(rpc)

    def test_v12_rechecks_received_pages_even_with_valid_checksums(self):
        rpc = FakeRPC(); rpc.freeze()
        page = self.scan(rpc)
        for change in (
            lambda p: p.update(schema=1),
            lambda p: p['snapshot']['source'].update(handoff_id=encoded(123)),
            lambda p: p['rows'][0].update(token_id='0'),
            lambda p: p['rows'][1].update(owner=addr(11).replace('b', 'B')),
            lambda p: p['owners'][addr(12)].update(delegation_target=addr(78)),
            lambda p: p['owners'][addr(11)].update(kind='no_code_at_snapshot',code_size=0),
            lambda p: p['owners'][addr(10)].update(code_hash=encoded(5)),
        ):
            other = copy.deepcopy(page); change(other)
            other['sha256'] = digest({k:v for k,v in other.items() if k != 'sha256'})
            with self.assertRaises(ValueError): summarize([other])

    def test_wrong_chain_runtime_binding_unsealed_or_retired_rejected(self):
        mutations = [lambda r: setattr(r, 'chain', 43),
                     lambda r: r.codes.update({addr(2): '0x00'}),
                     lambda r: r.set(addr(2), 'access()', 9),
                     lambda r: r.set(addr(1), 'isSealed()', 0),
                     lambda r: r.set(addr(1), 'canonicalState()', 3)]
        for mutate in mutations:
            rpc = FakeRPC(); mutate(rpc)
            with self.subTest(mutate=mutate), self.assertRaises(RpcError): self.scan(rpc)

    def test_reorg_and_missing_confirmations_rejected_after_reads(self):
        rpc = FakeRPC(); rpc.reorg = True
        with self.assertRaises(RpcError): self.scan(rpc)
        rpc = FakeRPC(); rpc.head = 111
        with self.assertRaises(RpcError): self.scan(rpc)

    def test_future_header_and_wrong_anchor_rejected(self):
        rpc = FakeRPC(); rpc.header['timestamp'] = '0xffff'
        with self.assertRaises(RpcError): self.scan(rpc)
        rpc = FakeRPC(); rpc.header['hash'] = encoded(123)
        with self.assertRaises(RpcError): self.scan(rpc)

    def test_zero_owner_duplicate_tokens_bad_code_rejected(self):
        for mutate in (
            lambda r: r.set(addr(2), 'ownerOf(uint256)', 0, 100),
            lambda r: r.set(addr(2), 'tokenAtOrdinal(uint256)', 100, 2),
            lambda r: r.codes.update({addr(11): '0xBAD'})):
            rpc = FakeRPC(); mutate(rpc)
            with self.assertRaises(RpcError): self.scan(rpc)

    def test_invalid_bounds_rejected_before_scanning(self):
        for args in ({'first': 0}, {'first': True}, {'limit': 51}, {'first': 1001}):
            with self.assertRaises(ValueError): self.scan(**args)
        rpc = FakeRPC(); rpc.set(addr(2), 'mintedCount()', 1001)
        with self.assertRaises(ValueError): self.scan(rpc)
        with self.assertRaises(ValueError): self.scan(FakeRPC(), first=4)

    def test_mixed_or_corrupted_pages_and_duplicate_rows_rejected(self):
        p = self.scan(limit=1); q = self.scan(first=2)
        with self.assertRaises(ValueError): summarize([p, p])
        corrupt = copy.deepcopy(q); corrupt['rows'][0]['owner'] = addr(99)
        with self.assertRaises(ValueError): summarize([p, corrupt])
        q['snapshot']['block_hash'] = encoded(999); q['sha256'] = digest({k: v for k, v in q.items() if k != 'sha256'})
        with self.assertRaises(ValueError): summarize([p, q])

    def test_replacement_must_be_distinct_sealed_and_inert(self):
        rpc = FakeRPC(); rpc.cfg['destination'] = rpc.cfg['source']
        with self.assertRaises(RpcError): self.scan(rpc)
        rpc = FakeRPC(); rpc.cfg['destination'] = rpc.binding(3, 4); rpc.set(addr(3), 'canonicalState()', 0)
        with self.assertRaises(RpcError): self.scan(rpc)

    def test_work_limit_propagates_without_partial_success(self):
        with patch('zzz_ops.holder_preflight.BudgetedRPC.call', side_effect=WorkLimit('deadline')):
            with self.assertRaises(WorkLimit): self.scan()


if __name__ == '__main__': unittest.main()
