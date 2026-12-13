"""Run one private Ubuntu V12 read-only journey. No service adoption or chain access."""
import collections
import gc
import hashlib
import json
import os
from pathlib import Path
import platform
import selectors
import signal
import subprocess
import sys
import tempfile
import threading
import time
import traceback


def require(cond, reason):
    if not cond:
        raise ValueError(reason)


def emit(stage, **fields):
    print(json.dumps(dict(stage=stage, **fields), separators=(',', ':'), allow_nan=False), flush=True)


def memory(group):
    events = (group/'memory.events').read_text().splitlines()
    return dict(peak_bytes=int((group/'memory.peak').read_text()),
                limit_bytes=int((group/'memory.max').read_text()),
                events={k: int(v) for k, v in (row.split() for row in events)})


def cpu(group):
    return int(dict(line.split() for line in (group/'cpu.stat').read_text().splitlines())['usage_usec'])


def admit():
    require(sys.platform == 'linux' and os.geteuid() != 0 and not sys.flags.optimize, 'private unprivileged Linux only')
    require(set(os.listdir('/sys/class/net')) == {'lo'}, 'isolated network required')
    info = platform.freedesktop_os_release()
    require(info['ID'] == 'ubuntu', 'requires Ubuntu')
    path = Path('/sys/fs/cgroup') / Path('/proc/self/cgroup').read_text().strip().split('::')[1].lstrip('/')
    require(path.name == os.environ['LAB_UNIT'] + '.service' and path.name.startswith('poplv12-')
            and int((path/'memory.max').read_text()) == 2**30 and
            int((path/'memory.swap.max').read_text()) == 0, 'unexpected isolation boundary')
    driver = path/'driver'
    driver.mkdir()
    (driver/'cgroup.procs').write_text(str(os.getpid()))
    (path/'cgroup.subtree_control').write_text('+memory')
    group = path/'api'
    group.mkdir()
    (group/'memory.max').write_text(str(2**29))
    require(memory(group)['limit_bytes'] == 2**29, 'API memory cap not active')
    emit('host', ubuntu=info['VERSION_ID'], python=platform.python_version(), loopback_only=True,
         processors=len(os.sched_getaffinity(0)), private=True)
    return group


# The child enters its own API-only memory boundary before importing the real
# reader. Its isolated sys.path excludes both the client and synthetic RPC.
API = """import os,sys,json
from pathlib import Path
group = Path(sys.argv[1])
(group/'cgroup.procs').write_text(str(os.getpid()))
assert os.getpid() in map(int,(group/'cgroup.procs').read_text().split())
sys.path.insert(0,sys.argv[2])
from frontend_api.server import ReadServer, handler
from frontend_api.worker import WorkerPool
from frontend_api.admission import ClientAdmission
from zzz_ops.state import read_json
workers = WorkerPool(read_json(sys.argv[3],encoding='utf-8'),workers=4,reuse_checkpoint_admission=True)
with ReadServer(('127.0.0.1',0),handler(workers),max_connections=8,admission=ClientAdmission()) as server:
    print(json.dumps(dict(port=server.server_port)),flush=True)
    try: server.serve_forever(poll_interval=.05)
    except KeyboardInterrupt: pass
    assert workers._available.qsize() == 4 and all(c._unreaped is None for c in workers._clients)
"""


