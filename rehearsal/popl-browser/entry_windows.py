"""One synthetic Windows HTTPS wave. No external endpoint or signer inputs.

Run python -I -B rehearsal/popl-browser/entry_windows.py direct|approval
from the repository root. This is separate from the network-isolated Ubuntu
rehearsal and does not attest Linux resource caps or any live RPC latency.
"""
from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
import sys
import time
import unittest


def run(branch):
    if (sys.platform != 'win32' or not sys.flags.isolated or not sys.flags.dont_write_bytecode
            or sys.flags.optimize or branch not in ('direct', 'approval')):
        raise ValueError('Expected isolated Windows worker lab')
    here = Path(__file__).resolve().parent
    root = here.parents[1]
    openssl = Path('C:/Program Files/Git/usr/bin/openssl.exe')
    if not openssl.is_file() or openssl.resolve() != openssl or Path.cwd() != root:
        raise ValueError('Expected local Git OpenSSL and repository root')
    sys.path[:0] = [str(here), str(here.parent/'popl-ingress'), str(here.parent/'v12-backend'), str(root)]
    import entry_concurrent as concurrent
    import entry_tls
    from run import require
    case = unittest.TestCase()
    try:
        with concurrent.preview.lab(root) as lab:
            f = lab.portfolio
            changes = f.index.db.total_changes
            require(f.owners[f.j]==f.owners[f.k]!=f.owners[f.i], 'owner layout')
            direct = branch == 'direct'
            rpc = concurrent.Market(lab, case, 100 if direct else 0)
            events = []
            with entry_tls._loopback(rpc, events, True, str(openssl)) as url:
                scalar = dict(f.scalar, rpc_urls=[url])
                require(concurrent.listeners.pair(dict(f.config,rpc_urls=[url]),scalar)
                        == lab.pins['review']['preparation'], 'paired identity')
                policy = dict(lab.entry.cfg, entry_rpc_batch=1, entry_http_reuse=1, entry_binding_batch=1)
                rpc.entry_pool = concurrent.WorkerPool(scalar, activation_config=policy)
                rpc.read_pool = concurrent.supervised_reads.reads(f, url)
                with redirect_stdout(StringIO()):
                    result = concurrent.wave(lab, rpc, policy, 'card' if direct else 'summary', events)
                    require(concurrent.joint.outcomes()=={'ok':6}, 'worker outcomes')
            require(0<=time.time()-f.now<120 and f.index.db.total_changes==changes, 'history or expiry')
            return dict(wave=branch, result=result, tls=rpc.tls_report, workers={'ok':6},
                        clean=True, history_seconds=86400)
    finally:
        case.doCleanups()


if __name__ == '__main__':
    if len(sys.argv)!=2:
        raise SystemExit('Choose direct or approval')
    print(json.dumps(run(sys.argv[1]), sort_keys=True, allow_nan=False))
