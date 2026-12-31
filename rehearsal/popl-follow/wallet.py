"""One source-bound wallet run with loopback RPC, actual HTTP and four fresh-spawn workers."""
from collections import Counter
import gc
import json
import py_compile
from pathlib import Path
import sys
import threading
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/'popl-integration'))
from bundle import admit, need, sources, sha


def prepare_provider_headers(lab):
    """Compile the synthetic provider's static ABI headers outside the timed read.

    The Windows mock computes EVM keccak in pure Python on the same host as
    the client. Precompute only these public argument digests in the mock,
    never replies, calls, state or reader digests. Every raw getter still runs.
    """
    from tests_python import test_wallet_aggregate_v2 as mock
    from tests_python.test_frontend_api import words
    from zzz_ops.abi import keccak256
    from unittest.mock import patch
    from types import MappingProxyType
    ids = sorted(lab.owners)
    history = lab.history
    addresses = [lab.c[k] for k in ('nft','vault','royalties','rewards')]
    assets = sorted(set(history.pair) | set(history.royalties))
    domain = b'POPL_WALLET_STATIC_READ_BATCH_V1'
    headers = {domain:keccak256(domain)}
    for offset in range(0,len(assets),4):
        subset = sorted(set(assets[offset:offset+4]) & set(history.royalties))
        for i in range(0,len(ids),3):
            batch = ids[i:i+3]
            arg = bytes.fromhex(words(*addresses,256,*history.pair,288+32*len(batch),
                                      len(batch),*batch,len(subset),*subset)[2:])
            headers[arg] = keccak256(arg)
    need(len(headers)==5679 and mock.keccak256 is keccak256, 'Unexpected mock inputs')
    table = MappingProxyType(headers)
    def public_header(data):
        return table[data] if data in table else keccak256(data)
    return patch.object(mock,'keccak256',public_header)


def run(root, out, clients):
    release = admit(root)
    from frontend_api.server import ReadServer, handler
    from frontend_api.worker import WorkerPool
    from frontend_api.admission import ClientAdmission
    import keeper, zzz_ops, indexer
    sys.path.insert(0, str(HERE.parent/'v12-backend'))
    import client, rpc
    from run import build_prefix, check_transport
    from contextlib import nullcontext
    sources(root)
    out.mkdir(exist_ok=False)
    with rpc.serve(out, distinct=clients == 4) as lab:
        need(sorted(Counter(lab.owners.values()).values()) == [1000//clients]*clients, 'owners')
        build_prefix(lab, out)
        cp = lab.config['earnings_history']['checkpoint']['sha256']
        headers = prepare_provider_headers(lab) if clients == 1 else nullcontext()
        gc.collect()
        pool = WorkerPool(lab.config, workers=4, reuse_checkpoint_admission=True)
        with headers, ReadServer(('127.0.0.1', 0), handler(pool), max_connections=8,
                        admission=ClientAdmission()) as api:
            thread = threading.Thread(target=api.serve_forever, kwargs={'poll_interval': .05}, daemon=True)
            thread.start()
            try:
                lab.finalize()
                result = client.run(api.server_port, lab, clients=clients, seconds=120)
                age = round(time.time()-lab.history.timestamp(99), 6)
            finally:
                api.shutdown()
                thread.join(5)
        need(not thread.is_alive() and pool._available.qsize() == 4 and
             all(c._unreaped is None for c in pool._clients), 'worker cleanup')
        sources(root)
        need(sha(out/'checkpoint.json') == cp, 'checkpoint changed')
        report = dict(release=release, checkpoint=cp, catalogue=sha(out/'catalogue.json'),
                      owners=clients, descriptors=66, prefix=21, head=99, seconds_window=86400,
                      snapshot_age_seconds=age, calls=dict(lab.calls), posts=lab.posts,
                      static_mock_headers=clients==1, checked_bytecode=bool(sys.pycache_prefix),
                      interrupted=int(bool(lab.dropped)), errors=lab.errors, result=result,
                      scope='Isolated loopback, synthetic RPC and events. No provider or deployment.')
        with (out/'journey.json').open('x') as stream:
            json.dump(report, stream, indent=2, sort_keys=True)
        print('HTTP', lab.posts, age, [(r['stage'], r['successes']) for r in result['clients']])
        need(result['ok'] and age < 120 and not lab.errors, 'Incomplete wallet evidence')
        check_transport(lab, clients, lab.rpc.states[lab.rpc.hash(99)])


if __name__ == '__main__':
    need(len(sys.argv) == 4 and sys.argv[3] in ('1','4'), 'Expected release, new folder, 1 or 4')
    assembly = Path(sys.argv[1]).resolve(strict=True)
    if sys.pycache_prefix:
        cache = Path(sys.pycache_prefix)
        need(cache.is_absolute() and not cache.exists(), 'Require a fresh lab bytecode directory')
        admit(assembly)
        for filename in json.loads((assembly/'release/popl.json').read_bytes())['service_sha256']:
            if filename.endswith('.py'):
                py_compile.compile(str(assembly/filename), doraise=True,
                                   invalidation_mode=py_compile.PycInvalidationMode.CHECKED_HASH)
    run(assembly, Path(sys.argv[2]).resolve(), int(sys.argv[3]))
