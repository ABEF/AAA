"""Bounded ZZZ-in price movement for the synthetic sparse V12 scenario only.

Isolate a test trader's exact-target refusal from a pool or protocol failure.
No public RPC, signing, submitted calls, runtime overrides or production routing.
"""
import json
from pathlib import Path

from series import STAMP, DAY, accounting, hash_rows, need, number, prices, screen, selector, walk
from fixture import PLAN, RPCError
from measure import digest

CACHE = Path('cache-q03-fullgraph-20261203')
ACTOR = 'd43db421c79ed1124e489f6e3f2619188c33d489a6d56d350e74f38d8f326716'
CAP = 12_000_000 * 10**18
PPM = 1_000_000
Q96 = 1 << 96
MOD = 1 << 256


def _trader(s):
    plan = screen.load(CACHE/'RECONSTRUCTION_PLAN_PRIVATE.json', PLAN)
    source, = [r for r in plan['actions'] if r['number'] == 1367]
    sender = source['row']['submitted']['from']
    actor = s.a['external_actor']
    # The source has a single immutable (the fixture owner). Verify all six
    # copies against the pinned compiled template and the actual runtime.
    artifact = screen.load(CACHE/'actor-compile-001/ACTOR_ARTIFACT.json', ACTOR)
    source_hash = json.loads(artifact['metadata'])['sources']['ExternalActor.sol']['keccak256']
    need(digest((CACHE/'ExternalActor.sol').read_bytes()) == source_hash, 'Actor source differs')
    code = s.node.call('eth_getCode', actor, 'latest')[2:]
    template = artifact['evm']['deployedBytecode']['object']
    need('code' not in s.state.get(actor, {}) and code.count(sender[2:]) == 6 and
         code.replace(sender[2:], '0'*40) == template and
         s.one('external_actor','owner()') == number(sender) and
         s.one('external_actor','pool()') == s.pool, 'Actor runtime or owner differs')
    return sender


