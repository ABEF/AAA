"""Rehearse RC1 escrow callbacks, partial import, approvals and pre-funding abort in memory."""
import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from rc_handoff import labels, need, read, runner, sha

STATE = 'f13f6982d689cb39b9b016ceebf5fff428df6e677af85671e029a94ccd0996e0'
TEMPLATE = '31a75d55b17253a21a26ca9450c3c24f48ce0ce26ff7b8ad467a2669c36842bb'

OWNER = """
interface Approvals {
    function safeTransferFrom(address,address,uint256) external;
    function getApproved(uint256) external view returns(address);
    function isApprovedForAll(address,address) external view returns(bool);
    function approve(address,uint256) external;
    function setApprovalForAll(address,bool) external;
}

// Model a custodian indexing deposits by collection and token on safe receipt.
// Simulated controls are isolated to the test harness.
contract Escrow {
    mapping(I => mapping(uint256 => address)) public beneficiary;
    uint256 public callbacks;
    address control;
    I source;
    function setup(I original) external {
        require(control==address(0));
        control=msg.sender;
        source=original;
    }
    function onERC721Received(address,address from,uint256 id,bytes calldata) external returns(bytes4) {
        require(msg.sender==address(source) && from!=address(0) && source.ownerOf(id)==address(this));
        beneficiary[source][id]=from;
        ++callbacks;
        return this.onERC721Received.selector;
    }
    function approve(I nft,address who,uint256 id) external {
        require(msg.sender==control);
        Approvals(address(nft)).approve(who,id);
    }
    function authorize(I nft,address who,bool active) external {
        require(msg.sender==control);
        Approvals(address(nft)).setApprovalForAll(who,active);
    }
    function withdraw(I nft,uint256 id) external {
        require(beneficiary[nft][id]==msg.sender,"no deposit");
        delete beneficiary[nft][id];
        nft.transferFrom(address(this),msg.sender,id);
    }
}
"""

CHECKS = """
    Escrow constant box=Escrow(address(0x751727));
    address constant delegate=address(0x751728);
    address constant other=address(0x751729);
    uint256 item;
    address depositor;

    function _blocked(I collection,string memory reason) private {
        vm.prank(depositor);
        (bool ok,bytes memory err)=address(box).call(abi.encodeCall(Escrow.withdraw,(collection,item)));
        require(!ok && keccak256(err)==keccak256(abi.encodeWithSignature(reason)), "withdraw blocker");
    }

    function _deposit() private {
        item=s.nft.tokenAtOrdinal(2);
        depositor=s.nft.ownerOf(item);
        require(address(box).code.length==0 && depositor!=address(box) && depositor!=delegate &&
            depositor!=other && depositor.code.length==0,"fixture owner");
        vm.etch(address(box),type(Escrow).runtimeCode);
        box.setup(s.nft);
        vm.prank(depositor);
        Approvals(address(s.nft)).safeTransferFrom(depositor,address(box),item);
        require(box.callbacks()==1 && box.beneficiary(s.nft,item)==depositor,"receipt");
        box.approve(s.nft,delegate,item);
        box.authorize(s.nft,delegate,true);
        // Independent, explicit approval on the empty importer.
        box.authorize(d.nft,other,true);
        require(d.nft.balanceOf(address(box))==0,"empty importer");
    }

    function _rightsOfItem() private view returns(bytes32) {
        return keccak256(abi.encode(s.vault.sharesOf(item),s.vault.contributionUSD(item),
            s.royalty.weightOf(item),s.royalty.activationOrdinal(item),
            s.rewards.claimable(item,address(0)),s.rewards.claimable(item,ZZZ),
            s.royalty.claimable(item,address(0)),s.royalty.claimable(item,s.royalty.assets(64))));
    }

    function _partial() private {
        require(s.coordinator.stateRoot()!=0 && d.coordinator.importCursor(0)==0,"export");
        bytes[] memory rows=new bytes[](3);
        for(uint256 i;i<3;i++) rows[i]=s.coordinator.moduleAt(0).canonicalExport(i);
        d.coordinator.importRows{gas:BOUND}(0,rows);
        require(d.coordinator.importCursor(0)==3 && d.nft.ownerOf(item)==address(box) &&
            s.nft.ownerOf(item)==address(box) && d.nft.mintOrdinalOf(item)==2,"import");
        Approvals dst=Approvals(address(d.nft));
        require(dst.getApproved(item)==address(0) && !dst.isApprovedForAll(address(box),delegate) &&
            dst.isApprovedForAll(address(box),other),"independent approvals");
        require(box.callbacks()==1 && box.beneficiary(d.nft,item)==address(0),"no registration");
        vm.prank(depositor);
        (bool ok,bytes memory err)=address(box).call(abi.encodeCall(Escrow.withdraw,(d.nft,item)));
        require(!ok && keccak256(err)==keccak256(abi.encodeWithSignature("Error(string)","no deposit")),
            "escrow cannot find replacement");
        box.authorize(d.nft,other,false);
        require(!dst.isApprovedForAll(address(box),other),"destination revoke");
        emit log_named_uint("imported NFT rows",d.coordinator.importCursor(0)-1);
        emit log_named_uint("additional callbacks",box.callbacks()-1);
    }

    function _restore() private {
        Approvals original=Approvals(address(s.nft));
        require(original.getApproved(item)==delegate && original.isApprovedForAll(address(box),delegate),
            "source before changes");
        box.authorize(s.nft,delegate,false);
        require(!original.isApprovedForAll(address(box),delegate) && original.getApproved(item)==delegate,
            "revoked all but specific remains");
        box.approve(s.nft,other,item);
        require(original.getApproved(item)==other,"frozen approval");
        _blocked(s.nft,"CanonicalLocked()");
        require(box.beneficiary(s.nft,item)==depositor,"deposit rollback");
        vm.prank(gov);
        s.coordinator.abort{gas:BOUND}();
        vm.prank(gov);
        s.coordinator.finishAbort{gas:BOUND}();
        require(s.access.canonicalState()==0 && s.access.paused() && d.access.canonicalState()==4 &&
            d.nft.ownerOf(item)==address(box) && s.nft.ownerOf(item)==address(box),"post abort state");
        uint256 branch=vm.snapshotState();
        vm.prank(other);
        s.nft.transferFrom(address(box),depositor,item);
        require(s.nft.ownerOf(item)==depositor && box.beneficiary(s.nft,item)==depositor,
            "transfer while paused leaves deposit");
        require(vm.revertToState(branch) && original.getApproved(item)==other,"branch");
        box.approve(s.nft,address(0),item);
        vm.prank(other);
        (bool ok,bytes memory err)=address(s.nft).call(abi.encodeCall(I.transferFrom,(address(box),depositor,item)));
        require(!ok && err.length>=4 && s.nft.ownerOf(item)==address(box),"revoked");
        vm.prank(depositor);
        box.withdraw(s.nft,item);
        require(box.beneficiary(s.nft,item)==address(0) && s.nft.ownerOf(item)==depositor,"release");
        emit log_named_uint("source approval exercised on discarded branch",1);
    }

    function testMaximum() public {
        _prepare();
        _freeze();
        bytes32 rights=_rightsOfItem();
        _pages(false);
        _partial();
        _restore();
        require(rights==_rightsOfItem(),"restored rights");
        emit log_named_bytes32("preserved item rights",rights);
        _pay(s.rewards,depositor,item,address(0));
        _pay(s.rewards,depositor,item,ZZZ);
        _pay(s.royalty,depositor,item,address(0));
        _pay(s.royalty,depositor,item,s.royalty.assets(64));
        emit log_named_uint("beneficiary payouts",4);
    }
}
"""


