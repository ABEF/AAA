"""Decode only the reviewed Entry/Vault/manager call path from a bounded trace.

RPC traces are observations, not execution proofs. Never infer new LP from a
before/after bucket NAV: repricing and incumbent compound would contaminate it.
"""
from __future__ import annotations
import re

from frontend_api.service import ProjectionError, ZERO, _address_word, _quantity
from frontend_api.transaction_gas import wei_quantity
from zzz_ops.abi import address, calldata, decode_words, keccak256

EXECUTE_DIRECT_V3 = 'executeReviewed((uint256,bytes32,address,uint256,uint128,uint256,bool),uint16,bytes32)'
EXECUTE = 'execute((uint256,bytes32,address,uint256,bytes32,uint256,uint128,uint256,bool))'
EXECUTE_REVIEWED_V2 = 'executeReviewed((uint256,bytes32,address,uint256,bytes32,uint256,uint128,uint256,bool),uint16,bytes32)'
EXECUTE_REVIEWED = 'executeReviewed((uint256,bytes32,address,uint256,bytes32,uint256,uint128,uint256,bool),uint16)'
LEGACY_RESULT = 'contributionResult(uint256,uint256,uint256,uint256,uint256,uint256,uint16)'
RESULT = 'contributionResult(uint256,uint256,uint256,uint256,uint256,uint256,uint256,uint16)'
CONFIGURABLE_RESULT = 'contributionResult(uint256,uint256,uint256,uint256,uint256,uint256,uint256,uint32)'
VALUE = 'value(address,uint256)'
MINT = 'mint(bytes32,int24,int24,uint256,uint256,uint128,uint256)'
INCREASE = 'increase(bytes32,uint256,uint256,uint256,uint128,uint256)'
BALANCE = 'balance(bytes32,uint256,uint256,uint256,uint256)'
PORTFOLIO_CREATED = '0x'+keccak256(b'PortfolioCreated(uint256,uint256,bytes32)').hex()
SOURCE = '0x' + keccak256(b'SourceContributed(address,uint256,bytes32,address,uint256,uint256,address,uint256,bool)').hex()
SHARES = '0x' + keccak256(b'SharesAdded(uint256,uint256,uint256,uint256)').hex()
VERIFIED = '0x' + keccak256(b'ContributionVerified(uint256,uint256,uint256,uint256,uint256,uint256,uint160,bytes32)').hex()
BEGIN_ENTRY = 'beginEntry(uint256,bytes32,address,uint256)'
BEGIN_ENTRY_REVIEWED_V2 = 'beginEntryReviewed(uint256,bytes32,address,uint256,uint16,bytes32)'
BEGIN_ENTRY_REVIEWED = 'beginEntryReviewed(uint256,bytes32,address,uint256,uint16)'
BEGIN_PRICING = 'begin(uint256,uint256,uint256,uint256,uint32)'
FINISH_PRICING = 'finish(uint256,uint256,uint256,uint256,uint256,uint256,uint256,uint32)'
NAV_PRICING = 'contributionNav(uint256)'
VALIDATE_PRICING = 'validateContribution(uint256,uint256,uint256,uint256,uint128,bool)'
MAX_FRAMES = 8192


def selector(signature):
    return '0x' + keccak256(signature.encode()).hex()[:8]


def words(raw, length):
    result = decode_words(raw)
    if len(result) != length:
        raise ProjectionError('Unexpected activation ABI length')
    return result


def request_data(identifier, pool, source, amount, route, minimum_out, minimum_lp, deadline, increase,
                 *, review_policy_version=0, maximum_loss_bps=None,expected_contribution_policy=None,routing_version=1):
    if type(routing_version) is not int or routing_version not in (1,2,3):
        raise ValueError('Unsupported Entry routing ABI')
    if routing_version == 3 and (review_policy_version != 2 or route != '0x'+'0'*64 or
            type(minimum_out) is not int or minimum_out != 0 or type(increase) is not bool):
        raise ValueError('Direct Entry3 has no conversion route or minimum output')
    # One STATIC tuple has no dynamic offset. Zero source is native ETH.
    values = (identifier, int(pool, 16), int(source, 16), amount, int(route, 16),
              minimum_out, minimum_lp, deadline, int(increase))
    if any(type(x) is not int or not 0 <= x < 2**256 for x in values) or not 0 < minimum_lp < 2**128:
        raise ValueError('Invalid Entry tuple')
    if type(review_policy_version) is not int or review_policy_version not in (0,1,2):
        raise ValueError('Unsupported Entry review-policy profile')
    if review_policy_version in (1,2):
        if type(maximum_loss_bps) is not int or not 0 <= maximum_loss_bps <= 1000:
            raise ValueError('Invalid reviewed Entry maximum loss')
        if review_policy_version==2:
            if not isinstance(expected_contribution_policy,str) or not re.fullmatch(r'0x[0-9a-fA-F]{64}',expected_contribution_policy) or int(expected_contribution_policy,16)==0:
                raise ValueError('Reviewed Entry2 requires an exact nonzero contribution policy')
            if routing_version == 3:
                direct_values=(identifier,int(pool,16),int(source,16),amount,minimum_lp,deadline,int(increase))
                return selector(EXECUTE_DIRECT_V3)+''.join(f'{x:064x}' for x in (*direct_values,maximum_loss_bps,int(expected_contribution_policy,16)))
            return selector(EXECUTE_REVIEWED_V2)+''.join(f'{x:064x}' for x in (*values,maximum_loss_bps,int(expected_contribution_policy,16)))
        if expected_contribution_policy is not None:raise ValueError('Historical Entry cannot adopt protocol policy')
        return selector(EXECUTE_REVIEWED) + ''.join(f'{x:064x}' for x in (*values,maximum_loss_bps))
    if maximum_loss_bps is not None or expected_contribution_policy is not None:
        raise ValueError('Legacy Entry cannot encode a reviewed maximum')
    return selector(EXECUTE) + ''.join(f'{x:064x}' for x in values)


