"""Exercise turnover and crossed nominations in a synthetic V12 VM, without keys or RPC."""
import argparse
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
REPLAY = HERE.parent/'v12-replacement'
sys.path.insert(0,str(REPLAY))
import maximum
import plan
from plan import need

GENESIS = '74237375134d2630c8e53d691cf60f5401490f229e18956b8ee866fd85ab681d'
TEMPLATE = '36b31173aef17f7df413df2477707cf411ebeda3290f22f00f4e6e4d90cf9e0d'


def validate():
    need(maximum.sha(REPLAY/'Maximum.t.sol') == TEMPLATE,'Review test harness changes')
    paths = json.loads((plan.ROOT/'release/popl.json').read_bytes())['sources']
    original = plan.pinned(plan.BUILD/'compiler-input.json.gz',plan.INPUT)['sources']
    for key in ('src/ZZZNFT.sol','src/ZZZAccessController.sol','src/ZZZProtocolPolicy.sol','src/base/ZZZModule.sol'):
        path = plan.ROOT/paths.get(key,key)
        need(path.read_bytes() == original[key]['content'].encode(),'Source drift '+key)


def variant(template, out):
    # Reuse the pre-populated allocation, not the E18 transactions.
    genesis = plan.pinned(out/'private-genesis.json',GENESIS,20<<20)
    addresses = sorted(x for x,r in genesis['alloc'].items() if len(r['code'])>2)
    need(len(addresses)==157 and all(re.fullmatch('0x[a-f0-9]{40}',x) for x in addresses),'Witness identities')
    for actor in range(0xb100,0xb107):
        need(f'0x{actor:040x}' not in genesis['alloc'],'Existing actor')
    watch = ','.join('address(uint160(0x00'+x[2:]+'))' for x in addresses)
    code = template[:template.index('        // Finish each admitted currency')]
    code = code.replace('contract MaximumTest {',(HERE/'turnover.sol.inc').read_text('ascii'))
    return code+'''
    }
    function _untouched(address[157] memory watch,uint256[157] memory balances) private {
        // Positive control in each branch. Empty recordings must not pass as
        // proof of zero writes when the inner wallet call is isolated.
        (,bytes32[] memory written)=recorder.accesses(address(policy));
        require(written.length>0,"missing policy writes");
        (,written)=recorder.accesses(address(control));
        require(written.length>0,"missing controller writes");
        uint256 count;
        for(uint256 i;i<watch.length;i++) {
            address who=watch[i];
            require(who.balance==balances[i],"native balance changed");
            if(who==address(control)||who==address(policy))continue;
            (,bytes32[] memory writes)=recorder.accesses(who);
            require(writes.length==0,"unexpected contract write");
            ++count;
        }
        require(count==155,"watch coverage");
        require(s.liquidity.secondaryId(s.vault.group(bucket).main)==9,"portfolio");
    }
    function testMaximum() public {
        _prepare();
        address[157] memory watch=['''+watch+'''];
        uint256[157] memory balances;
        for(uint256 i;i<watch.length;i++)balances[i]=watch[i].balance;
        recorder.record();
        _turn();
        _untouched(watch,balances);
        uint256 saved=vm.snapshotState();
        recorder.record();
        _race(false);
        _untouched(watch,balances);
        require(vm.revertToState(saved),"fork");
        recorder.record();
        _race(true);
        _untouched(watch,balances);
        emit log_named_uint("protected storage accounts",155);
    }
}
'''


if __name__ == '__main__':
    parser = argparse.ArgumentParser(allow_abbrev=False)
    for arg in ('cache','population','checkpoint','output','solc','forge'):
        parser.add_argument('--'+arg,type=Path,required=True)
    args = parser.parse_args()
    validate()
    args.output.parent.mkdir(exist_ok=True,parents=True)
    maximum.run(args,adapt=lambda source:variant(source,args.output))
    text = (args.output/'private-run.txt').read_text('utf-8')
    for label, expected in (('cancel first revision',3),('accept first revision',6),('protected storage accounts',155)):
        need(re.findall('^  '+label+r': (\d+)$',text,re.M)==[str(expected)],label)
