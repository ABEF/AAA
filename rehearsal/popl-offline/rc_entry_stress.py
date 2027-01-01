"""RC1 interrupted price sources and opposite trades during an Entry review.

All reads use one synthetic anchor, an owned loopback Anvil and discarded
per-call overrides. No signing, deployment or submitted transactions.
"""
import argparse
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import rc_reverse_entry as previous
from rc_cold_entry import addr, number, read, sha, fingerprint, need, UNIT, CAP, project, lab, record, data
from rc_reverse_entry import base, observed, verify_nav
import rights

REVERSE = 'c7f0eab06d931a46ff7c10ba0b88380c9d62dd4bb264df1a48072129878af138'
RIGHTS = '2cf424627638f3740915f5a42e2a30d7f6966317d36e3783e85e9efc364b90f1'


class Stress(previous.Reverse):
    def cohort(self, count):
        # Merge raw projected storage independently of event/ABI reads.
        accounts = dict(self.accounts)
        for key, row in self.state.items():
            need(key in accounts and set(row) <= {'stateDiff', 'balance', 'nonce'}, 'Unexpected delta')
            account = accounts[key] = dict(accounts[key])
            account['storage'] = dict(account.get('storage', {}), **row.get('stateDiff', {}))
        self.count(count)
        return rights.check(accounts, self.ctx, count)

    def balances(self):
        return [self.native(self.owner), self.zzz(self.owner), self.allowance()]

    def protected_balances(self):
        recipient = addr(self.one('vault', 'mintProceedsRecipient()'))
        targets = [self.gov, recipient, self.a['royalty_rewards']]
        need(self.owner not in targets and self.owner != self.trader, 'Entrant must be separate')
        return [(who, self.native(who), self.zzz(who)) for who in targets]

    def backing(self):
        result = []
        individual = self.view('rewards', 'allocationTree(uint256)', self.bucket)
        collective = self.view('rewards', 'allocationTree(uint256)', 0)
        for j, (asset, balance) in enumerate(((0, self.native), (self.zzz_token, self.zzz))):
            direct = self.one('rewards', 'directLiabilities(address)', asset)
            debt = self.one('rewards', 'liabilities(address)', asset)
            compound = self.one('fees', 'compoundBalance(uint256,address)', self.bucket, asset)
            burn = self.one('fees', 'buybackBalance(address)', asset)
            dust = self.one('fees', 'dust(uint256,address)', self.bucket, asset)
            need(individual[j+1] + collective[j+1] + direct == debt == balance(self.a['rewards'])
                 and 0 <= dust < 20 and compound + burn + dust == self.one('fees', 'accounted(address)', asset)
                 == balance(self.a['fees']) and balance(self.a['vault']) == self.group()[j+2]
                 and balance(self.a['activation_entry']) == balance(self.a['liquidity']) == 0,
                 'Backing or custody')
            result.append(dict(lp=individual[j+1], shared=collective[j+1], direct=direct,
                               compound=compound, burn=burn, dust=dust))
        return result

    def floor(self, growth, amount):
        # Simulate increased L only in a discarded branch. The measured
        # operation must then meet the exact refreshed minimum.
        prior = self.state
        initial = self.one('position_manager', 'getPositionLiquidity(uint256)', self.main)
        try:
            diff = self.trace(self.envelope(growth, amount, 1), True)
            self.state = project(self.node, prior, diff)
            delta = self.one('position_manager', 'getPositionLiquidity(uint256)', self.main) - initial
            need(1 < delta < 2**128-1, 'No quote')
            return delta
        finally:
            self.state = prior

    def price(self, symbol):
        return self.view('oracle', 'priceBounds(address)', self.assets[symbol])

    def set_feed(self, symbol, suffix, bad):
        key = symbol + '_feed_' + suffix
        token = self.assets[symbol]
        active = self.one('oracle', 'activePolicy(address)', token)
        policy = self.view('oracle', 'policy(bytes32)', active)
        idx = 1 if suffix == 'a' else 6
        need(len(policy) == 14 and policy[0] == token and policy[idx] == number(self.a[key])
             and policy[1] != policy[6] and policy[3] != policy[8] and policy[idx+4] == 18,
             'Expected distinct fixture sources')
        stamp = lab.FINAL_TIME - (policy[idx+3] + 1 if bad else 0)
        self.advance(('stale ' if bad else 'restore ') + key, self.tx(
            self.gov, key, 'set(int256,uint256,uint256)', self.marks[symbol], stamp, stamp))

    def reject(self, request, error):
        trace = self.trace(request, False)
        effects = self.trace(request, True)
        need(trace.get('error') and trace.get('output') == error and
             set(effects['pre']) <= {self.owner} and set(effects['post']) <= {self.owner} and
             set(effects['post'].get(self.owner, {})) <= {'nonce'}, 'Expected exact error and rollback')
        return dict(error=error[:10], predecessor=fingerprint(self.state), effects=fingerprint(effects))

    def interrupt(self, growth, amount):
        policy = self.one('protocol_policy', 'entryFingerprint()')
        before = self.inventory()
        original = self.floor(growth, amount)
        request = self.envelope(growth, amount, original)
        need(self.request('eth_call', request) == '0x', 'Initial review')
        price_id = {name: self.price(name)[2] for name in self.assets}
        first, second = ('eth', 'zzz') if growth else ('zzz', 'eth')
        suffix = 'b' if growth else 'a'
        peer = 'a' if growth else 'b'
        self.set_feed(first, suffix, True)
        errors = [self.reject(request, data('InvalidPrice(address)', self.assets[first]))]
        self.set_feed(second, peer, True)
        # Opposite trades during overlapping outages. Test the actual
        # resulting LP amount rather than inferring it from price direction.
        direction = -1 if growth else 1
        target = before['spot'] + direction * (before['spot'] // 10_000)
        funding = (8000 if growth else 10_000_000) * UNIT
        trade = self.advance('external trade during outage', self.tx(
            self.trader, 'external_actor', 'moveTo(uint160,uint256)', target, funding,
            value=funding if growth else 0))
        need(self.spot() == target, 'Expected intervening trade')
        eth, zzz = (v - 2**256 if v >= 2**255 else v for v in base.words(trade['output']))
        need(eth * direction > 0 and zzz * direction < 0, 'Wrong market direction')
        self.set_feed(first, suffix, False)
        errors.append(self.reject(request, data('InvalidPrice(address)', self.assets[second])))
        self.set_feed(second, peer, False)
        for name in self.assets:
            low, high, current = self.price(name)
            need(low == high == self.marks[name] and price_id[name] != current, 'Restored rounds')
        need(policy == self.one('protocol_policy', 'entryFingerprint()') and
             self.envelope(growth, amount, original) == request, 'Review identity')
        new = self.floor(growth, amount)
        print('Original / refreshed L', original, new, flush=True)
        if growth:
            need(new > original and self.request('eth_call', request) == '0x',
                 'Original growth review should remain live in this fixture')
            # A higher reviewed floor can still fail after recovery.
            strict = self.envelope(growth, amount, new+1)
            errors.append(self.reject(strict, data('Slippage()')))
        else:
            need(new < original, 'Expected adverse activation')
            errors.append(self.reject(request, data('Slippage()')))
        return new, dict(before_sqrt_price=before['spot'], after_sqrt_price=target,
                         original_L=original, new_L=new, refusals=errors,
                         original_live_after_recovery=growth,
                         trader_delta=[eth, zzz],
                         original_review=fingerprint(request), first_fault=first, second_fault=second)

    def evaluate_entry(self, growth, amount):
        count = 1000 if growth else 999
        old, wallet, books = self.rights(), self.balances(), self.backing()
        protected = self.protected_balances()
        added, out = self.interrupt(growth, amount)
        before = self.inventory()
        # The synthetic actor belongs to a fixture principal. Attribute its
        # two signed pool deltas to that address only, never to the entry.
        eth, zzz = out['trader_delta']
        out['trader_overlap'] = [who == self.trader for who, _, _ in protected]
        protected = [(who, a + eth, b + zzz) if who == self.trader else (who, a, b)
                     for who, a, b in protected]
        need(old == self.rights() and wallet == self.balances() and books == self.backing() and
             self.protected_balances() == protected and
             self.cohort(count) == self.previous, 'Uncommitted action changed entitlements')
        request = self.envelope(growth, amount, added)
        trace, gas = self.measured('ETH growth' if growth else 'ZZZ activation', request)
        row = observed(trace)
        self.receipts(trace, row)
        after = self.inventory()
        current = self.rights()
        need(current[0] == after['shares'] and current[2] == self.bucket and
             current[3] in (1, 2, 3) and current[4] == 1000 and (not growth or current[2:] == old[2:])
             and after['main L'] - before['main L'] == added, 'Membership and L')
        need(self.balances() == [wallet[0] - (amount if growth else 0),
                                 wallet[1] - (0 if growth else amount), 0] and
             self.one('zzz', 'allowance(address,address)', self.entry, number(self.a['vault'])) == 0,
             'Payment or allowance')
        self.previous = self.cohort(1000)
        need(self.previous['incumbent_sha256'] == self.start['incumbent_sha256'], 'Incumbent rights')
        row.update(credit=current[1] - old[1], input=amount)
        math = verify_nav(self.marks, not growth, before, after, row)
        final = self.backing()
        need(self.protected_balances() == protected, 'Unexpected payment')
        for i, (pre, post) in enumerate(zip(books, final, strict=True)):
            first, last = row['prior'+str(i)], row['balancing'+str(i)]
            units = first//20 + last//20
            need(post['burn'] - pre['burn'] == units and post['compound'] == post['dust'] == 0
                 and post['shared'] - pre['shared'] == 2*units and post['direct'] == pre['direct']
                 and post['lp'] - pre['lp'] == 16*units + first%20 + last%20 + pre['dust'],
                 'Receipt split and incumbent dust')
            if not growth:
                need(self.view('rewards', 'claimableComponents(uint256,address)', self.id,
                               [0, self.zzz_token][i]) == [0, 0], 'Prior fees to new entrant')
        return dict(out, **gas, refreshed_review=fingerprint(request), prior_inventory=before,
                    final_inventory=after, observed=row, independent=math, rights=self.previous,
                    books_before=books, books_after=final, protected_balance_sha256=fingerprint(protected))

    def exercise(self, seed):
        self.accounts = seed['alloc']
        self.assets = dict(eth=0, zzz=self.zzz_token)
        self.ctx = dict(contracts=self.a, ids=[rights._key(4663, number(self.a['vault']), i)
                        for i in range(1, 1001)], extra=dict(entrant=self.owner))
        self.start = self.previous = self.cohort(999)
        self.advance('trader approval', self.tx(self.trader, 'zzz', 'approve(address,uint256)',
                     number(self.a['external_actor']), 10_000_000 * UNIT), True)
        self.state.setdefault(self.owner, {})['balance'] = hex(UNIT)
        amount = (120*UNIT**2+self.marks['zzz']-1)//self.marks['zzz']
        if self.zzz(self.owner) < amount:
            self.advance('fund test owner', self.tx(self.gov, 'zzz', 'transfer(address,uint256)',
                                                   number(self.owner), amount), True)
        if self.allowance():
            self.advance('clear fixture allowance', self.tx(self.owner, 'zzz', 'approve(address,uint256)',
                                                           self.entry, 0), True)
        _, approval = self.measured('exact approval', self.tx(
            self.owner, 'zzz', 'approve(address,uint256)', self.entry, amount), True)
        need(self.allowance() == amount, 'Allowance')
        activate = self.evaluate_entry(False, amount)
        grow = self.evaluate_entry(True, 12*UNIT**2//self.marks['eth'])
        return dict(approval=approval, activate=activate, grow=grow, initial=self.start)


def run(args):
    read(Path(rights.__file__), RIGHTS)
    read(HERE/'rc_reverse_entry.py',REVERSE)
    read(HERE/'rc_cold_entry.py',previous.COLD)
    read(HERE/'rc_share_nav.py',previous.NAV)
    private=read(args.fixture/'private-genesis.json',base.SEED)
    roles=json.loads(read(args.roles,base.ROLES))[0]
    prior=json.loads(read(args.observations,base.OBSERVATIONS))
    need(prior['state']==base.SEED and prior['roles']==base.ROLES and prior['actor_fixture']==base.WALLET,'Prior')
    trader,=re.findall(r'vm.prank\(address\(uint160\((0x[0-9a-fA-F]+)\)\)\);\s+actor.moveTo',
                       read(args.fixture/'test/Maximum.t.sol',base.WALLET).decode('ascii'))
    args.output.mkdir(exist_ok=False)
    snapshot=args.output/'private-genesis.json'
    with snapshot.open('xb') as f:
        f.write(private)
    local=base.ColdNode(args.anvil,snapshot,args.output/'node',lab.FINAL_TIME-1)
    with local:
        seed=json.loads(private)
        case=Stress(local,roles,seed,prior['observed'],addr(number(trader)))
        results=case.exercise(seed)
        need(local.head()==case.anchor and not local.reconstruct,'Chain state')
    need(local.child.poll() is not None,'Unclosed node')
    record(args.output/'result.json',dict(**results,calls=local.calls,
           graph=base.GRAPH,seed=base.SEED,roles=base.ROLES,vault=base.BOUND_VAULT,anvil=base.ANVIL,
           prior=base.OBSERVATIONS,script=sha(Path(__file__).read_bytes()),actions=case.actions,
           reverse=REVERSE,cold=previous.COLD,nav=previous.NAV,timestamp=lab.FINAL_TIME,
           anchor=case.anchor['hash'],runtime_map=case.runtime_sha256,budget=CAP,padding_percent=20,
           submitted_transactions=0,deployment=False,sealing=False,production_approved=False,
           rights_checker=RIGHTS, actor_fixture=base.WALLET,
           scope='Cold synthetic Anvil estimates after two interrupted reviews with overlapping '
           'stale feeds, adverse activation and favorable growth. One timestamp, no live market or provider. '
           'Owner given synthetic ETH. No wallet wrapper, fee, sequencer or nonce qualification.'))


if __name__=='__main__':
    parser=argparse.ArgumentParser(allow_abbrev=False)
    for param in ('anvil','fixture','roles','observations','output'):
        parser.add_argument('--'+param,type=Path,required=True)
    run(parser.parse_args())
