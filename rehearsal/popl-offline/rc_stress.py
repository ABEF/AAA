"""Seven synthetic RC1 replacement epochs, using read-only calls on an owned child.

Governance toggles the residual six times. The final change is ordinary and
requires separate evidence. All transitions use the original fixed predecessor,
bounded per-request overrides and empty blocks. No send method or key.
"""
import argparse
from decimal import Decimal, ROUND_CEILING, localcontext
from functools import lru_cache
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import rc_cold_adjust as adjust
from rc_cold_adjust import (
    CAP, KEEPER, POLICY, REPLACED, RPCError, addr, base, compound, fingerprint,
    lab, ledger, need, number, read, record, rights, sha, words,
)

ADJUST = '016ff4d6dd771295da658af78e88e83e0551dd4f45d5cfa7fbcc6f18a1f809e0'
CONFIRM = 'rebalance_confirmation'
HOLD = 43_200
Q96 = 1 << 96
# Changes in the square-root ratio, in 1/10000ths. Positive means selling ZZZ.
CHANGES = (285, -308, -340, 396, 420, -375)
DELAYS = (163, 138, 187, 252, 208, 271)
SAMPLES = (240, 240, 120)


class Clock(base.ColdNode):
    def tick(self, elapsed):
        need(elapsed in {HOLD, HOLD-1, 1, 301, *DELAYS, *SAMPLES} and
             not self.reconstruct, 'Unexpected interval')
        prev = self.head()
        timestamp = number(prev['timestamp'])+elapsed
        # The inherited laboratory checks listener ownership on both setup calls.
        self.reconstruct = True
        try:
            super(base.ColdNode, self).call('evm_setNextBlockTimestamp', timestamp)
            super(base.ColdNode, self).call('evm_mine')
        finally:
            self.reconstruct = False
        head = self.head()
        need(head['parentHash'] == prev['hash'] and not head['transactions']
             and number(head['timestamp']) == timestamp, 'Unexpected local block')
        return head


@lru_cache(maxsize=32)
def edge(tick):
    need(0 < tick < 200_000, 'Synthetic tick domain')
    with localcontext() as ctx:
        ctx.prec = 100
        value = (Decimal('1.0001') ** tick).sqrt()*Q96
        return int(value.to_integral_value(rounding=ROUND_CEILING))


