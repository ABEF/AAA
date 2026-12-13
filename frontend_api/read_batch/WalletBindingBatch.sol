// SPDX-License-Identifier: MIT
pragma solidity 0.8.26;

/// @dev Constructor-only eth_call. The immutable plan is the packed sequence
/// from wallet_rpc_batch.deployment_calls("sealed"). Each row contains a
/// one-byte role index and the exact calldata. 95 no-argument getters, then
/// nine module(bytes32) calls and moduleAt(uint8). No arbitrary selectors.
contract WalletBindingBatch {
    bytes32 private constant PLAN = 0x5ecacde904475a74690d167e0ce1d83237a89dd390922cb101bd8d2a7e0d107a;

    constructor(address[23] memory targets, bytes memory plan) {
        require(plan.length == 845 && keccak256(plan) == PLAN);
        bytes32[] memory result = new bytes32[](4 + 105);
        result[0] = keccak256("PoPL.WalletBindingBatch.v1");
        result[1] = bytes32(block.chainid);
        result[2] = keccak256(abi.encode(targets, plan));
        result[3] = bytes32(uint256(105));

        uint256 offset;
        for (uint256 i; i < 105; ++i) {
            address target = targets[uint8(plan[offset++])];
            require(target != address(0));
            uint256 size = i < 95 ? 4 : 36;
            bytes32 value;
            assembly ("memory-safe") {
                let ok := staticcall(50000, target, add(add(plan, 32), offset), size, 0, 32)
                if iszero(and(ok, eq(returndatasize(), 32))) { revert(0, 0) }
                value := mload(0)
            }
            result[4 + i] = value;
            offset += size;
        }
        assert(offset == plan.length);
        assembly ("memory-safe") {
            return(add(result, 32), mul(mload(result), 32))
        }
    }
}
