// SPDX-License-Identifier: MIT
pragma solidity 0.8.26;

struct CanonicalNFTHeader {
    uint256 count;
    bytes32 artworkOrderHash;
    string base;
}

struct CanonicalNFTRecord {
    uint256 id;
    address owner;
    address originalRecipient;
    uint8 mintStage;
}

interface IZZZNFTCanonicalState {
    function access() external view returns (address);
    function mintedCount() external view returns (uint256);
    function MINT_ARTWORK_PROFILE() external pure returns (uint8);
    function artworkOrderHash() external pure returns (bytes32);
    function artworkAtOrdinal(uint256 ordinal) external pure returns (uint8 rarity, uint8 palette, uint8 pattern, uint8 color);
    function artworkBaseURI() external view returns (string memory);
    function tokenAtOrdinal(uint256 ordinal) external view returns (uint256);
    function mintOrdinalOf(uint256 id) external view returns (uint256);
    function ownerOf(uint256 id) external view returns (address);
    function traitsReady(uint256 id) external view returns (bool);
    function rarityOf(uint256 id) external view returns (uint8);
    function colorOf(uint256 id) external view returns (uint8);
    function paletteOf(uint256 id) external view returns (uint8);
    function patternOf(uint256 id) external view returns (uint8);
    function seaDropMint() external view returns (address);
    function originalMintRecipient(uint256 id) external view returns (address);
    function mintStageOf(uint256 id) external view returns (uint8);
    function canonicalWriteHeader(uint256 count) external;
    function canonicalWriteRecord(uint256 ordinal, CanonicalNFTRecord calldata value) external;
}
