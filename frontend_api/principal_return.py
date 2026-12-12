"""Explicit profile4/5 collective return; never reward or earnings income."""
from frontend_api.service import ProjectionError, ZERO, _bool

PHASES = ('operating', 'closing', 'allocating', 'ready')


def _check_allocation(p, block, bucket, custody, ordinal, shares, amounts, ready, cache):
    """Bounded custody5 proof at the same anchor. Cache lives for one request only."""
    if p.custody_version != 5 or not bucket or custody is None:
        raise ProjectionError('Principal settlement lacks verified custody')
    if bucket not in cache:
        if len(cache) >= 4:
            raise ProjectionError('Too many principal settlement buckets')
        row = p._call(p.contracts['principal_exit'].address, 'bucketSettlement(uint256)',
                      bucket, block=block, words=7)
        total, eth, zzz, assigned, allocated_eth, allocated_zzz = (int(word, 16) for word in row[:6])
        gross = (eth, zzz)
        allocated = (allocated_eth, allocated_zzz)
        if (not _bool(row[6]) or not 0 < assigned <= total or ready and assigned != total or
                allocated != tuple(value * assigned // total for value in gross)):
            raise ProjectionError('Inconsistent closed principal settlement')
        cache[bucket] = total, gross, assigned, allocated, {}
    total, gross, assigned, allocated, seen = cache[bucket]
    if total != int(custody['bucket_total_shares_raw']) or ordinal in seen:
        raise ProjectionError('Principal settlement differs from canonical custody or mint order')

    # Migration assigns floor(gross * cumulative / total) minus the previous
    # floor. An arbitrary partial page may lack the preceding ordinals.
    seen[ordinal] = shares, amounts
    covered = sum(s for s, _ in seen.values())
    if (covered > assigned or any(sum(row[i] for _, row in seen.values()) > allocated[i] for i in (0, 1))):
        raise ProjectionError('Selected principal exceeds its settlement')
    for gross_leg, amount in zip(gross, amounts):
        base, remainder = divmod(gross_leg * shares, total)
        if amount != base and (ordinal == 1 or not remainder or amount != base + 1):
            raise ProjectionError('NFT principal allocation differs from its LP shares')
    if covered == assigned:
        previous = 0
        for key in sorted(seen):
            weight, received = seen[key]
            expected = tuple(value * (previous + weight) // total - value * previous // total for value in gross)
            if expected != received:
                raise ProjectionError('NFT principal allocation differs from cumulative mint order')
            previous += weight


def read(p, identifier, status, shares, owner, lifecycle, block, *, bucket, custody, ordinal, settlements=None):
    phase = lifecycle['lp_exit_phase_code']
    if phase >= len(PHASES) or bool(phase) != lifecycle['lp_exit_started']:
        raise ProjectionError('Collective exit phase differs from the irreversible lifecycle')
    zzz = p._addr('principal_exit', 'currentZZZ()', block=block)
    if zzz not in p.assets or zzz == ZERO:
        raise ProjectionError('Fixed principal-return token lacks a reviewed descriptor')
    row = p._call(p.contracts['principal_exit'].address, 'principalOf(uint256)', identifier, block=block, words=4)
    eth, token = int(row[0], 16), int(row[1], 16)
    allocated, paid = _bool(row[2]), _bool(row[3])
    # Cumulative rounding can allocate zero. Migration skips those rows without paying them.
    if ((not allocated and (eth or token or paid)) or (phase < 2 and allocated) or
            (phase == 3 and not allocated) or (paid and (phase != 3 or not (eth or token))) or
            (shares == 0 and (eth or token)) or (status == 5 and phase == 0) or
            (phase >= 2 and shares != 0 and status != 5)):
        raise ProjectionError('Inconsistent NFT principal-return accounting')
    ready = phase == 3
    if p.accounting_version == 7 and allocated and shares:
        _check_allocation(p, block, bucket, custody, ordinal, shares, (eth, token), ready,
                          {} if settlements is None else settlements)
    remaining = (0, 0) if paid else (eth, token)
    if ready:
        raw = p._call(p.contracts['principal_exit'].address, 'claimablePrincipal(uint256)', identifier,
                      block=block, words=2)
        if tuple(int(x, 16) for x in raw) != remaining:
            raise ProjectionError('Principal claim view differs from the allocation ledger')
    return {'available': True, 'phase': PHASES[phase], 'phase_code': phase,
            'allocated': allocated, 'paid': paid, 'beneficiary': owner,
            'holder_claim_available_by_lifecycle': ready and not paid and bool(eth or token),
            'automatic_payout_available_by_lifecycle': ready and not paid and bool(eth or token),
            'assets': [dict(asset=asset, symbol=p.assets[asset].symbol, decimals=p.assets[asset].decimals,
                            allocated_raw=str(amount) if allocated else None,
                            remaining_raw=str(owed) if allocated else None,
                            claimable_raw=str(owed) if ready else None)
                       for asset, amount, owed in ((ZERO, eth, remaining[0]), (zzz, token, remaining[1]))],
            'scope': 'Principal returned by the governance-triggered collective exit. '
                     'Separate from LP fees, royalties, earnings and reward claims. '
                     'Unpaid rights follow current NFT ownership; payout success is not guaranteed by a read.'}