def main(a):
    read(a.forge, '8500da38f541a1ebd5b97a34c8c5b9b057eba5ad160c657a5224b4e1c8f8e101')
    read(a.solc, '537fd8d8d4a0433a971bf456fc06f7b021cdcee27b252f74da49e0d8559aeb67')
    seed = read(a.fixture/'private-genesis.json', STATE)
    template = read(a.fixture/'test/Maximum.t.sol', TEMPLATE).decode('ascii')
    test = template[:template.index('// Test harness fragment')]
    test = test.replace('interface Vm {', 'interface Vm {\n    function etch(address,bytes calldata) external;')
    test = test.replace('contract MaximumTest {', OWNER+'\ncontract MaximumTest {')
    test += template[template.index('    function _prepare()'):template.index('        bytes32 current=n.deployment;')]
    test = test.replace('_redistribute();', '_deposit();')
    test += template[template.index('        vm.prank(gov);\n        s.access.startPreparation'):
                     template.index('    function _holder(')]
    test = test.replace('if(slot==4 && i==32000) _interrupt(importing,slot,i,end,id);', '')
    test += template[template.index('    function _balance('):template.index('    function verifyLeg(')]
    test += template[template.index('    function _pay('):template.index('    function _prove(')] + CHECKS
    a.output.mkdir(exist_ok=False)
    result = labels(runner(a, 'escrow', seed, test))
    for k, expected in [('records',72104), ('imported NFT rows',2), ('additional callbacks',0),
                        ('beneficiary payouts',4), ('source approval exercised on discarded branch',1)]:
        need(int(result[k]) == expected, 'Unexpected result')
    receipt = a.output/'escrow/private-run.txt'
    proof = dict(state=STATE, template=TEMPLATE, harness=sha(test.encode('ascii')),
                 script=sha(Path(__file__).read_bytes()), receipt=sha(receipt.read_bytes()), observed=result,
                 scope='One synthetic callback-indexed escrow. Full export, NFT header and two rows only, '
                       'abort before funding. No commit, funded rollback, real custody or fee qualification.',
                 deployment=False, submitted_transactions=0, sealing=False, production_approved=False)
    with (a.output/'result.json').open('x',encoding='ascii') as f:
        json.dump(proof, f, sort_keys=True, indent=2)
    print('Escrow and pre-funding abort checked',result)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(allow_abbrev=False)
    for name in ('fixture','forge','solc','output'):
        parser.add_argument('--'+name, type=Path, required=True)
    main(parser.parse_args())
