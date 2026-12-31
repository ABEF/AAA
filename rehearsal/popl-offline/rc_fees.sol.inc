// SPDX-License-Identifier: MIT
pragma solidity 0.8.26;

// Run on the private RC1 snapshot only. The two test swaps are external flow.
INTERFACES
interface Checks {
    function approve(address,uint256) external returns(bool);
    function transferFrom(address,address,uint256) external;
    function setPaused(bool) external;
    function collectFees(uint256,uint256) external;
    function claim(uint256,address) external returns(uint256);
    function claimableComponents(uint256,address) external view returns(uint256,uint256);
    function directLiabilities(address) external view returns(uint256);
    function allocationTree(uint256) external view returns(uint256,uint256,uint256);
    function ticks(uint256) external view returns(int24,int24);
    function getPositionInfo(bytes32,address,int24,int24,bytes32) external view returns(uint128,uint256,uint256);
    function getFeeGrowthInside(bytes32,int24,int24) external view returns(uint256,uint256);
}
struct Book {uint256 lp; uint256 collective; uint256 direct; uint256 debt; uint256 compound; uint256 burn; uint256 dust;}
contract FeeReview {
    Vm constant vm=Vm(address(uint160(uint256(keccak256("hevm cheat code")))));
    event log_named_uint(string name,uint256 value);
    ADDRESS_CONSTANTS
    Checks constant cash=Checks(address(rewards));
    Checks constant viewV4=Checks(address(stateView));
    uint256 bucket;
    uint256 main;
    uint256 residual;
    bytes32 pool;
    uint256 item;
    address next=address(0xa51099);
    uint256 refusal;
    BOOKS
    function balance(address token) private view returns(Book memory b) {
        Position memory p=vault.group(bucket);
        books(token,token==address(0)?p.idleETH:p.idleZZZ);
        (uint256 w,uint256 eth,uint256 z)=cash.allocationTree(bucket);
        require(w==vault.bucketTotalShares(bucket),"personal denominator");
        b.lp=token==address(0)?eth:z;
        (w,eth,z)=cash.allocationTree(0);
        require(w==999,"collective denominator");
        b.collective=token==address(0)?eth:z;
        b.direct=cash.directLiabilities(token);
        b.debt=rewards.liabilities(token);
        require(b.debt==b.lp+b.collective+b.direct,"liabilities");
        b.compound=fees.compoundBalance(bucket,token);
        b.burn=fees.buybackBalance(token);
        b.dust=fees.dust(bucket,token);
    }
    function principal() private view returns(bytes32) {
        require(positions.ownerOf(main)==address(vault) && positions.ownerOf(residual)==address(vault),"custody");
        return keccak256(abi.encode(vault.group(bucket),liquidity.secondaryId(main),
            positions.getPositionLiquidity(main),positions.getPositionLiquidity(residual),
            vault.sharesOf(item),vault.bucketTotalShares(bucket),royalty.weightOf(item)));
    }
    function growth(uint256 leg) private view returns(uint256 eth,uint256 z) {
        (int24 lo,int24 hi)=Checks(address(liquidity)).ticks(leg);
        (uint128 active,uint256 last0,uint256 last1)=viewV4.getPositionInfo(pool,address(positions),lo,hi,bytes32(leg));
        require(active>0 && active==positions.getPositionLiquidity(leg),"liquidity");
        (uint256 a,uint256 b)=viewV4.getFeeGrowthInside(pool,lo,hi);
        // No accumulator wrap on the pinned fixture. Multiply before flooring each leg independently.
        eth=(a-last0)*active/(1<<128);
        z=(b-last1)*active/(1<<128);
    }
    function check(Book memory prior,address token,uint256 gross) private view {
        uint256 total=prior.dust+gross;
        uint256 pack=total/20;
        Book memory after_=balance(token);
        require(after_.lp==prior.lp+pack*16 && after_.collective==prior.collective+pack*2 &&
            after_.debt==prior.debt+pack*18 && after_.direct==prior.direct &&
            after_.compound==prior.compound+pack && after_.burn==prior.burn+pack &&
            after_.dust==total%20,"80/10/5/5");
    }
    function digest() private view returns(bytes32) {
        (uint256 a,uint256 b)=growth(main);
        (uint256 c,uint256 e)=growth(residual);
        return keccak256(abi.encode(a,b,c,e,principal(),balance(address(0)),balance(address(zzz))));
    }
    function reject(address from,address to,bytes memory op) private {
        bytes32 mark=digest();
        vm.prank(from);
        (bool success,bytes memory data)=to.call(op);
        require(!success && data.length>=4 && digest()==mark,"rollback");
        ++refusal;
    }
    function collect(string memory stage) private {
        Book memory eth=balance(address(0));
        Book memory coin=balance(address(zzz));
        (uint256 a,uint256 b)=growth(main);
        (uint256 c,uint256 e)=growth(residual);
        Checks(address(vault)).collectFees{gas:24000000}(bucket,block.timestamp+100);
        check(eth,address(0),a+c);
        check(coin,address(zzz),b+e);
        emit log_named_uint(string.concat(stage," main ETH"),a);
        emit log_named_uint(string.concat(stage," residual ETH"),c);
        emit log_named_uint(string.concat(stage," main ZZZ"),b);
        emit log_named_uint(string.concat(stage," residual ZZZ"),e);
        emit log_named_uint(string.concat(stage," dust ETH"),balance(address(0)).dust);
        emit log_named_uint(string.concat(stage," dust ZZZ"),balance(address(zzz)).dust);
    }
    function owed(uint256 id,address asset) private view returns(uint256){
        (uint256 a,uint256 b)=cash.claimableComponents(id,asset);
        return a+b;
    }
    function payout(address asset,string memory label) private {
        uint256 payment=owed(item,asset);
        require(payment>0,"funded");
        uint256 prior=funds(next,asset);
        Book memory before_=balance(asset);
        vm.prank(next);
        uint256 amount=cash.claim{gas:12000000}(item,asset);
        Book memory paid=balance(asset);
        require(amount==payment && owed(item,asset)==0 && funds(next,asset)==prior+amount &&
            before_.debt==paid.debt+amount && before_.compound==paid.compound &&
            before_.burn==paid.burn && before_.dust==paid.dust,"payment");
        emit log_named_uint(label,amount);
    }
    function reconcile() private view {
        uint256 eth;
        uint256 z;
        for(uint256 i=1;i<=1000;++i){
            uint256 id=nft.tokenAtOrdinal(i);
            eth+=owed(id,address(0));
            z+=owed(id,address(zzz));
        }
        require(eth==balance(address(0)).debt && z==balance(address(zzz)).debt,"per NFT rights");
        uint256 dormant=nft.tokenAtOrdinal(1000);
        require(vault.sharesOf(dormant)==0 && owed(dormant,address(0))+owed(dormant,address(zzz))==0,"dormant");
    }
    function testMaximum() public {
        vm.chainId(4663);
        vm.loadAllocs("private-genesis.json");
        vm.warp(1796866085);
        require(address(vault).codehash==0x3f305cff4f29170f691f81b263b44e4e62e2f95b8718a82c91d23ce3c791fb3d,"Vault");
        bucket=vault.bucketAt(0);
        pool=vault.group(bucket).pool;
        main=vault.group(bucket).main;
        residual=liquidity.secondaryId(main);
        item=nft.tokenAtOrdinal(1);
        bytes32 orig=principal();
        address owner=nft.ownerOf(item);
        address gov=access.governance();
        require(owner!=next && next.code.length==0 && vault.sharesOf(item)>0,"test buyer");
        (uint160 price,,,)=stateView.getSlot0(pool);
        uint160 high=price*1022/1000;
        // The large actor allowance belongs solely to the fixture's external test trader.
        vm.prank(TRADER);
        require(Checks(address(zzz)).approve(address(actor),10000000 ether),"swap allowance");
        vm.prank(TRADER);
        actor.moveTo(high,10000000 ether);
        (uint160 live,int24 tick,,)=stateView.getSlot0(pool);
        (int24 low,int24 upper)=Checks(address(liquidity)).ticks(residual);
        require(live==high && tick>=low && tick<upper,"entered residual");
        collect("first");
        reconcile();
        uint256 prior=owed(item,address(zzz));
        require(prior>0,"personal funds");
        vm.prank(TRADER);
        actor.moveTo{value:8000 ether}(price,8000 ether);
        (live,tick,,)=stateView.getSlot0(pool);
        require(live==price && tick<low,"left residual");
        vm.prank(gov);
        Checks(address(access)).setPaused(true);
        reject(next,address(vault),abi.encodeCall(Checks.collectFees,(bucket,block.timestamp+100)));
        vm.prank(owner);
        Checks(address(nft)).transferFrom(owner,next,item);
        require(nft.ownerOf(item)==next && owed(item,address(zzz))==prior,"transferred");
        reject(owner,address(rewards),abi.encodeCall(Checks.claim,(item,address(zzz))));
        payout(address(zzz),"paid ZZZ paused");
        vm.prank(gov);
        Checks(address(access)).setPaused(false);
        reject(next,address(vault),abi.encodeCall(Checks.collectFees,(bucket,block.timestamp-1)));
        collect("resumed");
        require(owed(item,address(zzz))==0,"no double pay");
        bytes32 mark=digest();
        collect("repeat");
        require(mark==digest(),"duplicate harvest");
        payout(address(0),"paid ETH resumed");
        reconcile();
        require(principal()==orig && refusal==3,"principal");
        emit log_named_uint("refusals",refusal);
    }
}
