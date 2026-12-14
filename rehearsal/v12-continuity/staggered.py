"""Sparse sale and staggered cohorts from the same authenticated V12 genesis."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from series import Sequence, DAY, number, screen, need, rights, project, hash_rows, mode, walk, record
from journey import contribute, request, components, move, pay
from fixture import RPCError
from market_move import check_falling_move
from series import CONF, accounting, math

DAY8 = '56c6945b11b932d7fb910dac55e80c3c2313aeee3d5417224f3eeddbdedf3557'


class Cohorts(Sequence):
    def step(self, label, tx, **kwargs):
        try:
            return super().step(label,tx,**kwargs)
        except RPCError:
            frames = [(k.get('input','')[:10],k.get('output','')[:10]) for k in walk(self.trace(tx))
                      if k.get('error')]
            print('refused',label,frames[:8],flush=True)
            raise

    def __init__(self,node,ctx,info,folder,resume):
        self.node,self.ctx,self.folder = node,ctx,folder
        self.a = ctx['contracts']
        self.ids = ctx['ids'][:10]
        self.head = node.head()
        self.stamp = number(self.head['timestamp'])
        need(self.head['hash']==info['genesis'] and not self.head['transactions'], 'Seed identity')
        need(screen.lab.identities(node,ctx,info['runtime_keccak'])==info['external'], 'Runtime identity')
        # Anvil genesis may report a placeholder trie root. As in screen.verify,
        # take a mined empty block as the reference before projecting any calls.
        node.call('evm_setNextBlockTimestamp',self.stamp+1)
        node.call('evm_mine')
        node.reconstruct = False
        self.head=node.head()
        self.stamp+=1
        need(not self.head['transactions'] and number(self.head['timestamp'])==self.stamp and
             self.head['parentHash']==info['genesis'] and number(self.head['stateRoot'])!=0,
             'Seed anchor')
        self.state,self.results = {},{}
        self.origin = dict(initial_genesis=screen.GENESIS_SHA)
        self.entries,self.series,self.maintenance,self.costs,self.rejections = [],[],[],[],[]
        self.legs = (0,number(self.a['zzz']))
        self.initial_calls = node.calls
        self.until = self.stamp+300
        self.active=0
        self.gov = '0x'+format(self.one('access','governance()'),'040x')
        self.other = ctx['extra']['entrant']
        self.pool = self.one('pools','contributionPool()')
        if resume:
            snap = screen.load(resume,DAY8)
            self.advance(snap['elapsed'],False)
            self.state,self.results = snap['overlay'],snap['proofs']
            self.costs,self.entries = snap['costs'],snap['entries']
            self.series,self.maintenance = snap['positions'],snap['upkeep']
            self.active,self.royalty,self.visited = 5,snap['royalty'],set(snap['visits'])
            self.bucket=self.one('vault','bucketAt(uint256)',0)
            self.current=self.legs_now()
            self.last_rights=self.full_rights()
            need(self.last_rights==snap['rights'] and list(self.current)==self.series[-1]['ids']
                 and self.spot()==int(self.series[-1]['sqrt_x96']), 'Day 8 handover')
            self.snapshot()
            self.results['reused_day8_sha256']=DAY8
            self.origin.update(reused_day8_sha256=DAY8, reused_cost_rows=len(self.costs),
                               calls_scope='Resumed instance only. Earlier projected actions are included in the rows.')
            return
        jobs = list(screen.lab.jobs(Path('cache-q03-fullgraph-20261203')))
        for label,idx in [('fund second fixture holder',0),('ten dormant mints',2)]:
            row = jobs[idx][3]
            need(row['from']==self.gov and row['to']==(self.other if idx==0 else self.a['seadrop'])
                 and row['data'][:10]==('0x' if idx==0 else '0x161ac21f'),'Unexpected fixture action')
            self.step(label,{key:row[key] for key in ('from','to','data','value')})
        need(self.one('nft','mintedCount()')==len(self.ids) and
             not self.one('membership','totalEligible()'), 'Sparse population')
        self.royalty = [0]*10

    def full_rights(self):
        rows = []
        order = rights._order()
        for i,nft in enumerate(self.ids):
            owner = self.one('nft','ownerOf(uint256)',nft)
            shares = self.one('vault','sharesOf(uint256)',nft)
            paid = self.one('vault','contributionUSD(uint256)',nft)
            enabled = self.one('membership','eligible(uint256)',nft)
            weight = self.one('royalties','weightOf(uint256)',nft)
            due = self.one('royalties','claimable(uint256,address)',nft,0)
            need(owner==number(self.gov) and bool(shares)==bool(paid)==bool(enabled)
                 and weight==enabled*(1+(order[i]>>11)) and due==self.royalty[i],
                 'Cohort ownership, membership, rarity or royalty')
            if not enabled:
                need(components(self,nft)==[[0,0],[0,0]],'Dilution by dormant NFT')
            rows.append([owner,shares,paid,enabled,weight])
        need(sum(r[1] for r in rows)==self.one('vault','bucketTotalShares(uint256)',self.bucket)
             and sum(r[2] for r in rows)==self.group_now()[4]
             and sum(r[3] for r in rows)==self.active==self.one('membership','totalEligible()')
             and sum(self.royalty)==self.cash('royalties',0)==self.one('royalties','liabilities(address)',0),
             'Aggregate rights')
        return dict(active=self.active,minted=len(self.ids),rights_sha256=hash_rows(rows),
                    unclaimed_royalty_wei=sum(self.royalty))

    def receive_royalty(self, unit):
        weights = [self.one('royalties','weightOf(uint256)',nft) for nft in self.ids]
        value = unit*sum(weights)
        self.step('royalty receipt',{'from':self.gov,'to':self.a['royalties'],'value':hex(value),'data':'0x'})
        out,_ = self.step('royalty checkpoint',self.tx(self.gov,'royalties','sync(address)',0))
        need(out==[value] and self.stamp>=self.one('royalties','royaltiesOpenAt()'),'Royalty checkpoint')
        self.royalty = [prior+w*unit for prior,w in zip(self.royalty,weights,strict=True)]
        self.last_rights = self.full_rights()

    def first(self):
        # Enter the initial main with the first holder, independently of all earlier runs.
        self.advance(0,False)
        seed = list(screen.lab.jobs(Path('cache-q03-fullgraph-20261203')))[103][3]
        price = 2000*10**18
        for role,usd in [('eth',price),('zzz',10**18)]:
            for copy in ('a','b'):
                self.step('refresh seed feeds',self.tx(self.gov,role+'_feed_'+copy,
                          'set(int256,uint256,uint256)',usd,self.stamp,self.stamp))
        tx,active = request(self,0)
        need(not active and tx['data'][:10]==seed['data'][:10] and
             tx['data'][-64:]==seed['data'][-64:] and self.one('vault','bucketCount()')==0,
             'Initial empty custody or policy')
        cost,trace,diff = screen.entry(self.node,tx,self.state)
        self.state = project(self.node,self.state,diff)
        self.bucket = self.one('vault','bucketAt(uint256)',0)
        self.active=1
        self.current=self.inspect('first activation')
        self.visited=set(self.current)
        self.last_rights=self.full_rights()
        need(len(self.current)==1 and self.group_now()[6]==self.stamp and
             self.one('vault','sharesOf(uint256)',self.ids[0])>0,'Initial main')
        self.snapshot()
        self.results['first_activation_gas']=cost
        print('First main opened',flush=True)


def stagger(s):
    s.first()
    s.advance(3600)
    s.receive_royalty(1001)
    contribute(s,1,True,incumbent=0)
    contribute(s,0,False,30)
    s.step('enable second position',mode(s,1))
    move(s,2,1,2)
    s.upkeep('replace',2)
    s.advance(3*DAY)
    s.receive_royalty(2003)
    contribute(s,2,False)
    s.advance(5*DAY)
    s.step('disable',mode(s,0))
    contribute(s,3,True)
    s.upkeep('replace',1)
    s.advance(8*DAY)
    s.receive_royalty(3007)
    contribute(s,4,False)
    contribute(s,2,True,25)
    s.step('enable again',mode(s,1))
    record(s.folder/'private-day8.json',dict(overlay=s.state,elapsed=8*DAY,rights=s.last_rights,
            visits=sorted(s.visited),royalty=s.royalty,positions=s.series,entries=s.entries,
            upkeep=s.maintenance,costs=s.costs,proofs=s.results,requests=s.node.calls-s.initial_calls))
    print('Day 8 digest',screen.lab.sha(s.folder/'private-day8.json'),flush=True)


def later(s, *, recovery_only=False):
    s.advance(10*DAY)
    original = s.spot()
    center = s.group_now()[5]
    bound = s.get('liquidity','ticks(uint256)',s.current[0])[1]
    edge = accounting._sqrt(bound)
    end = math.isqrt(10000*center**2*edge**2//(1420*edge**2+8580*center**2))
    need(original < end < edge, 'Expected falling market')
    check_falling_move(s, end)
    need(s.get(CONF,'marketSides(uint256)',s.bucket)==[2,2],'Did not reach falling threshold')
    # Day eight enabled the residual. This is a geometry change subject to
    # cooldown, not evidence that an ordinary price timer has matured.
    need(s.one('portfolio_policy','configurationPending(uint256)',s.bucket)==1 and
         s.get(CONF,'condition(uint256)',s.bucket)==[0,0,1] and
         s.one(CONF,'ready(uint256)',s.bucket)==1, 'Expected pending geometry change')
    from outside import marked_adjustment
    marked_adjustment(s,2)
    s.results['replacement_trigger']='governed mode change after cooldown'
    if recovery_only:
        # A fresh ZZZ entrant immediately after the new dual placement.
        contribute(s,5,True)
        return
    s.advance(15*DAY)
    s.receive_royalty(4009)
    contribute(s,5,False)
    s.advance(21*DAY)
    s.upkeep('harvest')
    pay(s,0)
    s.receive_royalty(5003)
    s.results['royalty_checkpoints_wei']=s.royalty


if __name__=='__main__':
    cli=screen.parser()
    cli.add_argument('--day8',type=Path)
    cli.add_argument('--recovery-only',action='store_true',
                     help='Resume the reviewed day-eight prefix and stop after the post-recovery entry')
    args=cli.parse_args()
    if args.recovery_only and not args.day8:
        cli.error('--recovery-only requires --day8')
    args.output.mkdir(exist_ok=False)
    ctx,info,genesis,_=screen.state(args)
    with screen.lab.Lab(args.anvil,args.population/'private-genesis.json',args.output/'lab',
                        number(genesis['timestamp'])) as node:
        s=Cohorts(node,ctx,info,args.output,args.day8)
        if not args.day8:
            stagger(s)
        later(s,recovery_only=args.recovery_only)
        s.finish()
