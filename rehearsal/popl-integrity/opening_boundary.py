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
    jobs = {i: {key: row[key] for key in ('from','to','data','value')}
            for stage,i,_,row in screen.lab.jobs(args.cache)
            if stage == 'population' and i in (4,5,145)}
    old = v(ledger,'mintEnd()')
    end = old + 60
    cutoff = end + 3600
    revision = v(ledger,'mintEndRevision()')
    need(old == ctx['sale_end'] and not v('nft','mintedCount()'), 'Partial-sale setup')
    for mint in (jobs[4],jobs[5]):
        need(mint['from'] == s.gov and mint['to'] == s.a['seadrop']
             and mint['data'].startswith('0x161ac21f'), 'Unexpected public checkout')
    s.at(old-1)
    s.step('ten at old end minus one',jobs[4])
    need(v('nft','mintedCount()') == 10, 'First sale')
    coin = number(s.a['currency_0'])
    s.step('admit original royalty currency',s.tx(s.gov,'nft','addRoyaltyAsset(address)',coin))

    def receive(eth,units):
        s.step('receive ETH',dict(to=s.a[ledger],data='0x',value=hex(eth),**{'from':s.gov}))
        s.step('receive token',s.tx(s.gov,'currency_0','mint(address,uint256)',number(s.a[ledger]),units))

    receive(13,17)
    # A distinct sale revision must reach every binding before reopening.
    s.at(old)
    s.step('mint-only pause',s.tx(s.gov,'nft','setMintPaused(bool)',1))
    s.step('extend final public sale',s.tx(s.gov,'nft','setMintEnd(uint64)',end))
    cfg = g('seadrop_mint','mintConfig()')
    need(cfg[10] == old and v(ledger,'mintEndRevision()') == revision+1
         and v(ledger,'royaltiesOpenAt()') == cutoff, 'Revised cutoff')
    cfg[10] = end
    s.step('bind new public end',s.tx(s.gov,'seadrop_mint',
        'configure((uint16,uint16,uint16,uint16,uint8,uint48,uint48,uint48,uint48,uint48,uint48,bool,bytes32,address,bytes32),uint128,bytes32)',
        *cfg,v('seadrop_mint','reviewedMintPrice()'),number(digest(b'isolated extension review'))))
    expected = g('seadrop_mint','expectedPublicDrop()')

    def advertised():
        return g('seadrop','getPublicDrop(address)',number(s.a['nft']))

    need(advertised()[2] == old and expected[2] == end,'Mismatched public stages not detected')
    s.step('synchronize public checkout',s.tx(s.gov,'nft',
           'updatePublicDrop(address,(uint80,uint48,uint48,uint16,uint16,bool))',number(s.a['seadrop']),*expected))
    need(advertised() == expected and v(ledger,'mintEnd()') == end, 'Checkout end mismatch')
    s.step('resume mint',s.tx(s.gov,'nft','setMintPaused(bool)',0))
    s.at(end)
    s.step('ten at revised end',jobs[5])
    need(v('nft','mintedCount()') == 20,'Second sale')
    s.at(end+1)
    s.reject('cannot reopen after end',s.tx(s.gov,'nft','setMintEnd(uint64)',end+60),'InvalidState')
    need(v('seadrop_mint','currentPhase()') == 0,'Sale still active')
    ordinals = [1,2,18,3]
    ids = [ctx['ids'][n-1] for n in ordinals]
    weights = [2,1,3,1]
    pool = number(jobs[145]['data'][74:138])
    activations = []

    def activate(index):
        token = ids[index]
        need(v('nft','ownerOf(uint256)',token) == number(s.gov), 'Mint owner')
        prices(s,g('state_view','getSlot0(bytes32)',pool)[0])
        tx = s.tx(s.gov,'activation_entry',
                  'executeReviewed((uint256,bytes32,address,uint256,uint128,uint256,bool),uint16,bytes32)',
                  token,pool,0,55*10**15,1,s.until,0,300,v('protocol_policy','entryFingerprint()'),gas=32_000_000)
        tx['value'] = hex(55*10**15)
        stats,_,diff = screen.entry(node,tx,s.state)
        s.state = project(node,s.state,diff)
        need(v(ledger,'activationCount()') == index+1 and v(ledger,'weightOf(uint256)',token) == weights[index]
             and v('vault','sharesOf(uint256)',token) > 0,'Enrollment or LP credit')
        activations.append(dict(ordinal=ordinals[index],weight=weights[index],offset=s.until-300-cutoff,gas=stats))

    def payable(asset):
        return [v(ledger,'claimable(uint256,address)',token,asset) for token in ids]

    def claim(who,token,asset):
        return s.tx(who,ledger,'claim(uint256,address)',token,asset,gas=12_000_000)

    def amounts(asset):
        return [v(ledger,field+'(address)',asset) for field in ('liabilities','openingPool','orphaned','accounted')]

    s.at(old+3600)
    activate(0)
    need(not v(ledger,'royaltiesOpen()') and amounts(0) == [0,13,0,13] and amounts(coin) == [0,17,0,17],
         'Opening at superseded deadline')
    s.reject('old cutoff locked',claim(s.gov,ids[0],0),'InvalidState')
    s.step('currency outage',s.tx(s.gov,'currency_0','failFor(address)',number(s.a[ledger])))
    s.at(cutoff-1)
    activate(1)
    activate(2)
    s.reject('one second early',claim(s.gov,ids[2],0),'InvalidState')
    need(not any(payable(0)) and not v(ledger,'royaltiesOpen()'), 'Premature settlement')
    s.at(cutoff)
    activate(3)
    eth = [5,2,6,0]
    erc = [6,3,8,0]
    need(v(ledger,'royaltiesOpen()') and payable(0) == eth and amounts(0) == [13,0,0,13]
         and amounts(coin) == [0,17,0,17], 'Incorrect opening cohort')
    before = s.cash(s.gov,0)
    paid,_ = s.step('ETH at cutoff during outage',claim(s.gov,ids[0],0),claim=True)
    need(paid == [eth[0]] and s.cash(s.gov,0) == before + eth[0], 'Healthy payout')
    s.at(cutoff+1)
    s.step('currency restored',s.tx(s.gov,'currency_0','failFor(address)',0))
    _,trace = s.step('recover opening',s.tx(s.gov,ledger,'sync(address)',coin))
    need(s.events(trace,ledger,'InitialRoyaltiesAllocated(address,uint256,uint256,uint256)') == [[coin,17,3,6]]
         and payable(coin) == erc and amounts(coin) == [17,0,0,17], 'Wrong recovered cohort')
    other = ctx['extra']['entrant']
    need(other != s.gov, 'Different recipient required')
    s.step('transfer NFT after recovery',s.tx(s.gov,'nft','transferFrom(address,address,uint256)',
           number(s.gov),number(other),ids[2]))
    s.reject('prior holder cannot collect',claim(s.gov,ids[2],coin),'Unauthorized')
    receive(7,7)
    payouts = []
    for asset,opening in ((0,eth),(coin,erc)):
        unclaimed = [amt + w for amt,w in zip(opening,weights)]
        if asset == 0:
            unclaimed[0] -= paid[0]
        need(payable(asset) == unclaimed and v(ledger,'eligibleWeight(address)',asset) == 7,'Subsequent income')
        for i,token in enumerate(ids):
            who = other if i == 2 else s.gov
            before = s.cash(who,asset)
            out,_ = s.step('current holder claim',claim(who,token,asset),claim=True)
            need(out == [unclaimed[i]] and s.cash(who,asset) == before+out[0], 'Wrong actual payout')
        need(not any(payable(asset)) and amounts(asset) == [0]*4 and not s.cash(ledger,asset),'Remaining balance')
        payouts.append(dict(currency='ERC20' if asset else 'wei',opening=opening,after_cutoff=unclaimed,
                            paid_total=sum(unclaimed)+(0 if asset else paid[0]),outstanding=0))
    s.results.update(proof=proof,genesis=screen.GENESIS_SHA,activations=activations,original_end=old,
                     revised_end=end,opening=cutoff,sold=v('nft','mintedCount()'),transferred=18,
                     paid_at_cutoff_wei=paid[0],payouts=payouts,
                     scope='Isolated V12 call projections with local sale, feed and currency fixtures. No live checkout or submission.')
    s.done()
