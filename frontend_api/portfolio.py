"""Bounded wallet totals at one canonical snapshot, independent of card pagination.

Clients must collect every ordered chunk of this inventory before displaying a
total. No rolling latest-state sum, balance cache, signing or partial total.
"""
import hashlib
from frontend_api.service import ProjectionError, ZERO, _bool, selected_header
from frontend_api.fixed_artwork import expected, provenance as artwork_provenance, verify_id
from frontend_api.history import HistoryError
from frontend_api.custody import read as read_custody
from zzz_ops.abi import address
from zzz_ops.errors import RpcError, WorkLimit

CHUNK_SIZE=16


def _reviewed_history(p):
    engine=getattr(p,'earnings_history',None)
    return (engine if p.accounting_version==7 and getattr(p,'wallet_read_batch',0)==1 and
            getattr(p,'lineage',None) is None and engine is not None and
            getattr(engine,'checkpoint',None) is not None else None)


def read(p, wallet_address, block_number, offset, *, include_history=False):
    if _reviewed_history(p) is not None:
        from frontend_api.canonical_cache import scope
        # A standalone summary has the same request-local static proof scope
        # as its wallet_view caller. This opens no budget and retains no state.
        with scope(p):
            return _read(p,wallet_address,block_number,offset,include_history=include_history)
    return _read(p,wallet_address,block_number,offset,include_history=include_history)


def _summary_assets(p, block, header):
    """Use the same pinned opening gate as NFT cards, once per summary."""
    fixed = getattr(p, 'mint_integration_version', 1) == 3
    if fixed:
        from frontend_api.wallet_rpc_batch import prime_stage
        prime_stage(p, block, 'summary_admission')
    lp, royalties = p._admitted(block, asset_health={})
    state = _new_totals(lp, royalties)
    if fixed:
        try:
            state['royalties_open'] = p.royalty_reporting.opening(block, header['timestamp'])['claims_open']
        except (WorkLimit, ProjectionError):
            raise
        except RpcError:
            # Missing gate evidence invalidates the combined native total.
            # Continue checking LP and both actual native getters on every ID.
            state['eth_ok'] = False
    return state, lp, royalties


def _new_totals(lp,royalties):
    native=ZERO in lp and ZERO in royalties
    return dict(total_lp=0,total_eth=0,lp_ok=True,eth_ok=native,eth_admitted=native,
                verified_buckets=set(),custody_buckets={},custody_shares={})


