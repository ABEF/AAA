// Lab runtime only. Signer identifiers are synthetic actors, never signing keys.
// This intentionally models an envelope that consumes a nonce on inner failure.
interface TurnoverVm {
    function etch(address,bytes calldata) external;
    function record() external;
    function accesses(address) external returns(bytes32[] memory,bytes32[] memory);
}
contract LabWallet {
    uint256 public nonce;
    mapping(bytes32=>uint256) private votes;
    error Quorum();
    function _id(address target,bytes calldata data) private view returns(bytes32) {
        return keccak256(abi.encode(block.chainid,address(this),nonce,target,data));
    }
    function approve(address target,bytes calldata data) external {
        uint160 n=uint160(msg.sender);
        require(n>=0xb101 && n<=0xb103,"lab signer");
        votes[_id(target,data)] |= 1<<(n-0xb101);
    }
    function execute(address target,bytes calldata data) external returns(bool,bytes memory) {
        uint256 approvals=votes[_id(target,data)];
        if(approvals==0 || approvals&(approvals-1)==0) revert Quorum();
        ++nonce;
        return target.call(data);
    }
}
interface Authority {
    function governance() external view returns(address);
    function pendingGovernance() external view returns(address);
    function protocolPolicy() external view returns(address);
    function preparationHash() external view returns(bytes32);
    function preparationActive() external view returns(bool);
    function keeperAuthorized(address) external view returns(bool);
    function guardians(address) external view returns(bool);
    function setGuardian(address,bool) external;
    function setKeeper(address,bool) external;
    function acceptGovernance() external;
    function proposeGovernance(address) external;
    function cancelPreparation(bytes32) external;
}
interface Sale {
    function salePolicy() external view returns(uint128,address,address,uint64);
    function saleFingerprint() external view returns(bytes32);
    function proposeMintRecipient(address,bytes32) external;
    function acceptMintRecipient() external;
}

