"""Private genuine-graph hybrid setup; no production edits or bypass permission.

Consumes an already-owned live Fixture via prepare_hybrid(f,output=NEWpath).
All pool movement is real swap execution; synthetic feed publications follow
that movement at actual new times. No complete state dump or restore is made.
"""
import hashlib
from pathlib import Path

B = Path(__file__).resolve().parent
Q96 = 1 << 96
UNIT = 10**18


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def ceildiv(numerator, denominator):
    return (numerator + denominator - 1) // denominator


def immutable_rights(f, N):
    """Full actual ownership/principal/royalty membership, not monetary views.

    Harvest may legitimately increase LP earnings during replacement. This
    snapshot therefore compares immutable ownership/share/enrollment rights,
    rather than requiring already-earned financial amounts to remain constant.
    """
    rows = []
    for ordinal, identifier in enumerate(f.ids, 1):
        owner = f.read('nft', 'ownerOf(uint256)', identifier)[0]
        bucket = f.read('vault', 'nftBucket(uint256)', identifier)[0]
        shares = f.read('vault', 'sharesOf(uint256)', identifier)[0]
        member = f.read('membership', 'eligible(uint256)', identifier)[0]
        weight = f.read('royalties', 'weightOf(uint256)', identifier)[0]
        ticket = f.read('royalties', 'ticketStart(uint256)', identifier)[0]
        N.require((shares > 0 and bucket == f.bucket and member == 1 and weight in (1, 2, 3))
                  if ordinal < 1000 else (shares == bucket == member == weight == ticket == 0),
                  'Exact999 incumbent and dormant entrant rights')
        rows.append([ordinal, identifier, owner, bucket, shares, member, weight, ticket])
    N.require(sum(row[4] for row in rows) == f.read('vault', 'bucketTotalShares(uint256)', f.bucket)[0],
              'All incumbent shares exhaust the actual bucket supply')
    N.require(f.read('royalties', 'totalWeight()') == [1499], 'Exact999 rarity weight')
    assets = []
    for index in range(65):
        asset = N.addr(f.read('royalties', 'assets(uint256)', index)[0])
        N.require(f.read('royalties', 'eligibleCount(address)', asset) == [999] and
                  f.read('royalties', 'eligibleWeight(address)', asset) == [1499],
                  'All65 exact incumbent entitlement cohorts')
        assets.append(asset)
    N.require(len(set(assets)) == 65 and assets[0] == N.ZERO, 'All65 distinct reviewed currencies')
    return {'NFT_rows': rows, 'assets': assets, 'bucket_total_shares': sum(row[4] for row in rows)}


