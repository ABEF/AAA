// SPDX-License-Identifier: MIT
pragma solidity 0.8.26;
interface Vm {
    function prank(address) external;
    function chainId(uint256) external;
    function warp(uint256) external;
    function deal(address,uint256) external;
    function loadAllocs(string calldata) external;
}
struct Request {
    uint256 id; bytes32 pool; address asset; uint256 amount; uint128 floor; uint256 deadline; bool grow;
}
interface Check {
    function governance() external view returns(address);
    function mintEnd() external view returns(uint64);
    function royaltiesOpenAt() external view returns(uint256);
    function setPaused(bool) external;
    function addRoyaltyAsset(address) external;
    function mintedCount() external view returns(uint256);
    function tokenAtOrdinal(uint256) external view returns(uint256);
    function ownerOf(uint256) external view returns(address);
    function royaltyRewards() external view returns(address);
    function sync(address) external returns(uint256);
    function pending(address) external view returns(uint256);
    function orphaned(address) external view returns(uint256);
    function liabilities(address) external view returns(uint256);
    function openingPool(address) external view returns(uint256);
    function accounted(address) external view returns(uint256);
    function eligibleWeight(address) external view returns(uint256);
    function weightOf(uint256) external view returns(uint256);
    function allocateUnallocated(address,uint256,bytes32) external;
    function allocateAllUnallocated(address,bytes32) external returns(uint256);
    function claimable(uint256,address) external view returns(uint256);
    function claim(uint256,address) external returns(uint256);
    function mint(address,uint256) external;
    function failFor(address) external;
    function balanceOf(address) external view returns(uint256);
    function getSlot0(bytes32) external view returns(uint160,int24,uint24,uint24);
    function contributionPool() external view returns(bytes32);
    function disablePool(bytes32,bool,bool) external;
    function set(int256,uint256,uint256) external;
    function entryFingerprint() external view returns(bytes32);
    function executeReviewed(Request memory,uint16,bytes32) external payable;
    function sharesOf(uint256) external view returns(uint256);
    function mintPublic(address,address,address,uint256) external payable;
}
contract EmptyOpening {
    event log_named_uint(string key,uint256 value);
    Vm constant vm=Vm(address(uint160(uint256(keccak256("hevm cheat code")))));
    GRAPH
    address constant ETH=address(0);
    bytes32 constant REVIEW=keccak256("review unallocated receipts only");
    address gov;
    bytes32 pool;
    uint256 refusals;
    uint256[3] ids;

    function mint(address who) private {
        vm.deal(who,2 ether);
        vm.prank(who);
        drop.mintPublic{value:0.5 ether,gas:12000000}(address(nft),address(65261),address(0),10);
    }

    function fail(address caller,bytes memory payload,bytes4 reason) private {
        vm.prank(caller);
        (bool ok,bytes memory explanation)=address(roy).call{gas:12000000}(payload);
        require(!ok && explanation.length==4 && bytes4(explanation)==reason,"unexpected refusal");
        ++refusals;
    }

    function fund(uint256 amount) private {
        vm.prank(gov);
        (bool paid,)=address(roy).call{value:amount}("");
        require(paid,"ETH received");
    }

    function issue(uint256 amount) private {
        vm.prank(gov);
        coin.mint(address(roy),amount);
    }

    function mark(bool fault) private {
        vm.prank(gov);
        coin.failFor(fault?address(roy):address(0));
    }

    function quote(Check feed,uint256 price) private {
        vm.prank(gov);
        feed.set(int256(price),block.timestamp,block.timestamp);
    }

    function activate(uint256 index,uint256 weight) private {
        (uint160 price,,,)=viewV4.getSlot0(pool);
        uint256 z=uint256(2000 ether)*(1<<96)/price*(1<<96)/price;
        quote(ethA,2000 ether);quote(ethB,2000 ether);quote(zzzA,z);quote(zzzB,z);
        uint256 id=index==3?nft.tokenAtOrdinal(3):ids[index];
        address owner=nft.ownerOf(id);
        uint256 prior=owner.balance;
        bytes memory data=abi.encodeCall(Check.executeReviewed,
            (Request(id,pool,ETH,0.055 ether,1,block.timestamp+240,false),300,policy.entryFingerprint()));
        vm.prank(owner);
        (bool ok,bytes memory res)=address(entry).call{value:0.055 ether,gas:32000000}(data);
        if(weight==0){
            require(!ok && res.length==4 && bytes4(res)==bytes4(keccak256("InvalidConfiguration()"))
                && owner.balance==prior && vault.sharesOf(id)==0 && roy.weightOf(id)==0,"stop");
            ++refusals;
        }else{
            if(!ok) assembly ("memory-safe"){revert(add(res,32),mload(res))}
            require(owner.balance+0.055 ether==prior && vault.sharesOf(id)>0 && roy.weightOf(id)==weight,"LP");
        }
    }

    function cash(address user,address asset) private view returns(uint256) {
        return asset==ETH?user.balance:coin.balanceOf(user);
    }
    function books(address asset,uint256 first,uint256 second,uint256 third,uint256 held) private view {
        uint256 total=first+second+third;
        require(roy.claimable(ids[0],asset)==first && roy.claimable(ids[1],asset)==second
            && roy.claimable(ids[2],asset)==third && roy.claimable(nft.tokenAtOrdinal(3),asset)==0,"rights");
        require(roy.liabilities(asset)==total && roy.accounted(asset)==total+held &&
            roy.openingPool(asset)==0 && roy.orphaned(asset)==held &&
            cash(address(roy),asset)==total+held && roy.pending(asset)==0,"books");
    }
    function pay(address asset,uint256 index,uint256 expected) private {
        uint256 id=ids[index];
        address owner=nft.ownerOf(id);
        uint256 before_=cash(owner,asset);
        vm.prank(owner);
        uint256 paid=roy.claim{gas:12000000}(id,asset);
        require(paid==expected && cash(owner,asset)==before_+paid && roy.claimable(id,asset)==0,"payout");
    }
    function allocate(address asset,uint256 expected) private {
        vm.prank(gov);
        require(roy.allocateAllUnallocated(asset,REVIEW)==expected,"allocate");
    }

    function testMaximum() public {
        vm.chainId(4663);
        vm.warp(1796257689);
        vm.loadAllocs("private-genesis.json");
        require(address(vault).codehash==0x3f305cff4f29170f691f81b263b44e4e62e2f95b8718a82c91d23ce3c791fb3d,"Vault");
        gov=access.governance();
        pool=pools.contributionPool();
        vm.deal(gov,1 ether);
        require(nft.mintedCount()==0 && nft.royaltyRewards()==address(roy) && pool!=0,"seed");
        uint256 cutoff=roy.royaltiesOpenAt();
        require(cutoff==roy.mintEnd()+3600 && cutoff==1796866079,"sale");
        vm.warp(cutoff-3601);
        mint(address(0x7101));mint(address(0x7102));
        require(nft.mintedCount()==20,"partial sale");
        ids=[nft.tokenAtOrdinal(1),nft.tokenAtOrdinal(2),nft.tokenAtOrdinal(18)];

        // Unsupported balance, then supported receipts before the opening.
        issue(7);
        vm.prank(gov);nft.addRoyaltyAsset(address(coin));
        fund(21);issue(9);
        vm.warp(cutoff-1);
        roy.sync(ETH);roy.sync(address(coin));
        require(roy.openingPool(ETH)==21 && roy.openingPool(address(coin))==9 &&
            roy.orphaned(address(coin))==7,"distinct pools");
        bytes memory all=abi.encodeCall(Check.allocateAllUnallocated,(ETH,REVIEW));
        fail(gov,all,bytes4(keccak256("InvalidState()")));
        mark(true);
        vm.warp(cutoff);
        roy.sync(ETH);
        books(ETH,0,0,0,21);
        fail(gov,all,bytes4(keccak256("InvalidConfiguration()")));
        activate(0,2);
        books(ETH,0,0,0,21);
        require(roy.eligibleWeight(address(coin))==0,"deferred");
        vm.warp(cutoff+1);
        fund(6);issue(2);
        activate(1,1);
        books(ETH,6,0,0,21);
        require(roy.eligibleWeight(address(coin))==0 && roy.openingPool(address(coin))==9,"still deferred");
        mark(false);roy.sync(address(coin));
        require(roy.eligibleWeight(address(coin))==3,"recover");
        books(address(coin),0,0,0,18);
        fail(nft.ownerOf(ids[0]),all,bytes4(keccak256("Unauthorized()")));
        vm.prank(gov);access.setPaused(true);
        fail(gov,all,bytes4(keccak256("Unauthorized()")));
        vm.prank(gov);access.setPaused(false);
        fail(gov,abi.encodeCall(Check.allocateUnallocated,(ETH,22,REVIEW)),bytes4(keccak256("InvalidConfiguration()")));
        vm.prank(gov);roy.allocateUnallocated(ETH,9,REVIEW);
        books(ETH,12,3,0,12);

        // A new activation changes only the next allocation. Stop further entries first.
        issue(6);
        vm.warp(cutoff+2);
        activate(2,3);
        books(address(coin),4,2,0,18);
        books(ETH,12,3,0,12);
        vm.prank(gov);pools.disablePool(pool,true,false);
        require(pools.contributionPool()==0,"closed entry");
        activate(3,0);
        allocate(ETH,12);allocate(address(coin),18);
        books(ETH,16,5,6,0);books(address(coin),10,5,9,0);
        allocate(ETH,0);allocate(address(coin),0);
        for(uint256 i;i<3;i++){
            pay(ETH,i,i==0?16:i==1?5:6);
            pay(address(coin),i,i==0?10:i==1?5:9);
        }
        books(ETH,0,0,0,0);books(address(coin),0,0,0,0);
        require(refusals==6,"denials");
        emit log_named_uint("first partial",9);
        emit log_named_uint("ETH paid",27);
        emit log_named_uint("token paid",24);
        emit log_named_uint("refusals",refusals);
    }
}
