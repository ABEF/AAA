"""V12 isolated immutable cutoff, late payments and contract-owner release rehearsal."""
import argparse
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import maximum
from plan import need
import replay_relay


def variant(template):
    code = replay_relay.variant(template)

    def replace(key,new):
        nonlocal code
        need(code.count(key)==1, 'Template changed: '+key[:70])
        code = code.replace(key,new)

    replace('contract MaximumTest {', (HERE/'HolderLifecycle.sol.inc').read_text('ascii')
            + '\ncontract MaximumTest is HolderLifecycle {\n'+(HERE/'LateReceipts.sol.inc').read_text('ascii'))
    replace('function _recipient(uint256 ordinal) private pure returns (address) {',
            '''function _recipient(uint256 ordinal) private view returns (address) {
        if(ordinal==501) return address(single);
        if(ordinal==502) return address(threshold);
        if(ordinal==503) return address(dual);''')
    replace('        _redistribute();','''        _wallets(s.nft,d.nft);
        _redistribute();''')
    replace('require(from!=to && to.code.length==0,"unexpected owner");',
            '''require(from!=to && (to.code.length!=0)==(i>=501 && i<=503),"unexpected owner");
            if(i==503){
                vm.prank(from);
                s.nft.transferFrom(from,address(oldOnly),id);
                oldOnly.withdraw(s.nft,id,from);
                require(s.nft.ownerOf(id)==from,"legacy withdrawal before freeze");
            }''')
    replace('        _freeze();\n        _atFreeze();','        _capture();\n        _atFreeze();')
    replace('        s.coordinator.freeze{gas:BOUND}();','''        s.coordinator.freeze{gas:BOUND}();
        _payInbox(s.royalty,4*weight);
        _payInbox(d.royalty,2*weight);
        _reject(s.royalty,abi.encodeCall(LateReceipts.forwardLate,(currency)));''')
    replace('        _fund(false);','''        _payInbox(s.royalty,5*weight);
        _fund(false);
        _payInbox(d.royalty,3*weight);''')
    replace('        _fund(true);','        _abortLock();\n        _fund(true);\n        _abortLock();')
    # Before funding the frozen source physically holds four late units per
    # ticket. After recovery remove exactly twenty NEW units per weight from
    # each claim for comparison to the frozen digest, never any LP amount.
    replace('require(_balance(a,address(x.royalty))==debt,"royalty backing");',
            '''uint256 extra=earned==0 && (a==address(0) || a==currency)?4*weight:0;
            require(_balance(a,address(x.royalty))==debt+extra,"royalty backing");
            debt-=_excess(a)*weight;''')
    replace('for(uint256 k;k<65;k++)h=keccak256(abi.encode(h,x.royalty.claimable(id,token[k])));',
            '''uint256 w=x.royalty.weightOf(id);
            for(uint256 k;k<65;k++)h=keccak256(abi.encode(h,x.royalty.claimable(id,token[k])-_excess(token[k])*w));''')
    for flag in ('true','false'):
        replace('        _prove('+flag+');','        _late('+flag+');\n        _prove('+flag+');\n        _releaseChecks('+flag+');')
    return code


if __name__ == '__main__':
    parser = argparse.ArgumentParser(allow_abbrev=False)
    for arg in ('cache','population','checkpoint','output','solc','forge'):
        parser.add_argument('--'+arg,type=Path,required=True)
    args = parser.parse_args()
    replay_relay.verify_release()
    maximum.run(args,adapt=variant)
