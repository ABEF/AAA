"""One isolated loopback V12 refresh across payment, interruption and bad event captures."""
import gzip
import json
from pathlib import Path
import runpy

HERE = Path(__file__).resolve().parent
proof = runpy.run_path(str(HERE/'watcher_receipt.py'))
setup = runpy.run_path(str(HERE.parent/'popl-complete/settle.py'))
(screen, need, Tape, PIN, sha, release, selector, address, number, calculate, backing, capsule,
 claim_config, tool, clock, Rpc, record) = (
    setup[k] for k in ('screen need Tape PIN sha release selector address number calculate backing capsule '
                       'claim_config tool clock Rpc record').split())
from bundle import sources
from zzz_ops.rpc import RpcError

watch = runpy.run_path(str(HERE.parent/'popl-complete/watch.py'))
SOURCE = 'bb6ecce4865cca98b0e7bf1b7c722f7806a4b11c6ffbe2224f486af419bb023b'


class Transport:
    """Forward only reads to the PID-verified local node. Model one missing confirmation read."""
    def __init__(self,s):
        self.s = s
        self.local = Rpc(['http://127.0.0.1:'+str(s.node.port)],4663)
        self.fail = 0

    @property
    def n(self):
        return number(self.s.head['number'])

    def call(self,method,params):
        need(method in {'eth_getBlockByNumber','eth_getCode','eth_call','eth_getTransactionByHash',
                        'eth_getTransactionReceipt','eth_getLogs','eth_blockNumber','eth_chainId'} and
             self.s.node.child.poll() is None, 'Read-only lab')
        if self.fail and method == 'eth_call':
            self.fail -= 1
            if not self.fail:
                raise RpcError('Simulated read loss')
        return self.local.call(method,params)


def exercise(s):
    first,last = 385,434
    token = s.ids[first-1]
    expected = list(map(str,s.ids[first-1:last]))
    old = backing(s)
    config,_ = claim_config(s)
    rpc = Transport(s)
    Observer = watch['Observer']
    fresh = Observer(rpc,{})
    # Start an artificial observer at the first positive unpaid row of this cut.
    initial = fresh.saved
    initial['metadata_refresh']['cursor'] = first
    worker = Observer(rpc,initial)
    need(worker.poll() and worker.requests[0][:2] == [first,last], 'Planned notification span')
    pending = worker.saved['pending']
    earlier = pending['metadata_observation']['records']
    need(all(row['stage']==4 for row in earlier) and
         [row['token_id'] for row in earlier] == expected,'Wrong prepayment labels')
    # A payment changes the lifecycle fingerprint after observation, without changing LP-exited art.
    s.send('payment',s.tx(s.gov,'migration','distributePrincipal(uint256[])',32,1,token),
           12_000_000,125,True)
    s.book['paid'].append(first)
    now = backing(s)
    need([a-b for a,b in zip(old,now)] == s.book['due'][str(first)], 'Payment pair')
    tx = s.tx(s.other,'nft',proof['SIGNATURE'],first,last)
    need(tx['data'] == pending['data'] and tx['to']==pending['to'], 'Pending identity')
    s.send('refresh',tx,12_000_000)
    receipt = s.txs[-1]['receipt']
    txid = receipt['transactionHash']
    height = rpc.n
    worker = Observer(rpc,worker.saved)
    need(not worker.poll() and not worker.requests, 'Resubmission')
    rpc.fail = 58
    try:
        worker._confirm_metadata(pending,height,receipt['blockHash'],height)
    except RpcError as exc:
        need(str(exc)=='Simulated read loss','Unexpected error')
    else:
        raise ValueError('Missing confirmation fault')
    need(worker.saved == worker.state and not worker.rows, 'Published before recovery')
    s.advance_to(s.stamp+1)
    worker = Observer(rpc,worker.saved)
    need(not worker.poll() and not worker.requests, 'Resubmitted after restart')
    confirmed = worker._confirm_metadata(pending,height,receipt['blockHash'],rpc.n)
    changed = [r['ordinal'] for r in earlier if
               r['lifecycle_fingerprint'] != confirmed[str(r['ordinal'])]['lifecycle_fingerprint']]
    need(changed==[first] and len(confirmed)==50 and
         all(r['stage']==4 and r['notification_hash']==receipt['blockHash'] and
             r['notification_number']==height for r in confirmed.values()), 'Stale checkpoint')
    need(not worker.rows and pending == worker.saved['pending'], 'Changed journal')
    # Opposite branch: an invalid observation must never be treated as a fresh checkpoint.
    expired = worker._confirm_metadata(pending,height,receipt['blockHash'],height+257)
    need(not expired and pending == worker.saved['pending'],'Expired observation accepted')

    class Capture:
        def __init__(self):
            self.seen={}

        def call(self,method,params):
            value=rpc.call(method,params)
            k=json.dumps([method,params],sort_keys=True)
            encoded=json.dumps(value,sort_keys=True)
            need(self.seen.setdefault(k,encoded)==encoded,'Capture drift')
            return value

    capture=Capture()
    out = proof['verify'](config,txid,s.other,first,last,rpc=capture,clock=clock(s))
    need(out['token_ids']==expected and not out['marketplace_verified'] and
         not out['ready_for_submission'] and out['block_hash']==receipt['blockHash'], 'Receipt mismatch')

    # Replay only the changed conditions against captured reads. Do not query another state.
    # This includes a maliciously consistent pair of receipt/filter responses with wrong IDs.
    class Fault:
        def __init__(self,mode):
            self.mode=mode
            self.canonical=0

        def call(self,method,params):
            value=json.loads(capture.seen[json.dumps([method,params],sort_keys=True)])
            if method == 'eth_getTransactionReceipt':
                if self.mode == 'missing':
                    return None
                if self.mode == 'short':
                    value['logs'].pop()
                if self.mode == 'removed':
                    value['logs'][3]['removed']=True
                if self.mode == 'ordinal':
                    value['logs'][0]['data']='0x'+format(first,'064x')
            if method == 'eth_getLogs' and self.mode=='filter':
                value[4]['data']='0x'+'f'*64
            if self.mode=='swapped' and method in ('eth_getLogs','eth_getTransactionReceipt'):
                rows=value if method=='eth_getLogs' else value['logs']
                rows[1]['data'],rows[0]['data']=rows[0]['data'],rows[1]['data']
            if method=='eth_getBlockByNumber' and params[0]==hex(height) and self.mode=='reorg':
                self.canonical+=1
                if self.canonical==2:
                    value['hash']='0x'+'f'*64
            return value

    from frontend_api.service import ProjectionError
    refusals = {}
    for mode,reason in [('missing','receipt_unavailable'),('short','event_inventory'),
                        ('removed','event_identity'),('ordinal','event_sources'),('filter','event_sources'),
                        ('swapped','NFT ID differs from the original V12 Vault mint identity'),
                        ('reorg','block_membership')]:
        try:
            proof['verify'](config,txid,s.other,first,last,rpc=Fault(mode),clock=clock(s))
        except (proof['Refused'],ProjectionError) as exc:
            need(str(exc)==reason, 'Unexpected refusal '+mode+' '+str(exc)[:65])
            refusals[mode]=reason
        else:
            raise ValueError('Accepted '+mode)
    sources(capsule)
    need(len(s.txs)==2 and backing(s)==now and s.node.head()==s.head,'Unexpected writes')
    print(json.dumps(dict(gas=number(receipt['gasUsed']),events=len(expected),first=first,last=last,
                          changed=changed,refusals=refusals,scope=release['release']),sort_keys=True))


