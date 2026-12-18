"""Private V12 earnings across restored, aborted and completed handoffs. Synthetic observations only."""
from collections import defaultdict
from pathlib import Path
import sys
import json
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'popl-integration'))
from bundle import admit, need, sources

capsule, output = (Path(arg).resolve() for arg in sys.argv[1:])
proof = admit(capsule)
import frontend_api, zzz_ops, indexer, keeper
from tests_python import history_scale_rehearsal as scale
from tests_python import test_earnings_checkpoint_lineage as peer
from tests_python.v12_wallet_fixture import artwork, bind_v12
from tests_python.test_exact_lp_profile7 import Fresh7API
from tests_python.test_frontend_api import words, addr
from frontend_api.history import HistoryError, ZERO
from frontend_api.service import Projection

# Use the assembly for every product import. The helper adds its own source root.
sys.path.insert(0,str(capsule))
sources(capsule)
need(__debug__, 'The independent oracle requires enabled assertions')


def template(case):
    base = Fresh7API(case)
    bind_v12(base.config, base.c, base.rpc.put, base.rpc.codes)
    base.p = Projection(base.config, base.rpc, clock=lambda:4000)
    return base


class Continuity(scale.ScaleFixture):
    """Reuse fixture storage and literal helpers, generating only new V12 records."""
    def __init__(self, case):
        with patch.object(peer,'SeaDropAPI',template):
            super().__init__(case,3)
        for previous, cfg in zip(self.config['predecessors'],self.configs[:-1],strict=True):
            for field in ('mint_artwork_profile','canonical_schema','protocol_policy_version','execution_price_version'):
                previous[field]=cfg[field]

    def read_call(self,p,target,signature,*args,block=None,words=None):
        e,role=self.address_epoch[target]
        fields=('rarity','palette','pattern','color')
        if role=='nft' and signature in ('traitsReady(uint256)','artworkAtOrdinal(uint256)',
                                        *(n+'Of(uint256)' for n in fields)):
            scale.consume('calls')
            self.controlled_getters+=1
            if signature=='artworkAtOrdinal(uint256)':
                return [format(x,'064x') for x in artwork(args[0])]
            traits=artwork(self.ids.index(args[0])+1)
            value=1 if signature=='traitsReady(uint256)' else traits[fields.index(signature.split('Of(')[0])]
            return [format(value,'064x')]
        return super().read_call(p,target,signature,*args,block=block,words=words)

    def _populate(self):
        self.controlled_getters=0
        origin=self.configs[0]['contracts']['vault']['address']
        self.ids=tuple(int.from_bytes(scale.keccak256(bytes.fromhex(words(31337,origin,n)[2:])), 'big')
                       for n in range(1,1001))
        for cfg in self.configs:
            cfg['history']['max_events']=scale.HISTORY_EVENT_BOUND
        self.literal=l=scale.LiteralLedger(self.ids,self.pair,self.royalties,self.timestamp,self.safe)
        for asset in self.royalties:
            self.emit(0,'royalties','AssetAdded(address,uint256)',(asset,),(0,),10)
        end=self.timestamp(14)
        self.emit(0,'royalties','MintEndConfigured(uint64,uint256)',(),(end,end+3600),10)
        for n,i in enumerate(self.ids,1):
            owner=addr(800+n%64)
            l.owners[i]=owner
            self.emit(0,'nft','Transfer(address,address,uint256)',(ZERO,owner,i),(),11)
        for n,i in enumerate(self.ids[:scale.ACTIVE],1):
            shares,weight=100+n%11,artwork(n)[0]+1
            l.shares[i]=shares
            l.weights[i]=weight
            self.emit(0,'rewards','ShareWeightSynchronized(uint256,uint256,uint256,uint256,uint256,uint256)',
                      (i,5),(n,0,shares,sum(l.shares.values())),13)
            self.emit(0,'rewards','CollectiveWeightSynchronized(uint256,uint256,uint256,uint256,uint256)',
                      (i,),(n,0,1,n),13)
            self.emit(0,'membership','MembershipActivated(uint256)',(i,),(),13)
            self.emit(0,'royalties','Activated(uint256,uint256)',(i,),(weight,),13)
            self.emit(0,'vault','SharesAdded(uint256,uint256,uint256,uint256)',(i,5),(shares,100*10**18),13)
        total=sum(l.weights.values())
        initial=3*total+1
        for asset in self.royalties:
            self.emit(0,'royalties','RoyaltiesReceived(address,uint256,bool)',(asset,),(initial,0),14)
            for key in ('royalties_received','royalties_quarantined'):
                l.total(key,asset,initial,14)
        self.emit(0,'royalties','RoyaltyOpeningFinalized(uint256,uint256,uint256)',(),(end+3600,scale.ACTIVE,total),20)
        for asset in self.royalties:
            self.literal_royalty(0,asset,initial,20,initial=True)
        for asset in self.pair:
            self.literal_fees(0,asset,22)
        self.literal_grow(0,self.ids[2],77,26)
        # Rejected predecessor attempts leave no new epoch. Actual funding
        # and return are covered separately by the EVM proof, not invented here.
        for epoch, boundary in enumerate(self.edges):
            n=boundary-30
            failed=peer.digest(50500+epoch)
            self.emit(epoch,'handoff','Frozen(bytes32,address)',(failed,addr(660+epoch)),(),n)
            self.emit(epoch,'handoff','Aborted(bytes32)',(failed,),(),n+3)
            for asset in self.pair:
                self.literal_fees(epoch,asset,n+5)
            self.literal_convert(epoch,self.ids[epoch],n+6)
            self.literal_claim(epoch,self.ids[epoch],ZERO,n+7)
            self.literal_claim(epoch,self.ids[epoch],self.royalties[1],n+7,royalty=True)
            self.literal_transfer(epoch,self.ids[epoch],addr(960+epoch),n+8)
            # Last day starts just AFTER 227. Include allocations on both sides.
            for height in ([126] if not epoch else [226,227,228]):
                for asset in self.pair:
                    self.literal_fees(epoch,asset,height)
                for asset in self.royalties:
                    self.literal_royalty(epoch,asset,total+17,height)
            destination=self.configs[epoch+1]['contracts']['access']['address']
            self.emit(epoch,'handoff','Frozen(bytes32,address)',(self.handoff(epoch),destination),(),boundary-1)
            for asset in self.royalties:
                self.emit(epoch+1,'royalties','AssetAdded(address,uint256)',(asset,),(0,),self.starts[epoch+1])
            for i,owner in l.owners.items():
                self.emit(epoch+1,'nft','Transfer(address,address,uint256)',(ZERO,owner,i),(),boundary-1)
            tx=self.transition_tx(epoch)
            activated=self.emit(epoch+1,'handoff','Activated(bytes32,address,bytes32)',
                (self.handoff(epoch),self.configs[epoch]['contracts']['access']['address']),
                (self.state_root(epoch),),boundary,index=2000,transaction=tx)
            retired=self.emit(epoch,'handoff','Retired(bytes32,address,bytes32)',
                (self.handoff(epoch),destination),(self.state_root(epoch),),boundary,index=2001,transaction=tx)
            self.receipts[tx]=dict(status='0x1',transactionHash=tx,blockNumber=hex(boundary),
                blockHash=peer.digest(boundary),transactionIndex='0x0',logs=[activated,retired])
            self.literal_grow(epoch+1,self.ids[epoch],55,boundary+5)
            for asset in self.pair:
                self.literal_fees(epoch+1,asset,boundary+7)
            for asset in self.royalties:
                self.literal_royalty(epoch+1,asset,total+5,boundary+9)
            self.literal_transfer(epoch+1,self.ids[epoch],addr(804),boundary+10)
            self.literal_claim(epoch+1,self.ids[epoch],self.pair[1],boundary+11)
            self.literal_claim(epoch+1,self.ids[epoch],ZERO,boundary+12,royalty=True)


