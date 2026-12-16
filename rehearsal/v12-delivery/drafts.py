"""Emit synthetic V12 responses for the separate website checks. No RPC, keys or live state."""
from pathlib import Path
import json
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from tests_python.test_v12_preparation import (setup, ClaimRPC, addr, ZERO, Projection,
        ActivationTransactions, Transactions, transaction_config)


class GasFixture:
    def __init__(self, source):
        self.source = source

    def __getattr__(self, name):
        return getattr(self.source, name)

    def call(self, method, params=None):
        if method == 'eth_getBlockByHash':
            return ClaimRPC(self.source).call(method, params)
        return self.source.call(method, params)


def fixtures():
    for name, options in [('activation',dict(increase=False,asset=ZERO)),
                          ('approval',dict(increase=False,asset=addr(20),approval=True)),
                          ('growth',dict(increase=True,asset=addr(20),residual=True))]:
        f=setup(unittest.TestCase(), **options)
        projection=Projection(f.config,GasFixture(f),clock=lambda:4000)
        config=f.activation_config
        config['schema']=2
        config['fee_policy'].update(max_gas_limit='32000000', max_network_fee_wei='1000000000000000000')
        draft=ActivationTransactions(projection,config).prepare(f.request)
        yield dict(name=name,request=f.request,response=draft,fees=config['fee_policy'],
                   entry=f.c['entry'],zzz=addr(20),chain=projection.chain)
    projection=Projection(f.config,ClaimRPC(f),clock=lambda:4000)
    config=transaction_config(projection)
    config['schema']=2
    config['fee_policy'].update(max_gas_limit='12000000')
    service=Transactions(projection,config)
    for name, asset, royalty in [('lp', ZERO, False),('royalty',addr(21),True)]:
        request=dict(action='claim',wallet=addr(30),claims=[
            dict(token_id=str(f.inner.nft_id),asset=asset,royalty=royalty)])
        yield dict(name=name,request=request,response=service.prepare(request),
                   fees=config['fee_policy'],router=f.c['claim_router'],chain=projection.chain)


if __name__=='__main__':
    rows=list(fixtures())
    with Path(sys.argv[1]).open('x',encoding='utf-8') as out:
        json.dump(rows,out,sort_keys=True)
    print('Synthetic preparation envelopes',len(rows))
