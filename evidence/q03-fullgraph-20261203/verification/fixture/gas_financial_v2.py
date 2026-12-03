"""NEW genuine-graph contribution checks; no historical state/profile relabeling.

Consumes actual prestate, exact padded trace and successful local receipt. The
retained marginal-accounting and royalty trace functions are reused unchanged.
Unlike the old external-venue case, residual PRINCIPAL may change as its own
pool moves; exact final principal is recalculated from actual final sqrt/L/ticks.
"""
from collections import Counter
import hashlib
import importlib.util
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
OLD = ROOT / 'reports/maximum-workload-20261119/tools/verify_contributions.py'
PINS = {
    'reports/maximum-workload-20261119/tools/verify_contributions.py': '2ba55e174bad8571d37f4e8a31c481fc9612278a5468f39aefc4925523db0cbb',
    'frontend_api/activation_trace.py': '3f59bef3da40ea846b407291ac7eb7d5fc3111f36c8e35a747bb8b2f250a21f5',
    'frontend_api/service.py': '054fe15fd7c1f681691bf887d025895fbc0ca3fc923ef45862207616aa473d3f',
    'zzz_ops/execution_price.py': '1d0ff892d43ec450438e7d2a1c2f783e6d9f9aec66f1fe98e3c35f5b09de47e2',
    'zzz_ops/abi.py': 'c4c755f1a9bf8db70b1ecb81e2b4e6765581961289f6f550502983e375293d91',
    'zzz_ops/physical_portfolio.py': 'f119b665860cb4aaa9fbebe81aa1f2564906dff8466d1febf96ea4eef46e719b',
    'zzz_ops/tick_math.py': '5224a360f3fecbc9c1d42094863e74771cee8036a60d8b81647d9e6d45e0c70a',
}
ZERO = '0x' + '0' * 40
ENTRANT = '0x000000000000000000000000000000000000b0b1'
READ_CALLER = '0x000000000000000000000000000000000000a0a0'
CAP = 32_000_000


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def tools():
    need(all(sha(ROOT / name) == digest for name, digest in PINS.items()), 'Exact retained financial helpers changed')
    spec = importlib.util.spec_from_file_location('q03_retained_financial_pure', OLD)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def read_at(f, block):
    N = type(f).restore.__globals__['N']
    need(N.SENDER == READ_CALLER, 'Exact nonzero fixture direct-read caller')
    def read(target, signature, *args, count=None):
        output = f.rpc.call('eth_call', [{'from': READ_CALLER, 'to': f.contracts.get(target, target), 'data': N.encode(signature, *args)}, block])
        need(isinstance(output, str) and re.fullmatch(r'0x(?:[0-9a-fA-F]{64})*', output), 'Canonical financial ABI')
        words = [output[i:i+64].lower() for i in range(2, len(output), 64)]
        need(count is None or len(words) == count, 'Exact financial ABI word count')
        return words
    return read


def number(read, target, signature, *args):
    return int(read(target, signature, *args, count=1)[0], 16)


def addresses(f, case):
    expected = dict(f.contracts)
    expected.update(entry=f.contracts['activation_entry'], budget=f.contracts['migration_budget'])
    need(all(case['pins'].get(key) == value for key, value in f.contracts.items()), 'Case actual graph pins differ')
    return expected


