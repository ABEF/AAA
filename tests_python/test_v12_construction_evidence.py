"""V12 local deployment evidence controls. Synthetic wire records, no node or RPC."""
from copy import deepcopy
import importlib.util
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from zzz_ops import deployment_plan as plan


def load_script(name):
    spec = importlib.util.spec_from_file_location(name, plan.ROOT / 'scripts' / (name + '.py'))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


check = load_script('check-local-deployment-evidence')
runner = load_script('rehearse-local-deployment')
V12 = plan.FIXED_ARTWORK_BUILD_PROFILE


def rpc(method, params, result):
    return {'request': {'method': method, 'params': deepcopy(params)},
            'response': {'result': deepcopy(result)}}


def preflight(factories):
    nonce = {runner.SENDER: '0x1' if factories else '0x0'}
    nonce.update({account: '0x1' for account in factories})
    row = dict(estimated_gas=100001, padding_bps=12500, simulation_return='0x610000',
               nonce_before=nonce)
    full = {'from': runner.SENDER, 'gas': hex(32_000_000), 'value': '0x0', 'data': '0x6000'}
    padded = dict(full, gas=hex(125002))
    send = dict(padded, gasPrice='0x145', nonce=nonce[runner.SENDER])
    reads = [rpc('eth_getTransactionCount', [a, 'latest'], n) for a, n in nonce.items()]
    wire = reads + [
        rpc('eth_call', [full, 'latest'], '0x610000'),
        rpc('eth_estimateGas', [full], hex(100001)),
        rpc('eth_call', [padded, 'latest'], '0x610000')
    ] + deepcopy(reads) + [rpc('eth_gasPrice', [], '0x145')]
    return wire, send, row


