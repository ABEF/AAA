"""Additional grouped Entry branches on the V12 ABI fixture. No HTTP or signer."""
import json
import unittest

from frontend_api.activation import ActivationInputError, ActivationTransactions
from zzz_ops.abi import keccak256
from zzz_ops.errors import RpcError
from frontend_api.service import Projection, ProjectionError
from tests_python.test_v12_preparation import setup, addr, data
from zzz_ops.rpc import Rpc


class EntryPortfolioTransport(unittest.TestCase):
    def preview(self, f, *, grouped, amend=None):
        transport = Rpc(['https://read.invalid'], 31337, retries=1)
        reads = []
        anchor = None

        def result(request):
            nonlocal anchor
            method, params = request['method'], request['params']
            if method == 'eth_chainId':
                return hex(31337)
            if method == 'eth_getBlockByHash':
                self.assertEqual(params, [anchor['hash'], False])
                return dict(anchor, gasLimit=hex(40_000_000))
            value = f.call(method, params)
            if method == 'eth_getBlockByNumber':
                anchor = value
            if method == 'eth_call':
                reads.append((params[0]['to'], params[0]['data']))
            return value

        def exchange(url, body):
            self.assertEqual(url, 'https://read.invalid')
            rows = json.loads(body)
            batch = type(rows) is list
            if batch:
                self.assertTrue(grouped and 1 <= len(rows) <= 16)
            replies = [dict(id=row['id'], jsonrpc='2.0', result=result(row))
                       for row in (rows if batch else [rows])]
            if amend:
                for request, reply in zip(rows if batch else [rows], replies, strict=True):
                    amend(request, reply, len(replies))
            return json.dumps(replies[::-1] if batch else replies[0]).encode()

        transport._read_http = exchange
        p = Projection(f.config, transport, clock=lambda: 4000)
        policy = dict(f.activation_config, schema=2)
        policy['fee_policy'] = dict(policy['fee_policy'], max_gas_limit='32000000',
                                    max_network_fee_wei=str(10**18))
        if grouped:
            policy['entry_rpc_batch'] = 1
        entry = ActivationTransactions(p, policy)
        draft = entry.prepare(f.request)
        self.assertEqual(draft['provenance'].pop('activation_configuration_sha256'), entry.config.identity)
        self.assertIs(p.rpc.inner, transport)
        return draft, reads

    def test_grouped_terms_keep_authority_and_amount_guards(self):
        for fault in ('owner', 'weight', 'pool', 'loss', 'policy', 'membership', 'cap'):
            with self.subTest(fault=fault):
                f = setup(self, increase=True)
                bad = {'owner': ('ownerOf(uint256)', int(addr(888), 16)),
                       'weight': ('weightOf(uint256)', 0),
                       'pool': ('isNativePool(bytes32)', 0),
                       'loss': ('contributionLossBps()', 1001),
                       'policy': ('entryFingerprint()', 1),
                       'membership': ('nftBucket(uint256)', 0),
                       'cap': ('contributionUSD(uint256)', 2**128-1)}[fault]
                hits = []
                def corrupt(request, reply, width):
                    if request['method'] != 'eth_call':
                        return
                    tx = request['params'][0]
                    if tx['data'][:10] == '0x'+keccak256(bad[0].encode())[:4].hex():
                        hits.append(width)
                        # Keep the configuration check intact. Alter only
                        # the independent second policy read for this NFT.
                        if fault != 'policy' or len(hits) == 2:
                            reply['result'] = '0x'+f'{bad[1]:064x}'
                with self.assertRaises((ProjectionError, ActivationInputError)):
                    self.preview(f, grouped=True, amend=corrupt)
                self.assertEqual(len(hits), 2 if fault=='policy' else 1)
                if fault != 'owner':
                    self.assertGreater(hits[-1], 1)
                self.assertEqual(f.trace_count, 0)

    def test_missing_or_malformed_grouped_monetary_row_never_retries_scalar(self):
        for signature in ('value(address,uint256)', 'policies(bytes32)',
                          'currentLPValue(uint256)', 'allowance(address,address)'):
            with self.subTest(signature=signature):
                f = setup(self, asset=addr(20))
                hits = []
                def truncate(request, reply, width):
                    if request['method']=='eth_call' and request['params'][0]['data'][:10] == (
                            '0x'+keccak256(signature.encode())[:4].hex()):
                        hits.append(width)
                        reply['result'] = reply['result'][:-2]
                with self.assertRaises(RpcError):
                    self.preview(f, grouped=True, amend=truncate)
                self.assertEqual(len(hits), 1)
                self.assertGreater(hits[0], 1)
                self.assertEqual(f.trace_count, 0)

    def test_execution_price_group_must_be_inactive_and_correctly_bound(self):
        for fault in ('executionActive()', 'executionSourceRevision()', 'executionStrategy()'):
            with self.subTest(fault=fault):
                f = setup(self, increase=True)
                hits = []
                def corrupt(request, reply, width):
                    if request['method']=='eth_call' and request['params'][0]['data']==data(fault):
                        hits.append(width)
                        # Deployment, LP routing, then execution-price verification.
                        if len(hits)==(3 if fault=='executionStrategy()' else 1):
                            reply['result'] = '0x'+f'{2**64:064x}'
                with self.assertRaises(ProjectionError):
                    self.preview(f, grouped=True, amend=corrupt)
                self.assertEqual(len(hits), 3 if fault=='executionStrategy()' else 1)
                self.assertGreater(min(hits), 1)
                self.assertEqual(f.trace_count, 0)

    def test_two_argument_plans_accept_only_bounded_value_and_allowance(self):
        from frontend_api.entry_rpc_batch import _currency, _getter
        from frontend_api.service import ZERO
        maximum = 2**128-1
        self.assertTrue(_getter(_currency('value(address,uint256)', ZERO, maximum)))
        self.assertTrue(_getter(_currency('value(address,uint256)', addr(20), 1)))
        self.assertTrue(_getter(data('allowance(address,address)', addr(30), addr(40))))
        for bad in (data('approve(address,uint256)', addr(40), 1),
                    _currency('value(address,uint256)', ZERO, 0),
                    _currency('value(address,uint256)', ZERO, 2**128),
                    _currency('allowance(address,address)', ZERO, addr(40)),
                    data('allowance(address,address)', addr(30), addr(40))[:74]+'0'*64,
                    data('value(address,uint256)', addr(20), 1)[:74]):
            self.assertFalse(_getter(bad))

    def test_residual_growth_uses_exact_zzz_allowance_at_the_checked_block(self):
        for short in (False, True):
            with self.subTest(one_unit_short=short):
                f = setup(self, increase=True, residual=True, asset=addr(20))
                seen = []
                def allowance(request, reply, width):
                    if request['method'] != 'eth_call':
                        return
                    tx = request['params'][0]
                    if tx['data']==data('allowance(address,address)', addr(30), f.c['entry']):
                        self.assertEqual(tx['to'], addr(20))
                        seen.append(width)
                        reply['result'] = '0x'+f'{f.amount-int(short):064x}'
                draft, _ = self.preview(f, grouped=True, amend=allowance)
                self.assertEqual(seen, [3])
                self.assertEqual([x['lp_token_id'] for x in
                                  draft['liquidity_context']['portfolio']['physical_legs']], ['123','124'])
                if short:
                    self.assertEqual(draft['kind'], 'approval_required')
                    self.assertEqual(draft['transaction']['data'],
                                     data('approve(address,uint256)', f.c['entry'], f.amount))
                    self.assertTrue(draft['approval_steps'][0]['reprepare_after_confirmation'])
                    self.assertEqual(f.trace_count, 0)
                else:
                    self.assertEqual(draft['kind'], 'activation_transaction')
                    self.assertEqual(draft['approval_steps'], [])
                    self.assertEqual(f.trace_count, 2)

    def test_existing_two_legs_keep_all_physical_reads(self):
        for growth in (False, True):
            with self.subTest(growth=growth):
                f = setup(self, increase=growth, residual=True)
                before, old = self.preview(f, grouped=False)
                after, new = self.preview(f, grouped=True)
                self.assertEqual(before, after)
                self.assertCountEqual(new, old)
                self.assertEqual(f.trace_count, 4)
                legs = after['liquidity_context']['portfolio']['physical_legs']
                self.assertEqual([x['lp_token_id'] for x in legs], ['123', '124'])
                for token in (123,124):
                    for role, signature in (('position_manager','ownerOf(uint256)'),
                                            ('position_manager','getPositionLiquidity(uint256)'),
                                            ('liquidity','amounts(uint256)')):
                        self.assertIn((f.c[role], data(signature, token)), new)

    def test_residual_custody_disagreement_stops_growth(self):
        f = setup(self, increase=True, residual=True)
        f.put(f.c['position_manager'], 'ownerOf(uint256)', (124,), (addr(888),))
        with self.assertRaisesRegex(ProjectionError, 'aggregate principal') as caught:
            self.preview(f, grouped=True)
        self.assertIn('residual custody', str(caught.exception.__cause__))
        self.assertEqual(f.trace_count, 0)

    def test_new_bucket_approval_has_no_phantom_main(self):
        f = setup(self, asset=addr(20), approval=True)
        f.put(f.c['vault'], 'poolBucket(bytes32)', (f.pool,), (0,))
        f.put(f.c['vault_canonical'], 'bucketIdentity(bytes32)', (f.pool,), (f.bucket,))
        f.put(f.c['strategy'], 'target(bytes32)', (f.pool,), (f.q.lower % 2**256, f.q.upper, 2**96))
        before, old = self.preview(f, grouped=False)
        after, new = self.preview(f, grouped=True)
        self.assertEqual(before, after)
        self.assertCountEqual(new, old)
        self.assertEqual(after['kind'], 'approval_required')
        self.assertEqual(after['liquidity_context']['range_basis'], 'proposed_initial_position')
        self.assertIsNone(after['liquidity_context']['portfolio'])
        self.assertEqual(f.trace_count, 0)
