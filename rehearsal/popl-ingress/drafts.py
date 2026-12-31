"""Only unsigned synthetic V12 responses for the split consumer test. Pipe directly to Node."""
from pathlib import Path
import json
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from tests_python.test_v12_preparation import setup, addr, ZERO, ActivationTransactions, Transactions, ClaimRPC
from tests_python.test_frontend_transactions import transaction_config
from frontend_api.service import Projection


def samples(case):
    entries = []
    for increase,approval in ((False,False),(True,False),(False,True)):
        f = setup(case,increase=increase,residual=increase,approval=approval,asset=addr(20) if approval else ZERO)
        # The block-bound fee policy needs an explicit gas-limit reply.
        original = f.call
        def block_header(method, params=None):
            if method == 'eth_getBlockByHash':
                return ClaimRPC(f).call(method,params)
            return original(method,params)
        f.call = block_header
        cfg = f.activation_config
        cfg['schema'] = 2
        cfg['fee_policy'].update(max_gas_limit='32000000', max_network_fee_wei=str(10**18))
        api = ActivationTransactions(f.p,cfg)
        draft = api.prepare(f.request)
        entries.append(dict(body=f.request,draft=draft,identity=api.config.identity,target=f.c['entry'],
                            fees=cfg['fee_policy'],projection=f.p.identity,chain=f.p.chain))
    f = setup(case,increase=True)
    view = Projection(f.config,ClaimRPC(f),clock=lambda:4000)
    cfg = transaction_config(view)
    cfg['schema'] = 2
    cfg['fee_policy'].update(max_gas_limit='12000000')
    api = Transactions(view,cfg)
    claims = []
    for royalty in (False,True):
        body = dict(action='claim',wallet=addr(30),claims=[
            dict(token_id=str(f.inner.nft_id),asset=ZERO,royalty=royalty)])
        claims.append(dict(body=body,draft=api.prepare(body),identity=api.config.identity,
                           target=f.c['claim_router'],fees=cfg['fee_policy'],
                           projection=view.identity,chain=view.chain))
    return entries+claims


if __name__ == '__main__':
    case = unittest.TestCase()
    try:
        print(json.dumps(samples(case)))
    finally:
        case.doCleanups()
