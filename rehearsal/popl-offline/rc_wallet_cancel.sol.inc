// Synthetic 2-of-3 fixture only. Do not copy this nonce scheme into a signer.
// ACCESS_AND_POLICY and WALLET_MODEL are pinned by the offline runner.
    LabWallet constant A=LabWallet(address(0x671104));
    LabWallet constant B=LabWallet(address(0x671105));
    address constant S1=address(0xb101);
    address constant S2=address(0xb102);
    address constant S3=address(0xb103);
    bytes32 baseline;

    function approve(LabWallet w,address actor,address target,bytes memory payload) private {
        vm.prank(actor);
        w.approve(target,payload);
    }
    function both(LabWallet w,address target,bytes memory payload) private {
        approve(w,S1,target,payload);
        approve(w,S2,target,payload);
    }
    function noVotes(LabWallet w,address target,bytes memory payload) private {
        uint256 beforeNonce=w.nonce();
        (bool success,bytes memory data)=address(w).call(abi.encodeCall(LabWallet.execute,(target,payload)));
        require(!success && data.length==4 && bytes4(data)==LabWallet.Quorum.selector,"unexpected quorum");
        require(w.nonce()==beforeNonce,"nonce consumed without threshold");
    }
    function perform(LabWallet w,address target,bytes memory payload,bool accepted) private {
        uint256 beforeNonce=w.nonce();
        (bool ok,bytes memory out)=w.execute(target,payload);
        require(w.nonce()==beforeNonce+1 && ok==accepted,"inner result");
        if(!accepted)require(out.length==4 && bytes4(out)==DENIED,"expected refusal");
        else require(out.length==0,"unexpected effect return");
    }
    function sendB(address target,bytes memory payload) private {
        both(B,target,payload);
        perform(B,target,payload,true);
    }
    function alternate(LabWallet w) private view returns(bytes memory) {
        return abi.encodeWithSelector(w.nonce.selector);
    }
    // A competing no-effect call consumes this wallet's current nonce.
    // The getter returns the already incremented counter. This is a lab
    // envelope, not a PoPL operator function or a real wallet cancellation.
    function cancel(LabWallet w) private {
        uint256 start=w.nonce();
        (bool ok,bytes memory ret)=w.execute(address(w),alternate(w));
        require(ok && w.nonce()==start+1 && abi.decode(ret,(uint256))==start+1,"nonce winner");
    }
    function restore(uint256 branch) private {
        require(rights()==baseline,"branch changed holder rights");
        require(vm.revertToState(branch),"branch restore");
    }
    function guardianRace() private {
        bytes memory pause=abi.encodeCall(Role.setPaused,(true));
        // Some wallets bind approval at *execution* of the vote. This
        // synthetic envelope omits the original nonce in the vote calldata.
        bytes memory lateVote=abi.encodeCall(LabWallet.approve,(address(access),pause));
        vm.prank(gov);
        control.setGuardian(address(A),true);
        approve(A,S1,address(access),pause);
        approve(A,S1,address(access),pause);
        noVotes(A,address(access),pause);
        approve(A,S2,address(access),pause);
        noVotes(B,address(access),pause);
        both(A,address(A),alternate(A));
        vm.prank(gov);
        control.setGuardian(address(A),false);
        uint256 denied=vm.snapshotState();
        perform(A,address(access),pause,false);
        require(!control.paused() && A.nonce()==1,"revoked guardian");
        noVotes(A,address(A),alternate(A));
        restore(denied);

        vm.prank(gov);
        control.setGuardian(address(A),true);
        uint256 original=vm.snapshotState();
        perform(A,address(access),pause,true);
        require(control.paused() && A.nonce()==1,"restored guardian");
        noVotes(A,address(A),alternate(A));
        restore(original);

        cancel(A);
        noVotes(A,address(access),pause);
        require(!control.paused() && control.guardians(address(A)),"cancel changed grant");
        uint256 late=vm.snapshotState();
        vm.prank(S3);
        (bool ok,)=address(A).call(lateVote);
        require(ok,"delayed vote");
        noVotes(A,address(access),pause);
        approve(A,S1,address(access),pause);
        perform(A,address(access),pause,true);
        require(control.paused() && A.nonce()==2,"late vote joined fresh one");
        restore(late);
        vm.prank(gov);
        control.setGuardian(address(A),false);
        require(!control.paused() && A.nonce()==1 && !control.guardians(address(A)),"guardian cleanup");
    }
    function nominationRace() private {
        bytes memory accept=abi.encodeCall(Read.acceptGovernance,());
        vm.prank(gov);
        access.proposeGovernance(address(A));
        both(A,address(access),accept);
        both(A,address(A),alternate(A));
        // A second candidate accepts. Earlier approvals on A remain in A.
        vm.prank(gov);
        access.proposeGovernance(address(B));
        uint256 displaced=vm.snapshotState();
        perform(A,address(access),accept,false);
        require(access.governance()==gov && control.pendingGovernance()==address(B),"displaced");
        restore(displaced);
        sendB(address(access),accept);
        require(access.governance()==address(B) && !control.canConfigure(gov),"controller");
        sendB(address(access),abi.encodeCall(Read.proposeGovernance,(address(A))));
        uint256 renewed=vm.snapshotState();
        perform(A,address(access),accept,true);
        require(access.governance()==address(A) && !control.canConfigure(address(B)),"old acceptance");
        noVotes(A,address(A),alternate(A));
        restore(renewed);

        cancel(A);
        noVotes(A,address(access),accept);
        require(control.pendingGovernance()==address(A),"nonce cancellation cleared nomination");
        sendB(address(access),abi.encodeCall(Read.proposeGovernance,(address(0))));
        require(control.pendingGovernance()==address(0) && access.governance()==address(B),"clear separately");
    }
    function keeperRace() private {
        bytes memory grant=abi.encodeCall(Role.setKeeper,(REPLACEMENT,true));
        bytes memory revoke=abi.encodeCall(Role.setKeeper,(OLD,false));
        sendB(address(access),abi.encodeCall(Role.setKeeper,(OLD,true)));
        both(B,address(access),grant);
        both(B,address(access),revoke);
        both(B,address(B),alternate(B));
        uint256 sameNonce=B.nonce();
        uint256 early=vm.snapshotState();
        perform(B,address(access),grant,true);
        require(control.keeperAuthorized(OLD) && control.keeperAuthorized(REPLACEMENT),"shared access");
        noVotes(B,address(access),revoke);
        noVotes(B,address(B),alternate(B));
        restore(early);

        uint256 stopped=vm.snapshotState();
        cancel(B);
        noVotes(B,address(access),grant);
        noVotes(B,address(access),revoke);
        require(control.keeperAuthorized(OLD) && !control.keeperAuthorized(REPLACEMENT),"cancel revoked keeper");
        restore(stopped);

        perform(B,address(access),revoke,true);
        noVotes(B,address(access),grant);
        noVotes(B,address(B),alternate(B));
        require(!control.keeperAuthorized(OLD) && !control.keeperAuthorized(REPLACEMENT),"revocation");
        sendB(address(access),grant);
        require(B.nonce()==sameNonce+2 && !control.keeperAuthorized(OLD) &&
            control.keeperAuthorized(REPLACEMENT),"replacement");
    }
    function paymentRace() private {
        bytes memory accept=abi.encodeCall(Role.acceptMintRecipient,());
        Sale memory start=policy.salePolicy();
        sendB(address(policy),abi.encodeCall(Role.proposeMintRecipient,(address(A),bytes32(uint256(1)))));
        both(A,address(policy),accept);
        both(A,address(A),alternate(A));
        uint256 first=vm.snapshotState();
        perform(A,address(policy),accept,true);
        noVotes(A,address(A),alternate(A));
        require(policy.salePolicy().recipient==address(A) && access.governance()==address(B),"payee change");
        restore(first);

        cancel(A);
        require(policy.salePolicy().pending==address(A),"payee nomination cleared incorrectly");
        noVotes(A,address(policy),accept);
        sendB(address(policy),abi.encodeCall(Role.proposeMintRecipient,(address(0),bytes32(uint256(2)))));
        Sale memory end=policy.salePolicy();
        require(end.price==start.price && end.recipient==start.recipient &&
            end.pending==address(0) && end.rev==start.rev+2,"payment clearance");
    }
    function testMaximum() public {
        vm.chainId(4663);
        vm.loadAllocs("private-genesis.json");
        vm.warp(1796866085);
        require(address(vault).codehash==0x3f305cff4f29170f691f81b263b44e4e62e2f95b8718a82c91d23ce3c791fb3d,"Vault");
        gov=access.governance();
        bucket=vault.bucketAt(0);
        require(!control.paused() && control.pendingGovernance()==address(0) &&
            policy.salePolicy().pending==address(0) && !control.keepers(OLD) && !control.keepers(REPLACEMENT)
            && !control.guardians(address(A)) && !control.guardians(address(B)),"unexpected initial state");
        require(address(A).code.length==0 && address(B).code.length==0,"fixture address");
        TurnoverVm(address(vm)).etch(address(A),type(LabWallet).runtimeCode);
        TurnoverVm(address(vm)).etch(address(B),type(LabWallet).runtimeCode);
        require(A.nonce()==0 && B.nonce()==0,"fixture nonce");
        baseline=rights();
        guardianRace();
        nominationRace();
        keeperRace();
        paymentRace();
        require(A.nonce()==3 && B.nonce()==8 && access.governance()==address(B)
            && control.pendingGovernance()==address(0) && !control.paused()
            && control.keeperAuthorized(REPLACEMENT) && !control.keeperAuthorized(OLD)
            && rights()==baseline,"terminal");
        emit log_named_uint("first wallet nonce",A.nonce());
        emit log_named_uint("second wallet nonce",B.nonce());
        emit log_named_bytes32("wallet runtime",address(A).codehash);
        emit log_named_bytes32("ownership and backing",baseline);
    }
}