def physical(f, pins, read, pool):
    from zzz_ops.physical_portfolio import physical_amounts
    group = read(pins['vault'], 'group(uint256)', f.bucket, count=8)
    main = int(group[1], 16)
    residual = number(read, pins['liquidity'], 'secondaryId(uint256)', main)
    need(main > 0 and residual > 0 and residual != main and int(group[7], 16) == 1 and
         number(read, pins['liquidity'], 'activeSecondaryCount()') == 1, 'Actual active two-position custody')
    slot = [int(value, 16) for value in read(pins['state_view'], 'getSlot0(bytes32)', pool, count=4)]
    legs = []
    for identifier in (main, residual):
        owner = number(read, pins['position_manager'], 'ownerOf(uint256)', identifier)
        liquidity = number(read, pins['position_manager'], 'getPositionLiquidity(uint256)', identifier)
        ticks = [int(value, 16) for value in read(pins['liquidity'], 'ticks(uint256)', identifier, count=2)]
        ticks = [value if value < 2**255 else value-2**256 for value in ticks]
        amounts = [int(value, 16) for value in read(pins['liquidity'], 'amounts(uint256)', identifier, count=2)]
        computed = physical_amounts(slot[0], ticks, liquidity)
        need(owner == int(pins['vault'], 16) and amounts == computed and sum(amounts) > 0,
             'Actual physical principal differs from independent L/tick/sqrt math')
        key = read(pins['position_manager'], 'getPoolAndPositionInfo(uint256)', identifier, count=6)
        need([int(value,16) for value in key[:5]] == [0, int(pins['zzz'],16), 10020, 200, 0], 'Actual physical pool key')
        legs.append({'id': identifier, 'liquidity': liquidity, 'ticks': ticks, 'amounts': amounts,
                     'owner': pins['vault'], 'position_info': key[5]})
    portfolio = [int(value,16) for value in read(pins['liquidity'], 'portfolioAmounts(uint256)', main, count=2)]
    need(portfolio == [sum(row['amounts'][i] for row in legs) for i in (0,1)], 'Both physical legs sum to actual portfolio')
    need(legs[0]['ticks'][0] <= legs[1]['ticks'][0] < legs[1]['ticks'][1] <= legs[0]['ticks'][1],
         'Residual remains contained by the unchanged main geometry')
    return {'main': legs[0], 'residual': legs[1], 'group': group, 'slot0': slot,
            'portfolio_amounts': portfolio, 'supply': number(read, pins['vault'], 'bucketTotalShares(uint256)', f.bucket)}


def enrollment_bitmap(f, assets, royalty, growth, block, m):
    """Read the actual NEW source layout and all260 storage words, not a dump."""
    f.artifacts.check_sources()
    need(f.artifacts.profile == 'activation-bitmap-20261202', 'Exact admitted bitmap source profile')
    layout = f.artifacts.contract('ZZZRoyaltyRewards')[1]['storageLayout']
    root = next(row for row in layout['storage'] if row['label'] == 'enrollment')
    mapping = layout['types'][root['type']]
    need(mapping['encoding'] == 'mapping' and layout['types'][mapping['key']]['label'] == 'address', 'Exact enrollment mapping key')
    record = layout['types'][mapping['value']]
    members = {row['label']: row for row in record['members']}
    need(set(members) == {'roundsAt','ends'}, 'Exact current cohort members')
    rounds = layout['types'][members['roundsAt']['type']]
    ends = layout['types'][members['ends']['type']]
    need(int(members['roundsAt']['slot']) == 0 and int(members['roundsAt']['offset']) == 0 and
         rounds['encoding'] == 'mapping' and rounds['label'] == 'mapping(uint256 => uint256)' and
         layout['types'][rounds['key']]['numberOfBytes'] == layout['types'][rounds['value']]['numberOfBytes'] == '32' and
         int(members['ends']['slot']) == 1 and int(members['ends']['offset']) == 0 and
         ends['encoding'] == 'inplace' and ends['label'] == 'uint256[4]' and ends['numberOfBytes'] == '128' and
         layout['types'][ends['base']]['label'] == 'uint256', 'Exact full-width rounds and four-word bitmap layout')
    mapping_slot = int(root['slot'])
    rows = []
    for index, asset in enumerate(assets):
        base = int.from_bytes(m.keccak256(int(asset,16).to_bytes(32,'big') + mapping_slot.to_bytes(32,'big')), 'big')
        raw = [f.rpc.call('eth_getStorageAt', [royalty, hex((base+1+word) % 2**256), block]) for word in range(4)]
        need(all(isinstance(value,str) and re.fullmatch(r'0x[0-9a-fA-F]{64}', value) for value in raw), 'Exact actual bitmap storage words')
        words = [int(value,16) for value in raw]
        need(words[3] >> 232 == 0, 'Unused bitmap bits1000 through1023 remain zero')
        highest = 1000 if growth else 999
        first = 1 if index == 0 else 8
        boundaries = [bit+1 for bit in range(1000) if words[bit>>8] & (1 << (bit&255))]
        need(boundaries == list(range(first,highest+1)), 'Actual dense exact late-admission enrollment boundaries')
        rows.append({'asset': asset, 'mapping_base': hex(base), 'actual_bitmap_words': raw,
                     'first_end': first, 'highest_end': highest, 'boundary_count': len(boundaries),
                     'end1000_present_before_case': growth, 'unused_high24bits_zero': True})
    return {'verified': True, 'normal_build': f.artifacts.profile, 'mapping_slot': mapping_slot,
            'bitmap_offset': 1, 'words_per_currency': 4, 'actual_storage_reads': 260,
            'full_uint256_round_mapping_retained': True, 'end_minus_one_bit_indexing': True,
            'authenticated_normal_compiler_layout': True, 'assets': rows, 'full_state_export_used': False}


