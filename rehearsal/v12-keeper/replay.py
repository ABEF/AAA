"""Read-only loopback responses and local alert acknowledgements for the V12 POSIX lab."""
from collections import Counter
import datetime as dt
import hashlib
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import threading
import time

from zzz_ops.abi import keccak256
from keeper import v12_profile


def need(ok, label):
    if not ok:
        raise ValueError(label)


def encode(x):
    return json.dumps(x, sort_keys=True, separators=(',',':'), allow_nan=False).encode()


def sha(b):
    return hashlib.sha256(b).hexdigest()


def marker(part):
    return '0x'+sha(part.encode())


def day(stamp):
    return dt.datetime.fromtimestamp(stamp,dt.timezone.utc).date().isoformat()


class Loopback(HTTPServer):
    """No upstream. A request outside the bounded read fixture fails the rehearsal."""
    def __init__(self, dataset):
        super().__init__(('127.0.0.1',0), Handler)
        self.url = 'http://127.0.0.1:'+str(self.server_port)
        self.fixture = dataset
        self.mode = 'cold'
        self.calls = Counter()
        self.errors = 0
        self.events = []
        self.interrupted = threading.Event()
        self.done = threading.Event()
        self.resume = threading.Event()
        self.ack = False
        self.stamp = int(time.time())-11  # simulated included block with 11 descendants
        self.codes = {a:'0x60'+format(i+1,'02x')+'00'
                      for i,a in enumerate(sorted(set(dataset['contracts'].values())))}
        self.txhash = marker('keeper test receipt')
        self.included = dict(blockNumber='0x64',blockHash=marker('block'),transactionIndex='0x0')

    def handle_error(self,*unused):
        self.errors += 1

    def config(self):
        f = self.fixture
        contracts = f['contracts']
        hashes = {k:'0x'+keccak256(bytes.fromhex(self.codes[a][2:])).hex() for k,a in contracts.items()}
        hashes['idle_compounding_budget'] = hashes['budget']
        return dict(v12_profile.REQUIRED,chain_id=4663, contracts=contracts,sender=f['sender'],
                    code_hashes=hashes,idle_compounding_budget=contracts['budget'],interval_seconds=240,
                    reviewed_for_live_use=False,confirmations=12,rpc_urls=[self.url],
                    state_path='var/keeper.json',health_path='var/health.json',lock_path='var/keeper.lock',
                    receipt_fee_policy='included',submission_fee_profile=2,max_gas_limit=24_000_000,
                    max_gas_price_wei=9,max_transaction_cost_wei=216_000_000,max_daily_cost_wei=864_000_000,
                    maintenance=dict(harvest=True,harvest_interval_seconds=3600,minimum_liquidity=1,
                        compound=True,compound_idle=True,compound_interval_seconds=3600,
                        compound_thresholds={'0x'+'0'*40:1,contracts['zzz']:1}))

    def pending(self):
        f = self.fixture
        # Generate a new synthetic intent using the authenticated selector
        # and arguments and the lab's own absolute review deadline.
        need(int(f['calldata'][-64:],16)==f['stamp']+300,'fixture deadline')
        return dict(key='compound:'+str(f['bucket']),nonce=3,to=f['contracts']['compounder'],
                    data=f['calldata'][:-64]+format(self.stamp+180,'064x'),
                    value=0,day=day(self.stamp),hash=self.txhash,fee_review=dict(
                        schema=2,gas_limit=f['padded'],max_fee_per_gas=9,l1_fee_allowance_wei=0,
                        maximum_cost_wei=f['padded']*9,receipt_fee_policy='included',
                        execution_fee_model='eip1559_zero_tip'))

    def response(self,method,params):
        self.calls[method] += 1
        need(self.calls.total()<=12000,'RPC budget')
        f = self.fixture
        if method=='eth_chainId':
            need(params==[], 'chain ID')
            return '0x1237'
        if method=='eth_getBlockByNumber':
            tag,full=params
            need(not full and tag in ('latest','0x6f','0x64','0x5a'),'header parameters')
            n = 111 if tag=='latest' else int(tag,16)
            digest = marker({111:'head',100:'block',90:'prior'}[n])
            if n==100 and self.mode=='reorg':
                digest=marker('orphan')
            return dict(number=hex(n),timestamp=hex(self.stamp+n-100),hash=digest,
                        gasLimit=f['block_gas'],baseFeePerGas='0x7')
        if method in ('eth_getTransactionByHash','eth_getTransactionReceipt'):
            need(params==[self.txhash] and self.mode!='cold','foreign transaction')
            if self.mode=='interrupt':
                need(method=='eth_getTransactionReceipt', 'pending request')
                self.interrupted.set()
                need(self.resume.wait(8),'missing interruption')
                return None
            if self.mode=='pending' or (self.mode=='discovery' and method=='eth_getTransactionReceipt'):
                return None
            fields = {'from':f['sender'],'to':f['contracts']['compounder'],**self.included}
            if method=='eth_getTransactionByHash':
                return dict(fields,type='0x2',hash=self.txhash,chainId='0x1237',nonce='0x3',
                            input='0x00000000' if self.mode=='wrong_input' else self.pending()['data'],
                            value='0x0',gas=hex(f['padded']),
                            maxFeePerGas='0x9',maxPriorityFeePerGas='0x0')
            events=[dict(item,**self.included,transactionHash=self.txhash,logIndex=hex(i))
                    for i,item in enumerate(f['logs'])]
            return dict(fields,transactionHash=self.txhash,gasUsed=hex(f['used']),
                        effectiveGasPrice='0x7',status='0x1',logs=events)
        need(self.mode in ('cold','refresh','drift'), 'work before recovery')
        if method=='eth_getTransactionCount':
            need(params[0]==f['sender'] and params[1] in ('pending','latest'),'nonce')
            return hex({'cold':0,'refresh':4,'drift':5}[self.mode])
        if method=='eth_gasPrice':
            return '0x7'
        if method=='eth_getBalance':
            need(params==[f['sender'],'latest'],'balance')
            return hex(10**18)
        if method=='eth_estimateGas':
            need(len(params)==1,'estimate parameters')
            params=[*params,'latest']
        item,block=params
        need(block in ('latest','0x64','0x6f',*[dict(blockHash=marker(key),requireCanonical=True)
              for key in ('head','block')]),'anchor')
        if method=='eth_getCode':
            return self.codes[item]
        need(method in ('eth_call','eth_estimateGas'),'read methods only')
        if 'from' in item:
            # The lab head is live UTC. Map its exact +180s review to the
            # original guarded simulation. No other calldata can be substituted.
            data=item['data']
            need(self.mode=='cold' and item['from']==f['sender'] and
                 int(data[-64:],16)==self.stamp+11+180 and int(item['gas'],16)<=24_000_000,
                 'unexpected unsigned simulation')
            item=dict(item,data=data[:-64]+format(f['stamp']+180,'064x'))
        return f['responses'][sha(encode([method,item]))]


class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args):
        pass

    def do_POST(self):
        host=self.server
        try:
            self.connection.settimeout(3)
            size=int(self.headers['Content-Length'])
            need(0<size<=65536,'request size')
            obj=json.loads(self.rfile.read(size))
            if self.path=='/alerts':
                need(size<=2048 and len(host.events)<24,'alerts')
                host.events.append(obj['event_id'])
                body=encode(dict(event_id=obj['event_id'],accepted=host.ack))
            else:
                need(self.path=='/' and obj['jsonrpc']=='2.0','RPC path')
                result=host.response(obj['method'],obj['params'])
                if host.mode=='interrupt' and obj['method']=='eth_getTransactionReceipt':
                    host.done.set()
                    return
                body=encode(dict(jsonrpc='2.0',id=obj['id'],result=result))
            self.send_response(200)
        except Exception:
            host.errors+=1
            body=b'{}'
            self.send_response(400)
        self.send_header('Content-Type','application/json')
        self.send_header('Content-Length',str(len(body)))
        self.end_headers()
        self.wfile.write(body)
