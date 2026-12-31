"""Confirmed single-NFT projection using the deployed contracts' actual view ABI.

All contract reads use EIP-1898 requireCanonical block hashes. There is no
latest-state fallback, balance cache, inferred USD reward value or write RPC.
"""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
import re
import time
from typing import Any, Callable

from frontend_api.fixed_artwork import DOMAIN as FIXED_DOMAIN, provenance as artwork_provenance, verify_id, verify_identity
from frontend_api.history import History, HistoryError
from frontend_api.lifecycle import read_lifecycle
from zzz_ops.abi import address, calldata, decode_words, keccak256
from zzz_ops.rpc import Rpc, RpcError
from zzz_ops.state import integer
from zzz_ops.work_budget import BudgetedRPC, bounded_request, checkpoint, expire_at
from zzz_ops.errors import WorkLimit
from zzz_ops.position import decode_position, position_word_count, status_name

ZERO = '0x' + '0' * 40
ROLES = ('access', 'nft', 'vault', 'rewards', 'royalties', 'claim_router', 'handoff', 'vault_canonical')
STATUS = ('none', 'active', 'outbound', 'remote', 'inbound', 'dormant', 'parked')
EVOLUTION = ('dormant', 'activated', 'enhanced', 'singularity', 'lp_exited')
UNAVAILABLE = {
    'wallet_inventory': 'Confirmed indexer history is not configured; no empty wallet inventory is inferred.',
    'previously_claimed': 'Confirmed indexer history is not configured; no zero lifetime total is inferred.',
    'fees_all_time': 'Requires funded-receipt history and attribution; current balances are not lifetime revenue.',
    'fees_last_24h': 'Requires timestamped funded-receipt history and attribution; no volume-based estimate is substituted.',
    'reward_usd': 'No reviewed historical/current reward-asset USD conversion is configured.',
    'individual_collective_breakdown': 'LP claimable is the exact contract total; unsettled component projections are not reconstructed.',
}


class ProjectionError(RpcError):
    """A fail-closed read; never serve an unverified or partial position."""


class UnknownNFT(ValueError):
    """The pinned NFT reports no mint ordinal for this token ID."""


def _keys(item: Any, expected: set[str], name: str) -> None:
    if not isinstance(item, dict) or set(item) != expected:
        raise ValueError(f'{name} has missing or unexpected fields')


def _hash(value: Any) -> str:
    if not isinstance(value, str) or not re.fullmatch(r'0x[0-9a-fA-F]{64}', value):
        raise ValueError('Expected a 32-byte hash')
    if int(value, 16) == 0:
        raise ValueError('Zero hash is not a deployment pin')
    return value.lower()


def token_id(value: Any) -> int:
    """No float, hex, sign, bool, oversized or ambiguous leading-zero IDs."""
    if isinstance(value, str) and not re.fullmatch(r'0|[1-9][0-9]{0,77}', value):
        raise ValueError('Expected canonical decimal uint256 token ID')
    number = integer(value, 'token_id')
    if number >= 1 << 256:
        raise ValueError('Token ID exceeds uint256')
    return number


def _quantity(value: Any) -> int:
    # Block heights and timestamps share the signed 64-bit history domain.
    if (type(value) is not str or len(value) > 18 or
            not re.fullmatch(r'0x(?:0|[1-9a-fA-F][0-9a-fA-F]*)', value) or int(value, 16) >= 1 << 63):
        raise ProjectionError('Malformed RPC quantity')
    return int(value, 16)


def selected_header(p, safe, number):
    """Check a fresh numbered read against any anchor already seen at that height."""
    header = p._header(hex(number))
    if (header['number'] != number or
            number == safe['number'] and header != safe or
            number == p.start and header['hash'] != p.start_hash):
        raise ProjectionError('Selected block changed since confirmation')
    p._fresh(header)
    expire_at(header['timestamp'] + p.max_age, p.clock)
    return header


def _wallet_owners(p, wallet, identifiers, history, lifecycle, block):
    # These two ownership routes use unseeded Transfer replay. The first
    # insertion of an ID is its mint, including ordered canonical imports.
    # A transfer updates the owner in place. Never infer this from a sorted
    # inventory, a checkpoint map or a paginated subset.
    if getattr(p, 'mint_integration_version', 1) == 3:
        selected = set(identifiers)
        count = history.provenance['minted_count']
        for ordinal, identifier in enumerate(history.owners, 1):
            if identifier in selected:
                checkpoint()
                verify_id(lifecycle, identifier, ordinal, count)
    for identifier in identifiers:
        if p._addr('nft', 'ownerOf(uint256)', identifier, block=block) != wallet:
            raise HistoryError('Indexed wallet token is not owned by the canonical wallet')


def _bool(word: str) -> bool:
    value = int(word, 16)
    if value not in (0, 1):
        raise ProjectionError('Noncanonical ABI boolean')
    return bool(value)


def _address_word(word: str, *, native: bool = False) -> str:
    if int(word[:24], 16) != 0:
        raise ProjectionError('Noncanonical ABI address')
    result = '0x' + word[24:]
    if result == ZERO and native:
        return result
    try:
        return address(result)
    except ValueError as exc:
        raise ProjectionError('Unexpected zero ABI address') from exc


@dataclass(frozen=True)
class Contract:
    address: str
    code_hash: str


@dataclass(frozen=True)
class Asset:
    address: str
    decimals: int
    symbol: str
    code_hash: str | None


def _traits(p, identifier, ordinal, block):
    """One validated display and economic rarity for card and collection views."""
    if getattr(p, 'mint_integration_version', 1) == 3:
        from frontend_api.fixed_artwork import verify_traits
        rarity, palette, pattern, _ = verify_traits(p, identifier, ordinal, block)
    else:
        ready = _bool(p._call(p.contracts['nft'].address, 'traitsReady(uint256)', identifier, block=block)[0])
        if not ready:
            return False, None, None
        rarity, palette, pattern = (p._uint('nft', field + '(uint256)', identifier, block=block)
                                    for field in ('rarityOf', 'paletteOf', 'patternOf'))
        if rarity > 2 or palette > 57 or pattern > 3:
            raise ProjectionError('Traits exceed the immutable artwork catalogue')
    return True, dict(rarity=('Commun', 'Rare', 'Legendary')[rarity], palette=palette, pattern=pattern), rarity


def _metadata_policy(p, block):
    from zzz_ops.protocol_policy import observe
    try:
        return observe(lambda target, method, *args, count: p._call(target, method, *args, block=block, words=count),
                       policy=p.contracts['protocol_policy'].address, access=p.contracts['access'].address,
                       domain='metadata', expected_version=2 if getattr(p, 'mint_integration_version', 1) == 3 else 1)
    except (ValueError, TypeError, KeyError) as exc:
        raise ProjectionError('NFT evolution policy cannot be authenticated') from exc


