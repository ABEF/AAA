"""One immutable history cut, backed by lab receipts and the final captured account trie."""
import json
from pathlib import Path
import sys
import sqlite3
from contextlib import contextmanager
sys.path.insert(0,str(Path(__file__).resolve().parent))
from dense import captured_with, cli, project_at, need, release, sha, screen, number, record, capsule
from four import digest
from joined import claim_config
from indexer.monitor import Indexer
from frontend_api.service import Projection
from frontend_api.earnings_checkpoint_build import build, BuildBudget, publish_candidate
from zzz_ops.errors import RemoteRPCError
from fixture import RPCError

TAPE='a0cac5c3a8c1ac49c03a0819c763f6ddce86cd1ea960425601b253c364070910'
ACCOUNTS='fb7c73f7b0c140ac38aee18ab258727d0694d5da95f7ad61727a1a228fb9dc4a'
ROLES=('nft','vault','rewards','royalties','handoff','fees','membership')


class Archive:
    # Serve state only for the exact final laboratory block. No fallback to a different cut.
    def __init__(self,s,tape):
        self.s=s
        self.blocks=tape['blocks']
        self.tip=len(self.blocks)-1
        self.logs=[]
        self.receipts={}
        self.bodies={}
        self.calls=0
        for n,b in enumerate(self.blocks):
            need(number(b['number'])==n and (not n or b['parentHash']==self.blocks[n-1]['hash']),'Broken cut')
        for row in tape['txs']:
            receipt=row['receipt']
            tx=receipt['transactionHash']
            b=self.blocks[number(receipt['blockNumber'])]
            need(b['transactions']==[tx] and tx not in self.receipts and receipt['blockHash']==b['hash']
                 and receipt['status']=='0x1','Receipt mismatch')
            self.logs.extend(receipt['logs'])
            self.receipts[tx]=receipt
            self.bodies[tx]=dict(row['tx'],input=row['tx']['data'],hash=tx,blockHash=b['hash'],
                                 blockNumber=b['number'],transactionIndex=receipt['transactionIndex'],
                                 chainId=hex(4663),value=row['tx'].get('value','0x0'))
        need(len(self.receipts)==sum(len(b['transactions']) for b in self.blocks),'Missing receipt')
        # The prebuilt synthetic genesis has ETH already registered with zero backing.
        # Model only that constructor record at the first (empty) anchor. No receipt is invented.
        self.bootstrap=dict(address=s.a['royalties'],blockHash=self.blocks[1]['hash'],blockNumber='0x1',
             logIndex='0x0',transactionIndex='0x0',removed=False,transactionHash='0x'+'b0'*32,
             data='0x'+'0'*64,topics=[digest(b'AssetAdded(address,uint256)'),'0x'+'0'*64])

    def call(self,method,params=None):
        self.calls+=1
        if method=='eth_chainId':return 4663
        if method=='eth_blockNumber':return hex(self.tip)
        if method=='eth_getBlockByNumber':
            tag,full=params
            n=self.tip if tag=='latest' else number(tag)
            need(0<=n<=self.tip and full is False,'Header range')
            return self.blocks[n]
        if method=='eth_getTransactionReceipt':return self.receipts.get(params[0])
        if method=='eth_getTransactionByHash':return self.bodies.get(params[0])
        if method=='eth_getLogs':
            q,=params
            if 'blockHash' in q:
                return [l for l in self.logs if l['blockHash']==q['blockHash'] and l['address']==q['address']]
            lo,hi=number(q['fromBlock']),number(q['toBlock'])
            need(1<=lo<=hi<=self.tip and set(q['address'])=={self.s.a[r] for r in ROLES},'Indexer selection')
            return [l for l in [self.bootstrap,*self.logs] if lo<=number(l['blockNumber'])<=hi and l['address'] in q['address']]
        arg,block=params
        # The imported graph did not have a creation transaction. Model its
        # deployment boundary together with the ETH registration above.
        if method=='eth_getCode' and arg==self.s.a['nft']:
            if block==dict(blockHash=self.blocks[0]['hash'],requireCanonical=True):return '0x'
            if block==dict(blockHash=self.blocks[1]['hash'],requireCanonical=True):
                return self.s.node.call(method,arg,'latest')
        need(block==dict(blockHash=self.blocks[self.state_height]['hash'],requireCanonical=True) and self.tip==self.state_height,'State cut')
        if method=='eth_getCode':return self.s.node.call(method,arg,'latest')
        if method=='eth_getBalance':return self.s.node.call(method,arg,'latest')
        need(method=='eth_call','Unexpected RPC')
        try:return self.s.call(method,arg)
        except RPCError as exc:raise RemoteRPCError(method,exc.args[1]) from None


