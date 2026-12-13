"""Unsigned V12 keeper admission. No implicit upgrade from any older release."""
from __future__ import annotations

import hashlib
import json
import os
import re
from types import MappingProxyType

from zzz_ops.abi import address

REQUIRED = MappingProxyType({
    'keeper_release': 12, 'accounting_version': 7, 'custody_version': 5,
    'fee_intake_version': 1, 'royalty_settlement_version': 4,
    'protocol_policy_version': 2, 'mint_artwork_profile': 3, 'canonical_schema': 12,
    'maintenance_policy_version': 3, 'portfolio_version': 2, 'rebalance_confirmation_version': 3,
    'lp_routing_version': 3, 'execution_quality_version': 1, 'execution_price_version': 1,
})
ROLES = (
    'access', 'vault', 'strategy', 'fees', 'compounder', 'buyback', 'pools', 'rewards',
    'principal_exit', 'liquidity', 'balancing_router', 'pool_manager', 'state_view',
    'portfolio_policy', 'lp_balance_math', 'lp_position_executor', 'protocol_policy',
    'rebalance_confirmation', 'oracle', 'contribution_pricing', 'nft', 'canonical',
)

# The 37-source reviewed closure plus this admission module. Old heartbeat and
# scheduler schemas retain their exact membership. Runtime attestation, operator
# policy, independent source review and machine fencing are separate requirements.
SOURCE_FILES = (
    'keeper/__init__.py', 'keeper/alerts.py', 'keeper/cast_process.py', 'keeper/compound_policy.py',
    'keeper/health.py', 'keeper/monitor.py', 'keeper/operation_review.py', 'keeper/ops.py',
    'keeper/principal.py', 'keeper/rebalance_confirmation.py', 'keeper/recovery_bundle.py',
    'keeper/royalties.py', 'keeper/scheduling.py', 'keeper/sidecar_recovery.py',
    'keeper/v12_profile.py', 'keeper/watchdog.py', 'scripts/keeper-alerts.py',
    'scripts/keeper-recovery.py', 'scripts/keeper-schedule.py', 'scripts/keeper-sidecar-recovery.py',
    'zzz_ops/__init__.py', 'zzz_ops/abi.py', 'zzz_ops/errors.py', 'zzz_ops/ethereum_fees.py',
    'zzz_ops/execution_price.py', 'zzz_ops/lp_execution.py', 'zzz_ops/physical_portfolio.py',
    'zzz_ops/position.py', 'zzz_ops/price_policy.py', 'zzz_ops/production_v2.py',
    'zzz_ops/production_v4.py', 'zzz_ops/protocol_policy.py', 'zzz_ops/range_policy.py',
    'zzz_ops/rebalance_confirmation.py', 'zzz_ops/rpc.py', 'zzz_ops/state.py',
    'zzz_ops/tick_math.py', 'zzz_ops/work_budget.py',
)


def is_v12(config):
    if 'keeper_release' not in config:
        return False
    if type(config['keeper_release']) is not int or config['keeper_release'] != 12:
        raise ValueError('Unknown explicit keeper release')
    return True


def require_v12(config):
    if (not is_v12(config) or config.get('reviewed_for_live_use') is not False or
            any(k in config for k in ('keystore', 'password_file')) or
            any(type(config.get(k)) is not int or config[k] != v for k, v in REQUIRED.items()) or
            any(not isinstance(config.get(k), str) or not config[k].strip()
                for k in ('state_path', 'lock_path', 'health_path'))):
        raise ValueError('V12 keeper requires the complete unsigned release profile')
    contracts = config.get('contracts')
    hashes = config.get('code_hashes')
    if (type(config.get('chain_id')) is not int or not 0 < config['chain_id'] < 2**256 or
            config.get('accounting_model', 'shared-pools-v2') != 'shared-pools-v2' or
            not isinstance(contracts, dict) or not isinstance(hashes, dict) or
            not set(ROLES) <= set(contracts) or
            len({address(contracts[k]) for k in ROLES}) != len(ROLES) or
            any(not isinstance(k, str) or not re.fullmatch('[A-Za-z_][A-Za-z0-9_]{0,63}', k)
                for k in contracts) or
            any(not isinstance(hashes.get(k), str) or
                not re.fullmatch('0x[0-9a-fA-F]{64}', hashes[k]) or int(hashes[k], 16) == 0
                for k in (*contracts, 'idle_compounding_budget'))):
        raise ValueError('V12 requires distinct roles and complete runtime pins')
    address(config.get('sender'))
    address(config.get('idle_compounding_budget'))
    for addr in contracts.values():
        address(addr)