def principal(leg, spot):
    """Round down on each physical withdrawal before combining the assets."""
    a, b = map(edge, leg['ticks'])
    need(a < b, 'LP boundaries')
    p = max(a, min(spot, b))
    return [leg['size']*(b-p)*Q96//(p*b), leg['size']*(p-a)//Q96]


def value(pair, spot):
    # Mark ZZZ into wei at a common price for both sides of one operation.
    return pair[0] + (pair[1]*Q96*Q96)//(spot*spot)


def total(vectors):
    return [sum(col) for col in zip(*vectors, strict=True)]


class Rehearsal(adjust.Review):
    def inventory(self):
        b = self.book()
        legs = [principal(q, b['spot']) for q in b['legs']]
        for position, amounts in zip(b['positions'], legs, strict=True):
            need(amounts == self.view('liquidity', 'amounts(uint256)', position), 'Leg principal')
        main = b['positions'][0]
        need(total(legs) == self.view('liquidity', 'portfolioAmounts(uint256)', main),
             'Both positions must contribute')
        b['principal'] = legs
        b['capital'] = total(legs + [b['idle'], [item['reserve'] for item in b['assets']]])
        return b

    def trade(self, target, steps):
        origin = self.spot()
        need(steps in (1, 4) and target != origin, 'External order')
        actor = number(self.a['external_actor'])
        for i in range(1, steps+1):
            dest = (origin*(steps-i)+target*i)//steps
            native = target < origin
            cap = (8000 if native else 10_000_000)*base.UNIT
            if not native:
                self.advance('trade approval', self.tx(self.trader, 'zzz',
                             'approve(address,uint256)', actor, cap), True)
            self.advance('external fill', self.tx(self.trader, 'external_actor',
                         'moveTo(uint160,uint256)', dest, cap, value=cap if native else 0))
            need(self.spot() == dest, 'Insufficient external fill')
        self.fills += steps

    def quote(self):
        # Like rc_adjust.sol.inc, use a throwaway projection to obtain the exact
        # main-L floor. Never adopt the probe's state, even on an exception.
        tx = self.rebalance(1)
        trace = self.trace(tx, False)
        need(not trace.get('error'), 'Quote refused '+trace.get('output', '')[:10])
        original = self.state
        old_id = self.group()[1]
        try:
            self.state = base.project(self.node, original, self.trace(tx, True))
            main = self.group()[1]
            size = self.one('position_manager', 'getPositionLiquidity(uint256)', main)
            need(main != old_id and 0 < size < 2**128-1, 'Invalid quote')
            return size
        finally:
            self.state = original

    def allocation(self, before, after, trace):
        fees = total([leg['pending'] for leg in before['legs']])
        logs = []
        for source, topics, raw in ledger(trace):
            if source == self.a['vault']:
                need(len(topics) == 2 and number(topics[1]) == self.bucket, 'Wrong bucket')
                logs.append((topics[0], words(raw)))
        need(logs == [(compound.FEES, fees), (REPLACED, [before['positions'][0],
                after['positions'][0], after['center']])], 'Fee and replacement sequence')
        credit = []
        for i, (old, new) in enumerate(zip(before['assets'], after['assets'], strict=True)):
            quanta, dust = divmod(old['dust'] + fees[i], 20)
            need(new['dust'] == dust and new['burn'] == old['burn']+quanta and
                 new['reserve'] == 0 and new['lp'] == old['lp']+16*quanta and
                 new['shared'] == old['shared']+2*quanta and new['personal'] == old['personal'],
                 'Fee allocation')
            credit.append(quanta)
        return fees, credit

    def retire(self, before):
        for old in before['positions']:
            tx = self.tx(KEEPER, 'position_manager', 'ownerOf(uint256)', old)
            try:
                self.request('eth_call', tx)
            except RPCError:
                need('revert' in self.trace(tx, False).get('error', '').lower(), 'Owner proof')
            else:
                raise ValueError('Retired position remains owned')
        need(self.one('liquidity', 'secondaryId(uint256)', before['positions'][0]) == 0,
             'Residual still linked')

    def replace_epoch(self, epoch, enabled, manual):
        tag = 'epoch '+str(epoch)
        before = self.inventory()
        rev = self.check_mode(enabled, manual)
        need(self.ready() == 1 and self.now()-before['updated'] >= HOLD, 'Eligibility')
        floor = self.quote()
        self.reject(tag+' excessive floor', self.rebalance(floor+1), b'Slippage()')
        receipt, budget = self.execute(tag, self.rebalance(floor))
        after = self.inventory()
        need(self.holders() == self.original and not self.ready() and
             self.check_mode(enabled, False) == rev and after['updated'] == self.now() and
             after['legs'][0]['size'] == floor and len(after['legs']) == 1+int(enabled) and
             all(q['pending'] == [0, 0] for q in after['legs']) and
             self.seen.isdisjoint(after['positions']), 'Post-replacement rights or geometry')
        self.seen.update(after['positions'])
        self.retire(before)
        fees, credit = self.allocation(before, after, receipt)
        mark = before['spot']
        entry = value(total([before['capital'], credit]), mark)
        end = value(after['capital'], mark)
        main = value(after['principal'][0], mark)
        deployed = value(total(after['principal']), mark)
        need(entry > 0 and end*100 >= entry*97 and deployed > 0 and main*100 >= deployed*60,
             'Replacement value or main LP below fixture floor')
        if enabled:
            need(after['principal'][1].count(0) == 1, 'Residual not one-sided at opening')
        return dict(epoch=epoch, manual=manual, revision=rev, before=before, after=after,
                    fees=fees, compound=credit, pre_wei=entry, post_wei_at_pre_mark=end,
                    change_wei=end-entry, main_ppm=main*10**6//deployed, gas=budget)

    def keeper(self, allowed):
        self.advance('fixture keeper permission', self.tx(self.gov, 'access',
                     'setKeeper(address,bool)', number(KEEPER), int(allowed)))
        need(self.one('access', 'keeperAuthorized(address)', number(KEEPER)) == int(allowed),
             'Unconfirmed permission')

    def pending(self, index, move, delay):
        on = bool(index % 2)
        setter = self.configure(on)
        self.wait(HOLD-1)
        self.refresh()
        if index:
            need(not self.ready(), 'Cooldown shortened')
            self.reject('early '+str(index), self.rebalance(1), b'InvalidState()')
        self.wait(1)
        need(self.ready() == 1, 'Eligible mode change')
        quoted = self.quote()
        old = self.rebalance(quoted)
        self.trade(self.spot()*(10_000+move)//10_000, 1)
        self.wait(delay)
        self.refresh()
        if delay > 150:
            self.reject('expired '+str(index), old, b'Expired()')
        if index == 2:
            self.keeper(False)
            self.reject('revoked keeper', self.rebalance(quoted), b'Unauthorized()')
            self.keeper(True)
        row = self.replace_epoch(index+1, on, True)
        actual = row['after']['legs'][0]['size']
        need(quoted != actual, 'Expected movement during wait')
        row.update(setter=setter, old_quote=quoted, old_floor_exceeded=quoted > actual,
                   delay=delay, root_move_bps=move)
        return row

    def sample(self, first, ready):
        self.refresh()
        need(self.view(CONFIRM, 'marketSides(uint256)', self.bucket) == [2, 2] and
             not self.one('strategy', 'rangeUpdatePending(uint256)', self.bucket),
             'Both sources expected above upper raw-price threshold')
        tx = self.tx(KEEPER, CONFIRM, 'observe(uint256)', self.bucket)
        tx['gas'] = hex(CAP)
        expected = '0x'+format(int(ready), '064x')
        need(self.request('eth_call', tx) == expected, 'Observe response')
        trace = self.trace(tx, False)
        need(not trace.get('error') and trace.get('output') == expected, 'Observe trace')
        diff = self.trace(tx, True)
        before = fingerprint(self.state)
        self.state = base.project(self.node, self.state, diff)
        self.actions.append(dict(step='observe', request_sha256=fingerprint(tx), before=before,
                                 after=fingerprint(self.state), effects_sha256=fingerprint(diff)))
        key, start, end, side = self.view(CONFIRM, 'observations(uint256)', self.bucket)
        need(key and (start, end, side) == (first, self.now(), 2) and
             self.ready() == int(ready) and self.node.head() == self.anchor, 'Observation state')
        return key

    def ordinary(self):
        self.wait(HOLD)
        b = self.inventory()
        boundary = edge(b['legs'][0]['ticks'][1])
        with localcontext() as ctx:
            ctx.prec = 100
            # 86% of the inverse-price distance from centre to the upper v4 tick.
            price = Decimal('0.14')/b['center']**2 + Decimal('0.86')/boundary**2
            target = int(1/price.sqrt())
        need(b['spot'] < target < boundary, 'Expected active main')
        self.trade(target, 4)
        beginning = self.now()
        key = self.sample(beginning, False)
        self.wait(301)
        restart = self.now()
        need(self.sample(restart, False) == key, 'Delayed renewal changed identity')
        for n in SAMPLES:
            self.wait(n)
            elapsed = self.now()-restart
            if elapsed == 480:
                self.reject('missed sample', self.rebalance(1), b'InvalidState()')
            need(self.sample(restart, elapsed == 600) == key, 'Lost evidence')
        self.wait(120)
        self.refresh()
        row = self.replace_epoch(7, True, False)
        row.update(interruption=restart-beginning, sample_seconds=list(SAMPLES), delay=120)
        return row

    def run(self, seed):
        self.accounts = seed['alloc']
        self.ctx = dict(contracts=self.a, ids=[rights._key(4663, number(self.a['vault']), n)
                        for n in range(1, 1001)], extra=dict(entrant=self.owner))
        self.original = self.holders()
        self.headers = [[self.now(), self.anchor['hash']]]
        self.refusals = {}
        self.fills = 0
        self.seen = {self.main, self.residual}
        need(self.view('pools', 'accounting(bytes32)', self.pool)[11] == HOLD and
             self.one(POLICY, 'thresholdBps()') == 8500 and self.one(CONFIRM, 'duration()') == 600 and
             self.one(CONFIRM, 'maxObservationGap()') == 300 and self.one(CONFIRM, 'requireReferenceExit()') and
             not self.one('access', 'keeperAuthorized(address)', number(KEEPER)) and
             self.node.call('eth_getCode', KEEPER, 'latest') == '0x' and not self.native(KEEPER),
             'Fixture settings')
        self.state[KEEPER] = dict(balance=hex(base.UNIT))
        self.keeper(True)
        rows = [self.pending(i, move, delay)
                for i, (move, delay) in enumerate(zip(CHANGES, DELAYS, strict=True))]
        rows.append(self.ordinary())
        gross = total([r['fees'] for r in rows])
        need(all(gross) and len(self.seen) == 13 and
             all(a['after']['positions'] == b['before']['positions'] and
                 a['after']['assets'] == b['before']['assets'] and
                 a['after']['capital'] != b['before']['capital'] for a,b in zip(rows, rows[1:])),
             'Unexpected carry across external trades')
        return dict(epochs=rows, holders=self.original, headers=self.headers,
                    duration=self.now()-self.headers[0][0], refusals=self.refusals,
                    fills=self.fills, gross_fees=gross, unique_positions=len(self.seen),
                    summed_marked_execution_change_wei=sum(row['change_wei'] for row in rows))


def run(args):
    for module, pin in ((adjust, ADJUST), (base, adjust.COLD),
                        (rights, adjust.RIGHTS), (compound, adjust.COMPOUND)):
        read(Path(module.__file__), pin)
    raw = read(args.fixture/'private-genesis.json', base.SEED)
    seed = json.loads(raw)
    roles = json.loads(read(args.roles, base.ROLES))[0]
    observed = json.loads(read(args.observations, base.OBSERVATIONS))
    trader, = re.findall(r'vm.prank\(address\(uint160\((0x[0-9a-fA-F]+)\)\)\);\s+actor.moveTo',
                         read(args.fixture/'test/Maximum.t.sol', base.WALLET).decode('ascii'))
    args.output.mkdir(exist_ok=False)
    snapshot = args.output/'private-genesis.json'
    with snapshot.open('xb') as f:
        f.write(raw)
    local = Clock(args.anvil, snapshot, args.output/'node', lab.FINAL_TIME-1)
    with local:
        case = Rehearsal(local, roles, seed, observed['observed'], addr(number(trader)))
        results = case.run(seed)
        need(local.head() == case.anchor and not local.reconstruct, 'Chain state')
    need(local.child.poll() is not None, 'Unclosed node')
    record(args.output/'result.json', dict(
        observed=results, calls=local.calls, graph=base.GRAPH, seed=base.SEED, roles=base.ROLES,
        vault=base.BOUND_VAULT, anvil=base.ANVIL, adjust=ADJUST, cold=adjust.COLD,
        compound=adjust.COMPOUND, rights=adjust.RIGHTS, marks=base.OBSERVATIONS,
        script=sha(Path(__file__).read_bytes()), actions=case.actions, runtime_map=case.runtime_sha256,
        budget=CAP, padding_percent=25, submitted_transactions=0, deployment=False, sealing=False,
        production_approved=False, scope='Synthetic repeated replacement. Role calls, projected state, '
        'empty blocks, scripted waits, trader and feeds following spot. Values mark each execution '
        'at its own pre-swap spot including reserve credited. No holding-period return, independent '
        'pricing, day-to-day scheduler, production market, gas fee or provider qualification.'))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(allow_abbrev=False)
    for param in ('anvil', 'fixture', 'roles', 'observations', 'output'):
        parser.add_argument('--'+param, type=Path, required=True)
    run(parser.parse_args())
