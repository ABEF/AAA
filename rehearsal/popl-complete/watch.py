"""Production metadata discovery over pinned graph projections. No signer or live journal."""
from pathlib import Path
import copy
import json
import sys
import time
from collections import Counter
from types import SimpleNamespace
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'popl-dense'))
from dense import restore,project_at,screen,need,number,record,sha,cli,release
from four import digest,address,hash_rows
from keeper import monitor
from zzz_ops.abi import calldata
from zzz_ops.rpc import RpcError

SEEDS={
 'active':('mass1/private-b3-246.gz','4b0bb1c03ce7fb0a2d2e1fa27edf29b7e6d7c28536a5a7078bc14863bca0cb80'),
 'before':('mass1/private-b3-227.gz','c5f702c1636a70882d723936ec98fc5cb654b860fcf46b9e2a428a9c18b161fe'),
 'returned':('term1/private-paid384.gz','925487fb1a79c73e9a092ff069b4442cab9dffe6b4d9d101946b50dd99c146d1')
}


class Read:
    """One stable synthetic header per local projection. Pin reads to its exact local state."""
    def __init__(self,s):
        self.s=s
        self.n=0
        self.heads={}
        self.fail=False
        self.anchor()

    def anchor(self):
        self.n+=1
        self.state=self.s.state
        self.heads[self.n]=dict(number=hex(self.n),timestamp=hex(self.s.stamp),
            hash=digest((self.s.head['hash']+':'+str(self.n)+':'+hash_rows(self.state)).encode()))

    def call(self,method,params):
        s=self.s
        need(self.state is s.state,'Mixed projection')
        if method=='eth_getBlockByNumber':
            return self.heads[self.n if params[0]=='latest' else number(params[0])]
        tx,block=params
        need(block==hex(self.n),'Wrong observation')
        if method=='eth_getCode':return s.node.call(method,tx,'latest')
        need(method=='eth_call','Metadata view only')
        if self.fail:
            self.fail-=1
            if not self.fail:raise RpcError('Injected loss of provider')
        return s.call(method,tx)


class Observer(monitor.Keeper):
    def __init__(self,rpc,previous):
        self.rpc,self.chain,self.confirmations,self.live=rpc,4663,1,False
        s=rpc.s
        self.accounting_version=7
        self.contracts={k:s.a[k] for k in ('nft','vault','access')}
        renderer=address(s.one('nft','metadataRenderer()'))
        code=lambda a:digest(bytes.fromhex(s.accounts[a]['code'][2:]))
        self.config=dict(metadata_refresh=dict(enabled=True,lifecycle_version=2,nft=s.a['nft'],renderer=renderer,
                          renderer_code_hash=code(renderer),max_per_cycle=50,max_refresh_batch=50),
                         code_hashes=dict(nft=code(s.a['nft'])))
        self.state=json.loads(json.dumps(previous))
        self._configure_metadata()
        self._metadata_code_hash(rpc.n)
        self.saved=copy.deepcopy(self.state)
        self.requests=[]

    def save(self):
        self.saved=copy.deepcopy(self.state)

    def poll(self):
        with patch.object(monitor,'time',SimpleNamespace(time=lambda:self.rpc.s.stamp,monotonic=time.monotonic)):
            return self._refresh_metadata()

    def submit(self,role,sig,interval,key,*,metadata_observation):
        s=self.rpc.s
        lo,hi=interval
        need(role=='nft' and sig=='refreshMetadataRange(uint256,uint256)' and
             1<=lo<=hi<=1000 and hi-lo<50 and not self.state.get('pending'),'Request outside scope')
        tx=s.tx(s.other,role,sig,lo,hi)
        tr=s.trace(tx)
        need(not tr.get('error') and s.events(tr,role,'MetadataUpdate(uint256)')==
             [[t] for t in s.ids[lo-1:hi]],'Refresh events differ')
        self.requests.append([lo,hi,number(tr['gasUsed'])])
        self.state['pending']=dict(key=key,to=tx['to'],value=0,data=tx['data'],metadata_observation=metadata_observation)
        self.save()
        return True

    def confirm(self):
        # Exercise the actual metadata receipt logic separately from signing and receipt transport.
        n=self.rpc.n
        checkpoint=self._confirm_metadata(self.state['pending'],n,self.rpc.heads[n]['hash'],n)
        self.state['metadata_refresh']['notified']=checkpoint
        del self.state['pending']
        self.save()

    @property
    def rows(self):return self.state['metadata_refresh']['notified']


def full(args):
    path,pin=SEEDS[args.stage]
    seed=restore(args.prefix/path,pin)
    with project_at(args,seed,args.stage) as s:
        rpc=Read(s)
        prior={}
        if args.stage=='returned':
            prior=screen.load(args.output.parent/'active01/private-state.json',
                  '09a7939fff052b755422f808886497c6d276db0b5c200f508f0bd4a63377d2fd')
            rpc.n=1
            rpc.anchor()
        k=Observer(rpc,prior)
        calls=[]
        first=k.state['metadata_refresh']['cursor']
        for index in range(20):
            start=(first-1+50*index)%1000+1
            need(k.poll() and k.requests[-1][:2]==[start,start+49],'Missed ordinal')
            calls.append(k.requests[-1])
            if index==9:
                k=Observer(rpc,k.saved)
                need(not k.poll() and sum(row['notification_number']==rpc.n for row in k.rows.values())==450,'Premature checkpoint')
            k.confirm()
            need(sum(row['notification_number']==rpc.n for row in k.rows.values())==50*(index+1),'Incomplete batch')
            if index%5==4:print('Notified',50*(index+1),'calls',s.node.calls,flush=True)
        expected=4 if args.stage=='returned' else None
        for n,t in enumerate(s.ids,1):
            row=k.rows[str(n)]
            need(row['token_id']==str(t) and row['traits_ready'] and row['available'] and
                 (row['stage']==expected if expected else row['stage'] in (1,2,3)),'Bad lifecycle at '+str(n))
        need(k.state['metadata_refresh']['cursor']==first and not k.poll(),'Unchanged replay')
        counts=Counter(r['stage'] for r in k.rows.values())
        record(args.output/'checked.json',dict(graph=pin,source=release,coverage=len(k.rows),stages=counts,
               pages=calls,requests=s.node.calls,records_sha256=hash_rows(k.rows)))
        record(args.output/'private-state.json',k.saved)
        print('Checked',counts,sha(args.output/'checked.json'),flush=True)


if __name__=='__main__':
    parser=screen.parser()
    parser.add_argument('--prefix',type=Path,required=True)
    parser.add_argument('--stage',choices=['active','returned'],required=True)
    args=parser.parse_args()
    args.output.mkdir(exist_ok=False)
    full(args)
