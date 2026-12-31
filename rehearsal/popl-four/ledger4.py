"""Reconstruct every LP unit eagerly across independent buckets and one collection."""
from four import (Ledger, need, rights, components, number, material, hash_rows, STAMP, DAY)

FUND='eae20c750856f5eccd59c9392c3481c5a1bc09c4b1102a5d93c9ee06fbbe532a'


class Ledger4:
    def __init__(self,s):
        self.s=s
        self.qty=[[0]*1000 for i in range(5)]
        phase={}
        for node in range(1,1024):
            length=1024>>(node.bit_length()-1)
            start=node*length-1024
            phase[start,start+length]=0
        self.legs=[[Ledger([0]*1000,phase.copy()) for i in range(2)] for b in self.qty]
        self.dust=[[0,0] for i in range(4)]
        self.burn=[0,0]
        self.reserve=[[0,0] for i in range(4)]
        self.order=rights._order()
        self.rows=[]
        self.payments=[]
        self.events=[]
        self.last=0
        for op in s.book['ops']:self.apply(op)

    def allocate(self,b,c,local,all_active):
        if not (local or all_active):return
        for tree,units in ((b,local),(4,all_active)):
            if not units:continue
            led=self.legs[tree][c]
            before=led.balances[:]
            led.credit(self.qty[tree],units)
            for i,(u,v) in enumerate(zip(before,led.balances,strict=True)):
                if u!=v:self.rows.append((self.last,i+1,int(tree==4),c,v-u))
        self.events.append(('credit',b,c,local,all_active))

    def flush(self,b):
        for c in range(2):
            left=self.dust[b][c]
            if left:
                self.allocate(b,c,left,0)
                self.events.append(('dust',b,c,left))
                self.dust[b][c]=0

    def apply(self,op):
        b,kind,t=op['bucket'],op['action'],op['time']
        need(self.last<=t<=self.s.stamp,'Clock regression')
        self.last=t
        self.events.append(('time',t))
        if kind=='claim':
            n,c=op['ordinal'],op['coin']
            due=self.due(n)[c]
            need(sum(due)==op['paid']>0,'Wrong LP payment')
            self.payments.append((n,c,due))
            for k in (b,4): self.legs[k][c].balances[n-1]=0
            self.events.append(('paid',n,c,sum(due)))
            return
        entering=kind in ('activate','grow')
        if entering:
            for k in range(4):self.flush(k)
        for j,gross in enumerate(op['gross']):
            for c,v in enumerate(gross):
                if not v:continue
                lots,self.dust[b][c]=divmod(self.dust[b][c]+v,20)
                self.burn[c]+=lots
                self.reserve[b][c]+=lots
                self.allocate(b,c,16*lots,2*lots)
                self.events.append(('fees',b,c,20*lots,self.dust[b][c]))
            if entering:self.flush(b)
            if entering or j==0 and kind in ('replace','compound','close'):
                self.reserve[b]=[0,0]
        if entering:
            i=op['ordinal']-1
            prev=self.qty[b][i]
            need((prev==0)==(kind=='activate'),'Activation order')
            inc=int(op['issued'])
            for k,delta in ((b,inc),(4,int(not prev))):
                if not delta:continue
                for led in self.legs[k]:led.raise_weight(self.qty[k],i,delta)
                self.qty[k][i]+=delta
            self.events.append(('add',i+1,b,prev,inc,sum(self.qty[b]),sum(self.qty[4]),int(op['net'])))
        if kind=='close':self.flush(b)

    def due(self,n):
        b=self.s.book['entries'].get(str(n),(0,0))[0]
        return [[self.legs[k][c].balances[n-1] for k in (b,4)] for c in (0,1)]

    def check(self,name):
        s=self.s
        keys=s.book['keys']
        rows=[]
        for n in sorted(map(int,s.book['entries']))+[5,100]:
            pair=self.due(n)
            need(components(s,s.ids[n-1])==pair,'Credit mismatch '+str(n))
            rows.append([n,pair])
        for k,b in enumerate(keys+[0]):
            need(s.get('rewards','allocationTree(uint256)',b)==[sum(self.qty[k]),
                 *[sum(l.balances) for l in self.legs[k]]],'Outstanding tree')
        for c,coin in enumerate(s.legs):
            rewards=sum(sum(tree[c].balances) for tree in self.legs)
            fees=self.burn[c]+sum(v[c] for v in self.reserve+self.dust)
            need(s.cash('rewards',coin)==s.one('rewards','liabilities(address)',coin)==rewards and
                 s.cash('fees',coin)==s.one('fees','accounted(address)',coin)==fees and
                 s.one('fees','buybackBalance(address)',coin)==self.burn[c],'Backing')
            for k,b in enumerate(keys):
                need(s.one('fees','compoundBalance(uint256,address)',b,coin)==self.reserve[k][c] and
                     s.one('fees','dust(uint256,address)',b,coin)==self.dust[k][c],'Dust or compound')
        s.results.setdefault('rights',{})[name]=dict(active=sum(self.qty[4]),components_sha256=hash_rows(rows),
            earnings_sha256=hash_rows(self.rows),burn=self.burn,unpaid=[s.cash('rewards',c) for c in s.legs])
        print('Reconciled',name,flush=True)


