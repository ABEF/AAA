"""Two supervised waves for the private Ubuntu browser fixture. No HTTP listener adoption."""
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager, redirect_stdout, ExitStack
from io import StringIO
import json
import multiprocessing
import os
import threading
import time
import unittest

import entry_compare
import joint
import listeners
import load
import preview
import supervised
import supervised_reads
from frontend_api.worker import WorkerPool
from run import require
from zzz_ops.abi import calldata


UNIT = 10**18
ACTIONS = ('activate_eth', 'increase_eth', 'activate_zzz', 'increase_zzz')


@contextmanager
def latency_endpoint(rpc, events):
    """Charge each request its own wait AFTER releasing the ledger lock."""
    class SlowLedger(supervised_reads._Fixture):
        def answer(self, payload):
            data = super().answer(payload)
            batch = type(payload) is list and len(payload) == 16 and payload[0]['method'] == 'eth_getCode'
            delay = 468 if batch else 102
            before = time.monotonic_ns()
            time.sleep(delay / 1000)
            require(time.monotonic_ns() - before >= delay * 1000000, 'short delay')
            return data

    ledger = SlowLedger(rpc, events)
    with supervised_reads._wire._Server(('127.0.0.1', 0), supervised_reads._Handler) as server:
        server.lab = ledger
        thread = threading.Thread(target=server.serve_forever, args=(0.05,))
        thread.start()
        try:
            yield f'http://127.0.0.1:{server.server_port}'
        finally:
            server.shutdown()
            thread.join()
    require(not ledger.failed.is_set(), 'slow provider refusal')


class Market(supervised.CombinedRPC):
    """One consistent allowance per isolated snapshot, shared across every request."""
    def __init__(self, lab, case, allowance):
        super().__init__(lab)
        model = preview.execution(case, self.book, True, True)
        require(allowance in (0, 5, 100), 'unsupported allowance')
        self.amount = allowance * UNIT
        model.approval = allowance < 5
        self.zzz.execution.approval = allowance < 100
        self.increase = preview.PreviewRPC(self.book, model)
        self.token = self.book.pair[1]
        self.five = calldata('value(address,uint256)', self.token, 5*UNIT)
        self.allowance = calldata('allowance(address,address)', self.book.owners[self.book.j], self.entry)
        self.reset()

    def reset(self):
        self.rows = defaultdict(list)
        self.allowances = 0
        self.parallel = False

    def call(self, method, params):
        if not self.parallel:
            # Observe all four leases inside real RPC processing, not just at thread start.
            self.parallel = (all(c._lock.locked() for c in self.entry_pool._clients)
                             and any(c._lock.locked() for c in self.read_pool._clients))
        tx = params[0] if method in ('eth_call','debug_traceCall','eth_estimateGas') else {}
        target, data = tx.get('to'), tx.get('data')
        if target == self.token and data == self.allowance:
            model = self.increase if self.amount == 5*UNIT else self.zzz
            value = model.call(method, params)
            require(int(value,16)==self.amount, 'allowance')
            self.allowances += 1
            return value
        if target == self.values and data == self.five:
            return self.increase.call(method, params)
        if 'from' in tx and target in (self.token, self.entry):
            if target == self.token or int(tx['value'],16) == 0:
                # The exact approval amount is argument 2, the direct-entry amount is argument 4.
                index = 1 if target == self.token else 3
                amount = int(data[10+index*64:10+(index+1)*64],16)
                label = {100*UNIT:'activate_zzz',5*UNIT:'increase_zzz'}[amount]
                require((target == self.token) == (amount > self.amount), 'wrong allowance branch')
                model = self.increase if label == 'increase_zzz' else self.zzz
                result = model.call(method, params)
            else:
                label = {100*UNIT:'activate_eth',5*UNIT:'increase_eth'}[int(tx['value'],16)]
                result = super().call(method,params)
            self.rows[label].append((method,params,result))
            return result
        return super().call(method, params)


