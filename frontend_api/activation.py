"""Prepare exact owner-funded activation/top-up calls; never sign or broadcast."""
from __future__ import annotations

import re

from frontend_api.activation_config import ActivationConfig, ZERO_HASH, NATIVE_ASSET_CODE_HASH
from frontend_api.activation_trace import measure, request_data
from frontend_api.activation_v4 import route_output
from frontend_api.liquidity_context import contribution_context
from frontend_api.service import ProjectionError, UnknownNFT, ZERO, _address_word, _bool, _hash, _keys, _quantity, token_id
from zzz_ops.abi import address, calldata, decode_words, keccak256
from zzz_ops.work_budget import bounded_request, expire_at
from frontend_api.transaction_gas import DEFAULT_GAS_LIMIT, GasReview, observe as observe_gas_policy, wei_quantity

GAS_CAP = DEFAULT_GAS_LIMIT  # Historical activation schema1, unchanged.
SNAPSHOT_AGE = 120
DRAFT_SECONDS = 60


class ActivationInputError(ValueError):
    """Invalid typed owner request; raw request data is never echoed."""


class ActivationGasHeadroomError(ProjectionError):
    """The final estimate lacks the reviewed full20% execution headroom."""


def parse(payload):
    try:
        _keys(payload, {'action','wallet','token_id','pool_id','source_asset','amount_in','slippage_bps'}, 'activation request')
        if payload['action'] not in ('activate','increase'):
            raise ValueError('Unsupported activation action')
        if not isinstance(payload['token_id'],str) or not isinstance(payload['amount_in'],str):
            raise ValueError('IDs and raw amounts must be decimal strings')
        identifier = token_id(payload['token_id'])
        if not re.fullmatch(r'[1-9][0-9]{0,77}', payload['amount_in']) or int(payload['amount_in']) >= 2**128:
            raise ValueError('Contribution amount exceeds supported bounds')
        if type(payload['slippage_bps']) is not int or not 0 <= payload['slippage_bps'] <= 1000:
            raise ValueError('Slippage must be 0..1000 basis points')
        return {'id':identifier,'owner':address(payload['wallet']),'pool':_hash(payload['pool_id']),
                'source':ZERO if payload['source_asset']==ZERO else address(payload['source_asset']),
                'amount':int(payload['amount_in']),'increase':payload['action']=='increase',
                'slippage':payload['slippage_bps']}
    except (ValueError,TypeError,KeyError) as exc:
        raise ActivationInputError('Invalid typed activation request') from exc


