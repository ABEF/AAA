"""NEW isolated fixture guard: every live code hash, no financial state cache.

Only the old repeated eth_getCode comparison loop is replaced. Original owned
process/listener/chain/genesis checks and wire request/time/response caps remain.
The exact full runtime captures/normal CREATE proof precede this optimization.
"""
import hashlib
import inspect
import json
from pathlib import Path
import re
import textwrap

HERE = Path(__file__).resolve().parent
SOURCE = HERE / 'GuardCodeHash.sol'
SOURCE_SHA = 'fa2fa2beb9278fea897e62bd8e46000fa7bdf6bb8aa9febddc5dafa0fbce1325'
ORIGINAL_GUARD_SHA = 'ec6bdc32c87a6c2e54b04ede077893b45df1481700ac21ca6579c98f6696f964'
ABI_SHA = 'c4c755f1a9bf8db70b1ecb81e2b4e6765581961289f6f550502983e375293d91'
MAX_TARGETS = 128
GROUP = 64
READ_GAS = 1_000_000
sha = lambda value: hashlib.sha256(value).hexdigest()


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def encode_word(number):
    need(type(number) is int and 0 <= number < 2**256, 'Guard uint256')
    return number.to_bytes(32, 'big')


class CodeHashCollector:
    def __init__(self, artifact_path, *, artifact_sha256, root):
        need(SOURCE_SHA is not None, 'Guard source is not frozen')
        source = SOURCE.read_bytes()
        need(sha(source) == SOURCE_SHA, 'Guard source pin')
        self.artifact_path = Path(artifact_path).resolve()
        with self.artifact_path.open('rb') as handle:
            raw = handle.read(64 * 1024 + 1)
        need(len(raw) <= 64 * 1024 and sha(raw) == artifact_sha256, 'Guard artifact pin')
        artifact = json.loads(raw)
        need(artifact['source_sha256'] == SOURCE_SHA and artifact['contract'] == 'Q03GuardCodeHash20261203'
             and artifact['maximum_group'] == GROUP and artifact['maximum_targets'] == MAX_TARGETS
             and artifact['read_gas'] == READ_GAS, 'Guard closed artifact profile')
        need(type(artifact['creation']) is str and re.fullmatch(r'0x(?:[0-9a-f]{2})+', artifact['creation']),
             'Guard creation hex')
        self.creation = bytes.fromhex(artifact['creation'][2:])
        need(len(self.creation) <= 4096, 'Guard helper creation bound')
        root = Path(root).resolve()
        need(sha((root/'zzz_ops/abi.py').read_bytes()) == ABI_SHA, 'Guard Ethereum Keccak source pin')
        from zzz_ops.abi import keccak256
        self.keccak256 = keccak256
        self.expected_cache = {}
        self.guards = self.calls = self.targets = 0
        self.expected_raw_hashes_computed = 0
        self.artifact_sha256 = artifact_sha256

    def expected(self, node):
        need(type(node.code_pins) is dict and 0 < len(node.code_pins) <= MAX_TARGETS,
             'Guard bounded complete target inventory')
        rows = []
        for address, runtime in node.code_pins.items():
            need(type(address) is str and re.fullmatch(r'0x[0-9a-f]{40}', address)
                 and int(address, 16) != 0, 'Guard canonical target')
            need(type(runtime) is str and re.fullmatch(r'0x(?:[0-9a-f]{2})+', runtime)
                 and len(runtime) <= 2 + 24576*2, 'Guard complete expected runtime')
            cached = self.expected_cache.get(address)
            if cached is None or cached[0] != runtime:
                cached = (runtime, '0x' + self.keccak256(bytes.fromhex(runtime[2:])).hex())
                self.expected_cache[address] = cached
                self.expected_raw_hashes_computed += 1
            rows.append((address, cached[1]))
        self.expected_cache = {address: self.expected_cache[address] for address in node.code_pins}
        return sorted(rows)

    def verify(self, node):
        # Expected code hashes are static metadata. Every actual hash is obtained
        # afresh below; there is no cross-guard cache of any live observation.
        need(sha(SOURCE.read_bytes()) == SOURCE_SHA, 'Guard source changed')
        rows = self.expected(node)
        before_records = len(node.records)
        for start in range(0, len(rows), GROUP):
            group = rows[start:start+GROUP]
            arguments = encode_word(32) + encode_word(len(group)) + b''.join(
                bytes.fromhex(address[2:]).rjust(32, b'\0') for address, _ in group)
            payload = '0x' + (self.creation + arguments).hex()
            reply = node.wire('eth_call', [{'data': payload, 'gas': hex(READ_GAS)}, 'latest'])
            need(type(reply) is str and len(reply) == 2 + (2 + len(group))*64
                 and re.fullmatch(r'0x(?:[0-9a-fA-F]{64})+', reply), 'Guard exact hash-vector output')
            words = [reply[index:index+64].lower() for index in range(2, len(reply), 64)]
            need(int(words[0], 16) == 32 and int(words[1], 16) == len(group), 'Guard exact vector ABI')
            need(['0x' + value for value in words[2:]] == [expected for _, expected in group],
                 'Owned runtime changed')
            self.calls += 1
        need(len(node.records) - before_records == (len(rows) + GROUP - 1)//GROUP,
             'Guard exactly one fresh code observation per group')
        need(sorted(node.code_pins.items()) == [(address, self.expected_cache[address][0]) for address, _ in rows],
             'Guard expected inventory changed during read')
        self.guards += 1
        self.targets += len(rows)

    def summary(self):
        return {'guards': self.guards, 'constructor_read_calls': self.calls,
                'live_target_hash_comparisons': self.targets,
                'expected_raw_hashes_computed': self.expected_raw_hashes_computed,
                'maximum_targets_per_guard': MAX_TARGETS, 'maximum_targets_per_call': GROUP,
                'gas_per_read_call': READ_GAS, 'artifact_sha256': self.artifact_sha256,
                'actual_hashes_cached_between_guards': False,
                'deployed_collector_instances': 0, 'financial_state_cached': False}


def derive_guard(original_guard, collector):
    """Preserve the exact old guard except its one full-code comparison loop."""
    source = inspect.getsource(original_guard)
    need(sha(source.encode()) == ORIGINAL_GUARD_SHA, 'Original guard source changed')
    old = "for target,pin in self.code_pins.items():require(self.wire('eth_getCode',[target,'latest']).lower()==pin,'Owned runtime changed')"
    need(source.count(old) == 1, 'Single original code-comparison loop')
    revised = textwrap.dedent(source.replace(old, '_q03_code_hash_collector.verify(self)'))
    namespace = dict(original_guard.__globals__)
    need('_q03_code_hash_collector' not in namespace, 'Exclusive private guard binding')
    namespace['_q03_code_hash_collector'] = collector
    exec(compile(revised, '<NEW_Q03_live_code_hash_guard>', 'exec'), namespace)
    return namespace['guard']
