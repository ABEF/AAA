"""Only a new owned Anvil with a pinned unminted state, no keys, CREATE, signing or seal."""
from pathlib import Path
import sys
import time

sys.path.insert(0,str(Path(__file__).resolve().parent))
from dense import cli, screen, need, STAMP, DAY, number, request, components, prices, record, sha
from four import Sequence, address, selector, hash_rows, release, capsule, sources

INITIAL='0ba68a577c1914578a6e75725e52332a18259808724239f19e81bd9ab4b22ec7'


class Tape(Sequence):
    def send(self,label,tx,limit=24000000,pct=125,distribution=False):
        target,actor=tx['to'],tx['from']
        need(actor in (self.gov,self.other) and target in self.allowed and
             tx.get('data','')[:10] in self.allowed[target] and
             self.node.child.poll() is None and self.node.reconstruct,'Unapproved fixture operation')
        tx={**tx,'gas':hex(limit)}
        try:
            estimate=number(self.call('eth_estimateGas',tx))
            padded=(estimate*pct+99)//100
            need(21000<=padded<=limit,'Outside envelope '+label)
            if not distribution:tx['gas']=hex(padded)
            ret=self.call('eth_call',tx)
        except Exception:
            print('Preflight stopped',label,self.stamp,flush=True)
            raise
        receipt=screen.lab.submit(self.node,tx,self.stamp+1)
        self.stamp+=1
        self.until=self.stamp+300
        self.head=self.node.head()
        need(receipt['status']=='0x1' and receipt['from']==actor and receipt['to']==target and
             self.head['transactions']==[receipt['transactionHash']] and self.head['hash']==receipt['blockHash']
             and number(receipt['gasUsed'])<=number(tx['gas']) and number(self.head['timestamp'])==self.stamp,
             'Synthetic receipt '+label)
        n=number(self.head['number'])
        self.blocks.append(self.head)
        self.txs.append(dict(label=label,tx=tx,receipt=receipt,estimate=estimate,padded=padded))
        record(self.folder/('private-block-%03d.json'%n),dict(block=self.head,**self.txs[-1]))
        print(n,label,flush=True)
        return ret

    def step(self,label,tx):
        return self.send(label,tx)

    def advance_to(self,stamp):
        need(stamp>self.stamp,'Clock')
        self.node.call('evm_setNextBlockTimestamp',stamp)
        self.node.call('evm_mine')
        self.stamp=stamp
        self.until=stamp+300
        self.head=self.node.head()
        need(self.head['transactions']==[] and number(self.head['timestamp'])==stamp,'Fixture clock')
        self.blocks.append(self.head)