def owner(s,n):
    return s.book.get('owners',{}).get(str(n),s.other if n==1000 else s.gov)


def transfer(s,n,new):
    old=owner(s,n)
    token=s.ids[n-1]
    prior=components(s,token)
    need(new!=old,'No ownership change')
    s.step('move NFT',s.tx(old,'nft','transferFrom(address,address,uint256)',number(old),number(new),token))
    s.book.setdefault('owners',{})[str(n)]=new
    need(s.one('nft','ownerOf(uint256)',token)==number(new) and components(s,token)==prior,'Transfer changed rights')


def royalty(s,unit):
    v=s.one
    addr=number(s.a['currency_0'])
    weights={int(n):1+(rights._order()[int(n)-1]>>11) for n in s.book['entries']}
    total=sum(weights.values())
    if not s.book.get('royalty'):
        need(v('royalties','assetCount()')==1,'Currency inventory')
        s.step('admit original currency',s.tx(s.gov,'nft','addRoyaltyAsset(address)',addr))
    for k,c in enumerate((0,addr)):
        need(v('royalties','eligibleWeight(address)',c)==total,'Royalty weight')
        value=total*unit*(1+k)
        tx=s.tx(s.gov,'currency_0','mint(address,uint256)',number(s.a['royalties']),value) if c else (
            {'from':s.gov,'to':s.a['royalties'],'value':hex(value),'data':'0x'})
        s.step('receive royalties',tx)
        got,_=s.step('sync royalties',s.tx(s.gov,'royalties','sync(address)',c))
        need(got==[value],'Actual royalty receipt')
        history=sum(x[1] for x in s.book.get('royalty',[]))+unit
        prior=0
        for n in list(weights)+[5,100]:
            due=v('royalties','claimable(uint256,address)',s.ids[n-1],c)
            cutoff=s.book.get('late',{}).get(str(n),0)
            want=(history-cutoff)*weights.get(n,0)*(1+k)
            need(due==want,'Royalty credit')
            prior+=want
        need(prior==s.cash('royalties',c)==v('royalties','liabilities(address)',c),'Royalty backing')
    s.book.setdefault('royalty',[]).append([s.stamp,unit])
    s.results['weights']=[sum(w==i for w in weights.values()) for i in (1,2,3)]


def partial(s,n,c):
    token=s.ids[n-1]
    due=sum(Ledger4(s).due(n)[c])
    who=owner(s,n)
    bal=s.cash(who,s.legs[c])
    tx=s.tx(who,'rewards','claim(uint256,address)',token,s.legs[c])
    got,_=s.step('partial claim',tx,claim=True)
    need(got==[due] and due>0 and s.cash(who,s.legs[c])==bal+due,'Partial payout')
    s.book['ops'].append(dict(action='claim',bucket=s.book['entries'][str(n)][0],
                            time=s.stamp,ordinal=n,coin=c,paid=due))