def build_prefix(lab, root):
    from frontend_api import runtime_catalogue
    from frontend_api.service import Projection
    from frontend_api.earnings_checkpoint_build import BuildBudget, build, publish_candidate
    from frontend_api.earnings_checkpoint import source_identity
    config = lab.config
    require(config['max_block_age_seconds'] == 120 and config['confirmations'] == 12 and
            (config['mint_integration_version'], config['protocol_policy_version'], config['canonical_schema'],
             config['wallet_read_batch'], config['wallet_summary_batch'], config['wallet_rpc_batch'],
             config['wallet_proof_batch'], config['wallet_royalty_batch'], config['wallet_binding_batch']) == (3, 2, 12, 1, 1, 1, 1, 1, 1), 'profile')
    require(len(lab.owners) == 1000 and len(config['assets']) == 66 and config['rpc_urls'] == [lab.url],
            'expected maximum fixture')
    catalogue = root/'catalogue.json'
    block = dict(blockHash=lab.rpc.hash(21), requireCanonical=True)
    candidate = runtime_catalogue.create(config, lab.rpc, block)
    digest = runtime_catalogue.publish(candidate, catalogue)
    check = runtime_catalogue.check(config, catalogue, digest)
    require(check['all_ethereum_keccak_recomputed'], 'unverified fixture runtimes')
    config['runtime_catalogue'] = dict(schema=1, path=str(catalogue), sha256=digest)
    t = time.monotonic()
    p = Projection(config, lab.rpc)
    budget = BuildBudget(seconds=300, calls=32768, posts=65536)
    raw = build(p.earnings_history, 21, budget=budget)
    path = root/'checkpoint.json'
    pin = publish_candidate(path, raw)
    require(hashlib.sha256(path.read_bytes()).hexdigest() == pin, 'checkpoint digest')
    config['earnings_history']['checkpoint'] = dict(path=str(path), sha256=pin)
    sources = json.dumps(source_identity(2), sort_keys=True, separators=(',', ':')).encode()
    emit('prefix', size=len(raw), sha256=pin, normalized_sources_sha256=hashlib.sha256(sources).hexdigest(),
         catalogue_sha256=digest, runtime_pins=check['runtime_count'], height=21,
         in_process_logical=32768-budget.calls, seconds=round(time.monotonic()-t, 3))


def check_transport(lab, clients, ledger):
    # G2/G1 at a5952c52, evidence/v12-proof-groups-20261213/RUNS.json.
    # These are observed wire methods, including per-row chain checks. The
    # client's independent in-process scalar comparisons remain separate.
    posts, methods = {
        1: (9536, dict(eth_blockNumber=70, eth_call=24311, eth_chainId=28083,
                       eth_getBlockByNumber=394, eth_getCode=3238)),
        4: (30944, dict(eth_blockNumber=280, eth_call=79244, eth_chainId=94332,
                        eth_getBlockByNumber=1576, eth_getCode=12952)),
    }[clients]
    # Inventory on summary, 17 pages, eight NFT views and eight earnings
    # views. Only the eight NFT views use effective instead of raw counts.
    modes = {0: 34*clients, 1: 25*clients, 2: 8*clients}
    rows = {m: n*(65 if m == 0 else 195) for m, n in modes.items()}
    require(dict(ledger.royalty_modes) == modes and dict(ledger.royalty_rows) == rows,
            'royalty helper coverage differs')
    saved = sum(rows.values()) - sum(modes.values())
    methods['eth_call'] -= saved
    methods['eth_chainId'] -= saved
    # H2/H1 at 2ddb40c6. Each of the 35 views still proves every binding.
    # The protocol view now has a canonical cache, saving three duplicates.
    posts = {1:8472, 4:26688}[clients]
    require(ledger.binding_calls == lab.helper_groups[1] == 35*clients, 'binding coverage differs')
    for method in ('eth_call', 'eth_chainId'):
        methods[method] -= (35*(105-1) + 3)*clients
    require(dict(lab.calls) == methods, 'unexpected logical reads or chain checks')
    require(lab.helper_groups[5] > 0 and 0 < lab.batches < lab.posts < posts
            and 0 < lab.single_chain < 2199*clients, 'insufficient reduction in upstream requests')
    require(2*lab.single_chain == lab.posts-lab.batches+70*clients,
            'individual preflights and independent chain guards differ')


