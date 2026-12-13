"""Receipt-only rehearsal. Never imports a journal, reads a signer, or sends a transaction.

Use authenticated guarded compound calldata and fee logs, synthetic inclusion metadata and
in-memory checkpoint bytes. Keep the existing service and journal admission rules intact.
"""
import copy
import datetime as dt
import gzip
import hashlib
import json
from pathlib import Path
import sys
import time
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
import graph
from graph import monitor, screen, check
from keeper import alerts, recovery_bundle as recovery
from keeper.operation_review import ReadOnlyKeeper
from zzz_ops.abi import calldata
from zzz_ops.rpc import RpcError


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def marker(word):
    return '0x'+sha(('synthetic '+word).encode())


def encoded(value):
    return json.dumps(value, sort_keys=True, separators=(',',':'), allow_nan=False).encode()


def setup(args):
    ctx = screen.load(args.cache/'population-002/CONTINUATION_CONTEXT.json',screen.seed.CONTEXT)
    info = graph.receipt('POPULATION.json', graph.POP)
    calls = graph.receipt('GAS.json', graph.GAS)
    row, = [c for c in calls['cases'] if c['name']=='compound']
    with gzip.open(args.capture/'private-compound.gz','rb') as f:
        payload = f.read(32<<20)
        check(not f.read(1) and sha(payload)==row['capture_sha256'],'Unexpected capture')
    source = json.loads(payload)
    tx = source['tx']
    cfg = graph.configuration(ctx,info,tx['from'],args.output)
    bucket = int(tx['data'][10:74],16)
    stamp = info['timestamp']
    check(tx['to']==cfg['contracts']['compounder'] and tx['data']==calldata(
        'compound(uint256,uint128,uint256)',bucket,1,stamp+300),'Compound input')
    check(row['padded']==(row['estimate']*125+99)//100 <= 24_000_000 and
          row['trace_gas']==int(source['calls']['gasUsed'],16)<=row['padded'],'Captured costs')
    records = []
    for frame in screen.walk(source['calls']):
        for item in frame.get('logs',[]):
            if item['address']==cfg['contracts']['vault'] and item['topics'][0]==monitor.FEES_COLLECTED_TOPIC:
                check(int(item['topics'][1],16)==bucket,'Foreign fee log')
                records.append({k:item[k] for k in ('address','topics','data')})
    check(len(records)==2,'Require both fee logs')
    return cfg, bucket, stamp, row, tx['data'], records


class ReceiptSource:
    """Only original receipt, original transaction and header reads exist."""
    def __init__(self, pending, stamp, cost, logs, scenario):
        self.stamp, self.scenario, self.reads = stamp, scenario, []
        self.hash = pending['hash']
        included = dict(blockNumber='0x64', blockHash=marker('block'), transactionIndex='0x0')
        call = {'from':pending['sender'],'to':pending['to'], **included}
        tx = dict(**call, type='0x2', hash=self.hash, chainId=hex(4663), nonce='0x3',
                  input=pending['data'], value='0x0', gas=hex(cost['padded']),
                  maxFeePerGas='0x9', maxPriorityFeePerGas='0x0')
        events = [dict(**event, **included, transactionHash=self.hash, logIndex=hex(i))
                  for i,event in enumerate(logs)]
        receipt = dict(**call, transactionHash=self.hash, gasUsed=hex(cost['trace_gas']),
                       effectiveGasPrice='0x7', status='0x1', logs=events)
        if scenario=='calldata': tx['input']='0x00000000'
        if scenario=='chain': tx['chainId']='0x1'
        if scenario=='separate_fee': receipt['l1Fee']='0x1'
        if scenario=='wrong_price': receipt['effectiveGasPrice']='0x8'
        if scenario=='paid_revert': receipt.update(status='0x0', logs=[])
        if scenario=='removed_log': events[-1]['removed']=True
        if scenario=='duplicate_index': events[-1]['logIndex']=events[0]['logIndex']
        self.receipt, self.tx = receipt,tx

    def call(self, method, params):
        self.reads.append((method,params[0]))
        if method=='eth_getBlockByNumber':
            tag,full = params
            check(full is False and tag in ('latest','0x64','0x5a'),'Unexpected header request')
            if tag=='latest':
                return dict(number='0x6e' if self.scenario=='shallow' else '0x6f',
                            timestamp=hex(self.stamp+11), hash=marker('head'))
            if tag=='0x5a':
                return dict(number=tag, timestamp=hex(self.stamp-10),
                            hash=marker('other') if self.scenario=='prior_reorg' else marker('prior'))
            changed = self.scenario=='late_reorg' and self.reads.count((method,tag))>1
            return dict(number=tag, timestamp=hex(self.stamp), baseFeePerGas='0x7',
                        hash=marker('reorg') if changed else marker('block'))
        check(params==[self.hash] and self.hash is not None, 'Foreign transaction')
        if method=='eth_getTransactionByHash': return self.tx
        check(method=='eth_getTransactionReceipt','Unavailable operation')
        if self.scenario=='missing': return None
        if self.scenario=='offline': raise RpcError('Synthetic provider outage')
        return self.receipt


