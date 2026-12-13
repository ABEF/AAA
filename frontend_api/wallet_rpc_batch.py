"""Opt-in fixed-block V12 transport for reviewed, read-only checkpoint workers.

Only independent bounded getters, runtime reads and pinned static helpers. Keep one
chain check per row before the data POST, on the same captured endpoint.
Neither a write transport, a public JSON-RPC endpoint nor a provider cache.
"""
import http.client
import json
import re
import time

from zzz_ops.abi import address, calldata, keccak256
from zzz_ops.errors import RpcError, WorkLimit
from zzz_ops.rpc import Rpc, _chain_quantity, _finite_float, _reject_constant, _unique_object
from zzz_ops.work_budget import checkpoint, consume, timeout


MAX_ROWS = 16
DECIMALS = calldata('decimals()')
ASSETS = calldata('assets(uint256)', 0)[:10]
COHORT = tuple(calldata(name + '(address)', '0x' + '1'*40)[:10]
               for name in ('allocationCursor', 'eligibleCount', 'eligibleWeight'))
EFFECTIVE = calldata('effectiveEligibleCount(address)', '0x' + '1'*40)[:10]
PENDING = calldata('pending(address)', '0x' + '1'*40)[:10]
ELIGIBLE = calldata('eligibleFor(uint256,address)', 1, '0x' + '1'*40)[:10]
CLAIMABLE = calldata('claimable(uint256,address)', 1, '0x' + '1'*40)[:10]
WORD = re.compile('0x[0-9a-fA-F]{64}')
DATA = re.compile('0x[0-9a-f]{72}')


def prime_royalties(p, block, assets, *, card=None, health=None, earnings=None):
    """Prime only getter rows the corresponding ordinary decoder will check."""
    from frontend_api.canonical_cache import prime
    target = p.contracts['royalties'].address
    if card is not None:
        single = (COHORT[0], EFFECTIVE, COHORT[2])
    else:
        single = (PENDING,) if earnings is not None else COHORT
    if getattr(p, 'wallet_royalty_batch', 0) and earnings is None and len(assets) > 1:
        from frontend_api.royalty_batch import prime_ledger
        prime_ledger(p, block, len(assets), assets=tuple(assets), effective=card is not None)
    else:
        prime(p, block, 'eth_call', [
            {'to': target, 'data': selector + asset[2:].rjust(64, '0')}
            for asset in assets for selector in single])
    if card is not None or earnings is not None:
        token = card if card is not None else earnings
        selected = []
        for asset in assets:
            args = f'{token:064x}' + asset[2:].rjust(64, '0')
            if card is not None:
                selected.append({'to': target, 'data': ELIGIBLE + args})
            if health is None or health[asset]:
                selected.append({'to': target, 'data': CLAIMABLE + args})
        prime(p, block, 'eth_call', selected)


def _capture(method, params):
    if (type(params) is not list or len(params) != 2 or type(params[1]) is not dict or
            set(params[1]) != {'blockHash', 'requireCanonical'} or params[1]['requireCanonical'] is not True):
        raise ValueError('Canonical wallet reads required')
    block = params[1].copy()
    if type(block['blockHash']) is not str or not re.fullmatch('0x[0-9a-f]{64}', block['blockHash']):
        raise ValueError('Invalid canonical block')
    item = params[0]
    if method == 'eth_getCode' and type(item) is str and item == address(item):
        return [item, block]
    if method != 'eth_call' or type(item) is not dict or set(item) != {'to', 'data'}:
        raise ValueError('Unexpected wallet read')
    tx = item.copy()
    data = tx['data']
    if (type(tx['to']) is not str or tx['to'] != address(tx['to']) or type(data) is not str or
            not (data == DECIMALS or DATA.fullmatch(data) and (
                data[:10] == ASSETS and int(data[10:], 16) < 65 or
                data[:10] in (*COHORT, EFFECTIVE, PENDING) and data[10:34] == '0'*24) or
                re.fullmatch('0x[0-9a-f]{136}', data) and data[:10] in (ELIGIBLE, CLAIMABLE)
                and int(data[10:74], 16) and data[74:98] == '0'*24)):
        raise ValueError('Unreviewed getter')
    return [tx, block]


