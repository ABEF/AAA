"""Isolated current writer, reader and backup on an interrupted, reorganized chain."""
import argparse
import hashlib
import json
from pathlib import Path
import sqlite3
import sys
import unittest

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'popl-integration'))
from bundle import admit, need, sources, sha


class Branch:
    """A synthetic 57-block fork, with the old branch missing the block-43 credits."""
    def __init__(self,lab):
        self.lab=lab
        self.fork=False
        self.omit=False
        self.tip=21
        self.events=[json.loads(r[-1]) for r in lab.history._logs()]

    def digest(self,n):
        if self.fork and n>=43:
            return '0x'+hashlib.sha256(str(n).encode()).hexdigest()
        return self.lab.history.hash(n)

    def call(self,method,params):
        if method=='eth_blockNumber':
            return hex(self.tip+11)
        if method=='eth_getBlockByNumber':
            n=int(params[0],16)
            return dict(number=hex(n),hash=self.digest(n),parentHash=self.digest(n-1),
                        timestamp=hex(self.lab.history.timestamp(n)))
        need(method=='eth_getLogs','Unplanned writer request')
        q,=params
        lo,hi=int(q['fromBlock'],16),int(q['toBlock'],16)
        need(10<=lo<=hi<=self.tip and set(q['address'])==set(self.lab.history.roles.values()),'Log range')
        logs=[r for r in self.events if lo<=int(r['blockNumber'],16)<=hi]
        if self.fork:
            logs=[r for r in logs if int(r['blockNumber'],16)<43]
            if lo<=43<=hi:
                # The orphan transfers an existing NFT and has no new fees.
                tx=next(r for r in self.events if int(r['blockNumber'],16)==11)
                topics=tx['topics'].copy()
                topics[1],topics[2]=topics[2],'0x'+format(99991,'064x')
                logs.append(dict(tx,blockNumber=hex(43),blockHash=self.digest(43),
                                 transactionHash='0x'+'fb'*32,topics=topics))
        if self.omit:
            logs=[r for r in logs if int(r['blockNumber'],16)!=43]
        return logs[::-1]


