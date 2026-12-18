"""Forward-only overlay from the pinned already-sealed pre-mint CLI genesis."""
from pathlib import Path
import sys
HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'popl-continuity'))
from access_matrix import inventory
from session import Scenario, screen, need, number, digest, address, project
from timing import prices

proof, found = inventory(Path(sys.argv.pop()).resolve(strict=True))
args = screen.parser().parse_args()
args.output.mkdir(exist_ok=False)
ctx,info,genesis,_ = screen.state(args)
start = number(genesis['timestamp'])
path = args.population/'private-genesis.json'


class Sale(Scenario):
    def __init__(self,node):
        self.node,self.folder,self.state = node,args.output,{}
        self.a = ctx['contracts']
        self.legs = (0,number(self.a['zzz']))
        self.gov = address(self.one('access','governance()'))
        self.costs,self.rejections,self.results = [],[],{}

    def at(self,stamp):
        need(number(self.node.head()['timestamp'])<stamp,'No backwards time')
        self.node.reconstruct = True
        try:
            self.node.call('evm_setNextBlockTimestamp',stamp)
            self.node.call('evm_mine')
        finally:
            self.node.reconstruct = False
        self.head = self.node.head()
        self.until = stamp+300
        need(number(self.head['timestamp'])==stamp and self.head['transactions']==[], 'Empty lab block')


with screen.lab.Lab(args.anvil,path,args.output/'node',start) as node:
    node.reconstruct = False
    need(screen.lab.identities(node,ctx,info['runtime_keccak'])==info['external'],'Runtime identity')
    s = Sale(node)
    v,g = s.one,s.get
    ledger = 'royalty_rewards'
    jobs = {i:(stamp,{k:row[k] for k in ('from','to','data','value')}) for stage,i,stamp,row
            in screen.lab.jobs(args.cache) if stage=='population' and i in (4,145)}
    stamp,mint = jobs[4]
    s.at(stamp)
    need(mint['to']==s.a['seadrop'] and mint['from']==s.gov and mint['data'].startswith('0x161ac21f')
         and v('nft','mintedCount()')==0,'Unexpected public stage fixture')
    s.step('ten existing fixture orders',mint)
    need(v('nft','mintedCount()')==10,'Unexpected sale count')
    end = v(ledger,'mintEnd()')
    need(end==ctx['sale_end'] and end>stamp,'Sale end')
    for new in (end+60,end):
        s.step('future end',s.tx(s.gov,'nft','setMintEnd(uint64)',new))
        need(v(ledger,'mintEnd()')==new and v(ledger,'royaltiesOpenAt()')==new+3600,'Opening moved incorrectly')
    review = number(digest(b'isolated bounded royalty capacity'))
    capacity = v(ledger,'assetCapacity()')
    count = v(ledger,'assetCount()')
    print('pre-sale capacity and currency count',capacity,count)
    need(capacity==16 and count==1,'Initial currencies')
    increase = lambda n:s.tx(s.gov,'nft','increaseRoyaltyAssetCapacity(uint8,bytes32)',n,review)
    s.step('extend capacity',increase(64))
    s.reject('cannot reduce admitted capacity',increase(16),'InvalidConfiguration')
    coin = number(s.a['currency_0'])
    admit = s.tx(s.gov,'nft','addRoyaltyAsset(address)',coin)
    s.step('admit original currency',admit)
    s.reject('duplicate admission',admit,'InvalidConfiguration')
    need(v(ledger,'assetCapacity()')==64 and v(ledger,'assetCount()')==2 and v(ledger,'isAsset(address)',coin),
         'Currency admission mismatch')

    # No activation by the deadline. The first later entrant must get nothing automatically.
    value = 17
    need(s.cash(ledger,0)==0,'Prior receipts')
    s.step('early ETH receipt',{'from':s.gov,'to':s.a[ledger],'data':'0x','value':hex(value)})
    def sync():
        s.step('synchronize',s.tx(s.gov,ledger,'sync(address)',0))
    def amount(name):
        return v(ledger,name+'(address)',0)
    def rights():
        return [v(ledger,'claimable(uint256,address)',i,0) for i in ctx['ids'][:10]]
    s.at(end+3599)
    sync()
    need(not v(ledger,'royaltiesOpen()') and amount('openingPool')==value and not any(rights()),'Early income')
    s.at(end+3600)
    sync()
    need(v(ledger,'royaltiesOpen()') and amount('orphaned')==value and amount('openingPool')==0,
         'Zero cohort not held')
    all_units = s.tx(s.gov,ledger,'allocateAllUnallocated(address,bytes32)',0,review)
    s.reject('no enrolled NFT',all_units,'InvalidConfiguration')
    s.at(end+3601)
    original = jobs[145][1]
    pool = number(original['data'][74:138])
    spot = g('state_view','getSlot0(bytes32)',pool)[0]
    prices(s,spot)
    first = ctx['ids'][0]
    need(v('nft','ownerOf(uint256)',first)==number(s.gov),'No first owner')
    tx = s.tx(s.gov,'activation_entry',
              'executeReviewed((uint256,bytes32,address,uint256,uint128,uint256,bool),uint16,bytes32)',
              first,pool,0,55*10**15,1,s.until,0,300,v('protocol_policy','entryFingerprint()'),gas=32000000)
    tx['value'] = hex(55*10**15)
    stats,_,diff = screen.entry(node,tx,s.state)
    s.state = project(node,s.state,diff)
    need(v(ledger,'activationCount()')==1 and not any(rights()) and amount('orphaned')==value,
         'First late entrant captured opening pool')
    s.step('explicit seven units',s.tx(s.gov,ledger,'allocateUnallocated(address,uint256,bytes32)',0,7,review))
    need(rights()==[7]+[0]*9 and amount('liabilities')==7 and amount('orphaned')==10,'Partial allocation')
    amount_all,_ = s.step('explicit remainder',all_units)
    need(amount_all==[10] and rights()==[17]+[0]*9 and amount('liabilities')==17 and amount('orphaned')==0,
         'Remaining allocation')
    prior = s.cash(s.gov,0)
    paid,_ = s.step('exact holder payout',s.tx(s.gov,ledger,'claim(uint256,address)',first,0),claim=True)
    need(paid==[value] and not any(rights()) and s.cash(ledger,0)==amount('accounted')==0 and
         s.cash(s.gov,0)==prior+value,'Claim did not settle')
    s.results.update(proof=proof,genesis=screen.GENESIS_SHA,activation=stats,receipt=value,allocated=[7,10],
                     paid=paid[0],offsets=[3599,3600,3601],minted=10,active=1,
                     scope='Isolated pre-mint runtime and local sale fixture, not OpenSea checkout.')
    s.done()
