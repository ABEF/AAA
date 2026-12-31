"""Fixed single-use STATICCALL plans for V12 unsigned contribution checks."""
from collections import Counter
from functools import lru_cache
import hashlib
import json
from pathlib import Path
import re

from frontend_api import binding_batch, wallet_rpc_batch as wire
from zzz_ops.abi import address, calldata, keccak256
from zzz_ops.errors import RpcError
from zzz_ops.work_budget import checkpoint, consume

SOURCE = '9994a51cdb11bf7a651d09c437e9d2875840cb6bbed4cc4acdf92d43b5b9693c'
ARTIFACT = '9ce9cb142d7b2d77838bb7f1cdd4f505e8458ade2323c8be3cc95d531c68e2e7'
CREATION = '932fd01d00dbac6737f7128e234a9928c295c5e4b41c130e081b8c540ed18298'
MAGIC = keccak256(b'PoPL.WalletEntryBatch.v1')
PLANS = {
    'configuration': (19, 125, 'abbf206d0e72b96830d94f3315a217c872916307e0464415d68052535565a25a'),
    'portfolio': (10, 71, '9ba258f7d4d32e281c0296bd5728be905b795c9e4d31bef7fd405b55ea30f5e3'),
}


@lru_cache(maxsize=1)
def _creation():
    root = Path(__file__).resolve().parent/'read_batch'
    try:
        with (root/'WalletEntryBatch.sol').open('rb') as f:
            source = f.read(32769)
        with (root/'WalletEntryBatch.json').open('rb') as f:
            raw = f.read(65537)
    except OSError:
        raise RpcError('Missing Entry binding reader') from None
    if hashlib.sha256(source).hexdigest() != SOURCE or hashlib.sha256(raw).hexdigest() != ARTIFACT:
        raise RpcError('Entry binding reader differs from review')
    artifact = json.loads(raw)
    code = bytes.fromhex(artifact['creation_bytecode'][2:])
    if (artifact['kind'] != 'constructor_only_static_wallet_entry_tool' or
            artifact['deployment_authorized'] is not False or artifact['source_sha256'] != SOURCE or
            artifact['creation_sha256'] != CREATION or hashlib.sha256(code).hexdigest() != CREATION):
        raise RpcError('Invalid Entry reader')
    return code


def _selectors(kind):
    from frontend_api import entry_rpc_batch as stages
    # Only PoPL modules. No user arguments, external dependencies or
    # variable widths. Preserve the getter multiplicities of each stage.
    if kind == 'configuration':
        for role in ('pools', 'oracle', 'liquidity', 'strategy', 'fees', 'membership', 'migration',
                     'entry', 'activation_assets', 'budget', 'balancing_router', 'portfolio_policy',
                     'lp_position_executor', 'protocol_policy', 'rebalance_confirmation', 'contribution_pricing'):
            yield role, 'access'
        table = stages._ENTRY
    elif kind == 'portfolio':
        table = stages._PHYSICAL
    else:
        raise ValueError('Unknown Entry binding plan')
    for section in (table, stages._CONFIRMATION):
        for role, names in section.items():
            if role not in ('position_manager', 'state_view'):
                for name in names.split():
                    if name != 'entryPolicy':
                        yield role, name
    if kind == 'configuration':
        for role in stages.ROLES:
            yield role, 'EXECUTION_PRICE_VERSION'
        yield 'liquidity', 'executionStrategy'
        yield 'lp_balance_math', 'EXECUTION_PRICE_VERSION'
        yield 'oracle', 'executionActive'
        yield 'oracle', 'executionSourceRevision'


@lru_cache(maxsize=2)
def _plan(kind):
    getters = tuple(_selectors(kind))
    roles = tuple(dict.fromkeys(role for role, _ in getters))
    rows = tuple((roles.index(role), calldata(name+'()')) for role, name in getters)
    plan = b''.join(bytes([index]) + bytes.fromhex(data[2:]) for index, data in rows)
    if (len(roles), len(rows), keccak256(plan).hex()) != PLANS[kind]:
        raise RpcError('Entry binding plan differs from review')
    return roles, rows, plan


def _arguments(kind, targets):
    roles, _, plan = _plan(kind)
    if (type(targets) is not tuple or len(targets) != len(roles) or
            any(type(a) is not str or address(a) != a for a in targets) or len(set(targets)) != len(roles)):
        raise ValueError('Expected distinct Entry reader targets')
    # abi.encode(address[],bytes) with both tails padded to a word boundary.
    head = (64, 96+32*len(targets), len(targets), *(int(a, 16) for a in targets), len(plan))
    return b''.join(v.to_bytes(32, 'big') for v in head) + plan + bytes(-len(plan) % 32)


def _parse(raw, args, chain, count):
    if (type(raw) is not str or len(raw) != 2+64*(4+count) or not re.fullmatch('0x[0-9a-fA-F]+', raw)):
        raise RpcError('Invalid Entry binding result')
    header = MAGIC + chain.to_bytes(32,'big') + keccak256(args) + count.to_bytes(32,'big')
    if bytes.fromhex(raw[2:258]) != header:
        raise RpcError('Entry binding proof identity mismatch')
    return tuple('0x'+raw[i:i+64].lower() for i in range(258, len(raw), 64))


class Proof:
    """One named subplan of a bounded Entry stage. No cache or dynamic inputs."""
    def __init__(self, kind, pins, calls):
        self.sealed = kind == 'sealed'
        if self.sealed:
            roles = tuple(wire._LINKS)
            rows, _ = binding_batch._plan()
        else:
            roles, rows, _ = _plan(kind)
        targets = tuple(pins[role] for role in roles)
        self.args = binding_batch._arguments(targets) if self.sealed else _arguments(kind, targets)
        self.keys = tuple((targets[i], data) for i, data in rows)
        # Match the entire multiplicity, including repeated independent reads.
        # An overlap with the direct plan would make consumption ambiguous.
        self.members = frozenset(self.keys)
        if Counter(k for k in calls if k in self.members) != Counter(self.keys):
            raise RpcError('Entry proof does not match the reviewed stage')

    def read(self, rpc, block):
        creation = binding_batch._creation() if self.sealed else _creation()
        code = creation + self.args
        if len(code) > 49152:
            raise RpcError('Oversized Entry binding input')
        tx = dict(data='0x'+code.hex(), gas=hex(24_000_000), value='0x0', **{'from':'0x'+'0'*40})
        count = len(self.keys)
        # _send charges the final unit, preflights each physical call and
        # repeats chain validation on transport retry at the captured block.
        for _ in range(count-1):
            consume('calls')
        raw, = wire._send(rpc, [('eth_call', [tx, block.copy()])], lengths=(32*(4+count),))
        checkpoint()
        if self.sealed:
            return binding_batch._parse(raw, self.args, rpc.chain_id)
        return _parse(raw, self.args, rpc.chain_id, count)