def source_hashes():
    from keeper import recovery_bundle as recovery
    return recovery._sources(SOURCE_FILES, recovery._Budget(60, recovery.DEFAULT_BYTES))


def keeper_identity(config, sources=None):
    """Bind immutable release and deployment identity, independently of storage paths."""
    require_v12(config)
    if sources is None:
        sources = source_hashes()
    if (not isinstance(sources, dict) or set(sources) != set(SOURCE_FILES) or
            any(not isinstance(h, str) or not re.fullmatch('[0-9a-f]{64}', h) or not int(h, 16)
                for h in sources.values())):
        raise ValueError('Invalid V12 keeper source set')
    data = dict(REQUIRED, chain_id=config['chain_id'], sender=address(config['sender']),
        contracts={k: address(v) for k, v in config['contracts'].items()},
        idle_compounding_budget=address(config['idle_compounding_budget']),
        code_hashes={k: config['code_hashes'][k].lower()
                     for k in (*config['contracts'], 'idle_compounding_budget')},
        source_files_sha256=sources)
    return hashlib.sha256(json.dumps(data, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


class UnsignedRelease:
    """Keep deployment and source pins distinct from mutable maintenance policy."""

    def __init__(self, config, sources):
        self.marker = keeper_identity(config, sources)
        self.identity = dict(REQUIRED, chain_id=config['chain_id'], sender=address(config['sender']),
            contracts={k: address(v) for k, v in config['contracts'].items()},
            accounting_model='shared-pools-v2', v12_identity=self.marker)
        self.heartbeat = dict(REQUIRED, v12_identity=self.marker, source_files_sha256=sources)
        self.previous = None

    def check_release(self, keeper):
        from keeper.recovery_bundle import _semantic
        if (keeper.live or _semantic(keeper.config) != keeper.configuration_sha256 or
                keeper_identity(keeper.config) != self.marker):
            raise ValueError('Keeper release changed. Preserve the exact V12 journal and sources.')

    def load(self, keeper, default, initialize):
        from keeper import recovery_bundle as recovery
        if initialize:
            recovery._path(keeper.path, kind='new')
            return dict(default, v12_identity=self.marker)
        if not os.path.lexists(keeper.path):
            raise ValueError('Missing V12 journal. Restore it or explicitly initialize an unused sender.')
        raw = recovery._read(keeper.path, recovery.DEFAULT_BYTES, recovery._Budget(60, recovery.DEFAULT_BYTES))
        value = recovery._state(raw, self.identity)
        self.previous = hashlib.sha256(raw).digest()
        return value

    def save(self, keeper):
        from keeper import recovery_bundle as recovery
        from zzz_ops.state import atomic_json
        # Preserve default durable JSON formatting, including the native newline.
        # Recovery must be able to consume every successful publication.
        raw = (json.dumps(keeper.state, indent=2, sort_keys=True, allow_nan=False) +
               '\n').replace('\n', os.linesep).encode()
        if keeper.live or len(raw) > recovery.DEFAULT_BYTES:
            raise ValueError('V12 unsigned journal publication refused')
        recovery._state(raw, self.identity)
        if self.previous is None:
            recovery._path(keeper.path, kind='new')
        else:
            old = recovery._read(keeper.path, recovery.DEFAULT_BYTES, recovery._Budget(60, recovery.DEFAULT_BYTES))
            if hashlib.sha256(old).digest() != self.previous:
                raise ValueError('The V12 journal changed outside this writer')
        atomic_json(keeper.path, keeper.state)
        self.previous = hashlib.sha256(raw).digest()


def verify_bindings(keeper):
    """Reuse the read-only V12 checks on one canonical block before fresh work."""
    from copy import copy
    from keeper.operation_review import PinnedReads, Review, _header
    from zzz_ops.rpc import RpcError
    rpc = keeper.rpc
    if rpc.call('eth_chainId', []) != keeper.chain:
        raise RpcError('V12 chain identity differs')
    raw = rpc.call('eth_getBlockByNumber', ['latest', False])
    anchor = _header(raw)
    pinned = copy(keeper)
    pinned.rpc = PinnedReads(rpc, raw)
    review = Review(pinned, raw, True, simulate=False)
    review.verify_fixed_artwork()
    for role in ROLES:
        review.pin(role)
    review.pin('idle_compounding_budget', address(keeper.config['idle_compounding_budget']))
    if (_header(rpc.call('eth_getBlockByNumber', [hex(anchor['number']), False])) != anchor or
            rpc.call('eth_chainId', []) != keeper.chain):
        raise RpcError('V12 binding anchor changed')
    return anchor['timestamp']
