"""Compare six unsigned entry previews with the pinned pre-grouping browser worker.

Use python -I -B entry_compare.py BASELINE_BROWSER_ZIP NEW_RESULT_JSONL.
For the grouped-only delay control, supply the six-case reference JSONL
or the preserved ENTRY.json instead of the archive and append --latency-ms 25.
For a same-fixture comparison against the earlier grouped TLS worker, supply
its pinned browser ZIP and --compare-reuse. This uses the persistent HTTP
loopback exception. Projected transport time uses preserved Pinax samples.
No operational inputs. Each pair gets the same synthetic loopback provider and
fresh private test ledger. Per-run policy digests and live clocks are checked
before removing only those differences from the complete response comparison.
"""
from collections import Counter
from copy import copy
from hashlib import sha256
from io import BytesIO
from urllib.parse import urlsplit
import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest
import zipfile


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BASE = '82206b621e3f606d6e596bcbf75da94a82fdbcf985866b1a72d18d18cd6f1e16'
PREVIOUS_GROUPS = 'ef23e38e835b2127fb0b7c5677b3813e86fe05288ab98330a80a38f1494ab323'
PREVIOUS_REUSE = '746778009c082532e1825a4b0d905c27c96e450f85c859b08591a3342413dbb0'
SIX = '6390787efb702753077e85cb09dfa41e4c2bc35b1cc71ed587ea5e56922704dc'
UNIT = 10**18

# Separate imports for each supervisor and its stock spawn child. Never pass
# credentials or an operational configuration on the command line.
RUN = """
import sys
sys.path.insert(0,sys.argv[1])
import json, time, io, contextlib
from frontend_api.worker import WorkerPool
args=json.load(sys.stdin)
logs=io.StringIO()
with contextlib.redirect_stdout(logs):
    pool=WorkerPool(args['scalar'], activation_config=args['policy'])
    start=int(time.time())
    result=pool.prepare(args['body'])
    end=int(time.time())
if (pool._available.qsize()!=4 or
        any(x._unreaped is not None or x._lock.locked() for x in pool._clients)):
    raise RuntimeError('Preview worker cleanup')
print(json.dumps([start,end,result,json.loads(logs.getvalue())],allow_nan=False))
"""


def need(ok, label):
    if not ok:
        raise ValueError(label)


