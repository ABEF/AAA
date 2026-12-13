"""One private V12 sealed-link proof, after code pins, identity and seal.

The constructor has one immutable selector/argument plan. The 23 addresses
come from the authenticated inventory. Reconstruct the ordinary 105 raw cache
keys from that same plan. No runtime, token, financial or header cache here.
"""
from functools import lru_cache
import hashlib
import json
from pathlib import Path
import re

from frontend_api.wallet_rpc_batch import _LINKS, _MODULES, _send
from zzz_ops.abi import address, calldata, keccak256
from zzz_ops.errors import RpcError
from zzz_ops.work_budget import checkpoint, consume

SOURCE = 'e7f1a96153dd261c5509e691020e18c2d5d3847814eed150034d37b382706aea'
ARTIFACT = 'd3d23c0ddee746c73388402b00718fe895c3613dba853f6427789149a799c27b'
CREATION = '7f89fc361de8d59485fae77efbd7be06eb3b72121808b830994661941ce76be8'
PLAN = '5ecacde904475a74690d167e0ce1d83237a89dd390922cb101bd8d2a7e0d107a'
MAGIC = keccak256(b'PoPL.WalletBindingBatch.v1')
ROWS = 105
SIZE = 32 * (4 + ROWS)


@lru_cache(maxsize=1)
def _creation():
    root = Path(__file__).resolve().parent / 'read_batch'
    try:
        with (root/'WalletBindingBatch.sol').open('rb') as src:
            source = src.read(32*1024+1)
        with (root/'WalletBindingBatch.json').open('rb') as src:
            raw = src.read(64*1024+1)
    except OSError:
        raise RpcError('Missing binding program') from None
    if hashlib.sha256(source).hexdigest() != SOURCE or hashlib.sha256(raw).hexdigest() != ARTIFACT:
        raise RpcError('Unreviewed binding program')
    artifact = json.loads(raw)
    code = bytes.fromhex(artifact['creation_bytecode'][2:])
    if (artifact['kind'] != 'constructor_only_static_wallet_binding_tool' or
            artifact['compiler'] != '0.8.26+commit.8a97fa7a' or
            artifact['source_sha256'] != SOURCE or artifact['deployment_authorized'] is not False or
            artifact['creation_sha256'] != CREATION or hashlib.sha256(code).hexdigest() != CREATION):
        raise RpcError('Binding program differs from review')
    return code


@lru_cache(maxsize=1)
def _plan():
    roles = tuple(_LINKS)
    rows = [(i, calldata(name+'()')) for i, names in enumerate(_LINKS.values()) for name in names.split()]
    rows.extend((roles.index('access'), data) for data in _MODULES)
    rows.append((roles.index('handoff'), calldata('moduleAt(uint8)', 3)))
    plan = b''.join(bytes((index,)) + bytes.fromhex(data[2:]) for index, data in rows)
    if (len(roles) != 23 or len(rows) != ROWS or len(plan) != 845 or
            any(len(data) != (10 if i < 95 else 74) for i, (_, data) in enumerate(rows)) or
            keccak256(plan).hex() != PLAN):
        raise RpcError('Invalid sealed binding plan')
    return tuple(rows), plan


def _arguments(targets):
    if (type(targets) is not tuple or len(targets) != 23 or
            any(type(t) is not str or address(t) != t for t in targets) or len(set(targets)) != 23):
        raise ValueError('Expected distinct reviewed binding targets')
    _, plan = _plan()
    # abi.encode(address[23], bytes) uses 24 head words and a length-prefixed tail.
    head = (*(int(t, 16) for t in targets), 24*32, len(plan))
    return b''.join(v.to_bytes(32, 'big') for v in head) + plan + bytes(-len(plan) % 32)


def _parse(raw, arguments, chain):
    if (type(raw) is not str or len(raw) != 2+2*SIZE or not re.fullmatch('0x[0-9a-fA-F]+', raw)):
        raise RpcError('Invalid binding proof size or encoding')
    header = bytes.fromhex(raw[2:258])
    if (header[:32] != MAGIC or int.from_bytes(header[32:64], 'big') != chain or
            header[64:96] != keccak256(arguments) or int.from_bytes(header[96:], 'big') != ROWS):
        raise RpcError('Binding proof identity mismatch')
    return tuple('0x'+raw[i:i+64].lower() for i in range(258, len(raw), 64))


def read(p, block, rows, rpc):
    """Match the complete ordinary miss list before issuing the single call."""
    from frontend_api.canonical_cache import grouped
    if (not grouped(p) or p.wallet_binding_batch != 1 or p.wallet_royalty_batch != 1 or
            p.canonical_schema != 12 or p.mint_integration_version != 3 or p.chain != rpc.chain_id or
            type(block) is not dict or set(block) != {'blockHash', 'requireCanonical'} or
            block['requireCanonical'] is not True or type(block['blockHash']) is not str or
            not re.fullmatch('0x[0-9a-f]{64}', block['blockHash'])):
        raise ValueError('Expected private fixed-artwork binding check')
    targets = tuple(p.contracts[role].address for role in _LINKS)
    args = _arguments(targets)
    plan, _ = _plan()
    if rows != [('eth_call', [{'to': targets[i], 'data': data}, block]) for i, data in plan]:
        raise RpcError('Incomplete or inconsistent sealed binding reads')
    code = _creation()+args
    if len(code) > 49152:
        raise RpcError('Binding reader input exceeds limit')
    tx = {'from': '0x'+'0'*40, 'value':'0x0', 'gas':hex(24_000_000), 'data':'0x'+code.hex()}
    # Keep charging the original 105 logical proofs. _send charges the last
    # unit and performs its own chain preflight for the one actual eth_call.
    for _ in range(ROWS - 1):
        consume('calls')
    raw, = _send(rpc, [('eth_call', [tx, block.copy()])], lengths=(SIZE,))
    checkpoint()
    return _parse(raw, args, p.chain)
