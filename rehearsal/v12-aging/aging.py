"""Carry one guarded V12 book through new fee, claim and outage scenarios.

Aged timestamps are empty blocks in an owned Anvil instance. Every financial
change comes only from a simulated transaction's exact diff. No live RPC or key.
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'v12-continuity'))
from series import (Sequence, STAMP, DAY, screen, need, rights, merge, number,
                    hash_rows, record, crosses, prices, selector, walk)
from journey import contribute, components
from audit import maintain
from cohort import TOKEN_RUNTIME, RECEIPT
from measure import digest


class Aging(Sequence):
    def begin(self):
        self.stamp, self.active = STAMP, 999
        self.series, self.entries, self.maintenance = [], [], []
        self.initial_calls = self.node.calls
        self.origin = dict(initial_accounts=screen.ACCOUNTS, anchor=self.head['hash'])
        self.current = self.inspect('initial 999')
        need(self.current == (self.main,self.residual) and self.residual, 'Two original legs')
        self.last_rights = self.full_rights()
        self.results = dict(cycles=[],claims=[],royalties=[],checks=[])
        self.fault = number(self.a['currency_63'])
        self.healthy = number(self.a['currency_62'])
        for key in ('currency_62','currency_63'):
            raw = self.accounts[self.a[key]]['code']
            need(digest(bytes.fromhex(raw[2:])) == '0x'+TOKEN_RUNTIME, 'Expected fault-token lab runtime')

    def step(self, label, tx, **opts):
        before = self.state
        output, trace = super().step(label,tx,**opts)
        if label == 'compound':
            self.results['cycles'].append(maintain(self.node,self.ctx,before,self.state,trace,False))
        return output,trace

    def toggle(self, fault):
        reader = number(self.a['royalties']) if fault else 0
        self.step('lab currency read fault' if fault else 'lab currency restored',
                  self.tx(self.gov,'currency_63','failFor(address)',reader))
        need(self.one('currency_63','failingReader()')==reader,'Mock read failure control')

    def fund(self, amount):
        self.step('mock royalty receipt',self.tx(self.gov,'currency_63','mint(address,uint256)',
                                               number(self.a['royalties']),amount))

    def fees(self, day, *, compound):
        self.advance(day*DAY)
        before = self.snapshot()
        crosses(self)
        prices(self,self.spot())
        need([r[:6] for r in self.snapshot()] == [r[:6] for r in before],
             'Trading alone credited funded rewards')
        self.upkeep('harvest')
        after = self.snapshot()
        need(all(r[5]>p[5] for r,p in zip(after,before)), 'Both fee streams expected')
        if compound:
            self.upkeep('compound')
        self.results.setdefault('dust',[]).append(dict(day=day,
            before=[r[4] for r in before],harvested=[r[4] for r in after],
            end=[r[4] for r in self.snapshot()]))

    def checkpoint(self, label):
        record(self.folder/('private-'+label+'.json'),
               dict(overlay=self.state,active=self.active,stamp=self.stamp,positions=self.series,
                    entries=self.entries,upkeep=self.maintenance,rights=self.last_rights,
                    results=self.results,costs=self.costs,refusals=self.rejections))
        print(label,screen.lab.sha(self.folder/('private-'+label+'.json')),self.node.calls,flush=True)


def exercise(s):
    s.fees(30,compound=True)
    s.fees(90,compound=True)
    s.fees(180,compound=False)
    s.toggle(True)
    s.fund(2**240+37)
    contribute(s,999,False)
    need(s.one('royalties','eligibleCount(address)',s.fault)==999 and
         s.one('royalties','eligibleCount(address)',s.healthy)==1000, 'Deferred membership')
    s.checkpoint('deferred')


if __name__ == '__main__':
    args=screen.parser().parse_args()
    args.output.mkdir(exist_ok=False)
    ctx,info,accounts,owned = screen.restart(args,args.output)
    with owned as node:
        s=Aging(node,ctx,info,accounts,args.output)
        s.begin()
        exercise(s)
        s.finish()
