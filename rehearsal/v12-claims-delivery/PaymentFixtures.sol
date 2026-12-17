// SPDX-License-Identifier: MIT
pragma solidity 0.8.37;

// Test-only code supplied to eth_call by the isolated fixture. No CREATE,
// initializer or deployed authority. Slots belong to the synthetic model.
abstract contract BalanceFixture {
    error Frozen();
    error Restricted();
    uint256 private mode;
    address private restricted;
    mapping(address => uint256) public balanceOf;

    function fixtureMode(uint256 next, address who) external {
        mode = next;
        restricted = who;
    }

    function move(address to, uint256 amount) internal returns (bool) {
        if (mode == 1) revert Frozen();
        if (mode == 2 && to == restricted) revert Restricted();
        if (mode == 3 && msg.sender == restricted) revert Restricted();
        if (mode == 4) return false;
        if (mode == 5) return true;
        balanceOf[msg.sender] -= amount;
        balanceOf[to] += mode == 6 ? amount - 1 : amount;
        return true;
    }
}

contract FlagTransfer is BalanceFixture {
    function transfer(address to, uint256 units) external returns (bool) {
        return move(to, units);
    }
}

contract LegacyTransfer is BalanceFixture {
    function transfer(address to, uint256 units) external {
        require(move(to, units));
    }
}
