"""Loopback, no keys. The only state changes are fixed local workload prerequisites."""
import argparse
import hashlib
import gzip
import io
from http.client import HTTPConnection
import json
from pathlib import Path
import socket
import subprocess
import sys
import time

sys.path.insert(0,str(Path(__file__).resolve().parent))
import seed
from fixture import (ANVIL, ADDR, BUILD, Local, PLAN, checked, listener, record, load,
                     need, number, verify_code, CAP)
from measure import digest, LIVE, selector
from maintenance import data

FIRST = '413a2be75c98ffd994b7dbdf0cf2d1326735092a58e1a8b5c9064faccfd60626'
FINAL_TIME = 1796866085


def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()


class Lab(Local):
    """Reuse the guarded probe's PID, RPC, response and time bounds for a distinct genesis."""
    def __init__(self, binary, genesis, folder, timestamp, capture=False):
        super().__init__(binary.resolve(),genesis.resolve(),folder.resolve(),timestamp,reconstruct=True)
        self.capture = capture
        self.genesis = None

    def call(self, method, *params):
        if method=='anvil_dumpState':
            need(not params and not self.capture and self.head()['number']=='0x0',
                 'Only the initial empty block can be exported')
            from fixture import READS
            READS.add(method)
            try:
                return super().call(method)
            finally:
                READS.remove(method)
        return super().call(method,*params)

    def __enter__(self):
        checked(self.binary,ANVIL)
        self.folder.mkdir(exist_ok=False)
        with socket.socket() as reserve:
            reserve.bind((ADDR,0))
            self.port=reserve.getsockname()[1]
        args=[str(self.binary),'--init',str(self.snapshot),'--host',ADDR,'--port',str(self.port),
              '--accounts','0','--silent','--gas-limit',str(CAP),'--chain-id','4663','--hardfork','cancun']
        if self.capture:
            args[1]='--load-state'
            args += ['--timestamp',str(self.timestamp)]
            args += ['--dump-state',str(self.folder/'private.json'),'--state-interval','25']
        self.child = subprocess.Popen(args,cwd=self.folder,env=BUILD['execution_environment'](self.binary),
                          stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,
                          creationflags=subprocess.CREATE_NO_WINDOW)
        self.conn = HTTPConnection(ADDR,self.port,timeout=45)
        try:
            self.deadline=time.monotonic()+660
            until=time.monotonic()+55
            while not listener(self.port,self.child.pid):
                need(self.child.poll() is None and time.monotonic()<until,'No owned listener')
                time.sleep(.15)
            self.identity()
            return self
        except BaseException:
            self.__exit__()
            raise

    def identity(self):
        block=self.call('eth_getBlockByNumber','0x0',False)
        need(number(self.call('eth_chainId'))==4663 and number(block['timestamp'])==self.timestamp and
             number(block['gasLimit'])==CAP,'Synthetic genesis')
        if self.genesis is None:
            need(self.head()==block,'Nonempty chain')
            self.genesis=block['hash']
        need(self.genesis==block['hash'],'Different synthetic genesis')


def read(local,ctx,k,sig,*args):
    raw=local.call('eth_call',dict(to=ctx['contracts'][k],data=data(sig,*args)),'latest')
    need(len(raw)==66,'One-word getter: '+sig)
    return number(raw)


def identities(local,ctx,pins):
    a=ctx['contracts']
    need(len(pins)==39 and len({a[k] for k in pins})==39,'Expected distinct graph')
    for k,h in pins.items():
        raw=local.call('eth_getCode',a[k],'latest')
        need(digest(bytes.fromhex(raw[2:]))==h,'Changed code: '+k)
    ext=verify_code(local,ctx)
    live=load(seed.HERE.parents[1]/'evidence/v12-guard-dependencies-20261213/PINAX.json', LIVE)
    for k,role in dict(positions='position_manager',core='pool_manager',state='state_view',
                       permit2='permit2',zzz='zzz').items():
        v=live['runtimes'][k]
        need(v['runtime_keccak']==ext[role] and a[role]==v['address'],'Dependency drift')
    for role,signature,want in [('access','isSealed()',1),('access','bootstrap()',0),
                              ('access','paused()',0),('access','protocolPolicy()',number(a['protocol_policy'])),
                              ('protocol_policy','PROTOCOL_POLICY_VERSION()',2),
                              ('protocol_policy','configurationRevision()',0),
                              ('protocol_policy','configurationHash()',number('28f1c15a4a4d364c84941e7040fa3195d438a17366b61ab8fbb9b74db0186f0a')),
                              ('nft','MINT_ARTWORK_PROFILE()',3),('zzz','totalSupply()',10**26)]:
        need(read(local,ctx,role,signature)==want,'Graph getter: '+signature)
    need(read(local,ctx,'nft','artworkOrderHash()')!=0,'Order hash')
    return ext


def jobs(cache):
    # Reuse input bodies only. No constructor, configuration of randomness,
    # reveal, or seal may be submitted. Fixed-artwork mints assign traits directly.
    rows=load(cache/'population-002/setup-transactions.json',FIRST)
    need(len(rows)==440,'Workload')
    for i in [*range(2,105),*range(145,154),*range(155,282,2),*range(282,440)]:
        yield 'population',i,seed.INITIAL_TIME+1+i*3//4,rows[i]['submitted']
    plan=load(cache/'RECONSTRUCTION_PLAN_PRIVATE.json',PLAN)
    for step in plan['actions']:
        if step['kind']=='transaction':
            yield 'market',step['number'],step['timestamp'],step['row']['submitted']


