// SPDX-License-Identifier: MIT
pragma solidity 0.8.26;

// No keys or contract creation. Load the reviewed RC1 lab state and two
// inert proxies. Safe setup and every branch exist only in test memory.
struct Event { bytes32[] topics; bytes data; address emitter; }
interface Vm {
    function chainId(uint256) external;
    function warp(uint256) external;
    function loadAllocs(string calldata) external;
    function snapshotState() external returns(uint256);
    function revertToState(uint256) external returns(bool);
    function prank(address) external;
    function recordLogs() external;
    function getRecordedLogs() external returns(Event[] memory);
}
interface Access {
    function governance() external view returns(address);
    function isSealed() external view returns(bool);
    function pendingGovernance() external view returns(address);
    function proposeGovernance(address) external;
    function acceptGovernance() external;
    function setKeeper(address,bool) external;
    function keeperAuthorized(address) external view returns(bool);
}
interface Wallet {
    function setup(address[] calldata,uint256,address,bytes calldata,address,address,uint256,address payable) external;
    function approveHash(bytes32) external;
    function approvedHashes(address,bytes32) external view returns(uint256);
    function getTransactionHash(address,uint256,bytes calldata,uint8,uint256,uint256,uint256,address,address,uint256) external view returns(bytes32);
    function execTransaction(address,uint256,bytes calldata,uint8,uint256,uint256,uint256,address,address payable,bytes calldata) external payable returns(bool);
    function getThreshold() external view returns(uint256);
    function nonce() external view returns(uint256);
    function masterCopy() external view returns(address);
}