def payload(lab, label):
    f = lab.portfolio
    growth = label.startswith('increase')
    return dict(action='increase' if growth else 'activate',wallet=f.owners[f.j],
                token_id=str(f.j if growth else f.k),pool_id=lab.pins['review']['pool'],
                source_asset=f.pair[int(label.endswith('zzz'))],amount_in=str((5 if growth else 100)*UNIT),
                slippage_bps=100)


def inspect(lab, policy, label, rows, draft, start, end, allowance):
    body = payload(lab,label)
    approval = label.endswith('zzz') and allowance < int(body['amount_in'])
    require([method for method,_,_ in rows]==(
        ['eth_call','eth_estimateGas'] if approval else ['debug_traceCall','debug_traceCall','eth_estimateGas']),
        'operation sequence')
    if approval:
        request = rows[0][1][0]
        require(request==rows[1][1][0] and int(rows[0][2],16)==1, 'approval simulation')
    gas = draft['network_gas']
    require(gas['price_wei']==str(10**9) and gas['estimated_fee_wei']==str(500000*10**9)
            and gas['suggested_limit_cost_wei']==str(600000*10**9)
            and gas['fee_policy_review_hash']==policy['fee_policy']['review_hash']
            and gas['included_in_execution_loss'] is False, 'fee bounds')
    position = draft['liquidity_context']
    require(position['bucket_id']=='7' and position['lp_token_id']=='123' and position['in_range'] is True
            and position['lower_tick']<=position['current_tick']==0<position['upper_tick']
            and position['range_basis']=='existing_position', 'physical range')
    require(draft['contribution_policy']['fingerprint']==lab.pins['review']['fingerprint']
            and draft['state_overrides'] is False and draft['wallet_revalidation_required'] is True
            and draft['pool_id']==body['pool_id'], 'review policy')
    proof = entry_compare.verify(draft,lab.portfolio,policy,body,approval,start,end,rows)
    # Only the per-action simulation and estimate transcript is separated.
    # All static reads came through the one shared provider and are counted together.
    return dict(draft=proof['response'], execution=proof['other_calls'])


def wave(lab, rpc, policy, kind, events):
    f = lab.portfolio
    rpc.reset()
    offset = len(events)
    tokens = {'primary':f.j,'secondary':f.i}
    gate = threading.Barrier(len(ACTIONS)+len(tokens),timeout=5)

    def invoke(label):
        gate.wait()
        begin, start = time.monotonic(), int(time.time())
        if label in ACTIONS:
            result = rpc.entry_pool.prepare(payload(lab,label))
        elif kind=='summary':
            result = rpc.read_pool.wallet_summary_all(f.owners[tokens[label]],99)
        else:
            result = rpc.read_pool.card_at(str(tokens[label]),99,f.inner.hash)
        end, finish = int(time.time()), time.monotonic()
        require(finish-begin<25, 'worker elapsed')
        return label, (begin,finish,start,end,result)

    labels = (*ACTIONS,*tokens)
    with ThreadPoolExecutor(max_workers=len(labels)) as executor:
        results = dict(executor.map(invoke,labels,timeout=40))
    overlap = min(row[1] for row in results.values()) - max(row[0] for row in results.values())
    require(overlap>0 and rpc.parallel, 'mixed lease overlap')
    require(set(rpc.rows)==set(ACTIONS) and rpc.allowances==2, 'missing simulations or allowance reads')
    for label, token in tokens.items():
        load.verify(f,token,kind,results[label][-1])
    verified = {k:inspect(lab,policy,k,rpc.rows[k],results[k][-1],*results[k][2:4],rpc.amount) for k in ACTIONS}
    demand = joint.demand(events[offset:])
    traces = 4 + 2 * int(rpc.amount >= 5*UNIT) + 2 * int(rpc.amount >= 100*UNIT)
    require(demand['max_batch']==16 and demand['calls']['debug_traceCall']==traces
            and demand['calls']['eth_estimateGas']==4 and demand['calls']['eth_gasPrice']==4
            and demand['calls']['eth_getBalance']==4, 'simulation count')
    for pool in (rpc.entry_pool,rpc.read_pool):
        require(pool._available.qsize()==4 and all(c._unreaped is None and not c._lock.locked()
                for c in pool._clients), 'worker cleanup')
    require(not multiprocessing.active_children(), 'pending child')
    full_code = sum(len(names)==16 and names[0]=='eth_getCode' for _,names in events[offset:])
    return dict(read=kind, owners=2, verified=verified, simultaneous_entry_leases=4,
                full_code_batches=full_code,
                overlap_ms=round(overlap*1000), rpc=demand,
                elapsed_ms={k:int((v[1]-v[0])*1000) for k,v in results.items()})