def run(args):
    ctx,_,genesis,_=screen.state(args)
    cut=args.dense/'term1/private-paid384.gz'
    need(sha(cut)==PIN and cut.stat().st_size<16<<20,'Seed digest')
    with gzip.open(cut) as f:
        raw=f.read((64<<20)+1)
    need(len(raw)<64<<20,'Seed size')
    seed=json.loads(raw)
    need(seed['release']['release']==SOURCE and
         seed['release']['compiler_output']==release['compiler_output'],'Seed identity')
    stamp=seed['stamp']
    genesis.update(alloc={k:dict(row,nonce=hex(row['nonce'])) for k,row in seed['accounts'].items()},
                   timestamp=hex(stamp),baseFeePerGas='0x7')
    args.output.mkdir(exist_ok=False,parents=True)
    initial=args.output/'private-genesis.json'
    record(initial,genesis)
    with screen.lab.Lab(args.anvil,initial,args.output/'node',stamp) as child:
        s=Tape.__new__(Tape)
        s.node,s.folder,s.a,s.ids=child,args.output,ctx['contracts'],ctx['ids']
        s.accounts,s.book,s.state=seed['accounts'],seed['book'],{}
        s.stamp,s.until,s.head,s.txs,s.blocks=stamp,stamp+300,child.head(),[],[]
        s.legs=0,number(s.a['zzz'])
        s.gov,s.other=address(s.one('access','governance()')),ctx['extra']['entrant']
        s.advance_to(stamp+1)
        need(s.gov!=s.other and s.one('migration','exitPhase()')==3 and
             calculate(s)[0]==s.book['due'] and s.book['paid']==list(range(1,385)), 'Seed ledger')
        for who in [s.gov,s.other]:
            need(child.call('eth_getCode',who,'latest')=='0x','Expected direct wallet')
            child.call('anvil_impersonateAccount',who)
        s.allowed={s.a['migration']:{tool['SELECTOR']},s.a['nft']:{selector(proof['SIGNATURE'])}}
        exercise(s)


if __name__=='__main__':
    parser=screen.parser()
    parser.add_argument('--dense',type=Path,required=True)
    run(parser.parse_args())
