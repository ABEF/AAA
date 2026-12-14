"""Bounded public Robinhood history acquisition. No sender, signer, custom URL or state changes."""
import argparse
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import re
import time
import urllib.request
import urllib.error

HOSTS = ('https://robinhood.rpc.pinax.network', 'https://rpc.mainnet.chain.robinhood.com')
GENESIS = '0xaad15f3d702aaea00caf3e9bb56395efe9127bc3b31b24921abf1eee3409305c'
CORE = '0x8366a39cc670b4001a1121b8f6a443a643e40951'
POOL = '0x501122bfd256e408a63bddad901cc19a2512d74b2006f0474a3cf480e94afe1b'
OBSERVER = '0x6538e2c223ed70228114983afecbe5e69fe627e2fafdf367bdd6bdeff2ad391f'
ZZZ = '0x7dbf38976f6d3b9c529e7d9484a71898b409ee6a'
TOPICS = dict(
    init='0xdd466e674ea557f56295e2d0218a125ea4b4f0f6f3307b95f85e6110838d6438',
    swap='0x40e9cecb9f5f1f1c5b9c97dec2917b7ee92e57ba5563708daca94dd84ad7112f',
    modify='0xf208f4912782fd25c7f114ca3723a2d5dd6f3bcc3ac8db5af63baa85f711d5ec',
    protocol='0xe9c42593e71f84403b84352cd168d693e2c9fcd1fdbcc3feb21d92b43e6696f9',
    donate='0x29ef05caaff9404b7cb6d1c0e9bbae9eaa7ab2541feba1a9c4248594c08156cb')
FIRST = 65_181_311
LAST = 137_000_000
MAX = 8*1024*1024
ROOT = Path(__file__).resolve().parents[2]


def need(value, reason):
    if not value:
        raise ValueError(reason)


def raw(obj):
    return json.dumps(obj,separators=(',',':'),sort_keys=True,allow_nan=False).encode()


def digest(obj):
    return sha256(raw(obj)).hexdigest()


def unique(pairs):
    result=dict(pairs)
    need(len(result)==len(pairs),'duplicate key')
    return result


def unhex(x, size=None):
    need(type(x) is str and re.fullmatch('0x[0-9a-f]+',x) and
         (len(x)==size*2+2 if size else len(x)<=18 and hex(int(x,16))==x),'Malformed field')
    return int(x,16)


def event(log, lo, hi, pool=POOL):
    block=unhex(log['blockNumber'])
    topics=log['topics']
    data=log['data']
    need(log['address']==CORE and log['removed'] is False and lo<=block<=hi and
         topics[1]==pool and topics[0] in TOPICS.values(),'Unexpected event')
    kind=next(k for k,v in TOPICS.items() if topics[0]==v)
    need(len(topics)==dict(init=4,swap=3,modify=3,protocol=2,donate=3)[kind],'Topic count')
    for t in (log['blockHash'],log['transactionHash'],*topics):
        unhex(t,32)
    width=dict(init=5,swap=6,modify=4,protocol=1,donate=2)[kind]
    unhex(data,width*32)
    return dict(block=block, time=unhex(log['blockTimestamp']), index=unhex(log['logIndex']),
                tx_index=unhex(log['transactionIndex']), block_hash=log['blockHash'],
                tx_hash=log['transactionHash'], kind=kind, topics=topics,
                words=[int(data[i:i+64],16) for i in range(2,len(data),64)])


def order(rows):
    prev=None
    for r in rows:
        identity=r['block'],r['index']
        if prev is not None:
            need(identity>(prev['block'],prev['index']) and r['time']>=prev['time'],'Order')
            if r['block']==prev['block']:
                need(r['block_hash']==prev['block_hash'] and r['time']==prev['time'] and
                     r['tx_index']>=prev['tx_index'] and
                     (r['tx_index']==prev['tx_index'])==(r['tx_hash']==prev['tx_hash']),'Block identity')
        prev=r


class Redirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args):
        return None


