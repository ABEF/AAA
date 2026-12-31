"""Isolated VM check of the optional V12 relay against the original mixed-owner fixture."""
import argparse
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent/'popl-next')]
import maximum
import owners
from plan import need
from remaining import verify_release


def variant(template):
    # Reuse the same distribution, frozen source, independent rights scans,
    # negative controls, governance calls and both branches of testMaximum.
    code = owners.variant(template, True)
    def replace(key, new):
        nonlocal code
        need(code.count(key) == 1, 'Template changed: '+key[:60])
        code = code.replace(key, new)

    def span(first, after, replacement):
        start = code.index(first)
        replace(code[start:code.index(after, start)], replacement)

    relay = (HERE/'V12Relay.sol').read_text('ascii')
    replace('interface Vm {', relay[relay.index('interface IRelayAccess'):]+'\ninterface Vm {')
    replace('    System s;', '    V12Relay relay;\n    System s;')
    replace('        _atFreeze();', '''        _atFreeze();
        relay = new V12Relay(IRelayPeer(address(s.coordinator)),IRelayPeer(address(d.coordinator)));
        emit log_named_uint("relay runtime bytes",address(relay).code.length);''')
    span('    // Test-only call grouping.', '    error GroupFailed', '')
    replace('                uint256 pre=gasleft();\n                try this.pageGroup{gas:BOUND}(importing,slot,i,end,id)',
            '''                bytes32 prefix=importing?d.coordinator.importRoot(slot):s.coordinator.exportRoot(slot);
                uint256 pre=gasleft();
                try relay.pages{gas:BOUND}(id,importing,slot,i,end,prefix)''')
    replace('                if(slot==4 && i==32000) _interrupt(importing,slot,i,end,id);',
            '                if(slot==4 && i==32000) _interrupt(importing,slot,i,end,id,prefix);')
    replace('uint256 stop,bytes32 id) private','uint256 stop,bytes32 id,bytes32 prefix) private')
    span('        (bool success,bytes memory err) = address(this).call', '        require((importing ? c.importCursor', '''
        (bool success,bytes memory err) = address(relay).call{gas:BOUND}(
            abi.encodeCall(relay.pages,(id,importing,slot,cursor,stop,prefix)));
        require(!success && bytes4(err)==V12Relay.StaleProgress.selector,"stale cursor accepted");
''')
    span('    function _interruptFunding(', '    function _prepare()', '')
    span('    uint256 fundingCost;', '    function _reject(', (HERE/'RelayBacking.sol.inc').read_text('ascii'))
    return code


def check(out):
    evidence = HERE.parents[1]/'evidence/popl-next-20261230/HOLDERS.json'
    need(maximum.sha(evidence)=='a62c2482efc67169fcac411d14ffcd9359ca1452dbcb94ff0689671aa72d2ab8','Prior evidence')
    baseline = json.loads(evidence.read_bytes())['cases']['mixed']
    need(maximum.sha(out/'private-genesis.json')==baseline['genesis_sha256'],'Different fixture')
    log = (out/'private-run.txt').read_text('utf-8')
    for key in ('different holders','records','funding legs','parked ETH','parked ZZZ','shared state root',
                'frozen rights','restored rights','successor rights','effective owner payouts','backing',
                'positive funding legs','original page calls','outer groups','resume export','resume import',
                'fund checkpoint','return checkpoint'):
        matches = re.findall(r'^\s*'+re.escape(key)+r': (\S+)\s*$',log,re.M)
        need(matches==[str(baseline['observed'][key])], 'Baseline mismatch: '+key)
    for name in ('fund','return'):
        need(re.findall(r'^\s*'+name+r' groups: (\d+)\s*$',log,re.M)==['12'], 'Wrong leg groups')
    print('Matched mixed-owner baseline, including both branches, all backing, rights and payouts.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(allow_abbrev=False)
    for arg in ('cache','population','checkpoint','output','solc','forge'):
        parser.add_argument('--'+arg,type=Path,required=True)
    args = parser.parse_args()
    verify_release()
    maximum.run(args,adapt=variant)
    check(args.output)
