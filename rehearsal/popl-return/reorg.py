"""Only copies of closed lab databases. Exercise two real competing four-block suffixes."""
from contextlib import closing
from pathlib import Path
import sys
import time
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'popl-dense'))
from tape import (Archive,Indexer,Projection,TAPE,ROLES,captured_with,claim_config,cli,digest,
                  json,need,number,project_at,record,release,screen,sha,sqlite3)
import runpy
pins=runpy.run_path(str(Path(__file__).resolve().parents[1]/'popl-dense/wallet.py'))
DB,CP=pins['DB'],pins['CP']
from frontend_api.service import ProjectionError
from zzz_ops.rpc import RpcError

PINS={
    'a':('3a6b2c1fb1bb553081a72a82b5478963817a5a409d6e4fe0933113dc5ab4f8e9',
         'fa8156c6712d267179d3859220007359fe810b812bc0d9afb95d2b020a90c8f6'),
    'b':('f259aff07b6667c3995dffa2c73ee375a19fcbe7843c4d9d79a57d0bf246f27e',
         'b905f8b34e5743e4d73d9c57d8ae8d37ef8e7585ebc1ae2181fbd8c5df459f34')
}


class Faults(Archive):
    stop=None
    def call(self,method,params=None):
        if self.stop and ((self.stop=='proof' and method=='eth_getBlockByNumber' and params[0]=='0x33')
                          or (self.stop=='suffix' and method=='eth_getLogs')):
            raise RpcError('intentional interruption')
        return super().call(method,params)


def ingest(cfg,rpc,previous):
    spec=dict(cfg['history'],chain_id=4663,confirmations=1,block_chunk=64)
    if previous:
        for fault,cursor in [('proof',56),('suffix',52)]:
            idx=Indexer(spec,rpc)
            try:
                rpc.stop=fault
                try:idx.step()
                except RpcError as e:need(str(e)=='intentional interruption','Unrelated RPC failure')
                else:raise ValueError('Missed provider failure')
                finally:rpc.stop=None
                tip=idx.db.execute('SELECT number,hash FROM blocks ORDER BY number DESC LIMIT 1').fetchone()
                need(idx.next_block==cursor and tip==(cursor-1,previous if cursor==56 else rpc.blocks[51]['hash']),
                     'Wrong recovery boundary')
                print('Stopped',fault,'cursor',cursor,flush=True)
            finally:idx.close()
    idx=Indexer(spec,rpc)
    try:
        need(idx.next_block==52 and idx.step()==4 and idx.next_block==56,'Unexpected cursor')
        need(idx.db.execute('SELECT hash FROM blocks WHERE number>=52 ORDER BY number').fetchall()==
             [(b['hash'],) for b in rpc.blocks[52:]],'Stale database suffix')
        return idx.nft_owners(rpc.s.a['nft'])
    finally:idx.close()


