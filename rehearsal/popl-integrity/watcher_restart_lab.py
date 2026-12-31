"""Use only a fresh PID-checked Anvil child with the existing 384-paid cut."""
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import time
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
TOOL = HERE / 'watcher_restart.py'


def child():
    root, capsule, stamp, stage, pin = sys.argv[2:]
    folder = Path(root)
    sys.path.insert(0, str(HERE.parent/'popl-integration'))
    import bundle
    bundle.admit(Path(capsule))
    from zzz_ops.rpc import Rpc
    from zzz_ops.operator_review import load

    cfg = folder/'private-config.json'
    url, = load(cfg)['rpc_urls']
    if not url.startswith('http://127.0.0.1:') or not url.split(':')[-1].isdigit():
        raise ValueError('Local lab only')

    class Reads(Rpc):
        def call(self, method, params=None):
            if method not in ('eth_getCode', 'eth_getBlockByNumber', 'eth_blockNumber', 'eth_call',
                              'eth_getTransactionByHash', 'eth_getTransactionReceipt', 'eth_getLogs', 'eth_chainId'):
                raise AssertionError('Unexpected RPC')
            value = super().call(method, params)
            if method == 'eth_getLogs' and stage == 'interrupt':
                os._exit(47)
            return value

    args = SimpleNamespace(action='recover', read_config=cfg, capsule=Path(capsule),
                           saved=folder/'private-saved.json', saved_sha256=pin,
                           output=folder/'private-review.json')
    start = time.monotonic()
    tool = runpy.run_path(str(TOOL))
    print(tool['execute'](args, rpc=Reads([url], 4663), clock=lambda:int(stamp)+int(time.monotonic()-start)))


def exercise(s):
    need, record, sha = (lab[key] for key in ('need', 'record', 'sha'))
    first, last = 435, 484
    cfg, _ = lab['claim_config'](s)
    cap = lab['capsule']
    cfg['rpc_urls'] = ['http://127.0.0.1:'+str(s.node.port)]
    config = s.folder/'private-config.json'
    record(config, cfg)
    rpc = lab['Transport'](s)
    observer = lab['watch']['Observer'](rpc, {})
    observer.state['metadata_refresh']['cursor'] = first
    need(observer.poll() and observer.requests[0][:2] == [first,last], 'Scan')
    observation = s.folder/'private-observation.json'
    pending = observer.saved['pending']
    record(observation, pending['metadata_observation'])
    saved = s.folder/'private-saved.json'
    out = s.folder/'private-review.json'
    def pay(n):
        initial = lab['backing'](s)
        s.send('payment',s.tx(s.gov,'migration','distributePrincipal(uint256[])',32,1,s.ids[n-1]),
               12_000_000,125,True)
        s.book['paid'].append(n)
        need([a-b for a,b in zip(initial,lab['backing'](s))] == s.book['due'][str(n)], 'Payment')

    def run(*cmd, expect=0):
        need(s.node.child.poll() is None, 'Inactive lab')
        result = subprocess.run([sys.executable,'-I','-B',*cmd], timeout=60, stdout=subprocess.PIPE)
        need(result.returncode == expect, 'Unexpected child result')
        return result.stdout.decode().strip()

    pay(first)
    tx = s.tx(s.other,'nft',lab['proof']['SIGNATURE'],first,last)
    need(tx['data']==pending['data'] and tx['to']==pending['to'], 'Pending request')
    s.send('refresh',tx,12_000_000)
    txid = s.txs[-1]['receipt']['transactionHash']
    pin = run(TOOL,'save','--capsule',cap,'--read-config',config,'--observation',observation,
              '--sender',s.other,'--tx',txid,'--output',saved)
    need(sha(saved)==pin, 'Unverified archive')
    run(__file__,'--child',s.folder,cap,str(s.stamp),'interrupt',pin,expect=47)
    need(sha(saved)==pin and not out.exists(), 'Partial publication')
    pay(last)
    backing = lab['backing'](s)
    digest = run(__file__,'--child',s.folder,cap,str(s.stamp),'recover',pin)
    result = json.loads(out.read_bytes())
    need(digest==sha(out) and pin==sha(saved)==result['saved_sha256'] and
         result['receipt']['token_ids']==list(map(str,s.ids[first-1:last])) and
         result['receipt']['transaction']==txid and result['changed_by_event']==[first] and
         result['changed_after_event']==result['rescan_ordinals']==[last] and
         not any(result[k] for k in ('observation_expired','marketplace_verified',
                                     'checkpoint_authorized','ready_for_submission')) and
         s.head==s.node.head() and len(s.txs)==3 and lab['backing'](s)==backing, 'Recovery')
    print(json.dumps(dict(manifest=result['manifest_sha256'], saved=pin, review=digest,
                          changed_by_event=result['changed_by_event'], rescan=result['rescan_ordinals'],
                          events=len(result['receipt']['token_ids']), restart_exit=47)))


if __name__ == '__main__':
    if sys.argv[1:2]==['--child']:
        child()
    else:
        # Reuse only the graph loader and owned-loopback setup of the earlier rehearsal.
        lab = runpy.run_path(str(HERE/'watcher_recovery.py'))
        parser = lab['screen'].parser()
        parser.add_argument('--dense',type=Path,required=True)
        lab['run'].__globals__['exercise'] = exercise
        lab['run'](parser.parse_args())
