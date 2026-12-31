"""Only a new, owned Anvil fork. Reconcile a disappearing final payout and a changed owner."""
from pathlib import Path
import sys
import runpy
tools=runpy.run_path(str(Path(__file__).resolve().parents[1]/'popl-complete/settle.py'))
(screen,restore,restore_lab,connect,anchored,clock,tool,inventory,move,
 distribute,backing,owner,Tape,need,number,record,sha,PIN) = (
    tools[k] for k in ('screen restore restore_lab connect anchored clock tool inventory move '
                       'distribute backing owner Tape need number record sha PIN').split())
from zzz_ops.management_base import ManagementBlocked

PARENT='b33294922d6db765dac6b8b2e688fd8ff7384b148471a22638d7f55df56fc1aa'
ORPHAN='876c599690cded40337ae7bd87b972dacbf7ed4a26a12d7e0a3ee0ed7f76ebb8'


def run(args):
    ctx,_,_,_=screen.state(args)
    seed=restore(args.prefix/'term1/private-paid384.gz',PIN)
    log,initial=restore_lab(args,args.previous/'block4/private-run.json',PARENT)
    old=screen.load(args.previous/'block5/private-block-026.json',ORPHAN)
    lost=old['receipt']['transactionHash']
    need(len(log['paid'])==992 and old['block']['parentHash']==log['tip'] and
         old['block']['transactions']==[lost] and old['receipt']['status']=='0x1' and
         old['receipt']['blockHash']==old['block']['hash'],'Invalid prior payment')
    class Fork(screen.lab.Lab):
        def identity(self):
            head=self.head()
            need(number(self.call('eth_chainId'))==4663 and number(head['number'])==log['block']==25
                 and head['hash']==log['tip'] and number(head['timestamp'])==log['stamp'],'Restart hash')
            self.genesis=log['tip']
    with Fork(args.anvil,initial,args.output/'node',log['stamp'],True) as node:
        s=Tape.__new__(Tape)
        config=connect(args,s,ctx,node,seed,log)
        ids=list(range(993,1001))
        need(tool['decode_selection'](old['tx']['data'])==[s.ids[n-1] for n in ids],'Old payout selection')
        original=owner(s,993)
        new=s.other if original==s.gov else s.gov
        move(s,993,new)
        need(s.head['parentHash']==log['tip'] and s.head['number']==old['block']['number'] and
             s.head['hash']!=old['block']['hash'] and node.call('eth_getTransactionReceipt',lost) is None,
             'Alternative block not installed')
        expected=[sum(s.book['due'][str(n)][leg] for n in ids) for leg in range(2)]
        need(expected==backing(s),'Missing unpaid pair')
        refused=[]
        for stale in (False,True):
            rpc=anchored(s)
            read=rpc.call
            def inject(method,params=None):
                if stale and params==[lost]:
                    if method=='eth_getTransactionReceipt':return old['receipt']
                    if method=='eth_getTransactionByHash':
                        return dict(hash=lost,chainId=hex(4663),value='0x0',input=old['tx']['data'],
                            **{k:old['receipt'][k] for k in ('from','to','blockHash','blockNumber','transactionIndex')})
                return read(method,params)
            rpc.call=inject
            try:tool['reconcile'](*config,[lost],rpc=rpc,clock=clock(s),batch_reads=True)
            except ManagementBlocked as e:
                need(e.code==('distribution_not_canonical' if stale else 'receipt_unavailable'),e.code)
                refused.append(e.code)
            else:raise ValueError('Accepted obsolete payment')
        before=inventory(s,log,config)
        need(before['totals']==dict(paid=992,unpaid=8) and before['positions'][992][2]==new and
             before['for_fresh_review']['standard']==[[str(s.ids[n-1]) for n in ids]],'Stale payout membership')
        # Retain part of the debt for a second fresh plan. Both plans must skip an already paid ID.
        distribute(s,log,config,[992]+ids[1:4])
        mid=inventory(s,log,config)
        left=ids[:1]+ids[4:]
        need(mid['totals']==dict(paid=995,unpaid=5) and
             mid['for_fresh_review']['standard']==[[str(s.ids[n-1]) for n in left]],'Wrong pending group')
        distribute(s,log,config,[994]+left)
        after=inventory(s,log,config)
        need(after['totals']==dict(paid=1000) and backing(s)==[0,0] and
             log['attempts'][-1]['outcomes'][0]==[993,'paid',new] and lost not in log['sends'] and
             sorted(log['paid'])==list(range(1,1001)) and all(a['skipped']==1 for a in log['attempts'][-2:]),
             'Double payment, wrong owner or outstanding principal')
        need(all(c['parentHash']==p['hash'] for p,c in zip(s.blocks,s.blocks[1:])),'Mixed heads')
        evidence=dict(parent_summary=PARENT,prior_receipt=ORPHAN,orphan_hash=lost,
            refusal_codes=refused,release=log['release']['release'],transfer_ordinal=993,
            same_height=26,paid=[992,995,1000],already_paid_skipped=[992,994],
            outstanding_in_raw_ETH_ZZZ=[list(map(str,row)) for row in [expected]+[a['balance'] for a in log['attempts'][-2:]]],
            transactions=[dict(hash=t['receipt']['transactionHash'],block_hash=t['receipt']['blockHash'],
                          gas=number(t['receipt']['gasUsed']),kind=t['label']) for t in s.txs])
    record(args.output/'branch.json',evidence)
    print('Alternate settlement reconciled',refused,flush=True)


if __name__=='__main__':
    parser=screen.parser()
    parser.add_argument('--prefix',type=Path,required=True)
    parser.add_argument('--previous',type=Path,required=True)
    args=parser.parse_args()
    args.output.mkdir(exist_ok=False)
    run(args)
