"""Compile only the NEW isolated constructor-return code-hash helper once."""
import datetime
import hashlib
import json
from pathlib import Path
import subprocess
import time

HERE = Path(__file__).resolve().parent
SOURCE = HERE / 'GuardCodeHash.sol'
SOURCE_SHA = 'fa2fa2beb9278fea897e62bd8e46000fa7bdf6bb8aa9febddc5dafa0fbce1325'
COMPILER = Path('C:/Users/Ali/.codex/visualizations/2026/10/14/01a13899-2be7-76f2-a5d0-72e4804c67b9/toolchain-0.8.26/solc.exe')
COMPILER_SHA = '537fd8d8d4a0433a971bf456fc06f7b021cdcee27b252f74da49e0d8559aeb67'
sha = lambda raw: hashlib.sha256(raw).hexdigest()


def write(path, value):
    raw = (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + '\n').encode()
    with path.open('xb') as handle:
        handle.write(raw)
    return sha(raw)


def main():
    source = SOURCE.read_bytes()
    assert sha(source) == SOURCE_SHA and sha(COMPILER.read_bytes()) == COMPILER_SHA
    output = HERE / 'guard-hash-compile-001'
    output.mkdir()
    settings = {'evmVersion': 'cancun', 'viaIR': True,
        'optimizer': {'enabled': True, 'runs': 1, 'details': {'yul': False}},
        'outputSelection': {'*': {'*': ['abi', 'evm.bytecode.object', 'metadata']}}}
    input_sha = write(output/'INPUT.json', {'language': 'Solidity',
        'sources': {'GuardCodeHash.sol': {'content': source.decode()}}, 'settings': settings})
    started = time.monotonic()
    with (output/'INPUT.json').open('rb') as inp, (output/'OUTPUT.json').open('xb') as out, (output/'STDERR.raw').open('xb') as err:
        process = subprocess.Popen([str(COMPILER), '--standard-json'], stdin=inp, stdout=out, stderr=err)
        write(output/'PID.json', {'owned_pid': process.pid, 'started_UTC': datetime.datetime.now(datetime.timezone.utc).isoformat()})
        try:
            exit_code = process.wait(timeout=45)
        except BaseException:
            process.kill(); process.wait(timeout=5)
            raise
    raw = (output/'OUTPUT.json').read_bytes()
    assert len(raw) <= 64*1024
    parsed = json.loads(raw)
    errors = [item for item in parsed.get('errors', []) if item['severity'] == 'error']
    assert exit_code == 0 and not errors
    contract = parsed['contracts']['GuardCodeHash.sol']['Q03GuardCodeHash20261203']
    creation = bytes.fromhex(contract['evm']['bytecode']['object'])
    assert 0 < len(creation) <= 4096
    assert (SOURCE.read_bytes() == source and sha(COMPILER.read_bytes()) == COMPILER_SHA)
    artifact_sha = write(output/'GUARD_ARTIFACT.json', {
        'schema': 1, 'kind': 'isolated_constructor_return_live_code_hash_collector',
        'contract': 'Q03GuardCodeHash20261203', 'source_sha256': SOURCE_SHA,
        'compiler_sha256': COMPILER_SHA, 'compiler_output_sha256': sha(raw),
        'creation': '0x'+creation.hex(), 'creation_bytes': len(creation),
        'maximum_group': 64, 'maximum_targets': 128, 'read_gas': 1_000_000,
        'deployed_collector_instances': 0, 'financial_state_cached': False})
    result = {'schema': 1, 'pass': True, 'actual_exit_code': exit_code,
        'source_sha256': SOURCE_SHA, 'compiler_sha256': COMPILER_SHA,
        'compiler_input_sha256': input_sha, 'compiler_output_sha256': sha(raw),
        'artifact_sha256': artifact_sha, 'creation_bytes': len(creation),
        'source_and_compiler_unchanged': True, 'settings': settings,
        'elapsed_seconds': time.monotonic()-started,
        'compiled_production_contracts': 0, 'tests_EVM_RPC_services_run': 0,
        'gas_claim': 'Read cap1M includes constructor code-deposit. At most64 hashes/call; actual live execution remains the next affected fixture check.'}
    write(output/'RESULT.json', result)
    print(json.dumps(result, sort_keys=True))


if __name__ == '__main__':
    main()