def journey(lab, root, group, clients):
    from client import run
    config = root/'configuration.json'
    with config.open('x') as out:
        json.dump(lab.config, out)
    proc = subprocess.Popen([sys.executable, '-I', '-B', '-u', '-c', API, str(group),
                             str(Path(__file__).resolve().parents[3]/'runtime'), str(config)],
                            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    outcomes = collections.Counter()
    latencies = []
    def collect():
        for line in proc.stdout:
            try:
                entry = json.loads(line)
                if entry['event'] != 'api_request' or len(latencies) >= 300:
                    raise ValueError('worker log')
                outcomes[entry['outcome']] += 1
                latencies.append(entry['elapsed_ms'])
            except (KeyError, ValueError):
                outcomes['other'] += 1
    watcher = None
    try:
        with selectors.DefaultSelector() as sel:
            sel.register(proc.stdout, selectors.EVENT_READ)
            require(sel.select(timeout=35), 'API admission timeout')
            ready = proc.stdout.readline(1024)
        require(ready, 'API admission failed')
        port = json.loads(ready)['port']
        watcher = threading.Thread(target=collect, daemon=True)
        watcher.start()
        emit('ready', clients=clients, workers=4, max_connections=8, memory=memory(group))
        lab.finalize()
        start = [cpu(group), cpu(group.parent/'driver')]
        t = time.time()
        result = run(port, lab, clients=clients, seconds=120)
        ledger = lab.rpc.states[lab.rpc.hash(99)]
        emit('journeys', result=result, calls=dict(lab.calls), transport_errors=list(lab.errors),
             posts=lab.posts, batch_posts=lab.batches, helper_groups=dict(lab.helper_groups),
             binding_calls=ledger.binding_calls, single_chain_posts=lab.single_chain,
             royalty_modes=dict(ledger.royalty_modes), royalty_rows=dict(ledger.royalty_rows),
             api_cpu_us=cpu(group)-start[0], fixture_cpu_us=cpu(group.parent/'driver')-start[1],
             tip_age_start_s=round(t-lab.history.timestamp(99),3),
             tip_age_end_s=round(time.time()-lab.history.timestamp(99),3))
    finally:
        if proc.poll() is None:
            proc.send_signal(signal.SIGINT)
        try:
            proc.wait(timeout=35)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait(timeout=5)
        if watcher:
            watcher.join(5)
        proc.stdout.close()
        for _ in range(50):
            if not (group/'cgroup.procs').read_text().strip():
                break
            time.sleep(.05)
        empty = not (group/'cgroup.procs').read_text().strip()
        mem = memory(group)
        emit('supervision', outcomes=outcomes, requests=len(latencies),
             max_request_ms=max(latencies, default=None), api_memory=mem, empty=empty,
             process_exit=proc.returncode, log_end=watcher is not None and not watcher.is_alive())
    require(proc.returncode == 0 and empty and not watcher.is_alive() and not any(mem['events'].values()),
            'API supervision or resource gate failed')
    require(result['ok'] and not lab.errors and set(outcomes) == {'ok'} and
            len(latencies) == 35*clients, 'incomplete HTTP journey')
    check_transport(lab, clients, ledger)


def main():
    group = admit()
    # Private, freshly extracted reader only. Recheck source hashes on import.
    # No host pyc, old checkout or externally supplied bytecode is admitted.
    import py_compile
    root = Path(__file__).resolve().parents[3]/'runtime'
    for path in root.rglob('*.py'):
        py_compile.compile(str(path), doraise=True,
                           invalidation_mode=py_compile.PycInvalidationMode.CHECKED_HASH)
    import rpc
    mode = sys.argv[1]
    require(mode in ('single','distinct'), 'unsupported mode')
    with tempfile.TemporaryDirectory(prefix='v12-fixture-') as name:
        root = Path(name)
        with rpc.serve(root, distinct=mode == 'distinct') as lab:
            owners = collections.Counter(lab.owners.values())
            require(sorted(owners.values()) == ([1000] if mode == 'single' else [250]*4), 'population')
            emit('fixture', owner_counts=sorted(owners.values()), descriptors=len(lab.config['assets']))
            build_prefix(lab, root)
            gc.collect()
            journey(lab, root, group, len(owners))
    emit('complete', passed=True, fixture_removed=True, group=memory(group.parent))


if __name__ == '__main__':
    try:
        main()
    except Exception as exc:
        # Never emit response bodies, SQL rows, configs, or provider text.
        emit('refused', error=type(exc).__name__,
             location=[(Path(x.filename).name, x.name, x.lineno) for x in traceback.extract_tb(exc.__traceback__)[-8:]])
        sys.exit(1)
