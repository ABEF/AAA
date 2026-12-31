"""Verify which paused RC1 review is affected by invalidating parking. Synthetic calls only."""
import argparse
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
from rc_handoff import HARNESS, read, need, labels, runner

STATE = 'f13f6982d689cb39b9b016ceebf5fff428df6e677af85671e029a94ccd0996e0'


def main(a):
    read(a.forge,'8500da38f541a1ebd5b97a34c8c5b9b057eba5ad160c657a5224b4e1c8f8e101')
    read(a.solc,'537fd8d8d4a0433a971bf456fc06f7b021cdcee27b252f74da49e0d8559aeb67')
    seed = read(a.state,STATE)
    template = read(a.fixture/'test/Maximum.t.sol',HARNESS).decode('ascii')
    header = template[:template.index('// Test harness fragment')]
    header = header.replace('interface I {','''interface I {
    function emergencyCustodyHash(uint256) external view returns(bytes32);
    function consolidationCustodyHash(uint256) external view returns(bytes32);
    function invalidateParking(uint256) external;''')
    setup = template[template.index('        vm.chainId('):template.index('        _redistribute();')]
    test = header + '    function testMaximum() public {\n' + setup + """
        vm.prank(gov);
        s.access.setPaused(true);
        bucket=s.vault.bucketAt(0);
        Group memory g=s.vault.group(bucket);
        require(g.main==8 && s.liquidity.secondaryId(g.main)==9,"expected both positions");
        uint64 nonce=s.migration.parkingNonce(bucket);
        uint64 epoch=s.migration.custodyEpoch(bucket);
        bytes32 same=s.migration.consolidationCustodyHash(bucket);
        bytes32 replace=s.migration.emergencyCustodyHash(bucket);
        require(same!=replace && same!=0 && replace!=0,"domains");
        (bool ok,bytes memory err)=address(s.migration).call(abi.encodeCall(I.invalidateParking,(bucket)));
        require(!ok && keccak256(err)==keccak256(abi.encodeWithSignature("Unauthorized()")),"authority");
        vm.prank(gov);
        s.migration.invalidateParking{gas:BOUND}(bucket);
        require(s.access.paused() && s.migration.parkingNonce(bucket)==nonce+1
            && epoch==s.migration.custodyEpoch(bucket),"unexpected counter");
        require(s.migration.consolidationCustodyHash(bucket)!=same,"stale consolidation");
        require(s.migration.emergencyCustodyHash(bucket)==replace,"emergency hash changed");
        emit log_named_uint("nonce delta",1);
    }
}
"""
    a.output.mkdir(exist_ok=False)
    log = runner(a,'invalidation',seed,test)
    need(labels(log)=={'nonce delta':'1'},'Missing proof')


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    for arg in ('fixture','state','forge','solc','output'):
        parser.add_argument('--'+arg,type=Path,required=True)
    main(parser.parse_args())
