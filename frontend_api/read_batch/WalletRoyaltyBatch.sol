// SPDX-License-Identifier: MIT
pragma solidity 0.8.26;

/// @dev Read-only eth_call initcode. No token calls, external calldata or
/// per-holder balances. Every result is required and occupies one word.
contract WalletRoyaltyBatch {
    constructor(address ledger, uint256 mode, uint256 count, address[] memory currencies) {
        require(ledger != address(0) && count > 0 && count <= 65 && mode <= 2);
        require(mode == 0 ? currencies.length == 0 :
            currencies.length == count && currencies[0] == address(0));
        uint256 rows = mode == 0 ? count : 3 * count;
        bytes32[] memory result = new bytes32[](4 + rows);
        result[0] = keccak256("PoPL.WalletRoyaltyBatch.v1");
        result[1] = bytes32(block.chainid);
        result[2] = keccak256(abi.encode(ledger, mode, count, currencies));
        result[3] = bytes32(rows);
        uint256 cursor = 4;
        for (uint256 i; i < count; ++i) {
            if (mode == 0) {
                result[cursor++] = read(ledger, abi.encodeWithSignature("assets(uint256)", i));
            } else {
                address asset = currencies[i];
                result[cursor++] = read(ledger, abi.encodeWithSignature("allocationCursor(address)", asset));
                result[cursor++] = read(ledger, mode == 1
                    ? abi.encodeWithSignature("eligibleCount(address)", asset)
                    : abi.encodeWithSignature("effectiveEligibleCount(address)", asset));
                result[cursor++] = read(ledger, abi.encodeWithSignature("eligibleWeight(address)", asset));
            }
        }
        assert(cursor == result.length);
        assembly ("memory-safe") {
            return(add(result, 32), mul(mload(result), 32))
        }
    }

    function read(address ledger, bytes memory data) private view returns (bytes32 value) {
        assembly ("memory-safe") {
            let ok := staticcall(50000, ledger, add(data, 32), mload(data), 0, 32)
            if iszero(and(ok, eq(returndatasize(), 32))) { revert(0, 0) }
            value := mload(0)
        }
    }
}
