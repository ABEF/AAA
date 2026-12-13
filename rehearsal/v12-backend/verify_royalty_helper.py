"""Verify the V12 constructor-only royalty reader on an owned ephemeral Anvil.

The only code injected is a synthetic ledger in individual eth_call overrides.
No deployed state, chain provider, signer, transaction or live limits are used.
"""
import argparse
from contextlib import contextmanager
import hashlib
import http.client
import json
import os
from pathlib import Path
import secrets
import socket
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT))
from frontend_api import royalty_batch as reader
from frontend_api.service import ProjectionError
from zzz_ops.abi import keccak256


SOLC = '537fd8d8d4a0433a971bf456fc06f7b021cdcee27b252f74da49e0d8559aeb67'
ANVIL = 'd438383b871c726407ecc5829279bea44ceac63a712be9e010813ca0a15434b6'
ARTIFACT = ROOT / 'frontend_api/read_batch/WalletRoyaltyBatch.json'
ORIGIN = '0x' + '00' * 20
LEDGER = '0x' + 'ca' * 20
GAS = 24_000_000
HIDDEN = getattr(subprocess, 'CREATE_NO_WINDOW', 0)
# Registry order is intentionally not numerical. A caller that sorts the
# currencies will mismatch the independent direct-getter transcript.
CURRENCIES = (ORIGIN, *(f'0x{0x7000+n:040x}' for n in range(64, 0, -1)))
MAGIC = keccak256(b'PoPL.WalletRoyaltyBatch.v1')
FIXTURE = '''// SPDX-License-Identifier: MIT
pragma solidity 0.8.26;
contract Ledger {
    uint256 private fault;
    function assets(uint256 index) external returns (address) {
        require(index < 65);
        uint256 value = index == 0 ? 0 : 0x7041 - index;
        return address(uint160(tail(value, index == 64)));
    }
    function indexOf(address asset) private pure returns (uint256) {
        if (asset == address(0)) return 0;
        uint256 id = uint160(asset);
        require(id > 0x7000 && id <= 0x7040);
        return 0x7041 - id;
    }
    function allocationCursor(address asset) external pure returns (uint256) {
        return 100 + indexOf(asset);
    }
    function eligibleCount(address asset) external pure returns (uint256) {
        return 800 + indexOf(asset);
    }
    function effectiveEligibleCount(address asset) external pure returns (uint256) {
        return 900 + indexOf(asset);
    }
    function eligibleWeight(address asset) external returns (uint256) {
        uint256 index = indexOf(asset);
        return tail(1600 + index * 2, index == 64);
    }
    function tail(uint256 value, bool last) private returns (uint256) {
        if (last) {
            uint256 which = fault;
            assembly ("memory-safe") {
                switch which
                case 1 { revert(0,0) }
                case 2 { return(0,0) }
                case 3 { mstore(0,value) return(1,31) }
                case 4 { mstore(0,value) mstore(32,0) return(0,64) }
                case 5 { sstore(1,1) }
            }
        }
        return value;
    }
}
'''


class Refused(Exception):
    """Only fixed local diagnostic strings may leave the harness."""


class Reverted(Exception):
    pass


def require(condition, reason):
    if not condition:
        raise Refused(reason)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def pinned(path, digest):
    exe = Path(path).resolve(strict=True)
    require(exe.is_file() and exe.stat().st_size <= 256 * 1024**2 and
            sha(exe.read_bytes()) == digest, 'tool_identity')
    return exe


def compile_fixture(solc, folder, env):
    request = dict(language='Solidity', sources={'Ledger.sol': dict(content=FIXTURE)},
                   settings=dict(optimizer=dict(enabled=True, runs=1, details=dict(yul=False)),
                                 viaIR=True, evmVersion='cancun',
                                 outputSelection={'*': {'*': ['evm.deployedBytecode.object']}}))
    result = subprocess.run([str(solc), '--standard-json'], input=json.dumps(request).encode(),
                            capture_output=True, timeout=30, cwd=folder, env=env, creationflags=HIDDEN)
    require(result.returncode == 0 and len(result.stdout)+len(result.stderr) <= 1024**2,
            'fixture_compiler')
    data = json.loads(result.stdout)
    require(not any(item['severity'] == 'error' for item in data.get('errors', [])), 'fixture_source')
    code = bytes.fromhex(data['contracts']['Ledger.sol']['Ledger']['evm']['deployedBytecode']['object'])
    require(0 < len(code) <= 24576, 'fixture_size')
    return code


def word(number):
    return number.to_bytes(32, 'big')


def arguments(mode, count, assets):
    return (word(int(LEDGER, 16)) + word(mode) + word(count) + word(128) + word(len(assets)) +
            b''.join(word(int(asset, 16)) for asset in assets))


