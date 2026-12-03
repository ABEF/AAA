"""Offline exact normal-CREATE/runtime proof for the closed 39-instance graph.

No compiler, EVM, RPC or transaction is run. Successful local creation traces and
recorded eth_getCode replies are trusted observations whose original byte hashes
are checked. This does not independently prove provider honesty, configuration,
sealing, entitlements, transaction fees or gas admission. No immutable/metadata
bytes are masked: the exact normal creation object executes its constructor.
"""
from __future__ import annotations

import argparse
import copy
import gzip
import hashlib
import json
import math
from pathlib import Path
import re
import sys

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[3]
PROFILE = 'activation-bitmap-20261202'
BUILD = ROOT / 'evidence/activation-q03-20261202/build'
PINS = {
    'compiler-input.json.gz': '5937ca7e8b735d983ee70af06676675536ce6be016437af30a7459707a105189',
    'compiler-output.json.gz': '7c2da047f9dd67cd9aaa08439b46062412cba2e283a2b51f47d2b6facefc1ebf',
    'normal-size-evidence.json': 'a662db79f6bfcb600e3e200dbf216915e5a5709e7ad14b34901178f76cf4ce69',
    'START.json': '8f94c7e1fbc99d666e060c0c440067bc1de6d8fff0448c32783637b9fedb4173',
}
RAW_INPUT_SHA = '3f749780be7db0bfd0e3828d3a8761f423220a94087ef05a21051c3f3bee04e1'
RAW_OUTPUT_SHA = '4f138f57851613554eda09521fca80d2e8b34cec6c77d01185b27eed67f4f2a4'
ABI_SHA = 'c4c755f1a9bf8db70b1ecb81e2b4e6765581961289f6f550502983e375293d91'
FACTORY_SHA = 'b0ce90256939cc02e727cf5e89fc2df9e649b2c6b97dd3e0073157ac0eef7a86'
ZERO = '0x' + '0' * 40
NATIVE = {'pool_manager': '0x8366a39cc670b4001a1121b8f6a443a643e40951',
          'position_manager': '0x58daec3116aae6d93017baaea7749052e8a04fa7',
          'state_view': '0xf3334192d15450cdd385c8b70e03f9a6bd9e673b',
          'permit2': '0x000000000022d473030f116ddee9f6b43ac78ba3',
          'zzz': '0x7dbf38976f6d3b9c529e7d9484a71898b409ee6a'}
INPUT_KEYS = {'governance', 'keeper', 'guardian', 'mint_recipient', 'sequencer',
              *NATIVE, 'seadrop', 'seadrop_codehash', 'base_uri', 'buyback_maximum_trade_usd'}
