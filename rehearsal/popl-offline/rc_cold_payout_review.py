"""Replay recorded payout count and estimate fields through the RC1 management gas policy.

Only the counts, gas estimates and batch sizes are real local fixture results.
No RPC, no call preparation for an operator, no executable transaction output.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[2]
REPORT = '607883d8eb71a8fb2640c81ed385c2607fbaa2becad960d3e09ddc4eb6954e08'
CHECKER = 'd9050bf31425d8aeebde39066f279933332d157fe6b118fc6b4d29d42526a8d4'
HEADER = dict(number=123, hash='0x'+'ab'*32, timestamp=1_800_000_000)
BLOCK = dict(blockHash=HEADER['hash'], requireCanonical=True)
CAP = 24_000_000
PRICE = 1_000_000
COST = CAP*PRICE


def need(ok):
    if not ok:
        raise ValueError('Unexpected management policy or fixture')


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


class Envelope:
    def __init__(self, row, limit, altered=False, balance=COST):
        self.row, self.limit = row, limit
        self.altered, self.balance = altered, balance
        self.probes = []

    def call(self, method, params):
        if method=='eth_getBlockByNumber':
            need(params == [hex(HEADER['number']),False])
            return dict(number=hex(HEADER['number']),timestamp=hex(HEADER['timestamp']),
                        hash=HEADER['hash'],gasLimit=hex(32_000_000))
        if method=='eth_gasPrice':
            need(not params)
            return hex(PRICE)
        need(params[1]==BLOCK)
        if method=='eth_getBalance':
            return hex(self.balance)
        if method=='eth_estimateGas':
            need(int(params[0]['gas'],16)==self.limit)
            return hex(self.row['estimate']['gas'])
        need(method=='eth_call')
        gas = int(params[0]['gas'],16)
        probe, = [v for v in self.row.values() if v['gas']==gas]
        self.probes.append(gas)
        n = probe['paid'] - int(self.altered and len(self.probes)==2)
        return '0x'+format(n,'064x')


def run(source, output):
    need(source.stat().st_size<65536 and sha(source)==REPORT)
    need(sha(ROOT/'zzz_ops/management_review.py')==CHECKER)
    sys.path.insert(0,str(ROOT))
    from zzz_ops.management_review import simulate, ManagementBlocked
    rows = json.loads(source.read_bytes())['cases']
    outcomes = {}

    def check(label, case, expected, *, gas=CAP, fee=COST, balance=COST, altered=False, frozen=None):
        data = rows[case]
        rpc = Envelope(data['probes'],gas,altered,balance)
        limits = dict(max_gas_limit=str(gas),max_network_fee_wei=str(fee),max_gas_price_wei=str(PRICE))
        try:
            result = simulate(SimpleNamespace(rpc=rpc),HEADER,BLOCK,{'from':'synthetic'},limits,
                              confirmed=frozen is None,execution_gas=frozen,maximum_paid=data['selected'])
        except ManagementBlocked as exc:
            need(expected==exc.code)
            outcomes[label] = exc.code
        else:
            body = result['result']
            need(body['paid_count']==expected and body['partial']==(expected<data['selected']))
            need(not body['per_nft_success_proven'] and body['inspect_receipt_events_and_principal_ledger'])
            need(result['gas_strategy']=='explicit_batch_budget' and result['transaction_gas']==str(CAP))
            need(result['maximum_network_fee_wei']==str(COST) and rpc.probes==[CAP,CAP])
            need(int(result['minimum_25_percent_padded_gas'])==data['probes']['padded']['gas'])
            outcomes[label] = body

    check('ordinary','ordinary',32)
    check('mixed','mixed',2)
    check('mixed_final','mixed',2,frozen=CAP)
    check('none','all_deferred','no_valid_payout_progress')
    check('short_budget','ordinary','no_valid_payout_progress',gas=rows['ordinary']['probes']['padded']['gas'])
    check('underfunded','mixed','insufficient_governance_gas',balance=COST-1)
    check('fee_limit','ordinary','fee_budget_exceeded',fee=COST-1)
    check('changed_output','mixed','simulation_output_changed',altered=True)
    check('frozen_limit','mixed','frozen_gas_insufficient',frozen=rows['mixed']['probes']['estimate']['gas'])
    proof = dict(source=sha(Path(__file__)),capture=REPORT,review=CHECKER,observed=outcomes,
                 scope='Only simulation policy. Synthetic RPC, header, wallet, price and fee limits. '
                       'Captured batch sizes, estimates and returned payout counts only.',
                 submitted_transactions=0,deployment=False,sealing=False,production_approved=False)
    with output.open('x',encoding='ascii',newline='\n') as f:
        json.dump(proof,f,sort_keys=True,indent=2)
        f.write('\n')
    print('Management policy checks:',len(outcomes))


if __name__=='__main__':
    cli = argparse.ArgumentParser(allow_abbrev=False)
    cli.add_argument('--capture',type=Path,required=True)
    cli.add_argument('--output',type=Path,required=True)
    args = cli.parse_args()
    run(args.capture,args.output)