def encode(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()


def digest(value):
    return sha256(encode(value)).hexdigest()


class Meter:
    """Retain the private sample only in memory. Publish counts and digests."""
    def __init__(self, source):
        self.source = source
        self.rows = []

    def call(self, method, params):
        need(len(self.rows)<4096, 'Synthetic transcript bound')
        result = self.source.call(method,params)
        self.rows.append((method,params,result))
        return result


class DelayedPosts(list):
    """The loopback fixture appends exactly once before answering each HTTP POST."""
    def __init__(self, milliseconds):
        super().__init__()
        self.nanoseconds = milliseconds*1_000_000
        self.delays = []

    def append(self, event):
        # Some Windows Python builds expose 15.625 ms ticks via monotonic().
        # Use the monotonic high-resolution performance counter for each delay.
        start = time.perf_counter_ns()
        time.sleep(self.nanoseconds/1e9)
        observed = time.perf_counter_ns()-start
        need(observed>=self.nanoseconds, 'Missing per-POST delay')
        self.delays.append(observed)
        super().append(event)

    def proof(self, result):
        count = len(self.delays)
        need(count==len(self)==result['posts'] and sum(self.delays)//1_000_000<=result['elapsed_ms'],
             'Incomplete per-POST delay evidence')
        return dict(delayed_posts=count, minimum_ns=min(self.delays), total_ns=sum(self.delays))


def normalized(data, deadline):
    from frontend_api import activation_trace as trace
    positions = {trace.selector(sig): (words, index) for sig,words,index in (
        (trace.EXECUTE_DIRECT_V3,9,5),
        (trace.BALANCE,5,4),
        (trace.INCREASE,6,5),
        ('activate(uint256,bytes32,uint256,uint256,uint128,uint256)',6,5),
        ('increase(uint256,uint256,uint256,uint128,uint256)',5,4))}
    def scrub(value):
        if type(value) is list:
            return [scrub(x) for x in value]
        if type(value) is dict:
            return {k:scrub(v) if k in ('data','input','calls') else v for k,v in value.items()}
        if type(value) is str and value[:10] in positions:
            length, index = positions[value[:10]]
            start = 10 + 64*index
            need(len(value)==10+64*length and value[start:start+64]==f'{deadline:064x}', 'Trace deadline')
            return value[:start] + '0'*64 + value[start+64:]
        return value
    return scrub(data)


def verify(draft, f, policy, body, approval, start, end, rows):
    from frontend_api.activation_trace import EXECUTE_DIRECT_V3, selector
    from zzz_ops.abi import calldata
    d = draft
    expiry = d.pop('expires_at')
    prepared = d.pop('prepared_at')
    need(start<=prepared<=end<expiry and min(f.now+120,start+60)<=expiry<=min(f.now+120,prepared+60),
         'Invalid wall-clock bounds')
    pin = d['provenance']
    need(pin.pop('activation_configuration_sha256')==digest(policy)
         and pin['deployment_configuration_sha256']==policy['projection_sha256']
         and pin['block_hash']==f.inner.hash and pin['block_timestamp']==f.now
         and pin['block_number']==99 and pin['eip1898_require_canonical'] is True, 'Policy or anchor mismatch')
    source, amount = body['source_asset'], int(body['amount_in'])
    increase = body['action']=='increase'
    need(d['source']==dict(asset=source,amount_raw=str(amount),value_usd_18=str(amount))
         and d['current_attached_value']['usd_18']==str((700 if increase else 0)*UNIT)
         and d['minimum_deployed_usd_18']==str(amount*97//100)
         and d['reviewed_maximum_loss_bps']==d['execution_limit_bps']==300
         and d['token_id']==body['token_id'] and d['action']==body['action'], 'Contribution changed')
    gas = d['network_gas']
    need(gas['configured_gas_limit']==gas['effective_gas_limit']=='32000000'
         and gas['full_twenty_percent_headroom'] is True and gas['estimated_units']=='500000'
         and gas['suggested_limit']=='600000', 'Gas checks changed')
    traces = [args[0] for method,args,_ in rows if method=='debug_traceCall']
    estimates = [args[0] for method,args,_ in rows if method=='eth_estimateGas']
    target = policy['contracts']['entry']['address']
    caller = body['wallet']
    tx = d['transaction']
    if approval:
        need(d['kind']=='approval_required' and not traces and d['onchain_deadline'] is None
             and not d['activation_ready'] and d['contribution'] is None
             and d['approval_steps']==[dict(asset=source,spender=target,amount_raw=str(amount),
                                            reset_first=False,reprepare_after_confirmation=True)], 'Approval changed')
        expected = dict(to=source,value='0x0',data=calldata('approve(address,uint256)',target,amount))
    else:
        c = d['contribution']
        need(d['kind']=='activation_transaction' and d['activation_ready'] and not d['approval_steps']
             and len(traces)==2 and d.pop('onchain_deadline')==expiry
             and c['marginal_deployed_usd_18']==c['net_contribution_usd_18']==c['shares_added_raw']==str(amount*99//100)
             and c['lp_token_id']=='123' and int(d['minimum_liquidity_raw'])==
             (int(c['lp_liquidity_added_raw'])*99+99)//100, 'Contribution evidence')
        def entry_data(floor):
            args = (int(body['token_id']),int(body['pool_id'],16),int(source,16),amount,
                    floor,expiry,int(increase),300,int(d['contribution_policy']['fingerprint'],16))
            return selector(EXECUTE_DIRECT_V3)+''.join(f'{v:064x}' for v in args)
        expected = dict(to=target,value=hex(amount if source==f.pair[0] else 0),
                        data=entry_data(int(d['minimum_liquidity_raw'])))
        need(traces[0]['data']==entry_data(1) and traces[1]['data']==expected['data'], 'Probe and final trace')
    expected['from'] = caller
    need(tx==dict(expected,chainId=hex(31337)) and estimates==[dict(expected,gas=hex(32_000_000))],
         'Gas or transaction payload differs')
    d['transaction'] = normalized(tx,expiry)
    static, mutable = [], []
    for method,params,result in rows:
        if method=='eth_chainId':
            need(params==[] and result in (31337,hex(31337)), 'Chain ID changed')
            continue
        if method in ('eth_call','eth_getCode','eth_estimateGas','eth_getBalance','debug_traceCall'):
            need(params[1]==dict(blockHash=f.inner.hash,requireCanonical=True), 'Canonical read required')
        if method=='eth_getCode' or method=='eth_call' and 'from' not in params[0]:
            # Getters may be regrouped only within their existing read phases.
            static.append((len(mutable),digest([method,params,result])))
        else:
            mutable.append(digest(normalized([method,params,result],expiry)))
    return dict(response=digest(d), static_reads=digest(sorted(static)), other_calls=digest(mutable))


def measure(source, f, body, policy, approval, url, meter, events):
    import listeners
    scalar = dict(f.scalar,rpc_urls=[url])
    need(listeners.pair(dict(f.config,rpc_urls=[url]),scalar)['projection']==policy['projection_sha256'],
         'Paired projection mismatch')
    meter.rows.clear()
    events.clear()
    run = subprocess.run([sys.executable,'-I','-B','-c',RUN,str(source)],cwd=source,
                         input=encode(dict(scalar=scalar,policy=policy,body=body)),
                         capture_output=True,timeout=45)
    need(run.returncode==0 and not run.stderr and len(run.stdout)<2*1024**2, 'Supervised request failed')
    start,end,draft,event = json.loads(run.stdout)
    need(event['event']=='api_request' and event['outcome']=='ok' and event['elapsed_ms']<25000,
         'Supervision failure')
    # The fixture answers each HTTP batch in reverse order. Restore the
    # submitted order for phase boundaries and for non-getter transcript checks.
    rows = []
    previous = ()
    for _, names in events:
        if names[0]!='eth_chainId':
            need(previous==('eth_chainId',)*len(names), 'Missing per-method chain checks')
        previous = names
        part = meter.rows[len(rows):len(rows)+len(names)][::-1]
        need(tuple(m for m,_,_ in part)==names, 'Unexpected RPC group')
        rows.extend(part)
    methods = Counter(k for _,names in events for k in names)
    need(0<len(events)<=2048 and methods==Counter(m for m,_,_ in meter.rows), 'Incomplete HTTP observations')
    width = max(len(names) for _,names in events)
    unique = Counter(method for method,_ in {(m,digest(p)) for m,p,_ in rows if m!='eth_chainId'})
    repeated = {m:n-unique[m] for m,n in methods.items() if m!='eth_chainId' and n>unique[m]}
    if policy.get('entry_binding_batch'):
        # Verify the exact selectors, targets, multiplicities and raw words of
        # the constructor proofs against the prior worker's direct transcript.
        from entry_proof import expand
        rows = expand(rows)
    checks = verify(draft,f,policy,body,approval,start,end,rows)
    return dict(policy_sha256=digest(policy), elapsed_ms=event['elapsed_ms'], posts=len(events),
                max_batch=width,methods=dict(methods),duplicates=repeated,checks=checks)


def reuse_pair(old, f, request, policy, approval, url, meter, events, *, bindings=False):
    from entry_tls import wire_cost
    policy = dict(policy, entry_rpc_batch=1, entry_http_reuse=1)

    def capture(root, policy):
        row = measure(root, f, request, policy, approval, url, meter, events)
        groups = [names for _, names in events]
        need(len(groups)%2 == 0 and all(len(set(g)) == 1 for g in groups), 'Unexpected group')
        # The opening and closing chain checks are additional scalar calls.
        need(groups[0]==groups[-1]==('eth_chainId',), 'Missing boundary check')
        for preflight, calls in zip(groups[1:-1:2], groups[2:-1:2], strict=True):
            need(preflight == ('eth_chainId',)*len(calls) and calls[0]!='eth_chainId', 'Unpaired chain check')
        row['modeled_wire_us'] = sum(wire_cost(g,i==0) for i,g in enumerate(groups))
        row['groups'] = [[g[0],len(g)] for g in groups[2:-1:2]]
        return row

    before = capture(old, policy)
    after = capture(ROOT, dict(policy,entry_binding_batch=1) if bindings else policy)
    if bindings:
        expected = before['methods'].copy()
        for key in ('eth_call','eth_chainId'):
            expected[key] -= 105+125+71-3
        match = (after['methods']==expected and before['checks']==after['checks'] and
                 before['policy_sha256'] != after['policy_sha256'])
    else:
        match = all(before[k]==after[k] for k in ('methods','duplicates','checks','policy_sha256'))
    passed = (match
              and before['max_batch']==after['max_batch']==16 and before['posts']>after['posts']
              and before['modeled_wire_us']>after['modeled_wire_us'])
    return dict(action=request['action'], asset='ETH' if request['source_asset']==f.pair[0] else 'ZZZ',
                approval=approval, prior=before, current=after, passed=passed)


def compare(old, lab, case, increase, zzz, approval, *, reference=None, latency=None, reuse=False, bindings=False):
    import preview, supervised, supervised_reads
    f = lab.portfolio
    source = f.pair[int(zzz)]
    request = dict(action='increase' if increase else 'activate',wallet=f.owners[f.j],
                   token_id=str(f.j if increase else f.k),pool_id=lab.pins['review']['pool'],
                   source_asset=source,amount_in=str((5 if increase else 100)*UNIT),slippage_bps=100)
    rpc = supervised.CombinedRPC(lab)
    if zzz:
        # A fresh execution model per branch. No wallet mutation or implicit approval.
        model = preview.execution(case,f,True,True) if increase else copy(rpc.zzz.execution)
        model.approval = approval
        rpc.activate = rpc.grow = rpc.zzz = preview.PreviewRPC(f,model)
    meter, events = Meter(rpc), [] if latency is None else DelayedPosts(latency)
    with supervised_reads.endpoint(meter, events) as url:
        parsed = urlsplit(url)
        need(parsed.port and url==f'http://127.0.0.1:{parsed.port}', 'Not loopback')
        policy = lab.entry.cfg
        need('entry_rpc_batch' not in policy, 'Scalar policy already opted in')
        if reuse or bindings:
            return reuse_pair(old, f, request, policy, approval, url, meter, events, bindings=bindings)
        if latency is not None:
            asset = 'ZZZ' if zzz else 'ETH'
            after = measure(ROOT,f,request,dict(policy,entry_rpc_batch=1),approval,url,meter,events)
            timing = events.proof(after)
            expected = reference[asset,request['action'],approval]['grouped']
            passed = (after['posts']<expected['posts'] and
                      all(after[k]==expected[k] for k in ('methods','duplicates','max_batch')))
            return dict(action=request['action'],asset=asset,approval=approval,reference_sha256=SIX,
                        latency_ms=latency,grouped=after,delay=timing,passed=passed)
        before = measure(old,f,request,policy,approval,url,meter,events)
        after = measure(ROOT,f,request,dict(policy,entry_rpc_batch=1),approval,url,meter,events)
        passed = (before['methods']==after['methods'] and before['checks']==after['checks']
                  and before['posts']>after['posts'] and before['max_batch']==1<after['max_batch']<=16)
        return dict(action=request['action'],asset='ZZZ' if zzz else 'ETH',approval=approval,
                    scalar=before,grouped=after,passed=passed)


def load_reference(raw):
    # The archived evidence carries the exact six rows of the Windows receipt.
    if sha256(raw).hexdigest()!=SIX:
        source = json.loads(raw)
        need(isinstance(source,dict) and len(source.get('pairs',[]))==6, 'Expected six archived pairs')
        raw = b''.join(encode(row)+b'\r\n' for row in source['pairs'])
    need(sha256(raw).hexdigest()==SIX,'Wrong six-case reference')
    records = {}
    for row in map(json.loads,raw.splitlines()):
        before,after = row['scalar'],row['grouped']
        need(row['passed'] and max(before['elapsed_ms'],after['elapsed_ms'])<25000
             and before['checks']==after['checks'] and before['methods']==after['methods'],
             'Reference timing or equivalence failed')
        records[row['asset'],row['action'],row['approval']] = row
    need(len(records)==6, 'Incomplete six-case reference')
    return records


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('baseline',type=Path)
    parser.add_argument('output',type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--compare-reuse',action='store_true')
    mode.add_argument('--compare-bindings',action='store_true')
    mode.add_argument('--latency-ms',type=int,choices=(25,))
    mode.add_argument('--only',nargs='+',choices=('eth-activate','eth-increase','approve-activate',
                        'approve-increase','zzz-activate','zzz-increase'))
    args = parser.parse_args()
    need(sys.flags.isolated and sys.flags.dont_write_bytecode and not sys.flags.optimize, 'Use -I -B')
    need(not args.output.exists() and args.baseline.stat().st_size<=4*1024**2, 'Input or output bounds')
    archive = args.baseline.read_bytes()
    reference = None
    if args.latency_ms:
        reference = load_reference(archive)
        args.only = ('eth-increase','zzz-increase')
    else:
        need(sha256(archive).hexdigest()==(PREVIOUS_GROUPS if args.compare_bindings else PREVIOUS_REUSE if args.compare_reuse else BASE), 'Wrong archive')
    sys.path[:0] = [str(HERE),str(HERE.parent/'popl-ingress'),str(ROOT)]
    if args.compare_reuse or args.compare_bindings:
        sys.path.append(str(HERE.parent/'v12-backend'))
    import preview
    with tempfile.TemporaryDirectory() as tmp:
        if reference is None:
            with zipfile.ZipFile(BytesIO(archive)) as z:
                z.extractall(tmp)
        with args.output.open('x',encoding='ascii') as out:
            for zzz,approval in ((False,False),(True,True),(True,False)):
                label = 'approve' if approval else 'zzz' if zzz else 'eth'
                selected = [increase for increase in (False,True)
                            if not args.only or label+('-increase' if increase else '-activate') in args.only]
                if not selected:
                    continue
                case = unittest.TestCase()
                try:
                    with preview.lab(tmp) as lab:
                        for increase in selected:
                            result=compare(Path(tmp),lab,case,increase,zzz,approval,
                                           reference=reference,latency=args.latency_ms,reuse=args.compare_reuse,
                                           bindings=args.compare_bindings)
                            out.write(encode(result).decode()+'\n')
                            out.flush()
                            need(result['passed'], 'Draft, RPC transcript or request reduction failed')
                finally:
                    case.doCleanups()


if __name__=='__main__':
    main()