class Query:
    def __init__(self):
        self.n=self.total=0
        self.end=time.monotonic()+360
        self.client=urllib.request.build_opener(Redirect)

    def call(self,host,method,params):
        for delay in (1.2, 8, 24):
            time.sleep(delay)
            try:
                return self._call(host,method,params)
            except urllib.error.HTTPError as error:
                if error.code not in (429,502,503,504) or delay==24:
                    raise
                print('Deferred',HOSTS.index(host),error.code,flush=True)

    def _call(self,host,method,params):
        self.n+=1
        need(self.n<=104 and time.monotonic()<self.end and host in HOSTS and
             method in ('eth_getLogs','eth_getBlockByNumber','eth_chainId'),'Request bounds')
        body=raw(dict(id=self.n,jsonrpc='2.0',method=method,params=params))
        req=urllib.request.Request(host,body,{'Content-Type':'application/json','User-Agent':'PoPL-history/1.0'})
        with self.client.open(req,timeout=18) as res:
            data=res.read(MAX+1)
        self.total+=len(data)
        need(self.total<=96*1024*1024 and len(data)<=MAX,'Response cap')
        r=json.loads(data,object_pairs_hook=unique)
        need(r.get('id')==self.n and r.get('jsonrpc')=='2.0' and 'result' in r and
             'error' not in r,'RPC refusal '+str(r.get('error',{}).get('code')))
        return r['result']

    def header(self,host,height):
        obj=self.call(host,'eth_getBlockByNumber',[hex(height),False])
        need(unhex(obj['number'])==height,'Height')
        unhex(obj['hash'],32)
        return dict(block=height,hash=obj['hash'],time=unhex(obj['timestamp']))

    def capture(self,out,reuse=None):
        out.mkdir(exist_ok=False)
        anchors=[]
        for host in HOSTS:
            need(unhex(self.call(host,'eth_chainId',[]))==4663 and self.header(host,0)['hash']==GENESIS,
                 'Wrong chain')
            anchors.append([self.header(host,i) for i in (FIRST,LAST)])
        need(anchors[0]==anchors[1],'Different anchors')
        (out/'anchors.json').write_bytes(raw(anchors[0]))
        edge=FIRST+23*3_000_000
        samples=[]
        for low in [*range(FIRST,edge,3_000_000),*range(edge,LAST+1,600_000)]:
            high=min(LAST,low+(2_999_999 if low<edge else 599_999))
            if reuse and (reuse/f'{low}.json').is_file():
                need((reuse/'anchors.json').read_bytes()==raw(anchors[0]),'Historical anchors')
                path=reuse/f'{low}.json'
                need(path.stat().st_size<=MAX,'Too large')
                part=json.loads(path.read_bytes(),object_pairs_hook=unique)
                need(part['first']==low and part['last']==high and
                     part['hashes']==[digest(part['rows'])]*2,'Bad historical slice')
                order(part['rows'])
                if part['rows']:
                    samples.append(part['rows'][-1])
                (out/path.name).write_bytes(raw(part))
                continue
            fingerprints=[]
            source=None
            missing=0
            for host in HOSTS:
                logs=self.call(host,'eth_getLogs',[dict(address=CORE,topics=[None,POOL],
                               fromBlock=hex(low),toBlock=hex(high))])
                need(isinstance(logs,list) and len(logs)<10000,'Log cap')
                rows=[event(log,low,high) for log in logs]
                if source is None:
                    source=rows
                    need(all(anchors[0][0]['time']<=r['time']<=anchors[0][1]['time']
                             for r in rows),'Pinax timestamps required')
                else:
                    need(len(rows)==len(source),'Event counts')
                    for a,b in zip(source,rows):
                        if b['time']==0:
                            missing+=1
                            b['time']=a['time']
                order(rows)
                fingerprints.append(digest(rows))
            need(fingerprints[0]==fingerprints[1],'Public history mismatch')
            if rows:
                samples.append(rows[-1])
            (out/f'{low}.json').write_bytes(raw(dict(first=low,last=high,rows=rows,hashes=fingerprints,
                                                    official_missing_times=missing)))
            print(low,high,len(rows),self.n,self.total,flush=True)
        headers=[]
        for r in samples:
            header=self.header(HOSTS[1],r['block'])
            need(header==dict(block=r['block'],time=r['time'],hash=r['block_hash']),'Timestamp')
            headers.append(header)
        for host in HOSTS:
            need(self.header(host,LAST)==anchors[0][-1],'Endpoint head changed')
        (out/'complete.json').write_bytes(raw(dict(anchors=anchors[0],samples=headers,posts=self.n,bytes=self.total,
                                                 captured=datetime.now(timezone.utc).isoformat())))


    def observe(self,out,reuse=None):
        """One secondary market's actual swaps for unqualified price sensitivity only."""
        out.mkdir(exist_ok=False)
        start,stop=65_000_000,108_893_163
        h=HOSTS[0]
        need(unhex(self.call(h,'eth_chainId',[]))==4663 and self.header(h,0)['hash']==GENESIS,
             'Wrong chain')
        anchor=self.header(h,stop)
        total=0
        for low in range(start,stop+1,750_000):
            high=min(stop,low+749_999)
            path=out/f'{low}.json'
            if reuse and (reuse/path.name).is_file():
                item=json.loads((reuse/path.name).read_bytes(),object_pairs_hook=unique)
                need(item['first']==low and item['last']==high and item['pool']==OBSERVER
                     and digest(item['marks'])==item['hash'],'Bad observer cache')
            else:
                logs=self.call(h,'eth_getLogs',[dict(address=CORE,topics=[TOPICS['swap'],OBSERVER],
                               fromBlock=hex(low),toBlock=hex(high))])
                need(isinstance(logs,list) and len(logs)<10000,'Log cap')
                rows=[event(log,low,high,OBSERVER) for log in logs]
                order(rows)
                need(all(r['kind']=='swap' and 0<r['time']<=anchor['time'] and
                         0<r['words'][2]<1<<160 and r['words'][3]<1<<128 for r in rows),
                     'Unexpected observer')
                marks=[[r['block'],r['index'],r['time'],*r['words'][2:4]] for r in rows]
                item=dict(first=low,last=high,pool=OBSERVER,hash=digest(marks),marks=marks)
            total+=len(item['marks'])
            path.write_bytes(raw(item))
            if self.n%8==0:
                print(low,total,self.n,self.total,flush=True)
        need(self.header(h,stop)==anchor,'Observer anchor changed')
        (out/'complete.json').write_bytes(raw(dict(anchor=anchor,count=total,posts=self.n,bytes=self.total,
                                                  captured=datetime.now(timezone.utc).isoformat())))


if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('--output',required=True)
    cli.add_argument('--reuse')
    cli.add_argument('--observe',action='store_true')
    args=cli.parse_args()
    for path in (args.output,args.reuse):
        need(path is None or re.fullmatch(r'cache-serial-zzz-history-[0-9]{1,3}',path),'Invalid project cache')
    method=Query().observe if args.observe else Query().capture
    method(ROOT/args.output,ROOT/args.reuse if args.reuse else None)
