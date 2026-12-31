"""Two alternative local suffixes. Open only a fresh child from the checked 51-block dump."""
from contextlib import contextmanager
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'popl-dense'))
from tape import TAPE,ACCOUNTS,Archive,cli,need,number,record,screen,sha,captured_with
from receipts import Tape,selector,address,release

DUMP='0a227cf936bc4418fe646f6c5df16255e9af7c2c46da84af72ef7896d0b8f712'


@contextmanager
def parent_chain(args):
    ctx,_,_,_=screen.state(args)
    base=args.prefix/'chain1'
    tape=screen.load(base/'private-history.json',TAPE)
    parent=tape['blocks'][-1]
    initial=base/'node/private.json'
    need(sha(initial)==DUMP and tape['release']==captured_with(),'Different receipt source')
    stamp=number(parent['timestamp'])

    class Fork(screen.lab.Lab):
        def identity(self):
            need(number(self.call('eth_chainId'))==4663,'Owned test chain only')
            anchor=self.call('eth_getBlockByNumber',parent['number'],False)
            need(anchor and anchor['hash']==parent['hash'] and self.head()==anchor and
                 all(anchor[k]==parent[k] for k in ('timestamp','stateRoot','gasLimit','transactions')),
                 'Parent not restored')
            self.genesis=anchor['hash']

    with Fork(args.anvil,initial,args.output/'node',stamp,True) as node:
        s=Tape.__new__(Tape)
        s.a,s.ids,s.node,s.folder=ctx['contracts'],ctx['ids'][:10],node,args.output
        s.blocks,s.txs,s.state=[node.head()],[],{}
        s.stamp=stamp
        s.gov=address(s.one('access','governance()'))
        s.other=ctx['extra']['entrant']
        s.legs=0,number(s.a['zzz'])
        yield s,tape


def fork(args,second):
    with parent_chain(args) as (s,_):
        node=s.node
        move='transferFrom(address,address,uint256)'
        claim='claim(uint256,address)'
        sync='sync(address)'
        s.allowed={s.a['nft']:{selector(move)},s.a['rewards']:{selector(claim)},
                   s.a['royalties']:{selector(claim),selector(sync),'0x'}}
        for who in [s.gov,s.other]:
            need(node.call('eth_getCode',who,'latest')=='0x','Lab holders')
            node.call('anvil_impersonateAccount',who)
        index=6 if second else 5
        s.send('transfer',s.tx(s.gov,'nft',move,number(s.gov),number(s.other),s.ids[index-1]))
        beneficiary=s.ids[2 if second else 0]
        role,c=('royalties',number(s.a['currency_0'])) if second else ('rewards',0)
        due=s.one(role,'claimable(uint256,address)',beneficiary,c)
        need(due>0,'Expected positive claim')
        s.send('claim',s.tx(s.other,role,claim,beneficiary,c),12_000_000,120)
        need(s.one(role,'claimable(uint256,address)',beneficiary,c)==0,'Claim balance')
        amount=2781 if second else 61
        s.send('new royalties',dict(to=s.a['royalties'],data='0x',value=hex(amount),**{'from':s.gov}))
        s.send('sync',s.tx(s.gov,'royalties',sync,0))
        need(all(x['parentHash']==y['hash'] for x,y in zip(s.blocks[1:],s.blocks)) and
             number(s.head['number'])==55,'Noncontiguous suffix')
        record(args.output/'suffix.json',dict(blocks=s.blocks[1:],txs=s.txs,release=release,
                                      credit=amount,paid=due,second=second))
        print('Captured suffix',sha(args.output/'suffix.json'),flush=True)
        print('Account projection',screen.lab.capture(node,args.output,s.head),flush=True)


if __name__=='__main__':
    parser=screen.parser()
    parser.add_argument('--prefix',required=True,type=Path)
    parser.add_argument('--second',action='store_true')
    args=parser.parse_args()
    args.output.mkdir(exist_ok=False)
    fork(args,args.second)
