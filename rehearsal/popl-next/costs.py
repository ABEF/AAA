"""Translate measured gas into historical price sensitivities. Never infer a live quote."""
from pathlib import Path
import hashlib
import json
import re
import sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'v12-replacement'))
from plan import need, plan

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def extract(folder,owners):
    path=folder/'private-run.txt'
    log=path.read_text('ascii')
    need(log.count('[PASS] testMaximum()')==1 and '1 passed; 0 failed; 0 skipped' in log,'Incomplete replay')
    rows=re.findall(r'^  ([a-zA-Z ]+): (0x[a-f0-9]{64}|[0-9]+)\s*$',log,re.M)
    data={name:(val if val.startswith('0x') else int(val)) for name,val in rows}
    need(len(data)==len(rows),'Duplicate measurement')
    expected={'different holders':owners,'records':72104,'funding legs':71,'positive funding legs':71,
              'original page calls':18034,'outer groups':2450,'resume export':32064,'resume import':32064,
              'fund checkpoint':36,'return checkpoint':36,'effective owner payouts':8}
    need(all(data[k]==v for k,v in expected.items()),'Coverage mismatch')
    need(data['frozen rights']==data['successor rights']==data['restored rights'] and
         int(data['frozen rights'],16)>0,'Entitlement mismatch')
    for key in ('export group high','import group high','commit delta','abort delta','finishAbort delta'):
        need(0<data[key]<=19_000_000 and (data[key]*125+99)//100<=24_000_000,'Gas screen')
    shared=sum(data[k] for k in ('export group sum','import group sum','fund sum'))
    gas=dict(commit=shared+data['commit delta'],
             funded_abort=shared+data['abort delta']+data['return sum']+data['finishAbort delta'])
    return dict(observed=data,measured_subset=gas,log_sha256=sha(path),
                generated_test_sha256=sha(folder/'test/Maximum.t.sol'),genesis_sha256=sha(folder/'private-genesis.json'))


def main():
    loc=Path(sys.argv[1])
    ref=HERE.parents[1]/'evidence/canonical-v11-nitro-replay-20261212/FRESH_ROBINHOOD_PRICES.json'
    rate=json.loads(ref.read_bytes())
    block=rate['anchor']
    base=int(block['baseFeePerGas'],16)
    need(rate['chain_id']==4663 and base==20_000_000 and int(block['number'],16)==136067201
         and rate['pinax']['header_rechecked'],'Historical reference')
    cases={key:extract(loc/name,n) for key,name,n in [('distinct',sys.argv[2],1000),('mixed',sys.argv[3],600)]}
    a,b=cases.values()
    need(a['genesis_sha256']==b['genesis_sha256'] and
         a['observed']['backing']==b['observed']['backing'] and
         a['observed']['frozen rights']!=b['observed']['frozen rights'],'Layouts')
    for c in cases.values():
        c['subset_wei_at_historical_base']={k:str(gas*base) for k,gas in c['measured_subset'].items()}
    dims=plan(1000,1,1,65,40)
    need(dims['total_rows']==72104 and dims['commit']['calls']==18114 and dims['funded_abort']['calls']==18186,'Dimensions')
    result=dict(cases=cases,price_scenario=dict(wei_per_gas=base,block=136067201,source_sha256=sha(ref)),
                direct_plan={k:dims[k] for k in ('commit','funded_abort')},example_uri_bytes=40,
                scope=['Measured group execution, per-leg funding calls and terminal calls only. Includes test helper overhead and shared warm state. No production grouping mechanism.',
                       'Historical rate for arithmetic only. Not a fee estimate, lower bound or funding recommendation. No V11 gas used.',
                       'Direct call counts cover freeze onward. Costs exclude preparation, freeze, settlement, import finalization, intrinsic calldata and posting fees, wallet overhead, retries, finality and downtime.',
                       'Two owner layouts of 1000 active NFTs. One pinned synthetic paired graph, no real escrow, broadcast or sealing.'],
                production_approved=False)
    with Path(sys.argv[4]).open('x') as out:
        json.dump(result,out,sort_keys=True,indent=2)
        out.write('\n')
    print({k:v['subset_wei_at_historical_base'] for k,v in cases.items()})

if __name__=='__main__':
    main()
