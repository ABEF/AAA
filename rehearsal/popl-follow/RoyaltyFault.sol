// SPDX-License-Identifier: MIT
pragma solidity 0.8.37;

// Synthetic overlay only. Match the pinned mock's balances (slot 0) and supply (slot 2).
contract RoyaltyFault {
    error Restricted();
    mapping(address => uint256) private balances;
    address public blockedRecipient;
    uint256 public totalSupply;
    bytes32[2] private originalMetadata;
    address public failingReader;
    uint8 public constant decimals = 6;

    function failFor(address reader) external { failingReader = reader; }
    function restrict(address who) external { blockedRecipient = who; }

    function balanceOf(address who) external view returns (uint256) {
        if (msg.sender == failingReader && failingReader != address(0)) revert Restricted();
        return balances[who];
    }

    function mint(address who, uint256 units) external {
        balances[who] += units;
        totalSupply += units;
    }

    function transfer(address who, uint256 units) external returns (bool) {
        if (who == blockedRecipient) revert Restricted();
        balances[msg.sender] -= units;
        balances[who] += units;
        return true;
    }
}