def successful(frame):
    if not isinstance(frame, dict) or frame.get('error') or frame.get('revertReason'):
        raise ProjectionError('Activation simulation reverted or has an invalid frame')
    return frame


def child(frame, caller, target, signature, kind):
    matches = [x for x in frame.get('calls', []) if x.get('from', '').lower() == caller and
               x.get('to', '').lower() == target and x.get('input', '').lower().startswith(selector(signature))]
    if len(matches) != 1 or matches[0].get('type') != kind:
        raise ProjectionError('Missing or ambiguous reviewed activation call')
    return successful(matches[0])


def event(frame, emitter, topic, indexed, count):
    found = [x for x in frame.get('logs', []) if x.get('address', '').lower() == emitter and
             x.get('topics', [None])[:1] == [topic]]
    if len(found) != 1:
        raise ProjectionError('Missing or ambiguous contribution event')
    item = found[0]
    if item.get('removed', False) is not False or item.get('topics') != [topic] + indexed:
        raise ProjectionError('Contribution event identity mismatch')
    return words(item.get('data'), count)


def static_data(signature, *values):
    return selector(signature)+''.join(f'{int(v,16) if isinstance(v,str) else v:064x}' for v in values)


def lp_execution_frame(mint,pins,request,create):
    """Fresh accounting5 measures only the exact fixed Executor child call.

    Manager's later Policy.recordApplied reads are not marginal deployment;
    they must never be mistaken for before/after LP liquidity observations.
    """
    if request.get('accounting_version',1) not in (5,6,7):return mint,pins['liquidity']
    routing = 3 if request.get('execution_price_version',0) else 2
    if request.get('lp_routing_version')!=routing or request.get('portfolio_version')!=(2 if request.get('accounting_version') in (6,7) else 1):
        raise ProjectionError('Accounting5 trace requires explicit portfolio1/routing2')
    executor=pins['lp_position_executor'];method=MINT if create else INCREASE
    executed=child(mint,pins['liquidity'],executor,method,'CALL')
    if (executed.get('input','').lower()!=mint.get('input','').lower() or
            executed.get('output')!=mint.get('output') or
            wei_quantity(executed.get('value','0x0'))!=wei_quantity(mint.get('value','0x0'))):
        raise ProjectionError('Accounting5 typed Executor call differs from its Manager wrapper')
    return executed,executor


def execution_price_witness(root,begun,ended,pins,req):
    """Fresh explicit context brackets all Entry funds and callback movement.

    Standalone observational priceBounds stays live. Only executionBounds is
    a captured transaction basis; old trace profiles never adopt this graph.
    """
    helper=pins['contribution_pricing'];oracle=pins['oracle']
    opened=child(begun,helper,oracle,'beginExecution(address)','CALL')
    closed=child(ended,helper,oracle,'endExecution()','CALL')
    if (opened.get('input','').lower()!=calldata('beginExecution(address)',req['token1']) or
            opened.get('output','0x')!='0x' or closed.get('input','').lower()!=calldata('endExecution()') or
            closed.get('output','0x')!='0x'):
        raise ProjectionError('Execution-price context identity or closure differs')
    begin_changes=[x for x in begun.get('calls',[]) if x.get('type')!='STATICCALL']
    end_changes=[x for x in ended.get('calls',[]) if x.get('type')!='STATICCALL']
    if not begin_changes or begin_changes[0] is not opened or not end_changes or end_changes[-1] is not closed:
        raise ProjectionError('Execution-price context does not bracket Pricing callbacks')
    ordered=[]
    def visit(frame):
        ordered.append(frame)
        for nested in frame.get('calls',[]):visit(nested)
    visit(root)
    starts=[x for x in ordered if x.get('to','').lower()==oracle and
            x.get('input','')[:10].lower()==selector('beginExecution(address)')]
    ends=[x for x in ordered if x.get('to','').lower()==oracle and
          x.get('input','')[:10].lower()==selector('endExecution()')]
    if starts!=[opened] or ends!=[closed]:
        raise ProjectionError('Duplicate or foreign execution-price context boundary')
    first=next(i for i,x in enumerate(ordered) if x is opened)
    last=next(i for i,x in enumerate(ordered) if x is closed)
    observed=set()
    for index,frame in enumerate(ordered):
        if frame.get('from','').lower()!=helper or frame.get('to','').lower()!=oracle:continue
        signature=frame.get('input','')[:10].lower()
        if signature==selector('priceBounds(address)'):
            raise ProjectionError('Fresh execution pricing cannot reread a live valuation basis')
        if signature!=selector('executionBounds(address)'):continue
        successful(frame)
        asset=_address_word(words('0x'+frame['input'][10:],1)[0],native=True)
        expected=req['reviewed_price_bounds'].get(asset)
        if (expected is None or frame.get('type')!='STATICCALL' or not first<index<last or
                words(frame.get('output'),3)!=[f'{expected["lower"]:064x}',f'{expected["upper"]:064x}',expected['fingerprint'][2:]]):
            raise ProjectionError('Execution-price bounds differ from the initial reviewed sources')
        observed.add(asset)
    if not set(req['reviewed_price_bounds'])<=observed:
        raise ProjectionError('Initial captured execution-price bounds are missing')


