// SPDX-License-Identifier: MIT
pragma solidity 0.8.26;

// Only the pinned lab allocation is loaded. Each invocation has a fresh call frame.
INTERFACES
struct Parking {
    uint256 bucket; bytes32 pool; uint256 main; uint256 shares; uint256 deposit;
    uint64 epoch; uint64 nonce; address token0; address token1; uint128 min0; uint128 min1;
    uint256 until; bytes32 review; bytes32 fingerprint;
}
struct Record {bytes32[] topics; bytes data; address emitter;}
interface Logs {
    function recordLogs() external;
    function getRecordedLogs() external returns(Record[] memory);
    function toString(uint256) external pure returns(string memory);
}
interface Info {
    function artworkBaseURI() external view returns(string memory);
    function artworkOrderHash() external view returns(bytes32);
    function tokenURI(uint256) external view returns(string memory);
    function currentLPValue(uint256) external view returns(bool,uint256);
    function evolution(uint256) external view returns(bool,uint8);
    function refreshMetadataRange(uint256,uint256) external;
    function mintOrdinalOf(uint256) external view returns(uint256);
    function traitsReady(uint256) external view returns(bool);
    function portfolioAmounts(uint256) external view returns(uint256,uint256);
    function executionPortfolioFingerprint(uint256) external view returns(bytes32);
    function custodyEpoch(uint256) external view returns(uint64);
    function parkingNonce(uint256) external view returns(uint64);
    function park(Parking calldata) external;
    function resume(uint256,bytes32,uint128,uint256) external;
}
contract ParkedMetadata {
    Vm constant vm=Vm(address(uint160(uint256(keccak256("hevm cheat code")))));
    Logs constant logs=Logs(address(vm));
    ADDRESS_CONSTANTS
    Info constant art=Info(address(nft));
    Info constant lp=Info(address(liquidity));
    event log_named_string(string name,string value);
    event log_named_uint(string name,uint256 value);
    event log_named_bytes32(string name,bytes32 value);

    function checkOne(uint256 ordinal,bool parked) external returns(bytes32 rights) {
        uint256 id=nft.tokenAtOrdinal(ordinal);
        require(id!=0 && art.mintOrdinalOf(id)==ordinal && art.traitsReady(id),"ordinal");
        uint256 shares=vault.sharesOf(id);
        uint256 weight=royalty.weightOf(id);
        bool dormant=ordinal==1000;
        require(dormant==(shares==0) && dormant==(weight==0),"enrolment");
        (bool valued,uint256 mark)=art.currentLPValue(id);
        (bool live,uint8 tier)=art.evolution(id);
        require(live==valued && valued==(dormant || !parked),"availability");
        require((dormant || parked)==(mark==0),"mark");
        require(tier==(dormant?0:mark>=10000 ether?3:mark>=1000 ether?2:1),"tier");
        rights=holding(ordinal);
        uint256 start=gasleft();
        string memory uri=art.tokenURI(id);
        uint256 used=start-gasleft();
        emit log_named_string("ordinal",string.concat(logs.toString(ordinal)," ",logs.toString(id)," ",
             logs.toString(weight)," ",logs.toString(mark)," ",logs.toString(used)," ",uri));
    }

    function holding(uint256 ordinal) private view returns(bytes32) {
        uint256 id=nft.tokenAtOrdinal(ordinal);
        return keccak256(abi.encode(ordinal,id,nft.ownerOf(id),vault.sharesOf(id),vault.nftBucket(id),
                                   vault.contributionUSD(id),royalty.weightOf(id),royalty.activationOrdinal(id)));
    }

    function notifications(uint256 first,uint256 count) private {
        Record[] memory items=logs.getRecordedLogs();
        uint256 matched;
        for(uint256 i;i<items.length;++i){
            Record memory rec=items[i];
            if(rec.emitter!=address(nft) || rec.topics.length==0)continue;
            require(rec.topics[0]!=keccak256("BatchMetadataUpdate(uint256,uint256)"),"unexpected full refresh");
            if(rec.topics[0]!=keccak256("MetadataUpdate(uint256)"))continue;
            require(rec.topics.length==1 && rec.data.length==32 &&
                abi.decode(rec.data,(uint256))==nft.tokenAtOrdinal(first+matched),"notification");
            ++matched;
        }
        require(matched==count,"refresh count");
    }

    function invalid(uint256 first,uint256 last) private {
        logs.recordLogs();
        (bool ok,bytes memory err)=address(art).call(abi.encodeCall(Info.refreshMetadataRange,(first,last)));
        require(!ok && err.length==4 && bytes4(err)==bytes4(keccak256("InvalidAmount()")),"invalid range");
        notifications(0,0);
    }

    function scan(bool parked) private returns(bytes32 rights) {
        emit log_named_uint("parked",parked?1:0);
        for(uint256 first=1;first<=1000;first+=50){
            logs.recordLogs();
            art.refreshMetadataRange(first,first+49);
            notifications(first,50);
            for(uint256 i=first;i<first+50;++i)rights=keccak256(abi.encode(rights,this.checkOne(i,parked)));
        }
    }

    function request(uint256 bucket,Position memory p) private view returns(Parking memory) {
        Key memory key=pools.accounting(p.pool).key;
        (uint256 a,uint256 b)=lp.portfolioAmounts(p.main);
        require(a!=0 && b!=0 && a<=type(uint128).max && b<=type(uint128).max,"amounts");
        return Parking(bucket,p.pool,p.main,vault.bucketTotalShares(bucket),p.deposit,exit.custodyEpoch(bucket),
            exit.parkingNonce(bucket),key.a,key.b,uint128(a),uint128(b),block.timestamp+200,
            keccak256("parked metadata lab"),lp.executionPortfolioFingerprint(p.main));
    }

    function testMaximum() public {
        vm.chainId(4663);
        vm.loadAllocs("private-genesis.json");
        vm.warp(1796866085);
        require(address(vault).codehash==0x3f305cff4f29170f691f81b263b44e4e62e2f95b8718a82c91d23ce3c791fb3d,"Vault");
        uint256 bucket=vault.bucketAt(0);
        Position memory p=vault.group(bucket);
        require(p.main!=0 && liquidity.secondaryId(p.main)!=0 && !control.paused(),"two legs");
        emit log_named_string("root",art.artworkBaseURI());
        emit log_named_bytes32("order",art.artworkOrderHash());
        address gov=access.governance();
        vm.prank(gov);
        control.setPaused(true);
        vm.prank(gov);
        pools.disablePool(p.pool,true,false);
        require(!pools.accounting(p.pool).deposits && pools.accounting(p.pool).operations,"flags");
        bytes32 original;
        for(uint256 i=1;i<=1000;++i)original=keccak256(abi.encode(original,holding(i)));
        Parking memory r=request(bucket,p);
        logs.recordLogs();
        vm.prank(gov);
        exit.park{gas:24000000}(r);
        notifications(0,0);
        Position memory parked=vault.group(bucket);
        require(parked.status==4 && parked.main==0 && liquidity.secondaryId(p.main)==0 &&
                parked.idleETH>=p.idleETH+r.min0 && parked.idleZZZ>=p.idleZZZ+r.min1,"parking");
        invalid(0,1); invalid(1,51); invalid(999,998); invalid(1000,1001);
        bytes32 parkedRights=scan(true);
        require(original==parkedRights,"parked rights");
        vm.prank(gov);
        control.setPaused(false);
        logs.recordLogs();
        vm.prank(gov);
        exit.resume{gas:24000000}(bucket,p.pool,1,block.timestamp+200);
        notifications(0,0);
        Position memory restored=vault.group(bucket);
        require(restored.status==1 && restored.main!=0 && restored.main!=p.main &&
                restored.pool==p.pool && vault.bucketTotalShares(bucket)==r.shares,"restored");
        require(!pools.accounting(p.pool).deposits,"deposit flags");
        require(parkedRights==scan(false),"rights drift");
        emit log_named_bytes32("rights",parkedRights);
    }
}
