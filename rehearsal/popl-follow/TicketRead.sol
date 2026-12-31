// SPDX-License-Identifier: MIT
pragma solidity 0.8.37;

// Lab-only read overlay for the final independent comparison.
interface RoyaltiesView {
    function claimable(uint256 id, address asset) external view returns (uint256);
}
contract TicketRead {
    function read(RoyaltiesView ledger, address token, uint256[20] calldata ids)
        external view returns (uint256[20] memory amounts)
    {
        for (uint256 i; i < ids.length; ++i) {
            amounts[i] = ledger.claimable{gas: 1_000_000}(ids[i], token);
        }
    }
}