def _verify_contribution_plan(frame, plan, balances, req):
    """Match the V12 planner to this entrant, live range and observed settlement."""
    a0, a1 = req['_contribution_amount0'], req['_contribution_amount1']
    lo, hi = req['_ticks']
    expected_input = static_data('plan(bytes32,int24,int24,uint256,uint256)', req['pool'],
                                 lo % 2**256, hi % 2**256, a0, a1)
    execution = req['lp_execution']
    if frame['input'].lower() != expected_input or plan[7] != execution['execution_revision']:
        raise ProjectionError('Contribution plan target, ticks, budget or revision differs')
    venue, direction, amount, output, minimum, post, target = plan[:7]
    if not 0 < target < 2**160:
        raise ProjectionError('Invalid contribution plan destination price')
    if amount:
        if ('0x' + f'{venue:064x}' not in execution['execution_pools'] or
                not 0 < minimum <= output < 2**127 or amount > 2**127 or
                amount > (a0 if direction else a1) or
                venue == int(req['pool'], 16) and target != post):
            raise ProjectionError('Contribution swap is inconsistent with the reviewed route or budget')
    elif any(plan[:6]):
        raise ProjectionError('Unexpected trade fields in a no-swap contribution')
    expected = [a0 - amount, a1 + output] if direction else [a0 + output, a1 - amount]
    if balances != expected:
        raise ProjectionError('Balanced assets differ from the exact entrant swap amounts')
    # The second trace tightens the caller minimum only. Neither route nor
    # quantity can drift between two simulations of this same pinned block.
    if req.setdefault('_contribution_plan', tuple(plan)) != tuple(plan):
        raise ProjectionError('Same-snapshot contribution plan changed')


def _verify_increase_debts(price, ticks, added, spent):
    """Match both gross v4 debts for the existing main, without trusting a helper trace."""
    from zzz_ops.tick_math import MIN_SQRT, MAX_SQRT, MIN_TICK, MAX_TICK, sqrt_price_at_tick
    lower, upper = ticks
    if not (MIN_SQRT <= price < MAX_SQRT and MIN_TICK <= lower < upper <= MAX_TICK and
            0 < added < 2**128):
        raise ProjectionError('Invalid main LP debt inputs')
    a, b = sqrt_price_at_tick(lower), sqrt_price_at_tick(upper)
    mark = min(b, max(a, price))
    # v4 rounds principal owed UP, unlike portfolio valuation. For positive
    # integers ceil(ceil(n / b) / mark) == ceil(n / (b * mark)).
    denominator = b * mark
    eth = ((added << 96) * (b - mark) + denominator - 1) // denominator
    zzz = (added * (mark - a) + (1 << 96) - 1) >> 96
    if spent != (eth, zzz):
        raise ProjectionError('Main LP increase differs from gross ETH or ZZZ debt')


