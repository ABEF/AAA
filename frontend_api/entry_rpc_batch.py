"""One-shot fixed-block evidence for unsigned V12 contribution previews.

Only the operator's reviewed activation policy can select this path. These
plans schedule independent reads. The ordinary consumers still validate all
results, including duplicate reads, against their own ABI and expected pins.
"""
from collections import defaultdict, deque
from copy import copy
import re

from frontend_api import wallet_rpc_batch as wire
from zzz_ops.abi import address, calldata, keccak256
from zzz_ops.errors import RpcError
from zzz_ops.execution_price import ROLES
from zzz_ops.rpc import Rpc
from zzz_ops.work_budget import BudgetedRPC, checkpoint


def validate(p, cfg, config):
    flag = config['entry_rpc_batch']
    if (type(flag) is not int or flag != 1 or config.get('schema') != 2 or
            getattr(p, 'mint_integration_version', None) != 3 or p.accounting_version != 7 or
            cfg.execution_price_version != 1 or cfg.routing_version != 3 or
            getattr(p, 'wallet_rpc_batch', 0) or getattr(p, 'wallet_read_batch', 0)):
        raise ValueError('Entry grouping requires the dedicated V12 preparation profile')


# These are byte lengths derived from the exact V12 ABI. All other planned
# getters are single words. Unscheduled variable results stay scalar.
_WIDTHS = {calldata(name+'()') if '(' not in name else '0x'+keccak256(name.encode())[:4].hex(): 32 * words
           for words, names in (
               (2, ('currentLPValue(uint256)', 'ticks(uint256)', 'portfolioAmounts(uint256)', 'amounts(uint256)')),
               (3, ('target(bytes32)', 'condition(uint256)', 'priceBounds(address)')),
               (4, ('artworkAtOrdinal(uint256)', 'entryPolicy', 'observations(uint256)', 'getSlot0(bytes32)')),
               (5, ('latestRoundData',)), (6, ('policies(bytes32)', 'getPoolAndPositionInfo(uint256)')),
               (7, ('keeperRangePolicy(bytes32)',)), (8, ('group(uint256)',)),
               (14, ('policy(bytes32)', 'get(bytes32)', 'accounting(bytes32)')),
           ) for name in names}


_NATIVE = '0x' + '0'*40
_VALUE = '0x'+keccak256(b'value(address,uint256)')[:4].hex()
_ALLOWANCE = '0x'+keccak256(b'allowance(address,address)')[:4].hex()


def _currency(signature, asset, *args):
    # Match Projection._call's explicit native currency slot. Native zero
    # is never a contract target and never substitutes for the owner.
    if asset != _NATIVE:
        return calldata(signature, asset, *args)
    encoded = calldata(signature, '0x'+'1'*40, *args)
    return encoded[:10] + '0'*64 + encoded[74:]


def _getter(data):
    if not isinstance(data, str) or not re.fullmatch('0x[0-9a-f]{8}(?:[0-9a-f]{64}){0,2}', data):
        return False
    if data[:10] not in (_VALUE, _ALLOWANCE):
        return len(data) <= 74
    if len(data) != 138 or data[10:34] != '0'*24:
        return False
    if data[:10] == _ALLOWANCE:
        return data[74:98] == '0'*24 and int(data[10:74], 16) != 0 and int(data[98:], 16) != 0
    return 0 < int(data[74:], 16) < 2**128


