// SPDX-License-Identifier: MIT
pragma solidity 0.8.26;

// Test-only constructor-return probes. No instance is deployed, no state is
// written and every target invocation is STATICCALL. The private runner supplies
// the source-bound isolated graph and authenticates a fixed block before/after.
interface ProbeNFT {
    function tokenAtOrdinal(uint256 ordinal) external view returns (uint256);
    function ownerOf(uint256 id) external view returns (address);
}
interface ProbeRoyalty {
    function claimable(uint256 id,address asset) external view returns (uint256);
    function weightOf(uint256 id) external view returns (uint256);
    function ticketStart(uint256 id) external view returns (uint256);
}
interface ProbeVault {
    function sharesOf(uint256 id) external view returns (uint256);
    function nftBucket(uint256 id) external view returns (uint256);
}
interface ProbeMembership {
    function eligible(uint256 id) external view returns (bool);
}
interface ProbeRewards {
    function claimable(uint256 id,address asset) external view returns (uint256);
}

contract Q03RoyaltyRightsProbe {
    constructor(address nft,address ledger,uint16 first,uint8 count,address[] memory assets) {
        require(block.chainid==4663 && first!=0 && count!=0 && count<=4 &&
            uint256(first)+count<=1001 && assets.length!=0 && assets.length<=65);
        uint256[] memory ids=new uint256[](count);
        uint256[] memory amounts=new uint256[](uint256(count)*assets.length);
        for(uint256 i;i<count;++i) {
            uint256 id=ProbeNFT(nft).tokenAtOrdinal(uint256(first)+i);
            ids[i]=id;
            for(uint256 j;j<assets.length;++j)
                amounts[i*assets.length+j]=ProbeRoyalty(ledger).claimable(id,assets[j]);
        }
        bytes memory answer=abi.encode(ids,amounts);
        assembly("memory-safe") { return(add(answer,32),mload(answer)) }
    }
}

contract Q03LPRightsProbe {
    constructor(address nft,address vault,address membership,address rewards,
        address royalty,address zzz,uint16 first,uint8 count) {
        require(block.chainid==4663 && first!=0 && count!=0 && count<=16 &&
            uint256(first)+count<=1001 && zzz!=address(0));
        uint256[] memory rows=new uint256[](uint256(count)*10);
        for(uint256 i;i<count;++i) {
            uint256 ordinal=uint256(first)+i;
            uint256 id=ProbeNFT(nft).tokenAtOrdinal(ordinal);
            uint256 at=i*10;
            rows[at]=ordinal;
            rows[at+1]=id;
            rows[at+2]=uint256(uint160(ProbeNFT(nft).ownerOf(id)));
            rows[at+3]=ProbeVault(vault).nftBucket(id);
            rows[at+4]=ProbeVault(vault).sharesOf(id);
            rows[at+5]=ProbeMembership(membership).eligible(id)?1:0;
            rows[at+6]=ProbeRoyalty(royalty).weightOf(id);
            rows[at+7]=ProbeRoyalty(royalty).ticketStart(id);
            rows[at+8]=ProbeRewards(rewards).claimable(id,address(0));
            rows[at+9]=ProbeRewards(rewards).claimable(id,zzz);
        }
        bytes memory answer=abi.encode(rows);
        assembly("memory-safe") { return(add(answer,32),mload(answer)) }
    }
}
