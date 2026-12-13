"""Bounded confirmed earnings endpoint with an explicit event-semantics profile."""
from frontend_api.earnings_replay import Replay, SCALE, require, royalty_profile, ticket_amount, allocation_unit
from frontend_api.earnings_prices import Prices, value_report
from frontend_api.fixed_artwork import provenance as artwork_provenance
from frontend_api.history import HistoryError, ZERO, conversion_report
from zzz_ops.abi import address, keccak256
from zzz_ops.work_budget import checkpoint


def check_artwork_weights(p, mints, weights):
    # A legitimate-looking sum can hide two switched royalty weights. Use
    # every mint in the raw prefix plus suffix, including dormant ordinals.
    if getattr(p, 'mint_integration_version', 1) == 3:
        from frontend_api.fixed_artwork import expected
        for ordinal, identifier in enumerate(mints, 1):
            if identifier in weights:
                require(weights[identifier] == expected(ordinal)[0] + 1,
                        'Royalty history differs from fixed mint rarity')


def prime_paid(p, model, block, assets, *, pending):
    """Fetch only balances the original payment checks will actually use."""
    from frontend_api.wallet_rpc_batch import optimized, prime_stage
    if not assets or not optimized(p):
        return
    if pending:
        prime_stage(p, block, 'pending', tuple(assets))
    # Never fetch the opening pool until the ordinary opening gate passes.
    opened = p._uint('royalties', 'royaltiesOpen()', block=block)
    require(opened in (0, 1), 'Invalid royalty opening state')
    if opened:
        unallocated = tuple(a for a in assets if a not in model.initial_royalty_allocations)
        if unallocated:
            prime_stage(p, block, 'opening', unallocated)


def _royalty_paid_state(p, model, block, asset):
    """Currency-wide inputs; NFT-specific payouts are reconciled separately."""
    pending = p._uint('royalties', 'pending(address)', asset, block=block)
    cohort = model.cohorts[asset]
    if getattr(p, 'royalty_reporting', None) is not None and p.royalty_reporting.schema >= 4:
        opened = int(p._call(p.contracts['royalties'].address, 'royaltiesOpen()', block=block)[0], 16)
        require(opened in (0, 1), 'Invalid royalty opening state')
        if not opened:
            pending = 0
        elif asset not in model.initial_royalty_allocations:
            count = model.royalty_opening[1] if model.royalty_opening is not None else len(model.activation_order)
            cohort = set(model.activation_order[:count])
            pending += p._uint('royalties', 'openingPool(address)', asset, block=block)
    weight = sum(model.weights[i] for i in cohort)
    unit = allocation_unit(model.weights[i] for i in cohort) if royalty_profile(p) == 4 and weight else 1
    return pending, cohort, weight, unit


class _PaidRoyalties:
    """Reuse only invariant royalty arithmetic in one aggregate request.

    The aggregate constructs this after replay is complete. Its canonical RPC
    wrapper belongs to that request; reusing the object for another snapshot,
    projection or replay is rejected. No per-NFT balance or payment is cached.
    """
    def __init__(self, p, model, block):
        self.p, self.rpc, self.block = p, p.rpc, dict(block)
        self.shared = tuple(getattr(model, name) for name in
                            ('cohorts', 'weights', 'activation_order', 'initial_royalty_allocations'))
        self.opening = model.royalty_opening
        self.rows = {}

    def get(self, p, model, block, asset):
        checkpoint()
        require(p is self.p and p.rpc is self.rpc and block == self.block and
                all(getattr(model, name) is expected for name, expected in zip(
                    ('cohorts', 'weights', 'activation_order', 'initial_royalty_allocations'), self.shared)) and
                model.royalty_opening == self.opening,
                'Shared royalty payment context differs')
        if asset not in self.rows:
            pending, cohort, weight, unit = _royalty_paid_state(p, model, block, asset)
            self.rows[asset] = pending, frozenset(cohort), weight, unit
        return self.rows[asset]


