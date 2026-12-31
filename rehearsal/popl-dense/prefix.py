"""Derive the missing prior-day archive cut by replaying only pinned prefix inputs."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from tape import cli,screen,need,number,sha,TAPE,captured_with
from receipts import INITIAL


def reconstruct(args):
    ctx,info,g,_=screen.state(args)
    start=args.population/'private-start.json'
    tape=screen.load(args.prefix/'private-history.json',TAPE)
    need(sha(start)==INITIAL and tape['release']==captured_with(),'Source mismatch')
    book={row['receipt']['transactionHash']:row for row in tape['txs']}
    actors={row['tx']['from'] for row in book.values()}
    need(len(actors)==2,'Lab identities')
    with screen.lab.Lab(args.anvil,start,args.output/'node',number(g['timestamp']),True) as node:
        need(node.genesis==info['genesis'] and screen.lab.identities(node,ctx,info['runtime_keccak'])==info['external'],
             'Unexpected laboratory')
        for who in actors:
            need(node.call('eth_getCode',who,'latest')=='0x','Expected synthetic holder')
            node.call('anvil_impersonateAccount',who)
        for i,b in enumerate(tape['blocks'][1:26],1):
            when=number(b['timestamp'])
            if b['transactions']:
                txid,=b['transactions']
                row=book[txid]
                need(row['tx']['to'] and row['padded']<=number(row['tx']['gas']) and node.reconstruct,'Wrong envelope')
                receipt=screen.lab.submit(node,row['tx'],when)
                old=row['receipt']
                need(all(receipt[k]==old[k] for k in ('transactionHash','status','gasUsed','logsBloom')) and
                     [[l[k] for k in ('address','topics','data')] for l in receipt['logs']]==
                     [[l[k] for k in ('address','topics','data')] for l in old['logs']],'Receipt drift '+str(i))
            else:
                node.call('evm_setNextBlockTimestamp',when)
                node.call('evm_mine')
            h=node.head()
            need(all(h[k]==b[k] for k in ('stateRoot','receiptsRoot','transactionsRoot','timestamp','number','gasUsed')),
                 'Earlier block diverged '+str(i))
        screen.lab.capture(node,args.output,node.head())
        print('Prefix restored',sha(args.output/'private-accounts.json'),flush=True)


if __name__=='__main__':reconstruct(cli())
