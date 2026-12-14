"""Carry one guarded V12 portfolio through price, user and keeper operations.

No journal, transaction submission, state setters, deployment or sealer.
Only a child with the reviewed executable, PID and starting state is accepted.
"""
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'v12-lifecycle'))
from session import (Scenario, screen, need, rights, accounting, data, hash_rows,
                     record, number, project, selector, walk)
from audit import merge
from timing import CONF, prices, mode, rebalance, observe, step_price
from closing_fees import crosses
from swing import MERGED

DAY = 86400
STAMP = screen.lab.FINAL_TIME
CLAIM = 'claimable(uint256,address)'
QUANTITY = 'getPositionLiquidity(uint256)'


class Sequence(Scenario):
    """Use empty local blocks for elapsed time. Only trace deltas change balances."""

    def start(self):
        self.stamp = STAMP
        self.active = 999
        self.series = []
        self.visited = set()
        self.entries = []
        self.maintenance = []
        self.gas = []
        self.initial_calls = self.node.calls
        # The previous release already verified a two-to-one merge. Reuse
        # that exact state once. Never go back to it between operations.
        self.state = screen.load(Path('cache-lifecycle-timing-1/private-merged.json'), MERGED)
        self.origin = dict(initial_merged=MERGED)
        self.current = self.inspect('initial merged')
        need(len(self.current) == 1 and self.group_now()[6] == STAMP, 'Start after merge')
        self.visited.update(self.current)
        self.last_rights = self.full_rights()

    def full_rights(self):
        return rights.check(merge(self.accounts, self.state), self.ctx, self.active)

    def advance(self, elapsed, refresh=True):
        target = STAMP + elapsed
        need(self.stamp < target and not self.node.reconstruct, 'Nonmonotonic time')
        # Temporary permission for two empty-block lab controls only. Never
        # enable state setters, impersonation or transaction submission here.
        self.node.reconstruct = True
        try:
            self.node.call('evm_setNextBlockTimestamp', target)
            self.node.call('evm_mine')
        finally:
            self.node.reconstruct = False
        head = self.node.head()
        need(head['transactions'] == [] and number(head['timestamp']) == target
             and head['stateRoot'] == self.head['stateRoot'], 'Unexpected lab mutation')
        self.stamp = target
        self.until = target + 300
        if refresh:
            prices(self, self.spot())

    def spot(self):
        return self.get('state_view', 'getSlot0(bytes32)', self.pool)[0]

    def group_now(self):
        return self.get('vault', 'group(uint256)', self.bucket)

    def legs_now(self):
        main = self.group_now()[1]
        other = self.one('liquidity', 'secondaryId(uint256)', main)
        return (main, other) if other else (main,)

    def inspect(self, label):
        ids = self.legs_now()
        spot = self.spot()
        amounts = []
        quantities = []
        ticks = []
        for pos in ids:
            lower, upper = self.get('liquidity', 'ticks(uint256)', pos)
            quantity = self.one('position_manager', QUANTITY, pos)
            need(0 < lower < upper < 2**23 and quantity > 0 and
                 self.one('position_manager', 'ownerOf(uint256)', pos) == number(self.a['vault']) and
                 not self.one('position_manager', 'subscriber(uint256)', pos), 'Custody or geometry')
            raw = accounting._amounts((accounting._sqrt(lower), accounting._sqrt(upper)), spot, quantity)
            need(list(raw) == self.get('liquidity', 'amounts(uint256)', pos), 'Physical token amounts')
            amounts.append(raw)
            quantities.append(str(quantity))
            ticks.append([lower, upper])
        need(len(set(ids)) == len(ids) == 1 + self.one('liquidity', 'activeSecondaryCount()') and
             [sum(v) for v in zip(*amounts)] == self.get('liquidity', 'portfolioAmounts(uint256)', ids[0]),
             'Aggregate physical accounting')
        if len(ids) == 2:
            need(ticks[0][0] <= ticks[1][0] and ticks[1][1] <= ticks[0][1], 'Residual escaped main')
        self.series.append(dict(event=label, elapsed=self.stamp-STAMP, ids=ids, ticks=ticks,
                                sqrt_x96=str(spot), raw=[[str(x) for x in row] for row in amounts],
                                liquidity=quantities, active=self.active, clock=self.group_now()[6]))
        return ids

    def snapshot(self):
        rows = []
        for i, token in enumerate(self.legs):
            def funds(role):
                return self.cash(role, token)
            group = self.group_now()
            fee = self.one('fees', 'accounted(address)', token)
            compound = self.one('fees', 'compoundBalance(uint256,address)', self.bucket, token)
            burn = self.one('fees', 'buybackBalance(address)', token)
            dust = self.one('fees', 'dust(uint256,address)', self.bucket, token)
            liability = self.one('rewards', 'liabilities(address)', token)
            need(funds('fees') == fee == compound + burn + dust and 0 <= dust < 20 and
                 funds('vault') == group[2+i] and funds('rewards') == liability and
                 all(funds(k) == 0 for k in ('activation_entry', 'lp_position_executor', 'liquidity')),
                 'Reserve backing')
            roots = [self.get('rewards', 'allocationTree(uint256)', k) for k in (self.bucket, 0)]
            need(roots[0][0] == self.one('vault', 'bucketTotalShares(uint256)', self.bucket)
                 and roots[1][0] == self.active, 'Wrong reward denominators')
            rows.append((roots[0][i+1], roots[1][i+1], compound, burn, dust, liability,
                         fee+liability+group[2+i]+funds('pool_manager')+funds('position_manager')))
        return rows

    def upkeep(self, kind, expected=None):
        before = self.snapshot()
        old = self.legs_now()
        need(old == self.current, 'Skipped state')
        prior = self.group_now()
        args = (self.bucket, 1, self.until)
        if kind == 'replace':
            need(self.one(CONF, 'ready(uint256)', self.bucket) and self.stamp-prior[6] >= 43200,
                 'Guarded adjustment not ready')
            tx = rebalance(self)
        elif kind == 'compound':
            need(self.get('strategy', 'rebalanceCondition(uint256)', self.bucket) == [0, 0]
                 and self.one('budget', 'compoundReady(uint256)', self.bucket), 'Policy wait')
            tx = self.tx(self.gov, 'compounder', 'compound(uint256,uint128,uint256)', *args)
        else:
            need(kind == 'harvest', 'Unknown upkeep')
            tx = self.tx(self.gov, 'vault', 'collectFees(uint256,uint256)', self.bucket, self.until)
        _, trace = self.step(kind, tx)
        fees = self.events(trace, 'vault', 'FeesCollected(uint256,uint256,uint256)')
        need(len(fees) == (2 if kind == 'compound' else 1) and
             all(r[0] == self.bucket for r in fees), 'Harvest domains')
        new = self.inspect(kind)
        group = self.group_now()
        need(group[0] == self.pool and group[4] == prior[4], 'Deposit changed')
        if kind == 'replace':
            need(len(new) == expected and not set(new).intersection(self.visited)
                 and all(not self.one('position_manager', QUANTITY, p) for p in old)
                 and not self.one('liquidity', 'secondaryId(uint256)', old[0])
                 and group[6] == self.stamp and not self.one('portfolio_policy',
                    'configurationPending(uint256)', self.bucket), 'Replacement or revision')
            need(min(map(int,self.series[-1]['raw'][0])) > 0 and
                 (expected == 1 or min(map(int,self.series[-1]['raw'][1])) == 0),
                 'Main or secondary inventory')
            self.visited.update(new)
            self.current = new
        else:
            need(old == new and prior[5:] == group[5:], 'Unrequested replacement')
        after = self.snapshot()
        for i, (a, b) in enumerate(zip(before, after, strict=True)):
            first, dust = divmod(a[4]+fees[0][1+i],20)
            later, left = divmod(dust + (fees[1][1+i] if len(fees)==2 else 0),20)
            units = first+later
            release = a[2]+first if kind != 'harvest' else 0
            need(b == (a[0]+16*units,a[1]+2*units,a[2]+units-release,a[3]+units,
                       left,a[5]+18*units,a[6]), 'Unexplained fee or balance movement')
        need(self.full_rights() == self.last_rights, 'Maintenance changed holder rights')
        self.maintenance.append(dict(action=kind, elapsed=self.stamp-STAMP, old=old, new=new,
                                     receipts=[[str(x) for x in f[1:]] for f in fees],
                                     backing_sha256=hash_rows(after), rights=self.last_rights['rights_sha256']))
        print(kind, self.stamp-STAMP, len(old), '->', len(new), flush=True)

    def finish(self):
        need(not self.node.reconstruct and self.node.head()['stateRoot']==self.head['stateRoot']
             and self.last_rights == self.full_rights(), 'Final state')
        record(self.folder/'result.json',dict(graph=screen.GRAPH_SHA, **self.origin,
            positions=self.series,maintenance=self.maintenance,contributions=self.entries,
            refusals=self.rejections,guarded_costs=self.costs,final_rights=self.last_rights,
            checks=self.results,elapsed_seconds=self.stamp-STAMP,calls=self.node.calls-self.initial_calls,
            state_diff_sha256=hash_rows(self.state),public_transactions=0,deployment=False,
            sealing=False,production_approved=False))
        print('Reconciled', self.active, 'active', len(self.maintenance), 'maintenance',
              len(self.entries), 'entries', len(self.rejections), 'refusals', flush=True)


def run(fn):
    args = screen.parser().parse_args()
    args.output.mkdir(exist_ok=False)
    ctx, info, accounts, node = screen.restart(args, args.output)
    with node as local:
        s = Sequence(local, ctx, info, accounts, args.output)
        s.start()
        fn(s)
        s.finish()
