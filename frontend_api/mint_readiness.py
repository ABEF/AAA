"""Read-only reveal/drain status, not approval to replace contracts or move LP."""
from frontend_api.service import ProjectionError, _bool


def sale_window(projection, header, block):
    """Fresh stored sale controls only; no token balance, price or sync calls."""
    p = projection
    schema = getattr(getattr(p, 'royalty_reporting', None), 'schema', 0)
    if schema not in (4, 5):
        return None
    if (p._addr('nft', 'royaltyRewards()', block=block) != p.contracts['royalties'].address or
            p._uint('royalties', 'ROYALTY_SETTLEMENT_VERSION()', block=block) != schema-1):
        raise ProjectionError('Mint sale ledger differs from reviewed bindings')
    end = p._uint('royalties', 'mintEnd()', block=block)
    timestamp = header['timestamp']
    if end >= 2**64 or type(timestamp) is not int or timestamp < 0:
        raise ProjectionError('Invalid mint sale window timestamp')
    available = end != 0 and timestamp <= end
    result = {'configured':bool(end), 'mint_end':end or None,
              'available':available, 'status':'open' if available else 'closed' if end else 'unconfigured'}
    if schema == 5:
        revision = p._uint('royalties', 'mintEndRevision()', block=block)
        if revision >= 2**64 or (available and revision == 0) or (end == 0 and revision != 0):
            raise ProjectionError('Invalid mint sale window revision')
        result['mint_end_revision'] = revision
    return result


def inspect(projection):
    p = projection
    header, head, block = p._snapshot()
    lifecycle = p._verify_deployment(block, allow_locked=True)
    if lifecycle['state_code'] in (2, 4):
        raise ProjectionError('Importing/cancelled NFT inventory is not canonical readiness')
    nft = p.contracts['nft'].address
    minted = p._uint('nft', 'mintedCount()', block=block)
    if getattr(p, 'mint_integration_version', 1) == 3:
        from frontend_api.fixed_artwork import readiness
        return readiness(p, header, head, block, lifecycle, minted)
    next_ordinal = p._uint('nft', 'nextToFinalize()', block=block)
    remaining = p._uint('nft', 'remainingToReveal()', block=block)
    if not 0 <= minted <= 1000 or not 1 <= next_ordinal <= minted+1 or remaining != 1001-next_ordinal:
        raise ProjectionError('Inconsistent reveal inventory')
    quotas = [p._uint('nft', 'rarityRemaining(uint256)', i, block=block) for i in range(3)]
    if sum(quotas) != remaining or any(n > cap for n, cap in zip(quotas, (600, 300, 100))):
        raise ProjectionError('Inconsistent remaining rarity quotas')
    configured = _bool(p._call(nft, 'randomnessConfigured()', block=block)[0])
    mint_paused = _bool(p._call(nft, 'mintPaused()', block=block)[0])
    if not configured:
        raise ProjectionError('Sealed NFT randomness is not configured')
    coordinator = p._addr('nft', 'randomnessCoordinator()', block=block)
    pending = minted-next_ordinal+1
    oldest = None
    if pending:
        identifier = p._uint('nft', 'tokenAtOrdinal(uint256)', next_ordinal, block=block)
        if (p._uint('nft', 'mintOrdinalOf(uint256)', identifier, block=block) != next_ordinal or
                _bool(p._call(nft, 'traitsReady(uint256)', identifier, block=block)[0])):
            raise ProjectionError('Pending ordinal identity is inconsistent')
        request_id = p._uint('nft', 'requestOf(uint256)', identifier, block=block)
        epoch = p._uint('nft', 'requestEpochOf(uint256)', identifier, block=block)
        record = p._call(nft, 'canonicalRandomness(uint256)', identifier, block=block, words=5)
        if int(record[0], 16) != identifier or not _bool(record[3]) or request_id == 0:
            raise ProjectionError('Pending randomness provenance is inconsistent')
        fulfilled = _bool(record[4])
        oldest = {'token_id': str(identifier), 'mint_ordinal': next_ordinal,
                  'request_id': str(request_id), 'request_epoch': str(epoch),
                  'state': 'awaiting_finalization' if fulfilled else 'awaiting_randomness'}
    window = sale_window(p, header, block)
    p._finish(header)
    remaining_supply = 1000 - minted
    result = {'schema': 2, 'chain_id': p.chain, 'lifecycle': lifecycle,
            'nft': nft, 'coordinator': coordinator, 'minted': minted,
            'remaining_mint_supply': remaining_supply,
            'revealed': next_ordinal-1, 'unfinished_draws': pending, 'oldest_unfinished': oldest,
            'mint_paused': mint_paused,
            'new_minting_stopped': remaining_supply == 0 or mint_paused or not lifecycle['new_economic_work_available_by_lifecycle'] or
                (window is not None and not window['available']),
            'new_minting_stopped_by_supply': remaining_supply == 0,
            'new_minting_stopped_by_lifecycle': not lifecycle['new_economic_work_available_by_lifecycle'],
            'collection_replacement_reveal_condition_met': pending == 0,
            'other_handoff_requirements_verified': False,
            'provider_funding_verified': False, 'provider_liveness_verified': False,
            'pending_since': None,
            'scope': 'Unfinished draws include fulfilled requests awaiting ordered finalization. '
                     'A single snapshot does not measure delay or qualify provider funding. '
                     'This reveal gate applies to collection-contract replacement, not ordinary LP pool migration.',
            'provenance': {'block_number': header['number'], 'block_hash': header['hash'],
                           'block_timestamp': header['timestamp'], 'observed_head': head,
                           'configuration_sha256': p.identity}}
    if window is not None:
        result.update(sale_window=window, new_minting_stopped_by_sale_window=not window['available'])
    return result