def capture(f, case):
    m = tools()
    pins = addresses(f, case)
    need(case['sender'] == ENTRANT and case['destination'] == pins['entry'] and type(case['growth']) is bool,
         'Exact real entrant and direct Entry case')
    args = [int(value,16) for value in m.decode_words('0x'+case['data'][10:])]
    need(case['data'].startswith(m.selector(m.EXECUTE_DIRECT_V3)) and len(args) == 9 and
         args[0] == case['nft_id'] and args[1] == int(type(f).restore.__globals__['N'].POOL,16) and
         args[2] in (0,int(pins['zzz'],16)) and args[3] > 0 and args[4] > 0 and
         args[6] == int(case['growth']) and args[7] == 300 and args[8] != 0 and
         case['value'] == (args[3] if args[2] == 0 else 0), 'Exact source/growth/reviewed Entry inputs')
    anchor = f.head()
    need(anchor == case['anchor'], 'Case captured prestate header changed')
    read = read_at(f, anchor['number'])
    royalty = pins['royalties']
    growth = case['growth']
    expected_count, expected_weight = (1000,1500) if growth else (999,1499)
    need(number(read, royalty, 'ROYALTY_ALLOCATION_VERSION()') == 2 and
         number(read, royalty, 'assetCount()') == 65 and number(read, royalty, 'assetCapacity()') == 64 and
         number(read, pins['protocol_policy'], 'royaltyBalanceGas()') == 50_000 and
         number(read, pins['protocol_policy'], 'royaltySyncGas()') == 1_000_000, 'Exact royalty version/capacity/call caps')
    assets = ['0x'+read(royalty, 'assets(uint256)', i, count=1)[0][-40:] for i in range(65)]
    need(assets[0] == ZERO and len(set(assets)) == 65, 'All65 exact currency identities')
    rows = []
    expected = {'eligibleCount': expected_count, 'eligibleWeight': expected_weight, 'accounted': 2996,
                'liabilities': 2996 if growth else 0, 'openingPool': 0 if growth else 2996,
                'orphaned': 0, 'allocationCursor': 1497 if growth else 0}
    for index, asset in enumerate(assets):
        money = {key: number(read, royalty, key+'(address)', asset) for key in expected}
        need(money == expected, 'Exact actual opening/growth old-cohort accounting')
        balance = int(f.rpc.call('eth_getBalance', [royalty, anchor['number']]),16) if index == 0 else number(read, asset, 'balanceOf(address)', royalty)
        need(balance == 2996 and number(read, royalty, 'claimable(uint256,address)', case['nft_id'], asset) == 0,
             'Every unit backed and entrant owns no old royalties')
        row = {'asset': asset, **money, 'actual_raw_balance': balance, 'entrant_claimable_before': 0}
        if index:
            bad = '0x'+read(asset, 'failingReader()', count=1)[0][-40:]
            slow = '0x'+read(asset, 'slowReader()', count=1)[0][-40:]
            need(bad == ZERO and slow == royalty, 'All64 exact controlled slow-success currencies')
            row.update(failing_reader=bad, slow_reader=slow)
        rows.append(row)
    book = physical(f, pins, read, '0x'+m.decode_words('0x'+case['data'][10:])[1])
    fees = []
    for asset in (ZERO, pins['zzz']):
        compound = number(read, pins['fees'], 'compoundBalance(uint256,address)', f.bucket, asset)
        liability = number(read, pins['rewards'], 'liabilities(address)', asset)
        fees.append({'asset': asset, **m.compound_prestate(compound, liability, growth)})
    bitmap = enrollment_bitmap(f, assets, royalty, growth, anchor['number'], m)
    need(f.head() == anchor, 'Prestate changed while reading financial context')
    return {'schema': 1, 'anchor': anchor, 'pins': pins, 'physical': book,
            'royalty': {'currencies': rows, 'growth': growth, 'opening': not growth, 'fault_count': 0,
                        'slow_successful_reads': not growth, 'eligible_count_all_assets': expected_count,
                        'eligible_weight_all_assets': expected_weight, 'read_cap': 50_000,
                        'all65_currencies_verified': True},
            'assets': assets, 'fee_categories': fees, 'helper_pins': PINS,
            'enrollment_storage_proof': bitmap,
            'target_shares_before': number(read, pins['vault'], 'sharesOf(uint256)', case['nft_id']),
            'checker_sha256': sha(__file__)}


