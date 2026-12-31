// SPDX-License-Identifier: MIT
pragma solidity 0.8.26;

// Isolated, synthetic authority changes. No wallet signature or transaction transport.
INTERFACES
struct Sale {uint128 price; address recipient; address pending; uint64 rev;}
struct Notice {uint256 chain; address target; bytes32 commitment; bytes32 review;}
interface Role {
    function pendingGovernance() external view returns(address);
    function canConfigure(address) external view returns(bool);
    function keepers(address) external view returns(bool);
    function keeperAuthorized(address) external view returns(bool);
    function guardians(address) external view returns(bool);
    function paused() external view returns(bool);
    function setPaused(bool) external;
    function setKeeper(address,bool) external;
    function setGuardian(address,bool) external;
    function resetObservation(uint256) external;
    function preparationHash() external view returns(bytes32);
    function preparationActive() external view returns(bool);
    function startPreparation(Notice calldata) external;
    function cancelPreparation(bytes32) external;
    function salePolicy() external view returns(Sale memory);
    function proposeMintRecipient(address,bytes32) external;
    function acceptMintRecipient() external;
}

contract Turnover {
    Vm constant vm=Vm(address(uint160(uint256(keccak256("hevm cheat code")))));
    event log_named_uint(string name,uint256 value);
    event log_named_bytes32(string name,bytes32 value);
    ADDRESS_CONSTANTS
    Role constant control=Role(address(access));
    address constant OLD=address(0x671101);
    address constant NEW=address(0x671102);
    address constant REPLACEMENT=address(0x671103);
    bytes4 constant DENIED=bytes4(keccak256("Unauthorized()"));
    bytes4 constant LOCKED=bytes4(keccak256("Preparing()"));
    bytes4 constant INVALID=bytes4(keccak256("InvalidConfiguration()"));
    address gov;
    uint256 bucket;
    uint256 refusals;
    BOOKS
    HOLDERS
    function rights() private view returns(bytes32) {
        Position memory p=vault.group(bucket);
        uint256 other=liquidity.secondaryId(p.main);
        require(other!=0 && lp(p.main)>0 && lp(other)>0,"two active legs");
        return keccak256(abi.encode(holderSet(999),p,other,lp(p.main),lp(other),
            books(address(0),p.idleETH),books(address(zzz),p.idleZZZ),
            address(royalty).balance,zzz.balanceOf(address(royalty))));
    }
    function callAs(address who,address target,bytes memory payload,bytes4 err) private {
        vm.prank(who);
        (bool success,bytes memory data)=target.call(payload);
        if(err==bytes4(0))require(success && data.length==0,"acceptance");
        else {
            require(!success && data.length==4 && bytes4(data)==err,"expected error");
            ++refusals;
        }
    }
    function nominate(address who,uint256 n) private {
        vm.prank(gov);
        access.proposeGovernance(who);
        vm.prank(gov);
        policy.proposeMintRecipient(who,bytes32(n));
        require(control.pendingGovernance()==who && policy.salePolicy().pending==who,"nominees");
    }
    function overlap() private {
        vm.prank(gov);
        control.setKeeper(OLD,true);
        vm.prank(gov);
        control.setGuardian(OLD,true);
        nominate(OLD,1);
        Notice memory same=Notice(4663,address(0x671104),bytes32(uint256(1)),bytes32(uint256(2)));
        require(same.target.code.length==0,"notice only");
        vm.prank(gov);
        control.startPreparation(same);
        bytes32 first=control.preparationHash();
        vm.prank(gov);
        control.cancelPreparation(first);
        vm.prank(gov);
        control.startPreparation(same);
        bytes32 second=control.preparationHash();
        require(first!=second && control.keeperAuthorized(OLD),"preparing");
        callAs(gov,address(access),abi.encodeCall(Role.cancelPreparation,(first)),INVALID);
        callAs(OLD,address(confirm),abi.encodeCall(Role.resetObservation,(bucket)),LOCKED);
        callAs(OLD,address(policy),abi.encodeCall(Role.acceptMintRecipient,()),LOCKED);
        callAs(gov,address(access),abi.encodeCall(Role.setKeeper,(OLD,false)),DENIED);
        vm.prank(gov);
        control.cancelPreparation(second);
        require(!control.preparationActive() && control.preparationHash()==second,"notice clear");
        vm.prank(gov);
        control.setKeeper(OLD,false);
        require(!control.keepers(OLD) && !control.keeperAuthorized(OLD) && control.guardians(OLD),"residual role");
        callAs(OLD,address(confirm),abi.encodeCall(Role.resetObservation,(bucket)),DENIED);
        vm.prank(OLD);
        control.setPaused(true);
        callAs(OLD,address(access),abi.encodeCall(Role.setPaused,(false)),DENIED);
        vm.prank(gov);
        control.setGuardian(OLD,false);
        callAs(OLD,address(access),abi.encodeCall(Role.setPaused,(true)),DENIED);
        require(control.paused() && !control.guardians(OLD) && control.pendingGovernance()==OLD &&
            policy.salePolicy().pending==OLD,"nominations survive");
    }
    function reordered() private {
        // Record payloads before governance attempts to cancel them.
        bytes memory acceptRole=abi.encodeCall(Read.acceptGovernance,());
        bytes memory acceptPayment=abi.encodeCall(Role.acceptMintRecipient,());
        bytes memory clearRole=abi.encodeCall(Read.proposeGovernance,(address(0)));
        bytes memory clearPayment=abi.encodeCall(Role.proposeMintRecipient,(address(0),bytes32(uint256(82))));
        uint64 opening=policy.salePolicy().rev;
        nominate(address(0),2);
        callAs(OLD,address(access),acceptRole,DENIED);
        callAs(OLD,address(policy),acceptPayment,DENIED);
        uint256 anchor=vm.snapshotState();
        nominate(OLD,3);
        // Same address, new proposals. Both old accept calls become executable again.
        callAs(OLD,address(access),acceptRole,0);
        callAs(OLD,address(policy),acceptPayment,0);
        Sale memory changed=policy.salePolicy();
        require(access.governance()==OLD && changed.recipient==OLD && changed.rev==opening+3 &&
            control.pendingGovernance()==address(0) && changed.pending==address(0),"same-address rereview");
        require(vm.revertToState(anchor),"drop acceptance branch");
        nominate(NEW,4);
        anchor=vm.snapshotState();
        // These calls do not specify which pending nominee they intend to cancel.
        callAs(gov,address(access),clearRole,0);
        callAs(gov,address(policy),clearPayment,0);
        require(control.pendingGovernance()==address(0) && policy.salePolicy().pending==address(0) &&
            policy.salePolicy().rev==opening+3,"new proposals cleared");
        require(vm.revertToState(anchor),"drop cancellation branch");
        callAs(OLD,address(access),acceptRole,DENIED);
        callAs(OLD,address(policy),acceptPayment,DENIED);
        callAs(NEW,address(access),acceptRole,0);
        callAs(gov,address(access),clearRole,DENIED);
        callAs(gov,address(policy),clearPayment,DENIED);
        callAs(gov,address(access),abi.encodeCall(Role.setKeeper,(OLD,true)),DENIED);
        require(control.canConfigure(NEW) && !control.canConfigure(gov) &&
            policy.salePolicy().pending==NEW,"handover");
        // New governance clears the outstanding payment nominee rather than combining roles.
        callAs(NEW,address(policy),abi.encodeCall(Role.proposeMintRecipient,(address(0),bytes32(uint256(5)))),0);
        callAs(NEW,address(policy),acceptPayment,DENIED);
        vm.prank(NEW);
        control.setKeeper(REPLACEMENT,true);
        require(control.keeperAuthorized(REPLACEMENT) && !control.keeperAuthorized(OLD) &&
            !control.guardians(OLD) && !control.canConfigure(REPLACEMENT),"split custody");
        vm.prank(REPLACEMENT);
        confirm.resetObservation(bucket);
    }
    function testMaximum() public {
        vm.chainId(4663);
        vm.loadAllocs("private-genesis.json");
        vm.warp(1796866085);
        require(address(vault).codehash==0x3f305cff4f29170f691f81b263b44e4e62e2f95b8718a82c91d23ce3c791fb3d,"Vault");
        gov=access.governance();
        bucket=vault.bucketAt(0);
        Sale memory start=policy.salePolicy();
        require(!control.paused() && control.pendingGovernance()==address(0) && start.pending==address(0) &&
            !control.keepers(OLD) && !control.guardians(OLD) && !control.keepers(REPLACEMENT),"initial");
        bytes32 beforeMark=rights();
        overlap();
        reordered();
        Sale memory end=policy.salePolicy();
        require(start.recipient==end.recipient && start.price==end.price && end.pending==address(0) &&
            end.rev==start.rev+4 && control.paused() && access.governance()==NEW &&
            control.pendingGovernance()==address(0) && rights()==beforeMark,"terminal");
        emit log_named_uint("denials",refusals);
        emit log_named_uint("initial revision",start.rev);
        emit log_named_uint("terminal revision",end.rev);
        emit log_named_bytes32("ownership and backing",beforeMark);
    }
}
