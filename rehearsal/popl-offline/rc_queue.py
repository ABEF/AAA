"""Cross-check queue controls against the RC1 ABI. Uses fixture handovers only."""
import argparse
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))

from tests_python.test_authority_turnover import Chain, addr, payout, settings
from zzz_ops import authority_queue as queue, authority_turnover, operator_review as docs
from zzz_ops.abi import calldata


def need(condition):
    if not condition:
        raise ValueError('RC1 authority control mismatch')


def run(compiler, out):
    contracts = compiler.read_bytes()
    pin = hashlib.sha256(contracts).hexdigest()
    need(pin == 'fb8fbf3dcda36a9c057af97434da72fd77d87bb31f7f6896b01b570fa4158e84')
    compiled = json.loads(contracts)['contracts']
    roles = {'access':'ZZZAccessController', 'policy':'ZZZProtocolPolicy', 'nft':'ZZZNFT'}
    calls = {}
    for role, name in roles.items():
        abi = compiled['src/'+name+'.sol'][name]['abi']
        for op in abi:
            if op['type'] != 'function' or op['stateMutability']!='nonpayable':
                continue
            signature = op['name']+'('+','.join(v['type'] for v in op['inputs'])+')'
            if signature in queue.CALLS[role]:
                calls[op['name']] = (role,signature)
    need(len(calls)==len(queue.SELECTORS)==9)
    cfg = settings()
    chain = Chain()
    chain.tx(13,payout(15,2))
    chain.put(13,2,'salePolicy()',(50000000000000000,13,15,2))
    witness = authority_turnover.inspect(chain,cfg)
    history = authority_turnover.inspect(deepcopy(chain),cfg,witness)
    need(history['after']['pending_recipient']==addr(15))
    raw = docs.canonical(history)
    out.mkdir(exist_ok=False)
    (out/'cfg').write_bytes(docs.canonical(cfg))
    (out/'compare').write_bytes(raw)
    common = ['--config',str(out/'cfg'),'--comparison',str(out/'compare'),'--comparison-sha256',docs.digest(raw)]
    def invoke(mode, name, *extra):
        args = [sys.executable,'-I','-B',str(ROOT/'scripts/review-authority-queue.py'),
                mode,*common,*extra,'--output',str(out/name)]
        result = subprocess.run(args,capture_output=True,timeout=30)
        need(result.returncode == (0 if mode=='template' else 2))
        return json.loads((out/name).read_bytes())
    inventory = invoke('template','blank')
    wallets = {row['wallet']:row for row in inventory['wallets']}
    for who,row in wallets.items():
        row.update(kind='contract' if who==addr(14) else 'eoa', next_nonce=42, operations=[],
                   evidence_sha256=docs.digest(('synthetic '+who).encode()), pending_checked=True,
                   proposals_checked=True, saved_approvals_checked=True, alternate_paths_checked=True)
    by_name = {}
    for op,(role,signature) in calls.items():
        sender = addr(14)
        vals = []
        if op.startswith('propose'):
            vals = [addr(17)]
        elif op.startswith('accept'):
            sender = addr(15) if role=='policy' else addr(10)
        elif op in ('setKeeper','setGuardian'):
            vals = [addr(11),True]
        elif op == 'setMintPrice':
            vals = [5*10**16]
        else:
            vals = [False]
        if 'bytes32' in signature:
            vals.append('0x'+'aa'*32)
        data = calldata(signature,*vals)
        if op.startswith('propose'):
            data = data[:10]+'0'*64+data[74:]
        need(queue.SELECTORS[role,data[2:10]]==signature)
        by_name[op] = data[2:10]
        wallets[sender]['operations'].append(dict(nonce=42,source='saved',to=cfg['contracts'][role]['address'],
                                                  value_wei=0,kind='call',data=data))
    (out/'inventory').write_bytes(docs.canonical(inventory))
    report = invoke('check','review','--inventory',str(out/'inventory'))
    records = {v['action']:v for v in report['operations']}
    need(set(records)==set(calls) and len(report['operations'])==9)
    need(records['proposeMintRecipient']['current_pending']==addr(15))
    need(records['proposeMintRecipient']['clears_pending'] and records['proposeGovernance']['clears_pending'])
    need(records['acceptMintRecipient']['sender_matches_nominee'])
    need(not records['acceptGovernance']['sender_matches_nominee'])
    need(sum(int(v['competing_nonce']) for v in records.values())==7)
    need(set(report['attention'])=={'authority_review_required','outstanding_operations'})
    summary = dict(compiler_sha256=pin, direct_selectors=by_name, wallet_count=report['wallet_count'],
                   current_pending_checked=True, competing_rows=7, stop_exit=2,
                   hashes={k:docs.digest((out/k).read_bytes()) for k in ('cfg','compare','blank','inventory','review')},
                   scope='Fixture chain and synthetic wallet inventory. No live signatures, nonce finality or completeness proof.',
                   submitted_transactions=0,deployment=False,sealing=False,production_approved=False)
    with (out/'result.json').open('xb') as f:
        f.write(docs.canonical(summary)+b'\n')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    parser.add_argument('--compiler',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    run(args.compiler,args.output)