contract Cancellation {
    Vm constant vm=Vm(address(uint160(uint256(keccak256("hevm cheat code")))));
    Access constant access=Access(address(uint160(0x00ACCESS_ADDRESS)));
    address constant A=address(0xbfe420);
    address constant B=address(0xbfe421);
    address constant C=address(0xbfe422);
    address constant operator=address(0xbfe423);
    address constant next=address(0xbfe424);
    uint256 constant limit=250000;
    bytes32 constant OK=keccak256("ExecutionSuccess(bytes32,uint256)");
    bytes32 constant FAIL=keccak256("ExecutionFailure(bytes32,uint256)");
    event log_named_bytes32(string name,bytes32 value);

    function digest(Wallet wallet,address target,bytes memory payload,uint256 gasLimit,uint256 ticket)
        private view returns(bytes32) {
        return wallet.getTransactionHash(target,0,payload,0,gasLimit,0,0,address(0),address(0),ticket);
    }

    function review(Wallet wallet,address target,bytes memory payload,uint256 gasLimit,uint256 ticket)
        private returns(bytes32 approved) {
        approved=digest(wallet,target,payload,gasLimit,ticket);
        vm.prank(A);wallet.approveHash(approved);
        vm.prank(B);wallet.approveHash(approved);
        require(wallet.approvedHashes(A,approved)==1 && wallet.approvedHashes(B,approved)==1,"votes");
    }

    function run(Wallet wallet,address target,bytes memory payload,uint256 gasLimit,bytes32 expected,bool success) private {
        uint256 beforeNonce=wallet.nonce();
        require(expected==digest(wallet,target,payload,gasLimit,beforeNonce),"intent");
        vm.recordLogs();
        bool result=wallet.execTransaction(target,0,payload,0,gasLimit,0,0,address(0),payable(0),votes());
        require(result==success && wallet.nonce()==beforeNonce+1,"wallet outcome");
        Event[] memory events=vm.getRecordedLogs();
        uint256 count;
        for(uint256 i;i<events.length;++i){
            Event memory e=events[i];
            if(e.emitter!=address(wallet) || e.topics.length==0 || (e.topics[0]!=OK && e.topics[0]!=FAIL))continue;
            require(e.topics.length==2 && e.topics[1]==expected && e.data.length==32 &&
                abi.decode(e.data,(uint256))==0 && e.topics[0]==(success?OK:FAIL),"receipt");
            ++count;
        }
        require(count==1,"unique wallet event");
    }

    // Standard approved-hash references. The calls above record owner approvals
    // inside this disposable EVM. No ECDSA material is used or retained.
    function votes() private pure returns(bytes memory) {
        return abi.encodePacked(uint256(uint160(A)),uint256(0),uint8(1),uint256(uint160(B)),uint256(0),uint8(1));
    }

    function refused(Wallet wallet,address to,bytes memory callData,uint256 gasLimit,string memory expected) private {
        uint256 prior=wallet.nonce();
        (bool ok,bytes memory err)=address(wallet).call(abi.encodeCall(Wallet.execTransaction,
            (to,0,callData,0,gasLimit,0,0,address(0),payable(0),votes())));
        require(!ok && prior==wallet.nonce() &&
                keccak256(err)==keccak256(abi.encodeWithSignature("Error(string)",expected)),"wrong refusal");
    }

    function exercise(Wallet wallet,address implementation,bytes32 codeHash,string memory label) private {
        require(address(wallet).codehash==0xd7d408ebcd99b2b70be43e20253d6d92a8ea8fab29bd3be7f55b10032331fb4c &&
                wallet.masterCopy()==implementation && implementation.codehash==codeHash,"runtime");
        address[] memory owners=new address[](3);
        owners[0]=A;owners[1]=B;owners[2]=C;
        wallet.setup(owners,2,address(0),"",address(0),address(0),0,payable(0));
        require(wallet.nonce()==0 && wallet.getThreshold()==2,"initial");
        address original=access.governance();
        bytes memory accept=abi.encodeCall(Access.acceptGovernance,());
        bytes32 acceptId=review(wallet,address(access),accept,limit,0);
        // No current nomination. A failed inner call can consume the ticket.
        uint256 checkpoint=vm.snapshotState();
        run(wallet,address(access),accept,limit,acceptId,false);
        require(access.governance()==original,"inner failure");
        require(vm.revertToState(checkpoint),"discard inner failure");
        // In the zero safeTxGas/zero refund variant the same failure reverts
        // through the wallet. A later nomination makes the old votes usable.
        bytes32 strictId=review(wallet,address(access),accept,0,0);
        require(acceptId!=strictId,"gas domain");
        refused(wallet,address(access),accept,0,"GS013");
        vm.prank(original); access.proposeGovernance(address(wallet));
        run(wallet,address(access),accept,0,strictId,true);
        require(access.governance()==address(wallet) && access.pendingGovernance()==address(0),"handover");

        bytes memory proposal=abi.encodeCall(Access.proposeGovernance,(next));
        bytes memory grant=abi.encodeCall(Access.setKeeper,(operator,true));
        require(!access.keeperAuthorized(operator),"preexisting grant");
        bytes32 proposeId=review(wallet,address(access),proposal,limit,1);
        bytes32 cancelId=review(wallet,address(wallet),"",limit,1);
        bytes32 retained=review(wallet,address(access),grant,limit,2);
        require(proposeId!=cancelId && retained!=cancelId,"distinct requests");
        checkpoint=vm.snapshotState();
        run(wallet,address(access),proposal,limit,proposeId,true);
        refused(wallet,address(wallet),"",limit,"GS025");
        require(access.pendingGovernance()==next,"original won");
        require(vm.revertToState(checkpoint),"discard proposal");
        run(wallet,address(wallet),"",limit,cancelId,true);
        refused(wallet,address(access),proposal,limit,"GS025");
        require(access.pendingGovernance()==address(0) && wallet.approvedHashes(A,proposeId)==1 &&
                !access.keeperAuthorized(operator),"cancellation");
        // The next ticket is still actionable despite cancellation of ticket 1.
        run(wallet,address(access),grant,limit,retained,true);
        require(wallet.nonce()==3 && access.keeperAuthorized(operator),"later ticket");
        emit log_named_bytes32(label,keccak256(abi.encode(acceptId,strictId,proposeId,cancelId,retained)));
    }

    function testMaximum() public {
        vm.chainId(4663);vm.loadAllocs("private-genesis.json");vm.warp(1796866085);
        require(access.isSealed() && access.pendingGovernance()==address(0),"fixture");
        uint256 s=vm.snapshotState();
        exercise(Wallet(address(0xbfe410)),address(0xbfe400),
             0x1fe2df852ba3299d6534ef416eefa406e56ced995bca886ab7a553e6d0c5e1c4,"safe");
        require(vm.revertToState(s),"discard");
        exercise(Wallet(address(0xbfe411)),address(0xbfe401),
             0xb1f926978a0f44a2c0ec8fe822418ae969bd8c3f18d61e5103100339894f81ff,"safeL2");
    }
}
