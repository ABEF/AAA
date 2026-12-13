"""Compare the actual budgeted V12 reader with individual same-hash getters."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from session import run, need, hash_rows, number, hx
from types import SimpleNamespace
from fixture import listener
from frontend_api import canonical_cache as cache, wallet_rpc_batch as wire
from zzz_ops.rpc import Rpc
from zzz_ops.work_budget import Budget, BudgetedRPC, request_scope


def compare(s):
    block = dict(blockHash=s.head['hash'], requireCanonical=True)
    need(listener(s.node.port,s.node.child.pid),'Loopback owner')
    rpc = Rpc([f'http://127.0.0.1:{s.node.port}'],4663,retries=1)
    p = SimpleNamespace(contracts={k:SimpleNamespace(address=s.a[k]) for k in wire._LINKS},
        chain=4663,canonical_schema=12,mint_integration_version=3,accounting_version=7,
        execution_price_version=1,wallet_proof_batch=1,wallet_binding_batch=1,
        wallet_royalty_batch=1,wallet_transport_batch=1,royalty_reporting=SimpleNamespace(schema=5),
        _rpc_groups=True,rpc=BudgetedRPC(rpc))
    context = s.bucket,dict(pool_id=hx(s.pool),lp_token_id=str(s.main))
    budget = Budget()
    with request_scope(budget), cache.scope(p):
        for stage in ['identity','sealed','protocol','summary_admission','physical','legs']:
            start = (budget.calls,budget.posts)
            if stage != 'legs': # physical includes both legs in the same scope
                wire.prime_stage(p,block,stage,context)
            if stage in ('identity','sealed'):
                items = wire.deployment_calls(p,stage)
            else:
                items = wire.financial_calls(p,stage,context,widths={},block=block)
            if stage=='sealed':
                need(len(items)==105 and len({row['to'] for row in items})==23,'Binding scope')
            post = (budget.calls,budget.posts)
            evidence = []
            for item in items:
                value = p.rpc.call('eth_call',[item,block])
                direct = s.node.call('eth_call',item,block)
                need(value==direct and len(direct)>=66 and len(direct)%64==2,'Binding or getter mismatch')
                evidence.append([item['to'],item['data'],direct])
            need(evidence and post==(budget.calls,budget.posts),'Uncached or empty stage')
            s.results[stage] = dict(raw_checks=len(items),digest=hash_rows(evidence),
                                    calls=start[0]-post[0],posts=start[1]-post[1])
            print(stage,len(items),s.results[stage]['posts'],flush=True)
        need(s.results['sealed']['calls']==105 and s.results['sealed']['posts']==2,'Reader budget')
    need(listener(s.node.port,s.node.child.pid),'Loopback ownership changed')


if __name__=='__main__':
    with run() as s:
        compare(s)
