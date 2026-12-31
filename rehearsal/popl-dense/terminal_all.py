"""Close and settle all four funded ledgers, with restarts between bounded pages."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from dense import restore,save,screen,project_at,need,number,Ledger4,buckets,transfer,record
from four import accounting,hash_rows
from exit4 import backing
from allocate import calculate,verify
from pay import payout


def close(s):
    ledger=Ledger4(s)
    s.book['gross']={}
    s.step('pause',s.tx(s.gov,'access','setPaused(bool)',1))
    s.step('commit exit',s.tx(s.gov,'migration','beginCollectiveExit(bytes32)',number('0x'+hash_rows(s.book))))
    for k in (3,1,0,2):
        key=s.book['keys'][k]
        group=s.get('vault','group(uint256)',key)
        spot=s.get('state_view','getSlot0(bytes32)',group[0])[0]
        legs=buckets.physical(s,key)
        fees=buckets.total(buckets.owed(legs))
        pool=buckets.total([accounting._amounts(bounds,spot,size) for size,bounds,*_ in legs.values()])
        amounts=[group[c+2]+ledger.reserve[k][c]+(ledger.dust[k][c]+fees[c])//20+pool[c] for c in range(2)]
        _,tr=s.step('close bucket',s.tx(s.gov,'migration','closeBucket(uint256,uint256,uint256,uint256)',
                                         key,*amounts,s.until))
        need(s.events(tr,'vault',buckets.COLLECT)==[[key,*fees]] and
             s.get('migration','bucketSettlement(uint256)',key)==[sum(ledger.qty[k]),*amounts,0,0,0,1] and
             s.get('vault','group(uint256)',key)[-1]==5 and len(legs)==1+int(k==0) and
             all(not s.one('position_manager','getPositionLiquidity(uint256)',i) for i in legs),'Closing split')
        s.book['gross'][str(k)]=amounts
        op=dict(action='close',bucket=k,gross=[fees],time=s.stamp)
        s.book['ops'].append(op)
        ledger.apply(op)
        backing(s)
    need(not s.one('liquidity','activeSecondaryCount()') and
         all(not s.cash('vault',c) for c in s.legs),'Undistributed Vault principal')
    ledger.check('exit')
    return save(s,'closed')


def run(args,seed):
    if 'gross' not in seed['book']:
        with project_at(args,seed,'close') as s:seed=close(s)
    while seed['book'].get('allocated',0)<1000:
        start=seed['book'].get('allocated',0)
        with project_at(args,seed,'allocate'+str(start)) as s:
            verify(s,start)
            amounts,rows,_=calculate(s)
            for i in range(start,min(1000,start+192),32):
                _,tr=s.step('allocate',s.tx(s.gov,'migration','allocatePrincipal(uint256)',32))
                end=min(1000,i+32)
                need(s.events(tr,'migration','PrincipalAllocated(uint256,uint256,uint256,uint256)')==rows[i:end]
                     and s.get('migration','principalOf(uint256)',s.ids[end-1])==amounts[str(end)]+[1,0],
                     'Incorrect payment allocation')
            verify(s,end)
            s.book['allocated']=end
            if end==1000:
                s.book.update(due=amounts,paid=[])
            seed=save(s,'allocated'+str(end))
    while len(seed['book']['paid'])<1000:
        start=len(seed['book']['paid'])
        with project_at(args,seed,'push'+str(start)) as s:
            verify(s,1000)
            if start==192:
                transfer(s,193,s.other)
                transfer(s,2,s.other)
            for i in range(start,min(1000,start+192),32):
                payout(s,list(range(i+1,min(i+32,1000)+1)))
            end=len(s.book['paid'])
            need(end==min(1000,start+192),'Partial payout')
            seed=save(s,'paid'+str(end))
            if end==1000:
                need(backing(s)==[0,0] and len(set(s.book['paid']))==1000,'Final backing')
                ledger=Ledger4(s)
                ledger.check('returned')
                need(s.results['rights']['exit']==s.results['rights']['returned'],'Rewards changed')
                record(args.output/'settled.json',dict(active=1000,gross=s.book['gross'],
                    paid_sha256=hash_rows(s.book['paid_rows']),final=backing(s),
                    rights=s.results['rights']['returned'],counts={name:sum(v['action']==name for v in s.costs)
                        for name in ('push','allocate','close bucket')}))


if __name__=='__main__':
    parser=screen.parser()
    parser.add_argument('--prefix',type=Path,required=True)
    parser.add_argument('--pin',required=True)
    args=parser.parse_args()
    args.output.mkdir(exist_ok=False)
    run(args,restore(args.prefix,args.pin))
