struct Policy {
    address source; address output; Key key; address manager; address state;
    bytes32 srcHash; bytes32 outHash; bytes32 managerHash; bytes32 stateHash; bytes32 reviewHash;
}
interface Convert {
    function assets(uint256) external view returns(address);
    function convertBatch(address,uint256[] calldata,bytes32,uint256,uint256) external returns(uint256);
    function addV4Route(Policy calldata) external returns(bytes32);
    function setEnabled(bool) external;
    function setRouteEnabled(bytes32,bool) external;
    function conversionLossBps() external view returns(uint16);
    function keeperAuthorized(address) external view returns(bool);
    function quote(address,address,uint256) external view returns(uint256);
    function allowance(address,address) external view returns(uint256);
    function claimable(uint256,address) external view returns(uint256);
}
struct Row {uint256 id; uint256 own; uint256 shared; uint256 ownETH; uint256 sharedETH;}
FEE_SUPPORT
    Convert constant route=Convert(address(converter));
    Convert constant payoutLedger=Convert(address(rewards));
    bytes32 path;
    address keeper;
    uint256[] chosen;
    function register() private {
        keeper=access.governance();
        require(Convert(address(access)).keeperAuthorized(keeper) && route.conversionLossBps()==100,"fixture terms");
        Key memory key=pools.accounting(pool).key;
        require(keccak256(abi.encode(key))==pool && key.a==address(0) && key.b==address(zzz),"key");
        Policy memory plan=Policy(address(zzz),address(0),key,address(manager),address(stateView),address(zzz).codehash,
            keccak256("ZZZ_NATIVE_ETH_V1"),address(manager).codehash,address(stateView).codehash,keccak256("RC1 scratch route"));
        vm.prank(keeper);
        path=route.addV4Route(plan);
        require(path==keccak256(abi.encode(keccak256("ZZZ_TYPED_V4_ROUTE_V1"),block.chainid,address(executor),
            address(route),plan)),"route binding");
        vm.prank(keeper);
        route.setEnabled(true);
    }
    function append(uint256 ordinal) private {
        uint256 id=nft.tokenAtOrdinal(ordinal);
        chosen.push(id);
        uint256 i=chosen.length-1;
        while(i!=0 && chosen[i-1]>id) {
            chosen[i]=chosen[i-1]; chosen[i-1]=id; --i;
        }
    }
    function at(uint256 id) private view returns(Row memory r){
        r.id=id;
        (r.own,r.shared)=cash.claimableComponents(id,address(zzz));
        (r.ownETH,r.sharedETH)=cash.claimableComponents(id,address(0));
    }
    function status() private view returns(bytes32 mark){
        mark=keccak256(abi.encode(digest(),funds(address(manager),address(zzz)),address(manager).balance));
        for(uint256 i;i<chosen.length;++i)mark=keccak256(abi.encode(mark,at(chosen[i])));
    }
    function clean() private view {
        require(Convert(address(zzz)).allowance(address(rewards),address(route))==0 &&
            Convert(address(zzz)).allowance(address(route),address(executor))==0,"residual approval");
        require(address(route).balance==0 && address(executor).balance==0 && zzz.balanceOf(address(route))==0 &&
            zzz.balanceOf(address(executor))==0,"residue");
    }
    function denied(uint256 floor,string memory reason) private {
        bytes32 mark=status();
        vm.prank(keeper);
        (bool success,bytes memory err)=address(rewards).call{gas:24000000}(
            abi.encodeCall(Convert.convertBatch,(address(zzz),chosen,path,floor,block.timestamp+100)));
        require(!success && keccak256(err)==keccak256(abi.encodeWithSignature(reason)),reason);
        clean();
        require(status()==mark,"partial conversion");
        ++refusal;
    }
    function sum() private view returns(uint256 total){
        for(uint256 i;i<chosen.length;++i)total+=owed(chosen[i],address(zzz));
    }
    function floorOf(uint256 amount) private view returns(uint256){
        uint256 quote=Convert(address(oracle)).quote(address(zzz),address(0),amount);
        require(quote>0 && route.conversionLossBps()==100,"floor");
        return (quote*99+99)/100;
    }
    function reserves() private view returns(bytes32 mark){
        address[2] memory assets=[address(0),address(zzz)];
        for(uint256 i;i<2;++i){
            address token=assets[i];
            Book memory b=balance(token);
            mark=keccak256(abi.encode(mark,b.compound,b.burn,b.dust));
        }
    }
    function credit(Row[] memory before_,uint256 amount,uint256 out) private view {
        uint256 cumulative;
        uint256 allocated;
        for(uint256 i;i<before_.length;++i){
            Row memory r=before_[i];
            Row memory current=at(r.id);
            require(current.own+current.shared==0 && r.own>0 && r.shared>0,"source debit");
            cumulative+=r.own;
            uint256 end=cumulative*out/amount;
            require(current.ownETH==r.ownETH+end-allocated,"own ETH credit");
            allocated=end;
            cumulative+=r.shared;
            end=cumulative*out/amount;
            require(current.sharedETH==r.sharedETH+end-allocated,"shared ETH credit");
            allocated=end;
        }
        require(cumulative==amount && allocated==out,"exact whole units");
    }
    function settle() private {
        Book memory coin=balance(address(zzz));
        Book memory native=balance(address(0));
        bytes32 lockedDigest=reserves();
        Row[] memory rows=new Row[](chosen.length);
        for(uint256 i;i<rows.length;++i)rows[i]=at(chosen[i]);
        uint256 total=sum();
        uint256 floor=floorOf(total);
        vm.prank(keeper);
        uint256 out=payoutLedger.convertBatch{gas:24000000}(address(zzz),chosen,path,floor,block.timestamp+100);
        clean();
        require(total>0 && out>=floor && reserves()==lockedDigest,"limits");
        credit(rows,total,out);
        Book memory tokenAfter=balance(address(zzz));
        Book memory nativeAfter=balance(address(0));
        require(tokenAfter.debt+total==coin.debt && nativeAfter.debt==native.debt+out &&
            nativeAfter.direct==native.direct+out && nativeAfter.lp==native.lp &&
            nativeAfter.collective==native.collective,"conversion debt");
        emit log_named_uint("input ZZZ",total);
        emit log_named_uint("minimum wei",floor);
        emit log_named_uint("output wei",out);
    }
    function rights() private view returns(bytes32 mark){
        Convert rr=Convert(address(royalty));
        Read currency=Read(rr.assets(1));
        require(address(currency)!=address(0),"royalty asset");
        for(uint256 i;i<chosen.length;++i){
            uint256 id=chosen[i];
            mark=keccak256(abi.encode(mark,id,royalty.weightOf(id),rr.claimable(id,address(0)),rr.claimable(id,address(currency))));
        }
        mark=keccak256(abi.encode(mark,royalty.accounted(address(0)),royalty.accounted(address(currency)),
            address(royalty).balance,currency.balanceOf(address(royalty))));
    }
    function testMaximum() public {
        vm.chainId(4663);
        vm.loadAllocs("private-genesis.json");
        vm.warp(1796866085);
        require(address(vault).codehash==0x3f305cff4f29170f691f81b263b44e4e62e2f95b8718a82c91d23ce3c791fb3d,"Vault");
        bucket=vault.bucketAt(0);pool=vault.group(bucket).pool;
        main=vault.group(bucket).main;residual=liquidity.secondaryId(main);
        append(1);append(6);append(337);append(999);
        item=chosen[0];
        bytes32 tracked=rights();
        bytes32 original=principal();
        register();
        (uint160 price,,,)=stateView.getSlot0(pool);
        vm.prank(TRADER);
        require(Checks(address(zzz)).approve(address(actor),100000 ether),"external allowance");
        vm.prank(TRADER);
        actor.moveTo(price*1001/1000,100000 ether);
        collect("fund");
        uint256 oldFloor=floorOf(sum());
        denied(oldFloor,"Slippage()");
        vm.prank(TRADER);
        actor.moveTo{value:8000 ether}(price*999/1000,8000 ether);
        vm.prank(keeper);
        route.setRouteEnabled(path,false);
        denied(oldFloor,"InvalidConfiguration()");
        // A holder takes raw ZZZ while conversion is stopped. Transfer carries all other unpaid rights.
        address owner=nft.ownerOf(item);
        vm.prank(owner);
        Checks(address(nft)).transferFrom(owner,next,item);
        payout(address(zzz),"source paid");
        vm.prank(keeper);
        route.setRouteEnabled(path,true);
        denied(oldFloor,"Slippage()");
        emit log_named_uint("stale minimum wei",oldFloor);
        // Recreate a fresh sorted subset and verify the abandoned row is not credited.
        bytes32 skipped=keccak256(abi.encode(at(item)));
        for(uint256 i=0;i<3;++i)chosen[i]=chosen[i+1];
        chosen.pop();
        reconcile();
        settle();
        require(keccak256(abi.encode(at(item)))==skipped,"excluded claim");
        denied(1,"InvalidAmount()");
        uint256 old=item;
        item=chosen[0];
        address prior=nft.ownerOf(item);
        vm.prank(prior);
        Checks(address(nft)).transferFrom(prior,next,item);
        reject(prior,address(rewards),abi.encodeCall(Checks.claim,(item,address(0))));
        payout(address(0),"converted claim wei");
        item=old;
        chosen.push(old);
        for(uint256 i=3;i>0;--i)chosen[i]=chosen[i-1];
        chosen[0]=old;
        require(principal()==original && rights()==tracked && refusal==5,"rights");
        reconcile();
        emit log_named_uint("refusals",refusal);
    }
}
