// SPDX-License-Identifier: MIT
pragma solidity 0.8.26;

// Interfaces and reserve checks from the paired RC1 wallet-move fixture.
INTERFACES
struct Terms {uint128 activate; uint128 grow; uint16 idle; uint64 rev;}
struct Request {uint256 id; bytes32 pool; address token; uint256 amount; uint128 floor; uint256 deadline; bool grow;}
interface Extra {
    function approve(address,uint256) external returns(bool);
    function transfer(address,uint256) external returns(bool);
    function allowance(address,address) external view returns(uint256);
    function priceBounds(address) external view returns(uint256,uint256,bytes32);
    function tokenDecimals(address) external view returns(uint8);
    function setPaused(bool) external;
    function setMintPaused(bool) external;
    function paused() external view returns(bool);
    function mintPaused() external view returns(bool);
    function entryPolicy() external view returns(Terms memory);
    function entryFingerprint() external view returns(bytes32);
    function setEntryPolicy(uint128,uint128,uint16,bytes32) external;
    function executeReviewed(Request calldata,uint16,bytes32) external payable;
    function claimableComponents(uint256,address) external view returns(uint256,uint256);
}
contract EntryReview {
    Vm constant vm=Vm(address(uint160(uint256(keccak256("hevm cheat code")))));
    event log_named_uint(string name,uint256 value);
    event log_named_bytes32(string name,bytes32 value);
    ADDRESS_CONSTANTS
    Extra constant coin=Extra(address(zzz));
    Extra constant nftAdmin=Extra(address(nft));
    Extra constant control=Extra(address(access));
    uint256 bucket;
    uint256 id;
    uint256 main;
    uint256 residual;
    address gov;
    address owner;
    uint256 oldWeight;
    uint256 refusals;
    BOOKS
    function holderSet(uint256 active) private view returns(bytes32 result) {
        uint256 count;
        uint256 shares;
        uint256 contribution;
        for(uint256 i=1;i<=1000;++i){
            uint256 item=nft.tokenAtOrdinal(i);
            uint256 amount=vault.sharesOf(item);
            uint256 paid=vault.contributionUSD(item);
            uint256 domain=vault.nftBucket(item);
            uint256 weight=royalty.weightOf(item);
            uint256 activated=royalty.activationOrdinal(item);
            if(amount>0)++count;
            require(amount==0 ? paid==0 && domain==0 && weight==0 && activated==0 :
                domain==bucket && paid>0 && weight>=1 && weight<=3 && activated>0,"domain");
            shares+=amount;
            contribution+=paid;
            if(item!=id)result=keccak256(abi.encode(result,item,nft.ownerOf(item),amount,paid,domain,weight,activated));
        }
        require(count==active && shares==vault.bucketTotalShares(bucket) &&
            contribution==vault.group(bucket).deposit,"totals");
    }
    function lp(uint256 leg) private view returns(uint128) {
        require(positions.ownerOf(leg)==address(vault),"custody");
        return positions.getPositionLiquidity(leg);
    }
    function rawAmount(uint256 usd) private view returns(uint256) {
        (uint256 price,,)=oracle.priceBounds(address(zzz));
        return (usd*10**oracle.tokenDecimals(address(zzz))+price-1)/price;
    }
    function owed(uint256 item,address asset) private view returns(uint256,uint256) {
        return Extra(address(rewards)).claimableComponents(item,asset);
    }
    function checkState() private view returns(bytes32 result) {
        Position memory p=vault.group(bucket);
        require(p.main==main && liquidity.secondaryId(main)==residual && nft.ownerOf(id)==owner,"position");
        bytes32 assets=keccak256(abi.encode(books(address(0),p.idleETH),books(address(zzz),p.idleZZZ),
            lp(main),lp(residual),zzz.balanceOf(address(entry)),zzz.balanceOf(owner),
            coin.allowance(owner,address(entry)),coin.allowance(address(entry),address(vault))));
        result=keccak256(abi.encode(assets,p,vault.bucketTotalShares(bucket),vault.sharesOf(id),
            vault.contributionUSD(id),vault.nftBucket(id),royalty.weightOf(id),royalty.activationOrdinal(id)));
    }
    function attempt(Request memory q,bytes32 pin,bytes4 expected) private returns(uint256) {
        bytes32 mark=checkState();
        bytes memory input=abi.encodeCall(Extra.executeReviewed,(q,300,pin));
        vm.prank(owner);
        uint256 start=gasleft();
        (bool ok,bytes memory res)=address(entry).call{gas:32000000}(input);
        uint256 delta=start-gasleft();
        if(expected==bytes4(0)) {
            require(ok && res.length==0 && checkState()!=mark,"expected success");
        } else {
            require(!ok && res.length==4 && bytes4(res)==expected && checkState()==mark,"refusal or rollback");
            ++refusals;
        }
        return delta;
    }
    function update(uint128 activation,uint128 growth) private returns(bytes32) {
        Terms memory previous=policy.entryPolicy();
        vm.prank(gov);
        policy.setEntryPolicy(activation,growth,previous.idle,keccak256(abi.encode("lab",activation,growth,previous.rev)));
        Terms memory next=policy.entryPolicy();
        require(next.activate==activation && next.grow==growth && next.idle==previous.idle &&
                next.rev==previous.rev+1,"policy revision");
        return policy.entryFingerprint();
    }
    function interruption(Request memory q) private returns(bytes32 fresh) {
        bytes32 old=policy.entryFingerprint();
        Terms memory terms=policy.entryPolicy();
        require(terms.activate==100 ether && terms.grow==5 ether && terms.idle==500,"defaults");
        vm.prank(gov);
        control.setPaused(true);
        attempt(q,old,bytes4(keccak256("Paused()")));
        vm.prank(gov);
        control.setPaused(false);
        require(!control.paused() && nftAdmin.mintPaused() && old==policy.entryFingerprint(),"pause-only pin");
        // Test the same request after unpause inside a discarded snapshot.
        uint256 snap=vm.snapshotState();
        attempt(q,old,0);
        require(vm.revertToState(snap),"discard pause branch");
        bytes32 higher=update(105 ether,7 ether);
        require(old!=higher,"new review");
        attempt(q,old,bytes4(keccak256("InvalidState()")));
        attempt(q,higher,bytes4(keccak256("InvalidAmount()")));
        fresh=update(terms.activate,terms.grow);
        require(old!=fresh && fresh!=higher,"restored pin");
        attempt(q,old,bytes4(keccak256("InvalidState()")));
        attempt(q,higher,bytes4(keccak256("InvalidState()")));
    }
    function exercise(bool growth) private {
        uint256 minimum=growth ? 5 ether : 100 ether;
        Request memory q=Request(id,pools.contributionPool(),address(zzz),rawAmount(minimum),1,block.timestamp+240,growth);
        require(coin.allowance(owner,address(entry))==0,"prior allowance");
        uint256 balance=zzz.balanceOf(owner);
        require(balance>=q.amount,"owner funds");
        uint256 shares=vault.sharesOf(id);
        uint256 supply=vault.bucketTotalShares(bucket);
        uint256 paid=vault.contributionUSD(id);
        Position memory pos=vault.group(bucket);
        uint128 initial=lp(main);
        uint128 other=lp(residual);
        uint256 incumbent=nft.tokenAtOrdinal(2);
        (uint256 eth1,uint256 eth2)=owed(incumbent,address(0));
        (uint256 z1,uint256 z2)=owed(incumbent,address(zzz));
        vm.prank(owner);
        require(coin.approve(address(entry),q.amount),"approval");
        bytes32 approved=checkState();
        // Initial sizing is local only. Use the actual added L for this fixture.
        uint256 snap=vm.snapshotState();
        attempt(q,policy.entryFingerprint(),0);
        q.floor=lp(main)-initial;
        require(q.floor>1 && vm.revertToState(snap) && checkState()==approved,"sizing");
        bytes32 fresh=interruption(q);
        require(approved==checkState() && coin.allowance(owner,address(entry))==q.amount,"preserve exact approval");
        // One unit above the reviewed marginal liquidity must revert through the pull.
        ++q.floor;
        attempt(q,fresh,bytes4(keccak256("Slippage()")));
        --q.floor;
        require(approved==checkState(),"late floor rollback");
        // A new review with the same amount needs no second approval.
        uint256 gasUsed=attempt(q,fresh,0);
        require(zzz.balanceOf(owner)+q.amount==balance && coin.allowance(owner,address(entry))==0 &&
            zzz.balanceOf(address(entry))==0 && coin.allowance(address(entry),address(vault))==0,"settlement");
        require(lp(main)==initial+q.floor && lp(residual)==other && vault.group(bucket).updated==pos.updated &&
            vault.group(bucket).center==pos.center && vault.group(bucket).pool==pos.pool,"LP geometry");
        require(vault.sharesOf(id)>shares && vault.sharesOf(id)-shares==vault.bucketTotalShares(bucket)-supply &&
            vault.contributionUSD(id)>=paid+minimum && vault.contributionUSD(id)-paid==
                vault.group(bucket).deposit-pos.deposit,"share and principal");
        (uint256 ethA,uint256 ethB)=owed(incumbent,address(0));
        (uint256 zA,uint256 zB)=owed(incumbent,address(zzz));
        require(ethA>=eth1 && ethB>=eth2 && zA>=z1 && zB>=z2,"incumbent entitlement");
        require(royalty.activationOrdinal(id)==1000,"single activation");
        if(!growth){
            oldWeight=royalty.weightOf(id);
            (ethA,ethB)=owed(id,address(0));
            (zA,zB)=owed(id,address(zzz));
            require(ethA==0 && ethB==0 && zA==0 && zB==0,"no earlier LP fees");
        } else require(royalty.weightOf(id)==oldWeight,"unchanged weight");
        emit log_named_uint(growth ? "growth frame" : "activation frame",gasUsed);
        emit log_named_uint(growth ? "growth added L" : "activation added L",q.floor);
        emit log_named_uint(growth ? "growth credited USD18" : "activation credited USD18",vault.contributionUSD(id)-paid);
        emit log_named_uint(growth ? "growth raw amount" : "activation raw amount",q.amount);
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
        uint256 fund=rawAmount(120 ether);
        if(zzz.balanceOf(owner)<fund){
            vm.prank(gov);
            require(coin.transfer(owner,fund),"fund test holder");
        }
        uint256 prior=coin.allowance(owner,address(entry));
        require(prior>0,"prior fixture");
        emit log_named_uint("inherited allowance",prior);
        vm.prank(owner);
        require(coin.approve(address(entry),0),"clear previous fixture allowance");
        vm.prank(gov);
        nftAdmin.setMintPaused(true);
        bytes32 start=holderSet(999);
        exercise(false);
        require(holderSet(1000)==start,"incumbents after activation");
        exercise(true);
        require(holderSet(1000)==start && refusals==12 && nftAdmin.mintPaused(),"incumbents after growth");
        emit log_named_bytes32("incumbent rights",start);
        emit log_named_uint("rolled back calls",refusals);
        emit log_named_uint("weight",oldWeight);
    }
}
