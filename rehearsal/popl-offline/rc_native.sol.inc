function fingerprint(address sender) private view returns(bytes32) {
        (uint160 price,int24 tick,,)=stateView.getSlot0(pools.contributionPool());
        return keccak256(abi.encode(checkState(),owner.balance,sender.balance,address(entry).balance,
            price,tick,coin.allowance(sender,address(entry)),zzz.balanceOf(sender)));
    }
    function attempt(Request memory q, address sender,uint256 value,bytes4 expected) private returns(uint256) {
        bytes32 mark=fingerprint(sender);
        bytes memory input=abi.encodeCall(Extra.executeReviewed,(q,300,review));
        vm.prank(sender);
        uint256 start=gasleft();
        (bool ok,bytes memory res)=address(entry).call{gas:32000000,value:value}(input);
        uint256 delta=start-gasleft();
        if(expected==0){
            require(ok && res.length==0 && fingerprint(sender)!=mark,"native success");
        }else{
            require(!ok && res.length==4 && bytes4(res)==expected && fingerprint(sender)==mark,"rollback");
            ++refusals;
        }
        return delta;
    }
    bytes32 review;
    function preview(Request memory q) private returns(uint128 added) {
        bytes32 beforeMark=fingerprint(owner);
        uint128 active=lp(main);
        uint256 snap=vm.snapshotState();
        attempt(q,owner,q.amount,0);
        added=lp(main)-active;
        require(added>1 && vm.revertToState(snap) && fingerprint(owner)==beforeMark,"preview");
    }
    function market(Request memory q) private {
        (uint160 prior,,,)=stateView.getSlot0(q.pool);
        uint160 next=prior-prior/100000;
        vm.prank(address(uint160(TRADER)));
        actor.moveTo{value:8000 ether}(next,8000 ether);
        (uint160 changed,,,)=stateView.getSlot0(q.pool);
        require(changed==next && changed<prior && review==policy.entryFingerprint(),"market");
        emit log_named_uint(q.grow ? "growth old price" : "activation old price",prior);
        emit log_named_uint(q.grow ? "growth new price" : "activation new price",next);
    }
    function checkReview(Request memory q) private {
        q.deadline=block.timestamp-1;
        attempt(q,owner,q.amount,bytes4(keccak256("Expired()")));
        q.deadline=block.timestamp+240;
        attempt(q,owner,q.amount-1,bytes4(keccak256("InvalidAmount()")));
        attempt(q,owner,q.amount+1,bytes4(keccak256("InvalidAmount()")));
        --q.amount;
        attempt(q,owner,q.amount,bytes4(keccak256("InvalidAmount()")));
        ++q.amount;
        uint128 beforeMove=preview(q);
        market(q);
        uint128 afterMove=preview(q);
        require(afterMove!=beforeMove,"new size");
        emit log_named_uint(q.grow ? "growth prior L" : "activation prior L",beforeMove);
        // Replay the old floor in a discarded branch if it still protects the user.
        q.floor=beforeMove;
        if(afterMove<beforeMove) {
            attempt(q,owner,q.amount,bytes4(keccak256("Slippage()")));
        } else {
            uint256 snap=vm.snapshotState();
            attempt(q,owner,q.amount,0);
            require(vm.revertToState(snap),"discard favorable");
            q.floor=afterMove+1;
            attempt(q,owner,q.amount,bytes4(keccak256("Slippage()")));
        }
        q.floor=afterMove;
    }
    function transferOwner(Request memory q) private {
        address earlier=owner;
        address buyer=address(0xb170002);
        NativeVm(address(vm)).deal(buyer,1 ether);
        vm.prank(earlier);
        NativeNFT(address(nft)).transferFrom(earlier,buyer,id);
        owner=buyer;
        require(nft.ownerOf(id)==buyer && vault.sharesOf(id)>0 && royalty.weightOf(id)==oldWeight,"transfer");
        attempt(q,earlier,q.amount,bytes4(keccak256("Unauthorized()")));
        // The new holder prepares its own review after confirming the transfer.
        q.floor=1;
        review=policy.entryFingerprint();
        q.floor=preview(q);
    }
    function exercise(bool growth) private {
        uint256 minimum=growth ? 5 ether : 100 ether;
        (uint256 price,,)=oracle.priceBounds(address(0));
        require(oracle.tokenDecimals(address(0))==18 && price>0,"ETH scale");
        uint256 amount=(minimum*1 ether+price-1)/price;
        Request memory q=Request(id,pools.contributionPool(),address(0),amount,1,block.timestamp+240,growth);
        review=policy.entryFingerprint();
        checkReview(q);
        if(growth)transferOwner(q);
        uint256 balance=owner.balance;
        uint256 tokens=zzz.balanceOf(owner);
        uint256 allowance=coin.allowance(owner,address(entry));
        uint256 shares=vault.sharesOf(id);
        uint256 supply=vault.bucketTotalShares(bucket);
        uint256 paid=vault.contributionUSD(id);
        Position memory p=vault.group(bucket);
        uint128 initial=lp(main);
        uint128 other=lp(residual);
        uint256 incumbent=nft.tokenAtOrdinal(2);
        (uint256 e1,uint256 e2)=owed(incumbent,address(0));
        (uint256 z1,uint256 z2)=owed(incumbent,address(zzz));
        uint256 used=attempt(q,owner,q.amount,0);
        require(owner.balance+amount==balance && zzz.balanceOf(owner)==tokens &&
            coin.allowance(owner,address(entry))==allowance && address(entry).balance==0 &&
            zzz.balanceOf(address(entry))==0,"exact native settlement");
        require(lp(main)==initial+q.floor && lp(residual)==other && vault.group(bucket).updated==p.updated &&
            vault.group(bucket).center==p.center && vault.group(bucket).pool==p.pool,"geometry");
        require(vault.sharesOf(id)>shares && vault.sharesOf(id)-shares==vault.bucketTotalShares(bucket)-supply &&
            vault.contributionUSD(id)>=paid+minimum && vault.contributionUSD(id)-paid==
                vault.group(bucket).deposit-p.deposit,"credit");
        (uint256 ea,uint256 eb)=owed(incumbent,address(0));
        (uint256 za,uint256 zb)=owed(incumbent,address(zzz));
        require(ea>=e1 && eb>=e2 && za>=z1 && zb>=z2 && royalty.activationOrdinal(id)==1000,"protected");
        if(!growth){
            oldWeight=royalty.weightOf(id);
            (ea,eb)=owed(id,address(0));
            (za,zb)=owed(id,address(zzz));
            require(ea==0 && eb==0 && za==0 && zb==0,"no earlier LP fees");
            attempt(q,owner,q.amount,bytes4(keccak256("InvalidState()")));
        }else{
            require(royalty.weightOf(id)==oldWeight,"growth weight");
            // The external trader is not authorized to contribute either.
            attempt(q,address(uint160(TRADER)),q.amount,bytes4(keccak256("Unauthorized()")));
        }
        emit log_named_uint(growth ? "growth frame" : "activation frame",used);
        emit log_named_uint(growth ? "growth added L" : "activation added L",q.floor);
        emit log_named_uint(growth ? "growth credited USD18" : "activation credited USD18",vault.contributionUSD(id)-paid);
        emit log_named_uint(growth ? "growth wei" : "activation wei",amount);
    }
    function testMaximum() public {
        vm.chainId(4663);
        vm.loadAllocs("private-genesis.json");
        vm.warp(1796866085);
        require(address(vault).codehash==0x3f305cff4f29170f691f81b263b44e4e62e2f95b8718a82c91d23ce3c791fb3d,"Vault");
        gov=access.governance();
        bucket=vault.bucketAt(0);
        main=vault.group(bucket).main;
        residual=liquidity.secondaryId(main);
        id=nft.tokenAtOrdinal(1000);
        owner=nft.ownerOf(id);
        require(!control.paused() && vault.sharesOf(id)==0 && residual!=0 && owner!=gov,"initial state");
        NativeVm(address(vm)).deal(owner,1 ether);
        bytes32 start=holderSet(999);
        exercise(false);
        require(holderSet(1000)==start,"incumbents after activation");
        exercise(true);
        require(holderSet(1000)==start && refusals==13,"incumbents after growth");
        emit log_named_bytes32("incumbent rights",start);
        emit log_named_uint("refusals",refusals);
        emit log_named_uint("weight",oldWeight);
    }
}
interface NativeVm { function deal(address,uint256) external; }
interface NativeNFT { function transferFrom(address,address,uint256) external; }
