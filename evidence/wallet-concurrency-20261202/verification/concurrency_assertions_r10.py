"""Pure finite-fixture reply assertions; no I/O, application imports or RPC.

The caller authenticates the C859 reference and current context independently.
This module compares results; it never manufactures a response or authority.
"""
import hashlib
import json
import re

GENERATION = 'b00db552d176b0e91401bafddb95e3f7f13d4f4c6c562d02cc5b6c7cd7eac540'
C859_RESULT = 'f0a9414d79755123cbdeafae651e44d5c568b4113bd65e6378cfb95de26e3b05'
RAW_KEYS = ('lp_individual_raw', 'lp_collective_raw', 'royalties_raw')


def require(value, reason):
    if not value:
        raise ValueError(reason)


def _integer(value, *, maximum=2**256):
    require(type(value) is int and 0 <= value < maximum, 'invalid exact integer')
    return value


def _decimal(value):
    require(type(value) is str and re.fullmatch(r'0|[1-9][0-9]{0,154}', value) is not None,
            'invalid exact raw decimal')
    require(int(value) < 2**512, 'raw decimal overflow')
    return value


def _address(value):
    require(type(value) is str and re.fullmatch(r'0x[0-9a-f]{40}', value) is not None,
            'invalid canonical address')
    return value


def _digest(value):
    require(type(value) is str and re.fullmatch(r'[0-9a-f]{64}', value) is not None,
            'invalid digest')
    return value


def check_window_membership(old_timestamp, new_timestamp, retained_event_timestamps):
    """Conservative proof: no retained event crosses the moving 24-hour cutoff.

    Caller must supply the complete bounded timestamp set from authenticated raw
    indexed history, including prefix events. Empty/new headers supply no events.
    Completeness is established by that caller, not by a passed boolean here.
    """
    old = _integer(old_timestamp, maximum=2**63)
    new = _integer(new_timestamp, maximum=2**63)
    require(new >= old, 'time moved backwards')
    require(type(retained_event_timestamps) in (tuple, list) and
            0 < len(retained_event_timestamps) <= 1000000, 'bounded complete timestamp input required')
    for timestamp in retained_event_timestamps:
        value = _integer(timestamp, maximum=2**63)
        require(value <= old, 'reference does not cover a later event')
        require((old - 86400 < value <= old) == (new - 86400 < value <= new),
                '24-hour event membership changed; reference cannot be reused')
    return {'complete': True, 'timestamp_values_checked': len(retained_event_timestamps),
            'full_window_seconds': 86400, 'event_window_membership_unchanged': True}


def _prepare(context, reference):
    require(type(context) is dict and type(reference) is dict, 'typed authenticated context required')
    _digest(context['source_generation_sha256'])
    require(reference['source_generation_sha256'] == GENERATION and
            reference['complete'] is True and reference['actual_full_result_sha256'] == C859_RESULT,
            'C859 source reference differs')
    owner = _address(context['owner'])
    nft = _address(context['nft_contract'])
    _integer(context['chain_id'], maximum=2**63)
    _integer(context['block_number'], maximum=2**63)
    _integer(context['block_timestamp'], maximum=2**63)
    require(0 < _integer(context['confirmations'], maximum=129), 'invalid confirmation policy')
    require(type(context['block_hash']) is str and re.fullmatch(r'0x[0-9a-f]{64}', context['block_hash']),
            'current block hash differs')
    _digest(context['configuration_sha256'])
    require(type(context['token_ids']) in (list, tuple) and len(context['token_ids']) == 1000,
            'maximum fixture inventory required')
    ids = list(context['token_ids'])
    require(all(type(value) is str and value == str(int(value)) and 0 < int(value) < 2**256 for value in ids),
            'exact positive NFT IDs required')
    require(ids == sorted(set(ids), key=int) and len(set(ids)) == 1000,
            'complete sorted NFT identity differs')
    digest = hashlib.sha256(','.join(ids).encode('ascii')).hexdigest()
    descriptors = context['reward_assets']
    require(type(descriptors) in (list, tuple) and len(descriptors) == 66, 'all66 descriptor identities required')
    by_address = {}
    for descriptor in descriptors:
        require(type(descriptor) is dict, 'typed descriptor required')
        asset = _address(descriptor['address'])
        require(asset not in by_address, 'duplicate currency identity')
        _integer(descriptor['decimals'], maximum=256)
        require(type(descriptor['symbol']) is str and 0 < len(descriptor['symbol']) <= 32,
                'bounded currency symbol required')
        by_address[asset] = descriptor
    ordered = sorted(by_address)
    table = reference['descriptor_table']
    require(type(table) is list and len(table) == 66, 'reference descriptor table differs')
    for index, asset in enumerate(ordered):
        row = table[index]
        encoded = (json.dumps(by_address[asset], sort_keys=True, separators=(',', ':'), allow_nan=False) + '\n').encode()
        require(type(row) is dict and row.get('index') == index and type(row['index']) is int and
                row['decimals'] == by_address[asset]['decimals'] and
                row['descriptor_sha256'] == hashlib.sha256(encoded).hexdigest(),
                'reference currency descriptor differs')
    for period in ('all_time', 'last_24h'):
        rows = reference['wallet_raw_earnings'][period]
        require(type(rows) is list and len(rows) == 66, 'complete reference raw vector required')
        for index, row in enumerate(rows):
            require(type(row) is list and len(row) == 4 and type(row[0]) is int and row[0] == index,
                    'reference raw vector ordering differs')
            for value in row[1:]:
                _decimal(value)
    _decimal(reference['LP_USD_18'])
    _decimal(reference['claimable_ETH_wei'])
    return owner, nft, ids, digest, ordered, by_address


