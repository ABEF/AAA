// SPDX-License-Identifier: MIT
pragma solidity 0.8.26;

// Private RC1 fixture only. Holder rights, reserves and burn output are distinct.
INTERFACES
struct Notice {bytes32[] topics; bytes data; address emitter;}
interface Operation {
    function recordLogs() external;
    function getRecordedLogs() external returns(Notice[] memory);
    function totalSupply() external view returns(uint256);
    function priceBounds(address) external view returns(uint256,uint256,bytes32);
    function tokenDecimals(address) external view returns(uint8);
    function setKeeper(address,bool) external;
    function keeperAuthorized(address) external view returns(bool);
    function setOperatingTradeUSD(uint256) external;
    function operatingTradeUSD() external view returns(uint256);
    function setMaximumTradeUSD(uint256,bytes32) external;
    function maxTradeUSD() external view returns(uint256);
    function zzz() external view returns(address);
    function execute(address,uint256,bytes32,uint256) external;
}

contract BurnReview {
    Vm constant vm=Vm(address(uint160(uint256(keccak256("hevm cheat code")))));
    event log_named_uint(string name,uint256 value);
    ADDRESS_CONSTANTS
    address constant worker=address(0xa67215);
    Operation constant admin=Operation(address(access));
    Operation constant controller=Operation(address(purchase));
    Operation constant supplyView=Operation(address(zzz));
    Operation constant prices=Operation(address(oracle));
    Operation constant logs=Operation(address(vm));
    Checks constant cash=Checks(address(rewards));
    Checks constant viewV4=Checks(address(stateView));
    uint256 bucket;
    uint256 main;
    uint256 residual;
    bytes32 pool;
    uint256 item;
    uint256 refused;
    HELPERS

    function everyHolder() private view returns(bytes32 result) {
        uint256 totalETH;
        uint256 totalZZZ;
        uint256 active;
        for(uint256 i=1;i<=1000;++i){
            uint256 id=nft.tokenAtOrdinal(i);
            uint256 shares=vault.sharesOf(id);
            (uint256 e1,uint256 e2)=cash.claimableComponents(id,address(0));
            (uint256 z1,uint256 z2)=cash.claimableComponents(id,address(zzz));
            totalETH+=e1+e2;
            totalZZZ+=z1+z2;
            if(shares>0)++active;
            else require(e1+e2+z1+z2==0,"dormant claim");
            result=keccak256(abi.encode(result,id,nft.ownerOf(id),shares,royalty.weightOf(id),e1,e2,z1,z2));
        }
        require(active==999 && totalETH==balance(address(0)).debt && totalZZZ==balance(address(zzz)).debt,
            "holder liabilities");
    }
    function setupFees() private {
        bucket=vault.bucketAt(0);
        Position memory p=vault.group(bucket);
        main=p.main;
        pool=p.pool;
        residual=liquidity.secondaryId(main);
        item=nft.tokenAtOrdinal(1);
        require(main!=0 && residual!=0 && controller.zzz()==address(zzz) && !admin.keeperAuthorized(worker),"bindings");
        vm.prank(access.governance());
        admin.setKeeper(worker,true);
        (uint160 initial,,,)=stateView.getSlot0(pool);
        vm.prank(TRADER);
        require(Checks(address(zzz)).approve(address(actor),10000000 ether),"trader");
        vm.prank(TRADER);
        actor.moveTo(initial*1022/1000,10000000 ether);
        collect("out");
        vm.prank(TRADER);
        actor.moveTo{value:8000 ether}(initial,8000 ether);
        collect("back");
        require(funds(address(purchase),address(0))==0 && zzz.balanceOf(address(purchase))==0,"initial residue");
    }
    function venue() private view returns(bytes32) {
        (uint160 price,int24 tick,,)=stateView.getSlot0(pool);
        return keccak256(abi.encode(price,tick,address(manager).balance,zzz.balanceOf(address(manager))));
    }
    function mark() private view returns(bytes32) {
        return keccak256(abi.encode(digest(),venue(),supplyView.totalSupply(),address(purchase).balance,
            zzz.balanceOf(address(purchase)),controller.operatingTradeUSD(),controller.maxTradeUSD()));
    }
    function deny(address input,uint256 amount,bytes32 route,uint256 end,string memory expected) private {
        bytes32 before_=mark();
        bytes memory data=abi.encodeCall(Operation.execute,(input,amount,route,end));
        vm.prank(worker);
        (bool ok,bytes memory reply)=address(purchase).call{gas:24000000}(data);
        require(!ok && reply.length==4 && bytes4(reply)==bytes4(keccak256(bytes(expected))),expected);
        require(mark()==before_,"rollback");
        ++refused;
    }
    function interrupt(uint256 eth,uint256 z) private {
        address gov=access.governance();
        uint256 end=block.timestamp+100;
        vm.prank(gov);
        Checks(address(access)).setPaused(true);
        deny(address(0),eth,pool,end,"Paused()");
        vm.prank(gov);
        admin.setKeeper(worker,false);
        vm.prank(gov);
        Checks(address(access)).setPaused(false);
        deny(address(zzz),z,pool,end,"Unauthorized()");
        vm.prank(gov);
        admin.setKeeper(worker,true);
        deny(address(0),eth,pool,block.timestamp-1,"Expired()");
        deny(address(0),eth,pool,block.timestamp+601,"Expired()");
        deny(address(zzz),z+1,pool,end,"InvalidAmount()");
        vm.prank(gov);
        controller.setOperatingTradeUSD(0);
        deny(address(zzz),z,pool,end,"InvalidAmount()");
        deny(address(0),eth,pool,end,"InvalidAmount()");
    }
    function upperCost(uint256 eth) private view returns(uint256) {
        (,uint256 price,)=prices.priceBounds(address(0));
        uint256 base=10**prices.tokenDecimals(address(0));
        return (eth*price+base-1)/base;
    }
    // Isolate event decoding from the calling balance snapshots under pinned via-IR.
    function execution(address input,uint256 amount) external returns(uint256 acquired) {
        require(msg.sender==address(this),"fixture only");
        logs.recordLogs();
        vm.prank(worker);
        controller.execute{gas:24000000}(input,amount,pool,block.timestamp+100);
        Notice[] memory events=logs.getRecordedLogs();
        uint256 hits;
        for(uint256 i;i<events.length;++i) {
            Notice memory evt=events[i];
            if(evt.emitter!=address(purchase))continue;
            require(evt.topics.length==2 && evt.topics[0]==keccak256("BoughtAndBurned(address,uint256,uint256)") &&
                evt.topics[1]==bytes32(uint256(uint160(input))),"burn event");
            (uint256 used,uint256 output)=abi.decode(evt.data,(uint256,uint256));
            require(used==amount && output>0,"burn amounts");
            acquired=output;
            ++hits;
        }
        require(hits==1 && zzz.balanceOf(address(purchase))==0 && address(purchase).balance==0,"residue");
    }
    function directDuringVenueStop(uint256 eth,uint256 z) private {
        uint256 end=block.timestamp+100;
        address gov=access.governance();
        Config memory cfg=pools.accounting(pool);
        require(cfg.operations,"initial venue");
        deny(address(0),eth,bytes32(0),end,"InvalidConfiguration()");
        vm.prank(gov);
        pools.disablePool(pool,false,true);
        require(!pools.accounting(pool).operations,"disabled");
        deny(address(0),eth,pool,end,"InvalidState()");
        bytes32 beforeVenue=venue();
        uint256 beforeSupply=supplyView.totalSupply();
        require(this.execution(address(zzz),z)==z && supplyView.totalSupply()+z==beforeSupply &&
            venue()==beforeVenue && balance(address(zzz)).burn==0 && balance(address(0)).burn==eth,"direct");
        deny(address(zzz),z,pool,end,"InvalidAmount()");
        vm.prank(gov);
        require(pools.configureNative(cfg)==pool && keccak256(abi.encode(pools.accounting(pool)))==
            keccak256(abi.encode(cfg)),"restored");
    }
    function rejectPolicy(address caller,bytes memory op,string memory reason) private {
        bytes32 original=mark();
        vm.prank(caller);
        (bool ok,bytes memory result)=address(purchase).call(op);
        require(!ok && result.length==4 && bytes4(result)==bytes4(keccak256(bytes(reason))) &&
            mark()==original,"policy rollback");
    }
    // Keep the synthetic policy sequence in its own frame under pinned via-IR.
    function tighten(uint256 cost,uint256 limit) external returns(uint256 maximum) {
        require(msg.sender==address(this),"fixture only");
        address gov=access.governance();
        maximum=controller.maxTradeUSD();
        require(cost>1 && cost<limit && limit<=maximum,"test policy");
        bytes32 reviewed=keccak256(abi.encode(address(purchase),maximum,cost));
        bytes memory update=abi.encodeCall(Operation.setMaximumTradeUSD,(cost,reviewed));
        rejectPolicy(gov,update,"InvalidConfiguration()");
        vm.prank(gov);
        controller.setOperatingTradeUSD(cost-1);
        rejectPolicy(worker,update,"Unauthorized()");
        rejectPolicy(gov,abi.encodeCall(Operation.setMaximumTradeUSD,(cost,bytes32(0))),"InvalidConfiguration()");
        vm.prank(gov);
        controller.setMaximumTradeUSD(cost,reviewed);
        require(controller.maxTradeUSD()==cost && controller.operatingTradeUSD()==cost-1,"separate limits");
        rejectPolicy(gov,abi.encodeCall(Operation.setOperatingTradeUSD,(cost+1)),"InvalidConfiguration()");
        emit log_named_uint("original maximum USD18",maximum);
        emit log_named_uint("temporary maximum USD18",cost);
        emit log_named_uint("policy refusals",4);
    }
    function purchaseAndBurn(uint256 eth) private returns(uint256 output) {
        uint256 end=block.timestamp+100;
        uint256 cost=upperCost(eth);
        uint256 limit=controller.operatingTradeUSD();
        uint256 maximum=this.tighten(cost,limit);
        deny(address(0),eth,pool,end,"InvalidAmount()");
        vm.prank(access.governance());
        controller.setOperatingTradeUSD(cost);
        uint256 supplyBefore=supplyView.totalSupply();
        uint256 ethBefore=address(manager).balance;
        uint256 zBefore=zzz.balanceOf(address(manager));
        output=this.execution(address(0),eth);
        require(address(manager).balance==ethBefore+eth && zzz.balanceOf(address(manager))+output==zBefore &&
            supplyView.totalSupply()+output==supplyBefore && balance(address(0)).burn==0,"swap and burn");
        deny(address(0),eth,pool,end,"InvalidAmount()");
        vm.prank(access.governance());
        controller.setMaximumTradeUSD(maximum,keccak256(abi.encode(address(purchase),cost,maximum)));
        vm.prank(access.governance());
        controller.setOperatingTradeUSD(limit);
        require(controller.maxTradeUSD()==maximum && controller.operatingTradeUSD()==limit,"restored policy");
        emit log_named_uint("spent USD18",cost);
    }
    function testMaximum() public {
        vm.chainId(4663);
        vm.loadAllocs("private-genesis.json");
        vm.warp(1796866085);
        require(address(vault).codehash==0x3f305cff4f29170f691f81b263b44e4e62e2f95b8718a82c91d23ce3c791fb3d,"Vault");
        setupFees();
        Book memory eth=balance(address(0));
        Book memory z=balance(address(zzz));
        uint256 limit=controller.operatingTradeUSD();
        uint256 supply=supplyView.totalSupply();
        require(eth.burn>0 && z.burn>0 && limit>0,"both reserves");
        bytes32 holders=everyHolder();
        bytes32 shares=principal();
        interrupt(eth.burn,z.burn);
        vm.prank(access.governance());
        controller.setOperatingTradeUSD(limit);
        directDuringVenueStop(eth.burn,z.burn);
        uint256 bought=purchaseAndBurn(eth.burn);
        require(refused==12 && supply-supplyView.totalSupply()==bought+z.burn,"supply");
        emit log_named_uint("direct ZZZ",z.burn);
        emit log_named_uint("input wei",eth.burn);
        emit log_named_uint("purchased ZZZ",bought);
        emit log_named_uint("supply delta",supply-supplyView.totalSupply());
        eth.burn=0;
        z.burn=0;
        require(keccak256(abi.encode(eth,z))==keccak256(abi.encode(balance(address(0)),balance(address(zzz))))
            && principal()==shares && everyHolder()==holders,"segregation");
        // The buyback itself traded in this pool. Only the next collection credits that new fee.
        collect("after buyback");
        require(balance(address(0)).burn>0 && balance(address(zzz)).burn==0 && principal()==shares,"later harvest");
        emit log_named_uint("next ETH",balance(address(0)).burn);
        emit log_named_uint("refusals",refused);
    }
}