def _accumulate(p,wallet,selected,block,life,state,*,history=None,minted_count=None):
    """Original per-NFT summary proofs; full summaries retain one global book."""
    total_lp=state['total_lp'];total_eth=state['total_eth']
    lp_ok=state['lp_ok'];eth_ok=state['eth_ok']
    verified_buckets=state['verified_buckets']
    custody_buckets=state['custody_buckets'];custody_shares=state['custody_shares']
    for identifier in selected:
        if p._addr('nft','ownerOf(uint256)',identifier,block=block)!=wallet:
            raise HistoryError('Wallet ownership differs from indexed snapshot')
        fixed = getattr(p, 'mint_integration_version', 1) == 3
        if history is not None or fixed:
            ordinal=p._uint('nft','mintOrdinalOf(uint256)',identifier,block=block)
            limit = history.provenance['minted_count'] if history is not None else minted_count
            if (not 0 < ordinal <= limit <= 1000 or
                    p._uint('nft','tokenAtOrdinal(uint256)',ordinal,block=block)!=identifier):
                raise HistoryError('Wallet NFT ordinal differs from canonical mint history')
            if fixed:
                verify_id(life, identifier, ordinal, limit)
        # In the fixed current ledger, weight zero means this NFT has never
        # activated; eligibility is permanent. Read actual views anyway so an
        # unavailable or contradictory response is never replaced with zero.
        inactive=False
        if p.accounting_version in (3,4,5,6,7):
            weight=p._uint('royalties','weightOf(uint256)',identifier,block=block)
            if weight>3:raise ProjectionError('Wallet NFT royalty weight exceeds the reviewed bound')
            if fixed and weight:
                if weight != expected(ordinal)[0] + 1:
                    raise ProjectionError('Wallet royalty weight differs from fixed artwork')
            inactive=weight==0
        status=None
        if p.accounting_version in (3,4,5,6,7):
            status=p._uint('vault','nftStatus(uint256)',identifier,block=block)
            limit=6 if p.accounting_version in (4,5,6,7) else 5
            if type(status) is not int or not 1<=status<limit:
                raise ProjectionError('Wallet NFT has unsupported canonical custody')
            if (status==p.dormant_status)!=inactive:
                raise ProjectionError('Wallet custody and royalty eligibility disagree')
        exited = p.accounting_version in (4,5,6,7) and status == 5
        if p.accounting_version in (3,4,5,6,7):
            bucket=p._uint('vault','nftBucket(uint256)',identifier,block=block)
            shares=p._uint('vault','sharesOf(uint256)',identifier,block=block)
            if (shares>0)!=(bucket>0) or inactive!=(shares==0):
                raise ProjectionError('Wallet custody and shares disagree')
            if fixed and ((exited and not life['lp_exit_started']) or
                          (life['lp_exit_phase_code'] >= 2 and shares and not exited)):
                raise ProjectionError('Wallet custody contradicts the collective exit phase')
            custody = read_custody(p,status,bucket,shares,block,cache=custody_buckets,totals=custody_shares)
        if p.accounting_version in (5,6,7) and status == 1:
            if bucket not in verified_buckets:
                from frontend_api.portfolio_v5 import read_bucket as read_v5
                from frontend_api.portfolio_v6 import read_bucket as read_v6
                from frontend_api.portfolio_v7 import read_bucket as read_v7
                read_bucket = read_v7 if p.accounting_version==7 else read_v6 if p.accounting_version==6 else read_v5
                from frontend_api.wallet_rpc_batch import prime_stage
                prime_stage(p, block, 'physical', (bucket, custody))
                read_bucket(p,bucket,block);verified_buckets.add(bucket)
        # Keep each metric independent: unreadable LP never becomes a zero sum.
        try:
            value=p._call(p.contracts['nft'].address,'currentLPValue(uint256)',identifier,block=block,words=2)
            available=_bool(value[0]);amount=int(value[1],16)
            if not available and amount:raise ProjectionError('Unavailable LP contains a value')
            if inactive and available and amount:raise ProjectionError('Inactive NFT has attached LP value')
            if status is not None and status not in (1,p.dormant_status) and not exited and available:
                raise ProjectionError('Wallet custody cannot report an active LP valuation')
            if status is not None and status==p.dormant_status and (not available or amount):
                raise ProjectionError('Dormant wallet NFT must have verified zero LP')
            if exited and (not available or amount or not life['lp_exit_started']):
                raise ProjectionError('Exited NFT must have verified zero remaining LP')
            lp_ok=lp_ok and available;total_lp+=amount
        except (WorkLimit,ProjectionError):raise
        except RpcError:lp_ok=False
        if state['eth_admitted']:
            # A prior unavailable metric must not conceal a later contradiction.
            # Consume BOTH actual native getters for EVERY current holding.
            amount=0
            for role in ('rewards','royalties'):
                try:
                    value=p._uint(role,'claimable(uint256,address)',identifier,ZERO,block=block)
                    if inactive and value:
                        raise ProjectionError('Inactive NFT has native reward entitlement')
                    if role == 'royalties' and value and state.get('royalties_open') is False:
                        raise ProjectionError('Locked royalty window reports spendable rewards')
                    amount+=value
                except (WorkLimit,ProjectionError):raise
                except RpcError:eth_ok=False
            total_eth+=amount
    state.update(total_lp=total_lp,total_eth=total_eth,lp_ok=lp_ok,eth_ok=eth_ok)


def _read(p, wallet_address, block_number, offset, *, include_history=False):
    wallet=address(wallet_address)
    if type(include_history) is not bool:
        raise ValueError('Invalid wallet summary history selection')
    if type(block_number) is not int or type(offset) is not int or not 0<=offset<1000 or offset%CHUNK_SIZE:
        raise ValueError('Invalid wallet summary cursor')
    if p.history is None:raise HistoryError('Complete indexed ownership is required')
    safe,head,_=p._snapshot()
    if not p.start<=block_number<=safe['number']:raise ProjectionError('Summary block is not confirmed')
    header=selected_header(p, safe, block_number)
    block={'blockHash':header['hash'],'requireCanonical':True}
    life=p._verify_deployment(block)
    # Currency failure must not fabricate a total, nor block unrelated ETH reads.
    state, lp, royalties = _summary_assets(p, block, header)
    engine=_reviewed_history(p)
    # The admitted checkpoint's compact history carries ownership and payout
    # history only. Its original creation, canonical anchor and suffix checks
    # still execute in engine.history_snapshot -> p._history_snapshot.
    history=(engine.history_snapshot(p,header,block,lp,royalties) if engine is not None
             else p._history_snapshot(header,block,lp,royalties))
    ids=sorted(i for i,owner in history.owners.items() if owner==wallet)
    count=p._uint('nft','balanceOf(address)',wallet,block=block)
    if count!=len(ids) or count>1000:raise HistoryError('Wallet inventory differs from canonical balance')
    if offset>=count and not (offset==0 and count==0):raise ValueError('Cursor is outside wallet inventory')
    selected=ids[offset:offset+CHUNK_SIZE]
    if engine is not None and selected:
        from frontend_api.read_batch import prefetch_accounts
        prefetch_accounts(p,block,selected,lp,[ZERO] if ZERO in royalties else [])
    _accumulate(p,wallet,selected,block,life,state,minted_count=len(history.owners))
    total_lp=state['total_lp'];total_eth=state['total_eth']
    lp_ok=state['lp_ok'];eth_ok=state['eth_ok']
    if engine is not None:
        engine.finish_checkpoint()
    p._finish(header)
    digest=hashlib.sha256(','.join(map(str,ids)).encode('ascii')).hexdigest()
    result=dict(schema=1,chain_id=p.chain,wallet=wallet,nft_contract=p.contracts['nft'].address,
        inventory_sha256=digest,count=count,offset=offset,token_ids=list(map(str,selected)),
        next_offset=offset+len(selected) if offset+len(selected)<count else None,chunk_size=CHUNK_SIZE,
        lp_usd_18=str(total_lp) if lp_ok else None,claimable_eth_wei=str(total_eth) if eth_ok else None,
        lifecycle=life,provenance=dict(block_number=header['number'],block_hash=header['hash'],
            block_timestamp=header['timestamp'],observed_head=head,confirmations=p.confirmations,
            configuration_sha256=p.identity,finality='confirmation_depth_only',**artwork_provenance(p)),
        scope='Chunk only. Sum all chunks of the same inventory and block before displaying wallet totals. '
              'ETH is funded LP plus royalties; unconverted source currencies and historical earnings are excluded.')
    if include_history:
        result['history']=dict(history.provenance)
    return result