def pricing_witness(root,vault,check,pins,req,gross,economics,verify_historical):
    """Match the native dual-price phase machine; never reinterpret old traces."""
    helper=pins['contribution_pricing'];budget=pins['budget'];bucket=req['bucket']
    input_usd,supply,incumbent_nav,incumbent_deployed,deployed,idle,limits=economics
    if check.get('type')!='CALL':raise ProjectionError('Dual-price result must execute its authenticated phase transition')
    reviewed=req.get('review_policy_version',0) in (1,2)
    begin_signature=BEGIN_ENTRY_REVIEWED_V2 if req.get('review_policy_version')==2 else BEGIN_ENTRY_REVIEWED if reviewed else BEGIN_ENTRY
    begin_args=(req['id'],req['pool'],req['source'],req['amount'])+((req['maximum_loss_bps'],) if reviewed else ())+((req['expected_contribution_policy'],) if req.get('review_policy_version')==2 else ())
    begun=child(root,pins['entry'],helper,begin_signature,'CALL')
    if (begun['input'].lower()!=static_data(begin_signature,*begin_args) or
            int(words(begun.get('output'),1)[0],16)!=gross):
        raise ProjectionError('Original source was not captured before external contribution calls')
    changing=[x for x in root.get('calls',[]) if x.get('type') not in ('STATICCALL',)]
    ended=child(root,pins['entry'],helper,'endEntry()','CALL')
    if not changing or changing[0] is not begun or changing[-1] is not ended or ended.get('output','0x')!='0x':
        raise ProjectionError('Contribution pricing does not bracket all Entry callbacks')
    execution_price=req.get('execution_price_version',0)==1
    if execution_price:execution_price_witness(root,begun,ended,pins,req)
    validation=child(vault,pins['vault'],budget,VALIDATE_PRICING,'CALL')
    packed=req['_contribution_amount0'] | (req['_contribution_amount1'] << 128)
    expected=static_data(VALIDATE_PRICING,req['id'],bucket,gross,packed,req['minimum_lp'],int(not req['increase']))
    if validation['input'].lower()!=expected:
        raise ProjectionError('Raw contribution amounts differ from the captured pricing context')
    admitted=words(validation.get('output'),3)
    if (_address_word(admitted[0],native=True)!=req['token0'] or _address_word(admitted[1],native=True)!=req['token1'] or int(admitted[2],16)!=limits):
        raise ProjectionError('Captured source pair or execution policy differs')
    begin=child(validation,budget,helper,BEGIN_PRICING,'CALL')
    if begin['input'].lower()!=static_data(BEGIN_PRICING,req['id'],bucket,packed,gross,limits) or begin.get('output','0x')!='0x':
        raise ProjectionError('Budget did not authenticate the exact contribution pricing context')
    finish=child(check,budget,helper,FINISH_PRICING,'CALL')
    if finish['input'].lower()!=selector(FINISH_PRICING)+check['input'][10:].lower() or finish.get('output')!=check.get('output'):
        raise ProjectionError('Pricing result differs from the Vault accounting result')
    calls=vault.get('calls',[])
    navs=[x for x in calls if x.get('from','').lower()==pins['vault'] and x.get('to','').lower()==budget and
        x.get('input','').lower().startswith(selector(NAV_PRICING))]
    if len(navs)!=3:raise ProjectionError('Missing bounded contribution NAV phases')
    nav_values=[]
    for frame in navs:
        successful(frame)
        nested=child(frame,budget,helper,NAV_PRICING,'CALL')
        if (frame.get('type')!='CALL' or frame['input'].lower()!=calldata(NAV_PRICING,bucket) or
                nested['input'].lower()!=frame['input'].lower() or nested.get('output')!=frame.get('output')):
            raise ProjectionError('Contribution NAV phase differs from its immutable helper')
        nav_values.append([int(w,16) for w in words(frame.get('output'),2)])
    mint_calls=[x for x in calls if x.get('from','').lower()==pins['vault'] and x.get('to','').lower()==pins['liquidity'] and
        x.get('input','')[:10].lower() in (selector(MINT),selector(INCREASE))]
    if len(mint_calls)!=1:raise ProjectionError('Ambiguous LP deployment inside pricing phases')
    index=lambda frame:next(i for i,item in enumerate(calls) if item is frame)
    order=[index(x) for x in [validation,*navs,check]]
    if not order[0]<order[1]<order[2]<index(mint_calls[0])<order[3]<order[4]:
        raise ProjectionError('Contribution pricing phases are reordered')
    buckets=[x for x in calls if x.get('from','').lower()==pins['vault'] and x.get('to','').lower()==budget and
        x.get('input','').lower().startswith(selector('valueBucket(uint256,uint256,uint256)'))]
    if len(buckets)!=(2 if supply else 1):raise ProjectionError('Missing exact incumbent compound valuation')
    values=[]
    for frame in buckets:
        successful(frame)
        args=words('0x'+frame['input'][10:],3)
        nested=child(frame,budget,helper,'valueBucket(uint256,uint256,uint256)','STATICCALL')
        if (frame.get('type')!='STATICCALL' or int(args[0],16)!=bucket or nested['input'].lower()!=frame['input'].lower() or nested.get('output')!=frame.get('output')):
            raise ProjectionError('Compound valuation differs from the captured price vector')
        values.append(int(words(frame.get('output'),1)[0],16))
    if not index(mint_calls[0])<index(buckets[-1])<index(navs[2]) or supply and not index(navs[0])<index(buckets[0])<index(navs[1]):
        raise ProjectionError('Incumbent compound values are outside their captured phases')
    fresh=values[0] if supply else 0;late=values[-1]
    capped=req.get('lp_routing_version',0) in (1,2,3)
    expected_deployed=nav_values[1][0] if capped else nav_values[1][0]+nav_values[0][1]+fresh
    expected_nav=nav_values[1][0]+nav_values[0][1]+fresh+late
    if (incumbent_deployed!=expected_deployed or incumbent_nav!=expected_nav or [deployed,idle]!=nav_values[-1]):
        raise ProjectionError('Incremental LP accounting includes repricing or incumbent assets')
    if capped:
        balanced=child(vault,pins['vault'],pins['liquidity'],BALANCE,'CALL')
        expected=static_data(BALANCE,req['pool'],req['old_lp_id'],req['_contribution_amount0'],req['_contribution_amount1'],req['deadline'])
        if (balanced['input'].lower()!=expected or
                wei_quantity(balanced.get('value','0x0'))!=(req['_contribution_amount0'] if req['token0']==ZERO else 0) or
                not index(navs[0])<index(balanced)<index(navs[1])):
            raise ProjectionError('LP balancing did not isolate the exact entrant budget')
        balances=[int(value,16) for value in words(balanced.get('output'),2)]
        if execution_price:
            planner=('plan(bytes32,int24,int24,uint256,uint256)',
                     'planReplacement(bytes32,int24,int24,uint256,uint256,uint16,uint256[4])')
            plans=[frame for frame in balanced.get('calls',[]) if frame.get('from','').lower()==pins['liquidity'] and
                   frame.get('to','').lower()==pins['balancing_router'] and
                   frame.get('input','')[:10].lower() in tuple(selector(sig) for sig in planner)]
            if len(plans)!=1 or plans[0].get('type')!='CALL':
                raise ProjectionError('Missing explicit routing3 market-state plan')
            plan=[int(value,16) for value in words(successful(plans[0]).get('output'),14)]
            if (plan[1] not in (0,1) or plan[7]>=2**64 or plan[9]>=2**160 or
                    plan[11]>=2**24 or plan[12]>=2**24 or plan[13]>=2**128):
                raise ProjectionError('Malformed routing3 market-state plan')
            tick=plan[10] if plan[10]<2**255 else plan[10]-2**256
            if not -887272<=tick<=887272 or plan[2] and (plan[0]==0 or plan[5]!=plan[9] or plan[9]==0):
                raise ProjectionError('Routing3 market-state plan differs from its swap output')
            if plan[2]:
                from zzz_ops.tick_math import validate_slot0
                try:validate_slot0(plan[9],tick,plan[11],plan[12])
                except ValueError as exc:raise ProjectionError('Routing3 plan has inconsistent physical market state') from exc
            elif any(plan[9:]):
                raise ProjectionError('No-swap routing3 plan contains an unexpected market transition')
            if req.get('mint_integration_version') == 3:
                _verify_contribution_plan(plans[0], plan, balances, req)
        req['_lp_balanced']=balances
        contexts=[x for x in calls if x.get('from','').lower()==pins['vault'] and x.get('to','').lower()==budget and
            x.get('input','')[:10].lower()==selector('balanceContext(uint256)')]
        if len(contexts)!=2 or not index(navs[0])<index(contexts[0])<index(balanced)<index(contexts[1])<index(navs[1]):
            raise ProjectionError('Atomic balancing policy guards are missing or reordered')
        for frame in contexts:
            successful(frame)
            nested=child(frame,budget,pins['liquidity'],'balanceContext(bytes32)','STATICCALL')
            if (frame.get('type')!='STATICCALL' or frame['input'].lower()!=calldata('balanceContext(uint256)',bucket) or
                    nested['input'].lower()!=calldata('balanceContext(bytes32)',req['pool']) or
                    nested.get('output')!=frame.get('output') or not int(words(frame.get('output'),1)[0],16)):
                raise ProjectionError('Atomic balancing policy boundary differs from the reviewed call path')
        if contexts[0].get('output')!=contexts[1].get('output'):
            raise ProjectionError('Atomic balancing policy changed across callbacks')
        mint_params=words('0x'+mint_calls[0]['input'][10:],7 if req['old_lp_id']==0 else 6)
        offset=3 if req['old_lp_id']==0 else 2
        if [int(value,16) for value in mint_params[offset:offset+2]]!=balances:
            raise ProjectionError('LP deployment includes incumbent idle or compound assets')
        if any(x.get('from','').lower()==pins['vault'] and x.get('to','').lower()==pins['liquidity'] and
                x.get('input','')[:10].lower()==selector('swap(bytes32,bool,uint256,uint256,uint256)') for x in calls):
            raise ProjectionError('LP contribution bypassed atomic balancing')
    initial={};final={};epoch=None;epochs=[]
    exact_epoch_phases=req.get('accounting_version')==7 and not execution_price
    for frame in finish.get('calls',[]):
        if frame.get('from','').lower()!=helper:continue
        if execution_price and ((frame.get('to','').lower()==budget and frame.get('input','')[:10].lower()==selector('compositionEpoch(uint256)')) or
                (frame.get('to','').lower()==pins['fees'] and frame.get('input','')[:10].lower()==selector('compoundBalance(uint256,address)'))):
            raise ProjectionError('Fresh fixed-pair execution cannot adopt historical compound phases')
        if frame.get('to','').lower()==budget and frame.get('input','')[:10].lower()==selector('compositionEpoch(uint256)'):
            successful(frame)
            if ((not exact_epoch_phases and epoch is not None) or
                    frame.get('type')!='STATICCALL' or frame['input'].lower()!=calldata('compositionEpoch(uint256)',bucket)):
                raise ProjectionError('Invalid historical compound epoch boundary')
            epoch=int(words(frame.get('output'),1)[0],16)
            if epoch>=2**64:raise ProjectionError('Historical compound epoch exceeds uint64')
            if exact_epoch_phases:
                if len(epochs)>=(2 if supply else 1) or epochs and epoch!=epochs[0]:
                    raise ProjectionError('Invalid historical compound epoch boundary')
                epochs.append(epoch)
        if frame.get('to','').lower()!=pins['fees'] or frame.get('input','')[:10].lower()!=selector('compoundBalance(uint256,address)'):
            continue
        successful(frame);args=words('0x'+frame['input'][10:],2);token=_address_word(args[1],native=True)
        if exact_epoch_phases:
            if not supply or not epochs or not epoch or token in (req['token0'],req['token1']):
                raise ProjectionError('Invalid historical compound observation')
            phase=initial if len(epochs)==1 else final
        else:phase=initial if epoch is None else final
        amount=int(words(frame.get('output'),1)[0],16)
        if frame.get('type')!='STATICCALL' or int(args[0],16)!=bucket or token in phase:
            raise ProjectionError('Invalid historical compound observation')
        phase[token]=amount
    # Historical profile7 always checked _historicalMarks. The explicit fresh
    # execution profile proves a fixed pair and has no foreign-currency phase.
    if not execution_price and ((exact_epoch_phases and (len(epochs)!=(2 if supply else 1) or not supply and epoch!=0)) or
            (not exact_epoch_phases and bool(supply)!=(epoch is not None)) or
            epoch==0 and (final or exact_epoch_phases and initial) or not supply and final):
        raise ProjectionError('Historical compound denomination does not match the captured epoch')
    expected={token:amount for token,amount in initial.items() if token not in (req['token0'],req['token1'])}
    if epoch and final!=expected:
        raise ProjectionError('Historical compound changed between marking and share issuance')
    historical=[(token,amount,None) for token,amount in final.items() if amount]
    historical_value=0
    if historical:
        if verify_historical is None:raise ProjectionError('Historical dual-price compound is unreviewed')
        historical_value=verify_historical(historical)
        if type(historical_value) is not int or historical_value<0:raise ProjectionError('Invalid historical compound value')
    recorded=event(finish,helper,VERIFIED,['0x'+f'{req["id"]:064x}','0x'+f'{bucket:064x}'],6)
    lo,upper,marginal,net,spot,basis_hash=map(lambda w:int(w,16),recorded)
    issued,actual_net=map(lambda w:int(w,16),words(check.get('output'),2))
    if (lo!=gross or upper!=req['upper_input_usd'] or marginal!=deployed-incumbent_deployed or net!=actual_net or
            not 0<spot<2**160 or basis_hash==0):
        raise ProjectionError('Contribution verification event differs from measured LP and original source bounds')
    # Each later guard must observe the same source/pair policy and rounds as
    # the independently reviewed preparation snapshot, never a callback price.
    stack=[] if execution_price else [begun,begin,*navs,finish,ended];observed=set()
    while stack:
        frame=stack.pop();stack.extend(frame.get('calls',[]))
        if frame.get('from','').lower()!=helper or frame.get('to','').lower()!=pins['oracle'] or frame.get('input','')[:10].lower()!=selector('priceBounds(address)'):
            continue
        successful(frame);asset=_address_word(words('0x'+frame['input'][10:],1)[0],native=True)
        if asset in req['reviewed_price_bounds']:
            expected=req['reviewed_price_bounds'][asset]
            if frame.get('type')!='STATICCALL' or words(frame.get('output'),3)!=[f'{expected["lower"]:064x}',f'{expected["upper"]:064x}',expected['fingerprint'][2:]]:
                raise ProjectionError('Captured price or policy fingerprint changed during execution')
            observed.add(asset)
    if not execution_price and not set(req['reviewed_price_bounds'])<=observed:
        raise ProjectionError('Original source and pool price fingerprints are missing')
    return historical_value,upper


