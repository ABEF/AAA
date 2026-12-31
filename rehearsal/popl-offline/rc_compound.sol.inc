// SPDX-License-Identifier: MIT
pragma solidity 0.8.26;

// Private offline fixture. Unchanged helper bodies are pinned by the wrapper.
INTERFACES
struct Notice {bytes32[] topics; bytes data; address emitter;}
interface Operations {
    function recordLogs() external;
    function getRecordedLogs() external returns(Notice[] memory);
    function lastCompound(uint256) external view returns(uint64);
    function compoundInterval(bytes32) external view returns(uint32);
    function compoundReady(uint256) external view returns(bool);
    function setKeeper(address,bool) external;
    function keeperAuthorized(address) external view returns(bool);
    function compound(uint256,uint128,uint256) external;
}
contract CompoundReview {
    Vm constant vm=Vm(address(uint160(uint256(keccak256("hevm cheat code")))));
    event log_named_uint(string name,uint256 value);
    ADDRESS_CONSTANTS
    address constant worker=address(0xa67215);
    Operations constant schedule=Operations(address(budget));
    Operations constant admin=Operations(address(access));
    Checks constant cash=Checks(address(rewards));
    Checks constant viewV4=Checks(address(stateView));
    uint256 bucket;
    uint256 main;
    uint256 residual;
    bytes32 pool;
    uint256 item;
    uint256 refusal;
    HELPERS

    function mark() private view returns(bytes32) {
        return keccak256(abi.encode(digest(),schedule.lastCompound(bucket),nft.ownerOf(item),
            owed(item,address(0)),owed(item,address(zzz)),statePrice()));
    }
    function statePrice() private view returns(uint160 p){
        (p,,,)=stateView.getSlot0(pool);
    }
    function callKeeper(address who,uint128 floor,uint256 expiry,string memory expected) private {
        bytes32 original=mark();
        bytes memory data=abi.encodeCall(Operations.compound,(bucket,floor,expiry));
        vm.prank(who);
        (bool ok,bytes memory reply)=address(compounder).call{gas:24000000}(data);
        if(bytes(expected).length==0){
            if(!ok)assembly("memory-safe"){revert(add(reply,32),mload(reply))}
            require(reply.length==0 && mark()!=original,"success");
        } else {
            require(!ok && reply.length==4 && bytes4(reply)==bytes4(keccak256(bytes(expected))),expected);
            require(mark()==original,"compound rollback");
            ++refusal;
        }
    }
    function prepare() private {
        bucket=vault.bucketAt(0);
        Position memory p=vault.group(bucket);
        pool=p.pool;
        main=p.main;
        residual=liquidity.secondaryId(main);
        item=nft.tokenAtOrdinal(1);
        require(residual!=0 && main!=0 && lp(residual)>0 && lp(main)>0,"portfolio");
        require(!admin.keeperAuthorized(worker),"scratch caller");
        vm.prank(access.governance());
        admin.setKeeper(worker,true);
        require(schedule.compoundInterval(pool)==3600 && schedule.lastCompound(bucket)<=p.updated,"policy");
        uint160 price=statePrice();
        vm.prank(TRADER);
        require(Checks(address(zzz)).approve(address(actor),10000000 ether),"trade allowance");
        vm.prank(TRADER);
        actor.moveTo(price*1022/1000,10000000 ether);
        collect("external");
        // New earnings remain in the venue while the first reserve is waiting.
        vm.prank(TRADER);
        actor.moveTo{value:8000 ether}(price,8000 ether);
        require(statePrice()==price && vault.group(bucket).updated==p.updated,"trade and clock");
        address owner=nft.ownerOf(item);
        vm.prank(owner);
        Checks(address(nft)).transferFrom(owner,address(0x672211),item);
    }
    function interrupt() private {
        uint256 due=block.timestamp;
        require(due>=uint256(vault.group(bucket).updated)+schedule.compoundInterval(pool)
            && schedule.compoundReady(bucket),"due gate");
        address gov=access.governance();
        vm.prank(gov);
        Checks(address(access)).setPaused(true);
        callKeeper(worker,1,due+100,"Paused()");
        vm.prank(gov);
        admin.setKeeper(worker,false);
        vm.prank(gov);
        Checks(address(access)).setPaused(false);
        callKeeper(worker,1,due+100,"Unauthorized()");
        vm.prank(gov);
        admin.setKeeper(worker,true);
        callKeeper(worker,1,due-1,"Expired()");
        callKeeper(worker,0,due+100,"InvalidAmount()");
        emit log_named_uint("attempt",due);
    }

    // The reserve available after the internal opening harvest is released once.
    // Revenue from any balancing swap belongs to the second harvest instead.
    function matchAsset(Book memory prior,address asset,uint256 a,uint256 b,uint256 released) private view {
        uint256 first=(prior.dust+a)/20;
        uint256 last=((prior.dust+a)%20+b)/20;
        uint256 total=first+last;
        Book memory after_=balance(asset);
        require(released==prior.compound+first && after_.compound==last,"reserve timing");
        require(after_.lp==prior.lp+total*16 && after_.collective==prior.collective+total*2 &&
            after_.debt==prior.debt+total*18 && after_.direct==prior.direct &&
            after_.burn==prior.burn+total && after_.dust==(prior.dust+a+b)%20,"independent books");
    }
    function verifyLogs(Book memory beforeETH,Book memory beforeZZZ,uint256 pendingETH) private {
        Notice[] memory logs=Operations(address(vm)).getRecordedLogs();
        uint256[3] memory eth;
        uint256[3] memory z;
        uint256 index;
        for(uint256 i;i<logs.length;++i) {
            Notice memory evt=logs[i];
            if(evt.emitter!=address(vault)) continue;
            require(evt.topics.length==2 && uint256(evt.topics[1])==bucket && index<3 &&
                evt.topics[0]==(index==2 ? keccak256("Compounded(uint256,uint256,uint256)") :
                keccak256("FeesCollected(uint256,uint256,uint256)")),"event sequence");
            (eth[index],z[index])=abi.decode(evt.data,(uint256,uint256));
            ++index;
        }
        require(index==3 && pendingETH>0 && eth[0]==pendingETH && z[0]==0 && eth[2]>0 && z[2]>0,"gross");
        matchAsset(beforeETH,address(0),eth[0],eth[1],eth[2]);
        matchAsset(beforeZZZ,address(zzz),z[0],z[1],z[2]);
        emit log_named_uint("pre swap ETH",eth[0]);
        emit log_named_uint("post swap ETH",eth[1]);
        emit log_named_uint("post swap ZZZ",z[1]);
        emit log_named_uint("released ETH",eth[2]);
        emit log_named_uint("released ZZZ",z[2]);
        emit log_named_uint("new reserve ETH",balance(address(0)).compound);
        emit log_named_uint("new reserve ZZZ",balance(address(zzz)).compound);
    }
    function execute() private {
        Position memory original=vault.group(bucket);
        uint128 initial=lp(main);
        uint128 other=lp(residual);
        Book memory beforeETH=balance(address(0));
        Book memory beforeZZZ=balance(address(zzz));
        (uint256 a,)=growth(main);
        (uint256 b,)=growth(residual);
        uint256 oldClaim=owed(item,address(zzz));
        require(a>0 && b>0 && oldClaim>0,"funded both");
        uint256 saved=vm.snapshotState();
        callKeeper(worker,1,block.timestamp+100,"");
        uint128 added=lp(main)-initial;
        require(vm.revertToState(saved) && added>0 && lp(main)==initial,"sizing");
        callKeeper(worker,added+1,block.timestamp+100,"Slippage()");
        Operations(address(vm)).recordLogs();
        callKeeper(worker,added,block.timestamp+100,"");
        verifyLogs(beforeETH,beforeZZZ,a+b);
        Position memory current=vault.group(bucket);
        require(current.pool==pool && current.main==main && liquidity.secondaryId(main)==residual &&
            current.center==original.center && current.updated==original.updated && current.status==original.status &&
            current.deposit==original.deposit && lp(main)==initial+added && lp(residual)==other,"position");
        require(schedule.lastCompound(bucket)==block.timestamp && !schedule.compoundReady(bucket) &&
            owed(item,address(zzz))>=oldClaim,"clock and holder");
        callKeeper(worker,added,block.timestamp+100,"InvalidState()");
        emit log_named_uint("added L",added);
        emit log_named_uint("last compound",schedule.lastCompound(bucket));
        emit log_named_uint("last rebalance",current.updated);
        uint256 following=uint256(schedule.lastCompound(bucket))+schedule.compoundInterval(pool);
        vm.warp(following-1);
        require(!schedule.compoundReady(bucket),"early window");
        callKeeper(worker,1,following+99,"InvalidState()");
        emit log_named_uint("early refusal",block.timestamp);
    }
    function testMaximum() public {
        vm.chainId(4663);
        vm.loadAllocs("private-genesis.json");
        vm.warp(1796866085);
        require(address(vault).codehash==0x3f305cff4f29170f691f81b263b44e4e62e2f95b8718a82c91d23ce3c791fb3d,"Vault");
        prepare();
        bytes32 rights=holderSet(999);
        reconcile();
        interrupt();
        execute();
        require(holderSet(999)==rights && refusal==7,"no dilution");
        reconcile();
        emit log_named_uint("refusals",refusal);
    }
}
