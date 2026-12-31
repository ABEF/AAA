"""Two new V12 ownership topologies over the admitted offline maximum workload."""
from pathlib import Path
import argparse
import sys
HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'v12-replacement'))
import maximum


def variant(template, mixed):
    code = template
    def replace(key, new):
        nonlocal code
        maximum.need(code.count(key)==1, 'Unexpected template for '+key)
        code = code.replace(key,new)
    replace('interface I {','interface I {\n    function transferFrom(address,address,uint256) external;')
    fragment = (HERE/'Holders.sol').read_text('ascii').replace('MIXED_VALUE', 'true' if mixed else 'false')
    replace('    function _prepare() internal {',fragment+'\n    function _prepare() internal {')
    replace('        bucket=s.vault.', '        _redistribute();\n        bucket=s.vault.')
    replace('        _freeze();','        _freeze();\n        _atFreeze();')
    replace('            h=keccak256(abi.encode(h,id,x.nft.ownerOf(id)', '''            address holder=_recipient(i);
            require(x.nft.ownerOf(id)==holder && x.nft.balanceOf(holder)==(MIXED && i<=500?5:1),"owner distribution");
            h=keccak256(abi.encode(h,id,x.nft.ownerOf(id)''')
    replace('        uint256 high;', '        uint256 measured;\n        uint256 high;')
    replace('                groups++;','''                measured+=used;
                if(slot==4 && i==32000) _interrupt(importing,slot,i,end,id);
                groups++;''')
    replace('        if(high>peak)', '''        emit log_named_uint(importing?"import group sum":"export group sum",measured);
        if(high>peak)''')
    replace('    function _fund(bool undo) internal {', '    uint256 fundingCost;\n    function _fund(bool undo) internal {\n        fundingCost=0;')
    replace('                if(undo)s.coordinator.returnFunds','                uint256 pre=gasleft();\n                if(undo)s.coordinator.returnFunds')
    replace('                require(s.coordinator.funded(slot,index)', '''                fundingCost+=pre-gasleft();
                if(count==35)_interruptFunding(undo,slot,index);
                require(s.coordinator.funded(slot,index)''')
    replace('        require(count==legs,','        emit log_named_uint(undo?"return sum":"fund sum",fundingCost);\n        require(count==legs,')
    # Give every funding verification its own stack and gas bound.
    leg = code[code.index('                (address token,uint256 amount)='):code.index('                count++;')]
    replace(leg,'                h=this.verifyLeg{gas:BOUND}(undo,slot,index,count,h);\n')
    replace('    uint256 fundingCost;', '''    uint256 fundingCost;
    function verifyLeg(bool undo,uint8 slot,uint256 index,uint256 count,bytes32 h) external returns(bytes32) {
        require(msg.sender==address(this),"self only");
''' + leg + '        return h;\n    }')
    for action in ('commit','abort','finishAbort'):
        key = '        vm.prank(gov);\n        s.coordinator.'+action+'{gas:BOUND}();'
        replace(key,'        uint256 '+action+'Before=gasleft();\n'+key+
                '\n        emit log_named_uint("'+action+' delta",'+action+'Before-gasleft());')
    return code


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    for arg in ('cache','population','checkpoint','output','solc','forge'):
        parser.add_argument('--'+arg,type=Path,required=True)
    parser.add_argument('--layout',choices=('distinct','mixed'),required=True)
    args = parser.parse_args()
    maximum.run(args,adapt=lambda source:variant(source,args.layout=='mixed'))
