"""Inject only local token and fee outcomes into the current V12 claim planner."""
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from tests_python.test_v12_preparation import (setup, ClaimRPC, addr, ZERO, Projection,
        Transactions, transaction_config, identity, put_artwork)
from tests_python.v12_wallet_fixture import artwork
from zzz_ops.errors import RemoteRPCError


class Variants(ClaimRPC):
    mode='normal'

    def call(self,method,params=None):
        if method in ('eth_call','eth_estimateGas') and params[0].get('from'):
            data=params[0]['data']
            if data.startswith('0xbbeaec93'):
                # The actual service validates the ABI, balances, owners and gas.
                triples=[data[i:i+192] for i in range(138,len(data),192)]
                if method=='eth_call' and self.mode=='freeze' and any(int(x[64:128],16)==21 for x in triples):
                    raise RemoteRPCError('eth_call',3)
                if method=='eth_estimateGas' and self.mode=='high' and len(triples)>2:
                    return hex(10_000_001)
        return super().call(method,params)


def make():
    f=setup(unittest.TestCase(),increase=True,asset=addr(20),residual=True)
    holder=addr(30)
    tokens=[]
    f.put(f.c['nft'],'mintedCount()',values=(20,))
    for ordinal in range(1,17):
        token=identity(f.c['vault'],ordinal)
        put_artwork(f.c,f.put,ordinal,token)
        f.put(f.c['nft'],'ownerOf(uint256)',(token,),(holder,))
        f.put(f.c['royalties'],'weightOf(uint256)',(token,),(artwork(ordinal)[0]+1,))
        f.put(f.c['rewards'],'claimable(uint256,address)',(token,ZERO),(10**18+ordinal,))
        f.put(f.c['royalties'],'claimable(uint256,address)',(token,addr(21)),(25_000_000+ordinal,))
        tokens.append(token)
    rpc=Variants(f)
    projection=Projection(f.config,rpc,clock=lambda:4000)
    cfg=transaction_config(projection)
    cfg['schema']=2
    cfg['fee_policy'].update(max_gas_limit='12000000')
    service=Transactions(projection,cfg)
    claims=[dict(token_id=str(token),asset=a,royalty=r) for token in sorted(tokens)
            for a,r in [(ZERO,False),(addr(21),True)]]
    rows={}
    def emit(label,selected,mode,count):
        rpc.mode=mode
        request=dict(action='claim',wallet=holder,claims=selected)
        plan=service.plan_claims(request)
        batch=plan['next_batch']
        if (len(batch['claim_operations']) if batch else 0)!=count:
            raise ValueError('Unexpected payment count '+label)
        print(label,len(selected),count,[a['outcome'] for a in plan['planning']['attempts']])
        rows[label]=dict(response=plan,request=request)
    emit('all',claims,'normal',32)
    emit('high',claims[:4],'high',2)
    emit('mixed',claims[:4],'freeze',2)
    emit('frozen16',claims,'freeze',16)
    for label in ('mixed','frozen16'):
        plan=rows[label]['response']
        indices=plan['planning']['attempts'][-1]['selection_indices']
        if (indices!=list(range(0,len(plan['entries']),2)) or
                [r['selection_index'] for r in plan['remaining_claims']]!=[i+1 for i in indices] or
                any(r['status']!='unassessed' for r in plan['remaining_claims'])):
            raise ValueError('Unchecked currency was misclassified')
    emit('firstBlocked',[claims[1],claims[2]],'freeze',1)
    emit('unavailable',[claims[1]],'freeze',0)
    emit('page',claims[:4],'normal',4)
    return dict(rows=rows,fees=cfg['fee_policy'],target=f.c['claim_router'],owner=holder)


if __name__=='__main__':
    data=make()
    with Path(sys.argv[1]).open('x',encoding='utf-8') as file:
        json.dump(data,file,sort_keys=True)