def run(root,output):
    result=admit(root)
    sys.path.append(str(HERE.parent/'v12-backend'))
    from rpc import _Lab, Fresh7API
    from run import build_prefix
    from frontend_api import history_recovery as recovery
    from frontend_api.service import Projection
    from frontend_api.history import HistoryError
    from indexer.monitor import Indexer, IndexerSafetyError
    sample=unittest.TestCase()
    output.mkdir(exist_ok=False)
    lab=_Lab(output,True,Fresh7API(sample),'http://127.0.0.1:1')
    try:
        # Keep the original synthetic database independent. Only the real
        # writer can populate this database, including the checkpoint prefix.
        model=Branch(lab)
        cfg=lab.config
        cfg['history']['database']=str(output/'ingested.sqlite')
        writer=dict(cfg['history'],chain_id=31337,confirmations=12,block_chunk=100)
        idx=Indexer(writer,model)
        try:
            need(idx.step()==12 and idx.next_block==22,'Fresh pre-checkpoint ingestion')
        finally:
            idx.close()
        build_prefix(lab,output)
        lab.finalize()
        model.tip=99
        stamp=lab.history.timestamp(99)
        def reader(config):
            return Projection(config,lab.rpc,clock=lambda:stamp)
        def owners(index):
            return index.nft_owners(lab.c['nft'])
        want={str(i):a for i,a in lab.owners.items()}
        def fingerprint(index):
            state=hashlib.sha256()
            for table,order in [('blocks','number'),('logs','block_number,log_index'),('cursors','chain')]:
                for row in index.db.execute(f'SELECT * FROM {table} ORDER BY {order}'):
                    state.update(json.dumps(row,separators=(',',':')).encode())
            return state.hexdigest()
        idx=Indexer(writer,model)
        try:
            stable=fingerprint(idx)
            # Fail after blocks and logs were inserted but before the cursor
            # advances. A temporary trigger vanishes with this test connection.
            idx.db.execute("""CREATE TEMP TRIGGER interrupt BEFORE UPDATE ON cursors
                               BEGIN SELECT RAISE(ABORT,'cut before cursor'); END""")
            try:
                idx.step()
            except sqlite3.IntegrityError as e:
                need(str(e)=='cut before cursor','Unexpected storage error')
            else:
                raise ValueError('Expected interrupted transaction')
            need(fingerprint(idx)==stable,'Partial write survived interruption')
        finally:
            idx.close()
        model.fork=True
        idx=Indexer(writer,model)
        try:
            need(fingerprint(idx)==stable and idx.step()==78 and idx.next_block==100,'Cursor recovery')
            need(owners(idx)!=want and '0x'+format(99991,'040x') in owners(idx).values(),'Orphan owner')
            before=fingerprint(idx)
        finally:
            idx.close()
        model.fork=False
        idx=Indexer(dict(writer,max_reorg_depth=56),model)
        try:
            try:
                idx.reconcile()
            except IndexerSafetyError as e:
                need(e.code=='reorg_depth' and fingerprint(idx)==before,'Deep rollback modified database')
            else:
                raise ValueError('Depth guard allowed an unsupported rollback')
        finally:
            idx.close()
        # Separate, normally configured lab reader, exercising a supported reorg.
        idx=Indexer(writer,model)
        try:
            need(idx.reconcile()==57 and idx.next_block==43 and owners(idx)==want,'Orphaned ownership')
            model.omit=True
            need(idx.step()==57,'Missing-event fixture')
            # Same branch with a consistently incomplete provider is invisible
            # to header checks. Require separate financial reconciliation.
            owner=sorted(set(want.values()))[0]
            try:
                reader(cfg).wallet_aggregate(owner,99,0)
            except HistoryError as error:
                need(str(error)=='Exact LP tree totals differ from replay','Unexpected failure on missing credits')
            else:
                raise ValueError('Omitted credits passed verification')
            missing=fingerprint(idx)
            print('Interrupted write, rollback and missing credits verified',flush=True)
        finally:
            idx.close()
        # Never repair or reuse the affected file. Rescan to an exclusive path.
        model.omit=False
        cfg['history']['database']=str(output/'rescanned.sqlite')
        db=Indexer(dict(writer,database=cfg['history']['database']),model)
        try:
            need(db.step()==90 and db.step()==0 and owners(db)==want,'Rescan range or owner')
            need(db.db.execute('SELECT COUNT(*) FROM logs').fetchone()[0]==len(model.events),
                 'Missing or duplicate logs')
            good=fingerprint(db)
        finally:
            db.close()
        # The old checkpoint must not silently adopt a different configuration.
        source=reader(cfg)
        manifest,pin=recovery.backup(cfg,output/'backup')
        folder=output/'restored'
        verified,receipt=recovery.restore(output/'backup',pin,folder)
        need(verified==manifest and sha(folder/'restore.json')==receipt,'Backup changed')
        config=recovery._materialize(json.loads((folder/'profile.json').read_bytes()),folder)
        config['runtime_catalogue']['path']=cfg['runtime_catalogue']['path']
        config['rpc_urls']=[lab.url]
        restored=reader(config)
        need(source.identity!=restored.identity,'Different locations need separate identities')
        proofs=[]
        for wallet in sorted(set(want.values())):
            tokens=sorted(i for i,v in lab.owners.items() if v==wallet)
            weight=sum(lab.history.weights[i] for i in tokens)
            addresses=[]
            for off in range(0,66,4):
                view=restored.wallet_aggregate(wallet,99,off)
                need(view['complete'] and list(map(int,view['token_ids']))==tokens,'Wrong holdings')
                if off==0:
                    before=source.wallet_aggregate(wallet,99,off)
                    for item,p in ((before,source),(view,restored)):
                        for section in (item,item['earnings']):
                            need(section['provenance'].pop('configuration_sha256')==p.identity,'Read identity')
                    need(before==view,'Restored LP and royalty page differs')
                data=view['earnings']
                need(data['window']==dict(after_timestamp_exclusive=stamp-86400,through_timestamp_inclusive=stamp),
                     'Incomplete window')
                for period,personal,common,tickets in [('all_time',64,8,16),('last_24h',48,6,9)]:
                    for row in data[period]:
                        asset=row['asset']
                        if period=='all_time':
                            addresses.append(asset)
                        size=len(tokens) if asset in lab.history.pair else 0
                        shares=weight if asset in lab.history.royalties else 0
                        raw=[int(row[x+'_raw']) for x in ('lp_individual','lp_collective','royalties')]
                        need(raw==[size*personal,size*common,shares*tickets],'Incorrect period allocation')
                        proofs.append([period,asset,raw])
            need(len(addresses)==len(set(addresses))==66,'Wrong coverage')
            print('Independent wallet proof',len(proofs),flush=True)
        sources(root)
        result.update(rollback_blocks=57, shorter_policy_refused=True, orphan_removed=True,
            indexed_logs=len(model.events), prefix=stable, incomplete=missing, rescan=good,
            healthy_cursor=100, backup=pin, receipt=receipt, checkpoint=sha(folder/'checkpoint.json'),
            window_seconds=86400, interrupted_write_rollback=True, omitted_earnings_unavailable=True,
            owners=4, nfts=1000, distinct_assets=66, recovered_pages=68, periods_per_asset=2,
            raw_components=len(proofs)*3, verified_sha256=hashlib.sha256(json.dumps(proofs).encode()).hexdigest(),
            scope='Private synthetic writer and projected reads, transaction failure before cursor commit. No live RPC.')
        (output/'result.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    finally:
        sample.doCleanups()


if __name__=='__main__':
    args=argparse.ArgumentParser()
    args.add_argument('release',type=Path)
    args.add_argument('output',type=Path)
    opts=args.parse_args()
    run(opts.release.resolve(strict=True),opts.output.resolve())
