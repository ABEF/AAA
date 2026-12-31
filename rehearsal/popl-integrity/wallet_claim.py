"""Only the existing 1,000-NFT synthetic allocation and explicitly capped offline VM calls."""
import argparse
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import turnover
from turnover import maximum, need, plan, REPLAY


def build(template, out):
    state = plan.pinned(out/'private-genesis.json', turnover.GENESIS, 20<<20)
    need(all(f'0x{i:040x}' not in state['alloc'] for i in range(0x71a1,0x71a4)), 'Wallet collision')
    code = template[:template.index('        Notice memory n=Notice(')]
    code = code.replace('contract MaximumTest {', (HERE/'wallet_claim.sol.inc').read_text('ascii'))
    return code + '    }\n}\n'


if __name__ == '__main__':
    parser = argparse.ArgumentParser(allow_abbrev=False)
    for arg in ('cache','population','checkpoint','output','solc','forge'):
        parser.add_argument('--'+arg,type=Path,required=True)
    args = parser.parse_args()
    turnover.validate()
    paths = json.loads((plan.ROOT/'release/popl.json').read_bytes())['sources']
    original = plan.pinned(plan.BUILD/'compiler-input.json.gz',plan.INPUT)['sources']
    for name in ('ZZZClaimRouter','ZZZRoyaltyRewards','ZZZRewards','libraries/ExactToken'):
        key = 'src/'+name+'.sol'
        need((plan.ROOT/paths.get(key,key)).read_bytes()==original[key]['content'].encode(), 'Drift '+key)
    args.output.parent.mkdir(exist_ok=True,parents=True)
    maximum.run(args,adapt=lambda source:build(source,args.output))
    text = (args.output/'private-run.txt').read_text('utf-8')
    for key in ('mixed','healthy','remainder','new owner','LP ETH','LP ZZZ','royalty ETH','royalty token'):
        values = re.findall('^  '+key+r': (\d+)$',text,re.M)
        need(len(values)==1 and int(values[0])>0, 'Missing measurement '+key)