class MemoryCheck:
    """Borrow only ledger validation and receipt checks. No send method, daemon or file writer."""
    _fee_review = staticmethod(monitor.Keeper._fee_review)
    _validate_state = monitor.Keeper._validate_state
    _head = monitor.Keeper._head
    _validate_checkpoint = monitor.Keeper._validate_checkpoint
    _validate_pending_transaction = monitor.Keeper._validate_pending_transaction
    _receipt_harvest_bucket = monitor.Keeper._receipt_harvest_bucket
    _interrupted_confirmation_bucket = monitor.Keeper._interrupted_confirmation_bucket
    poll_pending = monitor.Keeper.poll_pending

    def __init__(self, cfg, raw, stamp, cost, logs, scenario):
        self.live = False
        self.chain, self.sender, self.contracts = 4663,cfg['sender'],cfg['contracts']
        self.accounting_version = cfg['accounting_version']
        self.confirmed_reverts, self.max_buckets, self.retry_cooldown = 0,4,3600
        self.confirmations = cfg['confirmations']
        self.rebalance_confirmation = SimpleNamespace(version=3)
        check(len(raw)<=recovery.DEFAULT_BYTES,'State size')
        self.state = recovery._state(raw,cfg)
        self._validate_state()
        self.rpc = ReceiptSource(dict(self.state['pending'],sender=self.sender),stamp,cost,logs,scenario)
        self.durable = raw
        self.saved = 0

    def save(self):
        if self.rpc.scenario=='disk_full': raise OSError('Synthetic interrupted write')
        self.durable = encoded(self.state)
        self.saved += 1


