    Feed constant source=Feed(address(oracle));
    PriceVm constant controls=PriceVm(address(vm));
    bytes32 review;
    function state() private view returns(bytes32) {
        (uint160 price,int24 tick,,)=stateView.getSlot0(pools.contributionPool());
        return keccak256(abi.encode(checkState(),owner.balance,address(entry).balance,price,tick,
            policy.entryFingerprint(),source.activePolicy(address(0)),source.activePolicy(address(zzz))));
    }
    function attempt(Request memory q,bytes memory err) private returns(uint256 delta){
        bytes32 mark=state();
        bytes memory input=abi.encodeCall(Extra.executeReviewed,(q,300,review));
        uint256 value=q.token==address(0)?q.amount:0;
        vm.prank(owner);
        uint256 start=gasleft();
        (bool ok,bytes memory res)=address(entry).call{gas:32000000,value:value}(input);
        delta=start-gasleft();
        if(err.length==0) require(ok && res.length==0 && state()!=mark,"expected success");
        else {
            require(!ok && keccak256(err)==keccak256(res) && state()==mark,"wrong refusal or rollback");
            ++refusals;
        }
    }
    function write(address feed,uint256 price,uint256 age) private {
        uint256 stamp=block.timestamp-age;
        vm.prank(gov);
        Feed(feed).set(int256(price),stamp,stamp);
    }
    function fresh(address token,uint256 price) private {
        Dual memory p=source.policy(source.activePolicy(token));
        write(p.a.feed,price,0);
        write(p.b.feed,price,0);
    }
    function failure(Request memory q,address token) private {
        bytes memory why=abi.encodeWithSignature("InvalidPrice(address)",token);
        (bool ok,bytes memory result)=address(oracle).staticcall(abi.encodeCall(Extra.priceBounds,(token)));
        require(!ok && keccak256(result)==keccak256(why),"oracle cause");
        attempt(q,why);
    }
    function interrupt(Request memory q,address token) private {
        Dual memory p=source.policy(source.activePolicy(token));
        (uint256 price,uint256 high,)=oracle.priceBounds(token);
        require(p.token==token && p.a.feed!=p.b.feed && p.a.independence!=p.b.independence &&
            p.a.digits==18 && p.b.digits==18 && p.assetDecimals==18 && high==price,"dual basis");
        uint256 max=price+price*p.spread/10000;
        for(uint256 i;i<2;++i){
            Source memory s=i==0?p.a:p.b;
            write(s.feed,max,0);
            (uint256 low,uint256 upper,)=oracle.priceBounds(token);
            require(low==price && upper==max,"inclusive spread");
            write(s.feed,max+1,0);
            failure(q,token);
            write(s.feed,price,s.maxAge);
            (low,upper,)=oracle.priceBounds(token);
            require(low==price && upper==price,"inclusive age");
            write(s.feed,price,uint256(s.maxAge)+1);
            failure(q,token);
            write(s.feed,0,0);
            failure(q,token);
            write(s.feed,price,0);
            controls.mockCallRevert(s.feed,abi.encodeWithSignature("latestRoundData()"),hex"deadbeef");
            failure(q,token);
            controls.clearMockedCalls();
            (low,upper,)=oracle.priceBounds(token);
            require(low==price && upper==price,"feed restored");
        }
    }
    function size(Request memory q) private returns(uint128 floor){
        bytes32 prior=state();
        uint128 before_=lp(main);
        uint256 snap=vm.snapshotState();
        attempt(q,"");
        floor=lp(main)-before_;
        require(floor>1 && vm.revertToState(snap) && state()==prior,"quote");
    }
    function cycle(Request memory q) private {
        bytes32 start=state();
        (uint256 price,,bytes32 basis)=oracle.priceBounds(q.token);
        interrupt(q,address(0));
        interrupt(q,address(zzz));
        // Valid but lower valuation. The previous threshold amount is now too small.
        fresh(q.token,price*99/100);
        attempt(q,abi.encodeWithSignature("InvalidAmount()"));
        fresh(q.token,price);
        (,,bytes32 current)=oracle.priceBounds(q.token);
        require(current!=basis && review==policy.entryFingerprint(),"distinct round and entry review");
        // New round with restored answers can make an unexpired request live.
        require(size(q)==q.floor,"still valid");
        vm.warp(q.deadline+1);
        fresh(q.token,price);
        (uint256 peer,,)=oracle.priceBounds(q.token==address(0)?address(zzz):address(0));
        fresh(q.token==address(0)?address(zzz):address(0),peer);
        attempt(q,abi.encodeWithSignature("Expired()"));
        require(start==state(),"outage rollback");
    }
    function exercise(address token,bool growth) private {
        uint256 minimum=growth?5 ether:100 ether;
        (uint256 lower,,)=oracle.priceBounds(token);
        uint256 amount=token==address(0)?(minimum*1 ether+lower-1)/lower:rawAmount(minimum);
        Request memory q=Request(id,pools.contributionPool(),token,amount,1,block.timestamp+240,growth);
        uint256 tokens=zzz.balanceOf(owner);
        uint256 balance=owner.balance;
        require(coin.allowance(owner,address(entry))==0,"prior allowance");
        if(token!=address(0)){
            vm.prank(owner);
            require(coin.approve(address(entry),amount),"approval");
        }
        uint256 shares=vault.sharesOf(id);
        uint256 supply=vault.bucketTotalShares(bucket);
        uint256 paid=vault.contributionUSD(id);
        Position memory p=vault.group(bucket);
        uint128 initial=lp(main);
        uint128 other=lp(residual);
        uint256 incumbent=nft.tokenAtOrdinal(2);
        (uint256 e1,uint256 e2)=owed(incumbent,address(0));
        (uint256 z1,uint256 z2)=owed(incumbent,address(zzz));
        review=policy.entryFingerprint();
        q.floor=size(q);
        cycle(q);
        require(coin.allowance(owner,address(entry))==(token==address(0)?0:amount),"preserve allowance");
        q.deadline=block.timestamp+240;
        require(size(q)==q.floor,"new quote");
        uint256 used=attempt(q,"");
        require(owner.balance+(token==address(0)?amount:0)==balance &&
            zzz.balanceOf(owner)+(token==address(0)?0:amount)==tokens && coin.allowance(owner,address(entry))==0 &&
            address(entry).balance==0 && zzz.balanceOf(address(entry))==0 &&
            coin.allowance(address(entry),address(vault))==0,"exact settlement");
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
        }else require(royalty.weightOf(id)==oldWeight,"growth weight");
        string memory key=string.concat(token==address(0)?"ETH ":"ZZZ ",growth?"growth ":"activation ");
        emit log_named_uint(string.concat(key,"frame"),used);
        emit log_named_uint(string.concat(key,"added L"),q.floor);
        emit log_named_uint(string.concat(key,"credited USD18"),vault.contributionUSD(id)-paid);
        emit log_named_uint(string.concat(key,"raw amount"),q.amount);
    }
    function branch(address token) private {
        bytes32 start=holderSet(999);
        exercise(token,false);
        require(holderSet(1000)==start,"incumbents after activation");
        exercise(token,true);
        require(holderSet(1000)==start && refusals==36,"incumbents after growth");
        emit log_named_uint(token==address(0)?"native refusals":"token refusals",refusals);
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
        controls.deal(owner,1 ether);
        uint256 fund=rawAmount(120 ether);
        if(zzz.balanceOf(owner)<fund){
            vm.prank(gov);
            require(coin.transfer(owner,fund),"fund test holder");
        }
        vm.prank(owner);
        require(coin.approve(address(entry),0),"clear fixture allowance");
        Dual memory eth=source.policy(source.activePolicy(address(0)));
        Dual memory z=source.policy(source.activePolicy(address(zzz)));
        emit log_named_uint("ETH deviation bps",eth.spread);
        emit log_named_uint("ZZZ deviation bps",z.spread);
        emit log_named_uint("ETH age A",eth.a.maxAge);
        emit log_named_uint("ETH age B",eth.b.maxAge);
        emit log_named_uint("ZZZ age A",z.a.maxAge);
        emit log_named_uint("ZZZ age B",z.b.maxAge);
        bytes32 mark=state();
        uint256 snap=vm.snapshotState();
        branch(address(0));
        require(vm.revertToState(snap) && mark==state() && refusals==0,"branch isolation");
        branch(address(zzz));
    }
}
struct Source { address feed; bytes32 codeHash; bytes32 independence; uint32 maxAge; uint8 digits; }
struct Dual { address token; Source a; Source b; uint16 spread; uint8 assetDecimals; bytes32 review; }
interface Feed {
    function set(int256,uint256,uint256) external;
    function activePolicy(address) external view returns(bytes32);
    function policy(bytes32) external view returns(Dual memory);
}
interface PriceVm {
    function deal(address,uint256) external;
    function mockCallRevert(address,bytes calldata,bytes calldata) external;
    function clearMockedCalls() external;
}