def check(f):
    print('New V12 history',list(map(len,f.rows)),flush=True)
    literal=f.literal
    model=f.model(2,f.safe)
    need(f.owners(2,f.safe)==literal.owners,'Final owner mismatch')
    for i in f.ids:
        for asset in f.pair:
            need(tuple(model.components(i,asset))==tuple(literal.lp[i,asset]),'LP rights')
            for metric in ('lp_individual','lp_collective'):
                need(model.account_totals[i][metric,asset]==literal.earned[i,metric,asset],'LP earnings')
        for asset in f.royalties:
            need(model.account_totals[i]['royalties',asset]-literal.paid[i,asset][1]==literal.royalty[i,asset],
                 'Royalty entitlement')
    print('Independent entitlements verified',flush=True)
    def budget():
        return scale.BuildBudget(calls=65536, posts=65536)
    # The first abort has finished before the cursor. A second abort and
    # later committed replacement are replayed from the restored suffix.
    raw=scale.build(f.projection().earnings_history,161,budget=budget())
    need(json.loads(raw)['schema']==3,'Wrong checkpoint')
    f.install(raw)
    print('Created schema 3',len(raw),flush=True)
    bundle=output/'backup'
    _,pin=scale.recovery.backup(f.config,bundle)
    directory=output/'restored'
    scale.recovery.restore(bundle,pin,directory)
    copied=scale.materialize(directory)
    need((directory/'checkpoint.json').read_bytes()==raw,'Checkpoint recovery')
    need([scale.table_digest(h['database']) for h in scale.histories(copied)]==
         [scale.table_digest(h['database']) for h in scale.histories(f.config)],'Restored database mismatch')
    restored=f.projection(copied)
    def read(fn,*args):
        with scale.request_scope(scale.Budget()):
            return fn(*args)
    result=read(restored.earnings)
    scale.report_matches(result,literal)
    print('Collection and restore matched',flush=True)
    covered=set()
    digests=[]
    for owner in sorted(set(literal.owners.values())):
        expected=sorted(i for i in f.ids if literal.owners[i]==owner)
        for offset in range(0,len(expected),16):
            r=read(restored.wallet_earnings,owner,f.safe,offset)
            ids=expected[offset:offset+16]
            need(not covered.intersection(ids) and list(map(int,r['token_ids']))==ids,'Bad wallet inventory')
            need(r['count']==len(expected) and r['offset']==offset,'Incomplete portfolio')
            scale.report_matches(r,literal,ids)
            covered.update(ids)
            digests.append(scale.sha(scale.json_bytes([r[k] for k in ('all_time','last_24h','token_ids')])))
    need(covered==set(f.ids),'Missing wallet')
    for i in (f.ids[0],f.ids[1],f.ids[-1]):
        scale.report_matches(read(restored.earnings,str(i)),literal,[i])
    # A missing receipt is neither an abort nor authority to restart the income series.
    tx=f.transition_tx(1)
    receipt=f.receipts.pop(tx)
    with f.case.assertRaises(HistoryError):
        read(restored.earnings)
    f.receipts[tx]=receipt
    need(read(restored.earnings)['all_time']==result['all_time'],'Receipt recovery')
    sources(capsule)
    proof.update(nfts=len(f.ids),active=len(literal.weights),owners=len(set(literal.owners.values())),pages=len(digests),logs=list(map(len,f.rows)),
        epochs=3,completed=2,aborted=2,missing_receipt_refused=True,restored=True,
        lifetime_and_day=True,cutoff_exclusive=227,seconds=86400,actions=dict(literal.actions),
        checkpoint_sha256=scale.sha(raw),checkpoint_bytes=len(raw),backup_sha256=pin,
        wallet_totals_sha256=scale.sha(scale.json_bytes(digests)),
        scope='Synthetic V12 events and getters. Two LP assets, two royalty assets. No chain or funding simulation.')
    (output/'result.json').write_bytes(scale.json_bytes(proof))
    print('Verified',len(digests),'pages')


if __name__=='__main__':
    output.mkdir(parents=True,exist_ok=False)
    case=unittest.TestCase()
    try:
        check(Continuity(case))
    finally:
        case.doCleanups()
