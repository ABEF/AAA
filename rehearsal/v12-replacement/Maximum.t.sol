// SPDX-License-Identifier: MIT
pragma solidity 0.8.26;

// Test template populated by maximum.py only. No deployment, private keys or broadcast.
interface Vm {
    function loadAllocs(string calldata) external;
    function prank(address) external;
    function warp(uint256) external;
    function chainId(uint256) external;
    function snapshotState() external returns(uint256);
    function revertToState(uint256) external returns(bool);
}
struct System {
    I access; I coordinator; I vault; I members; I nft; I royalty; I rewards;
    I fees; I liquidity; I migration;
}
struct Parking {
    uint256 bucket; bytes32 pool; uint256 main; uint256 shares; uint256 deposit;
    uint64 epoch; uint64 nonce; address token0; address token1; uint128 min0; uint128 min1;
    uint256 deadline; bytes32 reviewHash; bytes32 portfolioHash;
}
struct Notice { uint256 chain; address controller; bytes32 deployment; bytes32 reviewHash; }
struct Group {
    bytes32 pool; uint256 main; uint256 idle0; uint256 idle1; uint256 deposit;
    uint160 center; uint64 last; uint8 status;
}
interface I {
    function access() external view returns(address);
    function governance() external view returns(address);
    function isSealed() external view returns(bool);
    function paused() external view returns(bool);
    function setPaused(bool) external;
    function canonicalState() external view returns(uint8);
    function incomingSource() external view returns(address);
    function deploymentCommitment() external view returns(bytes32);
    function startPreparation(Notice calldata) external;
    function bucketAt(uint256) external view returns(uint256);
    function group(uint256) external view returns(Group memory);
    function secondaryId(uint256) external view returns(uint256);
    function bucketTotalShares(uint256) external view returns(uint256);
    function parkingNonce(uint256) external view returns(uint64);
    function custodyEpoch(uint256) external view returns(uint64);
    function executionPortfolioFingerprint(uint256) external view returns(bytes32);
    function park(Parking calldata) external;
    function freeze() external;
    function settle(uint8) external;
    function exportRows(uint8,uint256) external;
    function importRows(uint8,bytes[] calldata) external;
    function moduleAt(uint8) external view returns(I);
    function canonicalExport(uint256) external view returns(bytes memory);
    function canonicalBacking(uint256) external view returns(address,uint256);
    function assetCount(uint256) external view returns(uint256);
    function recordCount(uint256) external view returns(uint256);
    function stateRoot() external view returns(bytes32);
    function exportRoot(uint256) external view returns(bytes32);
    function importRoot(uint256) external view returns(bytes32);
    function exportCursor(uint256) external view returns(uint256);
    function importCursor(uint256) external view returns(uint256);
    function handoffId() external view returns(bytes32);
    function phase() external view returns(uint8);
    function completeImport() external;
    function fund(uint8,uint256) external;
    function funded(uint8,uint256) external view returns(bool);
    function returned(uint8,uint256) external view returns(bool);
    function returnFunds(uint8,uint256) external;
    function commit() external;
    function abort() external;
    function finishAbort() external;
    function balanceOf(address) external view returns(uint256);
    function ownerOf(uint256) external view returns(address);
    function originalMintRecipient(uint256) external view returns(address);
    function tokenAtOrdinal(uint256) external view returns(uint256);
    function mintOrdinalOf(uint256) external view returns(uint256);
    function mintStageOf(uint256) external view returns(uint8);
    function mintedCount() external view returns(uint256);
    function artworkOrderHash() external view returns(bytes32);
    function eligible(uint256) external view returns(bool);
    function weightOf(uint256) external view returns(uint256);
    function activationOrdinal(uint256) external view returns(uint256);
    function nftBucket(uint256) external view returns(uint256);
    function sharesOf(uint256) external view returns(uint256);
    function contributionUSD(uint256) external view returns(uint256);
    function assets(uint256) external view returns(address);
    function assetCount() external view returns(uint256);
    function liabilities(address) external view returns(uint256);
    function allocationCursor(address) external view returns(uint256);
    function claimableComponents(uint256,address) external view returns(uint256,uint256);
    function claimable(uint256,address) external view returns(uint256);
    function claim(uint256,address) external returns(uint256);
    function mintEnd() external view returns(uint64);
    function royaltiesOpen() external view returns(bool);
    function sync(address) external returns(uint256);
}