def exercise(args):
    cfg,bucket,stamp,cost,data,logs = setup(args)
    reader = ReadOnlyKeeper(cfg,rpc=object())
    key = f'compound:{bucket}'
    day = dt.datetime.fromtimestamp(stamp,dt.timezone.utc).date().isoformat()
    pending = dict(key=key,nonce=3,to=cfg['contracts']['compounder'],data=data,
                   value=0,day=day,hash=marker('receipt'),fee_review=dict(schema=2,
                   gas_limit=cost['padded'],max_fee_per_gas=9,l1_fee_allowance_wei=0,
                   maximum_cost_wei=cost['padded']*9,receipt_fee_policy='included',
                   execution_fee_model='eip1559_zero_tip'))
    state = dict(reader.state, pending=pending, next_nonce=3, spent={day:17},
                 receipt_anchor=dict(number=90,nonce=2,timestamp=stamp-10,hash=marker('prior')))
    signed = encoded(state)
    unknown = dict(state,pending=dict(pending,hash=None))
    clock = SimpleNamespace(time=lambda:stamp+11, monotonic=time.monotonic)
    expected = {'calldata':'Pending transaction identity mismatch', 'chain':'Pending transaction identity mismatch',
                'wrong_price':'Zero-tip receipt price', 'separate_fee':'Separate L1 fee',
                'prior_reorg':'Confirmed receipt checkpoint changed', 'late_reorg':'Receipt block changed',
                'offline':'Synthetic provider outage','disk_full':'Synthetic interrupted write'}
    waiting = ['hashless','missing','shallow']
    confirmed = ['paid_revert','duplicate_index','removed_log','confirmed']
    results = {}
    with patch.object(monitor,'time',clock), patch.object(monitor,'log',lambda *a,**k:None):
        for scenario in [*waiting,*expected,*confirmed]:
            raw = encoded(unknown) if scenario=='hashless' else signed
            work = MemoryCheck(cfg,raw,stamp,cost,logs,scenario)
            try:
                pending_now = work.poll_pending()
            except (RpcError,OSError) as exc:
                check(scenario in expected and expected[scenario] in str(exc),'Unexpected failure '+scenario)
            else:
                check(scenario not in expected and pending_now == (scenario in waiting),
                      'Unexpected pending status '+scenario)
            if scenario not in confirmed:
                check(work.durable==raw==encoded(work.state) and work.saved==0,'Changed pending state')
                if scenario=='hashless':
                    check(all(m=='eth_getBlockByNumber' for m,_ in work.rpc.reads),'Hashless receipt query')
                results[scenario] = 'exact pending bytes retained'
                continue
            after = recovery._state(work.durable,cfg)
            check(work.saved==1 and after['pending'] is None and after['next_nonce']==4 and
                  after['spent']=={day:17+7*cost['trace_gas']} and
                  after['receipt_anchor']==dict(number=100,nonce=3,timestamp=stamp,hash=marker('block')),
                  'Unreconciled spend or nonce')
            check(not work.poll_pending() and work.saved==1 and encoded(work.state)==work.durable,
                  'Duplicate settlement')
            if scenario=='paid_revert':
                check(after['retry_after']=={key:stamp+3600} and not after['last'],'Revert clock')
                results[scenario]='once, cooldown only'
            else:
                want = {key:stamp}
                if scenario=='confirmed': want[f'harvest:{bucket}']=stamp
                check(after['last']==want,'Unverified harvest clock')
                results[scenario]='once, harvest coalesced' if scenario=='confirmed' else 'once, compound only'
    # Observer identity must retain pending age when the original hash becomes known.
    identity = {k:cfg[k] for k in ('sender','chain_id','contracts')}
    watch = dict(status='awaiting_receipt',pending=True,pending_action=key)
    observed,age,normal = alerts._pending(unknown,watch,identity,None,stamp)
    check(age==0 and not normal,'Ambiguous transaction misreported')
    resumed,age,normal = alerts._pending(state,watch,identity,observed,stamp+240)
    check(normal and age==240 and observed==resumed,'Observer reset the age')
    # In-memory negative controls, never prepare or install a V12 recovery package.
    for bad in [signed[:-1],signed.replace(b'"next_nonce":3',b'"next_nonce":4'),
                signed.replace(b'"max_fee_per_gas":9',b'"max_fee_per_gas":8'),
                signed[:-1]+b',"pending":null}',signed[:-1]+b',"password":null}']:
        check(bad!=signed,'Ineffective corruption control')
        try: recovery._state(bad,cfg)
        except ValueError: pass
        else: raise ValueError('Accepted malformed evidence')
    return dict(compound_capture_sha256=cost['capture_sha256'], vault_fee_logs=len(logs),
                identity='fixed-artwork V12 guarded lab, calldata and logs only',
                source_profile_accepted=False, signer_material=False, writer_enabled=False,
                operating_journal_used=False, public_transactions=0, production_approved=False,
                receipt_model='synthetic headers, hash, 12 confirmations, type 2 zero tip, 7 wei base, trace gas quantity',
                pending_age_preserved_seconds=age, refused_state_corruptions=5, outcomes=results)


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('cache','capture','output'):
        parser.add_argument('--'+name, required=True, type=Path)
    opt = parser.parse_args()
    opt.output.mkdir(exist_ok=False)
    result = exercise(opt)
    with (opt.output/'recovery.json').open('xb') as f:
        f.write((json.dumps(result,sort_keys=True,indent=2)+'\n').encode())
    print('Synthetic recovery cases verified',len(result['outcomes']))
