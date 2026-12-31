// SPDX-License-Identifier: MIT
pragma solidity 0.8.26;

// The slot argument is dynamic to prevent folding the second read.
// Call twice as a top-level (non-static) external call, like the relay.
contract ColdSentinel {
    uint256 private value = 7;

    function costs(uint256 slot) external returns (uint256 first, uint256 second) {
        uint256 a;
        uint256 b;
        assembly {
            let start := gas()
            a := sload(0)
            let middle := gas()
            b := sload(slot)
            let end := gas()
            first := sub(start, middle)
            second := sub(middle, end)
        }
        require(a == 7 && b == 7 && first > second + 1900 && second < 300, "storage not cold");
        value = a;
    }
}
