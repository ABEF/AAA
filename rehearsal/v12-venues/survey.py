"""Fixed-host read-only Robinhood market survey. No sender, config, keys or mutation."""
import argparse
import json
from pathlib import Path
import re
import sys
import time
import urllib.request
import urllib.error

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
sys.path.insert(0,str(ROOT/'rehearsal/v12-history'))
from capture import (CORE, GENESIS, HOSTS, POOL, OBSERVER, TOPICS, ZZZ, Redirect,
                     digest, need, raw, unhex, unique)
from zzz_ops.abi import keccak256
from zzz_ops.tick_math import validate_slot0

FOLDER = ROOT/'evidence/v12-venues-20261214'
END = 137590000
BLOCK = '0xe1a6217c426b1317915546e13f64a3ea83fe16637bd08638eccc9998437dd5f4'
VIEW = '0xf3334192d15450cdd385c8b70e03f9a6bd9e673b'
QUOTER = '0x8dc178efb8111bb0973dd9d722ebeff267c98f94'
ZERO = '0x'+'0'*40
PINS = {
    CORE: 'bd3881180b547f5fe817545743cfb4343e96b1bc6640dcd70c106b0066e95626',
    VIEW: '7d9c591e0956fd89d98feb4ffcfe8bf1f7a62bd485edd979fa21d104b49878a6',
    QUOTER: 'd707b1da8cb165e5ea35a3b4450d971eb562ec171e23492aa117036b78a868f6',
    ZZZ: '3d5ba33c3a94f655c16348011ff2c72f6ce8085239454ce4a6c4bf284e84a597'
}
INIT = [TOPICS['init'],None,'0x'+'0'*64,'0x'+'0'*24+ZZZ[2:]]
SIZE = 2*1024**2
BATCH = 12


def word(i):
    if isinstance(i,str):
        i=int(i,16)
    return (i%(1<<256)).to_bytes(32,'big')


def signed(n,bits):
    v=n-(1<<256) if n>=1<<255 else n
    need(-(1<<(bits-1))<=v<1<<(bits-1),'ABI int range')
    return v


def parse(data,n):
    unhex(data,32*n)
    return [int(data[i:i+64],16) for i in range(2,len(data),64)]


def call(to,signature,*args):
    data=keccak256(signature.encode())[:4]+b''.join(map(word,args))
    return 'eth_call',[dict(to=to,data='0x'+data.hex(),gas=hex(500000)),hex(END)]


def save(path,data):
    with path.open('xb') as f:
        f.write(raw(data)+b'\n')


def load(path):
    need(path.stat().st_size<=SIZE,'Input size')
    return json.loads(path.read_bytes(),object_pairs_hook=unique)


class RangeLimit(ValueError):
    pass


class Public:
    def __init__(self,archive=()):
        self.posts=self.count=self.total=0
        self.archive=frozenset(archive)
        self.until=time.monotonic()+540
        self.http=urllib.request.build_opener(Redirect)

    def send(self,h,calls,*,quote=False):
        for delay in (.65,5,14):
            time.sleep(delay)
            try:
                return self._send(h,calls,quote)
            except urllib.error.HTTPError as error:
                if delay==14 or error.code not in (429,502,503,504):
                    raise
            except TimeoutError:
                if delay==14:
                    raise

    def _send(self,h,calls,quote):
        batch=[]
        for i,(method,params) in enumerate(calls):
            need(method in ('eth_chainId','eth_getBlockByNumber','eth_getCode','eth_call','eth_getLogs'),
                 'Read only')
            if method=='eth_call':
                pinned=(isinstance(params[1],dict) and set(params[1])=={'blockHash','requireCanonical'}
                        and params[1]['blockHash'] in self.archive and params[1]['requireCanonical'] is True
                        and params[0]['to']==VIEW)
                need(params[0]['to'] in (VIEW,QUOTER,ZZZ) and (params[1]==hex(END) or pinned)
                     and set(params[0])=={'to','data','gas'} and params[0]['gas']==hex(500000),
                     'Unreviewed call')
            batch.append(dict(id=i+1,jsonrpc='2.0',method=method,params=params))
        self.posts+=1
        self.count+=len(calls)
        need(h in HOSTS and 1<=len(calls)<=BATCH and self.posts<=180 and self.count<=950
             and time.monotonic()<self.until,'Transport bound')
        req=urllib.request.Request(h,raw(batch if len(batch)>1 else batch[0]),
                                   {'User-Agent':'PoPL-venue/1.0','Content-Type':'application/json'})
        with self.http.open(req,timeout=22) as response:
            data=response.read(SIZE+1)
        self.total+=len(data)
        need(self.total<=24*1024**2,'Total response size')
        if len(data)>SIZE and len(calls)==1 and calls[0][0]=='eth_getLogs':
            raise RangeLimit('Split oversized log response')
        need(len(data)<=SIZE,'Response size')
        result=json.loads(data,object_pairs_hook=unique)
        if len(batch)==1:
            result=[result]
        need(type(result) is list and len(result)==len(batch),'Incomplete batch')
        answers={}
        for item in result:
            ix=item['id']
            need(type(ix) is int and 1<=ix<=len(batch) and ix not in answers
                 and item['jsonrpc']=='2.0','Mismatched reply')
            if 'error' in item:
                code=item['error']['code']
                if calls[ix-1][0]=='eth_getLogs' and code in (-32000,-32005,-32602):
                    raise RangeLimit(str(code))
                need(quote and calls[ix-1][0]=='eth_call' and calls[ix-1][1][0]['to']==QUOTER
                     and 'result' not in item and code in (3,-32000,-32603),'RPC error '+str(code))
                payload=item['error'].get('data')
                answers[ix]=dict(error=code)
                if isinstance(payload,str) and re.fullmatch('0x[0-9a-f]{0,512}',payload):
                    answers[ix]['revert']=payload
            else:
                need(set(item)=={'id','jsonrpc','result'} and item['result'] is not None,'Missing result')
                answers[ix]=item['result']
        return [answers[i] for i in range(1,len(batch)+1)]

    def many(self,h,calls,**options):
        return [v for i in range(0,len(calls),BATCH) for v in self.send(h,calls[i:i+BATCH],**options)]

    def both(self,calls):
        left,right=[self.many(h,calls) for h in HOSTS]
        need(left==right,'Provider mismatch')
        return left

    def verify(self,code=False):
        for h in HOSTS:
            chain,zero,end=self.send(h,[('eth_chainId',[]),('eth_getBlockByNumber',['0x0',False]),
                                       ('eth_getBlockByNumber',[hex(END),False])])
            need(chain==hex(4663) and zero['number']=='0x0' and zero['hash']==GENESIS
                 and end['hash']==BLOCK and end['number']==hex(END)
                 and unhex(end['timestamp'])==1797223189,'Chain identity')
        if code:
            codes=self.both([('eth_getCode',[k,hex(END)]) for k in PINS]+[call(ZZZ,'decimals()')])
            need(parse(codes[-1],1)==[18],'ZZZ scale')
            for (addr,pin),body in zip(PINS.items(),codes[:-1],strict=True):
                need(body.startswith('0x') and keccak256(bytes.fromhex(body[2:])).hex()==pin,
                     'Runtime identity '+addr)

    def logs(self,low,high,topics,decode,depth=0):
        pair=[]
        try:
            for h in HOSTS:
                params=dict(address=CORE,topics=topics,fromBlock=hex(low),toBlock=hex(high))
                logs=self.send(h,[('eth_getLogs',[params])])[0]
                need(type(logs) is list and len(logs)<10000,'Log bound')
                records=[]
                prev=None
                for item in logs:
                    at=(unhex(item['blockNumber']),unhex(item['logIndex']))
                    need(low<=at[0]<=high and (not prev or at>prev) and item['address']==CORE and
                         item['removed'] is False,'Unexpected order, scope or removed log')
                    prev=at
                    for digest32 in [item['blockHash'],item['transactionHash'],*item['topics']]:
                        unhex(digest32,32)
                    records.append((decode(item,at),item['transactionHash'],item['blockHash']))
                pair.append(records)
        except RangeLimit:
            need(depth<5 and low<high,'Refused log range')
            mid=(low+high)//2
            return self.logs(low,mid,topics,decode,depth+1)+self.logs(mid+1,high,topics,decode,depth+1)
        need(pair[0]==pair[1],'Event mismatch')
        return [r[0] for r in pair[0]]


