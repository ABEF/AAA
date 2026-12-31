"""Additional local receipt checks on a new fork of the already-exited lab accounts."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from tape import screen,ACCOUNTS,TAPE,need,cli,number,record,claim_config
from receipts import Tape,address
from review import assess
from zzz_ops.rpc import Rpc


def run(args):
    ctx,_,g,_=screen.state(args)
    tape=screen.load(args.prefix/'private-history.json',TAPE)
    accounts=screen.load(args.prefix/'private-accounts.json',ACCOUNTS)
    stamp=number(tape['blocks'][-1]['timestamp'])
    for row in accounts.values():row['nonce']=screen.nonce_value(row['nonce'])
    g.update(alloc={k:{**row,'nonce':hex(row['nonce'])} for k,row in accounts.items()},
             timestamp=hex(stamp),baseFeePerGas='0x7')
    path=args.output/'private-genesis.json'
    record(path,g)
    with screen.lab.Lab(args.anvil,path,args.output/'node',stamp) as node:
        s=Tape.__new__(Tape)
        s.a,s.ids,s.node,s.folder=ctx['contracts'],ctx['ids'][:10],node,args.output
        s.blocks,s.txs,s.state,s.accounts=[node.head()],[],{},accounts
        s.stamp=stamp
        s.gov=address(s.one('access','governance()'))
        s.other=ctx['extra']['entrant']
        s.legs=0,number(s.a['zzz'])
        need(node.call('eth_getCode',s.gov,'latest')=='0x','Lab governance')
        node.call('anvil_impersonateAccount',s.gov)
        s.advance_to(stamp+1)
        # A nonpayable simulated owner. No code change or arbitrary receiver deployment.
        target=s.a['access']
        need(node.call('eth_getCode',target,'latest')!='0x','Missing simulated recipient')
        s.allowed={s.a['nft']:{'0x23b872dd'}}
        s.send('move to rejecting recipient',s.tx(s.gov,'nft','transferFrom(address,address,uint256)',
                                                  number(s.gov),number(target),s.ids[5]))
        def group(ns,gas):
            tx=s.tx(s.gov,'migration','distributePrincipal(uint256[])',32,len(ns),*[s.ids[n-1] for n in ns])
            s.send('distribution',tx,gas,125,True)
            return s.txs[-1]['receipt']['transactionHash']
        from review import tool
        s.allowed={s.a['migration']:{tool['SELECTOR']}}
        a=group([9,10],100000)
        b=group([6,3,2,4],24000000)
        node.reconstruct=False
        cfg,_=claim_config(s)
        cfg.update(deployment_block_hash=s.blocks[1]['hash'],assets=cfg['assets'][:3])
        rpc=Rpc(['http://127.0.0.1:'+str(node.port)],4663)
        report=assess(s,rpc,cfg,[b,a])
        need(report['totals']==dict(zero=3,paid=4,unpaid=3) and
             report['receipts'][0]['outcomes']==[[6,'deferred',None],[3,'paid',s.other],
                                                  [2,'no_event',None],[4,'no_event',None]] and
             report['receipts'][1]['outcomes']==[[9,'no_event',None],[10,'no_event',None]]
             and report['for_fresh_review']==dict(standard=[[str(i) for i in s.ids[8:]]],
                 previously_deferred=[[str(s.ids[5])]]),'Lost or confused payout')
        print('Real receipt readback: deferral, paid, zero and both gas stops verified')


if __name__=='__main__':run(cli())