@contextmanager
def captured(args,initial=False):
    tape=screen.load(args.prefix/'private-history.json',TAPE)
    if initial:
        accounts=screen.load(args.prefix.parent/'prefix1/private-accounts.json',
              'd8e23ac3bdb800a1cd207408c0220fa0cf5fb66e0f2db1ada4812c26d6ecada2')
    else:accounts=screen.load(args.prefix/'private-accounts.json',ACCOUNTS)
    need(captured_with()==tape['release'] and len(tape['blocks'])==52,'Wrong source or cut')
    for row in accounts.values():row['nonce']=screen.nonce_value(row['nonce'])
    height=25 if initial else 51
    seed=dict(accounts=accounts,book=dict(minted=10,entries= {i:1 for i in range(7)},keys=[]),
              origin={},costs=[],rejected=[],results={},stamp=number(tape['blocks'][height]['timestamp']))
    with project_at(args,seed,'read') as s:
        rpc=Archive(s,tape)
        rpc.state_height=height
        cfg,_=claim_config(s)
        cfg.update(deployment_block_hash=rpc.blocks[1]['hash'],wallet_read_batch=1,wallet_summary_batch=1,
                   assets=cfg['assets'][:3])
        cfg['history']=dict(database=str((args.output/'indexed.sqlite').resolve()),start_block=1,
          start_parent_hash=rpc.blocks[0]['hash'],contracts=sorted(s.a[k] for k in ROLES),max_events=10000)
        extra={role:dict(address=s.a[role],code_hash=digest(bytes.fromhex(accounts[s.a[role]]['code'][2:])))
               for role in ('fees','membership')}
        cfg['earnings_history']=dict(schema=1,deployments=[dict(controller=s.a['access'],**extra)],prices=None)
        yield s,rpc,cfg


def ingest(cfg,rpc):
    spec=dict(cfg['history'],chain_id=4663,confirmations=1,block_chunk=64)
    def step(to,stop=False):
        rpc.tip=to
        idx=Indexer(spec,rpc)
        try:
            old=idx.next_block
            if stop:
                idx.db.execute("""CREATE TEMP TRIGGER stop_cursor BEFORE UPDATE ON cursors
                              BEGIN SELECT RAISE(ABORT,'test interruption'); END""")
                try:idx.step()
                except sqlite3.IntegrityError as e:need(str(e)=='test interruption','Unexpected SQLite fault')
                else:raise ValueError('Interrupted ingest advanced')
                need(idx.db.execute('SELECT max(number) FROM blocks').fetchone()[0]==old-1,'Leaked suffix')
                return
            need(idx.step()==to+1-old and idx.next_block==to+1,'Incomplete ingestion')
            return idx.nft_owners(rpc.s.a['nft'])
        finally:idx.close()
    a=step(38)
    step(51,True)
    b=step(51)
    need(len(a)==len(b)==10 and sum(a[k]!=b[k] for k in a)==2,'Holdings after interrupted write')


def run(args):
    with captured(args,initial=True) as (s,rpc,cfg):
        previous=args.prefix.parent/'index2/indexed.sqlite'
        if previous.is_file():
            need(sha(previous)=='74303f3199ef6f6bf777831e40971a2f346af28f333bd5338ff092aff107facf','Unreviewed index')
            from contextlib import closing
            with closing(sqlite3.connect(previous.resolve().as_uri()+'?mode=ro',uri=True)) as src, closing(sqlite3.connect(cfg['history']['database'])) as dst:
                src.backup(dst)
        else:ingest(cfg,rpc)
        rpc.tip=rpc.state_height
        print('Preparing earlier checkpoint',rpc.tip,flush=True)
        p=Projection(cfg,rpc,clock=lambda:s.stamp)
        raw=build(p.earnings_history,rpc.tip,budget=BuildBudget(seconds=300,calls=32768,posts=65536))
        path=args.output/'checkpoint.json'
        pin=publish_candidate(path,raw)
        print('Reconciled',pin,sha(Path(cfg['history']['database'])),rpc.calls,flush=True)

if __name__=='__main__':run(cli())
