// SPDX-License-Identifier: MIT
pragma solidity 0.8.26;

/// @dev Test-only constructor-return collector. Never deployed. EXTCODEHASH
/// does not execute target code or read/copy its body. Each call checks at most
/// 64 targets because constructor return data also incurs code-deposit gas.
contract Q03GuardCodeHash20261203 {
    constructor(address[] memory targets) {
        require(block.chainid == 4663 && targets.length != 0 && targets.length <= 64);
        bytes32[] memory hashes = new bytes32[](targets.length);
        address previous;
        for (uint256 i; i < targets.length; ++i) {
            address target = targets[i];
            require(uint160(target) > uint160(previous));
            hashes[i] = target.codehash;
            previous = target;
        }
        bytes memory answer = abi.encode(hashes);
        assembly ("memory-safe") { return(add(answer,32),mload(answer)) }
    }
}