# Independently closed role/constructor graph; no production planner dispatch.
TOP = (
 ('access', 'ZZZAccessController', ('i:governance', 'i:keeper', 'i:guardian')),
 ('protocol_policy', 'ZZZProtocolPolicy', ('p:access', 'i:mint_recipient')),
 ('migration_budget', 'ZZZMigrationBudget', ('p:access',)),
 ('metadata_renderer', 'ZZZNFTMetadata', ('p:access',)),
 ('portfolio_policy', 'ZZZPortfolioPolicy', ('p:access',)),
 ('rebalance_confirmation', 'ZZZRebalanceConfirmation', ('p:access',)),
 ('balancing_router', 'ZZZLPBalancer', ('p:access', 'i:pool_manager', 'i:state_view')),
 ('oracle', 'ZZZOracle', ('p:access', 'i:sequencer')),
 ('liquidity', 'ZZZLiquidityManager', ('p:access', 'i:position_manager', 'i:state_view', 'i:pool_manager', 'i:permit2', 'p:balancing_router')),
 ('pools', 'ZZZPoolRegistry', ('p:access',)),
 ('strategy', 'ZZZStrategy', ('p:access', 'p:portfolio_policy', 'p:rebalance_confirmation')),
 ('vault', 'ZZZVault', ('p:access', 'chain', 'p:migration_budget')),
 ('rewards', 'ZZZRewards', ('p:access',)), ('fees', 'ZZZFeeController', ('p:access',)),
 ('membership', 'ZZZMembership', ('p:access',)), ('migration', 'ZZZMigration', ('p:access',)),
 ('compounder', 'ZZZCompounder', ('p:access',)),
 ('buyback', 'ZZZBuyback', ('p:access', 'i:zzz', 'i:buyback_maximum_trade_usd')),
 ('nft', 'ZZZNFT', ('p:access', 'i:base_uri', 'p:metadata_renderer')),
 ('nft_canonical', 'ZZZNFTCanonical', ('p:access', 'p:nft')),
 ('vault_canonical', 'ZZZVaultCanonical', ('p:access', 'p:vault', 'chain')),
 ('fees_canonical', 'ZZZFeesCanonical', ('p:access', 'p:fees')),
 ('canonical', 'ZZZCanonicalHandoff', ('p:access',)),
 ('lp_converter', 'ZZZLPRewardConverter', ('p:access', 'p:rewards', 'zero')),
 ('seadrop_mint', 'ZZZSeaDropMint', ('p:access', 'p:nft', 'i:seadrop', 'i:seadrop_codehash')),
)
INTERNAL = (
 ('royalty_factory', 'ZZZRoyaltyFactory', 'access', ()),
 ('activation_assets_factory', 'ZZZActivationAssetsFactory', 'access', ()),
 ('lp_balance_math', 'ZZZLPBalanceMath', 'balancing_router', ()),
 ('lp_position_executor', 'ZZZLPPositionExecutor', 'liquidity', ('p:access', 'i:position_manager', 'i:state_view', 'i:pool_manager', 'i:permit2', 'p:balancing_router')),
 ('contribution_pricing', 'ZZZContributionPricing', 'oracle', ('p:access', 'p:oracle')),
 ('activation_assets', 'ZZZActivationAssets', 'activation_assets_factory', ('p:access', 'p:pools')),
 ('activation_entry', 'ZZZActivationEntry', 'pools', ('p:access', 'p:pools', 'p:activation_assets')),
 ('royalty_rewards', 'ZZZRoyaltyRewards', 'royalty_factory', ('p:nft',)),
 ('claim_router', 'ZZZClaimRouter', 'nft', ('p:access', 'p:nft', 'p:royalty_rewards')),
 ('rewards_canonical', 'ZZZRewardsCanonical', 'rewards', ('p:access',)),
 ('custody_validation', 'ZZZCustodyValidation', 'migration', ('p:access',)),
 ('lp_v4_executor', 'ZZZV4RouteExecutor', 'lp_converter', ()),
 ('royalty_data_part0', 'ZZZRoyaltyCodeData', 'royalty_factory', ('d:0',)),
 ('royalty_data_part1', 'ZZZRoyaltyCodeData', 'royalty_factory', ('d:1',)),
)
GRAPH = {role: (name, None, refs) for role, name, refs in TOP}
GRAPH.update({role: (name, parent, refs) for role, name, parent, refs in INTERNAL})
sha = lambda raw: hashlib.sha256(raw).hexdigest()


class ProofError(ValueError):
    pass


def need(condition, reason):
    if not condition:
        raise ProofError(reason)


def read(path, maximum, expected=None):
    path = Path(path).resolve()
    with path.open('rb') as handle:
        raw = handle.read(maximum + 1)
    need(len(raw) <= maximum, 'file_bound')
    if expected is not None:
        need(sha(raw) == expected, 'file_pin')
    return raw


def gunzip(raw, maximum):
    import io
    with gzip.GzipFile(fileobj=io.BytesIO(raw)) as stream:
        value = stream.read(maximum + 1)
    need(len(value) <= maximum, 'gzip_bound')
    return value


def decode(raw):
    def unique(pairs):
        value = {}
        for key, item in pairs:
            need(key not in value, 'duplicate_json_field')
            value[key] = item
        return value
    def finite(text):
        value = float(text)
        need(math.isfinite(value), 'nonfinite_json')
        return value
    return json.loads(raw.decode('utf-8-sig'), object_pairs_hook=unique,
                      parse_constant=lambda _: need(False, 'nonfinite_json'), parse_float=finite)


def address(value, *, zero=False):
    need(type(value) is str and re.fullmatch(r'0x[0-9a-fA-F]{40}', value), 'address_shape')
    value = value.lower()
    need(zero or value != ZERO, 'zero_address')
    return value