def complete_engine(p):
    """Configured capability only; its route still verifies all live anchors."""
    engine=_reviewed_history(p)
    return engine if getattr(p,'wallet_summary_batch',0)==1 else None


def read_all(p,wallet_address,block_number):
    """One explicitly selected complete inventory, never nested page requests."""
    from frontend_api.canonical_cache import completed_account_group,scope
    from frontend_api.read_batch import account_groups
    from frontend_api.summary_batch import prefetch_accounts
    from frontend_api.canonical_cache import prefetch
    engine=complete_engine(p)
    if engine is None:
        raise HistoryError('Complete wallet summary requires its explicit profile and reviewed checkpoint')
    wallet=address(wallet_address)
    if type(block_number) is not int:
        raise ValueError('Invalid complete wallet summary block')
    if p.history is None:
        raise HistoryError('Complete indexed ownership is required')
    with scope(p):
        safe,head,_=p._snapshot()
        if not p.start<=block_number<=safe['number']:
            raise ProjectionError('Complete summary block is not confirmed')
        header=selected_header(p, safe, block_number)
        block={'blockHash':header['hash'],'requireCanonical':True}
        life=p._verify_deployment(block)
        if life['predecessor_controller'] is not None:
            raise HistoryError('Complete wallet summary requires original deployment history')
        state, lp, royalties = _summary_assets(p, block, header)
        history=engine.history_snapshot(p,header,block,lp,royalties)
        if (history.provenance.get('available') is not True or
                history.provenance.get('through_block')!=block_number or
                history.provenance.get('block_hash')!=header['hash']):
            raise HistoryError('Complete wallet history cutoff differs from the canonical snapshot')
        minted=history.provenance.get('minted_count')
        if (type(minted) is not int or not 0<=minted<=1000 or minted!=len(history.owners) or
                any(type(i) is not int or not 0<i<2**256 for i in history.owners)):
            raise HistoryError('Complete wallet mint history is inconsistent')
        ids=sorted(i for i,owner in history.owners.items() if owner==wallet)
        count=p._uint('nft','balanceOf(address)',wallet,block=block)
        if count!=len(ids) or count>1000:
            raise HistoryError('Wallet inventory differs from canonical balance')
        for selected, entries in account_groups(p, block, ids):
            with completed_account_group(p):
                if entries is None:
                    prefetch_accounts(p,block,selected)
                else:
                    prefetch(p,block,entries)
                _accumulate(p,wallet,selected,block,life,state,history=history)
        engine.finish_checkpoint()
        p._finish(header)
        digest=hashlib.sha256(','.join(map(str,ids)).encode('ascii')).hexdigest()
        return dict(schema=1,kind='fixed_block_complete_wallet_summary',available=True,
            chain_id=p.chain,wallet=wallet,nft_contract=p.contracts['nft'].address,
            count=count,verified_count=count,complete=True,token_ids=list(map(str,ids)),
            inventory_sha256=digest,summary=dict(
                lp_usd_18=str(state['total_lp']) if state['lp_ok'] else None,
                claimable_eth_wei=str(state['total_eth']) if state['eth_ok'] else None),
            lifecycle=life,history=dict(history.provenance),provenance=dict(
                block_number=header['number'],block_hash=header['hash'],
                block_timestamp=header['timestamp'],observed_head=head,confirmations=p.confirmations,
                configuration_sha256=p.identity,finality='confirmation_depth_only',
                accounting_version=7,protocol_finalized=False,eip1898_require_canonical=True,**artwork_provenance(p)),
            scope='Complete current-owner inventory and actual per-NFT LP/native claimable totals. '
                  'Unconverted source currencies and lifetime/24-hour earnings remain separate.')