class _Stage:
    """Bounded, single-use replies for one verification stage of one request."""
    def __init__(self, p, block, codes, calls, *, proof=None):
        self.original = p.rpc
        if (type(p.rpc) is not BudgetedRPC or type(p.rpc.inner) is not Rpc or
                p.rpc.inner.chain_id != p.chain or checkpoint() is None or
                type(block) is not dict or set(block) != {'blockHash', 'requireCanonical'} or
                block['requireCanonical'] is not True or type(block['blockHash']) is not str or
                not re.fullmatch('0x[0-9a-f]{64}', block['blockHash']) or
                len(codes) > 96 or len(calls) > 160):
            raise ValueError('Invalid entry RPC scope')
        self.block = block.copy()
        self.pending = defaultdict(deque)
        self.closed = False
        self.proof = None
        if proof is not None:
            from frontend_api.entry_binding_batch import Proof
            kind, pins = proof
            self.proof = Proof(kind, pins, calls)
            calls = [key for key in calls if key not in self.proof.members]
        for start in range(0, len(codes), wire.MAX_ROWS):
            keys = [(target, None) for target in codes[start:start+wire.MAX_ROWS]]
            rows = [('eth_getCode', [target, self.block]) for target, _ in keys]
            self._record(keys, wire.read(p.rpc.inner, rows))
        for start in range(0, len(calls), wire.MAX_ROWS):
            keys = calls[start:start+wire.MAX_ROWS]
            rows = []
            for target, data in keys:
                if target != address(target) or not _getter(data):
                    raise ValueError('Invalid fixed entry getter')
                rows.append(('eth_call', [{'to': target, 'data': data}, self.block]))
            lengths = [_WIDTHS.get(data[:10], 32) for _, data in keys]
            self._record(keys, wire._send(p.rpc.inner, rows, lengths=lengths))

    def _record(self, keys, values):
        for key, raw in zip(keys, values, strict=True):
            if raw is None:
                raise RpcError('Entry proof row unavailable')
            self.pending[key].append(raw)

    def call(self, method, params):
        if (self.closed or checkpoint() is None or type(params) is not list or len(params) != 2 or
                params[1] != self.block or params[1]['requireCanonical'] is not True):
            raise RpcError('Entry proof scope changed')
        item = params[0]
        if method == 'eth_getCode' and type(item) is str:
            key = (item, None)
        elif method == 'eth_call' and type(item) is dict and set(item) == {'to', 'data'}:
            key = (item['to'], item['data'])
        else:
            raise RpcError('Unexpected entry proof request')
        # Run the constructor only on the verifier's first matching read.
        # In particular no sealed binding is used before the seal check.
        if self.proof is not None and key in self.proof.members:
            proof = self.proof
            try:
                self._record(proof.keys, proof.read(self.original.inner, self.block))
            except Exception:
                self.closed = True
                raise
            self.proof = None
        queue = self.pending.get(key)
        if queue:
            return queue.popleft()
        # Unscheduled reads (e.g. data-dependent LP identifiers) run normally.
        # A refused scheduled read already failed in the constructor.
        return self.original.call(method, params)

    def finish(self):
        self.closed = True
        if checkpoint() is None or self.proof is not None or any(self.pending.values()):
            raise RpcError('Entry proof plan did not match the verifier')


def _group(p, block, codes, calls, *, proof=None):
    view = copy(p)
    view.rpc = _Stage(p, block, codes, calls, proof=proof)
    return view


def _getters(pins, table):
    return [(pins[role], calldata(name+'()'))
            for role, names in table.items() for name in names.split()]


def _modules(pins, labels):
    return [(pins['access'], calldata('module(bytes32)', '0x'+keccak256(label.encode()).hex()))
            for label in labels]


def verify_deployment(p, block, *, bindings=False):
    pins = {role: item.address for role, item in p.contracts.items()}
    calls = _getters(pins, wire._IDENTITY) + _getters(pins, wire._LINKS)
    # The independent portfolio verifier reads both versions again.
    calls += _getters(pins, {'vault': 'ACCOUNTING_VERSION', 'rewards': 'LP_ALLOCATION_VERSION'})
    calls.extend((pins['access'], data) for data in wire._MODULES)
    calls.append((pins['handoff'], calldata('moduleAt(uint8)', 3)))
    view = _group(p, block, list(pins.values()), calls, proof=('sealed', pins) if bindings else None)
    life = view._verify_deployment(block)
    view.rpc.finish()
    return life


