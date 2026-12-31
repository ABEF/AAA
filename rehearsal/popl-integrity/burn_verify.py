"""One isolated burn/reserve check on the existing guarded allocation. No RPC, keys or deployments."""
import argparse
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import turnover
from turnover import maximum, need, plan


def build(template, out):
    state = plan.pinned(out/'private-genesis.json', turnover.GENESIS, 20 << 20)
    need(all(f'0x{i:040x}' not in state['alloc'] for i in range(0xb170, 0xb178)), 'Lab collision')
    code = template[:template.index('        // Finish each admitted currency')]
    code = code.replace('contract MaximumTest {', (HERE/'burn_verify.sol.inc').read_text('ascii'))
    return code + '    }\n}\n'


if __name__ == '__main__':
    parser = argparse.ArgumentParser(allow_abbrev=False)
    for arg in ('cache','population','checkpoint','output','solc','forge'):
        parser.add_argument('--'+arg, type=Path, required=True)
    args = parser.parse_args()
    turnover.validate()
    paths = json.loads((plan.ROOT/'release/popl.json').read_bytes())['sources']
    original = plan.pinned(plan.BUILD/'compiler-input.json.gz',plan.INPUT)['sources']
    for name in ('ZZZBuyback','ZZZFeeController','ZZZLiquidityManager','libraries/ExactAsset'):
        key = 'src/'+name+'.sol'
        need((plan.ROOT/paths.get(key,key)).read_bytes()==original[key]['content'].encode(), 'Drift '+key)
    args.output.parent.mkdir(exist_ok=True,parents=True)
    maximum.run(args,adapt=lambda source:build(source,args.output))
    text = (args.output/'private-run.txt').read_text('utf-8')
    for key in ('ETH input','ETH burned ZZZ','direct burned ZZZ','rollbacks'):
        values = re.findall('^  '+key+r': (\d+)$',text,re.M)
        need(len(values)==1 and int(values[0])>0, 'Missing measurement '+key)
