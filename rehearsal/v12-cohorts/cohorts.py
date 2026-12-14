"""Carry a single guarded main→two→main projection through overlapping royalty faults.

Private digest-bound checkpoint files support independent LP reconstruction.
The receiver sees one healthy control plus two overlapping failed balance reads.
Every simulated external change uses the existing capped call and trace helpers.
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'v12-aging'))
from settle import (trade_owner, refused_batch, selected, batch, RECEIPT, DAY, STAMP,
                    components, contribute, screen, need, rights, number, hash_rows)
from series import Sequence, prices, mode, crosses, record
from journey import move
from cohort import TOKEN_RUNTIME
from measure import digest


class EntryObserver:
    """Forward calls unchanged. Retain the successful Entry log sequence once."""
    def __init__(self, scenario):
        self.target = scenario.node
        self.s = scenario
        self.count = 0

    def __getattr__(self, name):
        return getattr(self.target,name)

    def call(self, method, *args):
        value = self.target.call(method,*args)
        if (method=='debug_traceCall' and args[0]['to']==self.s.a['activation_entry']
                and args[-1]['tracer']=='callTracer' and not value.get('error')):
            self.s.capture('entry',value)
            self.count += 1
        return value


class Books(Sequence):
    def begin(self):
        self.start()
        self.events_private = []
        self.results = dict(receipts=[],claims=[],recovery=[],snapshots={},repayments=[])
        self.assets = {i:number(self.a[f'currency_{i}']) for i in (61,62,63)}
        self.fault = self.assets[63]
        for i,asset in self.assets.items():
            raw=self.accounts[self.a[f'currency_{i}']]['code']
            need(digest(bytes.fromhex(raw[2:]))=='0x'+TOKEN_RUNTIME,'Mock token runtime')
            need(self.one('royalties','openingPool(address)',asset)==RECEIPT==self.cash('royalties',asset)
                 and self.one('royalties','eligibleCount(address)',asset)==999,'Initial currency state')
        self.save('start')

    def capture(self, label, trace):
        roles = {self.a[name] for name in ('fees','vault','rewards','royalties')}
        def successful(frame):
            if frame.get('error'):
                return
            for event in frame.get('logs',[]):
                if event['address'] in roles:
                    yield {k:event[k] for k in ('address','topics','data','index')}
            for child in frame.get('calls',[]):
                yield from successful(child)
        rows = sorted(successful(trace),key=lambda event:number(event['index']))
        need(len(set(number(r['index']) for r in rows))==len(rows),'Ambiguous log order')
        self.events_private.append(dict(elapsed=self.stamp-STAMP,action=label,logs=rows))

    def step(self, label, tx, **kwargs):
        result,trace = super().step(label,tx,**kwargs)
        self.capture(label,trace)
        return result,trace

    def entry(self, zzz, dollars):
        observer = EntryObserver(self)
        self.node = observer
        try:
            contribute(self,999,zzz,dollars)
        finally:
            self.node = observer.target
        need(observer.count==1,'Entry log evidence')

    def save(self, stage):
        need(len(self.events_private)==len(self.costs)+len(self.entries),'Action count')
        path = self.folder/f'private-{stage}.json'
        record(path,dict(overlay=self.state,stamp=self.stamp,rights=self.last_rights,
                         active=self.active,positions=self.series,events=self.events_private,
                         costs=self.costs,entries=self.entries,upkeep=self.maintenance,
                         refusals=self.rejections,visited=sorted(self.visited),album=self.results))
        checksum = screen.lab.sha(path)
        self.results['snapshots'][stage]=checksum
        print(stage, checksum,self.node.calls,flush=True)

    def fault_on(self, i, enabled):
        role=f'currency_{i}'
        reader=number(self.a['royalties']) if enabled else 0
        self.step('read outage' if enabled else 'restore reads',
                  self.tx(self.gov,role,'failFor(address)',reader))
        need(self.one(role,'failingReader()')==reader,'Mock fault control')

    def receipt(self, i, amount, eligible):
        self.step('mock receipt',self.tx(self.gov,f'currency_{i}','mint(address,uint256)',
                                         number(self.a['royalties']),amount))
        self.results['receipts'].append([i,str(amount),eligible])

    def sync(self, i, pending):
        asset=self.assets[i]
        amount,_=self.step('royalty checkpoint',self.tx(self.gov,'royalties','sync(address)',asset))
        need(amount==[pending] and not self.one('royalties','pending(address)',asset),
             'Wrong pending or amount')
        need(self.one('royalties','accounted(address)',asset)==self.cash('royalties',asset)==
             self.one('royalties','liabilities(address)',asset),'Unallocated receipt')

    def counts(self, first, second):
        for i,count in zip(self.assets,(1000,first,second),strict=True):
            asset=self.assets[i]
            need(self.one('royalties','eligibleCount(address)',asset)==count and
                 self.one('royalties','eligibleWeight(address)',asset)==count+500,
                 'Wrong eligibility boundary')

    def recover(self, i, amount):
        asset=self.assets[i]
        self.fault_on(i,False)
        def late():
            return self.one('royalties','claimable(uint256,address)',self.ids[-1],asset)
        need(late()==0,'Late windfall in preview')
        self.sync(i,amount)
        need(late()==0,'Late windfall at enrollment')
        self.results['recovery'].append(dict(currency=i,day=(self.stamp-STAMP)//DAY,
            raw_discovered=str(amount),newcomer_old_units=0))

    def payout(self, index, holder, items):
        transfers=[(asset,0) if kind=='lp' else (self.assets[asset],1) for kind,asset in items]
        result=selected(self,self.ids[index],holder,transfers)
        # Reuse the unchanged amount and backing checks. Label all three mock
        # currencies explicitly in this extension.
        self.results['claims'][-1]['books']=[f'royalty_mock{a}' if kind=='r'
            else ('lp_ETH' if not a else 'lp_ZZZ') for kind,a in items]
        for (kind,i),amount in zip(items,result,strict=True):
            if kind=='r':
                self.results['repayments'].append([i,index,str(amount)])


def start(s):
    # Opening obligations exist on every token. One token is synchronized
    # before its outage; another fails through its first post-cutoff checkpoint.
    s.advance(3600)
    s.fault_on(62,True)
    s.sync(63,0)
    s.receipt(62,23,999)
    s.fault_on(63,True)
    s.receipt(63,71,999)
    s.receipt(61,1,999)
    s.entry(False,125)
    s.counts(999,999)
    s.save('activated')
    s.step('enable optional residual',mode(s,1))
    move(s,1,1,2)
    s.upkeep('replace',2)
    s.main,s.residual=s.current
    s.advance(2*DAY)
    crosses(s)
    prices(s,s.spot())
    s.upkeep('harvest')
    s.save('dual')


def stagger(s):
    first=s.ids[0]
    trade_owner(s,first,s.gov,s.other)
    s.reject('previous holder',batch(s,first,s.gov,[(0,0)]),'Unauthorized')
    refused_batch(s,first)
    s.payout(0,s.other,[('lp',0),('r',61)])
    need(sum(components(s,first)[1])>0,'Missing unaffected ZZZ')
    s.recover(63,71)
    s.counts(999,1000)
    s.receipt(61,2999,1000)
    s.receipt(62,2029,999)
    s.receipt(63,1501,1000)
    s.sync(61,2999)
    s.sync(63,1501)
    s.payout(0,s.other,[('r',63)])
    trade_owner(s,first,s.other,s.gov)
    need(s.full_rights()==s.last_rights,'Transfer or payout changed membership')
    s.save('paid')
    s.advance(3*DAY)
    s.entry(True,57)
    s.counts(999,1000)
    s.save('growth')
    s.advance(6*DAY)
    s.step('disable without immediate withdrawal',mode(s,0))
    need(s.legs_now()==s.current and len(s.current)==2,'Policy immediately closed LP')
    s.receipt(62,1,999)
    s.upkeep('replace',1)
    s.save('merged')
    s.advance(7*DAY)
    s.recover(62,23+2029+1)
    s.counts(1000,1000)
    for i,amount in [(61,1),(62,3001),(63,1499)]:
        s.receipt(i,amount,1000)
        s.sync(i,amount)
    s.payout(999,s.other,[('r',61),('r',62),('r',63)])
    s.payout(0,s.gov,[('lp',s.legs[1]),('r',62)])
    s.save('final')


def compare(s):
    # Mint order and the fixture activation sequence define ticket ownership.
    # Replay every raw unit independently of round, bitmap and paid-debt math.
    order=rights._order()
    tickets=[i for i in [*range(998,-1,-1),999] for _ in range(1+(order[i]>>11))]
    need(len(tickets)==1500 and tickets[-1]==999,'Independent ticket order')
    result=[]
    for i,asset in s.assets.items():
        expected=[0]*1000
        pointer=0
        receipts=[[i,str(RECEIPT),999]]+s.results['receipts']
        for currency,amount,count in receipts:
            if currency==i:
                for _ in range(int(amount)):
                    expected[tickets[pointer]]+=1
                    pointer=(pointer+1)%(1499 if count==999 else 1500)
        gross=expected[-1]
        for currency,index,paid in s.results['repayments']:
            if currency==i:
                expected[index]-=int(paid)
        actual=[s.one('royalties','claimable(uint256,address)',nft,asset) for nft in s.ids]
        need(actual==expected and pointer==s.one('royalties','allocationCursor(address)',asset)
             and sum(expected)==s.cash('royalties',asset),'Independent royalty model')
        result.append(dict(asset=i,unpaid=sum(actual),entrant_total=gross,matched=len(actual),
                           cursor=pointer,units_sha256=hash_rows(actual)))
        print('matched',i,len(actual),s.node.calls,flush=True)
    s.results['oracle']=result
    all_assets=[0]+[number(s.a['currency_'+str(i)]) for i in range(64)]
    need(len(set(all_assets))==65,'Admitted assets')
    for asset in all_assets:
        value=s.cash('royalties',asset)
        need(value==s.one('royalties','liabilities(address)',asset)==
             s.one('royalties','accounted(address)',asset) and
             s.one('royalties','eligibleCount(address)',asset)==1000 and
             (asset in s.assets.values() or value==RECEIPT),'Royalty backing')
    s.results['books']=len(all_assets)
    s.results['lp_events_sha256']=hash_rows(s.events_private)
    s.results['lp_backing_sha256']=hash_rows(s.snapshot())


if __name__=='__main__':
    args=screen.parser().parse_args()
    args.output.mkdir(exist_ok=False)
    ctx,info,accounts,owned=screen.restart(args,args.output)
    with owned as node:
        s=Books(node,ctx,info,accounts,args.output)
        s.begin()
        start(s)
        stagger(s)
        compare(s)
        s.finish()