def run(args):
    ctx,info,g,_=screen.state(args)
    start=args.population/'private-start.json'
    need(sha(start)==INITIAL,'Preexisting fixture required')
    out=args.output
    with screen.lab.Lab(args.anvil,start,out/'node',number(g['timestamp']),True) as node:
        need(node.genesis==info['genesis'] and screen.lab.identities(node,ctx,info['runtime_keccak'])==info['external'],
             'Only existing guarded graph')
        s=Tape.__new__(Tape)
        s.a,s.ids,s.node,s.folder=ctx['contracts'],ctx['ids'][:10],node,out
        s.blocks,s.txs,s.state=[node.head()],[],{}
        s.stamp=number(g['timestamp'])
        s.gov=address(s.one('access','governance()'))
        s.other=ctx['extra']['entrant']
        s.legs=0,number(s.a['zzz'])
        s.pool=s.one('pools','contributionPool()')
        s.allowed={s.other:{'0x'},s.a['seadrop']:{'0x161ac21f'},s.a['activation_entry']:{'0x6169e438'}}
        for role,sigs in {
            'nft':['setMintEnd(uint64)','transferFrom(address,address,uint256)','addRoyaltyAsset(address)'],
            'zzz':['approve(address,uint256)'],'currency_0':['mint(address,uint256)'],
            'royalties':['sync(address)','claim(uint256,address)'],'vault':['collectFees(uint256,uint256)'],
            'rewards':['claim(uint256,address)'],'access':['setPaused(bool)'],
            'migration':['beginCollectiveExit(bytes32)','closeBucket(uint256,uint256,uint256,uint256)',
                         'allocatePrincipal(uint256)','distributePrincipal(uint256[])']
        }.items():s.allowed[s.a[role]]={selector(sig) for sig in sigs}
        s.allowed[s.a['royalties']].add('0x')
        for role in ('eth','zzz'):
            for copy in ('a','b'):s.allowed[s.a[role+'_feed_'+copy]]={'0xc5d227fb'}
        for who in [s.gov,s.other]:
            need(node.call('eth_getCode',who,'latest')=='0x','Expected synthetic holder')
            node.call('anvil_impersonateAccount',who)
        jobs=list(screen.lab.jobs(args.cache))
        need(not s.one('nft','mintedCount()') and s.one('royalties','assetCount()')==1 and
             not s.one('royalties','assets(uint256)',0) and not s.cash('royalties',0),'Opening inventory')
        s.advance_to(s.stamp+1)
        def local(role,sig,*values,sender=None,label=None,claim=False,distribution=False):
            return s.send(label or sig,s.tx(sender or s.gov,role,sig,*values),
                          12000000 if claim else 24000000,120 if claim else 125,distribution)
        end=s.one('royalties','mintEnd()')
        local('nft','setMintEnd(uint64)',end)
        for k in (0,2):
            s.send(('fund' if not k else 'mint'),{name:jobs[k][3][name] for name in ('from','to','data','value')})
        need(s.one('nft','mintedCount()')==10,'Supply')
        for n in [1,2,3,5,6,9,10]:
            if n==1:
                s.advance_to(max(STAMP,end+3601))
                prices(s,s.spot())
            tx,active=request(s,n-1,n in (2,6),130+n*7)
            need(not active,'New membership')
            s.send('entry',tx,32000000,120)
        s.bucket=s.one('vault','nftBucket(uint256)',s.ids[0])
        def transfer(n):
            local('nft','transferFrom(address,address,uint256)',number(s.gov),number(s.other),s.ids[n-1])
        transfer(2)
        transfer(4)
        coin=number(s.a['currency_0'])
        local('nft','addRoyaltyAsset(address)',coin)
        def pay(unit):
            s.send('receive ETH',dict(to=s.a['royalties'],data='0x',value=hex(unit),**{'from':s.gov}))
            local('royalties','sync(address)',0)
            local('currency_0','mint(address,uint256)',number(s.a['royalties']),unit*3)
            local('royalties','sync(address)',coin)
        pay(100003)
        first=s.stamp
        s.advance_to(first+DAY-6)
        prices(s,s.spot())
        tx,active=request(s,0,False,31)
        need(active,'Expected growth')
        s.send('growth',tx,32000000,120)
        local('vault','collectFees(uint256,uint256)',s.bucket,s.until)
        pay(337)
        for role,c in [('rewards',0),('royalties',coin)]:
            due=s.one(role,'claimable(uint256,address)',s.ids[1],c)
            need(due>0,'Expected claim '+role)
            local(role,'claim(uint256,address)',s.ids[1],c,sender=s.other,claim=True)
            need(not s.one(role,'claimable(uint256,address)',s.ids[1],c),'Claim still due')
        local('access','setPaused(bool)',1)
        local('migration','beginCollectiveExit(bytes32)',number('0x'+hash_rows(s.ids)))
        # Guard both returned legs at independently inspected minima, in raw units.
        from four import buckets, accounting
        legs=buckets.physical(s,s.bucket)
        spot=s.spot()
        expected=buckets.total([accounting._amounts(bounds,spot,size) for size,bounds,*_ in legs.values()])
        need(min(expected)>0,'Missing principal')
        local('migration','closeBucket(uint256,uint256,uint256,uint256)',s.bucket,*expected,s.until)
        for n in [4,6]:local('migration','allocatePrincipal(uint256)',n)
        transfer(3)
        subset=[s.ids[k-1] for k in (1,2,4,5)]
        local('migration','distributePrincipal(uint256[])',32,len(subset),*subset,distribution=True)
        transfer(1)
        local('access','setPaused(bool)',0)
        pay(101)
        record(out/'private-history.json',dict(blocks=s.blocks,txs=s.txs,release=release))
        screen.lab.capture(node,out,s.head)
        print('Captured',len(s.blocks),len(s.txs),sha(out/'private-history.json'),sha(out/'private-accounts.json'),flush=True)
        sources(capsule)

if __name__=='__main__':run(cli())