class ActivationTransactions:
    def __init__(self, projection, config):
        self.p = projection
        self.config = ActivationConfig(config, projection)
        if self.config.entry_http_reuse:
            from frontend_api.wallet_http import _target
            for url in self._dedicated_rpc().urls:
                _target(url)  # Reject incompatible direct endpoints before listener startup.

    def _dedicated_rpc(self):
        from zzz_ops.rpc import Rpc
        from zzz_ops.work_budget import BudgetedRPC
        rpc = self.p.rpc
        if (type(rpc) is not BudgetedRPC or type(rpc.inner) is not Rpc or
                rpc.inner.chain_id != self.p.chain or rpc.inner.transport_attempt_complete is not None or
                '_read_http' in vars(rpc.inner) or '_wallet_session' in vars(rpc.inner)):
            raise ValueError('Expected a dedicated entry RPC client')
        return rpc.inner

    def _fresh(self, header):
        now = int(self.p.clock())
        if header['timestamp'] > now + 30 or now - header['timestamp'] > SNAPSHOT_AGE:
            raise ProjectionError('Activation snapshot is stale or in the future')
        return now

    def _gas_review(self, header):
        if self.config.schema == 1:
            return GasReview(GAS_CAP, GAS_CAP)
        return observe_gas_policy(self.p, header, self.config.max_gas_limit)

    def _gas(self, tx, block, review):
        # Only networks whose complete fee accounting was explicitly reviewed
        # may use this adapter. Trace gas alone is never a total network fee.
        cap = review.effective
        estimate = _quantity(self.p.rpc.call('eth_estimateGas', [{**tx,'gas':hex(cap)},block]))
        price = _quantity(self.p.rpc.call('eth_gasPrice', []))
        if not 21000 <= estimate <= cap or not 0 < price <= self.config.max_gas_price:
            raise ProjectionError('Gas estimate or price exceeds the reviewed bound')
        padded = (estimate * 120 + 99)//100
        if self.config.schema == 2 and padded > cap:
            raise ActivationGasHeadroomError('Gas estimate lacks the full reviewed20% headroom')
        limit = min(cap, padded)
        if self.config.schema == 2 and limit * price > self.config.max_network_fee:
            raise ProjectionError('Network fee exceeds the reviewed bound')
        balance = wei_quantity(self.p.rpc.call('eth_getBalance',[tx['from'],block]))
        if balance < int(tx['value'],16) + limit * price:
            raise ActivationInputError('Wallet lacks native currency for contribution and separate estimated gas')
        return {'estimated_units':str(estimate),'suggested_limit':str(limit),'price_wei':str(price),
                'estimated_fee_wei':str(estimate*price),'suggested_limit_cost_wei':str(limit*price),
                'currency':'native','included_in_execution_loss':False,'includes_all_network_components':True,
                'fee_policy_review_hash':self.config.fee_review,'price_source':'eth_gasPrice at preparation time',
                'wallet_must_refresh':True,
                **({'policy_schema':2, 'configured_gas_limit':str(review.configured),
                    'confirmed_block_gas_limit':str(review.block_limit), 'effective_gas_limit':str(cap),
                    'full_twenty_percent_headroom':True} if self.config.schema == 2 else {})}

    def _route(self, p, req, source, pins, block):
        cfg=self.config
        route,policy_id=cfg.sources[(req['pool'],req['source'])]
        req['route']=route
        req['route_kind']=cfg.route_kinds[(req['pool'],req['source'])]
        if '0x'+p._call(pins['activation_assets'],'activePolicy(address)',source,block=block)[0] != policy_id:
            raise ProjectionError('Active source policy differs from the reviewed policy')
        policy=p._call(pins['activation_assets'],'policies(bytes32)',policy_id,block=block,words=6)
        if (_address_word(policy[0],native=p.accounting_version in (2,3,4,5,6,7))!=source or not _bool(policy[1]) or
                '0x'+policy[2]!=(NATIVE_ASSET_CODE_HASH if source==ZERO else cfg.tokens[source]['code_hash']) or
                int(policy[3],16)==0 or int(policy[4],16)!=cfg.tokens[source]['decimals']):
            raise ProjectionError('Source asset is disabled or its admission changed')
        _bool(policy[5])
        if route==ZERO_HASH:
            if source not in (req['token0'],req['token1']):
                raise ActivationInputError('Source has no reviewed conversion route')
            return source
        entry=pins['entry']
        if cfg.routing_version == 2 and int(p._call(entry,'routeKind(bytes32)',route,block=block)[0],16) != req['route_kind']:
            raise ProjectionError('Reviewed route kind changed')
        for getter in ('routeExists(bytes32)','routeEnabled(bytes32)'):
            if not _bool(p._call(entry,getter,route,block=block)[0]):
                raise ProjectionError('Reviewed route is absent or disabled')
        if req['route_kind'] == 2:
            return route_output(p,cfg,req,pins,block)
        data=p._call(entry,'route(bytes32)',route,block=block,words=12)
        if '0x'+keccak256(bytes.fromhex(''.join(data))).hex()!=route:
            raise ProjectionError('Append-only route contents differ from their reviewed identity')
        src,out,router,factory,pool=map(_address_word,data[:5]);fee=int(data[5],16)
        if src!=source or out not in (req['token0'],req['token1']) or out==source or fee>=1_000_000 or int(data[11],16)==0:
            raise ProjectionError('Conversion route differs from the selected pair/source')
        for target,word in zip((router,factory,pool,source,out),data[6:11]):
            expected=cfg.tokens[target]['code_hash'] if target in cfg.tokens else cfg.dependencies.get(target)
            if expected is None or expected!='0x'+word:
                raise ProjectionError('Unreviewed conversion dependency')
            p._code(target,expected,block)
        expected_bindings=[(router,'factory()',(),factory),(factory,'getPool(address,address,uint24)',(source,out,fee),pool),
                           (pool,'factory()',(),factory),(pool,'token0()',(),min(source,out)),(pool,'token1()',(),max(source,out))]
        for target,method,args,want in expected_bindings:
            if _address_word(p._call(target,method,*args,block=block)[0])!=want:
                raise ProjectionError('Conversion venue identity changed')
        if int(p._call(pool,'fee()',block=block)[0],16)!=fee or int(p._call(pool,'liquidity()',block=block)[0],16)==0:
            raise ProjectionError('Conversion pool is mismatched or unfunded')
        return out

    def _trace(self, tx, pins, req, gross, max_slippage, block, gas_review):
        traced_tx = {**tx,'gas':hex(gas_review.effective)}
        raw=self.p.rpc.call('debug_traceCall',[traced_tx,block,
            {'tracer':'callTracer','timeout':'5s','tracerConfig':{'withLog':True}}])
        def verify_historical(items):
            checked,prices,bounds=self.config.verify(self.p,block,[token for token,_,_ in items],timestamp=req.get('pricing_timestamp'),include_bounds=True)
            req['reviewed_price_bounds'].update(bounds)
            if checked!=pins:raise ProjectionError('Historical compound deployment binding changed')
            for token,amount,value in items:
                expected=amount*prices[token]//10**self.config.tokens[token]['decimals']
                if value is not None and value!=expected:raise ProjectionError('Historical compound price differs from the reviewed snapshot')
            return sum(amount*prices[token]//10**self.config.tokens[token]['decimals'] for token,amount,_value in items)
        return measure(raw,traced_tx,pins,req,gross,max_slippage,verify_historical)

    @bounded_request
    def prepare(self, payload):
        req = parse(payload)
        if not self.config.entry_http_reuse:
            return self._prepare(payload, req)

        # A caller may reuse the same builder concurrently. Keep sockets,
        # provider cursor and RPC IDs private even on interruption or expiry.
        from copy import copy
        from frontend_api.wallet_http import WalletHTTP
        from zzz_ops.rpc import Rpc
        from zzz_ops.work_budget import BudgetedRPC
        source = self._dedicated_rpc()
        client = Rpc(list(source.urls), source.chain_id, timeout=source.timeout, retries=source.retries)
        client.active = source.active
        local = copy(self)
        local.p = copy(self.p)
        local.p.rpc = BudgetedRPC(client)
        session = WalletHTTP(client, require_chain_on_open=True)
        try:
            client._read_http = session.read
            return local._prepare(payload, req)
        finally:
            session.close()

    def _prepare(self, payload, req):
        p=self.p; cfg=self.config
        req['accounting_version'] = p.accounting_version
        req['mint_integration_version'] = getattr(p, 'mint_integration_version', 1)
        req['routing_version'] = cfg.routing_version
        req['lp_routing_version'] = cfg.lp_routing_version
        req['portfolio_version'] = cfg.portfolio_version if p.accounting_version in (5,6,7) else 0
        req['execution_quality_version'] = cfg.execution_quality_version
        req['pricing_version'] = cfg.pricing_version
        req['execution_price_version'] = cfg.execution_price_version
        req['review_policy_version'] = cfg.review_policy_version
        if cfg.routing_version == 1 and req['slippage'] > 100:
            raise ActivationInputError('Legacy preparation allows at most 100 basis points of caller slippage')
        if (req['pool'],req['source']) not in cfg.sources:
            raise ActivationInputError('No explicitly reviewed route for this source and pool')
        header,head,block=p._snapshot(); now=self._fresh(header)
        req['pricing_timestamp']=header['timestamp']
        expire_at(min(now+DRAFT_SECONDS,header['timestamp']+SNAPSHOT_AGE),p.clock)
        if cfg.entry_rpc_batch:
            from frontend_api import entry_rpc_batch as grouped
            life=grouped.verify_deployment(p,block,bindings=cfg.entry_binding_batch)
        else:
            life=p._verify_deployment(block)
        gas_review=self._gas_review(header)
        if not life['new_economic_work_available_by_lifecycle']:
            raise ActivationInputError('New contributions are unavailable during pause, preparation or collective exit')
        ordinal=p._uint('nft','mintOrdinalOf(uint256)',req['id'],block=block)
        if ordinal==0: raise UnknownNFT('NFT has no canonical mint ordinal')
        if ordinal>1000 or p._uint('nft','tokenAtOrdinal(uint256)',ordinal,block=block)!=req['id']:
            raise ProjectionError('NFT identity does not match its canonical ordinal')
        if p._addr('nft','ownerOf(uint256)',req['id'],block=block)!=req['owner']:
            raise ActivationInputError('Only the current NFT owner can contribute')
        if cfg.entry_rpc_batch:
            p = grouped.eligibility(p, cfg, block, req, ordinal)
        if req['mint_integration_version'] == 3:
            from frontend_api.fixed_artwork import verify_id, verify_traits
            verify_id(life, req['id'], ordinal, p._uint('nft', 'mintedCount()', block=block))
            rarity, *_ = verify_traits(p, req['id'], ordinal, block)
            weight = p._uint('royalties', 'weightOf(uint256)', req['id'], block=block)
            if weight != (rarity + 1 if req['increase'] else 0):
                raise ProjectionError('Activation weight differs from the fixed artwork and requested action')
        elif not _bool(p._call(p.contracts['nft'].address,'traitsReady(uint256)',req['id'],block=block)[0]):
            raise ActivationInputError('NFT reveal must finish before activation')
        status=p._uint('vault','nftStatus(uint256)',req['id'],block=block)
        if status!=(1 if req['increase'] else p.dormant_status):
            raise ActivationInputError('Selected action does not match the NFT custody state')
        registry=cfg.contracts['pools'];p._code(registry.address,registry.code_hash,block)
        actual=p._call(registry.address,'get(bytes32)',req['pool'],block=block,words=14)
        account=p._call(registry.address,'accounting(bytes32)',req['pool'],block=block,words=14)
        if ('0x'+keccak256(bytes.fromhex(''.join(actual[:5]))).hex()!=req['pool'] or actual[1:]!=account[1:] or
                not _bool(account[5]) or not _bool(account[6])):
            raise ProjectionError('Pool identity/configuration is invalid or contributions are disabled')
        if not 0 < int(account[10],16) <= (1000 if cfg.lp_routing_version in (1,2,3) else 200):
            raise ProjectionError('Pool swap guard exceeds the explicit LP execution profile')
        native_profile = p.accounting_version in (2,3,4,5,6,7)
        req['token0'] = _address_word(account[0], native=native_profile)
        req['token1'] = _address_word(account[1])
        if req['token0']==req['token1']: raise ProjectionError('Invalid accounting pair')
        if native_profile:
            if actual != account:
                raise ProjectionError('Native accounting cannot substitute currency identities')
            source = req['source']
            if req['source'] == ZERO and cfg.route_kinds[(req['pool'],req['source'])] == 0 and (req['token0'] != ZERO or not _bool(
                    p._call(registry.address,'isNativePool(bytes32)',req['pool'],block=block)[0])):
                raise ActivationInputError('Native input is unsupported for this pool')
        else:
            source=req['token0'] if req['source']==ZERO else req['source']
            if req['source']==ZERO and (int(actual[0],16)!=0 or _address_word(p._call(
                    registry.address,'nativeAsset(bytes32)',req['pool'],block=block)[0])!=source):
                raise ActivationInputError('Native input is unsupported for this pool')
            if req['source']!=ZERO and actual[0]!=account[0] and int(actual[0],16)!=0:
                raise ProjectionError('Unexpected accounting token substitution')
        if cfg.entry_rpc_batch:
            p.rpc.finish()
            p = self.p
        req['lp_execution']={}
        pins,prices,price_bounds=cfg.verify(p,block,(source,req['token0'],req['token1']),include_bounds=True,timestamp=header['timestamp'],execution_observation=req['lp_execution'])
        req['reviewed_price_bounds']=price_bounds
        if cfg.entry_rpc_batch:
            p = grouped.contribution(p, cfg, block, req, pins)
        req['execution_loss_bps'] = 100
        if cfg.routing_version in (2,3):
            maximum=int(p._call(pins['budget'],'MAX_LOSS_BPS()',block=block)[0],16)
            loss=int(p._call(pins['budget'],'contributionLossBps()',block=block)[0],16)
            if maximum != 1000 or not 0 <= loss <= maximum:
                raise ProjectionError('Contribution execution-loss policy is invalid')
            req['execution_loss_bps']=loss
        if cfg.review_policy_version in (1,2):
            # Bind the review's current policy in the wallet calldata. Governance
            # may tighten before inclusion; widening beyond this value reverts.
            req['maximum_loss_bps']=req['execution_loss_bps']
        req['output']=self._route(p,req,source,pins,block)
        gross=req['amount']*prices[source]//10**cfg.tokens[source]['decimals']
        req['upper_input_usd'] = ((req['amount']*price_bounds[source]['upper']+10**cfg.tokens[source]['decimals']-1)//10**cfg.tokens[source]['decimals'] if cfg.pricing_version == 2 else gross)
        measured=int(p._call(pins['activation_assets'],'value(address,uint256)',source,req['amount'],block=block)[0],16)
        if measured!=gross: raise ProjectionError('Original-source valuation mismatch')
        contributed=p._uint('vault','contributionUSD(uint256)',req['id'],block=block)
        minimum_usd = (5 if req['increase'] else 100)*10**18
        if p.accounting_version in (6,7):
            from zzz_ops.protocol_policy import observe as observe_policy
            try:
                terms=observe_policy(lambda target,method,*args,count:p._call(target,method,*args,block=block,words=count),
                    policy=pins['protocol_policy'],access=pins['access'],domain='entry',
                    expected_version=getattr(p, 'protocol_policy_version', 1))
            except (ValueError,TypeError,KeyError) as exc:
                raise ProjectionError('Contribution-policy terms are unavailable or inconsistent') from exc
            req['expected_contribution_policy']=terms['fingerprint'];req['entry_policy']=terms
            req['maximum_idle_bps']=terms['maximum_idle_bps']
            minimum_usd=terms['minimum_growth_usd_18' if req['increase'] else 'minimum_activation_usd_18']
        if gross<max(int(account[12],16),minimum_usd) or contributed+gross>int(account[13],16):
            raise ActivationInputError('Contribution is outside the original-source value limits')
        bucket=p._uint('vault','poolBucket(bytes32)',req['pool'],block=block)
        if req['increase'] and p._uint('vault','nftBucket(uint256)',req['id'],block=block)!=bucket:
            raise ActivationInputError('Top-up must use the NFT existing pool')
        if cfg.entry_rpc_batch:
            p.rpc.finish()
            p = self.p
        req['old_lp_id']=0
        position=None
        if bucket:
            position=p._position(bucket,block)
            if int(position[7],16) not in (0,1): raise ActivationInputError('Shared custody is unavailable for contributions')
            req['old_lp_id']=int(position[1],16)
            if int(position[7],16)==1 and '0x'+position[0]!=req['pool']:
                raise ActivationInputError('Pool alias is not the current custody pool')
        else:
            if req['increase']: raise ProjectionError('Active NFT has no shared bucket')
            bucket=int(p._call(pins['vault_canonical'],'bucketIdentity(bytes32)',req['pool'],block=block)[0],16)
        req['bucket']=bucket
        view = p
        if cfg.entry_rpc_batch:
            if position is not None and int(position[7],16) == 1:
                view = grouped.portfolio(p, pins, block, req['pool'], bucket, req['old_lp_id'],
                                         bindings=cfg.entry_binding_batch)
            else:
                view = grouped.opening(p, pins, block, req['pool'])
        liquidity_context=contribution_context(view,pins,req['pool'],bucket,position,account,header,block,
            range_policy_version=cfg.range_policy_version,
            range_policy=cfg.range_policies.get(req['pool']),
            maintenance_policy_version=cfg.maintenance_policy_version,
            rebalance_confirmation_version=cfg.rebalance_confirmation_version)
        if view is not p:
            view.rpc.finish()
        if req['mint_integration_version'] == 3:
            req['_ticks'] = (liquidity_context['lower_tick'], liquidity_context['upper_tick'])
        if cfg.entry_rpc_batch and source != ZERO:
            p = grouped.funding(p, pins, block, req)
        current=p._call(pins['nft'],'currentLPValue(uint256)',req['id'],block=block,words=2)
        available=_bool(current[0]);current_value=int(current[1],16)
        if not available and current_value: raise ProjectionError('Unavailable current NFT valuation contains a value')
        current_value={'available':available,'usd_18':str(current_value) if available else None,
                       'source':'NFT.currentLPValue','includes_attributed_idle_and_compound':True}
        req['deadline']=min(now+DRAFT_SECONDS,header['timestamp']+min(p.max_age,SNAPSHOT_AGE))
        if req['deadline']<=max(now,header['timestamp']): raise ProjectionError('Snapshot expires before preparation')
        approvals=[];gas=None;result=None;transaction=None;kind='activation_transaction'
        if req['source']!=ZERO:
            balance=int(p._call(source,'balanceOf(address)',req['owner'],block=block)[0],16)
            if balance<req['amount']: raise ActivationInputError('Source balance is insufficient')
            allowance=int(p._call(source,'allowance(address,address)',req['owner'],pins['entry'],block=block)[0],16)
            if cfg.entry_rpc_batch:
                p.rpc.finish()
                p = self.p
            if allowance<req['amount']:
                # Exact replacement only: approval + Entry is at most two sends.
                # Reset-only tokens fail simulation; do not silently add a third
                # transaction. Entry pulls only from its authenticated caller.
                approval_amount=req['amount']
                transaction={'from':req['owner'],'to':source,'value':'0x0',
                             'data':calldata('approve(address,uint256)',pins['entry'],approval_amount)}
                response=p.rpc.call('eth_call',[{**transaction,'gas':hex(gas_review.effective)},block])
                if response not in ('0x','0x'+f'{1:064x}'): raise ProjectionError('Approval simulation failed')
                kind='approval_required'
                approvals=[{'asset':source,'spender':pins['entry'],'amount_raw':str(approval_amount),
                            'reset_first':False,'reprepare_after_confirmation':True}]
        if transaction is None:
            req['minimum_out']=0 if req['route']==ZERO_HASH else 1;req['minimum_lp']=1
            def tx():
                return {'from':req['owner'],'to':pins['entry'],'value':hex(req['amount'] if req['source']==ZERO else 0),
                        'data':request_data(req['id'],req['pool'],req['source'],req['amount'],req['route'],
                                            req['minimum_out'],req['minimum_lp'],req['deadline'],req['increase'],
                                            review_policy_version=cfg.review_policy_version,
                                            maximum_loss_bps=req.get('maximum_loss_bps'),
                                            expected_contribution_policy=req.get('expected_contribution_policy'),routing_version=cfg.routing_version)}
            # Probe is NEVER returned to the wallet. The actual contract's
            # current contribution floor also applies to internal simulation.
            initial=self._trace(tx(),pins,req,gross,int(account[10],16),block,gas_review)
            ceil_floor=lambda value:max(1,(value*(10000-req['slippage'])+9999)//10000)
            req['minimum_lp']=ceil_floor(initial['lp_liquidity_added_raw'])
            if req['route']!=ZERO_HASH: req['minimum_out']=ceil_floor(initial['converted_amount_raw'])
            transaction=tx()
            result=self._trace(transaction,pins,req,gross,int(account[10],16),block,gas_review)
            # Tighter calldata changes intrinsic/execution gas; economic output
            # at the same state must remain identical.
            economics=lambda item:{k:v for k,v in item.items() if k!='simulation_gas_used'}
            if economics(result)!=economics(initial):
                raise ProjectionError('Same-snapshot activation simulations disagree')
        gas=self._gas(transaction,block,gas_review)
        p._finish(header);prepared=self._fresh(header)
        if prepared>=req['deadline']: raise ProjectionError('Activation draft expired during preparation')
        from frontend_api.fixed_artwork import provenance
        return {'schema':cfg.schema,'kind':kind,'activation_ready':kind=='activation_transaction',
                'action':payload['action'],'token_id':str(req['id']),'pool_id':req['pool'],
                'transaction':{**transaction,'chainId':hex(p.chain)},'approval_steps':approvals,
                'source':{'asset':req['source'],'amount_raw':str(req['amount']),'value_usd_18':str(gross)},
                'current_attached_value':current_value,
                'liquidity_context':liquidity_context,
                'contribution':None if result is None else {k:str(v) for k,v in result.items()},
                'execution_limit_bps':req['execution_loss_bps'],
                **({'reviewed_maximum_loss_bps':req['maximum_loss_bps']} if cfg.review_policy_version in (1,2) else {}),
                'minimum_deployed_usd_18':str(req['upper_input_usd']-req['upper_input_usd']*req['execution_loss_bps']//10000),
                'minimum_liquidity_raw':str(req['minimum_lp']) if result else None,
                'minimum_conversion_output_raw':str(req['minimum_out']) if result and cfg.routing_version!=3 else None,
                'network_gas':gas,'prepared_at':prepared,'expires_at':req['deadline'],
                'onchain_deadline':req['deadline'] if result else None,
                'provenance':{'block_number':header['number'],'block_hash':header['hash'],
                              'block_timestamp':header['timestamp'],'observed_head':head,'confirmations':p.confirmations,
                              'eip1898_require_canonical':True,'protocol_finalized':False,
                              **provenance(p),'deployment_configuration_sha256':p.identity,'activation_configuration_sha256':cfg.identity,
                              'accounting_version':p.accounting_version,'routing_version':cfg.routing_version,
                              'pricing_version':cfg.pricing_version,
                              **({'execution_price_version':cfg.execution_price_version} if cfg.execution_price_version else {}),
                              'lp_routing_version':cfg.lp_routing_version,
                              **({'portfolio_version':cfg.portfolio_version} if cfg.portfolio_version else {}),
                              'execution_quality_version':cfg.execution_quality_version,
                              **({'rebalance_confirmation_version':cfg.rebalance_confirmation_version} if cfg.rebalance_confirmation_version else {}),
                              **({'lp_execution':req['lp_execution']} if cfg.lp_routing_version in (1,2,3) else {}),
                              **({'maintenance_policy_version':cfg.maintenance_policy_version}
                                 if cfg.maintenance_policy_version else {}),
                              **({'review_policy_version':cfg.review_policy_version} if cfg.review_policy_version in (1,2) else {})},
                'wallet_revalidation_required':True,'state_overrides':False,
                **({'contribution_policy':{k:str(v) if type(v) is int else v for k,v in req['entry_policy'].items()}} if p.accounting_version in (6,7) else {}),
                'scope':'Confirmed-block unsigned preview. Wallet must recheck owner/network, exact calldata, '
                        'deadline, live simulation and gas. Approval is a separate transaction; reprepare after confirmation. '
                        + ('Review-policy 2 binds the scoped contribution-policy fingerprint and reviewed maximum in calldata; '
                           'a contribution-policy change requires a fresh review. '
                           if cfg.review_policy_version == 2 else
                           'Review-policy 1 encodes the reviewed maximum only in the Entry transaction; '
                           'a stricter execution-time cap remains binding, and a wider cap requires a fresh review. '
                           if cfg.review_policy_version in (1,2) else '') +
                        'The reported on-chain execution bound excludes gas. Future execution and production qualification are not guaranteed.'}


def main():
    import argparse,json
    from frontend_api.service import Projection
    from zzz_ops.state import read_json
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config',required=True,help='Reviewed schema-2 read API configuration')
    parser.add_argument('--activation-config',required=True,help='Reviewed activation bindings/routes and fee policy')
    parser.add_argument('--request',required=True,help='JSON typed request file; public wallet address only')
    args=parser.parse_args()
    try:
        config=read_json(args.config,encoding='utf-8')
        activation_config=read_json(args.activation_config,encoding='utf-8')
        request=read_json(args.request,encoding='utf-8')
        if any(not isinstance(value,dict) for value in (config,activation_config,request)):
            raise ValueError('Reviewed input must be a JSON object')
        p=Projection(config)
        service=ActivationTransactions(p,activation_config)
        result=service.prepare(request)
    except Exception:
        parser.exit(1,'Activation preparation unavailable; verify input, reviewed configuration and RPC capability.\n')
    print(json.dumps(result,indent=2))


if __name__=='__main__': main()