def run(root, progress=None, *, delayed=False, tls=False, timed=False):
    """Caller owns the private Ubuntu network, API cgroup, watchdog and sanitized output."""
    require(os.geteuid()!=0 and set(os.listdir('/sys/class/net'))=={'lo'},'private lab only')
    mark = progress if progress is not None else lambda stage: None
    started = time.monotonic()
    mark('fixture')
    with ExitStack() as stack:
        case = unittest.TestCase()
        stack.callback(case.doCleanups)
        lab = stack.enter_context(preview.lab(root))
        f = lab.portfolio
        require(f.owners[f.j]==f.owners[f.k]!=f.owners[f.i], 'owner layout')
        changes = f.index.db.total_changes
        allowance = (100 if delayed == 'direct' else 0) if delayed else 5
        rpc = Market(lab,case,allowance)
        events = []
        endpoint = latency_endpoint if delayed else supervised_reads.endpoint
        if tls:
            from entry_tls import endpoint
            require(delayed in ('direct', 'approval'), 'expected separate TLS snapshots')
        require(not timed or tls, 'wire timing requires TLS')
        url = stack.enter_context(endpoint(rpc,events,timed=timed) if tls else endpoint(rpc,events))
        scalar = dict(f.scalar,rpc_urls=[url])
        require(listeners.pair(dict(f.config,rpc_urls=[url]),scalar)==lab.pins['review']['preparation'],
                'configuration pair')
        policy = dict(lab.entry.cfg,entry_rpc_batch=1)
        if tls:
            policy['entry_http_reuse'] = 1
            policy['entry_binding_batch'] = 1
        rpc.entry_pool = WorkerPool(scalar,activation_config=policy)
        rpc.read_pool = supervised_reads.reads(f,url)
        for pool in (rpc.entry_pool,rpc.read_pool):
            require(type(pool) is WorkerPool and pool.chain==31337 and len(pool._clients)==4
                    and all((c._checkpoint_admission is not None)==(pool is rpc.read_pool)
                            for c in pool._clients), 'pool admission')
        waves = []
        with redirect_stdout(StringIO()):
            kinds = ('summary','card') if not delayed else (('card',) if allowance else ('summary',))
            for kind in kinds:
                mark(kind)
                waves.append(wave(lab,rpc,policy,kind,events))
            counts = joint.outcomes()
        require(counts=={'ok':6*len(kinds)} and f.index.db.total_changes==changes, 'worker or history state')
        if len(waves) == 2:
            require(waves[0]['verified']==waves[1]['verified'], 'different normalized preview on same snapshot')
        require(0<=time.time()-f.now<120, 'stale fixture')
    elapsed = time.monotonic()-started
    result = dict(waves=waves, workers=counts, demand=joint.demand(events), allowance_zzz=allowance,
                  history_seconds=86400, elapsed_ms=int(elapsed*1000), clean=True)
    if tls:
        result['tls'] = rpc.tls_report
    require(elapsed<100 and len(json.dumps(result,allow_nan=False).encode())<=24576, 'lab bounds')
    return result