def residual_final(trace, case, prestate, post):
    m = tools()
    from frontend_api.activation_trace import NAV_PRICING
    from zzz_ops.physical_portfolio import physical_amounts
    pins = prestate['pins']
    residual = prestate['physical']['residual']
    before_main = prestate['physical']['main']
    need(post['main']['id'] == before_main['id'] and post['main']['ticks'] == before_main['ticks'] and
         post['main']['liquidity'] > before_main['liquidity'] and post['residual'] == {**residual, 'amounts': post['residual']['amounts']},
         'Main increased while exact residual ID/L/ticks/custody remained')
    nav_selector = m.selector(NAV_PRICING)
    vaults = [frame for frame in m.frames(trace) if frame.get('to','').lower() == pins['vault'] and
              any(child.get('to','').lower() == pins['budget'] and child.get('input','').startswith(nav_selector)
                  for child in frame.get('calls', []))]
    need(len(vaults) == 1, 'One exact contribution Vault path')
    navs = [row for row in vaults[0]['calls'] if row.get('from','').lower() == pins['vault'] and
            row.get('to','').lower() == pins['budget'] and row.get('input','').startswith(nav_selector)]
    need(len(navs) == 3, 'Three ordered real contribution NAV phases')
    final = list(m.frames(navs[-1]))
    def observations(target, signature, arguments):
        data = m.selector(signature)+''.join(f'{int(value,16) if isinstance(value,str) else value:064x}' for value in arguments)
        rows = [row for row in final if row.get('to','').lower() == target and row.get('input','').lower() == data]
        need(rows and all(not row.get('error') for row in rows), 'Required successful final NAV physical read')
        return [[int(value,16) for value in m.decode_words(row['output'])] for row in rows]
    liquidity = observations(pins['position_manager'], 'getPositionLiquidity(uint256)', [residual['id']])
    need(all(row == [residual['liquidity']] for row in liquidity), 'Final NAV authenticates unchanged residual liquidity')
    slots = observations(pins['state_view'], 'getSlot0(bytes32)', ['0x'+m.decode_words('0x'+case['data'][10:])[1]])
    need(all(row == post['slot0'] for row in slots), 'Final trace spot equals actual post-receipt spot')
    expected = physical_amounts(post['slot0'][0], residual['ticks'], residual['liquidity'])
    principals = observations(pins['balancing_router'], 'principalAmounts(uint256)', [residual['id']])
    need(all(row == expected for row in principals) and post['residual']['amounts'] == expected,
         'Final NAV includes actual repriced residual principal independently')
    return {'verified': True, 'same_residual_id': residual['id'], 'same_residual_liquidity': residual['liquidity'],
            'same_residual_ticks_and_custody': True, 'before_principal': residual['amounts'], 'final_principal': expected,
            'principal_unchanged_assumed': False, 'actual_final_sqrtPriceX96': post['slot0'][0],
            'final_NAV_residual_liquidity_reads': len(liquidity), 'final_NAV_residual_principal_reads': len(principals),
            'independent_exact_L_tick_sqrt_math': True, 'same_pool_swap_and_reference_fixture': True}