def measure(trace, tx, pins, request, gross, max_slippage, verify_historical=None):
    """Return contract-checked marginal deployment, share issuance and LP units."""
    root = successful(trace)
    stack = [(root, 0)]; count = 0
    while stack:
        frame, depth = stack.pop(); count += 1
        if not isinstance(frame, dict) or depth > 64 or count > MAX_FRAMES:
            raise ProjectionError('Activation trace exceeds its bound')
        children = frame.get('calls', [])
        logs = frame.get('logs', [])
        if not isinstance(children, list) or not isinstance(logs, list) or len(logs) > 4096:
            raise ProjectionError('Malformed activation trace')
        if any(not isinstance(x, dict) for x in children + logs):
            raise ProjectionError('Malformed activation trace item')
        for key in ('from', 'to', 'input', 'output', 'type'):
            if key in frame and not isinstance(frame[key], str):
                raise ProjectionError('Malformed activation trace field')
        for log in logs:
            if (not isinstance(log.get('address'), str) or not isinstance(log.get('topics'), list) or
                    any(not isinstance(t, str) for t in log['topics'])):
                raise ProjectionError('Malformed activation trace log')
        stack.extend((x, depth + 1) for x in children)
    if (root.get('type') != 'CALL' or root.get('from', '').lower() != tx['from'] or
            root.get('to', '').lower() != tx['to'] or root.get('input', '').lower() != tx['data'] or
            wei_quantity(root.get('value', '0x0')) != int(tx['value'], 16) or root.get('output', '0x') != '0x'):
        raise ProjectionError('Trace is not the exact unsigned Entry operation')
    gas_used = _quantity(root.get('gasUsed'))
    if not 0 < gas_used <= int(tx['gas'], 16):
        raise ProjectionError('Invalid simulated gas use')
    req = request
    execution_price=req.get('execution_price_version',0)
    if (type(execution_price) is not int or execution_price not in (0,1) or execution_price and
            (req.get('accounting_version')!=7 or req.get('routing_version')!=3 or
             req.get('pricing_version')!=2 or req.get('review_policy_version')!=2 or req.get('lp_routing_version')!=3)):
        raise ProjectionError('Unsupported explicit execution-price trace profile')
    reviewed=req.get('review_policy_version',0)
    expected_data=request_data(req['id'],req['pool'],req['source'],req['amount'],req['route'],
        req['minimum_out'],req['minimum_lp'],req['deadline'],req['increase'],
        review_policy_version=reviewed,maximum_loss_bps=req.get('maximum_loss_bps'),
        expected_contribution_policy=req.get('expected_contribution_policy'),routing_version=req.get('routing_version',1))
    if tx['data'].lower()!=expected_data:
        raise ProjectionError('Unsigned Entry selector or reviewed maximum differs from its explicit profile')
    native_profile = req.get('accounting_version', 1) in (2,3,4,5,6,7)
    dual_pricing = req.get('pricing_version',1)==2
    topic_word = lambda n: '0x' + f'{n:064x}'
    source = event(root, pins['entry'], SOURCE,
                   [topic_word(int(tx['from'], 16)), topic_word(req['id']), req['pool']], 6)
    if (_address_word(source[0], native=True) != req['source'] or int(source[1], 16) != req['amount'] or
            int(source[2], 16) != gross or _address_word(source[3], native=native_profile) != req['output'] or
            int(source[5], 16) != int(req['increase'])):
        raise ProjectionError('Source event differs from authenticated original input')
    acquired = int(source[4], 16)
    if acquired == 0 or acquired < req['minimum_out']:
        raise ProjectionError('Invalid converted output')
    if req['route'] == '0x' + '0' * 64 and acquired != req['amount']:
        raise ProjectionError('Direct input did not preserve its exact amount')
    if req.get('route_kind') == 2:
        converted=child(root,pins['entry'],req['v4_executor'],'execute(bytes32,uint256,uint256,uint256)','CALL')
        expected=calldata('execute(bytes32,uint256,uint256,uint256)',req['route'],req['amount'],req['minimum_out'],req['deadline'])
        if (converted['input'].lower()!=expected or int(words(converted.get('output'),1)[0],16)!=acquired or
                wei_quantity(converted.get('value','0x0'))!=(req['amount'] if req['source']==ZERO else 0)):
            raise ProjectionError('Typed v4 child call differs from exact reviewed conversion')
    a0, a1 = (acquired, 0) if req['output'] == req['token0'] else (0, acquired)
    if dual_pricing:
        if a0>=2**128 or a1>=2**128:raise ProjectionError('Contribution amount exceeds packed raw-asset bounds')
        req['_contribution_amount0']=a0;req['_contribution_amount1']=a1
    signature = ('increase(uint256,uint256,uint256,uint128,uint256)' if req['increase'] else
                 'activate(uint256,bytes32,uint256,uint256,uint128,uint256)')
    args = ((req['id'], a0, a1, req['minimum_lp'], req['deadline']) if req['increase'] else
            (req['id'], req['pool'], a0, a1, req['minimum_lp'], req['deadline']))
    vault = child(root, pins['entry'], pins['vault'], signature, 'CALL')
    if vault['input'].lower() != calldata(signature, *args) or vault.get('output', '0x') != '0x':
        raise ProjectionError('Vault did not receive the exact owner contribution')
    if native_profile and wei_quantity(vault.get('value', '0x0')) != (a0 if req['token0'] == ZERO else 0):
        raise ProjectionError('Vault child call does not carry the exact declared native contribution')
    candidates = [x for x in vault.get('calls', []) if x.get('from','').lower()==pins['vault'] and
                  x.get('to','').lower()==pins['budget'] and
                  x.get('input','')[:10].lower() in (selector(RESULT),selector(LEGACY_RESULT),selector(CONFIGURABLE_RESULT))]
    if len(candidates)!=1 or candidates[0].get('type')!=('CALL' if dual_pricing else 'STATICCALL'):
        raise ProjectionError('Missing or ambiguous reviewed contribution result')
    check = successful(candidates[0])
    configurable = req.get('routing_version',1) in (2,3)
    if configurable != (check['input'][:10].lower()==selector(CONFIGURABLE_RESULT)):
        raise ProjectionError('Contribution result differs from explicit execution-policy profile')
    current = check['input'][:10].lower()!=selector(LEGACY_RESULT)
    values = words('0x'+check['input'][10:],8 if current else 7)
    if current:
        if int(values[0],16)!=req['bucket']:
            raise ProjectionError('Contribution result uses a different bucket')
        values=values[1:]
    input_usd, supply, incumbent_nav, incumbent_deployed, deployed, idle, slippage = [
        int(x, 16) for x in values]
    packed_limits=slippage
    loss=req.get('execution_loss_bps',100)
    if reviewed in (1,2) and (type(req.get('maximum_loss_bps')) is not int or
            not 0 <= loss <= req['maximum_loss_bps'] <= 1000):
        raise ProjectionError('Execution policy exceeds the signed reviewed maximum')
    if configurable:
        if slippage >= 2**32 or slippage >> 16 != loss:
            raise ProjectionError('Contribution execution-loss snapshot differs from reviewed policy')
        slippage &= 65535
    if not 0 <= loss <= (1000 if configurable else 100):
        raise ProjectionError('Invalid reviewed contribution loss cap')
    upper_input=gross
    if dual_pricing:
        if not current or not configurable:raise ProjectionError('Dual pricing requires the current bounded execution-policy profile')
        historical_value,upper_input=pricing_witness(root,vault,check,pins,req,gross,
            (input_usd,supply,incumbent_nav,incumbent_deployed,deployed,idle,packed_limits),verify_historical)
    else:
        # In the pinned current Budget implementation these direct Oracle.value
        # calls are exclusively historicalCompoundValue's non-current currencies.
        # Nested oracle calls from other modules never form part of this witness.
        historical=[];seen=set()
        for call in check.get('calls',[]):
            if call.get('from','').lower()!=pins['budget'] or call.get('to','').lower()!=pins['oracle']:
                continue
            successful(call)
            if not current or not supply or call.get('type')!='STATICCALL' or call.get('input','')[:10].lower()!=selector(VALUE):
                raise ProjectionError('Unexpected historical compound valuation call')
            token_raw,amount_raw=words('0x'+call['input'][10:],2)
            token=_address_word(token_raw,native=native_profile);amount=int(amount_raw,16)
            if token in seen or token in (req['token0'],req['token1']) or amount==0:
                raise ProjectionError('Invalid historical compound currency')
            seen.add(token);value=int(words(call.get('output'),1)[0],16)
            historical.append((token,amount,value))
        historical_value=sum(item[2] for item in historical)
        if historical_value+incumbent_nav>=2**256:
            raise ProjectionError('Historical compound valuation overflow')
        if historical:
            if verify_historical is None:raise ProjectionError('Historical compound feeds are not reviewed')
            verify_historical(historical)
    issued, net = [int(x, 16) for x in words(check.get('output'), 2)]
    floor = upper_input - upper_input * loss // 10000
    if (input_usd != gross or slippage != max_slippage or not 0 < slippage <= (1000 if req.get('lp_routing_version',0) in (1,2,3) else 200) or
            deployed < incumbent_deployed + floor or net != deployed + idle - incumbent_nav or
            net < floor or net < upper_input * (10000 - slippage) // 10000 or
            idle > (deployed + idle) * (req['maximum_idle_bps'] if req.get('accounting_version') in (6,7) else 500) // 10000 or deployed == 0 or
            supply and incumbent_nav == 0):
        raise ProjectionError('Simulated contribution violates its original-source execution budget')
    expected_shares = supply * net // (incumbent_nav + historical_value) if supply else net
    if issued != expected_shares or issued == 0 or issued + supply > 10**36:
        raise ProjectionError('Invalid contribution share issuance')
    share_event = event(vault, pins['vault'], SHARES,
                        [topic_word(req['id']), topic_word(req['bucket'])], 2)
    if [int(x, 16) for x in share_event] != [issued, net]:
        raise ProjectionError('Share event differs from contract accounting')
    # The one mint/increase performed by _put has its own isolated PosM reads.
    # Reads made by harvest/NAV elsewhere in Vault must never be used here.
    create = req['old_lp_id'] == 0
    method = MINT if create else INCREASE
    mint = child(vault, pins['vault'], pins['liquidity'], method, 'CALL')
    params = words('0x' + mint['input'][10:], 7 if create else 6)
    if (params[0] != req['pool'][2:] or int(params[-2], 16) != req['minimum_lp'] or
            int(params[-1], 16) != req['deadline'] or not create and int(params[1], 16) != req['old_lp_id']):
        raise ProjectionError('LP mint/increase parameters differ from the Entry request')
    if native_profile:
        amount0_slot = 3 if create else 2
        expected_value = int(params[amount0_slot], 16) if req['token0'] == ZERO else 0
        if wei_quantity(mint.get('value', '0x0')) != expected_value:
            raise ProjectionError('LP child call does not carry the exact declared native budget')
    output = words(mint.get('output'), 3 if create else 2)
    if req.get('lp_routing_version',0) in (1,2,3) and any(int(used,16)>budget for used,budget in zip(output[1:] if create else output,req['_lp_balanced'])):
        raise ProjectionError('LP deployment spent more than the entrant budget')
    lp_id = int(output[0], 16) if create else req['old_lp_id']
    measurement,operator=lp_execution_frame(mint,pins,req,create)
    if create and req.get('accounting_version',1) in (5,6,7):
        # Entrant funds create only the main. Residual construction is reserved
        # for captured maintenance, not an activation-side inventory repair.
        event(measurement,operator,PORTFOLIO_CREATED,[topic_word(lp_id),topic_word(0),req['pool']],0)
    target_call = calldata('getPositionLiquidity(uint256)', lp_id)
    readings = [x for x in measurement.get('calls', []) if x.get('from', '').lower() == operator and
                x.get('to', '').lower() == pins['position_manager'] and x.get('input', '').lower() == target_call]
    if lp_id == 0 or len(readings) != (1 if create else 2):
        raise ProjectionError('LP liquidity delta is missing or ambiguous')
    values = []
    for x in readings:
        successful(x)
        if x.get('type') != 'STATICCALL':
            raise ProjectionError('Invalid LP measurement call')
        value = int(words(x.get('output'), 1)[0], 16)
        if value >= 2**128:
            raise ProjectionError('LP units exceed uint128')
        values.append(value)
    added = values[-1] - (0 if create else values[0])
    if added < req['minimum_lp'] or added <= 0:
        raise ProjectionError('LP units do not meet the requested minimum')
    if not create and req.get('mint_integration_version') == 3 and execution_price:
        # Both a new activation and a top-up can increase an existing main.
        # The selected venue's price can differ from the destination mark.
        _verify_increase_debts(req['_contribution_plan'][6], req['_ticks'], added,
                               tuple(int(x, 16) for x in output))
    return {'source_usd_18': gross, 'required_deployed_usd_18': floor,
            'marginal_deployed_usd_18': deployed - incumbent_deployed,
            'net_contribution_usd_18': net, 'shares_added_raw': issued,
            'lp_liquidity_added_raw': added, 'lp_token_id': lp_id,
            'converted_amount_raw': acquired, 'simulation_gas_used': gas_used}