class Projection:
    """One canonical deployment, approved assets and immutable code identities.

    Construction validates configuration only. Actual deployment, seal, asset
    admission and code checks run at the selected block on EVERY request.
    """

    def __init__(self, config: dict[str, Any], rpc: Rpc | None = None,
                 clock: Callable[[], float] = time.time, *,
                 _checkpoint_admission=None, _prepare_checkpoint_admission=False):
        if type(_prepare_checkpoint_admission) is not bool or (
                _prepare_checkpoint_admission and _checkpoint_admission is not None):
            raise ValueError('Invalid private checkpoint admission mode')
        expected = {'schema', 'chain_id', 'rpc_urls', 'deployment_block',
                    'deployment_block_hash', 'confirmations', 'max_block_age_seconds', 'contracts', 'assets'}
        if isinstance(config, dict) and 'accounting_version' in config:
            expected.add('accounting_version')
        if isinstance(config, dict) and 'mint_integration_version' in config:
            expected.add('mint_integration_version')
        if isinstance(config, dict) and config.get('mint_integration_version') == 3:
            expected.update(k for k in ('mint_artwork_profile', 'canonical_schema') if k in config)
        if isinstance(config, dict) and 'execution_price_version' in config:
            expected.add('execution_price_version')
        if isinstance(config, dict) and 'fee_intake_version' in config:
            expected.add('fee_intake_version')
        if isinstance(config, dict) and 'protocol_policy_version' in config:
            expected.add('protocol_policy_version')
        if isinstance(config, dict) and 'custody_version' in config:
            expected.add('custody_version')
        if isinstance(config, dict) and 'history' in config:
            expected.add('history')
        if isinstance(config, dict) and 'predecessors' in config:
            expected.add('predecessors')
        if isinstance(config, dict) and 'royalty_reporting' in config:
            expected.add('royalty_reporting')
        if isinstance(config, dict) and 'earnings_history' in config:
            expected.add('earnings_history')
        if isinstance(config, dict) and 'wallet_read_batch' in config:
            expected.add('wallet_read_batch')
        if isinstance(config, dict) and 'wallet_summary_batch' in config:
            expected.add('wallet_summary_batch')
        if isinstance(config, dict) and 'wallet_rpc_batch' in config:
            expected.add('wallet_rpc_batch')
        if isinstance(config, dict) and 'wallet_transport_batch' in config:
            expected.add('wallet_transport_batch')
        if isinstance(config, dict) and 'wallet_binding_batch' in config:
            expected.add('wallet_binding_batch')
        if isinstance(config, dict) and 'wallet_royalty_batch' in config:
            expected.add('wallet_royalty_batch')
        if isinstance(config, dict) and 'wallet_proof_batch' in config:
            expected.add('wallet_proof_batch')
        if isinstance(config, dict) and 'runtime_catalogue' in config:
            expected.add('runtime_catalogue')
        _keys(config, expected, 'configuration')
        if type(config['schema']) is not int or config['schema'] != 2:
            raise ValueError('Unsupported frontend API configuration schema')
        self.accounting_version = config.get('accounting_version', 1)
        if type(self.accounting_version) is not int or self.accounting_version not in (1,2,3,4,5,6,7):
            raise ValueError('Unsupported deployment accounting version')
        self.wallet_read_batch = config.get('wallet_read_batch', 0)
        if (type(self.wallet_read_batch) is not int or self.wallet_read_batch not in (0, 1) or
                self.wallet_read_batch == 1 and (self.accounting_version != 7 or 'earnings_history' not in config)):
            raise ValueError('Wallet read batching requires explicit exact LP and earnings history')
        self.wallet_summary_batch=config.get('wallet_summary_batch',0)
        if (type(self.wallet_summary_batch) is not int or self.wallet_summary_batch not in (0,1) or
                self.wallet_summary_batch==1 and (self.accounting_version!=7 or self.wallet_read_batch!=1 or
                    'earnings_history' not in config or 'predecessors' in config)):
            raise ValueError('Complete wallet summary requires explicit original exact7/read1 and earnings history')
        from zzz_ops.execution_price import version as execution_price_version
        self.execution_price_version = execution_price_version(config.get('execution_price_version', 0))
        if self.execution_price_version and self.accounting_version != 7:
            raise ValueError('Execution-price1 requires the explicit accounting7 read profile')
        # Identical Position tuples do not make mint, policy or canonical
        # records interchangeable. Reject partial upgrades before any RPC.
        self.mint_integration_version = config.get('mint_integration_version', 1)
        if (type(self.mint_integration_version) is not int or
                self.mint_integration_version not in (1, 2, 3) or
                self.mint_integration_version != 1 and self.accounting_version != 7):
            raise ValueError('Unsupported explicit mint integration profile')
        self.mint_artwork_profile = config.get('mint_artwork_profile')
        self.canonical_schema = config.get('canonical_schema')
        if self.mint_integration_version == 3:
            if (type(self.mint_artwork_profile) is not int or self.mint_artwork_profile != 3 or
                    type(self.canonical_schema) is not int or self.canonical_schema != 12 or
                    self.execution_price_version != 1):
                raise ValueError('Fixed artwork mint integration requires explicit mint3, canonical V12 and execution-price1')
        self.wallet_rpc_batch = config.get('wallet_rpc_batch', 0)
        if (type(self.wallet_rpc_batch) is not int or self.wallet_rpc_batch not in (0, 1) or
                self.wallet_rpc_batch and (self.wallet_summary_batch != 1 or self.mint_integration_version != 3)):
            raise ValueError('Grouped RPC requires original V12 complete wallet reads')
        self.wallet_proof_batch = config.get('wallet_proof_batch', 0)
        if (type(self.wallet_proof_batch) is not int or self.wallet_proof_batch not in (0, 1)
                or self.wallet_proof_batch and not self.wallet_rpc_batch):
            raise ValueError('Proof grouping requires explicit grouped V12 RPC')
        self.wallet_royalty_batch = config.get('wallet_royalty_batch', 0)
        if (type(self.wallet_royalty_batch) is not int or self.wallet_royalty_batch not in (0, 1)
                or self.wallet_royalty_batch and not self.wallet_proof_batch):
            raise ValueError('Royalty reader requires grouped V12 proofs')
        self.wallet_binding_batch = config.get('wallet_binding_batch', 0)
        if (type(self.wallet_binding_batch) is not int or self.wallet_binding_batch not in (0, 1)
                or self.wallet_binding_batch and not self.wallet_royalty_batch):
            raise ValueError('Binding reader requires the complete V12 wallet profile')
        self.wallet_transport_batch = config.get('wallet_transport_batch', 0)
        if (type(self.wallet_transport_batch) is not int or self.wallet_transport_batch not in (0, 1)
                or self.wallet_transport_batch and not self.wallet_binding_batch):
            raise ValueError('Wallet transport requires the complete V12 binding profile')
        # Builders, unsigned preparation, injected transports and unprepared
        # projections keep their ordinary scalar transport. Only the private
        # read worker has a fully checked admission and its own real client.
        self._rpc_groups = bool(self.wallet_rpc_batch and _checkpoint_admission is not None and rpc is None)
        historical_custody = 4 if self.accounting_version in (5,6,7) else 3 if self.accounting_version==4 else 0
        self.custody_version = config.get('custody_version',historical_custody)
        allowed_custody = (5,) if self.accounting_version==7 else (4,5) if self.accounting_version==6 else (historical_custody,)
        if type(self.custody_version) is not int or self.custody_version not in allowed_custody:
            raise ValueError('Unsupported explicit custody authorization profile')
        self.protocol_policy_version=config.get('protocol_policy_version',0)
        policy_version = 2 if self.mint_integration_version == 3 else 1 if self.accounting_version in (6, 7) else 0
        if type(self.protocol_policy_version) is not int or self.protocol_policy_version != policy_version:
            raise ValueError('Protocol policy differs from the selected accounting and mint profiles')
        self.fee_intake_version = config.get('fee_intake_version', 0)
        if type(self.fee_intake_version) is not int or self.fee_intake_version not in (0, 1) or \
                (self.fee_intake_version == 1 and self.accounting_version not in (2,3,4,5,6,7)):
            raise ValueError('Unsupported LP fee-intake profile')
        if self.accounting_version in (3,4,5,6,7) and self.fee_intake_version != 1:
            raise ValueError('Local Position V3 requires LP-only fee intake')
        self.dormant_status = 3 if self.accounting_version in (3,4,5,6,7) else 5
        self.parked_status = 4 if self.accounting_version in (3,4,5,6,7) else 6
        self.chain = integer(config['chain_id'], 'chain_id', minimum=1)
        self.start = integer(config['deployment_block'], 'deployment_block')
        self.start_hash = _hash(config['deployment_block_hash'])
        self.confirmations = integer(config['confirmations'], 'confirmations', minimum=1)
        self.max_age = integer(config['max_block_age_seconds'], 'max_block_age_seconds', minimum=1)
        if self.confirmations > 10000 or self.max_age > 86400:
            raise ValueError('Unbounded confirmations or accepted block age')
        if self.wallet_transport_batch and self.max_age > 120:
            raise ValueError('V12 wallet transport requires a snapshot age of at most 120 seconds')
        urls = config['rpc_urls']
        if not isinstance(urls, list) or not 1 <= len(urls) <= 4 or any(not isinstance(x, str) for x in urls):
            raise ValueError('One to four fixed RPC URLs are required')
        validated_rpc = Rpc(urls, self.chain, timeout=5, retries=2)
        chosen_rpc = rpc or validated_rpc
        self.rpc = chosen_rpc if isinstance(chosen_rpc, BudgetedRPC) else BudgetedRPC(chosen_rpc)
        self.clock = clock
        self.roles = ROLES + (('principal_exit',) if self.accounting_version in (4,5,6,7) else ())
        if self.accounting_version==7:self.roles+=('rewards_canonical',)
        if self.mint_integration_version in (2, 3):
            self.roles += ('seadrop_mint', 'seadrop')
        if self.accounting_version in (5,6,7):
            from frontend_api.portfolio_v5 import ROLES as old_portfolio_roles
            from frontend_api.portfolio_v6 import ROLES as policy_portfolio_roles
            portfolio_roles = policy_portfolio_roles if self.accounting_version in (6,7) else old_portfolio_roles
            self.roles += portfolio_roles
        _keys(config['contracts'], set(self.roles), 'contracts')
        self.contracts = {}
        for role in self.roles:
            item = config['contracts'][role]
            _keys(item, {'address', 'code_hash'}, f'contract {role}')
            self.contracts[role] = Contract(address(item['address']), _hash(item['code_hash']))
        if len({x.address for x in self.contracts.values()}) != len(self.roles):
            raise ValueError('Each configured contract must have a distinct address')
        if not isinstance(config['assets'], list) or len(config['assets']) > (97 if isinstance(config.get('royalty_reporting'),dict) and config['royalty_reporting'].get('schema') in (4,5) else 49):
            raise ValueError('Bounded asset descriptor list is required')
        self.assets = {}
        for item in config['assets']:
            _keys(item, {'address', 'decimals', 'symbol', 'code_hash'}, 'asset')
            addr = ZERO if item['address'] == ZERO else address(item['address'])
            decimals = integer(item['decimals'], 'decimals')
            if decimals > 36 or addr == ZERO and decimals != 18:
                raise ValueError('Unsupported asset decimals')
            if not isinstance(item['symbol'], str) or not re.fullmatch(r'[A-Za-z0-9._-]{1,16}', item['symbol']):
                raise ValueError('Asset symbols must be bounded ASCII display labels')
            code_hash = None if addr == ZERO else _hash(item['code_hash'])
            if addr == ZERO and item['code_hash'] is not None:
                raise ValueError('Native ETH has no token runtime code pin')
            if addr in self.assets or addr in {x.address for x in self.contracts.values()}:
                raise ValueError('Repeated asset or asset/contract collision')
            self.assets[addr] = Asset(addr, decimals, item['symbol'], code_hash)
        self.royalty_reporting = None
        if 'royalty_reporting' in config:
            from frontend_api.royalty_reporting import Reporting
            self.royalty_reporting = Reporting(config['royalty_reporting'], self)
        if self.accounting_version==7 and (self.royalty_reporting is None or self.royalty_reporting.schema!=5):
            raise ValueError('Accounting7 requires explicit original-currency royalty4 reporting')
        self.history = None
        if 'history' in config:
            self.history = History(config['history'], chain_id=self.chain,
                                   nft=self.contracts['nft'].address, rewards=self.contracts['rewards'].address,
                                   royalties=self.contracts['royalties'].address)
            if self.history.start > self.start:
                raise ValueError('History must start no later than the deployment anchor')
        from frontend_api.runtime_catalogue import configured as configured_runtime_catalogue
        self.runtime_catalogue = configured_runtime_catalogue(config)
        self.identity = hashlib.sha256(json.dumps({k: v for k, v in config.items() if k != 'rpc_urls'},
                                                  sort_keys=True, separators=(',', ':')).encode()).hexdigest()
        self.lineage = None
        if 'predecessors' in config:
            from frontend_api.lineage import Lineage
            self.lineage = Lineage(config['predecessors'], self, config)
        self.earnings_history = None
        if _checkpoint_admission is not None or _prepare_checkpoint_admission:
            if (self.accounting_version != 7 or self.wallet_read_batch != 1 or
                    self.lineage is not None or
                    not isinstance(config.get('earnings_history'), dict) or
                    'checkpoint' not in config['earnings_history']):
                raise ValueError('Checkpoint admission requires original exact7/read1 and a reviewed checkpoint')
        if 'earnings_history' in config:
            from frontend_api.earnings import Earnings
            self.earnings_history = Earnings(config['earnings_history'], self,
                _checkpoint_admission=_checkpoint_admission,
                _prepare_checkpoint_admission=_prepare_checkpoint_admission)

    def _header(self, tag: str) -> dict[str, Any]:
        raw = self.rpc.call('eth_getBlockByNumber', [tag, False])
        return self._decode_header(tag, raw)

    @staticmethod
    def _decode_header(tag, raw):
        if not isinstance(raw, dict):
            raise ProjectionError('Missing confirmed block header')
        try:
            header = {'number': _quantity(raw['number']), 'hash': _hash(raw['hash']),
                      'timestamp': _quantity(raw['timestamp'])}
        except (KeyError, ValueError) as exc:
            raise ProjectionError('Malformed block header') from exc
        if header['number'] != int(tag, 16):
            raise ProjectionError('Requested block header has the wrong number')
        return header

    def _anchor_pair(self, number, *, closing):
        """Only the live deployment and view headers are independent here."""
        if not getattr(self, 'wallet_transport_batch', 0):
            return None
        from frontend_api.wallet_rpc_batch import read_header_pair
        pair = read_header_pair(self, number, closing=closing)
        if pair is None:
            return None
        deployment = self._decode_header(hex(self.start), pair[0])
        view = self._decode_header(hex(number), pair[1])
        if number == self.start and deployment != view:
            raise ProjectionError('Inconsistent headers at deployment height')
        return deployment, view

    def _call(self, target: str, signature: str, *args: Any, block: dict[str, Any], words: int = 1) -> list[str]:
        # Zero is a legitimate explicitly typed currency, never a contract
        # target. Legacy profiles keep their conversion-only native ABI; the
        # native accounting profile opts into the additional currency getters.
        try:
            target = address(target)
        except ValueError as exc:
            raise ProjectionError('Invalid contract call target') from exc
        native_slots = {
            'claimable(uint256,address)': {1}, 'eligibleFor(uint256,address)': {1},
            'claimableComponents(uint256,address)': {1}, 'directLiabilities(address)': {0},
            'liabilities(address)': {0}, 'orphaned(address)': {0},
            'ownerIndex(uint256,address)': {1}, 'eligibleCount(address)': {0},
            'effectiveEligibleCount(address)': {0},
            'openingPool(address)': {0}, 'allocationCursor(address)': {0},
            'dust(uint256,address)': {1},
            'eligibleWeight(address)': {0}, 'index(address)': {0}, 'pending(address)': {0},
            'custodyNonce(address)': {0},
        }
        if self.accounting_version in (2,3,4,5,6,7):
            native_slots.update({
                'feeds(address)': {0}, 'price(address)': {0}, 'tokenDecimals(address)': {0},
                'priceBounds(address)': {0},
                'value(address,uint256)': {0}, 'quote(address,address,uint256)': {0, 1},
                'referenceX96(address,address)': {0, 1}, 'activePolicy(address)': {0},
                'isAsset(address)': {0}, 'isContributionAsset(address)': {0},
            })
        replacements = {i for i in native_slots.get(signature, ()) if i < len(args) and args[i] == ZERO}
        safe = tuple('0x' + '0' * 39 + '1' if i in replacements else arg for i, arg in enumerate(args))
        data = calldata(signature, *safe)
        for i in replacements:
            start = 10 + 64 * i
            data = data[:start] + '0' * 64 + data[start + 64:]
        raw = self.rpc.call('eth_call', [{'to': target, 'data': data}, block])
        try:
            result = decode_words(raw)
        except ValueError as exc:
            raise ProjectionError('Malformed static ABI result') from exc
        if len(result) != words:
            raise ProjectionError('Unexpected static ABI result length')
        return result

    def _position(self, bucket: int, block: dict[str, Any]) -> list[str]:
        raw = self._call(self.contracts['vault'].address, 'group(uint256)', bucket,
                         block=block, words=position_word_count(self.accounting_version))
        try:
            decode_position(raw, self.accounting_version)
        except ValueError as exc:
            raise ProjectionError('Invalid versioned Position response') from exc
        return raw

    def _uint(self, role: str, signature: str, *args: Any, block: dict[str, Any]) -> int:
        return int(self._call(self.contracts[role].address, signature, *args, block=block)[0], 16)

    def _addr(self, role: str, signature: str, *args: Any, block: dict[str, Any], native: bool = False) -> str:
        return _address_word(self._call(self.contracts[role].address, signature, *args, block=block)[0], native=native)

    def _code(self, addr: str, expected: str, block: dict[str, Any]) -> None:
        result = self.rpc.call('eth_getCode', [addr, block])
        if not isinstance(result, str) or not re.fullmatch(r'0x(?:[0-9a-fA-F]{2})+', result):
            raise ProjectionError('Missing or malformed pinned runtime code')
        if getattr(self, 'wallet_read_batch', 0) == 1:
            from frontend_api.canonical_cache import runtime_digest
            actual = runtime_digest(self, block, addr, result)
        else:
            actual = '0x' + keccak256(bytes.fromhex(result[2:])).hex()
        if actual != expected:
            raise ProjectionError('Runtime code differs from deployment pin')

    def _verify_deployment(self, block: dict[str, Any], *, allow_locked: bool = False) -> dict[str, Any]:
        from frontend_api.canonical_cache import grouped, prime
        proofs = grouped(self) and self.wallet_proof_batch == 1
        if proofs:
            prime(self, block, 'eth_getCode', [item.address for item in self.contracts.values()])
        for item in self.contracts.values():
            self._code(item.address, item.code_hash, block)
        if proofs:
            prime(self, block, 'eth_call', [], proof_stage='identity')
        access = self.contracts['access'].address
        if self.accounting_version in (2,3,4,5,6,7):
            if self._uint('vault', 'ACCOUNTING_VERSION()', block=block) != self.accounting_version:
                raise ProjectionError('Native accounting profile differs from the deployed Vault version')
            launch = self.royalty_reporting is not None and self.royalty_reporting.schema >= 4
            exact = self.royalty_reporting is not None and self.royalty_reporting.schema == 5
            if self.mint_integration_version == 3:
                verify_identity(self, block)
            domain = (FIXED_DOMAIN if self.mint_integration_version == 3 else
                      b'ZZZ_CANONICAL_SAME_CHAIN_EXACT_LP_SEADROP_V10' if self.mint_integration_version == 2 else
                      b'ZZZ_CANONICAL_SAME_CHAIN_EXACT_LP_V9' if self.accounting_version==7 else
                      b'ZZZ_CANONICAL_SAME_CHAIN_EXACT_ROYALTIES_V8' if self.accounting_version==6 and exact else
                      b'ZZZ_CANONICAL_SAME_CHAIN_ROYALTY_OPENING_V7' if self.accounting_version in (6,7) and launch else
                      b'ZZZ_CANONICAL_SAME_CHAIN_ADAPTABLE_POLICY_V6' if self.accounting_version in (6,7) else
                      b'ZZZ_CANONICAL_SAME_CHAIN_HOLDER_EXIT_V5' if self.accounting_version in (4,5) else
                      b'ZZZ_CANONICAL_SAME_CHAIN_NATIVE_LP_ONLY_V4' if self.accounting_version == 3 else
                      b'ZZZ_CANONICAL_SAME_CHAIN_NATIVE_LP_ONLY_V3' if self.fee_intake_version == 1
                      else b'ZZZ_CANONICAL_SAME_CHAIN_NATIVE_V2')
            native_schema = '0x' + keccak256(domain).hex()
            actual = '0x' + self._call(self.contracts['handoff'].address, 'SCHEMA()', block=block)[0]
            if actual != native_schema:
                raise ProjectionError('Native canonical schema differs from the reviewed profile')
            if self.accounting_version==7 and self._uint('rewards','LP_ALLOCATION_VERSION()',block=block)!=1:
                raise ProjectionError('Exact LP allocation capability differs from accounting7')
        if self.accounting_version in (3,4,5,6,7):
            if self._uint('access','GOVERNANCE_VERSION()',block=block) != 2:
                raise ProjectionError('Local profile requires direct governance V2')
            governor = self._addr('access','governance()',block=block)
            if governor == access:
                raise ProjectionError('Governance cannot be the controller itself')
        sealed = _bool(self._call(access, 'isSealed()', block=block)[0])
        if not sealed:
            raise ProjectionError('Deployment is not sealed')
        if proofs:
            prime(self, block, 'eth_call', [], proof_stage='sealed')
        for role, label in (('nft', 'ZZZNFT'), ('vault', 'ZZZVault'), ('rewards', 'ZZZRewards')):
            if self._addr(role, 'access()', block=block) != access:
                raise ProjectionError('Inconsistent module access controller')
            module_id = '0x' + keccak256(label.encode()).hex()
            if self._addr('access', 'module(bytes32)', module_id, block=block) != self.contracts[role].address:
                raise ProjectionError('Module is not the sealed canonical binding')
        if self._uint('vault', 'canonicalChainId()', block=block) != self.chain:
            raise ProjectionError('Configured chain is not the NFT canonical home')
        bindings = (('nft', 'royaltyRewards()', 'royalties'), ('royalties', 'nft()', 'nft'),
                    ('nft', 'claimRouter()', 'claim_router'), ('claim_router', 'nft()', 'nft'),
                    ('claim_router', 'royalties()', 'royalties'), ('claim_router', 'access()', 'access'))
        for role, method, expected in bindings:
            if self._addr(role, method, block=block) != self.contracts[expected].address:
                raise ProjectionError('Immutable NFT/helper binding differs from deployment pins')
        if self.accounting_version==7:
            for role,method,expected in (('rewards','canonicalModule()','rewards_canonical'),
                    ('rewards_canonical','access()','access'),('rewards_canonical','rewards()','rewards')):
                if self._addr(role,method,block=block)!=self.contracts[expected].address:
                    raise ProjectionError('Accounting7 canonical child binding differs')
            if self._addr('handoff','moduleAt(uint8)',3,block=block)!=self.contracts['rewards_canonical'].address:
                raise ProjectionError('Accounting7 handoff LP slot must use its fixed canonical child')
        if self.mint_integration_version in (2, 3):
            # Authenticate immutable mint identities only. Sale phases, prices,
            # fee recipients and mint availability cannot block existing LP or
            # original-currency claims after the sale has ended.
            for role, method, expected in (
                    ('nft', 'seaDropMint()', 'seadrop_mint'),
                    ('seadrop_mint', 'access()', 'access'),
                    ('seadrop_mint', 'nft()', 'nft'),
                    ('seadrop_mint', 'seaDrop()', 'seadrop')):
                if self._addr(role, method, block=block) != self.contracts[expected].address:
                    raise ProjectionError('SeaDrop mint integration binding differs from deployment pins')
            if self._uint('seadrop_mint', 'MINT_INTEGRATION_VERSION()', block=block) != 1:
                raise ProjectionError('Unsupported SeaDrop mint helper capability')
            if ('0x' + self._call(self.contracts['seadrop_mint'].address,
                    'seaDropCodeHash()', block=block)[0] != self.contracts['seadrop'].code_hash):
                raise ProjectionError('SeaDrop helper runtime pin differs from the reviewed implementation')
        if self.accounting_version in (4,5,6,7):
            module_id = '0x' + keccak256(b'ZZZMigration').hex()
            if (self._addr('access', 'module(bytes32)', module_id, block=block) != self.contracts['principal_exit'].address or
                    self._addr('principal_exit', 'access()', block=block) != access or
                    self._uint('principal_exit', 'CUSTODY_VERSION()', block=block) != self.custody_version):
                raise ProjectionError('Holder-exit module differs from the reviewed deployment')
        if self.accounting_version in (5,6,7):
            from frontend_api.portfolio_v5 import verify_profile as verify_v5
            from frontend_api.portfolio_v6 import verify_profile as verify_v6
            from frontend_api.portfolio_v7 import verify_profile as verify_v7
            (verify_v7 if self.accounting_version==7 else verify_v6 if self.accounting_version==6 else verify_v5)(self,block)
        lifecycle = read_lifecycle(self, block)
        if not allow_locked and lifecycle['state'] != 'operating':
            raise ProjectionError('Canonical deployment is locked; use the protocol status endpoint')
        return lifecycle

    @bounded_request
    def mint_readiness(self) -> dict[str, Any]:
        from frontend_api.mint_readiness import inspect
        return inspect(self)

    @bounded_request
    def protocol(self) -> dict[str, Any]:
        if self._rpc_groups and self.wallet_binding_batch:
            from frontend_api.canonical_cache import scope
            with scope(self):
                return self._protocol()
        return self._protocol()

    def _protocol(self):
        """Lifecycle remains readable without touching frozen reward ledgers."""
        header, head, block = self._snapshot()
        lifecycle = self._verify_deployment(block, allow_locked=True)
        from frontend_api.wallet_rpc_batch import prime_stage
        prime_stage(self, block, 'protocol')
        mint_paused = _bool(self._call(self.contracts['nft'].address, 'mintPaused()', block=block)[0])
        minting = {'paused':mint_paused,
                   'available_by_controls':not mint_paused and lifecycle['new_economic_work_available_by_lifecycle']}
        from frontend_api.mint_readiness import sale_window
        window = sale_window(self,header,block)
        if window is not None:
            minted = self._uint('nft','mintedCount()',block=block)
            if minted > 1000:
                raise ProjectionError('Invalid mint sale supply')
            minting.update(sale_window=window, available_by_sale_window=window['available'],
                           remaining_mint_supply=1000-minted, available_by_supply=minted < 1000,
                           available=minting['available_by_controls'] and window['available'] and minted < 1000)
        if self.mint_integration_version in (2, 3):
            minting.update(channel='opensea', direct_transaction_preparation_supported=False,
                available=None, stage_eligibility='unverified',
                scope='Controls, supply and the collection sale window are coarse observations only. '
                      'SeaDrop phase, proof, payer and wallet eligibility are not verified here.')
        self._finish(header)
        result = {'schema': 2, 'chain_id': self.chain, 'lifecycle': lifecycle,
                'minting': minting,
                'contracts': {role: item.address for role, item in self.contracts.items()},
                'provenance': {'block_number': header['number'], 'block_hash': header['hash'],
                               'block_timestamp': header['timestamp'], 'observed_head': head,
                               'confirmations': self.confirmations, 'protocol_finalized': False,
                               'finality': 'confirmation_depth_only', 'eip1898_require_canonical': True,
                               'deployment_block': self.start, 'deployment_block_hash': self.start_hash,
                               'configuration_sha256': self.identity, 'accounting_version': self.accounting_version, **artwork_provenance(self)}}
        if self.accounting_version == 7 and self.earnings_history is not None:
            result['wallet_view_profile'] = 2 if self.wallet_read_batch == 1 else 1
            if self.history is not None:
                result['fixed_block_nft_view_profile'] = 1
            from frontend_api.portfolio import complete_engine
            if complete_engine(self) is not None:
                result['complete_wallet_summary_profile']=1
                if self._paired_cards():
                    result['fixed_block_card_profile'] = 1
        return result

    def _admitted(self, block: dict[str, Any], *, asset_health=None,
                  historical_descriptors=False) -> tuple[list[str], list[str]]:
        if type(historical_descriptors) is not bool:
            raise ProjectionError('Invalid historical descriptor selection')
        from frontend_api.canonical_cache import grouped, prime
        group = grouped(self)
        if group and self.wallet_binding_batch:
            prime(self, block, 'eth_call', [], proof_stage='admission')
        admitted = []
        for role, maximum in (('rewards', 2 if self.accounting_version==7 else 33), ('royalties', 65 if self.royalty_reporting is not None and self.royalty_reporting.schema >= 4 else 17)):
            count = self._uint(role, 'assetCount()', block=block)
            if count > maximum:
                raise ProjectionError('Contract asset count exceeds reviewed bound')
            if group and self.wallet_royalty_batch and role == 'royalties' and count > 1:
                from frontend_api.royalty_batch import prime_ledger
                prime_ledger(self, block, count)
            elif group:
                prime(self, block, 'eth_call', [
                    {'to': self.contracts[role].address, 'data': calldata('assets(uint256)', n)}
                    for n in range(count)])
            addresses = [self._addr(role, 'assets(uint256)', n, block=block, native=True)
                         for n in range(count)]
            if len(set(addresses)) != count or role == 'royalties' and (not addresses or addresses[0] != ZERO):
                raise ProjectionError('Malformed admitted asset inventory')
            if role == 'rewards' and self.accounting_version in (3,4,5,6,7) and (not addresses or addresses[0] != ZERO):
                raise ProjectionError('Current LP ledger must begin with native ETH')
            if role=='rewards' and self.accounting_version==7 and (
                    count!=2 or addresses[1]!=self._addr('principal_exit','currentZZZ()',block=block)):
                raise ProjectionError('Accounting7 LP assets must be native ETH and the fixed ZZZ')
            if role == 'rewards' and (len(set(addresses)-{ZERO}) > 32 or (ZERO in addresses and addresses[0] != ZERO)):
                raise ProjectionError('Malformed LP native settlement inventory')
            admitted.append(addresses)
        observed = set().union(*map(set, admitted))
        if not (observed <= set(self.assets) if historical_descriptors else observed == set(self.assets)):
            raise ProjectionError('Admitted assets differ from the reviewed descriptor allowlist')
        if group:
            live = [a for a in self.assets if a in observed and a != ZERO]
            prime(self, block, 'eth_getCode', live, token_health=True)
            # Never invoke decimals() on a token whose own code was not
            # verified first. Remember failed code only for this invocation.
            approved = []
            unavailable = set()
            for target in live:
                try:
                    self._code(target, self.assets[target].code_hash, block)
                except WorkLimit:
                    raise
                except RpcError:
                    if asset_health is None:
                        raise
                    unavailable.add(target)
                else:
                    approved.append({'to': target, 'data': calldata('decimals()')})
            prime(self, block, 'eth_call', approved, token_health=True)
        for item in self.assets.values():
            # Offline historical checkpoint cursors can precede later royalty
            # admission. Only already admitted tokens have historical metadata;
            # ordinary reads and transaction preparation retain exact equality.
            if historical_descriptors and item.address not in observed:
                continue
            if item.address == ZERO:
                if asset_health is not None:
                    asset_health[item.address] = True
                continue
            if group and item.address in unavailable:
                asset_health[item.address] = False
                continue
            try:
                if not group:
                    self._code(item.address, item.code_hash, block)
                decimals = int(self._call(item.address, 'decimals()', block=block)[0], 16)
                if decimals != item.decimals:
                    raise ProjectionError('Asset decimals differ from the reviewed descriptor')
            except WorkLimit:
                raise
            except RpcError:
                if asset_health is None:
                    raise
                asset_health[item.address] = False
            else:
                if asset_health is not None:
                    asset_health[item.address] = True
        return admitted[0], admitted[1]

    def _balance(self, role: str, nft_id: int, asset: str, block: dict[str, Any]) -> dict[str, Any]:
        item = self.assets[asset]
        return {'asset': item.address, 'symbol': item.symbol, 'decimals': item.decimals,
                'raw': str(self._uint(role, 'claimable(uint256,address)', nft_id, asset, block=block))}

    def _snapshot(self):
        if self.rpc.call('eth_chainId', []) != self.chain:
            raise ProjectionError('Configured RPC chain differs from deployment')
        head = _quantity(self.rpc.call('eth_blockNumber', []))
        safe = head - self.confirmations + 1
        if safe < self.start:
            raise ProjectionError('Insufficient confirmation depth after deployment')
        pair = self._anchor_pair(safe, closing=False)
        deployment = pair[0] if pair else self._header(hex(self.start))
        if deployment['hash'] != self.start_hash:
            raise ProjectionError('Deployment anchor is no longer canonical')
        header = pair[1] if pair else self._header(hex(safe))
        if header['number'] != safe:
            raise ProjectionError('Confirmed header has the wrong block number')
        self._fresh(header)
        expire_at(header['timestamp'] + self.max_age, self.clock)
        block = {'blockHash': header['hash'], 'requireCanonical': True}
        return header, head, block

    def _snapshot_at(self, block_number, block_hash):
        """Retain a caller's exact confirmed anchor while the head advances."""
        if (type(block_number) is not int or not 1 <= block_number < 1 << 63 or
                not isinstance(block_hash, str) or block_hash != _hash(block_hash)):
            raise ValueError('Invalid fixed NFT snapshot')
        safe, head, _ = self._snapshot()
        if not self.start <= block_number <= safe['number']:
            raise ProjectionError('Fixed NFT block is not confirmed')
        header = selected_header(self, safe, block_number)
        if header['hash'] != block_hash:
            raise ProjectionError('Fixed NFT anchor is no longer canonical')
        return header, head, {'blockHash': block_hash, 'requireCanonical': True}

    def _require_fixed_nft_view(self):
        if self.accounting_version != 7 or self.history is None or self.earnings_history is None:
            raise HistoryError('Fixed NFT views require exact LP and configured earnings history')

    def _fresh(self, header):
        now = self.clock()
        if header['timestamp'] > now + 30 or now - header['timestamp'] > self.max_age:
            raise ProjectionError('Confirmed header timestamp is stale or in the future')

    def _finish(self, header):
        # Long asset/history reads must not release an expired snapshot. A
        # provider failover can also retain this block while dropping enough
        # descendants that the configured confirmation depth is no longer met.
        head = _quantity(self.rpc.call('eth_blockNumber', []))
        if head < header['number'] + self.confirmations - 1:
            raise ProjectionError('Confirmed projection lost its required confirmation depth')
        pair = self._anchor_pair(header['number'], closing=True)
        current = pair[1] if pair else self._header(hex(header['number']))
        if current != header or (pair[0] if pair else self._header(hex(self.start)))['hash'] != self.start_hash:
            raise ProjectionError('Canonical chain changed during the projection')
        if self.rpc.call('eth_chainId', []) != self.chain:
            raise ProjectionError('RPC chain changed during the projection')
        # Check after the final network response, not before a potentially slow
        # retry or history replay. No partial result is returned on expiry.
        self._fresh(header)

    def _history_snapshot(self, header, block, lp_assets, royalty_assets, *, consumer=None, extra_emitters=(), seed=None):
        if self.history is None:
            return None
        # The reviewed coverage start is the NFT's actual creation block, not
        # an arbitrary later seal/checkpoint that could omit earlier ownership.
        previous = self._header(hex(self.history.start - 1))
        if previous['hash'] != self.history.parent:
            raise HistoryError('History creation-parent anchor is no longer canonical')
        nft = self.contracts['nft']
        before = self.rpc.call('eth_getCode', [nft.address, {'blockHash': previous['hash'], 'requireCanonical': True}])
        if before != '0x':
            raise HistoryError('History starts after the NFT already existed')
        created = self._header(hex(self.history.start))
        self._code(nft.address, nft.code_hash, {'blockHash': created['hash'], 'requireCanonical': True})
        count = self._uint('nft', 'mintedCount()', block=block)
        history = self.history.read(block_number=header['number'], block_hash=header['hash'],
                                    block_timestamp=header['timestamp'], minted_count=count,
                                    lp_assets=set(lp_assets), royalty_assets=set(royalty_assets),
                                    consumer=consumer, extra_emitters=extra_emitters, seed=seed)
        if history.provenance['start_block_hash'] != created['hash']:
            raise HistoryError('Indexed creation block differs from its canonical RPC anchor')
        return history

    def _claimed(self, history, nft_id):
        if history is None:
            return {'available': False, 'assets': None, 'reason': UNAVAILABLE['previously_claimed']}
        assets = history.claimed(nft_id, set(self.assets))
        for item in assets:
            descriptor = self.assets[item['asset']]
            item.update(symbol=descriptor.symbol, decimals=descriptor.decimals)
        return {'available': True, 'assets': assets, 'scope': 'All-time NFT claims, including LP and royalties paid to every past/current owner.',
                'provenance': dict(history.provenance)}

    @bounded_request
    def earnings(self, identifier=None):
        if self.earnings_history is None:
            raise HistoryError('Reviewed earnings-history profile is not configured')
        return self.earnings_history.read(None if identifier is None else token_id(identifier))

    @bounded_request
    def earnings_at(self, identifier, block_number, block_hash):
        self._require_fixed_nft_view()
        return self.earnings_history.read_at(token_id(identifier), block_number, block_hash)

    @bounded_request
    def nft(self, identifier: Any) -> dict[str, Any]:
        if getattr(self, 'wallet_read_batch', 0) == 1:
            from frontend_api.canonical_cache import scope
            with scope(self):
                return self._nft(identifier)
        return self._nft(identifier)

    @bounded_request
    def card_at(self, identifier, block_number, block_hash):
        """One canonical scope and budget. Keep both closing checks and all history proofs."""
        self._require_fixed_nft_view()
        if not self._paired_cards():
            raise ProjectionError('Combined card profile is unavailable')
        from frontend_api.canonical_cache import scope
        nft_id = token_id(identifier)
        with scope(self):
            snapshot = self._snapshot_at(block_number, block_hash)
            item = self._nft(nft_id, snapshot=snapshot)
            earned = self.earnings_history._read(nft_id, snapshot=snapshot)
            if (item['token_id'] != earned['token_id'] or item['owner'] != earned['owner'] or
                    item['lifecycle'] != earned['lifecycle'] or
                    any(item['provenance'][k] != earned['provenance'][k] for k in (
                        'block_number', 'block_hash', 'block_timestamp', 'configuration_sha256'))):
                raise ProjectionError('Combined card identity differs')
            return dict(item, card_earnings=earned)

    def _paired_cards(self):
        return (self.mint_integration_version == 3 and self.wallet_transport_batch == 1
                and self.lineage is None and self.earnings_history is not None
                and self.history is not None)

    @bounded_request
    def nft_at(self, identifier, block_number, block_hash):
        self._require_fixed_nft_view()
        identifier = token_id(identifier)
        if getattr(self, 'wallet_read_batch', 0) == 1:
            from frontend_api.canonical_cache import scope
            with scope(self):
                return self._nft(identifier, snapshot=self._snapshot_at(block_number, block_hash))
        return self._nft(identifier, snapshot=self._snapshot_at(block_number, block_hash))

    def _nft(self, identifier: Any, *, snapshot=None) -> dict[str, Any]:
        nft_id = token_id(identifier)
        header, head, block = self._snapshot() if snapshot is None else snapshot
        safe = header['number']
        lifecycle = self._verify_deployment(block)
        health = {} if self.royalty_reporting is not None else None
        lp_assets, royalty_assets = self._admitted(block, asset_health=health)
        ordinal = self._uint('nft', 'mintOrdinalOf(uint256)', nft_id, block=block)
        if ordinal == 0:
            raise UnknownNFT('NFT has no canonical mint ordinal')
        if ordinal > 1000 or self._uint('nft', 'tokenAtOrdinal(uint256)', ordinal, block=block) != nft_id:
            raise ProjectionError('Inconsistent canonical mint identity')
        owner = self._addr('nft', 'ownerOf(uint256)', nft_id, block=block)
        if self.mint_integration_version == 3:
            verify_id(lifecycle, nft_id, ordinal, self._uint('nft', 'mintedCount()', block=block))
        from frontend_api.wallet_rpc_batch import prime_stage
        prime_stage(self, block, 'card', nft_id)
        ready, traits, rarity = _traits(self, nft_id, ordinal, block)
        status = self._uint('vault', 'nftStatus(uint256)', nft_id, block=block)
        status_limit = 6 if self.accounting_version in (4,5,6,7) else 5 if self.accounting_version == 3 else len(STATUS)
        if status == 0 or status >= status_limit:
            raise ProjectionError('Missing or unsupported canonical vault state')
        bucket = self._uint('vault', 'nftBucket(uint256)', nft_id, block=block)
        shares = self._uint('vault', 'sharesOf(uint256)', nft_id, block=block)
        weight = self._uint('royalties', 'weightOf(uint256)', nft_id, block=block)
        if weight > 3 or (weight > 0) != (shares > 0) or (shares > 0) != (bucket > 0):
            raise ProjectionError('Inconsistent activation/royalty/share state')
        if weight > 0 and (not ready or weight != rarity + 1) or (status == self.dormant_status) != (shares == 0):
            raise ProjectionError('Activation differs from the canonical revealed NFT state')
        from frontend_api.custody import read as read_custody
        custody = read_custody(self, status, bucket, shares, block)
        exited = self.accounting_version in (4,5,6,7) and status == 5
        if custody is not None:
            if self.accounting_version in (5,6,7) and status == 1:
                from frontend_api.portfolio_v5 import read_bucket as read_v5
                from frontend_api.portfolio_v6 import read_bucket as read_v6
                from frontend_api.portfolio_v7 import read_bucket as read_v7
                read_bucket = read_v7 if self.accounting_version==7 else read_v6 if self.accounting_version==6 else read_v5
                prime_stage(self, block, 'physical', (bucket, custody))
                custody['portfolio'] = read_bucket(self,bucket,block)
        contribution = self._uint('vault', 'contributionUSD(uint256)', nft_id, block=block)
        value = self._call(self.contracts['nft'].address, 'currentLPValue(uint256)', nft_id, block=block, words=2)
        available = _bool(value[0])
        raw_usd = int(value[1], 16)
        if status not in (1, self.dormant_status) and not exited and available:
            raise ProjectionError('Unavailable custody cannot report an active LP valuation')
        if status == self.dormant_status and (not available or raw_usd != 0 or contribution != 0):
            raise ProjectionError('Dormant NFT must have verified zero LP and contributions')
        if exited and (not available or raw_usd != 0 or not lifecycle['lp_exit_started']):
            raise ProjectionError('Exited NFT must have verified zero remaining LP')
        if not available and raw_usd != 0:
            raise ProjectionError('Unavailable valuation contains a fabricated amount')
        lp_value = {'available': available, 'raw': str(raw_usd) if available else None, 'decimals': 18,
                    'unit': 'USD', 'source': 'NFT.currentLPValue',
                    'reason': None if available else 'Principal is parked in the Vault; current LP valuation is unavailable.'
                    if status == self.parked_status else 'External custody or unavailable valuation dependency.'}
        # Derive precisely the same four-state display from the single current
        # value read. Activation eligibility persists independently of its mark.
        stage = 4 if exited else 0 if weight == 0 else 3 if available and raw_usd >= 10000 * 10**18 else 2 if available and raw_usd >= 1000 * 10**18 else 1
        if self.accounting_version in (6,7):
            metadata_policy = _metadata_policy(self, block)
            stage=4 if exited else 0 if weight==0 else 3 if available and raw_usd>=metadata_policy['singularity_usd_18'] else 2 if available and raw_usd>=metadata_policy['enhanced_usd_18'] else 1
        settlement = None
        if self.royalty_reporting is not None:
            prime_stage(self, block, 'reporting', nft_id)
            settlement = self.royalty_reporting.read(nft_id, weight, royalty_assets, health, block, timestamp=header['timestamp'])
            lp_balances = [self.royalty_reporting.balance('rewards', nft_id, a, health, block) for a in lp_assets]
            royalty_balances = settlement.pop('balances')
        else:
            lp_balances = [self._balance('rewards', nft_id, a, block) for a in lp_assets]
            royalty_balances = [self._balance('royalties', nft_id, a, block) for a in royalty_assets]
        # Never-activated NFTs cannot own either reward stream. Unknown
        # currency balances remain unavailable rather than being invented as 0.
        if weight == 0 and any(item.get('available', True) and int(item['raw']) != 0
                               for balances in (lp_balances, royalty_balances) for item in balances):
            raise ProjectionError('Inactive NFT has reward entitlement')
        result = {
            'schema': 2, 'chain_id': self.chain, 'token_id': str(nft_id), 'mint_ordinal': ordinal,
            'lifecycle': lifecycle,
            'owner': owner, 'traits_ready': ready, 'traits': traits,
            'position': {'status': status_name(self.accounting_version,status), 'bucket_id': str(bucket), 'shares_raw': str(shares),
                         'local_custody': custody,
                         'cumulative_gross_contribution_usd_18': str(contribution),
                         'activated': weight != 0, 'royalty_weight': weight, 'current_lp_value': lp_value,
                         'evolution': EVOLUTION[stage], 'evolution_value_available': available,
                         'principal_redeemable': False},
            'claimable': {'lp': lp_balances,
                          'default_settlement': 'native_eth' if ZERO in lp_assets else 'source_assets',
                          'royalties': royalty_balances,
                          'lp_scope': 'Already allocated funded LP rewards; unharvested venue fees are not simulated.',
                          'royalty_scope': ('Contract view includes pending admitted receipts at this currency\'s eligible membership weights. Royalties are claimed in each original currency.' if self.royalty_reporting is not None and self.royalty_reporting.schema >= 3 else 'Contract view includes pending admitted receipts at this currency\'s eligible membership weights. ETH also includes historical unclaimed conversion credits.')},
            'royalty_reporting': settlement or {'available': False,
                'reason': 'Current royalty-ledger reporting profile is not configured; no per-currency eligibility or conversion status is inferred.'},
            'unavailable_metrics': dict(UNAVAILABLE),
            'contracts': {role: item.address for role, item in self.contracts.items()},
            'provenance': {'block_number': safe, 'block_hash': header['hash'], 'block_timestamp': header['timestamp'],
                           'observed_head': head, 'confirmations': self.confirmations,
                           'finality': 'confirmation_depth_only', 'protocol_finalized': False,
                           'eip1898_require_canonical': True, 'deployment_block': self.start,
                           'deployment_block_hash': self.start_hash, 'configuration_sha256': self.identity, 'accounting_version': self.accounting_version, **artwork_provenance(self)},
        }
        if self.accounting_version in (4,5,6,7):
            from frontend_api.principal_return import read
            result['principal_return'] = read(self, nft_id, status, shares, owner, lifecycle, block,
                                              bucket=bucket, custody=custody, ordinal=ordinal)
            result['position']['principal_redeemable'] = result['principal_return']['holder_claim_available_by_lifecycle']
        history = self._history_snapshot(header, block, lp_assets, royalty_assets)
        if history is not None:
            if history.owners.get(nft_id) != owner:
                raise HistoryError('Indexed NFT owner differs from canonical ownerOf')
            if lifecycle['predecessor_controller'] is None:
                result['unavailable_metrics'].pop('previously_claimed')
            result['unavailable_metrics'].pop('wallet_inventory')
            result['wallet_inventory_endpoint'] = f'/v1/wallets/{owner}/nfts'
        if self.lineage is not None:
            result.update(self.lineage.financial(self, header, block, lifecycle, history, nft_id, ordinal))
            result['unavailable_metrics'].pop('previously_claimed', None)
        elif lifecycle['predecessor_controller'] is not None:
            reason = 'Complete verified predecessor claim history is not configured; lifetime totals are unavailable.'
            result['previously_claimed'] = {'available': False, 'assets': None, 'reason': reason}
            result['royalty_conversions'] = {'available': False, 'assets': None, 'total_eth_credited_raw': None, 'reason': reason}
            result['lp_conversions'] = {'available': False, 'assets': None, 'total_eth_credited_raw': None, 'reason': reason}
            result['unavailable_metrics']['previously_claimed'] = reason
        else:
            result['previously_claimed'] = self._claimed(history, nft_id)
            from frontend_api.history import conversion_report
            result['royalty_conversions'] = conversion_report(history.conversions if history else None,
                nft_id, self.assets, dict(history.provenance) if history else None)
            result['lp_conversions'] = conversion_report(history.lp_conversions if history else None,
                nft_id, self.assets, dict(history.provenance) if history else None)
        # No partial response is released if ancestry/chain changes during the
        # serial reads, including provider failover to a competing fork.
        self._finish(header)
        return result

    @bounded_request
    def collection(self, block_number, offset=0):
        from frontend_api.collection import read
        return read(self, block_number, offset)

    @bounded_request
    def wallet_summary(self, wallet_address, block_number, offset=0):
        from frontend_api.portfolio import read
        return read(self, wallet_address, block_number, offset)

    @bounded_request
    def wallet_summary_all(self,wallet_address,block_number):
        from frontend_api.portfolio import read_all
        return read_all(self,wallet_address,block_number)

    @bounded_request
    def wallet_earnings(self, wallet_address, block_number, offset=0):
        from frontend_api.wallet_earnings import read
        if self.earnings_history is None:
            raise HistoryError('Reviewed earnings-history profile is not configured')
        return read(self.earnings_history, wallet_address, block_number, offset)

    @bounded_request
    def wallet_view(self, wallet_address, block_number, offset=0, asset_offset=0):
        from frontend_api.wallet_view import read
        return read(self, wallet_address, block_number, offset, asset_offset)

    @bounded_request
    def wallet_aggregate(self, wallet_address, block_number, asset_offset=0):
        from frontend_api.wallet_aggregate import read
        return read(self, wallet_address, block_number, asset_offset)

    @bounded_request
    def wallet_page(self, wallet_address: Any, block_number: int, offset: int = 0) -> dict[str, Any]:
        """Verify one ownership page; a final page is not a complete inventory proof.

        Consumers must collect every contiguous page at one block/configuration/
        inventory identity before treating a multi-page wallet as verified.
        The legacy complete endpoint retains its original all-owner checks.
        """
        wallet = address(wallet_address)
        chunk_size = 16
        if (type(block_number) is not int or type(offset) is not int or
                not 0 <= offset < 1000 or offset % chunk_size):
            raise ValueError('Invalid wallet inventory cursor')
        if self.history is None:
            raise HistoryError('Confirmed wallet inventory requires configured history')
        safe, head, _ = self._snapshot()
        if not self.start <= block_number <= safe['number']:
            raise ProjectionError('Wallet inventory block is not confirmed')
        header = selected_header(self, safe, block_number)
        block = {'blockHash': header['hash'], 'requireCanonical': True}
        lifecycle = self._verify_deployment(block)
        lp_assets, royalty_assets = self._admitted(block, asset_health={})
        history = self._history_snapshot(header, block, lp_assets, royalty_assets)
        identifiers = sorted(nft_id for nft_id, owner in history.owners.items() if owner == wallet)
        count = self._uint('nft', 'balanceOf(address)', wallet, block=block)
        if count != len(identifiers) or count > 1000:
            raise HistoryError('Indexed wallet inventory differs from canonical ERC721 balance')
        if offset >= count and not (offset == count == 0):
            raise ValueError('Cursor is outside wallet inventory')
        selected = identifiers[offset:offset + chunk_size]
        _wallet_owners(self, wallet, selected, history, lifecycle, block)
        self._finish(header)
        return {'schema': 1, 'kind': 'fixed_block_wallet_inventory_page',
                'chain_id': self.chain, 'wallet': wallet, 'nft_contract': self.contracts['nft'].address,
                'available': True, 'lifecycle': lifecycle, 'count': count, 'offset': offset,
                'verified_count': len(selected), 'chunk_size': chunk_size,
                'token_ids': [str(nft_id) for nft_id in selected],
                'next_offset': offset + len(selected) if offset + len(selected) < count else None,
                'inventory_sha256': hashlib.sha256(','.join(map(str, identifiers)).encode('ascii')).hexdigest(),
                'complete': offset == 0 and len(selected) == count,
                'provenance': {'block_number': header['number'], 'block_hash': header['hash'],
                               'block_timestamp': header['timestamp'], 'observed_head': head,
                               'confirmations': self.confirmations, 'finality': 'confirmation_depth_only',
                               'protocol_finalized': False, 'eip1898_require_canonical': True,
                               'configuration_sha256': self.identity, 'accounting_version': self.accounting_version, **artwork_provenance(self)},
                'history': dict(history.provenance),
                'scope': 'Only returned token IDs have canonical ownership verification in this page. '
                         'For a multi-page wallet, collect every contiguous page from offset zero using '
                         'the same wallet, chain, NFT contract, block hash, configuration and inventory '
                         'digest; verify the total count before treating the inventory as complete.'}

    @bounded_request
    def wallet(self, wallet_address: Any) -> dict[str, Any]:
        wallet = address(wallet_address)
        if self.history is None:
            raise HistoryError('Confirmed wallet inventory requires configured history')
        header, head, block = self._snapshot()
        lifecycle = self._verify_deployment(block)
        # Ownership does not depend on an optional currency's runtime/decimals
        # being readable. Keep the admitted address inventory and core bindings
        # strict; this endpoint returns no currency balances or valuations.
        lp_assets, royalty_assets = self._admitted(block, asset_health={})
        history = self._history_snapshot(header, block, lp_assets, royalty_assets)
        identifiers = sorted(nft_id for nft_id, owner in history.owners.items() if owner == wallet)
        count = self._uint('nft', 'balanceOf(address)', wallet, block=block)
        if count != len(identifiers) or count > 1000:
            raise HistoryError('Indexed wallet inventory differs from canonical ERC721 balance')
        _wallet_owners(self, wallet, identifiers, history, lifecycle, block)
        self._finish(header)
        return {'schema': 2, 'chain_id': self.chain, 'wallet': wallet, 'available': True,
                'lifecycle': lifecycle,
                'count': len(identifiers), 'token_ids': [str(nft_id) for nft_id in identifiers],
                'nft_contract': self.contracts['nft'].address,
                'provenance': {'block_number': header['number'], 'block_hash': header['hash'],
                               'block_timestamp': header['timestamp'], 'observed_head': head,
                               'confirmations': self.confirmations, 'finality': 'confirmation_depth_only',
                               'protocol_finalized': False, 'eip1898_require_canonical': True,
                               'configuration_sha256': self.identity, 'accounting_version': self.accounting_version, **artwork_provenance(self)},
                'history': dict(history.provenance),
                'scope': 'Complete current wallet NFT inventory at this block; fetch each NFT endpoint for balances/history and compare snapshot provenance.'}
