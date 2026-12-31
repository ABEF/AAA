"""V12 isolated cold group measurements and four rollback/split probes. No RPC."""
import argparse
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import grouped
import maximum
from plan import need
import replay_relay


def variant(template):
    code = replay_relay.variant(template)

    def replace(key, value):
        nonlocal code
        need(code.count(key)==1, 'Template changed: '+key[:80])
        code = code.replace(key, value)

    control = (HERE/'ColdSentinel.sol').read_text('ascii')
    replace('interface Vm {', control[control.index('contract ColdSentinel'):]+'\ninterface Vm {')
    replace('    function testMaximum() public {', (HERE/'ColdSplits.sol.inc').read_text('ascii')+
            '\n    function testMaximum() public {\n        _isolation();')
    # The unchanged prior three rights scans and payout checks have their own
    # evidence. Match that input, shared snapshot root and backing digest here.
    replace('        beforeRights=_rights(false);\n        emit log_named_bytes32("frozen rights",beforeRights);','')
    replace('        _prove(true);','')
    replace('        _prove(false);\n        emit log_named_uint("effective owner payouts",8);','')
    replace('            uint256 count=s.coordinator.recordCount(slot);',
            '            uint256 peakSlot;\n            uint256 count=s.coordinator.recordCount(slot);')
    replace('                uint256 pre=gasleft();\n                try relay.pages', '''                bool probe=slot==3 && i==1024;
                uint256 saved=probe?vm.snapshotState():0;
                uint256 pre=gasleft();
                try relay.pages''')
    replace('                if(used>high) high=used;', '''                if(used>peakSlot)peakSlot=used;
                if(probe)_pageSplit(importing,slot,i,end,id,prefix,used,saved);
                if(used>high) high=used;''')
    replace('            if(importing)require(s.coordinator.exportRoot', '''            _slotPeak(importing?"import":"export",slot,peakSlot);
            if(importing)require(s.coordinator.exportRoot''')
    replace('            uint256 length=s.coordinator.assetCount(slot);',
            '            uint256 peakSlot;\n            uint256 length=s.coordinator.assetCount(slot);')
    replace('                uint256 pre=gasleft();\n                relay.backing', '''                bool probe=slot==4 && start==8;
                uint256 saved=probe?vm.snapshotState():0;
                uint256 pre=gasleft();
                relay.backing''')
    replace('                if(used>peakLeg) peakLeg=used;', '''                if(used>peakSlot)peakSlot=used;
                if(probe)_legSplit(undo,slot,indices,id,root,used,saved,check);
                if(used>peakLeg) peakLeg=used;''')
    replace('        }\n        emit log_named_uint(undo?"return groups"', '''            _slotPeak(undo?"return":"fund",slot,peakSlot);
        }
        emit log_named_uint(undo?"return groups"''')
    return code


def check(out):
    evidence = HERE.parents[1]/'evidence/popl-next-20261230/HOLDERS.json'
    need(maximum.sha(evidence)=='a62c2482efc67169fcac411d14ffcd9359ca1452dbcb94ff0689671aa72d2ab8','Prior evidence')
    baseline = json.loads(evidence.read_bytes())['cases']['mixed']
    need(maximum.sha(out/'private-genesis.json')==baseline['genesis_sha256'],'Different fixture')
    log = (out/'private-run.txt').read_text('utf-8')
    need(log.count('[PASS] testMaximum()')==1 and '1 passed; 0 failed; 0 skipped' in log,'Incomplete replay')
    rows = re.findall(r'^  ([a-zA-Z0-9 ]+): (0x[a-f0-9]+|[0-9]+)$',log,re.M)
    data = {k:int(v) if v.isdigit() else v for k,v in rows}
    need(len(data)==len(rows),'Duplicate key')
    for key in ('different holders','records','funding legs','parked ETH','parked ZZZ','shared state root',
                'positive funding legs','original page calls','outer groups','resume export','resume import',
                'fund checkpoint','return checkpoint','backing'):
        need(data[key]==baseline['observed'][key], 'Different '+key)
    need(data['first read']==data['next call read']>data['second read']+1900, 'Isolation control')
    for stage in ('export','import','fund','return'):
        slots = range(6) if stage in ('export','import') else (1,3,4,5)
        high = max(data[f'{stage} peak {slot}'] for slot in slots)
        need(data[stage+' group high']==high and high<=19_000_000, 'Group bound')
        need(data[stage+' cap']==data[stage+' original']*3//4 and
             max(data[stage+' left'],data[stage+' right'])<data[stage+' cap'], 'Smaller group check')
    return data


if __name__ == '__main__':
    parser = argparse.ArgumentParser(allow_abbrev=False)
    for arg in ('cache','population','checkpoint','output','solc','forge'):
        parser.add_argument('--'+arg,type=Path,required=True)
    args = parser.parse_args()
    grouped.verify_inputs()
    maximum.run(args,adapt=variant)
    check(args.output)
    print('Isolated group measurements, two terminal states and four split recoveries verified.')