def _exchange(rpc, url, rows, *, token_health=False, lengths=None):
    pending = {next(rpc._ids): (method, params) for method, params in rows}
    body = json.dumps([dict(jsonrpc='2.0', id=i, method=method, params=params)
                       for i, (method, params) in pending.items()], separators=(',', ':')).encode()
    if lengths is not None and len(body) > 65536:
        raise RpcError('Wallet helper request exceeds bounds')
    _charge(rpc, 'posts')
    try:
        raw = rpc._read_http(url, body)
    finally:
        if rpc.transport_attempt_complete is not None:
            rpc.transport_attempt_complete()
    checkpoint()
    # Sixteen maximum reviewed code bodies in hex plus bounded envelopes.
    if type(raw) is not bytes or len(raw) > (65536 if lengths is not None else 1024 * 1024):
        raise RpcError('Wallet RPC group exceeds bounds')
    try:
        replies = json.loads(raw, object_pairs_hook=_unique_object, parse_constant=_reject_constant,
                             parse_float=_finite_float)
    except (ValueError, RecursionError):
        raise RpcError('Malformed wallet RPC group') from None
    if type(replies) is not list or len(replies) != len(pending):
        raise RpcError('Incomplete wallet RPC group')
    sizes = dict(zip(pending, lengths, strict=True)) if lengths is not None else {}
    values = {}
    for row in replies:
        checkpoint()
        if (type(row) is not dict or type(row.get('id')) is not int or row['id'] not in pending or
                row['id'] in values or row.get('jsonrpc') != '2.0' or
                set(row) not in ({'jsonrpc','id','result'}, {'jsonrpc','id','error'})):
            raise RpcError('Inconsistent wallet RPC envelope')
        i = row['id']
        method = pending[i][0]
        if 'error' in row:
            error = row['error']
            # Only the closed direct getter plan can use a tuple of word
            # widths. Constructor failures always invalidate the whole group.
            direct = (type(lengths) is tuple and method == 'eth_call' and
                      set(pending[i][1][0]) == {'to', 'data'} and sizes[i] in (32,64,96,128,192,448))
            if (method in ('eth_chainId', 'eth_getBlockByNumber') or lengths is not None and not direct or
                    type(error) is not dict or type(error.get('code')) is not int or
                    type(error.get('message')) is not str or set(error)-{'code','message','data'}):
                raise RpcError('Invalid wallet RPC response or chain failure')
            # Remember the failure. No implicit zero or retry at another head.
            values[i] = None
            continue
        value = row['result']
        if token_health and method in ('eth_call', 'eth_getCode') and type(value) is str and (
                method == 'eth_getCode' and value == '0x' or
                method == 'eth_call' and pending[i][1][0]['data'] == DECIMALS and
                not WORD.fullmatch(value) and len(value) % 2 == 0 and re.fullmatch(r'0x[0-9a-fA-F]*', value)):
            # Missing code/ABI from one currency is not an envelope failure.
            values[i] = None
            continue
        if method == 'eth_chainId':
            if _chain_quantity(value) != rpc.chain_id:
                raise RpcError('Wallet RPC chain mismatch')
        elif method == 'eth_getBlockByNumber':
            # Only read_header_pair supplies these. Projection decodes each
            # real height, hash and timestamp exactly as for scalar headers.
            if type(value) is not dict:
                raise RpcError('Missing wallet block header')
        elif lengths is not None:
            if (type(value) is not str or len(value) != 2+2*sizes[i] or
                    not re.fullmatch('0x[0-9a-fA-F]+', value)):
                raise RpcError('Malformed wallet helper response')
        elif (type(value) is not str or
                (method == 'eth_call' and not WORD.fullmatch(value)) or
                (method == 'eth_getCode' and (not 4 <= len(value) <= 49154 or len(value) % 2 or
                                             not re.fullmatch(r'0x[0-9a-fA-F]+', value)))):
            raise RpcError('Malformed wallet RPC result')
        values[i] = value
    checkpoint()
    return tuple(values[i] for i in pending)


