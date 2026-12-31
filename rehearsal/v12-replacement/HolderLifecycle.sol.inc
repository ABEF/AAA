// VM fixtures only. Two distinct callers for threshold approval. This is
// deliberately not a proxy, a Safe implementation or production custody.
contract WalletFixture {
    address private immutable first = msg.sender;
    address private immutable second;
    address private immutable original;
    address private immutable successor;
    bytes32 private approved;
    constructor(address coSigner, address oldNFT, address nextNFT) {
        second = coSigner;
        original = oldNFT;
        successor = nextNFT;
    }
    receive() external payable {}
    function approveAction(bytes32 action) external {
        require(second != address(0) && msg.sender == first && approved == 0, "approval");
        approved = action;
    }
    function _authorize(bytes32 action) private {
        if (second == address(0)) require(msg.sender == first, "first");
        else {
            require(msg.sender == second && approved == action && action != 0, "threshold");
            approved = 0;
        }
    }
    function withdraw(I collection, uint256 id, address owner) external {
        require(address(collection) == original || address(collection) == successor, "collection");
        _authorize(keccak256(msg.data));
        collection.transferFrom(address(this),owner,id);
    }
    function claim(I ledger, uint256 id, address asset) external {
        _authorize(keccak256(msg.data));
        ledger.claim(id,asset);
    }
}

interface LateReceipts {
    function mint(address receiver,uint256 amount) external;
    function totalWeight() external view returns(uint256);
    function orphaned(address) external view returns(uint256);
    function forwardLate(address) external returns(uint256);
    function recoverCancelledRoyalties(address,bytes32) external returns(uint256);
    function allocateUnallocated(address,uint256,bytes32) external;
}

abstract contract HolderLifecycle {
    WalletFixture internal single;
    WalletFixture internal threshold;
    WalletFixture internal dual;
    WalletFixture internal oldOnly;
    address internal constant SECOND = address(0x770012);
    function _wallets(I original,I replacement) internal {
        single = new WalletFixture(address(0),address(original),address(replacement));
        threshold = new WalletFixture(SECOND,address(original),address(replacement));
        dual = new WalletFixture(address(0),address(original),address(replacement));
        oldOnly = new WalletFixture(address(0),address(original),address(0));
    }
    function _refuseWallet(WalletFixture wallet,bytes memory payload) internal {
        (bool ok,bytes memory err) = address(wallet).call(payload);
        require(!ok && err.length >= 4,"wallet action unexpectedly worked");
    }
    function _walletAction(WalletFixture wallet,bytes memory payload) private {
        if (wallet==threshold) {
            _refuseWallet(wallet,payload);
            wallet.approveAction(keccak256(payload));
            _refuseWallet(wallet,payload); // one owner cannot confirm twice
            Vm(address(uint160(uint256(keccak256("hevm cheat code"))))).prank(SECOND);
        }
        (bool ok,) = address(wallet).call(payload);
        require(ok,"wallet action failed");
        if (wallet==threshold) {
            Vm(address(uint160(uint256(keccak256("hevm cheat code"))))).prank(SECOND);
            _refuseWallet(wallet,payload);
        }
    }
    function _checkWallet(System memory x,WalletFixture wallet,uint256 ordinal,address asset) internal {
        uint256 id=x.nft.tokenAtOrdinal(ordinal);
        require(x.nft.ownerOf(id)==address(wallet),"wallet owner");
        uint256 due=x.royalty.claimable(id,asset);
        uint256 prior=asset==address(0)?address(wallet).balance:I(asset).balanceOf(address(wallet));
        require(due!=0,"empty wallet claim");
        _walletAction(wallet,abi.encodeCall(wallet.claim,(x.royalty,id,asset)));
        uint256 afterBalance=asset==address(0)?address(wallet).balance:I(asset).balanceOf(address(wallet));
        require(afterBalance==prior+due && x.royalty.claimable(id,asset)==0,"wallet payout");
        uint256 shares=x.vault.sharesOf(id);
        uint256 weight=x.royalty.weightOf(id);
        uint256 pending=x.rewards.claimable(id,address(0));
        address recipient=address(uint160(0x880000+ordinal));
        _walletAction(wallet,abi.encodeCall(wallet.withdraw,(x.nft,id,recipient)));
        require(x.nft.ownerOf(id)==recipient && x.vault.sharesOf(id)==shares
            && x.royalty.weightOf(id)==weight && x.rewards.claimable(id,address(0))==pending,"withdrawal rights");
        _refuseWallet(wallet,abi.encodeCall(wallet.claim,(x.royalty,id,address(0))));
    }
}