def publish_actual_spot(f, N):
    sqrt = f.native_market()[0]
    eth_usd = 2000 * UNIT
    zzz_usd = eth_usd * Q96 * Q96 // (sqrt * sqrt)
    N.require(0 < zzz_usd < 10 * UNIT, 'Finite derived synthetic ZZZ market valuation')
    publications = []
    for role, price in (('eth', eth_usd), ('zzz', zzz_usd)):
        for suffix in ('a', 'b'):
            timestamp = int(f.head()['timestamp'], 16)
            tx = f.configure(role + '_feed_' + suffix, 'set(int256,uint256,uint256)',
                             price, timestamp, timestamp)
            publications.append({'role': role + '_feed_' + suffix, 'price': str(price),
                                 'actual_timestamp': timestamp,
                                 'transaction_hash': tx['receipt']['transactionHash']})
    reference = f.read('oracle', 'referenceX96(address,address)', N.ZERO, N.P.NATIVE['zzz'])[0]
    # Independent arithmetic check of the governed 1% spot floor. No guard is changed.
    relative_root = sqrt * UNIT // reference
    relative_price = relative_root * relative_root // UNIT
    N.require(abs(relative_price - UNIT) <= UNIT // 100, 'Actual spot and fresh synthetic reference agree')
    return {'actual_sqrtPriceX96': str(sqrt), 'ETH_USD': str(eth_usd), 'ZZZ_USD': str(zzz_usd),
            'referenceX96': str(reference), 'publications': publications,
            'correlated_fixture_prices_not_independence_qualification': True}


def prepare_hybrid(f, *, output):
    """Run only on this source-bound isolated Fixture, after all999 real entries."""
    N = type(f).restore.__globals__['N']
    N.require(len(f.node.records) + 25_000 < 100_000, 'Reserve bounded full-rights and guarded-operation reads without raising the100k ceiling')
    # A live population runner already wrote its own immutable checkpoint.
    # Continue on that exact PID into a fresh output directory instead of
    # overwriting that prefix or restarting the chain. Ownership stays on f.node.
    destination = Path(output).resolve()
    N.require(destination.is_relative_to(B) and not destination.exists(), 'Exclusive private hybrid output')
    destination.mkdir()
    f.output = destination
    N.require(not (f.output / 'CONTINUATION_CONTEXT.json').exists(), 'Preserve the previous completed prefix context')
    N.require(f.sender == N.SENDER and len(f.ids) == 1000 and f.bucket,
              'Actual owned governance fixture with full minted IDs')
    f.artifacts.check_sources()
    f.node.guard()
    f.assert_prefix(999)
    N.require(f.read('access', 'governance()') == [int(N.SENDER, 16)] and
              f.read('access', 'keeperAuthorized(address)', N.SENDER) == [1] and
              f.read('access', 'preparationActive()') == [0] and
              f.read('access', 'canonicalState()') == [0] and
              f.read('access', 'lpExitStarted()') == [0], 'Genuine current authority and lifecycle guards')
    N.require(f.read('royalties', 'assetCount()') == [65], 'Full65 admitted currencies')
    previous = f.read('vault', 'group(uint256)', f.bucket)
    N.require(len(previous) == 8 and previous[0] == int(N.POOL, 16) and previous[1] > 0 and previous[7] == 1,
              'Actual active main position in target bucket')
    old_main = previous[1]
    N.require(f.read('liquidity', 'secondaryId(uint256)', old_main) == [0] and
              f.read('liquidity', 'activeSecondaryCount()') == [0] and
              f.read('portfolio_policy', 'enabled(bytes32)', N.POOL) == [0], 'Start in genuine single mode')
    config = f.read('pools', 'accounting(bytes32)', N.POOL)
    N.require(len(config) == 14 and config[:5] == [0, int(N.P.NATIVE['zzz'], 16), 10020, 200, 0]
              and config[11] >= 43200 and config[9] == 100,
              'Actual hookless native configuration and unchanged cooldown/spot guard')
    before_rights = immutable_rights(f, N)
    rights_sha = hashlib.sha256(N.P.canonical(before_rights)).hexdigest()
    N.save(f.output / 'HYBRID_RIGHTS_BEFORE.json', before_rights)
    N.require(f.read('rebalance_confirmation', 'duration()') == [600] and
              f.read('rebalance_confirmation', 'maxObservationGap()') == [300] and
              f.read('rebalance_confirmation', 'requireReferenceExit()') == [1], 'Existing sampling settings unchanged')
    # Governance records its desired geometry through the actual public policy.
    f.configure('portfolio_policy', 'setMode(bytes32,bool,bytes32)', N.POOL, 1,
                '0x' + N.keccak256(b'Q03 REAL GUARDED HYBRID 20261203').hex())
    now = int(f.head()['timestamp'], 16)
    due = max(now + 1, previous[6] + max(43200, config[11]))
    N.require(due + 600 < f.sale_end, 'Hybrid setup stays before official sale close')
    f.advance(due)
    before_market = f.native_market()
    target = previous[5] * 83 // 100
    N.require(4295128739 < target < before_market[0] and before_market[3] == config[2]
              and before_market[2] == 0, 'Actual finite downward target and unchanged static fees')
    active_liquidity = f.read('state_view', 'getLiquidity(bytes32)', N.POOL)[0]
    N.require(active_liquidity >= int(f.extra['outside_depth']['liquidity_added']), 'Actual external depth remains active')
    net_input = ceildiv(active_liquidity * Q96 * (before_market[0] - target), before_market[0] * target)
    maximum_input = ceildiv(net_input * 1_000_000, 1_000_000 - before_market[3]) + UNIT
    N.require(0 < maximum_input <= 10_000 * UNIT, 'Bounded actual synthetic outside swap budget')
    # This is the independent actor's actual trade, never a pool slot write.
    swap = f.configure('external_actor', 'moveTo(uint160,uint256)', target, maximum_input,
                       value=maximum_input, cap=24_000_000, padding=2500)
    N.require(f.native_market()[0] == target, 'Real swap reaches the required target')
    prices = publish_actual_spot(f, N)
    condition = f.read('rebalance_confirmation', 'condition(uint256)', f.bucket)
    N.require(len(condition) == 3 and condition[2] == 1 and
              f.read('strategy', 'needsRebalance(uint256)', f.bucket) == [1] and
              f.read('strategy', 'rebalanceReady(uint256)', f.bucket) == [1], 'Actual governed geometry exception is ready')
    f.assert_prefix(999)
    N.require(int(f.head()['timestamp'], 16) >= previous[6] + 43200, 'Hard12h elapsed without bypass')
    rebalance = f.configure('vault', 'rebalance(uint256,uint128,uint256)', f.bucket, 1,
                           int(f.head()['timestamp'], 16) + 600, cap=24_000_000, padding=2500)
    current = f.read('vault', 'group(uint256)', f.bucket)
    main = current[1]
    residual = f.read('liquidity', 'secondaryId(uint256)', main)[0]
    N.require(main != old_main and main > 0 and residual > 0 and residual != main and
              f.read('liquidity', 'activeSecondaryCount()') == [1], 'One actual funded residual accompanies the replacement')
    physical = []
    for identifier in (main, residual):
        liquidity = f.read('position_manager', 'getPositionLiquidity(uint256)', identifier)[0]
        owner = f.read('position_manager', 'ownerOf(uint256)', identifier)[0]
        info = f.read('position_manager', 'getPoolAndPositionInfo(uint256)', identifier)
        ticks = f.read('liquidity', 'ticks(uint256)', identifier)
        amounts = f.read('liquidity', 'amounts(uint256)', identifier)
        N.require(liquidity > 0 and owner == int(f.contracts['vault'], 16) and
                  len(info) == 6 and info[:5] == config[:5] and len(ticks) == len(amounts) == 2,
                  'Actual funded same-pool Vault-owned physical LP')
        physical.append({'id': identifier, 'liquidity': str(liquidity), 'owner': f.contracts['vault'],
                         'pool_key': info[:5], 'ticks_raw': ticks, 'amounts': [str(x) for x in amounts]})
    N.require(f.read('position_manager', 'getPositionLiquidity(uint256)', old_main) == [0], 'Old main completely closed')
    after_rights = immutable_rights(f, N)
    N.require(after_rights == before_rights, 'All1000 original ownership/share/enrollment rights unchanged')
    N.save(f.output / 'HYBRID_RIGHTS_AFTER.json', after_rights)
    f.assert_prefix(999)
    # Clear setup bulk/external allowances; measured cases must approve exact inputs.
    for spender in (f.contracts['activation_entry'], f.contracts['external_actor']):
        f.configure('zzz', 'approve(address,uint256)', spender, 0)
        N.require(f.read('zzz', 'allowance(address,address)', N.SENDER, spender) == [0], 'Setup allowance cleared')
    f.artifacts.check_sources()
    f.node.guard()
    result = {'schema': 1, 'complete': True, 'kind': 'actual_guarded_hybrid_setup', 'normal_build': f.artifacts.profile,
              'stage_source_sha256': sha(__file__), 'actual_prefix': 999, 'actual_weight': 1499, 'currencies': 65,
              'old_main': old_main, 'new_main': main, 'new_residual': residual, 'physical_positions': physical,
              'rights_before_after_sha256': rights_sha, 'all1000_static_rights_unchanged': True,
              'old_main_closed': True, 'actual_hard_cooldown_seconds': int(f.head()['timestamp'], 16) - previous[6],
              'mode_change_geometry_exception': True, 'ordinary_sample_trigger_claimed': False,
              'swap_maximum_ETH': str(maximum_input), 'swap_transaction': swap['receipt']['transactionHash'],
              'rebalance_transaction': rebalance['receipt']['transactionHash'],
              'rebalance_estimate': rebalance['estimate'], 'maintenance_cap': 24_000_000, 'full_padding_bps': 2500,
              'prices': prices, 'emergency_bypass': False, 'protocol_storage_overrides': False,
              'synthetic_native_capital_and_correlated_prices': True, 'public_transactions': 0, 'production_approved': False}
    f.extra['hybrid'] = result
    # This is capture-only metadata for the still-live original owned node.
    # The measured runner owns its finite evm_snapshot/revert case branches;
    # do not request another increasingly large full Anvil state dump here.
    N.save(f.output / 'CONTINUATION_CONTEXT.json', {
        'contracts': f.contracts, 'runtime_pins': f.runtime_pins, 'sale_end': f.sale_end,
        'original_genesis': f.initial, 'normal_build': f.artifacts.profile,
        'source_sha256': f.artifacts.source_pins, 'public_transactions': 0,
        'ids': f.ids, 'royalty_tokens': f.royalty_tokens, 'bucket': f.bucket, 'extra': f.extra,
        'anchor': f.head(), 'owned_PID': f.node.proc.pid,
        'capture_only_live_context': True, 'full_state_dump_created': False,
        'snapshot_restore_package': False,
    })
    N.save(f.output / 'HYBRID_RESULT.json', result)
    return result