def code(value, maximum=49152):
    need(type(value) is str and re.fullmatch(r'0x(?:[0-9a-fA-F]{2})*', value), 'hex_shape')
    need(len(value) <= 2 + maximum * 2, 'hex_bound')
    return bytes.fromhex(value[2:])


def word(number):
    need(type(number) is int and 0 <= number < 2 ** 256, 'uint256_shape')
    return number.to_bytes(32, 'big')


def encode_arguments(types, values):
    """Independent small standard ABI encoder, not planner encode_constructor."""
    need(len(types) == len(values), 'constructor_arity')
    head, tail = [], bytearray()
    for kind, value in zip(types, values):
        if kind == 'address':
            head.append(bytes.fromhex(address(value, zero=True)[2:]).rjust(32, b'\0'))
        elif kind == 'uint256':
            need(type(value) in (str, int) and not isinstance(value, bool), 'constructor_uint')
            if type(value) is str:
                need(re.fullmatch(r'(0|[1-9][0-9]*)', value) is not None, 'constructor_uint')
            head.append(word(int(value)))
        elif kind == 'bytes32':
            raw = code(value, 32)
            need(len(raw) == 32, 'constructor_bytes32')
            head.append(raw)
        elif kind in ('string', 'bytes'):
            need(type(value) is str if kind == 'string' else type(value) is bytes, 'constructor_dynamic_type')
            raw = value.encode('utf-8') if kind == 'string' else value
            need(len(raw) <= 49152, 'constructor_dynamic_bound')
            head.append(word(len(types) * 32 + len(tail)))
            tail += word(len(raw)) + raw + b'\0' * (-len(raw) % 32)
        else:
            raise ProofError('unsupported_closed_constructor_type')
    return b''.join(head) + tail


class Normal:
    def __init__(self):
        self.before = {}
        for name, pin in PINS.items():
            self.before[name] = sha(read(BUILD / name, 8 * 1024 * 1024, pin))
        inp = gunzip(read(BUILD / 'compiler-input.json.gz', 1024 * 1024), 4 * 1024 * 1024)
        out = gunzip(read(BUILD / 'compiler-output.json.gz', 8 * 1024 * 1024), 64 * 1024 * 1024)
        need(sha(inp) == RAW_INPUT_SHA and sha(out) == RAW_OUTPUT_SHA, 'normal_raw_objects')
        self.input, self.output = decode(inp), decode(out)
        self.sources = {}
        need(len(self.input['sources']) == 100, 'normal_source_count')
        for name, value in self.input['sources'].items():
            raw = read(ROOT / name, 2 * 1024 * 1024)
            need(raw == value['content'].encode('utf-8'), 'normal_source_content')
            self.sources[name] = sha(raw)
        read(ROOT / 'zzz_ops/abi.py', 128 * 1024, ABI_SHA)
        sys.path.insert(0, str(ROOT))
        from zzz_ops.abi import keccak256
        self.keccak256 = keccak256
        self.factory = decode(read(ROOT / 'config/factory-code-storage-v7.json', 64 * 1024, FACTORY_SHA))
        royalty = self.contract('ZZZRoyaltyRewards')[1]
        creation = code('0x' + royalty['evm']['bytecode']['object'])
        need(len(creation) == self.factory['creation_code_length'] and
             '0x' + keccak256(creation).hex() == self.factory['creation_code_hash'], 'factory_creation_pin')
        self.parts = (creation[:24573], creation[24573:])
        for part, pin in zip(self.parts, self.factory['parts']):
            runtime = b'\x5f\x5f\xfd' + part
            need(len(runtime) == pin['runtime_length'] and '0x' + keccak256(runtime).hex() == pin['runtime_hash'], 'factory_part_pin')

    def contract(self, name):
        found = [(source, contracts[name]) for source, contracts in self.output['contracts'].items()
                 if source.startswith('src/') and name in contracts]
        need(len(found) == 1, 'closed_contract_identity')
        return found[0]

    def unchanged(self):
        need(all(sha(read(BUILD / name, 8 * 1024 * 1024)) == pin for name, pin in self.before.items()), 'normal_bundle_changed')
        need(all(sha(read(ROOT / name, 2 * 1024 * 1024)) == pin for name, pin in self.sources.items()), 'normal_sources_changed')
        read(ROOT / 'zzz_ops/abi.py', 128 * 1024, ABI_SHA)
        read(ROOT / 'config/factory-code-storage-v7.json', 64 * 1024, FACTORY_SHA)