def payload(s,rpc,cfg,side,previous):
    who=s.other
    indices=[1,2,3,4,5 if side=='a' else 6]
    owners=ingest(cfg,rpc,previous)
    need(len(owners)==10 and sum(x==who for x in owners.values())==5,'Wrong indexed owner count')
    start=time.monotonic()
    p=Projection(cfg,rpc,clock=lambda:s.stamp+int(time.monotonic()-start))
    if previous:
        try:p._snapshot_at(55,previous)
        except ProjectionError as e:need('no longer canonical' in str(e),'Wrong stale hash failure')
        else:raise ValueError('Orphan accepted')
    eth,zzz,coin=[x['address'] for x in cfg['assets']]
    manifest=dict(chain=p.chain,confirmations=1,maxAgeSeconds=120,
                  configuration=p.identity,assets=sorted(cfg['assets'],key=lambda x:x['address']),
                  lpAssets=[eth,zzz],royaltyAssets=[eth,coin],checkpoint=CP,review={},
                  nft=s.a['nft'],vault=s.a['vault'],access=s.a['access'])
    h=rpc.blocks[55]['hash']
    paths={'/v1/protocol':p.protocol()}
    base='/v1/wallets/'+who
    paths[base+'/summary-all/55']=p.wallet_summary_all(who,55)
    paths[base+'/aggregate/55/0']=p.wallet_aggregate(who,55,0)
    cards=[]
    for token,n in sorted((s.ids[i-1],i) for i in indices):
        base='/v1/nfts/'+str(token)
        card=p.nft_at(str(token),55,h)
        earned=p.earnings_at(str(token),55,h)
        paths[base+'/at/55/'+h]=card
        paths[base+'/earnings/at/55/'+h]=earned
        need(card['owner']==who and card['mint_ordinal']==n and
             card['position']['status']==('dormant' if n==4 else 'exited') and
             card['principal_return']['paid']==(n in (1,2,5)),'Wrong owner or exit state')
        for kind,role in [('lp','rewards'),('royalties','royalties')]:
            for row in card['claimable'][kind]:
                need(int(row['raw'])==s.one(role,'claimable(uint256,address)',token,number(row['asset'])),
                     'Claimable differs from contract')
        cards.append(card)
    elapsed=round(time.monotonic()-start,3)
    need(elapsed<120 and all(len(json.dumps(r).encode())<=1<<20 for r in paths.values()),'Reply budget')
    path=s.folder/('private-'+side+'.json')
    record(path,dict(paths=paths,pins=manifest,owner=who,stamp=s.stamp,items=cards))
    print(side,sha(path),elapsed,rpc.calls,flush=True)
    return h


def run(args):
    tape=screen.load(args.prefix/'chain1/private-history.json',TAPE)
    src=args.prefix/'early2/indexed.sqlite'
    cp=args.prefix/'early2/checkpoint.json'
    db=args.output/'indexed.sqlite'
    need(sha(src)==DB and sha(cp)==CP and captured_with()==tape['release'] and not db.exists(),'Input mismatch')
    with closing(sqlite3.connect(src.resolve().as_uri()+'?mode=ro',uri=True)) as origin, closing(sqlite3.connect(db)) as dst:
        origin.backup(dst)
    previous=None
    for side,(t,a) in PINS.items():
        folder=args.output.parent/('fork'+side)
        tail=screen.load(folder/'suffix.json',t)
        accounts=screen.load(folder/'private-accounts.json',a)
        need(tail['release']==release and tail['second']==(side=='b') and tail['paid']>0,'Wrong branch')
        for row in accounts.values():row['nonce']=screen.nonce_value(row['nonce'])
        seed=dict(accounts=accounts,book=dict(minted=10,entries={i:1 for i in range(7)},keys=[]),
                  origin={},costs=[],rejected=[],results={},stamp=number(tail['blocks'][-1]['timestamp']))
        with project_at(args,seed,side) as s:
            rpc=Faults(s,{k:tape[k]+tail[k] for k in ['blocks','txs']})
            rpc.state_height=55
            cfg,_=claim_config(s)
            cfg.update(deployment_block_hash=rpc.blocks[1]['hash'],wallet_read_batch=1,wallet_summary_batch=1,
                       assets=cfg['assets'][:3])
            cfg['history']=dict(database=str(db.resolve()),start_block=1,start_parent_hash=rpc.blocks[0]['hash'],
                                contracts=sorted(s.a[k] for k in ROLES),max_events=10000)
            extra={r:dict(address=s.a[r],code_hash=digest(bytes.fromhex(accounts[s.a[r]]['code'][2:])))
                   for r in ('fees','membership')}
            cfg['earnings_history']=dict(schema=1,deployments=[dict(controller=s.a['access'],**extra)],prices=None,
                                         checkpoint=dict(path=str(cp.resolve()),sha256=CP))
            previous=payload(s,rpc,cfg,side,previous)
    need(sha(src)==DB and sha(cp)==CP,'Source changed')


if __name__=='__main__':run(cli())
