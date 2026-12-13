"""Private V12 royalty-ledger proofs for one canonical request.

Read the ledger's currency list or its per-currency cohort fields. The
ordinary readers still check the inventory, opening rules and exact replay.
Token health, pending amounts and NFT claim calculations keep their own calls.
"""
from functools import lru_cache
import hashlib
import json
from pathlib import Path
import re

from frontend_api.canonical_cache import batch_rpc, cached, grouped, prefetch
from frontend_api.wallet_rpc_batch import ASSETS, COHORT, EFFECTIVE
from zzz_ops.abi import address, keccak256
from zzz_ops.errors import RpcError, WorkLimit
from zzz_ops.work_budget import checkpoint

ZERO = '0x' + '0'*40
CALL_GAS = 24_000_000
MAGIC = keccak256(b'PoPL.WalletRoyaltyBatch.v1')
SOURCE_SHA256 = '74f592b9a7f78639c6697214fecc2f50d7fdb52f86721b822434ffd529322c38'
ARTIFACT_SHA256 = '55cb410517961f627424a988805333c99ed434176a8ecb52d47c287b666fb40d'
CREATION_SHA256 = 'e9658cef9fc06a895c373b6569ac7c13bbcbd27a82eeb41a55587ee720257324'


def _fail(reason):
    from frontend_api.service import ProjectionError
    raise ProjectionError(reason)


@lru_cache(maxsize=1)
def _creation():
    root = Path(__file__).resolve().parent / 'read_batch'
    try:
        with (root/'WalletRoyaltyBatch.sol').open('rb') as src:
            source = src.read(32*1024+1)
        with (root/'WalletRoyaltyBatch.json').open('rb') as src:
            raw = src.read(64*1024+1)
    except OSError:
        _fail('Royalty reader artifact unavailable')
    if (len(source) > 32*1024 or len(raw) > 64*1024 or
            hashlib.sha256(source).hexdigest() != SOURCE_SHA256 or
            hashlib.sha256(raw).hexdigest() != ARTIFACT_SHA256):
        _fail('Royalty reader artifact differs')
    artifact = json.loads(raw)
    code = bytes.fromhex(artifact['creation_bytecode'][2:])
    if (artifact['kind'] != 'constructor_only_static_wallet_royalty_tool' or
            artifact['compiler'] != '0.8.26+commit.8a97fa7a' or
            artifact['source_sha256'] != SOURCE_SHA256 or artifact['deployment_authorized'] is not False or
            artifact['creation_sha256'] != CREATION_SHA256 or hashlib.sha256(code).hexdigest() != CREATION_SHA256):
        _fail('Royalty reader compilation differs')
    return code


def _arguments(target, mode, count, assets):
    """Fixed ABI(address,uint256,uint256,address[]), in ledger order."""
    if (type(mode) is not int or mode not in (0, 1, 2) or type(count) is not int or
            not 1 <= count <= 65 or type(assets) is not tuple or
            len(assets) != (count if mode else 0) or type(target) is not str or address(target) != target or
            mode and (assets[0] != ZERO or any(type(a) is not str or not re.fullmatch('0x[0-9a-f]{40}', a)
                                             for a in assets) or len(set(assets)) != count)):
        raise ValueError('Invalid royalty getter plan')
    words = (int(target, 16), mode, count, 128, len(assets), *(int(a, 16) for a in assets))
    return b''.join(x.to_bytes(32, 'big') for x in words)


def _parse(raw, arguments, chain, rows):
    if (not 1 <= rows <= 195 or type(raw) is not str or len(raw) != 2 + 64*(4+rows)
            or re.fullmatch('0x[0-9a-fA-F]+', raw) is None):
        _fail('Royalty reader reply length or encoding differs')
    header = bytes.fromhex(raw[2:258])
    if (header[:32] != MAGIC or int.from_bytes(header[32:64], 'big') != chain or
            header[64:96] != keccak256(arguments) or int.from_bytes(header[96:], 'big') != rows):
        _fail('Royalty reader response identity differs')
    return tuple('0x'+raw[i:i+64].lower() for i in range(258, len(raw), 64))


def prime_ledger(p, block, count, *, assets=(), effective=False):
    """Populate only verified raw keys, under the active worker's original budget."""
    if (not grouped(p) or getattr(p, 'wallet_royalty_batch', 0) != 1 or p.wallet_proof_batch != 1
            or p.mint_integration_version != 3 or p.canonical_schema != 12 or p.accounting_version != 7
            or type(block) is not dict or type(effective) is not bool):
        raise ValueError('Royalty reader requires grouped V12 admission')
    anchor = block.copy()
    if (set(anchor) != {'blockHash', 'requireCanonical'} or anchor['requireCanonical'] is not True or
            type(anchor['blockHash']) is not str or not re.fullmatch('0x[0-9a-f]{64}', anchor['blockHash'])):
        raise ValueError('Royalty reader requires the canonical block')
    target = p.contracts['royalties'].address
    mode = 2 if effective else 1 if assets else 0
    arguments = _arguments(target, mode, count, assets)
    if mode == 0:
        data = [ASSETS + f'{i:064x}' for i in range(count)]
    else:
        selectors = (COHORT[0], EFFECTIVE, COHORT[2]) if effective else COHORT
        data = [s + a[2:].rjust(64, '0') for a in assets for s in selectors]
    # Repeated admissions inside this one request may already have the full plan.
    # A previous failure is final, even if the remaining keys are absent.
    complete = True
    for key in data:
        hit, value = cached(p, anchor, target, key)
        if hit and value is None:
            _fail('Royalty getter previously failed')
        complete &= hit
    if complete:
        return
    initcode = _creation() + arguments
    if len(initcode) > 49_152:
        _fail('Royalty reader initcode exceeds its bound')
    tx = {'from': ZERO, 'value': '0x0', 'gas': hex(CALL_GAS), 'data': '0x'+initcode.hex()}
    try:
        raw = batch_rpc(p).call('eth_call', [tx, anchor.copy()])
    except WorkLimit:
        raise
    except RpcError:
        _fail('Cannot authenticate the royalty ledger')
    checkpoint()
    replies = _parse(raw, arguments, p.chain, len(data))
    prefetch(p, anchor, [(target, key, value) for key, value in zip(data, replies, strict=True)])