class Earnings:
    def __init__(self, config, projection, *, _checkpoint_admission=None,
                 _prepare_checkpoint_admission=False):
        from frontend_api.service import _keys, _hash, Contract
        _keys(config, {'schema', 'deployments', 'prices'} | ({'checkpoint'} if 'checkpoint' in config else set()), 'earnings_history')
        if type(config['schema']) is not int or config['schema'] != 1 or projection.history is None:
            raise ValueError('Earnings requires schema 1 and complete configured history')
        self.p = projection
        peers = ([e.projection for e in projection.lineage.entries] if projection.lineage else []) + [projection]
        if not isinstance(config['deployments'], list) or len(config['deployments']) != len(peers):
            raise ValueError('Earnings profiles must cover the complete configured lineage')
        self.profiles = {}
        reserved = {c.address for p in peers for c in p.contracts.values()} | {a for p in peers for a in p.assets}
        for item, peer in zip(config['deployments'], peers):
            _keys(item, {'controller', 'fees', 'membership'}, 'earnings deployment')
            controller = address(item['controller'])
            if controller != peer.contracts['access'].address or controller in self.profiles:
                raise ValueError('Earnings profiles differ from reviewed predecessor order')
            extra = {}
            for role in ('fees', 'membership'):
                _keys(item[role], {'address', 'code_hash'}, 'earnings '+role)
                contract = Contract(address(item[role]['address']), _hash(item[role]['code_hash']))
                if contract.address in reserved:
                    raise ValueError('Earnings role address collision')
                reserved.add(contract.address); extra[role] = contract
            emitters = {peer.contracts[r].address for r in ('nft','rewards','royalties','vault','handoff')} | {c.address for c in extra.values()}
            if peer.history is None or not emitters <= set(peer.history.contracts):
                raise ValueError('Indexer must cover all seven earnings emitters from creation')
            self.profiles[controller] = extra
        self.descriptors = projection.lineage.descriptors if projection.lineage else projection.assets
        self.prices = None if config['prices'] is None else Prices(config['prices'], projection, self.descriptors)
        self.checkpoint = None
        if 'checkpoint' in config:
            if projection.lineage is None:
                from frontend_api.earnings_checkpoint import Checkpoint
            else:
                from frontend_api.earnings_checkpoint_v3 import LineageCheckpoint as Checkpoint
            if _checkpoint_admission is not None or _prepare_checkpoint_admission:
                require(projection.lineage is None, 'Checkpoint admission does not support lineage')
                self.checkpoint = Checkpoint(config['checkpoint'], self,
                    _admission=_checkpoint_admission, _prepare_admission=_prepare_checkpoint_admission)
            else:
                self.checkpoint = Checkpoint(config['checkpoint'], self)

    def history_snapshot(self, p, header, block, lp, royalties, **kwargs):
        """Only earnings uses its explicitly reviewed checkpoint; other reads stay raw."""
        if self.checkpoint is not None:
            if getattr(self.checkpoint,'lineage_checkpoint',False):
                return self.checkpoint.snapshot(p,header,block,lp,royalties,**kwargs)
            require(p is self.p and p.lineage is None, 'Checkpoint lineage is unsupported')
            self.checkpoint.check_anchor(p)
            kwargs['seed'] = self.checkpoint.seed(history_only=kwargs.get('consumer') is None,
                **({'consumer':kwargs['consumer']} if getattr(self.checkpoint, '_admission', None) is not None
                   and kwargs.get('consumer') is not None else {}))
        return p._history_snapshot(header,block,lp,royalties,**kwargs)

    def replay_start(self,epochs):
        if getattr(self.checkpoint,'lineage_checkpoint',False):
            return self.checkpoint.replay_start(epochs)
        return 0

    def finish_checkpoint(self):
        if self.checkpoint is not None:
            self.checkpoint.check_anchor(self.p)

    def check_profile(self, p, block):
        extra = self.profiles[p.contracts['access'].address]
        from frontend_api.wallet_rpc_batch import optimized, prime_stage
        grouped = optimized(p)
        if grouped:
            from frontend_api.canonical_cache import prime
            prime(p, block, 'eth_getCode', [extra[r].address for r in ('fees', 'membership')])
            for role in ('fees', 'membership'):
                p._code(extra[role].address, extra[role].code_hash, block)
            prime_stage(p, block, 'emitters')
        for role, label in (('fees', 'ZZZFeeController'), ('membership', 'ZZZMembership')):
            contract = extra[role]
            if not grouped:
                p._code(contract.address, contract.code_hash, block)
            from frontend_api.service import _address_word
            require(_address_word(p._call(contract.address, 'access()', block=block)[0]) == p.contracts['access'].address,
                    'Earnings module controller mismatch')
            require(p._addr('access','module(bytes32)','0x'+keccak256(label.encode()).hex(),block=block) == contract.address,
                    'Earnings module is not the sealed binding')
            if role == 'fees' and p.fee_intake_version == 1:
                require(int(p._call(contract.address,'FEE_INTAKE_VERSION()',block=block)[0],16) == 1,
                        'Earnings fee-intake profile differs from the actual module')
        for role in ('rewards','royalties'):
            if role=='rewards' and p.accounting_version==7:
                require(p._uint(role,'LP_ALLOCATION_VERSION()',block=block)==1,'Exact LP capability differs')
            elif role == 'royalties' and royalty_profile(p) == 4:
                require(p._uint(role,'ROYALTY_SETTLEMENT_VERSION()',block=block) == 4, 'Exact royalty capability differs')
            else:
                require(p._uint(role,'SCALE()',block=block) == SCALE, 'Unsupported earnings index scale')
        return {**{r:p.contracts[r].address for r in ('nft','rewards','royalties','vault','handoff')},
                **{r:c.address for r,c in extra.items()}}

    def reconcile(self, p, model, block, lp_assets, royalty_assets, count, lifecycle=None):
        """On-chain denominators/indexes must match replay at every epoch cutoff."""
        require(len(model.minted) == count, 'Earnings mint count differs from chain')
        check_artwork_weights(p, model.mints, model.weights)
        if p.mint_integration_version == 3:
            from frontend_api.fixed_artwork import verify_id
            # Recheck the whole namespace on construction, including imported
            # prefixes. A live read needs new mints plus every selected ID.
            require(lifecycle is not None, 'V12 earnings require a verified origin')
            reviewed = 0 if model.track_all else getattr(model, 'checkpoint_mint_count', 0)
            selected = set(model.selected)
            for ordinal, identifier in enumerate(model.mints, 1):
                if ordinal > reviewed or identifier in selected:
                    checkpoint()
                    verify_id(lifecycle, identifier, ordinal, count)
        from frontend_api.wallet_rpc_batch import prime_stage
        prime_stage(p, block, 'replay', (model, lp_assets))
        member = self.profiles[p.contracts['access'].address]['membership'].address
        require(int(p._call(member,'totalEligible()',block=block)[0],16) == len(model.members), 'Collective member history differs')
        require(p._uint('royalties','totalWeight()',block=block) == sum(model.weights.values()), 'Royalty weight history differs')
        require(p._uint('royalties','activationCount()',block=block) == len(model.weights), 'Royalty activation history differs')
        if p.fee_intake_version == 1:
            fees = self.profiles[p.contracts['access'].address]['fees'].address
            # The final carried remainder is not part of either reward index.
            # Read only this epoch's observed fee keys, at the same pinned cutoff.
            for bucket, asset in sorted(model.fee_keys):
                actual = int(p._call(fees, 'dust(uint256,address)', bucket, asset, block=block)[0], 16)
                require(actual == model.fee_dust[bucket, asset], 'LP fee dust history differs')
        for bucket, supply in model.supply.items():
            require(p._uint('vault','bucketTotalShares(uint256)',bucket,block=block) == supply, 'LP share history differs')
            if p.accounting_version!=7:
                for asset in lp_assets:
                    require(p._uint('rewards','ownerIndex(uint256,address)',bucket,asset,block=block) == model.owner_index[bucket,asset],
                            'Individual reward index history differs')
        if p.accounting_version==7:
            for bucket,tree in [(0,model.collective_tree),*sorted(model.owner_trees.items())]:
                actual=[int(w,16) for w in p._call(p.contracts['rewards'].address,'allocationTree(uint256)',bucket,block=block,words=3)]
                require(actual==[tree.total,*tree.outstanding],'Exact LP tree totals differ from replay')
            for n,asset in enumerate(lp_assets):
                direct=model.direct_liability(asset)
                require(p._uint('rewards','directLiabilities(address)',asset,block=block)==direct,'Exact LP direct credits differ')
                expected=direct+model.collective_tree.outstanding[n]+sum(t.outstanding[n] for t in model.owner_trees.values())
                require(p._uint('rewards','liabilities(address)',asset,block=block)==expected,'Exact LP funded liabilities differ')
                require(p._uint('rewards','orphaned(address)',asset,block=block)==model.lp_orphaned[asset],'Exact LP orphaned cohort differs')
        else:
            for asset in lp_assets:
                require(p._uint('rewards','index(address)',asset,block=block) == model.collective_index[asset], 'Collective index history differs')
        from frontend_api.canonical_cache import grouped
        if grouped(p):
            from frontend_api.wallet_rpc_batch import prime_royalties
            prime_royalties(p, block, royalty_assets)
        for asset in royalty_assets:
            if royalty_profile(p) == 4:
                require(p._uint('royalties','allocationCursor(address)',asset,block=block) == model.royalty_cursors[asset],
                        'Exact royalty cursor history differs')
            else:
                require(p._uint('royalties','index(address)',asset,block=block) == model.royalty_index[asset], 'Royalty index history differs')
            cohort = model.cohorts[asset]
            require(p._uint('royalties','eligibleCount(address)',asset,block=block) == len(cohort), 'Royalty cohort count differs')
            require(p._uint('royalties','eligibleWeight(address)',asset,block=block) == sum(model.weights[i] for i in cohort), 'Royalty cohort weight differs')
        if model.nft_id is not None and model.nft_id in model.minted:
            identifier=model.nft_id;bucket,shares=model.shares.get(identifier,(0,0))
            require(p._uint('vault','sharesOf(uint256)',identifier,block=block)==shares and
                    p._uint('vault','nftBucket(uint256)',identifier,block=block)==bucket, 'NFT share history differs')
            require(p._uint('royalties','weightOf(uint256)',identifier,block=block)==model.weights.get(identifier,0), 'NFT royalty weight differs')
            if p.accounting_version==7:
                require(p._uint('rewards','rewardBucket(uint256)',identifier,block=block)==bucket,'Exact NFT LP bucket differs')
                for asset in lp_assets:
                    actual=tuple(int(w,16) for w in p._call(p.contracts['rewards'].address,'claimableComponents(uint256,address)',identifier,asset,block=block,words=2))
                    require(actual==model.components(identifier,asset),'Exact NFT LP components differ')
            if royalty_profile(p) == 4:
                require(p._uint('royalties','ticketStart(uint256)',identifier,block=block)==(model.ticket_offsets[identifier]+1 if identifier in model.weights else 0),
                        'Exact NFT ticket history differs')

    def read(self, identifier):
        if getattr(self.p, 'wallet_read_batch', 0) == 1:
            from frontend_api.canonical_cache import scope
            with scope(self.p):
                return self._read(identifier)
        return self._read(identifier)

    def read_at(self, identifier, block_number, block_hash):
        if getattr(self.p, 'wallet_read_batch', 0) == 1:
            from frontend_api.canonical_cache import scope
            with scope(self.p):
                return self._read(identifier, snapshot=self.p._snapshot_at(block_number, block_hash))
        return self._read(identifier, snapshot=self.p._snapshot_at(block_number, block_hash))

    def _read(self, identifier, *, snapshot=None):
        p=self.p
        header,head,block=p._snapshot() if snapshot is None else snapshot
        life=p._verify_deployment(block)
        lp,royalties=p._admitted(block)
        history=self.history_snapshot(p,header,block,lp,royalties)
        owner=ordinal=None
        if identifier is not None:
            from frontend_api.service import UnknownNFT
            if identifier not in history.owners:
                raise UnknownNFT('NFT absent from complete canonical history')
            owner=p._addr('nft','ownerOf(uint256)',identifier,block=block)
            ordinal=p._uint('nft','mintOrdinalOf(uint256)',identifier,block=block)
            require(owner==history.owners[identifier] and ordinal>0 and
                    p._uint('nft','tokenAtOrdinal(uint256)',ordinal,block=block)==identifier, 'Earnings NFT identity differs')
        epochs=[]
        histories={p.contracts['access'].address:history}
        if p.lineage:
            financial=p.lineage.financial(p,header,block,life,history,identifier,ordinal,verified_epochs=epochs,
                                         history_reader=self.history_snapshot,verified_histories=histories)
        else:
            require(life['predecessor_controller'] is None, 'Earnings requires complete predecessor history')
            epochs=[(p,header,None)]
            financial={'previously_claimed':p._claimed(history,identifier),
                       'lp_conversions':conversion_report(history.lp_conversions,identifier,p.assets,dict(history.provenance)),
                       'royalty_conversions':conversion_report(history.conversions,identifier,p.assets,dict(history.provenance))}
        if p.accounting_version==7:
            from frontend_api.earnings_exact_lp import ExactReplay
            model=ExactReplay(header['timestamp'],identifier)
        else:model=Replay(header['timestamp'],identifier)
        provenance=[]
        start=self.replay_start(epochs)
        for index,(peer,cutoff,lower) in enumerate(epochs):
            checkpoint()
            at={'blockHash':cutoff['hash'],'requireCanonical':True}
            emitters=self.check_profile(peer,at)
            a,b=peer._admitted(at)
            if index < start:
                replayed=histories[peer.contracts['access'].address]
            else:
                begin_lower=None if index==start and getattr(self.checkpoint,'lineage_checkpoint',False) else lower
                model.begin(emitters,a,b,begin_lower,fee_intake_version=peer.fee_intake_version,royalty_settlement_version=royalty_profile(peer))
                replayed=self.history_snapshot(peer,cutoff,at,a,b,consumer=model,extra_emitters=tuple(emitters.values()))
                model.finish()
                self.reconcile(peer,model,at,a,b,replayed.provenance['minted_count'], life)
            provenance.append({'controller':peer.contracts['access'].address,'history':dict(replayed.provenance),
                               'activation_cutoff':None if lower is None else {'block':lower[0],'transaction':lower[1]}})
        result=model.report(self.descriptors)
        if identifier is not None:
            if p.mint_integration_version == 3:
                require(model.ordinals.get(identifier) == ordinal,
                        'Earnings NFT ordinal differs from fixed mint history')
            self.check_paid(p,model,financial,block,lp,royalties)
        prices=(self.prices.read(block,timestamp=header['timestamp']) if self.prices else {a:{'available':False,'usd_per_token_18':None,'reason':'price_not_configured'} for a in self.descriptors})
        value_report(result,self.descriptors,prices)
        result.update(schema=1,chain_id=p.chain,token_id=None if identifier is None else str(identifier),owner=owner,
            lifecycle=life,provenance={'block_number':header['number'],'block_hash':header['hash'],
            'block_timestamp':header['timestamp'],'observed_head':head,'confirmations':p.confirmations,
            'configuration_sha256':p.identity,**artwork_provenance(p),'epochs':provenance,'finality':'confirmation_depth_only',
            'completeness':'Operator-maintained complete ingestion and pinned RPC; not a cryptographic log-completeness proof.'})
        for peer,cutoff,_ in epochs:
            require(p._header(hex(cutoff['number']))==cutoff,'Earnings epoch anchor changed during replay')
        self.finish_checkpoint()
        p._finish(header)
        return result

    @staticmethod
    def check_paid(p,model,financial,block,lp,royalties, *, royalty_context=None):
        """Reconcile earned original currencies to current entitlement plus payouts."""
        if royalty_context is None:
            from frontend_api.canonical_cache import grouped
            if grouped(p):
                from frontend_api.wallet_rpc_batch import prime_royalties
                prime_royalties(p, block, royalties, earnings=model.nft_id)
                prime_paid(p, model, block, royalties, pending=False)
        claimed={a['asset']:a for a in financial['previously_claimed']['assets']}
        conversions={a['asset']:a for a in financial['royalty_conversions']['assets']}
        lp_conversion=financial['lp_conversions']
        lp_converted={a['asset']:a for a in lp_conversion['assets']}
        for asset in lp:
            earned=model.totals['lp_individual',asset]+model.totals['lp_collective',asset]
            paid=int(claimed[asset]['lp_raw'])
            converted=int(lp_converted.get(asset,{}).get('source_converted_raw','0'))
            credited=int(lp_conversion['total_eth_credited_raw']) if asset==ZERO else 0
            require(earned-paid-converted+credited==p._uint('rewards','claimable(uint256,address)',model.nft_id,asset,block=block),
                    'LP earnings do not reconcile with actual claims and entitlement')
        for asset in royalties:
            paid=int(claimed[asset]['royalties_raw'])
            converted=int(conversions.get(asset,{}).get('source_converted_raw','0'))
            credited=int(financial['royalty_conversions']['total_eth_credited_raw']) if asset==ZERO else 0
            pending,cohort,weight,unit=(_royalty_paid_state(p,model,block,asset) if royalty_context is None else
                                       royalty_context.get(p,model,block,asset))
            delta=pending*SCALE//weight if weight else 0
            scaled=model.scaled['royalties',asset]
            if royalty_profile(p) == 4:
                extra=(ticket_amount(pending,weight,model.royalty_cursors[asset],model.ticket_offsets[model.nft_id],
                       model.weights[model.nft_id],unit=unit)
                       if model.nft_id in cohort and weight else 0)
            else:
                extra=(scaled%SCALE+delta*model.weights[model.nft_id])//SCALE if model.nft_id in cohort else 0
            expected=model.totals['royalties',asset]-paid-converted+credited+extra
            require(expected==p._uint('royalties','claimable(uint256,address)',model.nft_id,asset,block=block),
                    'Royalty earnings do not reconcile with actual claims/conversions and entitlement')
