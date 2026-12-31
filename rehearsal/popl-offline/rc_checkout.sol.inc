// SPDX-License-Identifier: MIT
pragma solidity 0.8.26;

// Scratch EVM only. Existing sale contracts are read from a pinned pre-mint allocation.
interface Vm {
    function chainId(uint256) external;
    function loadAllocs(string calldata) external;
    function warp(uint256) external;
    function prank(address) external;
    function deal(address,uint256) external;
    function etch(address,bytes calldata) external;
    function expectCall(address,bytes calldata,uint64) external;
    function expectCall(address,uint256,bytes calldata) external;
}
struct Sale {
    uint16 teamAllocation;
    uint16 allowlistAllocation;
    uint16 publicWalletLimit;
    uint16 feeBps;
    uint8 maxBatch;
    uint48 teamStart;
    uint48 teamEnd;
    uint48 allowlistStart;
    uint48 allowlistEnd;
    uint48 publicStart;
    uint48 publicEnd;
    bool releaseUnusedTeamToPublic;
    bytes32 merkleRoot;
    address feeRecipient;
    bytes32 allowedPayersHash;
}
interface Check {
    function governance() external view returns(address);
    function mintConfig() external view returns(Sale memory);
    function configure(Sale calldata,uint128,bytes32) external;
    function updateAllowedFeeRecipient(address,address,bool) external;
    function setMintPaused(bool) external;
    function getCreatorPayoutAddress(address) external view returns(address);
    function getAllowedFeeRecipients(address) external view returns(address[] memory);
    function mintPublic(address,address,address,uint256) external payable;
    function sequence() external view returns(uint256);
    function mintedCount() external view returns(uint256);
    function totalMinted() external view returns(uint256);
    function lifetimeMinted(address) external view returns(uint256);
    function phaseMinted(uint8) external view returns(uint256);
    function activeRecipient() external view returns(address);
    function minting() external view returns(bool);
    function originalMintRecipient(uint256) external view returns(address);
    function ownerOf(uint256) external view returns(address);
    function mintStageOf(uint256) external view returns(uint8);
    function tokenAtOrdinal(uint256) external view returns(uint256);
    function mintOrdinalOf(uint256) external view returns(uint256);
    function traitsReady(uint256) external view returns(bool);
    function sharesOf(uint256) external view returns(uint256);
    function weightOf(uint256) external view returns(uint256);
    function royaltiesOpenAt() external view returns(uint256);
}
contract Buyer {
    uint256 public seen;
    bool public reject;
    function reachedLast() external pure {}
    function refuseLast(bool value) external {reject=value;}
    function onERC721Received(address,address,uint256,bytes calldata) external returns(bytes4) {
        ++seen;
        if(reject && seen==4) {this.reachedLast();return bytes4(0);}
        return this.onERC721Received.selector;
    }
}
contract RejectFee {
    receive() external payable {revert("fee receiver stopped");}
}
contract PublicRecovery {
    event log_named_uint(string key,uint256 value);
    Vm constant vm=Vm(address(uint160(uint256(keccak256("hevm cheat code")))));
    GRAPH
    address constant buyer=address(919001);
    address constant nextFee=address(919002);
    uint128 constant price=0.05 ether;
    uint256 constant unitFee=price/10;
    address creator;
    address oldFee;
    uint256 sold;
    uint256 refused;
    uint256 first;
    uint256 startCreator;
    uint256 startFee;
    uint256 startDrop;

    function reconcile() private view {
        require(buyer.balance==1 ether-price*sold && creator.balance==startCreator+(price-unitFee)*sold,"buyer or creator");
        require(oldFee.balance==startFee+unitFee && nextFee.balance==unitFee*(sold-1),"fee split");
        require(address(drop).balance==startDrop && address(nft).balance==0 && address(vault).balance==0,"residue");
        require(nft.mintedCount()==sold && sold==vault.sequence() && book.totalMinted()==sold
            && book.phaseMinted(3)==sold && book.lifetimeMinted(buyer)==sold && Buyer(buyer).seen()==sold,"inventory");
        require(!book.minting() && book.activeRecipient()==address(0) && nft.tokenAtOrdinal(sold+1)==0
            && book.originalMintRecipient(sold+1)==address(0) && nft.tokenAtOrdinal(1)==first,"reservation");
        for(uint256 i=1;i<=sold;++i) {
            uint256 id=nft.tokenAtOrdinal(i);
            require(id!=0 && nft.mintOrdinalOf(id)==i && nft.traitsReady(id) && nft.mintStageOf(id)==3,"artwork");
            require(book.originalMintRecipient(i)==buyer && nft.originalMintRecipient(id)==buyer && nft.ownerOf(id)==buyer
                && vault.sharesOf(id)==0 && royalties.weightOf(id)==0,"dormant rights");
        }
    }

    function attempt(address fee,uint256 count,uint256 amount,bool accept) private {
        bytes memory data=abi.encodeCall(Check.mintPublic,(address(nft),fee,address(0),count));
        vm.prank(buyer);
        (bool ok,bytes memory reply)=address(drop).call{gas:12000000,value:amount}(data);
        require(ok==accept && (ok ? reply.length==0:reply.length>=4),"checkout result");
        if(ok) {
            if(sold==0) first=nft.tokenAtOrdinal(1);
            sold+=count;
        } else ++refused;
        reconcile();
    }

    function testMaximum() public {
        vm.chainId(4663);
        vm.loadAllocs("private-genesis.json");
        require(address(vault).codehash==0x3f305cff4f29170f691f81b263b44e4e62e2f95b8718a82c91d23ce3c791fb3d,"Vault");
        Sale memory config=book.mintConfig();
        address gov=access.governance();
        oldFee=config.feeRecipient;
        creator=drop.getCreatorPayoutAddress(address(nft));
        uint256 end=config.publicEnd;
        require(end==1796862479 && royalties.royaltiesOpenAt()==end+3600 && config.feeBps==1000
            && oldFee.code.length==0 && creator!=oldFee && nft.mintedCount()==0,"fixture");
        require(buyer.code.length==0 && nextFee.code.length==0 && nextFee.balance==0,"scratch");
        startCreator=creator.balance;
        startFee=oldFee.balance;
        startDrop=address(drop).balance;
        vm.warp(end-200);
        vm.deal(buyer,1 ether);
        vm.etch(buyer,type(Buyer).runtimeCode);
        attempt(oldFee,1,price,true);
        // Reject the last NFT after two successful receiver calls in the same batch.
        Buyer(buyer).refuseLast(true);
        vm.expectCall(buyer,abi.encodeCall(Buyer.reachedLast,()),uint64(1));
        attempt(oldFee,3,price*3,false);
        Buyer(buyer).refuseLast(false);
        vm.etch(oldFee,type(RejectFee).runtimeCode);
        vm.expectCall(oldFee,unitFee*3,hex"");
        attempt(oldFee,3,price*3,false);
        // Governance must align the helper and the singleton under a mint pause.
        vm.prank(gov);
        nft.setMintPaused(true);
        config.feeRecipient=nextFee;
        vm.prank(gov);
        book.configure(config,price,keccak256("synthetic fee recipient change"));
        vm.prank(gov);
        nft.updateAllowedFeeRecipient(address(drop),oldFee,false);
        vm.prank(gov);
        nft.updateAllowedFeeRecipient(address(drop),nextFee,true);
        address[] memory list=drop.getAllowedFeeRecipients(address(nft));
        require(list.length==1 && list[0]==nextFee && book.mintConfig().feeRecipient==nextFee,"binding");
        attempt(nextFee,3,price*3,false);
        vm.prank(gov);
        nft.setMintPaused(false);
        attempt(oldFee,3,price*3,false);
        attempt(nextFee,3,price*3-1,false);
        attempt(nextFee,3,price*3+1,false);
        attempt(nextFee,3,price*3,true);
        vm.warp(end);
        attempt(nextFee,1,price,true);
        vm.warp(end+1);
        attempt(nextFee,1,price,false);
        require(sold==5 && refused==7 && royalties.royaltiesOpenAt()==end+3600,"cutoff");
        emit log_named_uint("original fee wei",oldFee.balance-startFee);
        emit log_named_uint("new fee wei",nextFee.balance);
        emit log_named_uint("creator wei",creator.balance-startCreator);
        emit log_named_uint("issued",sold);
        emit log_named_uint("refused",refused);
    }
}
