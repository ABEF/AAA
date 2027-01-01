"""RC1. Staggered royalty read recovery, paid and unpaid rights through transfers.

Use the reviewed synthetic predecessor on a new loopback child. Each action
projects an unsigned call against the last checked state. No transactions.
"""
import argparse
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import rc_cold_ledger as cold
from rc_cold_ledger import (addr, base, cohort, digest, fingerprint, lab, ledger,
                            need, number, read, rights, sha, words, ROY)

PIN = '831551aae50455dcd348502f0483f55e1e0f4cd1f4fe203f55b0d43cced8792e'
EARLY, LATE = 18, 64  # Registry indices, native at index 0.
CLAIM = 'claim(uint256,address)'
OWNER = 'ownerOf(uint256)'
UNAUTHORIZED = digest(b'Unauthorized()')[:10]


def key(index):
    return 'currency_' + str(index - 1)


class Transfer(cold.Ledger):
    def balance(self, index, who):
        # The synthetic token can refuse the ledger specifically. An unrelated
        # non-zero caller must independently see the physical token backing.
        tx = self.tx(self.gov, key(index), 'balanceOf(address)', number(who))
        value, = words(self.request('eth_call', tx))
        return value

    def toggle_one(self, index, fail):
        reader = self.roy if fail else 0
        self.advance(('fault ' if fail else 'recover ') + str(index),
                     self.tx(self.gov, key(index), 'failFor(address)', reader))
        need(self.one(key(index), 'failingReader()') == reader, 'Fault switch')

    def transfer(self, token, sender, to):
        trace = self.advance('transfer NFT', self.tx(sender, 'nft', 'transferFrom(address,address,uint256)',
                                                     number(sender), number(to), token))
        topic = digest(b'Transfer(address,address,uint256)')
        events = [list(map(number, t[1:])) for a, t, _ in ledger(trace)
                  if a == self.a['nft'] and t and t[0] == topic]
        need(events == [[number(sender), number(to), token]] and
             self.one('nft', OWNER, token) == number(to), 'Transfer evidence')

    def batch(self, entries):
        args = [v for token, index in entries for v in (token, self.currency[index], 1)]
        tx = self.tx(self.owner, ROY, 'claimBatch((uint256,address,bool)[])', 32, len(entries), *args)
        return dict(tx, to=addr(self.one('nft', 'claimRouter()')), gas=hex(cold.CLAIM[0]))

    def receive(self, index, amount):
        before = self.balance(index, self.a[ROY])
        self.advance('raw receipt', self.tx(self.gov, key(index), 'mint(address,uint256)', self.roy, amount))
        need(self.balance(index, self.a[ROY]) == before + amount, 'Missing raw units')

    def sync(self, index, pending, enrolled, liability, cursor):
        token = self.currency[index]
        need(self.one(ROY, 'pending(address)', token) == pending and
             self.one(ROY, 'eligibleCount(address)', token) == enrolled, 'Pre-sync')
        measured = self.measure('sync ' + str(index), self.tx(self.owner, ROY, 'sync(address)', token),
                                cold.SYNC, pending)
        need(self.one(ROY, 'allocationCursor(address)', token) == cursor and
             self.one(ROY, 'eligibleCount(address)', token) == 1000 and
             self.one(ROY, 'eligibleWeight(address)', token) == 1500 and
             self.one(ROY, 'liabilities(address)', token) == liability and
             self.one(ROY, 'accounted(address)', token) == liability and
             self.balance(index, self.a[ROY]) == liability and
             self.one(ROY, 'pending(address)', token) == 0, 'Sync settlement')
        self.syncs.append(dict(measured, index=index, cursor=cursor, liability=liability))

    def pay(self, token, index, who, due):
        currency = self.currency[index]
        def balances():
            return [self.balance(index, a) for a in (self.gov, self.owner, self.a[ROY])]
        before = balances()
        need(self.one('nft', OWNER, token) == number(who) and
             self.one(ROY, 'claimable(uint256,address)', token, currency) == due and
             self.one(ROY, 'liabilities(address)', currency) == before[2], 'Pre-claim')
        cursor = self.one(ROY, 'allocationCursor(address)', currency)
        tx = self.tx(who, ROY, CLAIM, token, currency)
        measured = self.measure('claim ' + str(index), tx, cold.CLAIM, due)
        after = balances()
        expected = [due if who == self.gov else 0, due if who == self.owner else 0, -due]
        need([a-b for a, b in zip(after, before, strict=True)] == expected and
             self.one(ROY, 'claimable(uint256,address)', token, currency) == 0 and
             self.one(ROY, 'allocationCursor(address)', currency) == cursor and
             self.one(ROY, 'liabilities(address)', currency) == after[2] ==
             self.one(ROY, 'accounted(address)', currency) and
             not self.one(ROY, 'pending(address)', currency), 'Claim delta or cursor')
        self.paid.append(dict(measured, index=index, activation=self.one(ROY, 'activationOrdinal(uint256)', token),
                              units=due, wallet='incumbent' if who == self.gov else 'entrant'))

    def verify_books(self):
        # Compute every ticket payment independently. Three units at cursor 1497
        # include ticket 1500 only when the currency recovered before the receipt.
        accounts = self.merged()
        holders = rights.check(accounts, self.ctx, 1000)
        need(holders['incumbent_sha256'] == self.original['incumbent_sha256'], 'Incumbent rights')
        slots = accounts[self.a[ROY]]['storage']
        tickets = cohort._tickets({}, self.ctx, True)
        ticket_owner = [i for i, (_, _, weight) in enumerate(tickets) for _ in range(weight)]
        need(len(ticket_owner) == 1500 and ticket_owner[-1] == 999, 'Ticket order')
        result = []
        for index, asset in self.currency.items():
            n_old = cohort.RECEIPT + (3 if index == LATE else 0)
            n_new = 1499 if index == LATE else 3
            expected = [0] * 1000
            cursor = 0
            for n, weight in ((n_old, 1499), (n_new, 1500)):
                for _ in range(n):
                    expected[ticket_owner[cursor]] += 1
                    cursor = (cursor+1) % weight
            # RC1 allocation2. All cohorts have gcd one. First 999 members
            # started before opening, last birth snapshots completed old rounds.
            get = rights._get
            book = get(slots, rights._key(1, rights._key(asset, 8)))
            birth = get(slots, rights._key(asset, 51), 1000)
            need((book & 0xffffffff) == cursor and birth == n_old // 1499, 'Final book')
            remaining = []
            for ordinal, (token, first, weight) in enumerate(tickets, 1):
                gross = weight * ((book >> 32) - (birth if ordinal == 1000 else 0))
                gross += sum(t <= cursor for t in range(first, first+weight))
                paid = get(slots, rights._key(token, 52), asset)
                need(gross == expected[ordinal-1] and paid == sum(row['units'] for row in self.paid
                     if row['index'] == index and row['activation'] == ordinal) and 0 <= paid <= gross
                     and not get(slots, rights._key(token, 25), asset), 'Per-NFT gross or debt')
                remaining.append(gross-paid)
            need(sum(remaining) == self.balance(index, self.a[ROY]) ==
                 self.one(ROY, 'liabilities(address)', asset) == self.one(ROY, 'accounted(address)', asset)
                 and not self.one(ROY, 'pending(address)', asset), 'Final backing')
            result.append(dict(index=index, received=n_old+n_new, paid=sum(expected)-sum(remaining),
                               outstanding=sum(remaining), final_cursor=cursor, nft_checks=len(remaining),
                               owed_sha256=fingerprint(remaining)))
        return holders, result

    def exercise(self):
        self.paid, self.syncs = [], []
        self.currency = {i: number(self.a[key(i)]) for i in (EARLY, LATE)}
        first = self.ids[998]
        a, b = self.currency.values()
        need(self.one(ROY, 'royaltiesOpenAt()') == cohort.SALE_END+3600 < lab.FINAL_TIME and
             self.one(ROY, 'ticketStart(uint256)', first) == self.one(ROY, 'weightOf(uint256)', first) == 1
             and self.one(ROY, 'assets(uint256)', LATE) == b, 'Opening order')
        self.toggle(list(self.currency), True)
        activated = self.evaluate(False)
        need(self.deferred == [(self.id, a), (self.id, b)] and
             activated['excess_floor_error'] == '0x7dd37f70' and
             self.one(ROY, 'ticketStart(uint256)', self.id) == self.one(ROY, 'totalWeight()') == 1500,
             'Enrollment during failure')
        self.transfer(first, self.gov, self.owner)
        self.toggle_one(EARLY, False)
        self.sync(EARLY, 0, 999, 2996, 1497)
        for index in self.currency:
            self.receive(index, 3)
        self.sync(EARLY, 3, 1000, 2999, 0)
        need(not self.one(ROY, 'eligibleFor(uint256,address)', self.id, b) and
             self.one(ROY, 'openingPool(address)', b) == 2996 and
             self.one(ROY, 'claimable(uint256,address)', first, 0) == 2, 'Isolation')
        # Prove the paired claim really progressed through both healthy entries
        # and failed at the impaired token's own balance reader.
        mixed = self.batch([(first, EARLY), (self.id, EARLY), (first, LATE)])
        calls = [c for c in self.trace(mixed, False)['calls'] if c['to'].lower() == self.a[ROY]]
        need(len(calls) == 3 and all(not c.get('error') for c in calls[:2]) and
             [words(c['output']) for c in calls[:2]] == [[2], [1]] and calls[2].get('error') and
             any(c['to'].lower() == addr(b) and c['input'] == base.data('balanceOf(address)', self.roy)
                 and c.get('error') for c in calls[2]['calls']), 'Mixed failure location')
        mixed_error = self.blocked(mixed)
        self.pay(first, EARLY, self.owner, 2)
        self.pay(self.id, EARLY, self.owner, 1)
        self.transfer(first, self.owner, self.gov)
        self.transfer(self.id, self.owner, self.gov)
        self.toggle_one(EARLY, True)
        self.toggle_one(LATE, False)
        need(self.one(ROY, 'claimable(uint256,address)', self.id, b) == 0 and
             self.one(ROY, 'claimable(uint256,address)', first, b) == 3, 'Wrong outage beneficiary')
        stale = self.batch([(first, LATE), (self.id, LATE)])
        stale_error = self.blocked(stale)
        need(stale_error == UNAUTHORIZED, 'Stale selection')
        self.sync(LATE, 3, 999, 2999, 1)
        self.pay(first, LATE, self.gov, 3)
        self.pay(self.id, LATE, self.gov, 0)
        self.receive(LATE, 1499)
        self.sync(LATE, 1499, 1000, 4495, 0)
        self.transfer(self.id, self.gov, self.owner)
        former = self.blocked(self.tx(self.gov, ROY, CLAIM, self.id, b))
        need(former == UNAUTHORIZED, 'Stale direct claim')
        self.pay(self.id, LATE, self.owner, 1)
        self.toggle_one(EARLY, False)
        self.pay(self.id, EARLY, self.owner, 0)
        self.pay(first, EARLY, self.gov, 0)
        holders, totals = self.verify_books()
        return dict(activation=activated, syncs=self.syncs, claims=self.paid,
                    errors=dict(stale_router=stale_error, mixed_reader=mixed_error, stale_owner=former),
                    rolled_back_units=[2, 1], transfers=4, holders=holders, ledgers=totals,
                    actions=len(self.actions), actions_sha256=fingerprint(self.actions))


def run(args):
    for module, pin in ((cold, PIN), (base, cold.COLD), (rights, cold.RIGHTS), (cohort, cold.COHORT)):
        read(Path(module.__file__), pin)
    private = read(args.fixture/'private-genesis.json', base.SEED)
    roles = json.loads(read(args.roles, base.ROLES))[0]
    prior = json.loads(read(args.observations, base.OBSERVATIONS))
    need(prior['state'] == base.SEED and prior['roles'] == base.ROLES and
         prior['actor_fixture'] == base.WALLET, 'Predecessor')
    trader, = re.findall(r'vm.prank\(address\(uint160\((0x[0-9a-fA-F]+)\)\)\);\s+actor.moveTo',
                         read(args.fixture/'test/Maximum.t.sol', base.WALLET).decode('ascii'))
    args.output.mkdir(exist_ok=False)
    snapshot = args.output/'private-genesis.json'
    with snapshot.open('xb') as f:
        f.write(private)
    local = base.ColdNode(args.anvil, snapshot, args.output/'node', lab.FINAL_TIME-1)
    with local:
        seed = json.loads(private)
        case = Transfer(local, roles, seed, prior['observed'], addr(number(trader)))
        case.initialize(seed)
        result = case.exercise()
        need(local.head() == case.anchor and not local.reconstruct, 'Chain state')
    need(local.child.poll() is not None, 'Unclosed node')
    base.record(args.output/'result.json', dict(
        result=result, calls=local.calls, opening=case.opening, timestamp=lab.FINAL_TIME,
        graph=base.GRAPH, seed=base.SEED, roles=base.ROLES, vault=base.BOUND_VAULT, anvil=base.ANVIL,
        prior=base.OBSERVATIONS, script=sha(Path(__file__).read_bytes()), ledger=PIN,
        cold=cold.COLD, cohort=cold.COHORT, rights=cold.RIGHTS, anchor=case.anchor['hash'],
        runtime_map=case.runtime_sha256, activation_cap=base.CAP, activation_padding_percent=20,
        submitted_transactions=0, deployment=False, sealing=False, production_approved=False,
        scope='Isolated call sequence at one timestamp. Two synthetic token readers, two EOAs, '
              'four NFT transfers. Selected payouts only. No live token, platform, fee or provider proof.'))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(allow_abbrev=False)
    for param in ('anvil', 'fixture', 'roles', 'observations', 'output'):
        parser.add_argument('--'+param, type=Path, required=True)
    run(parser.parse_args())
