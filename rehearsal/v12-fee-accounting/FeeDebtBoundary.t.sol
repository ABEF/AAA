// SPDX-License-Identifier: MIT
pragma solidity 0.8.26;

import {Test} from "forge-std/Test.sol";
import {ZZZLPBalanceMath} from "../../src/ZZZLPBalanceMath.sol";
import {TickMath} from "@uniswap/v4-core/src/libraries/TickMath.sol";
import {SqrtPriceMath} from "@uniswap/v4-core/src/libraries/SqrtPriceMath.sol";

/// @dev Compare both rounded gross debts with the signed delta branch used by
/// v4 Pool.modifyLiquidity. Tick can be one lower on an exact downward crossing.
contract FeeDebtBoundaryTest is Test {
    ZZZLPBalanceMath private math;
    int24 private constant LOWER = -2000;
    int24 private constant UPPER = 2000;

    function _compare(int24 tick, uint160 spot, int128 liquidity) private view {
        uint160 a = TickMath.getSqrtPriceAtTick(LOWER);
        uint160 b = TickMath.getSqrtPriceAtTick(UPPER);
        int256 delta0;
        int256 delta1;
        if (tick < LOWER) {
            delta0 = SqrtPriceMath.getAmount0Delta(a, b, liquidity);
        } else if (tick < UPPER) {
            delta0 = SqrtPriceMath.getAmount0Delta(spot, b, liquidity);
            delta1 = SqrtPriceMath.getAmount1Delta(a, spot, liquidity);
        } else {
            delta1 = SqrtPriceMath.getAmount1Delta(a, b, liquidity);
        }
        (uint256 gross0, uint256 gross1) = math.deploymentDebts(spot, LOWER, UPPER, uint128(liquidity));
        assertEq(gross0, uint256(-delta0));
        assertEq(gross1, uint256(-delta1));
    }

    function testCFDepRoundedDebtsMatchBothTickOrientations() public {
        math = new ZZZLPBalanceMath();
        uint160 a = TickMath.getSqrtPriceAtTick(LOWER);
        uint160 b = TickMath.getSqrtPriceAtTick(UPPER);
        int128[4] memory sizes = [int128(1), int128(1000000007), int128(10**24), type(int128).max];
        for (uint256 i; i < sizes.length; ++i) {
            int128 l = sizes[i];
            _compare(LOWER - 1, a - 1, l);
            _compare(LOWER - 1, a, l);
            _compare(LOWER, a, l);
            _compare(LOWER, a + 1, l);
            _compare(0, uint160(1 << 96), l);
            _compare(UPPER - 1, b - 1, l);
            _compare(UPPER - 1, b, l);
            _compare(UPPER, b, l);
            _compare(UPPER, b + 1, l);
        }
    }
}