def _charge(rpc, kind):
    session = getattr(rpc, '_wallet_session', None)
    if session is None:
        consume(kind)
    else:
        with session.budget_lock:
            consume(kind)


def read(rpc, requests, *, token_health=False, gate=None):
    if (type(rpc) is not Rpc or type(token_health) is not bool or
            type(requests) is not list or not 1 <= len(requests) <= MAX_ROWS or
            checkpoint() is None):
        raise ValueError('Expected bounded wallet RPC transport')
    rows = []
    for row in requests:
        if type(row) is not tuple or len(row) != 2 or type(row[0]) is not str:
            raise ValueError('Invalid wallet RPC row')
        method, params = row
        captured = _capture(method, params)
        if rows and captured[1] != rows[0][1][1]:
            raise ValueError('Mixed wallet RPC blocks')
        rows.append((method, captured))
    return _send(rpc, rows, token_health=token_health, gate=gate)


def _send(rpc, rows, *, token_health=False, lengths=None, gate=None):
    if type(rpc) is not Rpc or checkpoint() is None or not 1 <= len(rows) <= MAX_ROWS:
        raise ValueError('Expected bounded wallet RPC transport')
    for _ in rows:
        _charge(rpc, 'calls')
    attempts = max(rpc.retries, len(rpc.urls))
    paired = False
    for attempt in range(attempts):
        if gate is not None and gate.broken:
            raise RpcError('Sibling wallet group refused')
        url = rpc.active_url
        try:
            _exchange(rpc, url, [('eth_chainId', [])] * len(rows))
            # A retry checks the chain again. It never waits for a successful
            # sibling to repeat its work or spends a second request budget.
            if gate is not None:
                if not paired:
                    gate.wait(timeout=timeout(25))
                    paired = True
                if gate.broken:
                    raise RpcError('Sibling wallet group refused')
            return _exchange(rpc, url, rows, token_health=token_health, lengths=lengths)
        except WorkLimit:
            raise
        except (OSError, http.client.HTTPException):
            # Retry a transport interruption only, with all checks repeated.
            rpc.active = (rpc.active + 1) % len(rpc.urls)
            if attempt + 1 < attempts:
                time.sleep(timeout(min(.2 * 2**attempt, 1.5)))
                checkpoint()
    raise RpcError('Wallet RPC transport unavailable') from None


def _helper_plan(block, kind, modules, ids, lp=(), royalties=()):
    """Only the fixed static programs can enter this path. No caller-supplied bytecode."""
    from frontend_api import read_batch, summary_batch
    if type(block) is not dict:
        raise ValueError('Wallet helper block required')
    at = block.copy()
    if (set(at) != {'blockHash', 'requireCanonical'} or at['requireCanonical'] is not True or
            type(at['blockHash']) is not str or not re.fullmatch('0x[0-9a-f]{64}', at['blockHash'])):
        raise ValueError('Canonical wallet helper block required')
    if (type(kind) is not str or kind not in ('summary', 'earnings') or type(modules) is not tuple
            or len(modules) != 4 or any(type(a) is not str or address(a) != a for a in modules)
            or len(set(modules)) != 4 or type(lp) is not tuple or type(royalties) is not tuple):
        raise ValueError('Invalid wallet helper profile')
    helper = summary_batch if kind == 'summary' else read_batch
    if (type(ids) is not tuple or not 4 <= len(ids) <= helper.MAX_IDS
            or any(type(i) is not int or not 0 < i < 2**256 for i in ids)
            or ids != tuple(sorted(set(ids)))):
        raise ValueError('Invalid wallet helper IDs')
    if kind == 'summary':
        if lp or royalties:
            raise ValueError('Unexpected summary assets')
        assets = ()
        width = 10
    else:
        if (len(lp) != 2 or lp[0] != helper.ZERO or len(royalties) > helper.MAX_ROYALTY_ASSETS
                or any(type(a) is not str for a in lp+royalties) or address(lp[1]) != lp[1]
                or any(a != helper.ZERO and address(a) != a for a in royalties)
                or royalties != tuple(sorted(set(royalties)))):
            raise ValueError('Invalid earnings helper assets')
        assets = (lp, royalties)
        width = 11 + len(royalties)
    creation = helper._creation()
    rows, plans, lengths = [], [], []
    for pos in range(0, len(ids), helper.ACCOUNTS_PER_BATCH):
        group = ids[pos:pos+helper.ACCOUNTS_PER_BATCH]
        args = helper._arguments(modules, group, *assets)
        code = creation + args
        if len(code) > helper.MAX_INITCODE_BYTES:
            raise ValueError('Wallet helper input too large')
        tx = dict(data='0x'+code.hex(), value='0x0', gas=hex(helper.CALL_GAS))
        tx['from'] = helper.ZERO
        rows.append(('eth_call', [tx, at]))
        plans.append((args, group))
        lengths.append(128 + 96*width*len(group))
    return rows, plans, lengths


