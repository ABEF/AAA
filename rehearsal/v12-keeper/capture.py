"""Capture synthetic read responses from an already populated guarded V12 graph.

Only the isolated validator uses actual deployed-code bytes. For POSIX replay,
emit call keys, getter results and synthetic addresses. Never export private
runtime binaries, genesis, live configuration, real state or a signer.
"""
import contextlib
import hashlib
import io
import json
from pathlib import Path
import sys
import time
from types import SimpleNamespace
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT/'rehearsal/v12-ops-review'),str(ROOT)]
import receipts
from graph import monitor, screen, check, rebalance_confirmation
from keeper import health, v12_profile


def sha(b):
    return hashlib.sha256(b).hexdigest()


def write(path, data):
    raw = json.dumps(data, sort_keys=True, separators=(',',':'), allow_nan=False).encode()
    with path.open('xb') as f:
        f.write(raw)
    return sha(raw)


class Capture:
    """Hold the EVM at the exact authenticated anchor. Confirmation depth is synthetic."""
    def __init__(self,node,header,sender):
        self.node,self.header,self.sender = node,header,sender
        self.responses = {}
        self.codes = set()
        self.count = 0

    def call(self,method,params=None):
        self.count += 1
        check(self.count <= 2000,'Unexpected request volume')
        if method=='eth_chainId':
            return 4663
        if method=='eth_gasPrice':
            return '0x7'
        if method=='eth_getTransactionCount':
            check(params[0]==self.sender and params[1] in ('pending','latest'),'Unexpected nonce request')
            return '0x0'  # Fresh test identity. No signing.
        if method=='eth_getBlockByNumber':
            tag,full=params
            check(not full and tag in ('latest','0x6f','0x64'),'Unknown header')
            return dict(number='0x64' if tag=='0x64' else '0x6f',
                        hash=self.header['hash'],timestamp=self.header['timestamp'],
                        gasLimit=self.header['gasLimit'],baseFeePerGas='0x7')
        if method=='eth_estimateGas':
            check(len(params)==1, 'Gas request parameters')
            params=[params[0],'latest']
        check(method in ('eth_getCode','eth_call','eth_estimateGas','eth_getBalance')
              and params[1] in ('latest','0x6f','0x64',
                   dict(blockHash=self.header['hash'],requireCanonical=True)), 'Unexpected request')
        item = params[0]
        if method=='eth_getCode':
            self.codes.add(item)
            return self.node.call(method,item,'latest')
        if method=='eth_getBalance':
            check(item==self.sender,'Unknown balance')
            return self.node.call(method,item,'latest')
        if 'from' in item:
            check(item['from']==self.sender and int(item['gas'],16)<=24_000_000,'Unbounded simulation')
        result = self.node.call(method,item,'latest')
        key = sha(receipts.encoded([method,item]))
        check(self.responses.setdefault(key,result)==result,'Unstable response')
        return result

    def eth_call(self,to,data,sender=None,block='latest'):
        item = dict(to=to,data=data)
        if sender:
            item['from'] = sender
        return self.call('eth_call',[item,block])


def capture(args):
    out=args.output.resolve()
    out.mkdir(exist_ok=False)
    ctx,info,_,node = screen.restart(args,out)
    cfg,bucket,stamp,cost,data,logs = receipts.setup(args)
    cfg.update(keeper_release=12, rpc_urls=['http://127.0.0.1:1'],
               receipt_fee_policy='included',submission_fee_profile=2,
               max_gas_limit=24_000_000, max_gas_price_wei=9,
               max_transaction_cost_wei=216_000_000,max_daily_cost_wei=864_000_000)
    with node as local:
        actor,expected_bucket,_ = screen.verify(local,ctx,info)
        header=local.head()
        check((actor,expected_bucket)==(cfg['sender'],bucket) and int(header['timestamp'],16)==stamp,
              'Unexpected source identity')
        rpc=Capture(local,header,actor)
        clock = SimpleNamespace(time=lambda:stamp,monotonic=time.monotonic)
        messages=io.StringIO()
        with patch.object(monitor,'time',clock), patch.object(health,'time',clock), \
             patch.object(rebalance_confirmation,'time',clock), contextlib.redirect_stdout(messages):
            bootstrap=monitor.Keeper(cfg,rpc=rpc,initialize_v12=True)
            bootstrap.initialize_state()
            worker=monitor.Keeper(cfg,rpc=rpc)
            ok=worker.run_cycle()
        view=json.loads(Path(cfg['health_path']).read_bytes())
        if not ok:
            print('Cycle',view.get('status'),[json.loads(x).get('event') for x in messages.getvalue().splitlines()])
        check(ok and view['status']=='dry_run_v2' and view['live'] is False
              and not worker.state['pending'] and worker.state['next_nonce']==0,'Unsigned cycle')
        simulated=[r['action'] for r in map(json.loads,messages.getvalue().splitlines())
                   if r['event']=='dry_run']
        check(simulated==['compound:'+str(bucket),'harvest:'+str(bucket)] and
              view['source_files_sha256']==v12_profile.source_hashes() and
              view['v12_identity']==worker.state['v12_identity']==v12_profile.keeper_identity(cfg),
              'Release or dry-run actions differ')
        check(local.head()==header and not local.reconstruct,'Graph drift')
        check(set(cfg['contracts'].values())<=rpc.codes,'Code coverage')
        # No raw config, journal, signer, runtime or provider transport leaves this process.
        fixture=dict(contracts=cfg['contracts'],sender=actor,stamp=stamp,bucket=bucket,
                     responses=rpc.responses,calldata=data,logs=logs,padded=cost['padded'],
                     used=cost['trace_gas'],block_gas=header['gasLimit'])
        pin=write(out/'fixture.json',fixture)
        result=dict(scope='guarded V12 actual code, simulated head depth, nonce and clock',
                    source_anchor=header['hash'],state_root=header['stateRoot'],
                    source_count=len(v12_profile.SOURCE_FILES),
                    source_set_sha256=sha(receipts.encoded(view['source_files_sha256'])),
                    simulations=[s.split(':')[0] for s in simulated],
                    keeper_identity=worker.state['v12_identity'],fixture_sha256=pin,
                    calls=rpc.count,distinct_calls=len(rpc.responses),code_addresses=len(rpc.codes),
                    status=view['status'],gas_state=view['gas_review']['state'],
                    submitted=0,live=False,production_approved=False)
        write(out/'capture.json',result)
        print(json.dumps(result,sort_keys=True))


if __name__=='__main__':
    cli=screen.parser()
    cli.add_argument('--capture',type=Path,required=True)
    capture(cli.parse_args())
