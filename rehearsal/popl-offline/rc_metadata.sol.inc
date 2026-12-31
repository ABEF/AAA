// SPDX-License-Identifier: MIT
pragma solidity 0.8.26;

// The only writes below are calls in a scratch Foundry test using the pinned lab allocation.
INTERFACES
struct Record {bytes32[] topics; bytes data; address emitter;}
interface Logs {
    function recordLogs() external;
    function getRecordedLogs() external returns(Record[] memory);
    function deal(address,uint256) external;
}
interface Info {
    function artworkBaseURI() external view returns(string memory);
    function artworkOrderHash() external view returns(bytes32);
    function tokenURI(uint256) external view returns(string memory);
    function currentLPValue(uint256) external view returns(bool,uint256);
    function evolution(uint256) external view returns(bool,uint8);
    function metadataLifecycleFingerprint(uint256) external view returns(bytes32);
    function transferFrom(address,address,uint256) external;
    function refreshMetadata(uint256) external;
    function setEvolutionThresholds(uint128,uint128,bytes32) external;
    function beginCollectiveExit(bytes32) external;
    function closeBucket(uint256,uint256,uint256,uint256) external;
    function allocatePrincipal(uint256) external;
    function exitPhase() external view returns(uint8);
    function principalOf(uint256) external view returns(uint256,uint256,bool,bool);
    function distributePrincipal(uint256[] calldata) external returns(uint256);
}
contract MetadataLife {
    Vm constant vm=Vm(address(uint160(uint256(keccak256("hevm cheat code")))));
    Logs constant logVm=Logs(address(vm));
    ADDRESS_CONSTANTS
    Info constant art=Info(address(nft));
    event log_named_string(string name,string value);
    event log_named_uint(string name,uint256 value);
    event log_named_bytes32(string name,bytes32 value);
    address gov;
    uint256 id;
    uint256 bucket;
    function events(uint256 ordinal,uint256 count,uint256 batches) private {
        Record[] memory logs=logVm.getRecordedLogs();
        uint256 singles;
        uint256 ranges;
        for(uint256 i;i<logs.length;++i){
            Record memory rec=logs[i];
            if(rec.emitter!=address(nft) || rec.topics.length==0)continue;
            if(rec.topics[0]==keccak256("MetadataUpdate(uint256)")){
                require(rec.topics.length==1 && rec.data.length==32 &&
                    abi.decode(rec.data,(uint256))==nft.tokenAtOrdinal(ordinal+singles),"wrong id");
                ++singles;
            }else if(rec.topics[0]==keccak256("BatchMetadataUpdate(uint256,uint256)")){
                (uint256 first,uint256 last)=abi.decode(rec.data,(uint256,uint256));
                require(rec.topics.length==1 && rec.data.length==64 && first==0 && last==type(uint256).max,"range");
                ++ranges;
            }
        }
        require(singles==count && ranges==batches,"notifications");
    }
    function state(string memory label,uint256 ordinal,uint8 stage,bool available) private returns(bytes32 key) {
        uint256 item=nft.tokenAtOrdinal(ordinal);
        (bool valued,uint256 raw)=art.currentLPValue(item);
        (bool seen,uint8 level)=art.evolution(item);
        require(seen==available && valued==available,"availability");
        require(stage==255 ? (level>=1 && level<=3) : level==stage,"tier");
        require((stage==0 || stage==4 || !available) ? raw==0 : raw>0,"mark");
        require(royalty.weightOf(item)==(stage==0 ? 0 : ordinal==1000 ? 1 : ordinal==1 ? 2 : 3),"ledger");
        key=renderer.metadataLifecycleFingerprint(item);
        emit log_named_uint(string.concat(label," ID"),item);
        emit log_named_uint(string.concat(label," mark"),raw);
        emit log_named_string(label,art.tokenURI(item));
    }
    function contribute(uint256 amount,bool grow) private {
        uint256 old=vault.sharesOf(id);
        address who=nft.ownerOf(id);
        Request memory q=Request(id,pools.contributionPool(),address(0),amount,1,block.timestamp+240,grow);
        bytes32 pin=policy.entryFingerprint();
        logVm.recordLogs();
        vm.prank(who);
        entry.executeReviewed{gas:32000000,value:amount}(q,300,pin);
        events(1000,1,0);
        require(vault.sharesOf(id)>old,"LP increase");
    }
    function ordinary() private {
        bytes32 before_=state("dormant",1000,0,true);
        state("rare",1,255,true);
        state("legendary",18,255,true);
        uint256 checkpoint=vm.snapshotState();
        vm.prank(gov);
        control.setPaused(true);
        vm.prank(gov);
        exit.beginCollectiveExit(keccak256("pre-activation shutdown"));
        string memory closed=art.tokenURI(id);
        require(royalty.weightOf(id)==0 && vm.revertToState(checkpoint),"dormant branch");
        emit log_named_string("closed dormant",closed);
        address from=nft.ownerOf(id);
        logVm.deal(from,2 ether);
        contribute(0.055 ether,false);
        bytes32 active=state("activated",1000,1,true);
        require(active!=before_,"activation key");
        contribute(0.55 ether,true);
        require(active==state("enhanced",1000,2,true),"economic-only change");
        logVm.recordLogs();
        vm.prank(gov);
        Info(address(policy)).setEvolutionThresholds(100 ether,1000 ether,keccak256("tier thresholds"));
        events(0,0,1);
        require(active==state("singularity",1000,3,true),"policy key");
        // Test a real stale price and return to the exact pre-fault state.
        checkpoint=vm.snapshotState();
        vm.warp(1796866085+365 days);
        (bool valued,)=art.currentLPValue(id);
        require(!valued && renderer.metadataLifecycleFingerprint(id)==active,"outage");
        string memory fallbackURI=art.tokenURI(id);
        require(vm.revertToState(checkpoint),"restore");
        emit log_named_string("unavailable",fallbackURI);
        logVm.recordLogs();
        vm.prank(from);
        art.transferFrom(from,address(0xa51099),id);
        require(nft.ownerOf(id)==address(0xa51099),"transfer");
        events(0,0,0);
        require(active==state("transferred",1000,3,true),"owner key");
        logVm.recordLogs();
        art.refreshMetadata(id);
        events(1000,1,0);
    }
    function terminal() private {
        vm.prank(gov);
        control.setPaused(true);
        bytes32 paused=state("paused",1000,3,true);
        logVm.recordLogs();
        vm.prank(gov);
        exit.beginCollectiveExit(keccak256("metadata exit"));
        events(0,0,1);
        bytes32 starting=state("closing",1000,3,true);
        require(starting!=paused,"closing key");
        logVm.recordLogs();
        vm.prank(gov);
        exit.closeBucket{gas:24000000}(bucket,1,1,block.timestamp+200);
        events(0,0,1);
        bytes32 pending=state("closed",1000,4,true);
        require(exit.exitPhase()==2 && pending!=starting,"closed key");
        for(uint256 n=1;n<=1000;n+=32){
            logVm.recordLogs();
            vm.prank(gov);
            exit.allocatePrincipal{gas:24000000}(32);
            events(n,n==993?8:32,n==993?1:0);
            if(n==1)state("allocated",1,4,true);
        }
        require(exit.exitPhase()==3,"phase");
        bytes32 payableKey=state("payable",1000,4,true);
        require(payableKey!=pending,"payable key");
        (uint256 e,uint256 z,bool allocated,bool paid)=exit.principalOf(id);
        require(allocated && !paid && e>0 && z>0,"principal");
        uint256[] memory ids=new uint256[](1);
        ids[0]=id;
        logVm.recordLogs();
        vm.prank(gov);
        require(exit.distributePrincipal{gas:24000000}(ids)==1,"distribution");
        events(1000,1,0);
        (uint256 a,uint256 b,bool done,bool sent)=exit.principalOf(id);
        require(e==a && z==b && done && sent && state("paid",1000,4,true)!=payableKey,"paid key");
    }
    function testMaximum() public {
        vm.chainId(4663);
        vm.loadAllocs("private-genesis.json");
        vm.warp(1796866085);
        require(address(vault).codehash==0x3f305cff4f29170f691f81b263b44e4e62e2f95b8718a82c91d23ce3c791fb3d,"Vault");
        gov=access.governance();
        bucket=vault.bucketAt(0);
        id=nft.tokenAtOrdinal(1000);
        require(vault.sharesOf(id)==0 && liquidity.secondaryId(vault.group(bucket).main)!=0,"seed");
        emit log_named_string("root",art.artworkBaseURI());
        emit log_named_bytes32("order",art.artworkOrderHash());
        ordinary();
        terminal();
    }
}