def eligibility(p, cfg, block, req, ordinal):
    """Only after the canonical ordinal and current owner have been checked."""
    nft = p.contracts['nft'].address
    registry = cfg.contracts['pools'].address
    calls = [(nft, calldata('mintedCount()')),
             (nft, calldata('artworkAtOrdinal(uint256)', ordinal))]
    calls.extend((nft, calldata(name+'(uint256)', req['id']))
                 for name in ('traitsReady', 'rarityOf', 'paletteOf', 'patternOf', 'colorOf'))
    calls.extend([(p.contracts['royalties'].address, calldata('weightOf(uint256)', req['id'])),
                  (p.contracts['vault'].address, calldata('nftStatus(uint256)', req['id'])),
                  (registry, calldata('get(bytes32)', req['pool'])),
                  (registry, calldata('accounting(bytes32)', req['pool']))])
    if req['source'] == _NATIVE:
        calls.append((registry, calldata('isNativePool(bytes32)', req['pool'])))
    return _group(p, block, [registry], calls)


def contribution(p, cfg, block, req, pins):
    """Read current terms again. Do not copy the deployment proof's values."""
    pool, source = req['pool'], req['source']
    _, policy_id = cfg.sources[(pool, source)]
    assets = pins['activation_assets']
    calls = _getters(pins, {
        'budget': 'MAX_LOSS_BPS contributionLossBps',
        'protocol_policy': 'PROTOCOL_POLICY_VERSION access entryPolicy entryFingerprint',
        'access': 'protocolPolicy',
    })
    calls.extend([(assets, _currency('activePolicy(address)', source)),
                  (assets, calldata('policies(bytes32)', policy_id)),
                  (assets, _currency('value(address,uint256)', source, req['amount'])),
                  (pins['vault'], calldata('contributionUSD(uint256)', req['id'])),
                  (pins['vault'], calldata('poolBucket(bytes32)', pool))])
    if req['increase']:
        calls.append((pins['vault'], calldata('nftBucket(uint256)', req['id'])))
    return _group(p, block, [], calls)


def opening(p, pins, block, pool):
    """The proposed initial range has no manager token or custody proof yet."""
    calls = _getters(pins, {'strategy': 'RANGE_POLICY_VERSION', 'portfolio_policy': 'thresholdBps'})
    calls.extend((pins[role], calldata(name+'(bytes32)', pool)) for role, name in (
        ('state_view', 'getSlot0'), ('strategy', 'validatePrice'), ('strategy', 'rangeOrientation'),
        ('strategy', 'keeperRangeTarget'), ('strategy', 'keeperRangePolicy'),
        ('portfolio_policy', 'controlFingerprint'), ('strategy', 'target')))
    return _group(p, block, [], calls)


def funding(p, pins, block, req):
    """After custody verification, before any approval or direct simulation."""
    return _group(p, block, [], [
        (p.contracts['nft'].address, calldata('currentLPValue(uint256)', req['id'])),
        (req['source'], calldata('balanceOf(address)', req['owner'])),
        (req['source'], calldata('allowance(address,address)', req['owner'], pins['entry'])),
    ])


# Both the configuration and the physical LP proof check these bindings.
_CONFIRMATION = {
    'strategy': ('REBALANCE_CONFIRMATION_VERSION rebalanceConfirmation portfolioPolicy '
                 'access MAINTENANCE_POLICY_VERSION'),
    'budget': 'REBALANCE_CONFIRMATION_VERSION access IDLE_COMPOUNDING_VERSION vault',
    'rebalance_confirmation': ('REBALANCE_CONFIRMATION_VERSION strategy access duration maxObservationGap '
                               'policyRevision reviewHash requireReferenceExit referenceReviewHash MAX_DURATION'),
    'portfolio_policy': 'strategy access PORTFOLIO_VERSION thresholdBps revision',
    'vault': 'migrationBudget ACCOUNTING_VERSION',
}


def _confirmation(pins):
    return _getters(pins, _CONFIRMATION) + _modules(pins, ('ZZZVault', 'ZZZStrategy'))


