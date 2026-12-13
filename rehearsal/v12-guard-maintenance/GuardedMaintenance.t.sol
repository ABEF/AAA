// SPDX-License-Identifier: MIT
pragma solidity 0.8.26;

import {Math} from "@openzeppelin/contracts/utils/math/Math.sol";
import {PoolId} from "@uniswap/v4-core/src/types/PoolId.sol";
import {PoolDonateTest} from "@uniswap/v4-core/src/test/PoolDonateTest.sol";
import {IAllowanceTransfer} from "permit2/src/interfaces/IAllowanceTransfer.sol";
import {ReferenceExecutionContextTest} from "../../test/ReferenceExecutionContext.t.sol";
import {Position} from "../../src/libraries/ZZZTypes.sol";
import {EmergencyRebalance} from "../../src/interfaces/IZZZEmergency.sol";
import {ZZZCompounder} from "../../src/ZZZCompounder.sol";
import {ZZZVault} from "../../src/ZZZVault.sol";
import {ZZZMigration} from "../../src/ZZZMigration.sol";

/// Guarded debt candidate with actual v4, PositionManager and packaged Permit2.
/// Harness admission, ETH publishers, lifecycle and token are local fixtures.
contract GuardedMaintenanceTest is ReferenceExecutionContextTest {
    struct Book {
        uint256 liability;
        uint256 compound;
        uint256 burn;
        uint256 dust;
    }

    function _book(uint256 bucket, address asset) private view returns (Book memory) {
        return Book(rewards.liabilities(asset), fees.compoundBalance(bucket, asset),
            fees.buybackBalance(asset), fees.dust(bucket, asset));
    }

    function _allocated(uint256 bucket, address asset, Book memory prior, uint256 gross) private view {
        Book memory b = _book(bucket, asset);
        uint256 unit = (prior.dust + gross) / 20;
        assertEq(b.liability, prior.liability + unit * 18);
        assertEq(b.compound, prior.compound + unit);
        assertEq(b.burn, prior.burn + unit);
        assertEq(b.dust, (prior.dust + gross) % 20);
    }

    // Global balance deltas catch diversion to a transient operator or outside party.
    function _backing() private view returns (uint256 eth, uint256 zzz) {
        eth = address(core).balance + address(vault).balance + address(fees).balance + address(rewards).balance;
        zzz = token.balanceOf(address(core)) + token.balanceOf(address(vault)) +
            token.balanceOf(address(fees)) + token.balanceOf(address(rewards));
    }

    function _callMaintenance(address destination, bytes memory input, string memory label) private {
        (uint256 eth, uint256 zzz) = _backing();
        _coldMaintenance();
        uint256 start = gasleft();
        (bool ok, bytes memory output) = destination.call{gas: 24_000_000}(input);
        uint256 used = start - gasleft();
        if (!ok) {
            emit log_named_bytes(label, output);
            assembly ("memory-safe") { revert(add(output, 32), mload(output)) }
        }
        // Scoped internal EVM call, excluding transaction overhead, fees and provider estimation.
        emit log_named_uint(label, used);
        assertLe(used + Math.ceilDiv(used, 4), 24_000_000);
        (uint256 afterETH, uint256 afterZZZ) = _backing();
        assertEq(afterETH, eth);
        assertEq(afterZZZ, zzz);
        _assertPrefunds();
        assertEq(address(fees).balance, fees.accounted(address(0)));
        assertEq(token.balanceOf(address(fees)), fees.accounted(address(token)));
        assertEq(address(rewards).balance, rewards.liabilities(address(0)));
        assertEq(token.balanceOf(address(rewards)), rewards.liabilities(address(token)));
        address executor = manager.positionOperator();
        (uint160 allowance,,) = IAllowanceTransfer(address(permit)).allowance(executor, address(token), address(positions));
        assertEq(allowance, 0);
        assertEq(token.allowance(executor, address(permit)), 0);
        assertEq(token.allowance(address(vault), address(manager)), 0);
        assertFalse(_execution().executionActive());
    }

    // Read unrounded growth independently for each physical NFT before either gets collected.
    function _accrued(uint256 lp) private view returns (uint256 eth, uint256 zzz) {
        (int24 low, int24 high) = manager.ticks(lp);
        PoolId pool = PoolId.wrap(target);
        (uint128 l, uint256 old0, uint256 old1) =
            state.getPositionInfo(pool, address(positions), low, high, bytes32(lp));
        assertGt(l, 0);
        assertEq(l, positions.getPositionLiquidity(lp));
        (uint256 now0, uint256 now1) = state.getFeeGrowthInside(pool, low, high);
        unchecked {
            eth = Math.mulDiv(l, now0 - old0, 1 << 128);
            zzz = Math.mulDiv(l, now1 - old1, 1 << 128);
        }
    }

    function _harvest(uint256 bucket, uint256 main, uint256 residual) private {
        PoolDonateTest donor = new PoolDonateTest(core);
        token.approve(address(donor), 1 ether);
        donor.donate{value: 1 ether}(targetKey, 1 ether, 1 ether, "");
        (uint256 eth, uint256 zzz) = _accrued(main);
        assertGt(eth, 0);
        assertGt(zzz, 0);
        if (residual != 0) {
            (uint256 e, uint256 z) = _accrued(residual);
            assertGt(e, 0);
            assertGt(z, 0);
            eth += e;
            zzz += z;
        }
        Book memory ethBefore = _book(bucket, address(0));
        Book memory zzzBefore = _book(bucket, address(token));
        _callMaintenance(address(vault), abi.encodeCall(ZZZVault.collectFees,
            (bucket, block.timestamp + 100)), residual == 0 ? "harvest one" : "harvest both");
        _allocated(bucket, address(0), ethBefore, eth);
        _allocated(bucket, address(token), zzzBefore, zzz);
        (eth, zzz) = _accrued(main);
        assertEq(eth | zzz, 0);
        if (residual != 0) {
            (eth, zzz) = _accrued(residual);
            assertEq(eth | zzz, 0);
        }
    }

    function _sameMain(uint256 id, uint256 bucket, uint256 shares, Position memory p, uint128 l) private view {
        Position memory current = vault.group(bucket);
        assertEq(current.lpTokenId, p.lpTokenId);
        assertEq(current.centerX96, p.centerX96);
        assertEq(current.lastRebalance, p.lastRebalance);
        assertEq(positions.ownerOf(p.lpTokenId), address(vault));
        assertGt(positions.getPositionLiquidity(p.lpTokenId), l);
        assertEq(vault.sharesOf(id), shares);
        assertEq(vault.bucketTotalShares(bucket), shares);
    }

    function testGuardedMaintenanceRealPermitCompound() public {
        (, uint256 id, uint256 bucket) = _installMaintenanceGraph();
        uint256 shares = vault.sharesOf(id);
        Position memory p = vault.group(bucket);
        uint128 l = positions.getPositionLiquidity(p.lpTokenId);
        _trade(core, targetKey, true, 100 ether);
        _harvest(bucket, p.lpTokenId, 0);
        Book memory eth = _book(bucket, address(0));
        Book memory zzz = _book(bucket, address(token));
        vm.warp(uint256(p.lastRebalance) + 3601);
        _freshMaintenanceFeeds();
        assertTrue(vault.migrationBudget().compoundReady(bucket));
        _callMaintenance(address(maintenanceCompounder), abi.encodeCall(ZZZCompounder.compound,
            (bucket, uint128(1), block.timestamp + 100)), "compound");
        _sameMain(id, bucket, shares, p, l);
        assertEq(vault.migrationBudget().lastCompound(bucket), block.timestamp);
        assertLt(fees.compoundBalance(bucket, address(0)), eth.compound);
        assertLt(fees.compoundBalance(bucket, address(token)), zzz.compound);
        assertEq(rewards.liabilities(address(0)), eth.liability);
        assertEq(rewards.liabilities(address(token)), zzz.liability);
        assertEq(fees.buybackBalance(address(0)), eth.burn);
        assertEq(fees.buybackBalance(address(token)), zzz.burn);
    }

    function testGuardedMaintenanceRealPermitHybridConsolidation() public {
        (, uint256 id, uint256 bucket) = _installMaintenanceGraph(true);
        uint256 shares = vault.sharesOf(id);
        _prepareOrdinaryRebalance(bucket);
        _callMaintenance(address(vault), abi.encodeCall(ZZZVault.rebalance,
            (bucket, uint128(1), block.timestamp + 100)), "open hybrid");
        Position memory p = vault.group(bucket);
        uint256 residual = manager.secondaryId(p.lpTokenId);
        assertGt(residual, 0);
        assertEq(positions.ownerOf(residual), address(vault));
        uint128 l = positions.getPositionLiquidity(p.lpTokenId);
        uint128 residualL = positions.getPositionLiquidity(residual);
        uint160 mixedPrice = uint160(uint256(Q96) * 86 / 100);
        _tradeToMaintenancePrice(core, targetKey, mixedPrice);
        _tradeToMaintenancePrice(core, referenceKey, mixedPrice);
        _tradeToMaintenancePrice(independentCore, independentKey, mixedPrice);
        _harvest(bucket, p.lpTokenId, residual);
        assertEq(positions.getPositionLiquidity(p.lpTokenId), l);
        assertEq(positions.getPositionLiquidity(residual), residualL);
        Book memory eth = _book(bucket, address(0));
        Book memory zzz = _book(bucket, address(token));
        access.setPaused(true);
        EmergencyRebalance memory r;
        r.bucket = bucket;
        r.custodyHash = migration.consolidationCustodyHash(bucket);
        r.checks = 14;
        (r.lower, r.upper) = manager.ticks(p.lpTokenId);
        r.minimumLiquidity = 1;
        r.deadline = block.timestamp + 100;
        r.reviewHash = REVIEW;
        _callMaintenance(address(migration), abi.encodeCall(ZZZMigration.consolidateResidual,
            (r, false)), "guarded consolidate");
        _sameMain(id, bucket, shares, p, l);
        assertEq(manager.secondaryId(p.lpTokenId), 0);
        assertEq(manager.activeSecondaryCount(), 0);
        assertEq(positions.getPositionLiquidity(residual), 0);
        assertTrue(access.paused());
        assertFalse(strategy.portfolioPolicy().enabled(target));
        _allocated(bucket, address(0), eth, 0);
        _allocated(bucket, address(token), zzz, 0);
    }
}
