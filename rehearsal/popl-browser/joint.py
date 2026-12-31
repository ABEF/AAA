"""Only the private Ubuntu browser lab. Exercise the unmodified PoPL supervisors."""
from collections import Counter, deque
import json
import multiprocessing
import sys

from frontend_api.worker import WorkerPool
from run import require


def attach(stack, lab):
    from supervised import previews
    from supervised_reads import reads
    tx = stack.enter_context(previews(lab))
    lab.reader = reads(lab.portfolio, tx.url)
    lab.entry, lab.transactions = tx.entry, tx.transactions
    pools = (lab.reader, lab.transactions, lab.entry)
    require(len(set(map(id, pools))) == 3 and all(type(p) is WorkerPool for p in pools), 'three worker pools')
    require(all(len(p._clients) == 4 for p in pools), 'pool capacity')
    require(all(c._checkpoint_admission is not None for c in lab.reader._clients), 'read-only admission')
    for p in pools[1:]:
        require(all(c._checkpoint_admission is None for c in p._clients), 'preview admission')
    return pools, tx.events


def demand(events):
    # Each event describes one inbound POST at the synthetic RPC. Count attempts
    # without storing wallet identifiers, addresses, payloads or endpoint URLs.
    recent = deque()
    calls = Counter()
    count = peak_posts = peak_methods = width = 0
    for stamp, methods in sorted(events, key=lambda x:x[0]):
        require(0 < len(methods) <= 16, 'RPC batch width')
        while recent and stamp - recent[0][0] >= 1:
            count -= recent.popleft()[1]
        size = len(methods)
        recent.append((stamp, size))
        count += size
        calls.update(methods)
        width = max(width, size)
        peak_posts = max(peak_posts, len(recent))
        peak_methods = max(peak_methods, count)
    return dict(posts=len(events),methods=sum(calls.values()),calls=dict(calls),
                max_batch=width,peak_posts=peak_posts,peak_methods=peak_methods)


def outcomes():
    # Parent stdout has been redirected by the private loader. Only retain
    # allowlisted worker status counters. No unfiltered HTTP or RPC logs.
    totals = Counter()
    for line in sys.stdout.getvalue().splitlines():
        try:
            row = json.loads(line)
        except ValueError:
            continue
        if not isinstance(row, dict):
            continue
        if row.get('event') == 'api_worker_quarantined':
            totals['quarantined'] += 1
        if row.get('event') == 'api_request':
            result = row.get('outcome')
            totals[result if result in ('ok','failed','deadline','snapshot_expired',
                'result_limit','worker_cleanup_failed','invalid_activation','invalid_transaction',
                'unavailable','work_limit','rpc_limit') else 'other'] += 1
    return dict(totals)


def verify(pools, rpc, events, emit):
    methods = demand(rpc)
    clients = [c for p in pools for c in p._clients]
    counts = outcomes()
    clean = (all(c._unreaped is None and not c._lock.locked() for c in clients)
             and all(p._available.qsize() == 4 for p in pools)
             and not multiprocessing.active_children())
    spans = sorted([(start,1) for _,_,start,_ in events] + [(end,-1) for _,_,_,end in events])
    current = peak = 0
    for _, step in spans:
        current += step
        peak = max(peak,current)
    emit('supervision',outcomes=counts,peak_concurrent_methods=peak,leases=len(clients),
         clean=clean,rpc=methods)
    require(counts == {'ok':len(events)} and clean and peak>=2, 'worker reconciliation')
    require(methods['posts'] > len(events) and methods['max_batch']>1, 'RPC scope')
    require(methods['calls'].get('eth_estimateGas',0)>0 and methods['calls'].get('debug_traceCall',0)>0,
            'no execution workload')


def fault_context():
    # Compile a useful refusal without copying any exception or request text.
    return dict(workers=outcomes(),children=len(multiprocessing.active_children()))
