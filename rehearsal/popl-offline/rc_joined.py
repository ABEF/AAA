"""RC1 contributions inside live replacement reviews. Isolated calls with state carry."""
import argparse
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import rc_stress as market
import rc_entry_stress as entry
from rc_cold_entry import addr, fingerprint
from rc_cold_entry import lab, need, number, read, record, sha, UNIT
from rc_stress import adjust, base, compound, CONFIRM, HOLD, KEEPER, POLICY, rights, total

MARKET = 'a15a854e01dc5f235ff34aa1d32e92c8998b93bccb59cfea1212a520e3c54dfa'
ENTRY = '2641eb1ec26cd0d92eaa77757725262d688da4033ed99b2fdf04864344864c4e'


def valuation(old, new, prices, receipt, supply, issued):
    """Mark each actual leg separately at the new spot, including single-leg intervals."""
    def usd(pair):
        return sum(a*p//UNIT for a, p in zip(pair, prices, strict=True))
    spot = new['spot']
    prior = usd(total([market.principal(leg, spot) for leg in old['legs']]))
    deployed = usd(total(new['principal']))
    reserve = [asset['reserve'] for asset in old['assets']]
    carried = total([old['idle'], reserve, [receipt['prior'+i]//20 for i in '01']])
    fresh = [receipt['balancing'+i]//20 for i in '01']
    incumbent = prior + usd(carried) + usd(fresh)
    final = deployed + usd(new['idle'])
    net = final - incumbent
    need(all(a >= b for a,b in zip(new['idle'], total([carried, fresh]), strict=True)) and
         final > incumbent > 0 and net == receipt['net'] == receipt['verified'] and
         deployed-prior == receipt['deployed'] and min(deployed-prior, net)*100 >= 97*receipt['upper'],
         'Net or deployed amount')
    shares, remainder = divmod(supply*net, incumbent)
    need(shares == issued == receipt['minted'] > 0 and
         remainder == final*supply - incumbent*(supply+issued), 'Marginal NAV or incumbent dilution')
    return dict(incumbent_nav=incumbent, final_nav=final, net_added=net, deployed=deployed-prior,
                shares=shares, incumbent_rounding_numerator=remainder)


class Joined(market.Rehearsal, entry.Stress):
    # The historical fixtures assume either 999 members or two fixed legs.
    # Rebuild their independent custody, fee and share checks at every cut.
    def holders(self):
        return self.cohort(self.active)

    def book(self):
        group = self.group()
        main = group[1]
        residual = self.one('liquidity', 'secondaryId(uint256)', main)
        positions = [main] + ([residual] if residual else [])
        need(group[0] == self.pool and group[7] == self.initial[7] and
             group[4] == int(self.original['deposit_usd']) and
             self.one('liquidity', 'activeSecondaryCount()') == int(bool(residual)) and
             self.one('vault', 'bucketTotalShares(uint256)', self.bucket) ==
             self.view('rewards', 'allocationTree(uint256)', self.bucket)[0] == int(self.original['shares']) and
             self.view('rewards', 'allocationTree(uint256)', 0)[0] == self.active,
             'Bucket or rights denominator')
        assets = []
        for b in self.backing():
            assets.append(dict(lp=b['lp'], shared=b['shared'], personal=b['direct'], dust=b['dust'],
                               reserve=b['compound'], burn=b['burn'], debt=b['lp']+b['shared']+b['direct']))
        return dict(positions=positions, legs=[compound.Review.leg(self, n) for n in positions],
                    assets=assets, spot=self.spot(), idle=group[2:4], center=group[5], updated=group[6])

    def envelope(self, grow, amount, minimum):
        token = self.zzz_token if self.use_zzz else 0
        return self.tx(self.owner, 'activation_entry', base.REVIEWED, self.id, self.pool, token,
                       amount, minimum, self.now()+base.STEP, int(grow), 300,
                       self.one('protocol_policy', 'entryFingerprint()'), value=0 if token else amount)

    def policy(self):
        return dict(mode=self.one(POLICY, 'enabled(bytes32)', self.pool),
                    pending=self.one(POLICY, 'configurationPending(uint256)', self.bucket),
                    revision=self.one(POLICY, 'geometryRevision(bytes32)', self.pool),
                    observation=fingerprint(self.view(CONFIRM, 'observations(uint256)', self.bucket)),
                    last_compound=self.one('migration_budget', 'lastCompound(uint256)', self.bucket))

    def claims(self):
        return [self.view('rewards', 'claimableComponents(uint256,address)', self.id, token)
                for token in (0, self.zzz_token)]

    def contribute(self, tag, dollars, use_zzz):
        self.refresh()
        mark = [self.view('oracle', 'priceBounds(address)', t)[0] for t in (0, self.zzz_token)]
        self.use_zzz = use_zzz
        growth = self.active == 1000
        amount = (dollars*UNIT**2+mark[use_zzz]-1)//mark[use_zzz]
        before = self.inventory()
        self.main = before['positions'][0]
        config, protected = self.policy(), self.protected_balances()
        previous, old = self.original, self.rights()
        claims = self.claims() if growth else [[0,0],[0,0]]
        need(self.holders() == previous and (growth or old == [0]*5) and not self.allowance(),
             'Initial membership or allowance')
        approve = None
        if use_zzz:
            _, approve = self.measured('approval', self.tx(self.owner, 'zzz',
                 'approve(address,uint256)', self.entry, amount), True)
            need(self.allowance() == amount and self.inventory() == before and self.rights() == old,
                 'Approval changed LP or rights')
        wallet = self.balances()
        floor = self.floor(growth, amount)
        self.reject(tag+' excessive floor', self.envelope(growth, amount, floor+1), b'Slippage()')
        receipt, gas = self.measured(tag, self.envelope(growth, amount, floor))
        log = entry.observed(receipt)
        self.receipts(receipt, log)
        self.active = 1000
        self.original = self.holders()
        after = self.inventory()
        current = self.rights()
        log.update(input=amount, credit=current[1]-old[1])
        need(self.original['incumbent_sha256'] == previous['incumbent_sha256'] and
             current[2:] == [self.bucket, 1, 1000] and self.original['royalty_weight'] == 1500 and
             int(self.original['deposit_usd']) == int(previous['deposit_usd']) + log['credit'] and
             int(self.original['shares']) == int(previous['shares']) + current[0]-old[0] and
             amount*mark[use_zzz]//UNIT == log['gross'] == log['credit'] and
             (amount*mark[use_zzz]+UNIT-1)//UNIT == log['upper'], 'Contribution or membership')
        need(self.policy() == config and self.protected_balances() == protected and
             self.balances() == [wallet[0]-(0 if use_zzz else amount), wallet[1]-(amount if use_zzz else 0), 0] and
             not self.one('zzz', 'allowance(address,address)', self.entry, number(self.a['vault'])),
             'Payment, policy or observation')
        need(before['positions'] == after['positions'] and before['updated'] == after['updated'] and
             before['center'] == after['center'] and after['spot'] == log['mark'] and
             all(b['ticks'] == a['ticks'] and a['size']-b['size'] == (floor if i == 0 else 0)
                 for i,(b,a) in enumerate(zip(before['legs'],after['legs'],strict=True))),
             'Moved position, boundaries, clock or residual')
        measured = valuation(before, after, mark, log, int(previous['shares']), current[0]-old[0])
        prior = total([leg['pending'] for leg in before['legs']])
        for i,(b,a) in enumerate(zip(before['assets'],after['assets'],strict=True)):
            first, last = log['prior'+str(i)], log['balancing'+str(i)]
            split = first//20 + last//20
            need(first == prior[i] and a['reserve'] == a['dust'] == 0 and
                 a['burn']-b['burn'] == split and a['shared']-b['shared'] == 2*split and
                 a['lp']-b['lp'] == 16*split + first%20 + last%20 + b['dust'] and
                 a['personal'] == b['personal'], 'Incumbent harvest and dust')
        earned = self.claims()
        need(all(c >= p for a,b in zip(earned,claims,strict=True) for c,p in zip(a,b,strict=True)) and
             (growth or earned == [[0,0],[0,0]]), 'Earlier rights lost or newcomer overpaid')
        return dict(step=tag, timestamp=self.now(), asset='ZZZ' if use_zzz else 'ETH', minimum=floor,
                    prices=mark, before=before, after=after, policy=config, observed=log,
                    independent=measured, prior_claims=claims, claims=earned, rights=self.original,
                    approval=approve, gas=gas)

    def change(self, idx, enable, move, delay):
        setter = self.configure(enable)
        self.wait(HOLD)
        self.refresh()
        old = self.quote()
        self.trade(self.spot()*(10_000+move)//10_000, 1)
        self.wait(delay)
        self.refresh()
        at_trade = self.quote()
        # Arriving funds between review and execution must be included exactly
        # once. The caller cannot identify main or residual by the previous ID.
        top_up = self.contribute('pending growth '+str(idx), 19+idx, enable)
        need(top_up['policy']['pending'] and self.ready(), 'Contribution cleared pending request')
        row = self.replace_epoch(idx, enable, True)
        fresh = row['after']['legs'][0]['size']
        need(old != at_trade and fresh != at_trade and top_up['after'] == row['before'], 'Stale quote')
        row.update(setter=setter, old_quote=old, pre_entry_quote=at_trade, delay=delay,
                   claims=self.claims(), rights=self.holders())
        return top_up, row

    def threshold(self):
        self.wait(HOLD)
        b = self.inventory()
        edge = market.edge(b['legs'][0]['ticks'][1])
        # Solve the exact squared price corresponding to 86% of the
        # ZZZ-in-ETH distance. Verify both market-side getters independently.
        from math import isqrt
        target = isqrt(100*b['center']**2*edge**2//(14*edge**2+86*b['center']**2))
        need(b['spot'] < target < edge, 'Expected active main')
        self.trade(target, 4)
        start = self.now()
        key = self.sample(start, False)
        self.wait(240)
        need(self.sample(start, False) == key, 'Second sample')
        growth = self.contribute('growth during observation', 15, False)
        need(not growth['policy']['pending'] and not self.ready(), 'Incorrect manual change')
        self.wait(240)
        need(self.sample(start, False) == key, 'Lost observation after growth')
        self.wait(120)
        need(self.sample(start, True) == key, 'Lost trigger at maturity')
        self.wait(120)
        self.refresh()
        row = self.replace_epoch(3, True, False)
        row.update(claims=self.claims(), rights=self.holders(), start=start, delay=120,
                   samples=[0, 240, 480, 600], identity=fingerprint(key))
        return growth, row

    def run(self, seed):
        self.accounts = dict(seed['alloc'])
        self.ctx = dict(contracts=self.a, ids=[rights._key(4663, number(self.a['vault']), n)
                        for n in range(1,1001)], extra=dict(entrant=self.owner))
        self.headers = [[self.now(), self.anchor['hash']]]
        self.refusals = {}
        self.fills = 0
        self.seen = {self.main, self.residual}
        self.active = 999
        initial = self.original = self.holders()
        need(self.view('pools', 'accounting(bytes32)', self.pool)[11] == HOLD and
             self.one(POLICY, 'thresholdBps()') == 8500 and self.one(CONFIRM, 'duration()') == 600 and
             self.one(CONFIRM, 'maxObservationGap()') == 300 and self.one(CONFIRM, 'requireReferenceExit()') and
             not self.one('access', 'keeperAuthorized(address)', number(KEEPER)) and
             self.node.call('eth_getCode', KEEPER, 'latest') == '0x' and not self.native(KEEPER),
             'Fixture settings')
        # The synthetic sender endowments precede all projections.
        self.accounts.setdefault(KEEPER, {})
        self.state[KEEPER] = dict(balance=hex(UNIT))
        self.state[self.owner] = dict(balance=hex(UNIT))
        self.keeper(True)
        if self.zzz(self.owner) < 500*UNIT:
            self.advance('fund entrant', self.tx(self.gov, 'zzz', 'transfer(address,uint256)',
                                               number(self.owner), 500*UNIT), True)
        if self.allowance():
            self.advance('clear fixture allowance', self.tx(self.owner, 'zzz', 'approve(address,uint256)',
                                                           self.entry, 0), True)
        self.trade(self.spot()*10003//10000, 1)
        activation = self.contribute('late activation', 125, True)
        growth1, merge = self.change(1, False, 285, 163)
        self.trade(self.spot()*9994//10000, 1)
        single = self.contribute('single position growth', 35, False)
        growth2, split = self.change(2, True, -308, 138)
        self.trade(self.spot()*10005//10000, 1)
        paired = self.contribute('paired growth', 29, True)
        growth3, ordinary = self.threshold()
        entries = [activation, growth1, single, growth2, paired, growth3]
        replacements = [merge, split, ordinary]
        need([len(r['before']['positions']) for r in entries] == [2,2,1,1,2,2] and
             [len(r['after']['positions']) for r in replacements] == [1,2,2] and
             all(r['rights']['incumbent_sha256'] == initial['incumbent_sha256'] for r in entries) and
             len(self.seen) == 7 and all(all(x>0 for x in c) for c in self.claims()),
             'Joined scenario incomplete')
        for a,b in zip(self.actions, self.actions[1:]):
            need(a['after'] == b['before'], 'Projection chain broken')
        return dict(entries=entries, replacements=replacements, initial=initial, final=self.holders(),
                    fills=self.fills, headers=self.headers, refusals=self.refusals, positions=len(self.seen),
                    duration=self.now()-self.headers[0][0])


def run(args):
    pins = {}
    for module,pin in ((market, MARKET), (entry, ENTRY), (adjust, market.ADJUST), (base, adjust.COLD),
                       (entry.previous, entry.REVERSE), (rights, adjust.RIGHTS), (compound, adjust.COMPOUND)):
        path = Path(module.__file__)
        read(path, pin)
        pins[path.name] = pin
    raw = read(args.fixture/'private-genesis.json', base.SEED)
    seed = json.loads(raw)
    roles = json.loads(read(args.roles, base.ROLES))[0]
    observed = json.loads(read(args.observations, base.OBSERVATIONS))
    trader, = re.findall(r'vm.prank\(address\(uint160\((0x[0-9a-fA-F]+)\)\)\);\s+actor.moveTo',
                         read(args.fixture/'test/Maximum.t.sol', base.WALLET).decode('ascii'))
    args.output.mkdir(mode=0o700, exist_ok=False)
    snapshot = args.output/'private-genesis.json'
    with snapshot.open('xb') as f:
        f.write(raw)
    local = market.Clock(args.anvil, snapshot, args.output/'node', lab.FINAL_TIME-1)
    with local:
        case = Joined(local, roles, seed, observed['observed'], addr(number(trader)))
        results = case.run(seed)
        need(local.head() == case.anchor and not local.reconstruct, 'Chain state')
    need(local.child.poll() is not None, 'Unclosed node')
    record(args.output/'result.json', dict(
        observed=results, calls=local.calls, graph=base.GRAPH, seed=base.SEED, roles=base.ROLES,
        vault=base.BOUND_VAULT, anvil=base.ANVIL, helpers=pins, marks=base.OBSERVATIONS,
        script=sha(Path(__file__).read_bytes()), actions=case.actions, runtime_map=case.runtime_sha256,
        entry_budget=base.CAP, entry_padding_percent=20, maintenance_budget=market.CAP,
        maintenance_padding_percent=25, submitted_transactions=0, deployment=False, sealing=False,
        production_approved=False, scope='One linked RC1 projection with two owners, 1000 NFTs, synthetic '
        'funding, prices following spot, empty local blocks and fixed waits. No public chain, wallet, '
        'keeper scheduling, independent feeds, provider capacity, actual trading depth or fee proof.'))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(allow_abbrev=False)
    for param in ('anvil', 'fixture', 'roles', 'observations', 'output'):
        parser.add_argument('--'+param, type=Path, required=True)
    run(parser.parse_args())
