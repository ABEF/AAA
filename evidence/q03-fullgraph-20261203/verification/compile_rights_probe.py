"""Compile only the two new test-only STATICCALL probes, never the protocol."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import time

HERE = Path(__file__).resolve().parent
SOLC = Path('C:/Users/Ali/.codex/visualizations/2026/10/14/01a13899-2be7-76f2-a5d0-72e4804c67b9/toolchain-0.8.26/solc.exe')
SOLC_SHA = '537fd8d8d4a0433a971bf456fc06f7b021cdcee27b252f74da49e0d8559aeb67'
sha = lambda raw: hashlib.sha256(raw).hexdigest()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--source-sha256', required=True)
    args = parser.parse_args()
    source = (HERE / 'RightsProbe.sol').read_bytes()
    assert sha(source) == args.source_sha256
    assert sha(SOLC.read_bytes()) == SOLC_SHA
    output = args.output.resolve()
    output.mkdir(exist_ok=False)
    value = {'language': 'Solidity', 'sources': {'RightsProbe.sol': {'content': source.decode()}},
             'settings': {'evmVersion': 'cancun', 'viaIR': True, 'optimizer': {'enabled': True,
              'runs': 1, 'details': {'yul': False}}, 'outputSelection': {'*': {'*': ['abi', 'evm.bytecode.object']}}}}
    raw = json.dumps(value, separators=(',', ':')).encode()
    (output / 'INPUT.json').write_bytes(raw)
    begin = time.monotonic()
    with (output / 'INPUT.json').open('rb') as stdin, (output / 'OUTPUT.json').open('xb') as stdout, (output / 'STDERR.log').open('xb') as stderr:
        result = subprocess.run([str(SOLC), '--standard-json'], stdin=stdin, stdout=stdout,
                                stderr=stderr, timeout=120, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    compiled_raw = (output / 'OUTPUT.json').read_bytes()
    compiled = json.loads(compiled_raw)
    assert result.returncode == 0 and not any(x['severity'] == 'error' for x in compiled.get('errors', []))
    assert (HERE / 'RightsProbe.sol').read_bytes() == source
    rows = {}
    for name in ('Q03RoyaltyRightsProbe', 'Q03LPRightsProbe'):
        creation = bytes.fromhex(compiled['contracts']['RightsProbe.sol'][name]['evm']['bytecode']['object'])
        assert 0 < len(creation) <= 49152
        rows[name] = {'creation_bytes': len(creation), 'creation_sha256': sha(creation)}
    receipt = {'schema': 1, 'pass': True, 'compiler_sha256': SOLC_SHA, 'source_sha256': sha(source),
               'input_sha256': sha(raw), 'output_sha256': sha(compiled_raw), 'probes': rows,
               'elapsed_seconds': time.monotonic() - begin, 'protocol_compile_or_test_runs': 0,
               'EVM_or_RPC_used': False, 'source_bracket_stable': True}
    with (output / 'RESULT.json').open('x') as stream:
        json.dump(receipt, stream, sort_keys=True, indent=2)
        stream.write('\n')
    print(json.dumps(receipt, sort_keys=True))


if __name__ == '__main__':
    main()