def _terms(s, target):
    # Prove a single constant-L step, including bitmap word boundaries.
    # No extrapolation to dynamic fees, hooks, other pools or crossing ticks.
    price, tick, protocol, fee = s.get('state_view','getSlot0(bytes32)',s.pool)
    cfg = s.get('pools','accounting(bytes32)',s.pool)
    spacing = cfg[3]
    upper = s.get('liquidity','ticks(uint256)',s.current[0])[1]
    need(cfg[:2] == list(s.legs) and cfg[2] == fee == 10020 and protocol == cfg[4] == 0
         and spacing == 200 and 0 <= tick < upper <= 887272 and upper % spacing == 0
         and accounting._sqrt(tick) <= price < accounting._sqrt(tick+1)
         and price < target < accounting._sqrt(upper), 'Unsupported price path')
    first, last = tick//spacing, upper//spacing
    need(first//256 == last//256, 'Price path spans bitmap words')
    bitmap = s.one('state_view','getTickBitmap(bytes32,int16)',s.pool,first//256)
    mask = (1 << (last-first)) - 1
    need((bitmap >> (first%256+1)) & mask == 1 << (last-first-1),
         'Active liquidity can change before target')
    liquidity = s.one('state_view','getLiquidity(bytes32)',s.pool)
    need(0 < liquidity < 2**128, 'Missing active market liquidity')
    return price, liquidity, fee


def _required(start, end, liquidity, fee):
    # Positive token1 input rounds up, then account for the exact pool fee.
    net = ((end-start)*liquidity + Q96-1)//Q96
    gross = (net*PPM + (PPM-fee)-1)//(PPM-fee)
    need((gross-1)*(PPM-fee)//PPM < net <= gross*(PPM-fee)//PPM, 'Input rounding')
    return net, gross


def _eth_out(start, end, liquidity):
    return liquidity * Q96 * (end-start) // (end*start)


def _rollback(s, sender):
    return hash_rows([s.state, s.group_now(), s.spot(), s.legs_now(), s.snapshot(),
                      s.full_rights(), s.cash(sender,0), s.cash(sender,s.legs[1]),
                      s.one('zzz','allowance(address,address)',number(sender),
                            number(s.a['external_actor']))])


def _refusal(s, tx, start, interim, eth_out):
    sender, actor = tx['from'], s.a['external_actor']
    before = _rollback(s,sender)
    try:
        s.call('eth_estimateGas', tx)
    except RPCError:
        pass  # Confirm the cause below, never classify an opaque RPC error alone.
    else:
        raise ValueError('Unreachable target unexpectedly estimated')
    trace = s.trace(tx)
    need(trace['input'] == tx['data'] and trace['to'] == actor and trace['from'] == sender
         and trace.get('error') and trace['output'] == selector('InvalidActorState()')
         and all(not k.get('error') for k in list(walk(trace))[1:]), 'Wrong failing frame')
    direct = trace['calls']
    get = s.tx(sender,'state_view','getSlot0(bytes32)',s.pool)['data']
    reads = [f for f in direct if f['to'] == s.a['state_view'] and f['input'] == get]
    unlock, = [f for f in direct if f['to'] == s.a['pool_manager']
               and f['input'][:10] == selector('unlock(bytes)')]
    need(len(reads) == 2 and reads[0] is direct[0] and reads[1] is direct[-1] and
         [accounting._words(f['output'])[0] for f in reads] == [start,interim] and
         accounting._words(unlock['output']) == [32,64,eth_out,MOD-CAP],
         'Missing successful settlement followed by the final target check')
    diff = s.trace(tx,True)
    need(set(diff) == {'pre','post'} and set(diff['pre']) == set(diff['post']) == {sender}
         and set(diff['post'][sender]) == {'nonce'} and _rollback(s,sender) == before,
         'Rejected movement changed the approved baseline')
    s.rejections.append(['wide target after successful pool settlement','InvalidActorState'])
    return before


def check_falling_move(s, target):
    """Demonstrate the refusal, then two explicitly priced, separate fixture fills."""
    head = s.node.head()
    need(not head['transactions'] and number(head['timestamp']) == s.stamp == STAMP+10*DAY
         and head['stateRoot'] == s.head['stateRoot'] and not s.node.reconstruct,
         'Wrong synthetic time or state')
    sender = _trader(s)
    actor = number(s.a['external_actor'])
    start, liquidity, fee = _terms(s,target)
    net, gross = _required(start,target,liquidity,fee)
    interim = start + (CAP*(PPM-fee)//PPM)*Q96//liquidity
    need(start < interim < target and CAP < net and
         _required(start,interim,liquidity,fee)[1] == CAP, 'Expected input-limited movement')

    def allowance():
        return s.one('zzz','allowance(address,address)',number(sender),actor)

    def approve(amount):
        need(0 < amount <= CAP and not allowance(), 'Existing allowance or excess budget')
        s.step('approve test trade',s.tx(sender,'zzz','approve(address,uint256)',actor,amount))
        need(allowance() == amount, 'Unexpected test allowance')

    def order(end, amount):
        return dict(s.tx(sender,'external_actor','moveTo(uint160,uint256)',end,amount),value='0x0')

    approve(CAP)
    approved = _refusal(s,order(target,CAP),start,interim,_eth_out(start,interim,liquidity))
    need(allowance() == CAP, 'Separate approval lost')
    prior = s.group_now()
    fills = []
    for i, end in enumerate((interim,target)):
        spot, depth, rate = _terms(s,end)
        need((spot,depth,rate) == (start if i == 0 else interim,liquidity,fee),
             'Market terms changed before the next simulated trade')
        _, amount = _required(spot,end,depth,rate)
        eth = _eth_out(spot,end,depth)
        if i:
            approve(amount)
        need(eth > 0 and allowance() == amount <= CAP, 'Wrong budget for reachable price')
        cash, tokens = s.cash(sender,0), s.cash(sender,s.legs[1])
        output, _ = s.step('bounded test trade',order(end,amount))
        need(output == [eth, MOD-amount] and s.spot() == end and not allowance()
             and s.cash(sender,0) == cash+eth and s.cash(sender,s.legs[1]) == tokens-amount
             and s.group_now() == prior and s.full_rights() == s.last_rights,
             'Fill, allowance or NFT rights mismatch')
        prices(s,end)
        fills.append(dict(sqrt_x96=str(end),zzz_in=str(amount),eth_out=str(eth),
                          reused_approval=(i == 0)))
    s.results['market_move'] = dict(
        actor_artifact_sha256=ACTOR, time=s.stamp, start_x96=str(start), target_x96=str(target),
        active_liquidity=str(liquidity), fee_ppm=fee, protocol_fee_ppm=0,
        initialized_ticks_crossed=0, required_before_fee=str(net), required_with_fee=str(gross),
        cap_per_order=str(CAP), shortfall=str(gross-CAP), reverted_intermediate_x96=str(interim),
        reverted_zzz_in=str(CAP), reverted_eth_out=str(_eth_out(start,interim,liquidity)),
        failed_check='ExternalActor.moveTo afterPrice != limit', sender_nonce_only=True,
        approved_baseline_sha256=approved, recovered_fills=fills, final_allowance='0')
