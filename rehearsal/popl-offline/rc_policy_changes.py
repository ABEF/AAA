"""Post-seal RC1 entry reviews across policy edits on a private synthetic predecessor.

One empty loopback block. All policy, approval and contribution changes are
simulated state overrides. No signing, submission, deployment or seal.
"""
import argparse
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import rc_entry_stress as stress
from rc_entry_stress import base, rights, previous
from rc_cold_entry import addr, number, read, sha, fingerprint, need, UNIT, CAP, lab, record, data

STRESS = '2641eb1ec26cd0d92eaa77757725262d688da4033ed99b2fdf04864344864c4e'
POLICY = 'protocol_policy'
SET = 'setEntryPolicy(uint128,uint128,uint16,bytes32)'
MAINTENANCE = 'setMaintenancePolicy(uint16,bytes32)'
ENTRY_LOG = b'EntryPolicyConfigured(uint128,uint128,uint16,uint64,bytes32)'
MAINTENANCE_LOG = b'MaintenancePolicyConfigured(uint16,uint64,bytes32)'


def hashed(*values):
    return number(base.digest(b''.join(v.to_bytes(32, 'big') for v in values)))


class Changes(stress.Stress):
    def settings(self):
        state = {}
        for label in ('entry', 'maintenance', 'sale', 'metadata', 'gas'):
            terms = self.view(POLICY, label+'Policy()')
            actual = self.one(POLICY, label+'Fingerprint()')
            need(actual == hashed(number(self.a[POLICY]), *terms), 'Fingerprint '+label)
            state[label] = terms
        state['configuration'] = [self.one(POLICY, 'configurationRevision()'),
                                  self.one(POLICY, 'configurationHash()')]
        return state

    def refused_change(self, tx, error):
        caller = tx['from']
        before = self.settings()
        trace = self.trace(tx, False)
        delta = self.trace(tx, True)
        need(trace.get('error') and trace.get('output') == data(error) and
             set(delta['pre']) <= {caller} and set(delta['post']) <= {caller} and
             set(delta['post'].get(caller, {})) <= {'nonce'} and self.settings() == before,
             'Unexpected policy refusal or state change')
        return dict(error=data(error), request=fingerprint(tx), effects=fingerprint(delta))

    def configure(self, label, values):
        prev = self.settings()
        entry = label == 'entry'
        sig, event = (SET, ENTRY_LOG) if entry else (MAINTENANCE, MAINTENANCE_LOG)
        revision, head = prev['configuration']
        domain = int.from_bytes(label.upper().encode().ljust(32, b'\0'), 'big')
        review = hashed(number(self.a[POLICY]), domain, head, *values)
        tx = self.tx(self.gov, POLICY, sig, *values, review)
        trace = self.advance('set '+label+' policy', tx)
        expected = [*values, prev[label][-1]+1]
        (sender, topics, payload), = base.ledger(trace)
        need(sender == self.a[POLICY] and list(topics) == [base.digest(event)] and
             base.words(payload) == [*expected, review], 'Policy event')
        next_head = hashed(head, domain, revision+1, hashed(*expected, review))
        after = self.settings()
        need(after == {**prev, label: expected, 'configuration': [revision+1, next_head]},
             'Unrelated terms changed or revision chain mismatch')
        return dict(policy=label, terms=expected, configuration_revision=revision+1,
                    configuration_sha256=fingerprint(after))

    def interrupt(self, growth, amount):
        # Called by the pinned entry checker between its complete before/after
        # snapshots. No external trade here. Change just the reviewed minimum.
        index = int(growth)
        initial = self.settings()
        original = initial['entry'][:-1]
        need(original == [100*UNIT, 5*UNIT, 500] and initial['maintenance'][0] == 500,
             'Unexpected fixture defaults')
        gross = amount*self.marks['eth' if growth else 'zzz']//UNIT
        need(original[index] < gross and (not growth or gross < original[0]), 'Minimum case')
        floor = self.floor(growth, amount)
        request = self.envelope(growth, amount, floor)
        need(self.request('eth_call', request) == '0x', 'Original review')
        approved = 0 if growth else amount
        need(self.allowance() == approved, 'Initial approval')
        edits, errors = [], {}

        def edit(minimum):
            terms = original.copy()
            terms[index] = minimum
            edits.append(self.configure('entry', terms))
            fresh = self.envelope(growth, amount, floor)
            need(fresh['data'][:-64] == request['data'][:-64] and
                 fresh['data'][-64:] != request['data'][-64:], 'Revision did not bind review')
            return fresh

        # The same request must remain eligible after independent idle edits.
        edits.append(self.configure('maintenance', [499]))
        need(self.envelope(growth, amount, floor) == request and
             self.request('eth_call', request) == '0x', 'Unrelated maintenance gate')
        edits.append(self.configure('maintenance', [500]))
        too_small = edit(gross+1)
        errors['old'] = self.reject(request, data('InvalidState()'))
        errors['current_below_minimum'] = self.reject(too_small, data('InvalidAmount()'))
        need(self.allowance() == approved, 'Refusal consumed approval')
        exact = edit(gross)
        errors['superseded'] = self.reject(too_small, data('InvalidState()'))
        need(self.request('eth_call', exact) == '0x', 'Equality at minimum')
        refreshed = edit(original[index])
        errors['restored_old'] = self.reject(request, data('InvalidState()'))
        errors['restored_intermediate'] = self.reject(exact, data('InvalidState()'))
        need(self.allowance() == approved and self.floor(growth, amount) == floor and
             self.envelope(growth, amount, floor) == refreshed, 'New review required')
        return floor, dict(original=fingerprint(request), exact=fingerprint(exact), gross_usd18=gross,
                           approval_after_refusals=approved, changes=edits, refusals=errors,
                           trader_delta=[0, 0])

    def exercise(self, seed):
        need(self.one(POLICY, 'PROTOCOL_POLICY_VERSION()') == 2 and
             self.one('access', 'protocolPolicy()') == number(self.a[POLICY]) and
             self.owner != self.gov, 'Authority setup')
        self.accounts = seed['alloc']
        self.ctx = dict(contracts=self.a, ids=[rights._key(4663, number(self.a['vault']), i)
                        for i in range(1, 1001)], extra=dict(entrant=self.owner))
        self.start = self.previous = self.cohort(999)
        before = self.settings()
        self.state.setdefault(self.owner, {})['balance'] = hex(UNIT)
        valid = self.tx(self.gov, POLICY, SET, 120*UNIT, 5*UNIT, 500, 1)
        bad = {'owner': self.refused_change({**valid, 'from': self.owner}, 'Unauthorized()')}
        for label, args in [('zero_review', (100*UNIT, 5*UNIT, 500, 0)),
                            ('inverted_minima', (100*UNIT, 100*UNIT+1, 500, 1)),
                            ('growth_below_one', (100*UNIT, UNIT-1, 500, 1)),
                            ('excess_idle', (100*UNIT, 5*UNIT, 4001, 1))]:
            bad[label] = self.refused_change(self.tx(self.gov, POLICY, SET, *args), 'InvalidConfiguration()')
        amount = (120*UNIT**2+self.marks['zzz']-1)//self.marks['zzz']
        if self.zzz(self.owner) < amount:
            self.advance('fund test owner', self.tx(self.gov, 'zzz', 'transfer(address,uint256)',
                                                   number(self.owner), amount), True)
        if self.allowance():
            self.advance('clear fixture allowance', self.tx(self.owner, 'zzz', 'approve(address,uint256)',
                                                           self.entry, 0), True)
        _, approval = self.measured('exact approval', self.tx(
            self.owner, 'zzz', 'approve(address,uint256)', self.entry, amount), True)
        activate = self.evaluate_entry(False, amount)
        grow = self.evaluate_entry(True, 12*UNIT**2//self.marks['eth'])
        after = self.settings()
        for key, increase in [('entry', 6), ('maintenance', 4)]:
            need(after[key] == [*before[key][:-1], before[key][-1]+increase], 'Terms not restored')
        need(after['configuration'][0] == before['configuration'][0]+10 and
             self.one('nft', 'ownerOf(uint256)', self.id) == number(self.owner), 'End state')
        return dict(initial=self.start, controls=bad, approval=approval, activate=activate, grow=grow,
                    final_entry=after['entry'], final_maintenance=after['maintenance'])


def run(args):
    read(Path(stress.__file__), STRESS)
    read(Path(rights.__file__), stress.RIGHTS)
    read(Path(previous.__file__), stress.REVERSE)
    read(Path(base.__file__), previous.COLD)
    read(HERE/'rc_share_nav.py', previous.NAV)
    private = read(args.fixture/'private-genesis.json', base.SEED)
    roles = json.loads(read(args.roles, base.ROLES))[0]
    prior = json.loads(read(args.observations, base.OBSERVATIONS))
    need(prior['state'] == base.SEED and prior['roles'] == base.ROLES and
         prior['actor_fixture'] == base.WALLET, 'Prior')
    trader, = re.findall(r'vm.prank\(address\(uint160\((0x[0-9a-fA-F]+)\)\)\);\s+actor.moveTo',
                         read(args.fixture/'test/Maximum.t.sol', base.WALLET).decode('ascii'))
    args.output.mkdir(exist_ok=False)
    snapshot = args.output/'private-genesis.json'
    with snapshot.open('xb') as f:
        f.write(private)
    local = base.ColdNode(args.anvil, snapshot, args.output/'node', lab.FINAL_TIME-1)
    with local:
        seed = json.loads(private)
        case = Changes(local, roles, seed, prior['observed'], addr(number(trader)))
        results = case.exercise(seed)
        need(local.head() == case.anchor and not local.reconstruct, 'Chain state')
    need(local.child.poll() is not None, 'Unclosed node')
    record(args.output/'result.json', dict(**results, calls=local.calls, graph=base.GRAPH, seed=base.SEED,
           roles=base.ROLES, vault=base.BOUND_VAULT, anvil=base.ANVIL, prior=base.OBSERVATIONS,
           script=sha(Path(__file__).read_bytes()), actions=case.actions, actor_fixture=base.WALLET,
           stress=STRESS, reverse=stress.REVERSE, cold=previous.COLD, nav=previous.NAV,
           rights_checker=stress.RIGHTS, timestamp=lab.FINAL_TIME, anchor=case.anchor['hash'],
           runtime_map=case.runtime_sha256, budget=CAP, padding_percent=20, submitted_transactions=0,
           deployment=False, sealing=False, production_approved=False,
           scope='One synthetic RC1 predecessor, 999 to 1000, two LP positions, ZZZ activation and '
                 'ETH growth, no intervening trades. Equality simulated, restored reviews projected. '
                 'Cold local Entry estimates only. No provider, fees, governance wrapper, live '
                 'market, external signer or operational acceptance.'))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(allow_abbrev=False)
    for param in ('anvil', 'fixture', 'roles', 'observations', 'output'):
        parser.add_argument('--'+param, type=Path, required=True)
    run(parser.parse_args())