contract MaximumTest {
    LabWallet constant wallet=LabWallet(address(0xb100));
    address constant second=address(0xb102);
    address constant third=address(0xb103);
    address constant replacement=address(0xb105);
    address constant nominee=address(0xb106);
    bytes4 constant UNAUTHORIZED=bytes4(keccak256("Unauthorized()"));
    TurnoverVm constant recorder=TurnoverVm(address(uint160(uint256(keccak256("hevm cheat code")))));
    Authority control;
    Sale policy;
    address recipient;
    uint128 price;
    uint64 base;
    function _refuse(address who,address target,bytes memory action,bytes4 expected) private {
        vm.prank(who);
        (bool ok,bytes memory data)=target.call{gas:BOUND}(action);
        require(!ok && data.length==4 && bytes4(data)==expected,"unexpected refusal");
    }
    function _approve(address signer,address target,bytes memory action) private {
        vm.prank(signer);
        wallet.approve(target,action);
    }
    function _execute(address target,bytes memory action,bytes4 failure) private {
        uint256 old=wallet.nonce();
        (bool ok,bytes memory data)=wallet.execute{gas:BOUND}(target,action);
        require(wallet.nonce()==old+1,"wallet nonce");
        if(failure==bytes4(0)) require(ok && data.length==0,"inner operation");
        else require(!ok && data.length==4 && bytes4(data)==failure,"inner refusal");
    }
    function _submit(address target,bytes memory action) private {
        _approve(second,target,action);
        _approve(third,target,action);
        _execute(target,action,bytes4(0));
    }
    function _sale(address payee,address pending,uint64 delta) private view {
        (uint128 actual,address current,address proposed,uint64 revision)=policy.salePolicy();
        require(price==actual && current==payee && proposed==pending && revision==base+delta,"sale revision");
        require(policy.saleFingerprint()==keccak256(abi.encode(address(policy),price,payee,pending,base+delta)),
                "sale fingerprint");
    }
    function _turn() internal {
        control=Authority(address(s.access));
        policy=Sale(control.protocolPolicy());
        address pending;
        (price,recipient,pending,base)=policy.salePolicy();
        require(price==0.05 ether && recipient!=nominee && pending==address(0),"starting sale");
        require(s.access.isSealed() && !s.access.paused() && control.pendingGovernance()==address(0)
            && control.keeperAuthorized(gov) && address(wallet).code.length==0,"old authority");
        recorder.etch(address(wallet),type(LabWallet).runtimeCode);
        // Model the stale independent grants explicitly, and one nomination on each contract.
        vm.prank(gov);
        control.setGuardian(gov,true);
        vm.prank(gov);
        policy.proposeMintRecipient(nominee,keccak256("pending sale"));
        vm.prank(gov);
        control.proposeGovernance(address(wallet));
        bytes memory accept=abi.encodeCall(control.acceptGovernance,());
        _approve(second,address(control),accept);
        _approve(second,address(control),accept);
        _refuse(second,address(wallet),abi.encodeCall(wallet.execute,(address(control),accept)),LabWallet.Quorum.selector);
        require(wallet.nonce()==0,"duplicate approval");
        // First signer remains unavailable throughout. The two remaining signers approve.
        _approve(third,address(control),accept);
        _refuse(third,address(wallet),abi.encodeCall(wallet.execute,(address(control),abi.encodeCall(I.setPaused,(false)))),
                LabWallet.Quorum.selector);
        Notice memory n=Notice(block.chainid,address(d.access),d.coordinator.deploymentCommitment(),keccak256("turn"));
        vm.prank(gov);
        s.access.startPreparation(n);
        bytes32 notice=control.preparationHash();
        require(control.preparationActive() && notice!=0,"notice");
        _execute(address(control),accept,UNAUTHORIZED);
        _refuse(nominee,address(policy),abi.encodeCall(policy.acceptMintRecipient,()),bytes4(keccak256("Preparing()")));
        _refuse(gov,address(control),abi.encodeCall(control.setKeeper,(gov,false)),UNAUTHORIZED);
        require(control.governance()==gov && control.pendingGovernance()==address(wallet),"inner failure");
        _sale(recipient,nominee,1);
        vm.prank(gov);
        s.access.setPaused(true);
        vm.prank(gov);
        control.cancelPreparation(notice);
        require(!control.preparationActive() && s.access.paused(),"cancel must not resume");
        _refuse(third,address(wallet),abi.encodeCall(wallet.execute,(address(control),accept)),LabWallet.Quorum.selector);
        _submit(address(control),accept);
        require(control.governance()==address(wallet) && control.pendingGovernance()==address(0)
            && control.keeperAuthorized(gov) && control.guardians(gov),"grants after acceptance");
        _refuse(gov,address(control),abi.encodeCall(I.setPaused,(false)),UNAUTHORIZED);
        _refuse(gov,address(control),abi.encodeCall(control.setKeeper,(replacement,true)),UNAUTHORIZED);
        _refuse(second,address(control),abi.encodeCall(I.setPaused,(false)),UNAUTHORIZED);
        _submit(address(control),abi.encodeCall(control.setKeeper,(replacement,true)));
        _submit(address(control),abi.encodeCall(control.setKeeper,(gov,false)));
        _submit(address(control),abi.encodeCall(control.setGuardian,(gov,false)));
        _refuse(gov,address(control),abi.encodeCall(I.setPaused,(true)),UNAUTHORIZED);
        require(!control.keeperAuthorized(gov) && control.keeperAuthorized(replacement) && !control.guardians(gov),
                "grant cleanup");
        _sale(recipient,nominee,1);
    }
    function _race(bool accepted) internal {
        bytes memory cancel=abi.encodeCall(policy.proposeMintRecipient,(address(0),keccak256("cancel")));
        _approve(second,address(policy),cancel);
        _approve(third,address(policy),cancel);
        require(s.access.paused(),"expected pause");
        if(accepted){
            vm.prank(nominee);
            policy.acceptMintRecipient();
            _sale(nominee,address(0),2);
        }
        // Both outer and inner calls succeed under BOTH orderings.
        _execute(address(policy),cancel,bytes4(0));
        if(accepted){
            _sale(nominee,address(0),3);
            _submit(address(policy),abi.encodeCall(policy.proposeMintRecipient,(recipient,keccak256("restore"))));
            _sale(nominee,recipient,4);
            vm.prank(recipient);
            policy.acceptMintRecipient();
            _sale(recipient,address(0),5);
        } else {
            _refuse(nominee,address(policy),abi.encodeCall(policy.acceptMintRecipient,()),UNAUTHORIZED);
            _sale(recipient,address(0),2);
        }
        _submit(address(control),abi.encodeCall(I.setPaused,(false)));
        require(!s.access.paused() && control.governance()==address(wallet),"resume");
        emit log_named_uint(accepted?"accept first revision":"cancel first revision",base+(accepted?5:2));
    }
