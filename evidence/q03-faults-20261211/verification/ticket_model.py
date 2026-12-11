"""Independent exact-unit ticket oracle for NEW fault/aged-state scenarios.

No production bitmap/tree/coefficient arithmetic is used to calculate payable
amounts. Whole cycles pay each ticket once; the bounded remainder is walked
one actual ticket at a time. Ledger storage observations never set expectations.
"""
from copy import deepcopy
MAX=2**256

def require(ok,message):
 if not ok:raise ValueError(message)

def weight(ordinal):return 1 if ordinal<=599 or ordinal==1000 else 2 if ordinal<=899 else 3

class TicketModel:
 def __init__(self,assets,incumbent,entrant):
  require(len(assets)==65 and len(set(assets))==65,'65 exact model currencies')
  self.assets=list(assets);self.orders=list(range(999,0,-1));self.active=999
  self.owners={i:(entrant if i==1000 else incumbent)for i in range(1,1001)}
  self.entrant=entrant;self.incumbent=incumbent;self.ticket={};at=1
  for i in self.orders:self.ticket[i]=at;at+=weight(i)
  require(at==1500,'Independent incumbent1499-ticket population')
  self.ticket[1000]=1500
  self.books={a:{'opening':2996,'pending':0,'initial':False,'count':999,'weight':1499,'cursor':0,'rounds':0,'received':2996,'paid':0,'earned':{i:0 for i in range(1,1001)},'claimed':{i:0 for i in range(1,1001)},'boundaries':list(range(1 if j==0 else 8,1000)),'birth1000':None}for j,a in enumerate(assets)}
  self.faults=set();self.events=[]
 def clone(self):return deepcopy(self)
 def unit_owners(self,count):
  order=self.orders[:count]
  return [i for i in order for _ in range(weight(i))]
 def allocate(self,asset,amount,count,*,preview=False):
  require(type(amount)is int and 0<=amount<MAX,'Model raw receipt')
  book=deepcopy(self.books[asset])if preview else self.books[asset]
  owners=self.unit_owners(count);require(len(owners)==book['weight']and owners,'Exact eligible ticket population')
  full,remainder=divmod(amount,len(owners));cursor=book['cursor']
  # This is an actual bounded ticket walk, not production interval-prefix math.
  for i in owners:book['earned'][i]+=full
  for offset in range(remainder):book['earned'][owners[(cursor+offset)%len(owners)]]+=1
  nextcursor=(cursor+remainder)%len(owners)
  turns=full+(1 if cursor+remainder>=len(owners)else 0)
  book['rounds']=(book['rounds']+turns)%MAX;book['cursor']=nextcursor
  require(sum(book['earned'].values())==book['received']-book['opening']-book['pending']+amount if preview else True,'Preview assignment conservation')
  return book
 def receipt(self,asset,amount):
  require(asset in self.books and type(amount)is int and amount>0,'Model receipt')
  b=self.books[asset];require(b['received']-b['paid']+amount<MAX,'Actual uint256 unpaid-backing domain; historical received may exceed it')
  b['received']+=amount;b['pending']+=amount;self.events.append({'op':'receipt','asset':asset,'amount':str(amount)})
 def sync(self,asset):
  require(asset not in self.faults,'Faulted sync must not change model')
  b=self.books[asset];amount=b['pending']+(b['opening']if not b['initial']else 0)
  cohort=999 if not b['initial']else b['count']
  before=b['cursor'];self.allocate(asset,amount,cohort)
  b['pending']=0;b['opening']=0;b['initial']=True
  if self.active>b['count']:
   b['count']=self.active;b['weight']=sum(weight(i)for i in self.orders)
   b['boundaries'].append(self.active);b['birth1000']=b['rounds']
  require(sum(b['earned'].values())==b['received'],'All exact gross units assigned')
  self.events.append({'op':'sync','asset':asset,'amount':str(amount),'cohort':cohort,'cursorBefore':before,'cursorAfter':b['cursor']})
  return {'amount':amount,'count':cohort,'weight':1499 if cohort==999 else 1500,'cursorBefore':before,'cursorAfter':b['cursor']}
 def activate(self):
  require(self.active==999,'Only one genuinely new final entrant')
  allocations={}
  for asset in self.assets:
   if asset not in self.faults:allocations[asset]=self.sync(asset)
  self.active=1000;self.orders.append(1000)
  for asset in self.assets:
   if asset not in self.faults:
    b=self.books[asset];b['count']=1000;b['weight']=1500;b['boundaries'].append(1000);b['birth1000']=b['rounds']
  self.events.append({'op':'activate','ordinal':1000,'deferred':sorted(self.faults)})
  return allocations
 def projected(self,asset):
  require(asset not in self.faults,'Unavailable is not zero')
  b=self.books[asset];amount=b['pending']+(b['opening']if not b['initial']else 0)
  copy=self.allocate(asset,amount,999 if not b['initial']else b['count'],preview=True)
  return {i:copy['earned'][i]-b['claimed'][i]for i in range(1,1001)}
 def claim(self,asset,ordinal):
  self.sync(asset);b=self.books[asset];value=b['earned'][ordinal]-b['claimed'][ordinal]
  b['claimed'][ordinal]+=value;b['paid']+=value
  require(sum(b['claimed'].values())==b['paid']and b['received']-b['paid']==sum(b['earned'][i]-b['claimed'][i]for i in b['earned']),'Exact whole-unit payout backing')
  self.events.append({'op':'claim','asset':asset,'ordinal':ordinal,'amount':str(value),'owner':self.owners[ordinal]})
  return value
 def expected_books(self,asset):
  b=self.books[asset];liabilities=sum(b['earned'][i]-b['claimed'][i]for i in b['earned'])
  return {'eligibleCount':b['count'],'eligibleWeight':b['weight'],'accounted':liabilities+b['opening'],'liabilities':liabilities,'openingPool':b['opening'],'orphaned':0,'allocationCursor':b['cursor'],'actual_raw_balance':b['received']-b['paid']}
