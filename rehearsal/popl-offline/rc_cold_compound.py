"""Cold RC1 compound and fee collection under a fixed synthetic two-leg market.

Fresh local child only. All business state transitions are eth_call overrides.
A same-timestamp post-compound harvest tests contract independence, not keeper
scheduling. The earlier in-process review supplies a floor, never a gas estimate.
"""
import argparse
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from rc_cold_entry import (Case, ColdNode, ANVIL, GRAPH, BOUND_VAULT, OBSERVATIONS,
                           ROLES, SEED, WALLET, UNIT, addr, digest, fingerprint,
                           lab, ledger, need, number, read, record, sha, words)

HELPER = '02464560289ee9ed2ef112a6e992c64cc147ae64d8ed98086c4c5a5f9712095e'
PRIOR = 'c0fd2c3e5e0377fcfb89005545ac3755ff807277a74a0fa397c92b85e9dbef9c'
CAP = 24_000_000
EXPIRY = lab.FINAL_TIME + 100
KEEPER = addr(0xa67215)
BUYER = addr(0x672211)
FEES = digest(b'FeesCollected(uint256,uint256,uint256)')
COMPOUND = digest(b'Compounded(uint256,uint256,uint256)')


class Review(Case):
    def clock(self):
        return self.one('migration_budget', 'lastCompound(uint256)', self.bucket)

    def ready(self):
        return self.one('migration_budget', 'compoundReady(uint256)', self.bucket)

    def leg(self, leg):
        need(self.one('position_manager', 'ownerOf(uint256)', leg) == number(self.a['vault']),
             'Vault custody')
        lo, hi = self.view('liquidity', 'ticks(uint256)', leg)
        position = 'getPositionInfo(bytes32,address,int24,int24,bytes32)'
        size, *last = self.view('state_view', position, self.pool,
                                number(self.a['position_manager']), lo, hi, leg)
        need(size == self.one('position_manager', 'getPositionLiquidity(uint256)', leg) > 0,
             'Physical liquidity')
        now = self.view('state_view', 'getFeeGrowthInside(bytes32,int24,int24)', self.pool, lo, hi)
        # Floor independently for each range, before adding whole units.
        fees = [((a-b) % 2**256)*size//2**128 for a,b in zip(now, last, strict=True)]
        need(len(fees) == 2, 'Fee vector')
        return dict(ticks=[lo,hi], size=size, pending=fees)

    def book(self):
        group = self.group()
        need(group[:2] == self.initial[:2] and group[4:] == self.initial[4:] and
             self.one('liquidity', 'secondaryId(uint256)', self.main) == self.residual,
             'Unexpected range, principal or rebalance change')
        self.count(999)
        individual = self.view('rewards', 'allocationTree(uint256)', self.bucket)
        collective = self.view('rewards', 'allocationTree(uint256)', 0)
        need(individual[0] == self.supply and collective[0] == 999 and
             self.one('vault', 'bucketTotalShares(uint256)', self.bucket) == self.supply and
             self.one('vault', 'sharesOf(uint256)', self.item) == self.shares > 0,
             'Entitlement denominators')
        assets = []
        for i, (token, funds) in enumerate(((0,self.native), (self.zzz_token,self.zzz))):
            lp, shared = individual[i+1], collective[i+1]
            direct = self.one('rewards', 'directLiabilities(address)', token)
            debt = self.one('rewards', 'liabilities(address)', token)
            reserve = self.one('fees', 'compoundBalance(uint256,address)', self.bucket, token)
            burn = self.one('fees', 'buybackBalance(address)', token)
            dust = self.one('fees', 'dust(uint256,address)', self.bucket, token)
            claim = self.view('rewards', 'claimableComponents(uint256,address)', self.item, token)
            need(debt == lp+shared+direct == funds(self.a['rewards']) and dust < 20 and
                 reserve+burn+dust == self.one('fees', 'accounted(address)', token) ==
                 funds(self.a['fees']) and funds(self.a['vault']) == group[i+2] and
                 funds(self.a['liquidity']) == 0 and len(claim) == 2, 'Backing')
            assets.append(dict(lp=lp, shared=shared, direct=direct, debt=debt, reserve=reserve,
                               burn=burn, dust=dust, claim=claim))
        return dict(assets=assets, idle=group[2:4], main=self.leg(self.main),
                    residual=self.leg(self.residual), clock=self.clock(), spot=self.spot())

    def call_cold(self, tag, tx, added=0):
        before = self.book()
        pending = [a+b for a,b in zip(before['main']['pending'],
                                      before['residual']['pending'], strict=True)]
        need(sum(pending) > 0, 'Empty harvest')
        tx['gas'] = hex(CAP)
        estimate = number(self.request('eth_estimateGas', tx))
        padded = (estimate*125+99)//100
        print(tag, estimate, padded, flush=True)
        need(21_000 <= estimate <= padded <= CAP, '24M including full 25 percent')
        if added:
            need(self.ready() == 1, 'Expected mature interval')
        trace = self.advance(tag, dict(tx, gas=hex(padded)))
        used = number(trace['gasUsed'])
        need(0 < used <= padded, 'Trace gas')
        events, values = [], []
        for sender, topics, raw in ledger(trace):
            if sender == self.a['vault']:
                need(len(topics) == 2 and number(topics[1]) == self.bucket, 'Wrong bucket')
                events.append(topics[0])
                values.append(words(raw))
        need(events == ([FEES,FEES,COMPOUND] if added else [FEES]) and
             all(len(pair) == 2 for pair in values) and values[0] == pending, 'Ordered events')
        after = self.book()
        for key in ('main','residual'):
            old, new = before[key], after[key]
            need(new['ticks'] == old['ticks'] and new['pending'] == [0,0] and
                 new['size']-old['size'] == (added if key == 'main' else 0), 'Leg delta')
        if added:
            need(after['clock'] == lab.FINAL_TIME and self.ready() == 0, 'Compound clock')
        else:
            need(all(before[k] == after[k] for k in ('idle','clock','spot')), 'Harvest moved LP')
        for i, (old,new) in enumerate(zip(before['assets'], after['assets'], strict=True)):
            first, dust = divmod(old['dust'] + pending[i], 20)
            second = 0
            reserve = old['reserve'] + first
            if added:
                need(values[2][i] == reserve > 0, 'Released more or less than opening reserve')
                second, dust = divmod(dust + values[1][i], 20)
                reserve = second
            packets = first+second
            need(new['lp'] == old['lp']+16*packets and new['shared'] == old['shared']+2*packets and
                 new['debt'] == old['debt']+18*packets and new['direct'] == old['direct'] and
                 new['burn'] == old['burn']+packets and new['dust'] == dust and
                 new['reserve'] == reserve and sum(new['claim']) >= sum(old['claim']),
                 'Fee allocation or owner claim')
        return dict(estimate=estimate, padded=padded, margin=CAP-padded, trace_gas=used,
                    values=values, before=before, after=after)

    def reject(self, tx, error):
        tx = dict(tx, gas=hex(CAP))
        trace, delta = self.trace(tx, False), self.trace(tx, True)
        selector = digest(error)[:10]
        sender = delta['pre'].get(KEEPER, {})
        need(trace.get('error') and trace.get('output') == selector and
             set(delta['pre']) <= {KEEPER} and set(sender) <= {'balance','nonce'} and
             ('balance' not in sender or number(sender['balance']) == self.native(KEEPER)) and
             set(delta['post']) <= {KEEPER} and set(delta['post'].get(KEEPER,{})) <= {'nonce'},
             'Expected rollback '+error.decode('ascii'))
        return selector

    def evaluate_cycle(self, prior):
        self.item = self.one('nft', 'tokenAtOrdinal(uint256)', 1)
        self.supply = self.one('vault', 'bucketTotalShares(uint256)', self.bucket)
        self.shares = self.one('vault', 'sharesOf(uint256)', self.item)
        need(not self.one('access','keeperAuthorized(address)', number(KEEPER)) and
             not self.native(KEEPER) and self.node.call('eth_getCode',KEEPER,'latest') == '0x',
             'Expected unused synthetic keeper')
        self.state[KEEPER] = {'balance':hex(UNIT)}
        self.advance('authorize fixture keeper', self.tx(self.gov, 'access',
                     'setKeeper(address,bool)', number(KEEPER), 1))
        need(self.one('migration_budget','compoundInterval(bytes32)',self.pool) == 3600 and
             self.clock() <= self.initial[6] == prior['last rebalance'] <= lab.FINAL_TIME-3600 and
             self.ready() == 1, 'Expected mature interval')
        price = self.spot()
        high = price*1022//1000
        def trade(tag, target, eth=0):
            budget = eth
            if not budget:
                actor = number(self.a['external_actor'])
                budget = min(self.zzz(self.trader), 10_000_000*UNIT)
                need(budget > 0, 'Fixture trade budget')
                self.advance(tag+' trader approval', self.tx(self.trader,'zzz',
                             'approve(address,uint256)',actor,budget), True)
                need(self.one('zzz','allowance(address,address)',number(self.trader),actor)
                     == budget, 'Trade allowance')
            self.advance(tag, self.tx(self.trader,'external_actor','moveTo(uint160,uint256)',
                         target, budget, value=eth))
            need(self.spot() == target, 'Target not reached')

        def harvest():
            return self.tx(KEEPER,'vault','collectFees(uint256,uint256)',self.bucket,EXPIRY)

        trade('initial trade', high)
        # A temporary spot deviation blocks compounding, not standalone collection.
        conflict = self.reject(self.tx(KEEPER, 'migration_budget', 'compoundReady(uint256)',
                                       self.bucket), b'Slippage()')
        opening = self.call_cold('opening harvest', harvest())
        for leg in ('main','residual'):
            need(opening['before'][leg]['pending'] == [0,prior['external '+leg+' ZZZ']],
                 'Prior leg gross')
        trade('reverse trade', price, 8000*UNIT)
        old = self.book()
        owner = addr(self.one('nft','ownerOf(uint256)',self.item))
        self.advance('transfer active NFT',self.tx(owner,'nft','transferFrom(address,address,uint256)',
                     number(owner),number(BUYER),self.item))
        need(self.book() == old and sum(old['assets'][1]['claim']) > 0, 'Transfer rights')
        floor = prior['added L']
        need(0 < floor < 2**128-1, 'Floor')
        def compound(minimum):
            return self.tx(KEEPER,'compounder','compound(uint256,uint128,uint256)',
                           self.bucket, minimum, EXPIRY)

        excess = self.reject(compound(floor+1), b'Slippage()')
        adjustment = self.call_cold('compound', compound(floor), floor)
        expected = [[prior['pre swap ETH'],0],[prior['post swap ETH'],prior['post swap ZZZ']],
                    [prior['released ETH'],prior['released ZZZ']]]
        need(adjustment['values'] == expected, 'Different compound outcome')
        duplicate = self.reject(compound(floor), b'InvalidState()')
        trade('post-compound trade', high)
        closing = self.call_cold('post-compound harvest', harvest())
        need(closing['after']['clock'] == lab.FINAL_TIME and self.ready() == 0 and
             all(closing['before'][key]['pending'][1] > 0 for key in ('main','residual')) and
             self.one('nft','ownerOf(uint256)',self.item) == number(BUYER), 'Post-compound rights')
        return dict(opening=opening, compound=adjustment, post_compound=closing,
                    exact_added_L=floor, excessive_floor=excess, duplicate=duplicate,
                    high_spot_ready_error=conflict)


def run(args):
    read(HERE/'rc_cold_entry.py', HELPER)
    seed = read(args.fixture/'private-genesis.json', SEED)
    roles = json.loads(read(args.roles,ROLES))[0]
    prior = json.loads(read(args.prior, PRIOR))
    obs = json.loads(read(args.observations, OBSERVATIONS))
    need(prior['state'] == obs['state'] == SEED and prior['roles'] == obs['roles'] == ROLES and
         prior['trader_fixture'] == obs['actor_fixture'] == WALLET, 'Fixture continuity')
    trader, = re.findall(r'vm.prank\(address\(uint160\((0x[0-9a-fA-F]+)\)\)\);\s+actor.moveTo',
                         read(args.fixture/'test/Maximum.t.sol',WALLET).decode('ascii'))
    args.output.mkdir(exist_ok=False)
    snapshot = args.output/'private-genesis.json'
    with snapshot.open('xb') as f:
        f.write(seed)
    local = ColdNode(args.anvil, snapshot, args.output/'node', lab.FINAL_TIME-1)
    with local:
        case = Review(local,roles,json.loads(seed),obs['observed'],addr(number(trader)))
        results = case.evaluate_cycle({k:int(v) for k,v in prior['observed'].items()})
        need(local.head() == case.anchor and not local.reconstruct, 'Unexpected chain movement')
    need(local.child.poll() is not None, 'Unclosed node')
    record(args.output/'result.json',dict(**results, calls=local.calls, graph=GRAPH, seed=SEED,
           roles=ROLES, vault=BOUND_VAULT, anvil=ANVIL, prior=PRIOR, observations=OBSERVATIONS,
           script=sha(Path(__file__).read_bytes()), helper=HELPER, actions=case.actions,
           timestamp=lab.FINAL_TIME, anchor=case.anchor['hash'], runtime_map=case.runtime_sha256,
           budget=CAP, padding_percent=25, submitted_transactions=0, deployment=False, sealing=False,
           production_approved=False, scope='Cold local Anvil estimates and exact padded eth_call. '
           'Synthetic two legs and 999 active NFTs. Request-only keeper funding and authorization. '
           'Same timestamp follow-up harvest with new fees during cooldown. No hourly scheduling, '
           'public provider, keeper transaction, wallet or fee qualification.'))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(allow_abbrev=False)
    for param in ('anvil','fixture','roles','observations','prior','output'):
        parser.add_argument('--'+param,type=Path,required=True)
    run(parser.parse_args())