def read_helpers(client, block, kind, modules, ids, lp=(), royalties=()):
    rows, plans, lengths = _helper_plan(block, kind, modules, ids, lp, royalties)
    replies = _send(client, rows, lengths=lengths)
    return tuple((raw, *plan) for raw, plan in zip(replies, plans, strict=True))


def read_windows(client, block, kind, modules, windows, *currencies):
    """Two independent selections per wire group. Never enlarge an individual proof."""
    session = client._wallet_session
    if (not session.parallel or len(windows) not in (2, 4)
            or any(len(ids) != 9 for ids in windows[:-1]) or not 7 <= len(windows[-1]) <= 9
            or any(a[-1] >= b[0] for a, b in zip(windows, windows[1:]))):
        raise ValueError('Invalid account proof windows')
    rows, plans, lengths = [], [], []
    for ids in windows:
        group, args, sizes = _helper_plan(block, kind, modules, ids, *currencies)
        if len(group) != 3:
            raise ValueError('Unexpected helper window size')
        rows.extend(group)
        plans.extend(args)
        lengths.extend(sizes)
    if len(rows) == 6:
        replies = _send(client, rows, lengths=lengths)
    else:
        replies = session.pair(rows[:6], rows[6:], True, False, helper_sizes=lengths)
    results = tuple((raw, *plan) for raw, plan in zip(replies, plans, strict=True))
    return tuple(results[i:i+3] for i in range(0, len(results), 3))