def verify(value, normal):
    need(type(value) is dict and value.get('schema') == 1 and type(value.get('schema')) is int, 'input_schema')
    need(value['build_profile'] == PROFILE and type(value['chain_id']) in (str, int)
         and not isinstance(value['chain_id'], bool) and str(value['chain_id']) == '4663', 'normal_profile')
    if 'normal_bundle_pins' in value:
        need(value['normal_bundle_pins'] == PINS, 'supplied_normal_bundle_pins')
    inputs = value['inputs']
    need(type(inputs) is dict and set(inputs) == INPUT_KEYS, 'constructor_input_inventory')
    need(all(address(inputs[name]) == expected for name, expected in NATIVE.items()), 'native_constructor_bindings')
    deployer = address(value['deployer'])
    items = value['instances']
    need(type(items) is list and len(items) == 39, 'all39_instances_required')
    rows = {row['role']: row for row in items}
    need(len(rows) == 39 and set(rows) == set(GRAPH), 'closed39_roles')
    addresses = {role: address(row['address']) for role, row in rows.items()}
    need(len(set(addresses.values())) == 39 and deployer not in addresses.values(), 'distinct39_instances')
    construction = Path(value['construction_directory']).resolve()
    need(construction.is_dir(), 'construction_directory')
    cache, creates, trace_roots, receipts = {}, {}, {}, {}
    for row in rows.values():
        proof = row['create_proof']
        name = proof['trace_file']
        need(type(name) is str and re.fullmatch(r'[0-9]{2}-create-[a-z_]+-trace\.json\.gz', name), 'trace_name')
        trace_path = (construction / name).resolve()
        need(trace_path.parent == construction, 'trace_path')
        if name in cache:
            need(cache[name]['sha256'] == proof['trace_sha256'], 'shared_trace_pin')
            continue
        compressed = read(trace_path, 32 * 1024 * 1024)
        raw = gunzip(compressed, 32 * 1024 * 1024)
        need(sha(raw) == proof['trace_sha256'], 'actual_trace_pin')
        trace = decode(raw)
        transaction_file = name.removesuffix('-trace.json.gz') + '.json'
        tx_raw = read(construction / transaction_file, 1024 * 1024)
        tx_record = decode(tx_raw)
        transaction, receipt = tx_record['transaction'], tx_record['receipt']
        need(int(receipt['status'], 16) == 1 and transaction['hash'].lower() == receipt['transactionHash'].lower(), 'successful_creation_receipt')
        need(address(transaction['from']) == deployer and transaction.get('to') in (None, '', ZERO), 'top_creation_sender')
        need(int(transaction['value'], 16) == 0, 'zero_value_creation')
        need(trace['type'] == 'CREATE' and address(trace['from']) == deployer
             and code(trace['input']) == code(transaction['input'])
             and address(trace['to']) == address(receipt['contractAddress']), 'top_trace_transaction_link')
        trace_roots[address(trace['to'])] = name
        pending, count = [(trace, 0)], 0
        while pending:
            frame, depth = pending.pop()
            count += 1
            need(count <= 512 and depth <= 32 and not frame.get('error'), 'successful_bounded_trace_tree')
            if frame.get('type') in ('CREATE', 'CREATE2'):
                need(frame['type'] == 'CREATE', 'unexpected_create2')
                target = address(frame['to'])
                need(target not in creates, 'duplicate_created_address')
                creates[target] = {'creator': address(frame['from']), 'input': code(frame['input']),
                    'output': code(frame['output'], 24576), 'transaction_hash': transaction['hash'].lower(),
                    'trace_file': name, 'trace_sha256': sha(raw)}
            children = frame.get('calls', [])
            need(type(children) is list, 'trace_children')
            pending.extend((child, depth + 1) for child in children)
        cache[name] = {'sha256': sha(raw), 'gzip_sha256': sha(compressed), 'receipt_sha256': sha(tx_raw)}
        receipts[name] = tx_record
    need(len(cache) == 25 and set(creates) == set(addresses.values()), 'complete39_actual_creates')
    need(set(trace_roots) == {addresses[role] for role, _, _ in TOP}, 'all25_top_level_creates')
    runtime_reads = value['runtime_reads']
    need(type(runtime_reads) is list and len(runtime_reads) == 39, 'all39_actual_code_replies')
    observed = {}
    for record in runtime_reads:
        request, response = record['request'], record['response']
        need(request['method'] == 'eth_getCode' and len(request['params']) == 2,
             'actual_code_request')
        need(response.get('id') == request['id'] and 'error' not in response and 'result' in response,
             'actual_code_response')
        target = address(request['params'][0])
        need(target in creates and target not in observed, 'code_reply_inventory')
        observed[target] = code(response['result'], 24576)
        need(observed[target] == creates[target]['output'] and observed[target], 'code_reply_differs_from_actual_create')
    verified = []
    for role, (name, parent, refs) in GRAPH.items():
        row, target = rows[role], addresses[role]
        source, compiled = normal.contract(name)
        need(row['contract'] == name and row['source'] == source, 'role_contract_source')
        constructors = [entry for entry in compiled['abi'] if entry['type'] == 'constructor']
        need(len(constructors) <= 1, 'constructor_abi')
        types = [entry['type'] for entry in constructors[0]['inputs']] if constructors else []
        values = []
        for ref in refs:
            if ref == 'zero':
                values.append(ZERO)
            elif ref == 'chain':
                values.append(4663)
            else:
                prefix, key = ref.split(':', 1)
                values.append(inputs[key] if prefix == 'i' else addresses[key] if prefix == 'p' else normal.parts[int(key)])
        creation = code('0x' + compiled['evm']['bytecode']['object'])
        expected = creation + encode_arguments(types, values)
        need(0 < len(expected) <= 49152, 'normal_initcode_size')
        actual = creates[target]
        need(code(row['full_initcode_hex']) == expected and actual['input'] == expected, 'exact_normal_creation_and_arguments')
        need(actual['creator'] == (deployer if parent is None else addresses[parent]), 'actual_constructor_parent')
        proof = row['create_proof']
        need(address(proof['creator']) == actual['creator'] and code(proof['input']) == actual['input']
             and code(proof['output'], 24576) == actual['output']
             and proof['transaction_hash'].lower() == actual['transaction_hash']
             and proof['trace_file'] == actual['trace_file'] and proof['trace_sha256'] == actual['trace_sha256'], 'extracted_create_proof_link')
        runtime = code(row['actual_runtime_hex'], 24576)
        need(runtime == actual['output'] == observed[target], 'all_actual_runtime_bytes')
        if name == 'ZZZRoyaltyCodeData':
            expected_runtime = b'\x5f\x5f\xfd' + normal.parts[int(role[-1])]
            need(runtime == expected_runtime, 'exact_inert_carrier_runtime')
        verified.append({'role': role, 'source': source, 'contract': name,
            'creation_object_sha256': sha(creation), 'constructor_arguments_sha256': sha(expected[len(creation):]),
            'full_initcode_sha256': sha(expected), 'full_initcode_bytes': len(expected),
            'actual_runtime_bytes': len(runtime), 'actual_runtime_sha256': sha(runtime),
            'actual_runtime_keccak256': '0x' + normal.keccak256(runtime).hex(),
            'actual_create_trace_sha256': actual['trace_sha256'],
            'expected_parent_role': parent or 'deployer', 'exact_carrier_payload': name == 'ZZZRoyaltyCodeData'})
    return {'verified_instances': verified, 'original_trace_count': len(cache),
            'trace_and_receipt_pins': cache, 'actual_eth_getCode_replies': len(observed)}


