    // Absolute raw units, never decimal approximations. The pre-freeze
    // receipt is included in the frozen digest. Later whole-weight payments
    // make each NFT's expected delta independently verifiable.
    address private currency;
    uint256 private weight;
    uint256 private earned;
    bytes32 private constant REVIEW = keccak256("isolated VM review");
    function _payInbox(I inbox,uint256 units) private {
        (bool ok,)=payable(address(inbox)).call{value:units}("");
        require(ok,"inbox ETH");
        vm.prank(gov);
        LateReceipts(currency).mint(address(inbox),units);
    }
    function _excess(address asset) private view returns(uint256){
        return asset==address(0) || asset==currency ? earned : 0;
    }
    function _capture() private {
        currency=s.royalty.assets(64);
        weight=LateReceipts(address(s.royalty)).totalWeight();
        require(weight>=1000 && weight<=3000 && currency!=address(0),"fixture");
        emit log_named_uint("total weight",weight);
        uint256 nativeDebt=s.royalty.liabilities(address(0));
        uint256 tokenDebt=s.royalty.liabilities(currency);
        _payInbox(s.royalty,weight);
        _freeze();
        require(s.royalty.liabilities(address(0))==nativeDebt+weight
            && s.royalty.liabilities(currency)==tokenDebt+weight,"cutoff");
    }
    function _abortLock() private {
        vm.prank(gov);
        _reject(d.coordinator,abi.encodeCall(LateReceipts.recoverCancelledRoyalties,(address(0),REVIEW)));
    }
    function _recoverOne(bool committed,address asset) private {
        I target=committed?d.royalty:s.royalty;
        I other=committed?s.royalty:d.royalty;
        LateReceipts active=LateReceipts(address(target));
        LateReceipts retired=LateReceipts(address(s.royalty));
        LateReceipts cancelled=LateReceipts(address(d.coordinator));
        uint256 debt=target.liabilities(asset);
        uint256 cursor=target.allocationCursor(asset);
        require(_balance(asset,address(target))==debt+(committed?5:15)*weight,"initial receipts");
        require(_balance(asset,address(other))==(committed?15:5)*weight,"other receipts");
        if(committed){
            require(active.orphaned(asset)==5*weight,"pre-activation funds");
            _reject(target,abi.encodeCall(LateReceipts.allocateUnallocated,(asset,5*weight,REVIEW)));
            require(retired.forwardLate(asset)==15*weight && retired.forwardLate(asset)==0,"late forwarding");
            require(target.sync(asset)==15*weight && active.orphaned(asset)==5*weight,"pending late");
            vm.prank(gov);
            active.allocateUnallocated(asset,5*weight,REVIEW);
        } else {
            _reject(d.coordinator,abi.encodeCall(LateReceipts.recoverCancelledRoyalties,(asset,REVIEW)));
            vm.prank(gov);
            _reject(d.coordinator,abi.encodeCall(LateReceipts.recoverCancelledRoyalties,(asset,bytes32(0))));
            vm.prank(gov);
            require(cancelled.recoverCancelledRoyalties(asset,REVIEW)==5*weight,"cancelled return");
            vm.prank(gov);
            require(cancelled.recoverCancelledRoyalties(asset,REVIEW)==0,"repeat return");
        }
        require(target.sync(asset)==0 && target.liabilities(asset)==debt+20*weight
            && target.allocationCursor(asset)==cursor && active.orphaned(asset)==0
            && _balance(asset,address(other))==0 && _balance(asset,address(target))==debt+20*weight,"exact restoration");
    }
    function _late(bool committed) private {
        _payInbox(s.royalty,6*weight);
        if(!committed) _abortLock(); // still paused after full backing restoration
        I live=committed?d.access:s.access;
        if(live.paused()){
            vm.prank(gov);
            live.setPaused(false);
        }
        _recoverOne(committed,address(0));
        _recoverOne(committed,currency);
        earned=20;
        emit log_named_uint(committed?"committed late per asset":"abort late per asset",earned*weight);
    }

    function _tiny(System memory x) private {
        I inbox=x.royalty;
        uint256 beforeSum;
        for(uint256 i=1;i<=1000;i++)
            beforeSum+=inbox.claimable(x.nft.tokenAtOrdinal(i),currency);
        require(beforeSum==inbox.liabilities(currency),"sum before single unit");
        _payInbox(inbox,1);
        require(inbox.sync(currency)==1 && inbox.sync(address(0))==1,"one unit");
        uint256 afterSum;
        for(uint256 i=1;i<=1000;i++)
            afterSum+=inbox.claimable(x.nft.tokenAtOrdinal(i),currency);
        require(afterSum==beforeSum+1 && inbox.liabilities(currency)==afterSum &&
            _balance(currency,address(inbox))==afterSum,"unit missing");
    }

    function _releaseChecks(bool committed) private {
        System memory x=committed?d:s;
        _checkWallet(x,single,501,address(0));
        _checkWallet(x,threshold,502,currency);
        _checkWallet(x,dual,503,address(0));
        if(committed) {
            // Counterfactual negative control only. Restore immediately.
            uint256 paused=vm.snapshotState();
            uint256 id=x.nft.tokenAtOrdinal(504);
            address from=x.nft.ownerOf(id);
            vm.prank(from);
            x.nft.transferFrom(from,address(oldOnly),id);
            _refuseWallet(oldOnly,abi.encodeCall(oldOnly.withdraw,(x.nft,id,from)));
            require(x.nft.ownerOf(id)==address(oldOnly) && vm.revertToState(paused)
                && x.nft.ownerOf(id)==from,"legacy control");
        }
        _tiny(x);
        emit log_named_uint(committed?"commit wallet releases":"abort wallet releases",3);
    }