def init_event(item,at):
    topics=item['topics']
    need(len(topics)==4 and topics[0]==INIT[0] and topics[2:]==INIT[2:],'Wrong key')
    fee,spacing,hook,p,t=parse(item['data'],5)
    need(0<spacing<=32767 and hook<1<<160 and (fee<=1000000 or fee==8388608),'Bad key')
    tick=signed(t,24)
    validate_slot0(p,tick,0,fee if fee<=1000000 else 0)
    key=b''.join(map(word,[ZERO,ZZZ,fee,spacing,hook]))
    need('0x'+keccak256(key).hex()==topics[1],'Pool ID mismatch')
    return dict(block=at[0],index=at[1],id=topics[1],fee=fee,spacing=spacing,hook=f'0x{hook:040x}')


def inventory(q,out,reuse):
    q.verify(True)
    rows=[]
    for lo in range(0,END+1,10_000_000):
        hi=min(END,lo+9_999_999)
        name=f'pool-{lo}.json'
        if reuse and (reuse/name).is_file():
            piece=load(reuse/name)
            need(piece['anchor']==BLOCK and (lo,hi)==(piece['low'],piece['high']) and
                 piece['digest']==digest(piece['rows']),'Cached inventory mismatch')
        else:
            group=q.logs(lo,hi,INIT,init_event)
            piece=dict(anchor=BLOCK,low=lo,high=hi,rows=group,digest=digest(group))
        save(out/name,piece)
        rows+=piece['rows']
        print('Through',hi,'pools',len(rows),'POST',q.posts,flush=True)
    ids=[p['id'] for p in rows]
    need(len(set(ids))==len(ids) and {POOL,OBSERVER}<=set(ids),'Pool inventory')
    calls=[]
    for key in ids:
        calls.extend([call(VIEW,'getSlot0(bytes32)',key),call(VIEW,'getLiquidity(bytes32)',key)])
    states=q.both(calls)
    for i,pool in enumerate(rows):
        p,t,protocol,lp=parse(states[i*2],4)
        tick=signed(t,24)
        validate_slot0(p,tick,protocol,lp,expected_fee=pool['fee'] if pool['fee']<=1000000 else None)
        L=parse(states[2*i+1],1)[0]
        need(L<1<<128,'Liquidity')
        pool.update(sqrt_x96=p,tick=tick,protocol_fee=protocol,lp_fee=lp,liquidity=L)
    q.verify()
    save(out/'POOLS.json',dict(chain=4663,block=END,hash=BLOCK,runtimes=PINS,pools=rows))
    print(len(rows),'pools verified at',END,q.posts,q.count)


if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('--output',required=True)
    cli.add_argument('--reuse')
    args=cli.parse_args()
    for path in (args.output,args.reuse):
        need(path is None or re.fullmatch('cache-serial-v12-venues-[0-9]{1,3}',path),'Fresh project cache only')
    out=ROOT/args.output
    out.mkdir(exist_ok=False)
    inventory(Public(),out,ROOT/args.reuse if args.reuse else None)