contract MaximumTest {
    Vm constant vm = Vm(address(uint160(uint256(keccak256("hevm cheat code")))));
    event log_named_uint(string key, uint256 val);
    event log_named_bytes32(string key, bytes32 val);
    address constant ZZZ = TOKEN_ADDR;
    uint256 constant BOUND = 19_000_000;
    System s;
    System d;
    address gov;
    uint256 bucket;
    uint256 legs;
    uint256 pages;
    uint256 groups;
    uint256 peak;
    uint256 positive;
    bytes32 beforeRights;
    bytes32 backingHash;
    function _prepare() internal {
        vm.chainId(4663);
        vm.warp(TIME_ANCHOR);
        vm.loadAllocs("private-genesis.json");
        s = SOURCE_SYSTEM;
        d = TARGET_SYSTEM;
        gov = s.access.governance();
        require(s.coordinator.access()==address(s.access) && d.coordinator.access()==address(d.access)
            && d.coordinator.incomingSource()==address(s.access) && d.coordinator.phase()==4
            && d.access.isSealed() && d.access.canonicalState()==2 && d.nft.mintedCount()==0,"empty importer");
        require(s.nft.mintedCount()==1000 && s.access.canonicalState()==0 && s.royalty.assetCount()==65,"source");
        require(d.royalty.mintEnd()==0 && s.royalty.royaltiesOpen(),"opening");
        bucket=s.vault.bucketAt(0);
        Group memory g=s.vault.group(bucket);
        require(g.main==8 && s.liquidity.secondaryId(g.main)==9,"expected both positions");
        // Finish each admitted currency's opening checkpoint before freezing.
        for(uint256 i;i<65;i++) s.royalty.sync{gas:BOUND}(s.royalty.assets(i));
        Notice memory n=Notice(block.chainid,address(d.access),d.coordinator.deploymentCommitment(),keccak256("lab notice"));
        vm.prank(gov);
        s.access.startPreparation{gas:BOUND}(n);
        vm.prank(gov);
        s.access.setPaused{gas:BOUND}(true);
        Parking memory p=Parking(bucket,g.pool,g.main,s.vault.bucketTotalShares(bucket),g.deposit,
            s.migration.custodyEpoch(bucket),s.migration.parkingNonce(bucket),address(0),ZZZ,1,1,
            block.timestamp+100,keccak256("lab parking"),s.liquidity.executionPortfolioFingerprint(g.main));
        vm.prank(gov);
        s.migration.park{gas:BOUND}(p);
        Group memory parked=s.vault.group(bucket);
        require(parked.status==4 && parked.main==0 && parked.idle0>0 && parked.idle1>0 &&
            s.liquidity.secondaryId(g.main)==0,"park both");
        emit log_named_uint("parked ETH",parked.idle0);
        emit log_named_uint("parked ZZZ",parked.idle1);
    }
    function _freeze() internal {
        vm.prank(gov);
        s.coordinator.freeze{gas:BOUND}();
        for(uint8 i;i<6;i++) s.coordinator.settle{gas:BOUND}(i);
        require(s.coordinator.phase()==1 && s.coordinator.handoffId()!=0 &&
                s.coordinator.handoffId()==d.coordinator.handoffId(),"freeze");
        uint256 total;
        for(uint8 i;i<6;i++) {
            total+=s.coordinator.recordCount(i);
            legs+=s.coordinator.assetCount(i);
        }
        emit log_named_uint("records", total);
        emit log_named_uint("funding legs", legs);
        require(total==72104 && legs==71,"dimensions");
    }

    // Test-only call grouping. Governance actions and funding are never batched.
    // Pin each cursor at the start; never carry caller-supplied rows across pages.
    function pageGroup(bool importing,uint8 slot,uint256 cursor,uint256 stop,bytes32 id) external {
        require(msg.sender==address(this) && id!=0 && s.coordinator.handoffId()==id &&
            d.coordinator.handoffId()==id && slot<6 && cursor<stop && stop-cursor<=64 &&
            stop<=s.coordinator.recordCount(slot),"group bounds");
        I a=s.coordinator;
        I b=d.coordinator;
        require((importing?b.importCursor(slot):a.exportCursor(slot))==cursor,"stale cursor");
        I module=a.moduleAt(slot);
        while(cursor<stop){
            uint256 n=stop-cursor<8?stop-cursor:8;
            if(importing){
                bytes[] memory rows=new bytes[](n);
                for(uint256 j;j<n;j++) rows[j]=module.canonicalExport(cursor+j);
                b.importRows(slot,rows);
            } else a.exportRows(slot,n);
            cursor+=n;
        }
        require((importing?b.importCursor(slot):a.exportCursor(slot))==stop,"end cursor");
    }
    error GroupFailed(bool importing,uint8 slot,uint256 cursor,bytes cause);
    function _pages(bool importing) internal {
        bytes32 id=s.coordinator.handoffId();
        uint256 high;
        for(uint8 slot;slot<6;slot++){
            uint256 count=s.coordinator.recordCount(slot);
            uint256 stride=!importing || slot==4 ? 64 : slot==3 ? 16 : 32;
            for(uint256 i;i<count;i+=stride) {
                uint256 end=i+stride<count?i+stride:count;
                uint256 pre=gasleft();
                try this.pageGroup{gas:BOUND}(importing,slot,i,end,id) {}
                catch(bytes memory reason){revert GroupFailed(importing,slot,i,reason);}
                uint256 used=pre-gasleft();
                if(used>high) high=used;
                groups++;
                pages+=(end-i+7)/8;
            }
            if(importing)require(s.coordinator.exportRoot(slot)==d.coordinator.importRoot(slot),"root");
        }
        if(high>peak)peak=high;
        emit log_named_uint(importing?"import group high":"export group high",high);
    }
    function _holder(System memory x,uint8 slot) private pure returns(address){
        if(slot==1)return address(x.vault);
        if(slot==3)return address(x.rewards);
        if(slot==4)return address(x.royalty);
        require(slot==5,"unexpected leg");
        return address(x.fees);
    }
    function _balance(address token,address who) private view returns(uint256){
        return token==address(0)?who.balance:I(token).balanceOf(who);
    }
    function _fund(bool undo) internal {
        bytes32 h;
        uint256 count;
        for(uint8 slot;slot<6;slot++){
            for(uint256 index;index<s.coordinator.assetCount(slot);index++){
                (address token,uint256 amount)=s.coordinator.moduleAt(slot).canonicalBacking(index);
                (address other,uint256 expected)=d.coordinator.moduleAt(slot).canonicalBacking(index);
                require(token==other && amount==expected,"classified backing");
                address from=_holder(undo?d:s,slot);
                address to=_holder(undo?s:d,slot);
                uint256 old=_balance(token,from);
                uint256 prior=_balance(token,to);
                if(undo)s.coordinator.returnFunds{gas:BOUND}(slot,index);
                else s.coordinator.fund{gas:BOUND}(slot,index);
                require(s.coordinator.funded(slot,index) && s.coordinator.returned(slot,index)==undo,"flag");
                require(old==_balance(token,from)+amount && prior+amount==_balance(token,to),"delta");
                if(!undo && amount>0)positive++;
                h=keccak256(abi.encode(h,slot,index,token,amount));
                count++;
            }
        }
        require(count==legs,"leg count");
        if(undo) require(h==backingHash,"return mismatch");
        else backingHash=h;
    }
    function _reject(I target,bytes memory payload) internal {
        (bool success,bytes memory reason)=address(target).call{gas:BOUND}(payload);
        require(!success && reason.length>=4,"rejection");
    }
    function _copy() internal {
        _pages(false);
        require(s.coordinator.stateRoot()!=0,"root missing");
        _reject(d.coordinator,abi.encodeCall(I.completeImport,()));
        bytes[] memory bad=new bytes[](1);
        bad[0]=hex"01";
        _reject(d.coordinator,abi.encodeCall(I.importRows,(0,bad)));
        require(d.coordinator.importCursor(0)==0,"advanced on failure");
        _pages(true);
        d.coordinator.completeImport{gas:BOUND}();
        require(s.coordinator.stateRoot()==d.coordinator.stateRoot() && d.coordinator.phase()==2,"import");
        emit log_named_bytes32("shared state root",s.coordinator.stateRoot());
        emit log_named_uint("original page calls",pages);
        emit log_named_uint("outer groups",groups);
        require(pages==18034 && groups<pages,"page count");
        vm.prank(gov);
        _reject(s.coordinator,abi.encodeCall(I.commit,()));
        _fund(false);
        _reject(s.coordinator,abi.encodeCall(I.fund,(1,0)));
        emit log_named_uint("positive funding legs",positive);
        emit log_named_bytes32("backing",backingHash);
    }
    function _lp(I ledger,uint256 id,address asset) private view returns(bytes32) {
        (uint256 own,uint256 shared)=ledger.claimableComponents(id,asset);
        return keccak256(abi.encode(own,shared));
    }
    // A fresh stack frame bounds memory while comparing every NFT and currency.
    function chunk(bool destination,uint256 first,bytes32 h) external view returns(bytes32) {
        System memory x=destination?d:s;
        address[65] memory token;
        for(uint256 k;k<65;k++)token[k]=x.royalty.assets(k);
        for(uint256 i=first;i<first+10;i++){
            uint256 id=x.nft.tokenAtOrdinal(i);
            require(x.nft.mintOrdinalOf(id)==i && x.members.eligible(id) &&
                x.vault.nftBucket(id)==bucket && x.vault.sharesOf(id)>0,"membership");
            h=keccak256(abi.encode(h,id,x.nft.ownerOf(id),x.nft.originalMintRecipient(id),x.nft.mintStageOf(id),
                x.royalty.activationOrdinal(id),x.royalty.weightOf(id),x.vault.sharesOf(id),x.vault.contributionUSD(id)));
            h=keccak256(abi.encode(h,_lp(x.rewards,id,address(0)),_lp(x.rewards,id,ZZZ)));
            for(uint256 k;k<65;k++)h=keccak256(abi.encode(h,x.royalty.claimable(id,token[k])));
        }
        return h;
    }
    function _rights(bool destination) internal view returns(bytes32 h){
        System memory x=destination?d:s;
        require(x.nft.mintedCount()==1000 && x.royalty.assetCount()==65,"population");
        h=keccak256(abi.encode(x.nft.artworkOrderHash(),x.vault.group(bucket),x.vault.bucketTotalShares(bucket)));
        for(uint256 k;k<65;k++){
            address a=x.royalty.assets(k);
            uint256 debt=x.royalty.liabilities(a);
            require(_balance(a,address(x.royalty))==debt,"royalty backing");
            h=keccak256(abi.encode(h,a,debt,x.royalty.allocationCursor(a)));
        }
        for(uint256 i=1;i<=1000;i+=10)h=this.chunk(destination,i,h);
    }
    function _pay(I ledger,address owner,uint256 id,address asset) internal {
        uint256 due=ledger.claimable(id,asset);
        uint256 prior=_balance(asset,owner);
        require(due>0,"empty control");
        vm.prank(owner);
        uint256 paid=ledger.claim{gas:BOUND}(id,asset);
        require(paid==due && _balance(asset,owner)==prior+due && ledger.claimable(id,asset)==0,"owner payout");
    }
    function _prove(bool destination) internal {
        System memory x=destination?d:s;
        System memory inert=destination?s:d;
        require(x.access.canonicalState()==0 && inert.access.canonicalState()==(destination?3:4),"authority");
        require(x.royalty.mintEnd()==s.royalty.mintEnd() && x.royalty.royaltiesOpen(),"expired cutoff");
        bytes32 h=_rights(destination);
        emit log_named_bytes32(destination?"successor rights":"restored rights",h);
        require(h==beforeRights,"rights mismatch");
        uint256 id=x.nft.tokenAtOrdinal(2);
        address owner=x.nft.ownerOf(id);
        vm.prank(owner);
        _reject(inert.rewards,abi.encodeCall(I.claim,(id,address(0))));
        vm.prank(owner);
        _reject(inert.royalty,abi.encodeCall(I.claim,(id,address(0))));
        _pay(x.rewards,owner,id,address(0));
        _pay(x.rewards,owner,id,ZZZ);
        _pay(x.royalty,owner,id,address(0));
        _pay(x.royalty,owner,id,x.royalty.assets(64));
    }
    function testMaximum() public {
        _prepare();
        _freeze();
        beforeRights=_rights(false);
        emit log_named_bytes32("frozen rights",beforeRights);
        _copy();
        uint256 funded=vm.snapshotState();
        vm.prank(gov);
        s.coordinator.commit{gas:BOUND}();
        require(s.coordinator.phase()==3 && d.coordinator.phase()==5,"commit");
        _prove(true);
        require(vm.revertToState(funded) && s.coordinator.phase()==1 && d.coordinator.phase()==2,"funded checkpoint");
        vm.prank(gov);
        s.coordinator.abort{gas:BOUND}();
        vm.prank(gov);
        _reject(s.coordinator,abi.encodeCall(I.finishAbort,()));
        _fund(true);
        vm.prank(gov);
        s.coordinator.finishAbort{gas:BOUND}();
        require(s.coordinator.phase()==0 && d.coordinator.phase()==7 && s.access.paused(),"abort state");
        _prove(false);
        emit log_named_uint("effective owner payouts",8);
    }
}