def _provenance(value, context):
    require(type(value) is dict and
            all(type(value.get(key)) is type(context[key]) and value[key] == context[key]
                for key in ('block_number', 'block_hash', 'block_timestamp', 'configuration_sha256')) and
            value.get('accounting_version') == 7 and type(value['accounting_version']) is int and
            value.get('protocol_finalized') is False and value.get('eip1898_require_canonical') is True and
            value.get('finality') == 'confirmation_depth_only' and
            type(value.get('observed_head')) is int and value['observed_head'] >= context['block_number'] and
            type(value.get('confirmations')) is int and value['confirmations'] == context['confirmations'],
            'reply canonical source context differs')


def _inventory(value, context, owner, nft, ids, digest, *, outer=True):
    require(type(value) is dict and value.get('available') is True and
            (value.get('complete') is True if outer else 'complete' not in value or value['complete'] is True) and
            value.get('schema') == 1 and type(value['schema']) is int and
            value.get('chain_id') == context['chain_id'] and type(value['chain_id']) is int and
            value.get('wallet') == owner and value.get('nft_contract') == nft and
            value.get('count') == 1000 and type(value['count']) is int and
            value.get('token_ids') == ids and value.get('inventory_sha256') == digest,
            'reply complete owner inventory differs')
    _provenance(value.get('provenance'), context)


def check_reply(result, *, kind, asset_offset, context, reference):
    """Compare a fresh normal WorkerPool result to authenticated C859 vectors.

    Caller independently proves current state, no new income, unchanged 24-hour
    membership and current canonical/freshness checks. A successful old vector
    comparison does not provide any of those external proofs by itself.
    """
    owner, nft, ids, digest, ordered, descriptors = _prepare(context, reference)
    _inventory(result, context, owner, nft, ids, digest)
    require(result.get('verified_count') == 1000 and type(result['verified_count']) is int,
            'reply did not verify every NFT')
    history = result.get('history')
    require(type(history) is dict and history.get('available') is True and
            history.get('through_block') == context['block_number'] and
            type(history['through_block']) is int and history.get('block_hash') == context['block_hash'] and
            history.get('minted_count') == 1000 and type(history['minted_count']) is int,
            'reply complete raw history context differs')
    if kind == 'summary':
        require(asset_offset is None and result.get('kind') == 'fixed_block_complete_wallet_summary',
                'summary wire kind differs')
        require(result.get('summary') == {'lp_usd_18': reference['LP_USD_18'],
                'claimable_eth_wei': reference['claimable_ETH_wei']}, 'actual LP or native claimable differs')
        return {'complete': True, 'kind': kind, 'verified_NFTs': 1000,
                'actual_LP_and_native_reference_equal': True, 'inventory_sha256': digest}
    require(kind == 'aggregate' and type(asset_offset) is int and asset_offset in (0, 4, 8),
            'closed aggregate isolation cursor required')
    selected = ordered[asset_offset:asset_offset+4]
    asset_digest = hashlib.sha256(','.join(ordered).encode('ascii')).hexdigest()
    require(result.get('kind') == 'fixed_block_wallet_earnings_page' and result.get('earnings_error') is None,
            'aggregate earnings wire unavailable')
    for value in (result, result.get('earnings')):
        require(type(value) is dict and value.get('asset_offset') == asset_offset and
                type(value['asset_offset']) is int and value.get('asset_chunk_size') == 4 and
                type(value['asset_chunk_size']) is int and value.get('asset_count') == 66 and
                type(value['asset_count']) is int and value.get('asset_ids') == ordered and
                value.get('selected_asset_ids') == selected and value.get('asset_inventory_sha256') == asset_digest and
                value.get('next_asset_offset') == asset_offset + 4,
                'aggregate currency selection leaked or differs')
    earnings = result['earnings']
    _inventory(earnings, context, owner, nft, ids, digest, outer=False)
    require(earnings.get('scope') == 'wallet' and earnings.get('lp_allocation_version') == 1 and
            type(earnings['lp_allocation_version']) is int and
            earnings.get('clock') == 'on-chain processing/allocation time' and
            earnings.get('unprocessed_revenue_included') is False and
            earnings.get('claims_and_conversions_are_income') is False and
            earnings.get('window') == {'after_timestamp_exclusive': max(-1, context['block_timestamp']-86400),
                                      'through_timestamp_inclusive': context['block_timestamp']},
            'complete86400 exact allocation semantics differ')
    for period in ('all_time', 'last_24h'):
        rows = earnings.get(period)
        require(type(rows) is list and len(rows) == 4, 'four complete currency rows required')
        for index, row in enumerate(rows):
            asset = selected[index]
            descriptor = descriptors[asset]
            expected = reference['wallet_raw_earnings'][period][asset_offset + index]
            require(type(row) is dict and row.get('asset') == asset and
                    row.get('symbol') == descriptor['symbol'] and row.get('decimals') == descriptor['decimals'] and
                    type(row['decimals']) is int and
                    [_decimal(row.get(key)) for key in RAW_KEYS] == expected[1:],
                    'aggregate per-currency raw financial vector differs')
    return {'complete': True, 'kind': kind, 'verified_NFTs': 1000, 'asset_offset': asset_offset,
            'currency_count': 4, 'full_window_seconds': 86400,
            'all_time_and_24h_raw_vectors_equal': True, 'inventory_sha256': digest,
            'asset_inventory_sha256': asset_digest}