def verify(f, case, tx, trace, prestate):
    m = tools()
    need(sha(__file__) == prestate['checker_sha256'] and prestate['helper_pins'] == PINS, 'Financial checker changed after capture')
    pins = addresses(f, case)
    need(pins == prestate['pins'], 'Actual graph pins changed')
    anchor = prestate['anchor']
    need(f.rpc.call('eth_getBlockByNumber', [anchor['number'], False]) == anchor, 'Canonical captured pre-header changed')
    submitted, receipt = tx['submitted'], tx['receipt']
    estimate = tx['estimate']
    need(type(estimate) is int and tx['padding_bps'] == 2000 and tx['cap'] == CAP and
         tx['padded_gas'] == (estimate*120+99)//100 and 21_000 <= estimate <= tx['padded_gas'] <= CAP and
         int(submitted['gas'],16) == tx['padded_gas'], 'Exact cold estimate/full20%/32M envelope')
    need(submitted['from'] == ENTRANT and submitted['to'] == pins['entry'] and submitted['data'] == case['data'] and
         int(submitted['value'],16) == case['value'] and int(receipt['status'],16) == 1 and
         int(receipt['blockNumber'],16) == int(anchor['number'],16)+1 and
         int(receipt['gasUsed'],16) <= tx['padded_gas'], 'Actual single included successful Entry')
    actual = tx['transaction']
    need(actual['from'].lower() == ENTRANT and actual['to'].lower() == pins['entry'] and
         actual['input'] == case['data'] and actual['nonce'] == submitted['nonce'] and
         int(actual['gas'],16) == tx['padded_gas'] and int(actual['value'],16) == case['value'], 'Actual included envelope matches')
    post_header = f.rpc.call('eth_getBlockByNumber', [receipt['blockNumber'], False])
    need(post_header['hash'] == receipt['blockHash'] and f.head()['hash'] == post_header['hash'],
         'Actual receipt is the unchanged current canonical poststate')
    normalized_case = {**case, 'pins': pins}
    measured = m.measure_trace(trace, submitted, normalized_case, read_at(f, anchor['number']),
                               captured_shared=(f.bucket, prestate['physical']['group']))
    royalty = m.royalty_trace(trace, normalized_case, pins['royalties'], prestate['assets'], prestate['royalty'])
    # Bind financial logs from the pre-call trace to the actual included receipt.
    # Execution-context metadata may legitimately include the next block's time;
    # compare the exact monetary/allocation events rather than unrelated metadata.
    tags = {m.SHARES, m.topic('SourceContributed(address,uint256,bytes32,address,uint256,uint256,address,uint256,bool)'),
            m.topic('RoyaltiesAllocated(address,uint256,uint256,uint256,uint256,uint256)'),
            m.topic('Activated(uint256,uint256)'), m.topic('RoyaltyAssetDeferred(uint256,address)')}
    def monetary(logs):
        return Counter((row['address'].lower(),tuple(row['topics']),row['data']) for row in logs
                       if row.get('topics') and row['topics'][0] in tags)
    trace_logs = [row for frame in m.frames(trace) for row in frame.get('logs',[])]
    need(monetary(trace_logs) == monetary(receipt['logs']), 'Actual monetary receipt differs from exact padded trace')
    post = physical(f, pins, read_at(f, receipt['blockNumber']), '0x'+m.decode_words('0x'+case['data'][10:])[1])
    residual = residual_final(trace, normalized_case, prestate, post)
    need(post['supply'] == prestate['physical']['supply'] + measured['measurement']['shares_added_raw'],
         'Actual post share supply matches independent marginal issuance')
    need(post['main']['liquidity'] - prestate['physical']['main']['liquidity'] == measured['measurement']['lp_liquidity_added_raw'] and
         number(read_at(f,receipt['blockNumber']), pins['vault'], 'sharesOf(uint256)', case['nft_id']) ==
         prestate['target_shares_before'] + measured['measurement']['shares_added_raw'],
         'Actual main liquidity and entrant shares match the exact marginal trace')
    need(all(sha(ROOT/name) == digest for name,digest in PINS.items()), 'Retained helper source changed during verification')
    need(f.head() == post_header, 'Actual poststate changed during financial verification')
    return {'schema': 1, 'verified': True, 'case': case['label'], 'sender': ENTRANT,
            'contribution_financial_trace': measured, 'royalty_financial_trace': royalty,
            'residual_financial_trace': residual, 'pre_actual_physical': prestate['physical'],
            'post_actual_physical': post, 'pre_royalty_workload': prestate['royalty'],
            'enrollment_storage_proof': prestate['enrollment_storage_proof'],
            'actual_monetary_receipt_matches_padded_trace': True, 'actual_receipt_gas': int(receipt['gasUsed'],16),
            'cold_estimate': estimate, 'full20_padded_gas': tx['padded_gas'], 'cap': CAP,
            'helper_source_pins': PINS, 'checker_sha256': sha(__file__),
            'whole1000_NFT_claimable_rights_verified_here': False,
            'holder_claim_transactions_proved': False, 'production_approved': False, 'public_transactions': 0}