def getter(signature, value):
    return keccak256(signature.encode('ascii'))[:4] + word(value)


class Local:
    def __init__(self, process, port, chain, code):
        self.process, self.port, self.chain = process, port, chain
        self.code = '0x' + code.hex()
        self.until = time.monotonic() + 60
        self.sequence = 0

    def rpc(self, method, params):
        require(method in ('eth_chainId', 'eth_getBlockByNumber', 'eth_blockNumber',
                           'eth_getCode', 'eth_getStorageAt', 'eth_call'), 'read_only')
        require(self.process.poll() is None, 'child_stopped')
        self.sequence += 1
        remaining = self.until-time.monotonic()
        require(remaining > 0 and self.sequence <= 600, 'rpc_budget')
        body = json.dumps(dict(jsonrpc='2.0', id=self.sequence, method=method, params=params)).encode()
        require(len(body) <= 65536, 'request_size')
        conn = http.client.HTTPConnection('127.0.0.1', self.port, timeout=min(remaining, 4))
        try:
            conn.request('POST', '/', body, {'Content-Type': 'application/json'})
            response = conn.getresponse()
            raw = response.read(65537)
            require(response.status == 200 and len(raw) <= 65536, 'response_size_or_status')
        finally:
            conn.close()
        data = json.loads(raw)
        require(data.get('jsonrpc') == '2.0' and data.get('id') == self.sequence and
                self.process.poll() is None, 'child_response_identity')
        if 'error' in data:
            error = data['error']
            if (method == 'eth_call' and 'result' not in data and error.get('code') in (3, -32000, -32003)
                    and 'execution reverted' in error.get('message', '').lower()):
                raise Reverted
            raise Refused('unexpected_' + method + '_error')
        return data['result']

    def baseline(self):
        require(self.rpc('eth_chainId', []) == hex(self.chain) and
                self.rpc('eth_blockNumber', []) == '0x0', 'chain_or_height')
        header = self.rpc('eth_getBlockByNumber', ['0x0', False])
        require(header['transactions'] == [] and int(header['gasLimit'], 16) >= GAS, 'genesis')
        require(self.rpc('eth_getCode', [LEDGER, '0x0']) == '0x', 'persistent_code')
        for position in ('0x0', '0x1'):
            require(int(self.rpc('eth_getStorageAt', [LEDGER, position, '0x0']), 16) == 0, 'persistent_slot')
        return header['hash'], header['stateRoot']

    def view(self, data, *, direct=False, fault=0):
        tx = dict(data='0x' + data.hex(), value='0x0', gas=hex(GAS))
        tx['from'] = ORIGIN
        if direct:
            tx['to'] = LEDGER
        override = {LEDGER: dict(code=self.code, stateDiff={'0x'+word(0).hex(): '0x'+word(fault).hex()})}
        return self.rpc('eth_call', [tx, self.block.copy(), override])

    def expect_revert(self, data, *, direct=False, fault=0, reason='expected_execution_revert'):
        try:
            self.view(data, direct=direct, fault=fault)
        except Reverted:
            return
        raise Refused(reason)


@contextmanager
def owned(anvil, folder, env, code):
    with socket.socket() as reserve:
        reserve.bind(('127.0.0.1', 0))
        port = reserve.getsockname()[1]
    require(port not in (8545, 8902), 'reserved_port')
    chain = (1 << 48) | secrets.randbits(48)
    process = subprocess.Popen([str(anvil), '--host', '127.0.0.1', '--port', str(port),
                                '--chain-id', str(chain), '--hardfork', 'cancun', '--accounts', '0',
                                '--gas-limit', '30000000', '--no-mining', '--silent'],
                               stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                               cwd=folder, env=env, creationflags=HIDDEN)
    try:
        node = Local(process, port, chain, code)
        deadline = time.monotonic() + 10
        while True:
            try:
                require(node.rpc('eth_chainId', []) == hex(chain), 'wrong_loopback_identity')
                break
            except ConnectionRefusedError:
                require(time.monotonic() < deadline, 'child_start_timeout')
                time.sleep(.1)
        yield node
    finally:
        if process.poll() is None:
            process.terminate()
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait(timeout=5)


