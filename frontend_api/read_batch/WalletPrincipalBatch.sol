// SPDX-License-Identifier: MIT
pragma solidity 0.8.26;

/// @dev Constructor-only eth_call. The output is a fixed header followed by
/// all twelve raw words per ordinal. The operator validates each independently.
contract WalletPrincipalBatch {
    constructor(address nft, address vault, address migration, uint256 first, uint256 count, uint256 height) {
        require(nft != address(0) && vault != address(0) && migration != address(0));
        require(first > 0 && count > 0 && count <= 32 && first + count <= 1001);
        require(height == block.number);
        bytes32[] memory result = new bytes32[](4 + count * 12);
        result[0] = keccak256("PoPL.PrincipalInventory.v1");
        result[1] = bytes32(block.chainid);
        result[2] = keccak256(abi.encode(nft, vault, migration, first, count, height));
        result[3] = bytes32(count);
        for (uint256 i; i < count; ++i) {
            uint256 j = 4 + i * 12;
            read(result, j, nft, "tokenAtOrdinal(uint256)", i + first, 1);
            uint256 id = uint256(result[j]);
            require(id != 0);
            read(result, j + 1, nft, "mintOrdinalOf(uint256)", id, 1);
            read(result, j + 2, nft, "ownerOf(uint256)", id, 1);
            read(result, j + 3, vault, "sharesOf(uint256)", id, 1);
            read(result, j + 4, vault, "nftBucket(uint256)", id, 1);
            read(result, j + 5, vault, "nftStatus(uint256)", id, 1);
            read(result, j + 6, migration, "principalOf(uint256)", id, 4);
            read(result, j + 10, migration, "claimablePrincipal(uint256)", id, 2);
        }
        assembly ("memory-safe") {
            return(add(result, 32), mul(mload(result), 32))
        }
    }

    function read(bytes32[] memory result, uint256 offset, address target,
                  string memory signature, uint256 arg, uint256 words) private view {
        bytes memory input = abi.encodeWithSignature(signature, arg);
        assert(offset + words <= result.length);
        assembly ("memory-safe") {
            let size := mul(words, 32)
            let dest := add(add(result, 32), mul(offset, 32))
            let ok := staticcall(50000, target, add(input, 32), mload(input), dest, size)
            if iszero(and(ok, eq(returndatasize(), size))) { revert(0, 0) }
        }
    }
}
