// SPDX-License-Identifier: MIT
pragma solidity 0.8.26;

/// @dev Constructor-only eth_call. Two reviewed plans of one-word PoPL getters.
/// A row is a target index and a four-byte selector. Repeated reads stay separate.
contract WalletEntryBatch {
    bytes32 private constant CONFIGURATION = 0xabbf206d0e72b96830d94f3315a217c872916307e0464415d68052535565a25a;
    bytes32 private constant PORTFOLIO = 0x9ba258f7d4d32e281c0296bd5728be905b795c9e4d31bef7fd405b55ea30f5e3;

    constructor(address[] memory targets, bytes memory plan) {
        bytes32 fingerprint = keccak256(plan);
        require(
            (fingerprint == CONFIGURATION && targets.length == 19 && plan.length == 125 * 5) ||
            (fingerprint == PORTFOLIO && targets.length == 10 && plan.length == 71 * 5)
        );
        uint256 rows = plan.length / 5;
        bytes32[] memory result = new bytes32[](4 + rows);
        result[0] = keccak256("PoPL.WalletEntryBatch.v1");
        result[1] = bytes32(block.chainid);
        result[2] = keccak256(abi.encode(targets, plan));
        result[3] = bytes32(rows);
        for (uint256 i; i < rows; ++i) {
            uint256 offset = 5 * i;
            address target = targets[uint8(plan[offset])];
            require(target != address(0));
            bytes32 value;
            assembly ("memory-safe") {
                let ok := staticcall(50000, target, add(add(plan, 33), offset), 4, 0, 32)
                if iszero(and(ok, eq(returndatasize(), 32))) { revert(0, 0) }
                value := mload(0)
            }
            result[4 + i] = value;
        }
        assembly ("memory-safe") {
            return(add(result, 32), mul(mload(result), 32))
        }
    }
}