def verify_mode(node, creation, mode):
    count = len(CURRENCIES)
    assets = CURRENCIES if mode else ()
    encoded = arguments(mode, count, assets)
    require(reader._arguments(LEDGER, mode, count, assets) == encoded, 'constructor_arguments')
    getters = []
    for n, asset in enumerate(CURRENCIES):
        if mode == 0:
            getters.append((getter('assets(uint256)', n), int(asset, 16)))
        else:
            key = int(asset, 16)
            getters.extend(((getter('allocationCursor(address)', key), 100+n),
                            (getter('eligibleCount(address)' if mode == 1 else 'effectiveEligibleCount(address)',
                                    key), (800 if mode == 1 else 900)+n),
                            (getter('eligibleWeight(address)', key), 1600+n*2)))
    direct = tuple(node.view(data, direct=True) for data, _ in getters)
    require(direct == tuple('0x'+word(value).hex() for _, value in getters), 'direct_values')
    rows = len(getters)
    helper = creation + encoded
    require(len(helper) <= 49152, 'initcode_bound')
    raw = node.view(helper)
    header = MAGIC + word(node.chain) + keccak256(encoded) + word(rows)
    expected = header + b''.join(word(value) for _, value in getters)
    require(raw == '0x'+expected.hex() and len(expected) <= 24576, 'constructor_result')
    require(reader._parse(raw, encoded, node.chain, rows) == direct, 'backend_record_parity')

    # Faults occur on the final row only. Prove each bad direct getter
    # before requiring the helper to reject the whole selection.
    final = getters[-1][0]
    node.expect_revert(final, direct=True, fault=1, reason='direct_revert_control')
    for fault, width in ((2, 0), (3, 31), (4, 64)):
        require(len(node.view(final, direct=True, fault=fault)) == 2+width*2, 'direct_width_control')
    # The isolated SSTORE succeeds under ordinary discarded eth_call.
    # The same getter must be rejected when the helper uses STATICCALL.
    require(node.view(final, direct=True, fault=5) == direct[-1], 'direct_storage_control')
    for fault in range(1, 6):
        node.expect_revert(helper, fault=fault, reason=f'mode_{mode}_accepted_fault_{fault}')
    return dict(mode=mode, direct_rows=rows, initcode_bytes=len(helper), returned_bytes=len(expected),
                result_sha256=sha(expected), terminal_faults_rejected=5)


def verify(anvil, solc):
    anvil, solc = pinned(anvil, ANVIL), pinned(solc, SOLC)
    creation = reader._creation()
    artifact = ARTIFACT.read_bytes()
    require('0x'+creation.hex() == json.loads(artifact)['creation_bytecode'], 'artifact_binding')
    with tempfile.TemporaryDirectory(prefix='v12-royalty-') as folder:
        env = {key: os.environ[key] for key in ('SystemRoot', 'WINDIR') if key in os.environ}
        env.update(TEMP=folder, TMP=folder, HOME=folder, USERPROFILE=folder)
        code = compile_fixture(solc, folder, env)
        with owned(anvil, folder, env, code) as node:
            before = node.baseline()
            node.block = dict(blockHash=before[0], requireCanonical=True)
            modes = [verify_mode(node, creation, mode) for mode in range(3)]
            invalid = ((0, 0, ()), (0, 66, ()), (0, 1, (ORIGIN,)), (3, 1, (ORIGIN,)),
                       (1, 2, (ORIGIN,)), (2, 1, (CURRENCIES[1],)))
            for index, (mode, count, assets) in enumerate(invalid):
                node.expect_revert(creation + arguments(mode, count, assets),
                                   reason=f'invalid_selection_{index}_accepted')
            # Uniqueness is enforced by the backend before any helper call.
            try:
                reader._arguments(LEDGER, 1, 3, (ORIGIN, CURRENCIES[1], CURRENCIES[1]))
            except (ValueError, ProjectionError):
                pass
            else:
                raise Refused('backend_accepted_duplicate')
            require(node.baseline() == before, 'unexpected_persistent_change')
        require(pinned(anvil, ANVIL) == anvil and pinned(solc, SOLC) == solc and
                ARTIFACT.read_bytes() == artifact, 'verification_inputs_changed')
    return dict(complete=True, scope='synthetic_override_ledger_only', anvil_sha256=ANVIL,
                solc_sha256=SOLC, ledger_runtime_sha256=sha(code), artifact_sha256=sha(artifact),
                creation_sha256=sha(creation), helper_call_gas_limit=GAS, modes=modes,
                invalid_selections_rejected=len(invalid), backend_duplicate_rejected=True,
                genesis_and_slots_unchanged=True,
                child_stopped=True, transactions=0, deployment=False, production_approved=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--anvil', required=True)
    parser.add_argument('--solc', required=True)
    args = parser.parse_args()
    try:
        report = verify(args.anvil, args.solc)
    except Exception as error:
        print(json.dumps(dict(complete=False, kind=type(error).__name__,
                              reason=str(error) if isinstance(error, Refused) else 'isolated_check_failed')))
        return 1
    print(json.dumps(report, sort_keys=True))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