# Closed V12 getter plans. No raw target, selector, tag or arguments from HTTP.
# A missing entry still uses the ordinary checked read. A failed entry never does.
_IDENTITY = {
    'vault': 'ACCOUNTING_VERSION',
    'nft': 'MINT_ARTWORK_PROFILE artworkOrderHash',
    'handoff': 'SCHEMA',
    'rewards': 'LP_ALLOCATION_VERSION',
    'access': 'GOVERNANCE_VERSION governance isSealed',
}
_LINKS = {
    'access': 'protocolPolicy canonicalHandoff canonicalState preparationActive paused canonicalSettling lpExitStarted',
    'nft': 'access royaltyRewards claimRouter seaDropMint',
    'vault': 'access canonicalChainId migrationBudget canonicalModule',
    'rewards': 'access canonicalModule',
    'royalties': 'nft',
    'claim_router': 'nft royalties access',
    'rewards_canonical': 'access rewards',
    'seadrop_mint': 'access nft seaDrop MINT_INTEGRATION_VERSION seaDropCodeHash',
    'principal_exit': 'access CUSTODY_VERSION EMERGENCY_REBALANCE_VERSION exitPhase',
    'pools': 'access',
    'strategy': ('access portfolioPolicy rebalanceConfirmation MAINTENANCE_POLICY_VERSION '
                 'REBALANCE_CONFIRMATION_VERSION PORTFOLIO_VERSION EXECUTION_PRICE_VERSION'),
    'liquidity': ('access balancingRouter positionOperator positionManager stateView poolManager permit2 '
                  'PORTFOLIO_VERSION LP_ROUTING_VERSION EMERGENCY_REBALANCE_VERSION executionStrategy '
                  'EXECUTION_PRICE_VERSION'),
    'budget': 'access vault IDLE_COMPOUNDING_VERSION REBALANCE_CONFIRMATION_VERSION EMERGENCY_REBALANCE_VERSION',
    'portfolio_policy': 'access strategy PORTFOLIO_VERSION',
    'rebalance_confirmation': 'access strategy REBALANCE_CONFIRMATION_VERSION',
    'balancing_router': 'access liquidityManager balanceMath poolManager stateView LP_ROUTING_VERSION EXECUTION_PRICE_VERSION',
    'lp_balance_math': 'balancer LP_BALANCE_MATH_VERSION EXECUTION_PRICE_VERSION',
    'lp_position_executor': ('access liquidityManager positionManager stateView poolManager permit2 '
                             'balancingRouter LP_POSITION_EXECUTOR_VERSION EXECUTION_PRICE_VERSION'),
    'protocol_policy': 'access PROTOCOL_POLICY_VERSION',
    'state_view': 'poolManager',
    'position_manager': 'poolManager permit2',
    'vault_canonical': 'access vault originChain originVault',
    'handoff': 'access phase incomingSource destinationController',
}
_MODULES = tuple(calldata('module(bytes32)', '0x'+keccak256(('ZZZ'+name).encode()).hex())
                 for name in ('NFT', 'Vault', 'Rewards', 'Migration', 'PoolRegistry', 'LiquidityManager',
                              'Strategy', 'CanonicalHandoff', 'VaultCanonical'))


def deployment_calls(projection, phase):
    if (getattr(projection, 'wallet_proof_batch', 0) != 1 or projection.mint_integration_version != 3
            or projection.accounting_version != 7 or projection.execution_price_version != 1
            or phase not in ('identity', 'sealed')):
        raise ValueError('Expected fixed V12 deployment proof')

    def request(role, data):
        return {'to': address(projection.contracts[role].address), 'data': data}

    plan = _IDENTITY if phase == 'identity' else _LINKS
    items = [request(role, calldata(name+'()')) for role, names in plan.items() for name in names.split()]
    if phase == 'sealed':
        items.extend(request('access', data) for data in _MODULES)
        items.append(request('handoff', calldata('moduleAt(uint8)', 3)))
    return items


def optimized(p):
    from frontend_api.canonical_cache import grouped
    return getattr(p, 'wallet_binding_batch', 0) == 1 and grouped(p)


def prime_stage(p, block, stage, context=None):
    if optimized(p):
        from frontend_api.canonical_cache import prime
        prime(p, block, 'eth_call', [], proof_stage=stage, proof_context=context)