_ENTRY = {
    'pools': 'activationEntry activationAssets configurationRevision',
    'entry': 'registry activationAssets ENTRY_ROUTING_VERSION REVIEW_POLICY_VERSION',
    'activation_assets': 'registry SOURCE_POLICY_VERSION zzz',
    'vault': 'migrationBudget',
    'budget': 'vault IDLE_COMPOUNDING_VERSION',
    'strategy': ('MAINTENANCE_POLICY_VERSION EXECUTION_PRICE_VERSION access EXECUTION_QUALITY_VERSION '
                 'executionQualityRevision MAX_ADDITIONAL_LOSS_BPS additionalLossBps'),
    'liquidity': ('positionManager poolManager stateView permit2 LP_ROUTING_VERSION access '
                  'EXECUTION_QUALITY_VERSION balancingRouter poolManager stateView PORTFOLIO_VERSION '
                  'positionOperator positionManager permit2 executionStrategy EXECUTION_PRICE_VERSION'),
    'position_manager': 'poolManager permit2',
    'state_view': 'poolManager',
    'balancing_router': ('LP_ROUTING_VERSION access EXECUTION_QUALITY_VERSION liquidityManager poolManager '
                         'stateView balanceMath EXECUTION_PRICE_VERSION executionRevision searchIterations '
                         'quoteGasLimit executionPoolCount MAX_EXECUTION_POOLS MAX_ADDITIONAL_LOSS_BPS additionalLossBps'),
    'lp_balance_math': 'balancer LP_BALANCE_MATH_VERSION EXECUTION_PRICE_VERSION',
    'lp_position_executor': ('liquidityManager access poolManager stateView balancingRouter positionManager '
                             'permit2 LP_POSITION_EXECUTOR_VERSION EXECUTION_PRICE_VERSION'),
    'oracle': 'sequencerFeed activeSequencerPolicy contributionPricing',
    'contribution_pricing': 'oracle active ENTRY_REVIEW_VERSION',
    'protocol_policy': 'access PROTOCOL_POLICY_VERSION entryPolicy entryFingerprint',
    'access': 'protocolPolicy',
}


def configuration(p, cfg, block, pins, modules):
    calls = [(contract.address, calldata('access()')) for role, contract in cfg.contracts.items()
             if role != 'lp_balance_math']
    calls += _modules(pins, modules.values())
    calls += _getters(pins, _ENTRY) + _modules(pins, ('ZZZStrategy',)) + _confirmation(pins)
    # Execution-price verification independently rechecks two router bindings.
    calls.extend((pins[role], calldata('EXECUTION_PRICE_VERSION()')) for role in ROLES)
    calls += _getters(pins, {'liquidity': 'executionStrategy', 'lp_balance_math': 'EXECUTION_PRICE_VERSION',
                             'oracle': 'executionActive executionSourceRevision'})
    if cfg.fee_intake_version == 1:
        calls.extend((pins['activation_assets'], _currency('isContributionAsset(address)', token))
                     for token in sorted({source for _, source in cfg.sources}))
    codes = [item.address for item in cfg.contracts.values()] + list(cfg.dependencies)
    return _group(p, block, codes, calls,
                  proof=('configuration', pins) if cfg.entry_binding_batch else None)


def prices(p, cfg, block, oracle, assets):
    # Both feed identities come from the reviewed policy, never from an RPC
    # reply. The existing price verifier authenticates live policy, runtime,
    # rounds, staleness, bounds, deviation and fingerprint independently.
    codes, calls = [], []
    for target in assets:
        record = cfg.tokens[target]['price_policy']
        if target != _NATIVE:
            codes.append(target)
            calls.append((target, calldata('decimals()')))
        calls.extend((oracle, calldata(name+'()')) for name in ('PRICING_VERSION', 'policyCount'))
        for method in ('activePolicy(address)', 'priceBounds(address)'):
            data = _currency(method, target)
            calls.append((oracle, data))
        calls.append((oracle, calldata('policyAt(uint256)', record['ordinal'])))
        calls.append((oracle, calldata('policy(bytes32)', record['policy_id'])))
        for role in ('primary', 'secondary'):
            source = record['policy'][role]['source']
            codes.append(source)
            calls.extend((source, calldata(name+'()')) for name in ('decimals', 'latestRoundData'))
    return _group(p, block, codes, calls)


