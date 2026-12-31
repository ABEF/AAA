"""Unsigned keeper admission at two adjacent heads on one disposable populated graph."""
import copy
import hashlib
import json
from pathlib import Path
import sys
import time
from types import SimpleNamespace
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE), str(ROOT / 'rehearsal/v12-ops-review')]
import market_cost as trial
from market_cost import Paid, GAS_PRICE, STAMP, DAY, TURNS, PIN, CONF, KEEPER, screen, need, number, record
from graph import configuration, monitor, rebalance_confirmation


class FrozenReads:
    """No writer methods. Forward pinned reads to the actual local node."""
    def __init__(self, node):
        self.node = node
        self.header = node.head()
        self.count = 0
        self.estimates = []

    def call(self, method, params):
        self.count += 1
        need(self.count <= 512 and self.node.child.poll() is None, 'Read limits')
        if method == 'eth_chainId':
            return number(self.node.call(method))
        if method == 'eth_gasPrice':
            return hex(GAS_PRICE)
        if method == 'eth_getBlockByNumber':
            need(params in (['latest',False], [self.header['number'],False]), 'Unexpected header')
        else:
            pinned = dict(blockHash=self.header['hash'],requireCanonical=True)
            need(method in ('eth_getCode','eth_call','eth_estimateGas') and len(params)==2, 'Read methods')
            if method == 'eth_estimateGas':
                need(params[1] == self.header['number'], 'Estimate height')
                self.estimates.append(dict(params[0]))
            else:
                need(params[1] in ('latest',pinned), 'Read anchor')
            if isinstance(params[0],dict) and 'from' in params[0]:
                need(params[0]['from']==KEEPER and number(params[0]['gas'])==24_000_000 and
                     (method=='eth_estimateGas' or params[1]==pinned), 'Call envelope')
        return self.node.call(method,*params)

    def eth_call(self, target, data):
        return self.call('eth_call',[dict(to=target,data=data),'latest'])


class Complete(Exception):
    pass


class Maturity(Paid):
    def examine(self, worker, stamp):
        reads = FrozenReads(self.node)
        need(number(reads.header['timestamp'])==stamp,'Review timestamp')
        worker.rpc = reads
        previous = copy.deepcopy(worker.state)
        clock = SimpleNamespace(time=lambda:stamp,monotonic=time.monotonic)
        with patch.object(monitor,'time',clock), patch.object(rebalance_confirmation,'time',clock), \
             patch.object(monitor,'log') as logs, patch.object(monitor,'run_cast',side_effect=AssertionError):
            need(not worker.submit('rebalance_confirmation','observe(uint256)',(self.bucket,),
                                   'rebalance_observation:'+str(self.bucket)), 'No live writer')
        need(previous == worker.state and self.node.head()==reads.header and not worker.path.exists(),
             'Review changed state')
        return reads,[c.args[0] for c in logs.call_args_list]

    def advance_to(self, stamp):
        start = STAMP + 11*DAY
        if stamp != start + 600:
            return super().advance_to(stamp)
        super().advance_to(stamp-1)
        original = self.get(CONF,'observations(uint256)',self.bucket)
        need(original[1:]==[start,start+480,1] and not self.one(CONF,'ready(uint256)',self.bucket),
             'Pre-maturity state')
        cfg = configuration(self.ctx,self.info,KEEPER,self.folder)
        cfg.update(keeper_release=12,rpc_urls=['http://127.0.0.1:1'],max_gas_limit=24_000_000,
                   submission_fee_profile=2,receipt_fee_policy='included',max_gas_price_wei=GAS_PRICE,
                   max_transaction_cost_wei=24_000_000*GAS_PRICE,max_daily_cost_wei=24_000_000*GAS_PRICE)
        # A transient, uninitialized reviewer. No nonce import, writer initialization or journal.
        worker = monitor.Keeper(cfg,rpc=FrozenReads(self.node),initialize_v12=True)
        before, logs = self.examine(worker,stamp-1)
        need(not before.estimates and 'observation_waiting_for_gas_boundary' in logs and
             'dry_run' not in logs and self.get(CONF,'observations(uint256)',self.bucket)==original,
             'Unsafe early review')
        super().advance_to(stamp)
        mature, logs = self.examine(worker,stamp)
        review = worker.gas_review_health['last_review']
        need(len(mature.estimates)==1 and 'dry_run' in logs and review['state']=='within_configured_caps'
             and review['head_number']==number(mature.header['number']) and
             review['padded_gas_required']==(review['estimated_gas']*125+99)//100<=24_000_000,
             'Mature estimate')
        tx = self.tx(KEEPER,CONF,'observe(uint256)',self.bucket)
        quoted = mature.estimates[0]
        need(all(quoted[k]==tx[k] for k in ('from','to','data','gas')) and not number(quoted['value']),
             'Observation mismatch')
        # Execute the single reviewed type-2 call through the existing PID-fenced fixture only.
        priced = dict(quoted,gas=hex(review['padded_gas_required']))
        need(number(self.call('eth_call',priced))==1,'Mature simulation')
        receipt = screen.lab.submit(self.node,priced,stamp+1)
        head = self.node.head()
        now = self.get(CONF,'observations(uint256)',self.bucket)
        need(receipt['status']=='0x1' and head['hash']==receipt['blockHash']
             and head['transactions']==[receipt['transactionHash']] and receipt['from']==KEEPER
             and receipt['to']==tx['to'] and number(head['timestamp'])==stamp+1
             and 21000<=number(receipt['gasUsed'])<=review['padded_gas_required']
             and now==[original[0],start,stamp+1,1] and self.one(CONF,'ready(uint256)',self.bucket)==1,
             'Receipt and sample')
        digest = hashlib.sha256(screen.canonical(worker.source_files_sha256)).hexdigest()
        result = dict(keeper_sha256=digest,active=self.active,prior_last_seen=480,early_estimates=0,
                      early_reads=before.count,mature_reads=mature.count,estimate_at=600,
                      estimated_gas=review['estimated_gas'],padded_gas=review['padded_gas_required'],
                      receipt_gas=number(receipt['gasUsed']),receipt_status=1,last_seen=601,
                      unsigned_keeper=True,local_fixture_inclusions_after_review=1)
        record(self.folder/'result.json',result)
        print(json.dumps(result,sort_keys=True))
        raise Complete()


if __name__ == '__main__':
    cli = screen.parser()
    cli.add_argument('--checkpoint',type=Path,required=True)
    args = cli.parse_args()
    prior = screen.load(TURNS,PIN)
    prefix = screen.load(args.checkpoint,trial.REOPENED)
    ctx, info, genesis, original = screen.state(args)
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
        s = Maturity.__new__(Maturity)
        s.ctx,s.info = ctx,info
        s.begin(node,ctx,args.output,prefix)
        try:
            s.turn(prior['cycles'][0],*trial.SCHEDULE[0])
        except Complete:
            pass
        else:
            raise ValueError('Missed maturity')
