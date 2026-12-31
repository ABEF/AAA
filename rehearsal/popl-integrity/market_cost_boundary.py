"""One fresh local receipt control across the observation maturity boundary."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import market_cost as trial
from market_cost import Paid, GAS_PRICE, STAMP, DAY, TURNS, PIN, CONF, KEEPER, screen, need, number, record


class Done(Exception):
    pass


class Boundary(Paid):
    def advance_to(self, stamp):
        start = STAMP + 11*DAY
        if stamp != start + 600:
            return super().advance_to(stamp)
        super().advance_to(stamp - 1)
        original = self.get(CONF,'observations(uint256)',self.bucket)
        need(original[1:]==[start,start+480,1] and not self.one(CONF,'ready(uint256)',self.bucket),
             'Pre-maturity state')
        tx = self.tx(KEEPER,CONF,'observe(uint256)',self.bucket)
        need(tx['to']==self.a[CONF] and tx['data'][:10]==self.allowed['observe'][2] and
             tx['from']==KEEPER and self.node.child.poll() is None, 'Keeper control')
        tx['gasPrice'] = hex(GAS_PRICE)
        estimate = number(self.call('eth_estimateGas',tx))
        limit = (estimate*125+99)//100
        need(21_000<=limit<=24_000_000,'Gas envelope')
        tx['gas'] = hex(limit)
        need(number(self.call('eth_call',tx))==0,'Unexpected immediate maturity')
        initial = self.cash(KEEPER,0)
        receipt = screen.lab.submit(self.node,tx,stamp)
        head = self.node.head()
        self.stamp = stamp
        need(head['hash']==receipt['blockHash'] and head['transactions']==[receipt['transactionHash']]
             and number(head['timestamp'])==stamp and receipt['from']==KEEPER and receipt['to']==tx['to']
             and receipt['status']=='0x0' and not receipt['logs'] and
             number(receipt['effectiveGasPrice'])==GAS_PRICE and number(receipt['gasUsed'])==limit and
             self.cash(KEEPER,0)==initial-limit*GAS_PRICE, 'Refusal or fee')
        need(self.get(CONF,'observations(uint256)',self.bucket)==original and
             self.one(CONF,'ready(uint256)',self.bucket)==1,'Readiness without progress')
        # Intentional negative control resolved first. Independently estimate
        # and simulate the ordinary call at the new confirmed head.
        self.step('observe',self.tx(KEEPER,CONF,'observe(uint256)',self.bucket))
        now = self.get(CONF,'observations(uint256)',self.bucket)
        need(now==[original[0],start,stamp+1,1] and self.one(CONF,'ready(uint256)',self.bucket)==1,
             'Current timing branch')
        result = dict(earlier_estimate=estimate,earlier_padded=limit,status_at_600=0,gas_used=limit,
                      last_seen_offset=480,ready_at_600=True,fresh_at_601=self.receipts[-1])
        record(self.folder/'boundary.json',result)
        print(result)
        raise Done()


if __name__ == '__main__':
    cli = screen.parser()
    cli.add_argument('--checkpoint',type=Path,required=True)
    args = cli.parse_args()
    prior = screen.load(TURNS,PIN)
    prefix = screen.load(args.checkpoint,trial.REOPENED)
    ctx, _, genesis, original = screen.state(args)
    accounts = trial.merge(original,prefix['overlay'])
    for who in (trial.CONTROL,KEEPER):
        need(who not in accounts,'Fixture collision')
        accounts[who]=dict(balance=hex(10**18),nonce=0,storage={},code='0x')
    args.output.mkdir(exist_ok=False)
    initial = args.output/'private-genesis.json'
    genesis.update(timestamp=hex(prefix['stamp']),baseFeePerGas='0x7',
                   alloc={k:dict(v,nonce=hex(v['nonce'])) for k,v in accounts.items()})
    record(initial,genesis)
    with screen.lab.Lab(args.anvil,initial,args.output/'node',prefix['stamp']) as node:
        s = Boundary.__new__(Boundary)
        s.begin(node,ctx,args.output,prefix)
        try:
            s.turn(prior['cycles'][0],*trial.SCHEDULE[0])
        except Done:
            pass
        else:
            raise ValueError('Missed boundary')