def negative_controls(value, normal):
    """NEW offline controls against this actual input; no EVM or old suites."""
    controls = []
    def refuse(label, mutated):
        try:
            verify(mutated, normal)
        except ProofError as error:
            controls.append({'control': label, 'refused': True, 'known_cause': str(error)})
            return
        raise ProofError('negative_control_unexpected_acceptance')
    bad = copy.deepcopy(value)
    row = next(row for row in bad['instances'] if row['role'] == 'access')
    payload = bytearray(code(row['actual_runtime_hex'], 24576))
    payload[0] ^= 1
    row['actual_runtime_hex'] = '0x' + payload.hex()
    refuse('one_executable_opcode_byte_changed', bad)
    bad = copy.deepcopy(value)
    row = next(row for row in bad['instances'] if row['role'] == 'vault')
    payload = bytearray(code(row['full_initcode_hex']))
    _, compiled = normal.contract('ZZZVault')
    start = len(code('0x' + compiled['evm']['bytecode']['object']))
    payload[start + 31] ^= 1
    row['full_initcode_hex'] = '0x' + payload.hex()
    refuse('wrong_controller_constructor_word', bad)
    bad = copy.deepcopy(value)
    bad['instances'] = [row for row in bad['instances'] if row['role'] != 'activation_entry']
    refuse('one_required_child_missing', bad)
    fixtures = {
        'access': ROOT / 'cache-activation-q03-20261202/producer-003/test-out/Mocks.sol/MockAccess.json',
        'pools': ROOT / 'cache-activation-q03-20261202/producer-003/test-out/ReferenceExecutionContext.t.sol/ContextExecutionPools.json'}
    aliases = []
    for role, path in fixtures.items():
        artifact_raw = read(path, 8 * 1024 * 1024)
        fixture = decode(artifact_raw)['deployedBytecode']['object']
        bad = copy.deepcopy(value)
        row = next(row for row in bad['instances'] if row['role'] == role)
        row['actual_runtime_hex'] = fixture if fixture.startswith('0x') else '0x' + fixture
        refuse('production_' + role + '_replaced_by_fixture_runtime_template', bad)
        aliases.append({'role': role, 'fixture_artifact_sha256': sha(artifact_raw)})
    return {'unique_control_cases': len(controls), 'all_refused': all(row['refused'] for row in controls),
            'controls': controls, 'fixture_artifacts': aliases,
            'scope': 'Saved-input corruption and fixture-runtime-template substitutions only; no extra transactions, gas checks or actual malicious deployment.'}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', required=True, type=Path)
    parser.add_argument('--input-sha256', required=True)
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--negative-controls', action='store_true')
    args = parser.parse_args(argv)
    need(not args.output.exists(), 'preserve_old_output')
    input_raw = read(args.input, 64 * 1024 * 1024, args.input_sha256)
    value = decode(input_raw)
    normal = Normal()
    result = verify(value, normal)
    controls = negative_controls(value, normal) if args.negative_controls else None
    normal.unchanged()
    receipt = {'schema': 1, 'complete': True, 'build_profile': PROFILE,
        'verifier_sha256': sha(Path(__file__).read_bytes()), 'private_input_sha256': sha(input_raw),
        'normal_bundle_sha256': PINS, 'normal_compiler_input_sha256': RAW_INPUT_SHA,
        'normal_compiler_output_sha256': RAW_OUTPUT_SHA,
        'instance_count': len(result['verified_instances']), 'top_level_create_count': 25,
        'internal_create_count': 14, 'all100_current_compiler_sources_match': True,
        'normal_creation_and_independently_encoded_arguments_exact': True,
        'strict_creation_metadata_retained': True, 'immutable_or_metadata_bytes_masked': 0,
        'direct_deployed_template_immutable_comparison_claimed': False,
        'actual_successful_CREATE_output_matches_recorded_eth_getCode': True,
        'normal_constructor_executes_immutable_initialization': True,
        'inert_carrier_runtime_exact_from_normal_payload7': True,
        'negative_controls': controls, 'proof': result,
        'tests_compiles_RPC_transactions_or_services_run': 0,
        'production_approved': False,
        'scope': 'Offline exact normal CREATE/input/parent/output and recorded code identity for39 production instances. Local provider/trace truth is a retained trust assumption. No standalone immutable-mask comparison, seal/configuration, financial entitlements, gas/fees, external runtime or launch approval.'}
    output = (json.dumps(receipt, sort_keys=True, indent=2, allow_nan=False) + '\n').encode()
    need(len(output) <= 1024 * 1024, 'safe_receipt_bound')
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open('xb') as handle:
        handle.write(output)
    print(json.dumps({'complete': True, 'instance_count': 39, 'safe_receipt_sha256': sha(output),
        'negative_control_cases': controls['unique_control_cases'] if controls else 0,
        'compiler_or_EVM_run': False}, sort_keys=True))
    return 0


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except ProofError as error:
        print(json.dumps({'complete': False, 'known_cause': str(error)}, sort_keys=True))
        raise SystemExit(1)
