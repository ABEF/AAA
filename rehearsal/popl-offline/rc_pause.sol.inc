// SPDX-License-Identifier: MIT
pragma solidity 0.8.26;
interface Vm {
    struct Log { bytes32[] topics; bytes data; address emitter; }
    function chainId(uint256) external;
    function warp(uint256) external;
    function prank(address) external;
    function loadAllocs(string calldata) external;
    function recordLogs() external;
    function getRecordedLogs() external returns(Log[] memory);
}
interface Access {
    function bootstrap() external view returns(address);
    function governance() external view returns(address);
    function keepers(address) external view returns(bool);
    function guardians(address) external view returns(bool);
    function canConfigure(address) external view returns(bool);
    function isSealed() external view returns(bool);
    function paused() external view returns(bool);
    function setPaused(bool) external;
}
interface NFT {
    function access() external view returns(address);
    function royaltyRewards() external view returns(address);
    function mintedCount() external view returns(uint256);
    function mintPaused() external view returns(bool);
    function setMintPaused(bool) external;
    function setMintEnd(uint64) external;
}
interface Ledger {
    function nft() external view returns(address);
    function canonicalController() external view returns(address);
    function mintEnd() external view returns(uint64);
    function mintEndRevision() external view returns(uint64);
    function royaltiesOpenAt() external view returns(uint256);
    function royaltiesOpen() external view returns(bool);
    function accounted(address) external view returns(uint256);
    function activationCount() external view returns(uint256);
    function totalWeight() external view returns(uint256);
}

contract ClosedSetup {
    Vm constant vm = Vm(address(uint160(uint256(keccak256("hevm cheat code")))));
    CONSTANTS
    event log_named_bytes32(string key, bytes32 value);

    function unchanged() private view {
        require(!Access(ctrl).isSealed() && Access(ctrl).bootstrap()==boot && Access(ctrl).governance()==gov,
                "control drift");
        require(NFT(collection).access()==ctrl && NFT(collection).royaltyRewards()==ledger
                && Ledger(ledger).nft()==collection && Ledger(ledger).canonicalController()==ctrl,"bindings");
        require(Access(ctrl).guardians(guardian) && Access(ctrl).keepers(keeper),"grants");
        require(NFT(collection).mintedCount()==0 && Ledger(ledger).activationCount()==0
                && Ledger(ledger).totalWeight()==0 && Ledger(ledger).accounted(address(0))==0,"rights");
        require(ctrl.balance==0 && collection.balance==0 && ledger.balance==17 && boot.balance==0
                && gov.balance==0 && keeper.balance==0 && guardian.balance==0,"balance drift");
    }
    function checkPause(address actor,bool mint,bool state,bool expected) private {
        bool protocolBefore = Access(ctrl).paused();
        bool saleBefore = NFT(collection).mintPaused();
        address target = mint ? collection : ctrl;
        bytes memory data = mint ? abi.encodeCall(NFT.setMintPaused,(state)) : abi.encodeCall(Access.setPaused,(state));
        vm.recordLogs();
        vm.prank(actor);
        (bool success,bytes memory response) = target.call(data);
        Vm.Log[] memory rows = vm.getRecordedLogs();
        require(success==expected,"caller");
        if (success) {
            require(response.length==0 && rows.length==1 && rows[0].emitter==target
                    && rows[0].topics.length==1 && rows[0].topics[0]==(mint ?
                       keccak256("MintPauseChanged(bool)") : keccak256("PauseChanged(bool)"))
                    && keccak256(rows[0].data)==keccak256(abi.encode(state)), "pause event");
        } else {
            require(rows.length==0 && keccak256(response)==keccak256(abi.encodeWithSignature("Unauthorized()")),
                    "authority refusal");
        }
        require(Access(ctrl).paused()==(expected && !mint ? state : protocolBefore)
                && NFT(collection).mintPaused()==(expected && mint ? state : saleBefore),"independent controls");
        unchanged();
    }
    function testMaximum() public {
        vm.chainId(4663);
        vm.loadAllocs("private-genesis.json");
        vm.warp(50);
        unchanged();
        require(!Access(ctrl).paused() && !NFT(collection).mintPaused() && Ledger(ledger).mintEnd()==0
                && Ledger(ledger).mintEndRevision()==0 && Ledger(ledger).royaltiesOpenAt()==0,"start");
        require(Access(ctrl).canConfigure(boot) && !Access(ctrl).canConfigure(gov)
                && !Access(ctrl).canConfigure(keeper) && !Access(ctrl).canConfigure(guardian),"bootstrap");
        checkPause(keeper,false,true,false);
        checkPause(guardian,false,true,true);
        checkPause(guardian,false,false,false);
        checkPause(gov,false,false,true);
        checkPause(gov,false,true,true);
        checkPause(boot,false,false,true);
        checkPause(boot,false,true,true);
        checkPause(guardian,true,true,false);
        checkPause(gov,true,true,false);
        checkPause(keeper,true,true,false);
        checkPause(boot,true,true,true);
        checkPause(boot,true,false,true);
        checkPause(boot,true,true,true);
        uint64 end = 399;
        bytes memory data = abi.encodeCall(NFT.setMintEnd,(end));
        require(keccak256(data)==keccak256(hex"DEADLINE"),"reviewed deadline");
        vm.recordLogs();
        vm.prank(boot);
        NFT(collection).setMintEnd(end);
        Vm.Log[] memory rows = vm.getRecordedLogs();
        require(rows.length==1 && rows[0].emitter==ledger && rows[0].topics.length==1
                && rows[0].topics[0]==keccak256("MintEndConfigured(uint64,uint256)")
                && keccak256(rows[0].data)==keccak256(abi.encode(end,uint256(end)+1 hours)),"deadline event");
        require(Ledger(ledger).mintEnd()==end && Ledger(ledger).mintEndRevision()==1
                && Ledger(ledger).royaltiesOpenAt()==3999 && !Ledger(ledger).royaltiesOpen(),"deadline");
        require(Access(ctrl).paused() && NFT(collection).mintPaused(),"both stops");
        unchanged();
        emit log_named_bytes32("global",keccak256("PauseChanged(bool)"));
        emit log_named_bytes32("mint",keccak256("MintPauseChanged(bool)"));
        emit log_named_bytes32("deadline",keccak256("MintEndConfigured(uint64,uint256)"));
    }
}
