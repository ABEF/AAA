"""Replay new RC1 fee breakpoints in dry keeper logic without a chain or real journal.

Only the number of funded rows, total ZZZ, conversion floor/output and cold
gas estimate come from the contract rehearsal. This isolates cost decisions.
The synthetic addresses, ordinal balances and quote are fixture inputs.
"""
from pathlib import Path
import argparse
import json
import runpy
import sys
import tempfile
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
TREE = '52a75211ac5e000f73863beab6af5e73ca55f669f467528273f2ede70e9532ba'


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def check(template, sample, tx, price, allowed):
    from tests_python.test_exact_lp_conversion_capacity import CapacityRPC, batch
    from keeper.monitor import Keeper
    from keeper.royalties import BATCH, native_quote
    from zzz_ops.abi import calldata, keccak256

    count, source, floor = (sample[k] for k in ('ids', 'source', 'minimum'))
    # Recover a synthetic quote yielding this exact minimum under 1% loss.
    quote = floor*100//99
    need((quote*99+99)//100 == floor, 'Cannot represent floor')

    class CostRPC(CapacityRPC):
        def call(self, method, params):
            if method == 'eth_estimateGas':
                need(params == [self.envelope], 'Changed simulation envelope')
                self.estimates.append(batch(params[0]['data']))
                return hex(tx['estimate'])
            if method == 'eth_call':
                data = params[0]['data']
                if data == native_quote(self.asset, source):
                    self.quotes.append(source)
                    return '0x'+format(quote, '064x')
                if data.startswith('0x'+keccak256(BATCH.encode()).hex()[:8]):
                    self.envelope = params[0].copy()
                    need(self.envelope['type']=='0x2' and self.envelope['maxPriorityFeePerGas']=='0x0'
                         and int(self.envelope['maxFeePerGas'],16)==price and
                         int(self.envelope['gas'],16)==24_000_000, 'Fee scope')
            return super().call(method,params)

    contracts = template['contracts']
    rpc = CostRPC(contracts)
    rpc.price = price
    rpc.simulation_output = '0x'+format(sample['output'],'064x')
    for n in range(1,33):
        key = contracts['rewards'],calldata('claimable(uint256,address)',n,rpc.asset)
        rpc.values[key] = (source//count+int(n<=source%count)) if n<=count else 0
    with tempfile.TemporaryDirectory() as tmp:
        cfg = dict(template, chain_id=4663,submission_fee_profile=2,state_path=str(Path(tmp)/'dry.json'),
                   max_gas_price_wei=5_000_000_000,max_daily_cost_wei=50_000_000_000_000_000,
                   max_transaction_cost_wei=10_000_000_000_000_000,max_gas_limit=24_000_000)
        # Exercise the default cost fraction, independent of the test fixture's explicit value.
        cfg['lp_conversion'] = dict(cfg['lp_conversion'])
        del cfg['lp_conversion']['max_gas_to_output_bps']
        keeper = Keeper(cfg,rpc=rpc)
        need(not keeper.live and keeper.lp_rewards.gas_bps==100,'Dry mode and cost fraction')
        with patch.object(keeper,'_validate_accounting_version'):
            need(not keeper.lp_rewards.scan_once(), 'Unexpected submission')
        review = keeper.gas_review_health['last_review']
        cost = price*tx['padded']
        need(rpc.quotes==[source] and len(rpc.estimates)==1 and
             rpc.estimates==rpc.simulations and rpc.estimates[0]['minimum']==floor and
             rpc.estimates[0]['ids']==list(range(1,count+1)) and
             review['padded_gas_required']==tx['padded'] and review['maximum_cost_wei']==cost and
             not keeper.state.get('pending'),'Cost inputs or repeated probe')
        want = ('within_configured_caps',None) if allowed else ('blocked','conversion_uneconomic')
        need((review['state'],review['reason'])==want,'Cost decision')
        return dict(price_wei=price,cost_wei=cost,decision=review['reason'] or review['state'])


def run(args):
    need(sys.flags.isolated and sys.flags.dont_write_bytecode,'Use -I -B')
    root = args.capsule.resolve(strict=True)
    verify = runpy.run_path(str(ROOT/'rehearsal/popl-complete/rc1.py'))
    files, _, _, _ = verify['inventory'](root)
    need(verify['C']['verify_tree'](root, files)==TREE, 'RC1 assembly')
    sys.path[:0] = [str(root),str(ROOT)]
    from tests_python.test_exact_lp_conversion_capacity import ExactLPConversionCapacityTests
    from keeper import monitor, royalties
    for module in (monitor,royalties):
        need(Path(module.__file__).resolve().is_relative_to(root),'Keeper origin')
    raw = args.receipt.read_bytes()
    from hashlib import sha256
    proof = sha256(raw).hexdigest()
    need(proof=='1a239b0cf03cfeef5528c664231a076adb91c1e70b53fb58d0145b16cf3cdc88','Conversion proof')
    prior = json.loads(raw)
    results = []
    # Reuse only the dry fixture configuration and mocked signer tripwire.
    model = ExactLPConversionCapacityTests()
    try:
        model.setUp()
        for key in ('small','full'):
            sample = prior['observed'][key]
            row, = [a for a in prior['actions'] if a['step']=='convert '+str(sample['ids'])]
            budget = sample['minimum']//100
            ceiling = budget//row['padded']
            need(0 < ceiling < 1_000_000, 'Unexpected fixture threshold')
            results.append(dict(ids=sample['ids'],maximum_cost_wei=budget,
                checks=[check(model.cfg,sample,row,p,p==ceiling)
                        for p in (ceiling,ceiling+1,1_000_000)]))
        model.signer.assert_not_called()
    finally:
        model.doCleanups()
    with args.output.open('x',encoding='ascii',newline='\n') as f:
        json.dump(dict(assembly=TREE,input_sha256=proof,gas_to_output_bps=100,
                       simulated_only=True,submitted_transactions=0,results=results),
                  f,sort_keys=True,indent=2)
        f.write('\n')


if __name__=='__main__':
    parser = argparse.ArgumentParser(allow_abbrev=False)
    for param in ('capsule','receipt','output'):
        parser.add_argument('--'+param,type=Path,required=True)
    run(parser.parse_args())