class V12ConstructionEvidenceTests(unittest.TestCase):
    def test_exact_preflights_before_and_after_factory_creation(self):
        for factories in ((), ('0x' + 'ab' * 20, '0x' + 'cd' * 20)):
            wire, send, row = preflight(factories)
            check.check_fixed_preflight(wire, send, row, factories)
            # A matching payload is insufficient if the order, ceiling, fees,
            # estimate, nonce witnesses or result belongs to another operation.
            i = len(factories) + 1
            for name, change in (
                ('missing estimate', lambda w: w.pop(i+1)),
                ('split calls', lambda w: w.insert(i+1, rpc('eth_chainId', [], '0x1237'))),
                ('repeated estimate', lambda w: w.insert(i+1, deepcopy(w[i+1]))),
                ('simulation with nonce', lambda w: w[i]['request']['params'][0].update(nonce='0x0')),
                ('wrong estimate input', lambda w: w[i+1]['request']['params'][0].update(data='0x6001')),
                ('wrong estimate result', lambda w: w[i+1]['response'].update(result=hex(100002))),
                ('full cap as padded', lambda w: w[i+2]['request']['params'][0].update(gas=hex(32_000_000))),
                ('different return', lambda w: w[i+2]['response'].update(result='0x')),
                ('changed nonce', lambda w: w[-2]['response'].update(result='0x2')),
                ('mismatched price', lambda w: w[-1]['response'].update(result='0x1')),
            ):
                altered = deepcopy(wire)
                change(altered)
                with self.subTest(factories=len(factories), change=name), self.assertRaises(ValueError):
                    check.check_fixed_preflight(altered, send, row, factories)
            with self.assertRaisesRegex(ValueError, 'nonce inventory'):
                check.check_fixed_preflight(wire, dict(send, nonce='0x3'), row, factories)

    def test_create_trace_is_bound_to_wire_hash_receipt_and_simulated_output(self):
        txhash = '0x' + '12' * 32
        trace = dict(type='CREATE', to='0x' + 'ab' * 20, output='0x6000', calls=[])
        receipt = dict(contractAddress=trace['to'])
        record = rpc('debug_traceTransaction', [txhash, {'tracer': 'callTracer'}], trace)
        check.check_fixed_trace([record], txhash, trace, receipt, '0x6000')
        wrong_type = dict(trace, type='CALL')
        for name, wire, tx, root, received, simulated in (
            ('repeated', [record, record], txhash, trace, receipt, '0x6000'),
            ('other hash', [record], '0x' + '34' * 32, trace, receipt, '0x6000'),
            ('other contract', [record], txhash, trace, dict(contractAddress=runner.SENDER), '0x6000'),
            ('other output', [record], txhash, trace, receipt, '0x6001'),
            ('detached trace', [record], txhash, dict(trace, calls=[{}]), receipt, '0x6000'),
            ('not CREATE', [rpc('debug_traceTransaction', record['request']['params'], wrong_type)],
             txhash, wrong_type, receipt, '0x6000'),
        ):
            with self.subTest(case=name), self.assertRaisesRegex(ValueError, 'V12 trace'):
                check.check_fixed_trace(wire, tx, root, received, simulated)

    def test_runner_and_checker_agree_on_exact_v12_getters_and_refuse_drift(self):
        addresses = {role: '0x' + f'{i:040x}'
                     for i, role in enumerate(check.constructor_specifications(), 1)}
        inputs = dict(plan.NATIVE, governance=runner.SENDER, mint_recipient=runner.PAYEE,
                      keeper=runner.KEEPER, guardian=runner.GUARDIAN, seadrop=plan.SEADROP,
                      seadrop_codehash=plan.SEADROP_HASH, base_uri='ar://' + 'A' * 43 + '/fixture/')
        ledger = b'fixture'
        expected = check.expected_bindings(addresses, inputs, ledger, build_profile=V12)
        self.assertEqual(len(expected), 124)
        self.assertNotIn(('nft', 'randomnessConfigured()', ()), expected)
        self.assertEqual(expected['nft', 'artworkOrderHash()', ()][0],
                         '0x971234fbc413a456b1c55820f805b7e4026206930c37c8bc7ef10a89353f3646')
        self.assertEqual(expected['protocol_policy', 'mintFingerprint()', ()],
                         expected['protocol_policy', 'saleFingerprint()', ()])
        responses = {}
        for (role, signature, args), (value, _) in expected.items():
            types = signature.split('(')[1][:-1].split(',') if args else ()
            responses[addresses[role], check.call(signature, types, args)] = value
        wire = []

        def capture(method, params):
            tx, block = params
            self.assertEqual((method, block), ('eth_call', 'latest'))
            value = responses[tx['to'], tx['data']]
            wire.append(rpc(method, params, value))
            return value

        # Only the two boundary words are read here. Full order admission is
        # the source assembler's responsibility, outside this synthetic fixture.
        order = '0821' + '0000' * 998 + '0008'
        source = {'src/libraries/ZZZFixedArtwork.sol': {'content': f'ORDER = hex"{order}";'}}
        contract = {'evm': {'bytecode': {'object': ledger.hex()}}}
        artifacts = SimpleNamespace(profile=V12, input={'sources': source},
                                    contract=lambda _: (None, contract))
        case = runner.Rehearsal(SimpleNamespace(wire=capture), artifacts, None)
        case.inputs = inputs
        rows = case.bindings(addresses)
        self.assertEqual(len(rows), len(wire))
        check.check_bindings(rows, wire, addresses, inputs, ledger, build_profile=V12)
        i = next(i for i, row in enumerate(rows) if row['signature'] == 'artworkOrderHash()')
        for name, edit in (
            ('stale block', lambda w: w[i]['request']['params'].__setitem__(1, '0x1')),
            ('state override', lambda w: w[i]['request']['params'].append({})),
            ('duplicate getter', lambda w: w.append(deepcopy(w[i]))),
        ):
            altered = deepcopy(wire)
            edit(altered)
            with self.subTest(case=name), self.assertRaisesRegex(ValueError, 'final getter'):
                check.check_bindings(rows, altered, addresses, inputs, ledger, build_profile=V12)
        rows[i]['actual'] = rows[i]['expected'] = wire[i]['response']['result'] = '0x' + 'ff' * 32
        with self.assertRaisesRegex(ValueError, 'Independent binding'):
            check.check_bindings(rows, wire, addresses, inputs, ledger, build_profile=V12)

    def test_runner_rejects_missing_or_mixed_capsule_before_starting_any_process(self):
        with tempfile.TemporaryDirectory() as work, patch.object(runner, 'Node') as node:
            output = Path(work) / 'unused'
            missing = ['--source-capsule', str(Path(work) / 'not-an-assembly')]
            for profile, args, reason in (
                (V12, [], 'fixed_artwork_source_capsule_mismatch'),
                (plan.COMPACT_BUILD_PROFILE, missing, 'fixed_artwork_source_capsule_mismatch'),
                (V12, missing, 'source_capsule_path'),
            ):
                with self.subTest(profile=profile, args=args), self.assertRaisesRegex(plan.PlanError, reason):
                    runner.main(['--anvil', 'unused-anvil.exe', '--build-profile', profile,
                                 '--output', str(output), *args])
                self.assertFalse(output.exists())
            node.assert_not_called()