def submit(local,tx,stamp):
    need(tx.get('to') and number(tx['to']) and tx['data'][:10]!=selector('seal()')
         and number(tx['gas'])<=CAP,'Non-creation setup only')
    local.call('evm_setNextBlockTimestamp',stamp)
    txid=local.call('eth_sendTransaction',tx)
    for _ in range(60):
        receipt=local.call('eth_getTransactionReceipt',txid)
        if receipt:
            break
        time.sleep(.05)
    need(receipt and receipt['transactionHash']==txid and not receipt.get('contractAddress'),
         'Setup receipt')
    return receipt


def capture(local, folder, end):
    # The CLI dump is private. Keep only the account projection for further
    # simulations. Never reinterpret it as a block history or a backup.
    until=time.monotonic()+75
    p=local.folder/'private.json'
    while time.monotonic()<until:
        if p.exists():
            with p.open('rb') as f:
                part=f.read(32<<20)
            i=part.find(b'],"transactions":')
            if i>0:
                obj=json.loads(part[:i+1]+b'}')
                if obj['best_block_number']==number(end['number']):
                    last,=[r['header'] for r in obj['blocks'] if r['header']['number']==end['number']]
                    need(last['stateRoot']==end['stateRoot'] and local.head()==end,'Capture head')
                    dest=folder/'private-accounts.json'
                    record(dest,obj['accounts'])
                    return sha(dest)
        time.sleep(2)
    raise ValueError('No matching final dump')


def populate(args):
    out=args.output.resolve()
    out.mkdir(exist_ok=False)
    ctx=load(args.cache/'population-002/CONTINUATION_CONTEXT.json',seed.CONTEXT)
    base,pins=seed.seed(args,ctx)
    path=out/'private-genesis.json'
    record(path,base)
    work=list(jobs(args.cache))
    actors={row['from'] for _,_,_,row in work}
    need(len(work)==1320 and len(actors)==2 and all(r['to'] for _,_,_,r in work),'Limited setup')
    # Anvil disallows --init with --dump-state. Export only the empty
    # genesis under the same bounded RPC policy, then verify its hash.
    initial=out/'private-start.json'
    with Lab(args.anvil,path,out/'empty',seed.INITIAL_TIME) as preload:
        start=preload.genesis
        blob=bytes.fromhex(preload.call('anvil_dumpState')[2:])
        with gzip.GzipFile(fileobj=io.BytesIO(blob)) as stream:
            raw=stream.read((8<<20)+1)
        need(len(raw)<=8<<20 and len(json.loads(raw)['accounts'])==120, 'Empty genesis bounds')
        with initial.open('xb') as f:
            f.write(raw)
    with Lab(args.anvil,initial,out/'node',seed.INITIAL_TIME,True) as local:
        need(local.genesis==start,'Loaded genesis mismatch')
        ext=identities(local,ctx,pins)
        need(read(local,ctx,'nft','mintedCount()')==read(local,ctx,'membership','totalEligible()')==0,'Empty population')
        need(read(local,ctx,'protocol_policy','entryFingerprint()')==number(work[103][3]['data'][-64:]),
             'Entry policy')
        for sender in actors:
            need(local.call('eth_getCode',sender,'latest')=='0x','Fixture sender')
            local.call('anvil_impersonateAccount',sender)
        record(out/'private-intent.json',dict(inputs=[FIRST,PLAN],local_pid=local.child.pid,
                  count=len(work),new_genesis=local.genesis,never_resend=True))
        with (out/'private-progress.jsonl').open('x') as trail:
            for n,(stage,index,stamp,src) in enumerate(work,1):
                # Sender nonces differ because excluded steps never happened here.
                tx={k:v for k,v in src.items() if k!='nonce'}
                if index==1364:
                    bucket=read(local,ctx,'vault','bucketAt(uint256)',0)
                    need(stamp-work[103][2]==43200-44 and
                         read(local,ctx,'strategy','needsRebalance(uint256)',bucket)==0,
                         'Expected original cooldown')
                if 1364<=index<1506:
                    # Wait past actual eligibility without changing the configured
                    # interval, transaction deadlines or source round values.
                    stamp+=60
                result=submit(local,tx,stamp)
                trail.write(json.dumps([stage,index,result['transactionHash'],result['status'],
                                        result['gasUsed']])+'\n')
                trail.flush()
                need(number(result['status'])==1,f'Setup refused: {stage} {index}, gas {number(result["gasUsed"])}')
                if n in (103,111,176,334,1167,1320) or n%200==0:
                    print('Verified local calls',n, 'minted',read(local,ctx,'nft','mintedCount()'),
                          'active',read(local,ctx,'membership','totalEligible()'), flush=True)
        end=local.head()
        local.identity()
        need(number(end['number'])==len(work) and number(end['timestamp'])==FINAL_TIME and
             read(local,ctx,'nft','mintedCount()')==1000 and
             read(local,ctx,'membership','totalEligible()')==read(local,ctx,'royalties','activationCount()')==999
             and identities(local,ctx,pins)==ext,'Final graph')
        h=capture(local,out,end)
        record(out/'population.json',dict(genesis=local.genesis, genesis_sha256=sha(path),state_root=end['stateRoot'],
               timestamp=FINAL_TIME,accounts_sha256=h,local_calls=len(work),mint_calls=101,activations=999,
               guarded_market_delay_seconds=60, runtime_keccak=pins,external=ext,production_approved=False,seal_calls=0,deployment=False))
        print('Isolated population captured',flush=True)


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    seed.inputs(cli)
    populate(cli.parse_args())