_PHYSICAL_ROLES = ('access', 'vault', 'strategy', 'pools', 'liquidity', 'pool_manager', 'state_view',
                   'portfolio_policy', 'rebalance_confirmation', 'lp_position_executor',
                   'balancing_router', 'lp_balance_math')
_PHYSICAL = {
    'vault': 'access ACCOUNTING_VERSION',
    'pools': 'access',
    'strategy': 'access MAINTENANCE_POLICY_VERSION portfolioPolicy rebalanceConfirmation EXECUTION_PRICE_VERSION',
    'liquidity': ('access stateView poolManager PORTFOLIO_VERSION LP_ROUTING_VERSION positionOperator '
                  'executionStrategy EXECUTION_PRICE_VERSION positionManager permit2 activeSecondaryCount'),
    'state_view': 'poolManager',
    'portfolio_policy': 'PORTFOLIO_VERSION strategy access thresholdBps',
    'rebalance_confirmation': 'REBALANCE_CONFIRMATION_VERSION strategy access',
    'lp_position_executor': ('LP_POSITION_EXECUTOR_VERSION liquidityManager access poolManager stateView '
                             'balancingRouter EXECUTION_PRICE_VERSION positionManager permit2'),
    'balancing_router': 'LP_ROUTING_VERSION liquidityManager access poolManager stateView balanceMath EXECUTION_PRICE_VERSION',
    'lp_balance_math': 'LP_BALANCE_MATH_VERSION balancer EXECUTION_PRICE_VERSION',
}


def portfolio(p, pins, block, pool, bucket, main, *, bindings=False):
    # Only for a previously identified active main. A newly opened bucket
    # never issues physical-position checks. The manager still supplies both
    # actual LP IDs and their individual amounts at this same canonical hash.
    calls = _getters(pins, _PHYSICAL) + _confirmation(pins)
    calls += _modules(pins, ('ZZZVault', 'ZZZStrategy', 'ZZZPoolRegistry', 'ZZZLiquidityManager', 'ZZZPoolRegistry'))
    def add(role, names, arg, kind='uint256'):
        calls.extend((pins[role], calldata(name+'('+kind+')', arg)) for name in names.split())

    calls.append((pins['strategy'], calldata('RANGE_POLICY_VERSION()')))
    add('strategy', 'validatePrice rangeOrientation keeperRangeTarget keeperRangePolicy', pool, 'bytes32')
    add('strategy', 'needsRebalance rangeUpdatePending rangeUpdatePending rebalanceReady', bucket)
    add('rebalance_confirmation', 'condition observations ready', bucket)
    add('vault', 'poolBucket', pool, 'bytes32')
    add('pools', 'get', pool, 'bytes32')
    add('liquidity', 'ticks ticks secondaryId portfolioFingerprint executionPortfolioFingerprint '
        'portfolioAmounts amounts', main)
    add('position_manager', 'getPoolAndPositionInfo ownerOf getPositionLiquidity', main)
    # First the custody proof, then the separate confirmation proof.
    for _ in range(2):
        add('vault', 'group', bucket)
        add('state_view', 'getSlot0', pool, 'bytes32')
        add('pools', 'accounting', pool, 'bytes32')
        add('portfolio_policy', 'configurationPending', bucket)
        add('portfolio_policy', 'appliedRevision', main)
        add('portfolio_policy', 'enabled geometryRevision residualSideBps minimumMainBps '
            'maximumResidualBps residualGapSpacings controlFingerprint', pool, 'bytes32')
    return _group(p, block, [pins[role] for role in _PHYSICAL_ROLES], calls,
                  proof=('portfolio', pins) if bindings else None)