def financial_calls(p, stage, context, *, widths=None, block=None):
    """Fixed direct calls only. Original consumers compare every value."""
    if (not optimized(p) or p.canonical_schema != 12 or p.accounting_version != 7 or
            p.mint_integration_version != 3 or p.royalty_reporting.schema != 5):
        raise ValueError('Expected admitted exact V12 reads')
    targets = p.contracts
    if stage in ('emitters', 'replay'):
        targets = {**targets, **p.earnings_history.profiles[targets['access'].address]}
    items = []

    expanded = widths is not None and getattr(p, 'wallet_transport_batch', 0) == 1

    def add(role, signature, *args, words=1):
        # Native ETH is allowed only as the last, typed asset argument.
        if args and args[-1] == '0x'+'0'*40 and signature.endswith('address)'):
            data = calldata(signature, *args[:-1], '0x'+'1'*40)[:-64] + '0'*64
        else:
            data = calldata(signature, *args)
        target = address(targets[role].address)
        if words != 1:
            widths[target, data] = words*32
        items.append({'to': target, 'data': data})

    def scalars(role, names):
        for name in names.split():
            add(role, name+'()')

    if stage == 'protocol':
        scalars('nft', 'mintPaused mintedCount')
        scalars('royalties', 'ROYALTY_SETTLEMENT_VERSION mintEnd mintEndRevision')
    elif stage in ('admission', 'summary_admission'):
        scalars('rewards', 'assetCount')
        scalars('royalties', 'assetCount')
        scalars('principal_exit', 'currentZZZ')
        scalars('nft', 'mintedCount')
        if stage == 'summary_admission':
            scalars('royalties', 'mintEnd royaltiesOpenAt royaltiesOpen')
        # Exact7 always requires exactly these two LP slots. The ordinary
        # count, native-first and fixed-ZZZ checks still precede admission.
        if expanded:
            add('rewards', 'assets(uint256)', 0)
            add('rewards', 'assets(uint256)', 1)
    elif stage == 'legs' and expanded:
        from frontend_api.canonical_cache import cached
        bucket, custody = context
        pool, main = custody['pool_id'], int(custody['lp_token_id'])
        if not 0 < main < 2**256 or not 0 < bucket < 2**256 or not int(pool, 16):
            raise ValueError('Missing active physical LP')
        # The second identifier is never an input. Obtain it from the
        # already authenticated manager at this exact main and block.
        def required(signature, *args):
            found, raw = cached(p, block, targets['liquidity'].address, calldata(signature, *args))
            if not found or raw is None:
                raise RpcError('Missing portfolio prerequisite')
            return int(raw, 16)
        secondary = required('secondaryId(uint256)', main)
        count = required('activeSecondaryCount()')
        if secondary == main or not 0 <= secondary < 2**256 or count > 4 or (secondary and not count):
            from frontend_api.service import ProjectionError
            raise ProjectionError('Invalid portfolio inventory')
        for signature in ('get(bytes32)', 'accounting(bytes32)'):
            add('pools', signature, pool, words=14)
        add('state_view', 'getSlot0(bytes32)', pool, words=4)
        add('liquidity', 'portfolioAmounts(uint256)', main, words=2)
        for token in ((main, secondary) if secondary else (main,)):
            add('liquidity', 'ticks(uint256)', token, words=2)
            add('position_manager', 'getPoolAndPositionInfo(uint256)', token, words=6)
            add('liquidity', 'amounts(uint256)', token, words=2)
        if secondary:
            add('position_manager', 'getPositionLiquidity(uint256)', secondary)
            add('position_manager', 'ownerOf(uint256)', secondary)
    elif stage == 'physical':
        # Called only for a verified active bucket. Query the pinned manager,
        # never a returned address. Both leg identities, ticks, liquidity and
        # aggregate amounts remain independently reconciled by observe().
        bucket, custody = context
        pool = custody['pool_id']
        main = int(custody['lp_token_id'])
        if not 0 < main < 2**256 or not 0 < bucket < 2**256 or not int(pool, 16):
            raise ValueError('Missing active physical LP')
        add('vault', 'poolBucket(bytes32)', pool)
        add('position_manager', 'ownerOf(uint256)', main)
        add('position_manager', 'getPositionLiquidity(uint256)', main)
        add('liquidity', 'secondaryId(uint256)', main)
        scalars('liquidity', 'activeSecondaryCount')
        for field in ('enabled', 'geometryRevision', 'residualSideBps', 'minimumMainBps',
                      'maximumResidualBps', 'residualGapSpacings'):
            add('portfolio_policy', field+'(bytes32)', pool)
        add('portfolio_policy', 'configurationPending(uint256)', bucket)
        add('portfolio_policy', 'appliedRevision(uint256)', main)
        add('liquidity', 'portfolioFingerprint(uint256)', main)
        add('liquidity', 'executionPortfolioFingerprint(uint256)', main)
    elif stage == 'emitters':
        for role, name in (('fees', 'ZZZFeeController'), ('membership', 'ZZZMembership')):
            scalars(role, 'access')
            add('access', 'module(bytes32)', '0x'+keccak256(name.encode()).hex())
        scalars('fees', 'FEE_INTAKE_VERSION')
        scalars('royalties', 'ROYALTY_SETTLEMENT_VERSION')
    elif stage == 'replay':
        model, lp = context
        if (len(lp) != 2 or lp[0] != '0x'+'0'*40 or any(a not in p.assets for a in lp)
                or len(model.fee_keys) > 8 or len(model.supply) > 4):
            raise ValueError('Unexpected LP replay profile')
        scalars('membership', 'totalEligible')
        scalars('royalties', 'totalWeight activationCount')
        for bucket, asset in sorted(model.fee_keys):
            if asset not in lp:
                raise ValueError('Unrecognized replay currency')
            add('fees', 'dust(uint256,address)', bucket, asset)
        for bucket in model.supply:
            add('vault', 'bucketTotalShares(uint256)', bucket)
        for asset in lp:
            for name in ('directLiabilities', 'liabilities', 'orphaned'):
                add('rewards', name+'(address)', asset)
        if expanded:
            if len(model.owner_trees) > 4:
                raise ValueError('Unexpected LP tree count')
            for bucket in (0, *sorted(model.owner_trees)):
                add('rewards', 'allocationTree(uint256)', bucket, words=3)
        identifier = model.nft_id
        if identifier is not None and identifier in model.minted:
            add('vault', 'sharesOf(uint256)', identifier)
            add('vault', 'nftBucket(uint256)', identifier)
            add('royalties', 'weightOf(uint256)', identifier)
            add('rewards', 'rewardBucket(uint256)', identifier)
            add('royalties', 'ticketStart(uint256)', identifier)
            if expanded:
                for asset in lp:
                    add('rewards', 'claimableComponents(uint256,address)', identifier, asset, words=2)
                    add('rewards', 'claimable(uint256,address)', identifier, asset)
    elif stage in ('card', 'reporting'):
        if type(context) is not int or not 0 < context < 2**256:
            raise ValueError('Expected verified NFT identifier')
        if stage == 'card':
            for field in ('traitsReady', 'rarityOf', 'paletteOf', 'patternOf', 'colorOf'):
                add('nft', field+'(uint256)', context)
            for field in ('nftStatus', 'nftBucket', 'sharesOf', 'contributionUSD'):
                add('vault', field+'(uint256)', context)
            add('royalties', 'weightOf(uint256)', context)
        else:
            scalars('royalties', 'ROYALTY_SETTLEMENT_VERSION mintEnd royaltiesOpenAt royaltiesOpen '
                    'canonicalController activationCount totalWeight')
            add('royalties', 'activationOrdinal(uint256)', context)
            add('royalties', 'ticketStart(uint256)', context)
    elif stage in ('pending', 'opening'):
        if type(context) is not tuple or not 1 <= len(context) <= 65:
            raise ValueError('Expected bounded royalty assets')
        for asset in context:
            if asset not in p.assets:
                raise ValueError('Unrecognized royalty currency')
            add('royalties', 'openingPool(address)' if stage == 'opening' else 'pending(address)', asset)
    else:
        raise ValueError('Unknown V12 read stage')
    return items


def read_header_pair(p, number, *, closing):
    """Fresh deployment/view anchors, in that return order. Never cached."""
    from frontend_api.canonical_cache import batch_rpc
    if not getattr(p, 'wallet_transport_batch', 0) or not optimized(p):
        return None
    client = batch_rpc(p).inner
    session = getattr(client, '_wallet_session', None)
    if session is None:
        return None
    if (session.client is not client or p.canonical_schema != 12 or p.lineage is not None or
            p.mint_integration_version != 3 or p.accounting_version != 7 or
            type(closing) is not bool or type(number) is not int or type(p.start) is not int or
            not 0 <= p.start <= number < 1 << 63):
        raise ValueError('Unexpected V12 snapshot anchors')
    # Head and depth already verified. Keep both checks even when the two
    # heights coincide, including a separate preflight per row on every retry.
    heights = (number, p.start) if closing else (p.start, number)
    rows = [('eth_getBlockByNumber', [hex(height), False]) for height in heights]
    pair = _send(client, rows)
    return pair[::-1] if closing else pair
