// SPDX-License-Identifier: MIT
pragma solidity 0.8.26;

import {ReferenceExecutionContextTest} from "../../test/ReferenceExecutionContext.t.sol";
import {ZZZActivationEntry} from "../../src/ZZZActivationEntry.sol";
import {ZZZProtocolPolicy} from "../../src/ZZZProtocolPolicy.sol";
import {Position} from "../../src/libraries/ZZZTypes.sol";
import {ZZZModule} from "../../src/base/ZZZModule.sol";
import {PoolDonateTest} from "@uniswap/v4-core/src/test/PoolDonateTest.sol";
import {PoolId} from "@uniswap/v4-core/src/types/PoolId.sol";
import {Math} from "@openzeppelin/contracts/utils/math/Math.sol";

/// @dev CF-DEP-01 characterization. Only run testCFDep* in this isolated rehearsal.
/// V12 uses the exact Vault, Manager and Executor sources exercised here. Access,
/// admission, Permit2, mint setup, feed publishers and test asset are fixture seams.
/// The injected receipt requires a callback-capable asset. A separate transaction
/// cannot run between the Vault's harvest and increase. No live token is admitted.
contract FeeSettlementBoundaryTest is ReferenceExecutionContextTest {
    PoolDonateTest private donor;
    uint256 private constant RECEIPT = 1 ether;
    uint256 private constant INPUT = 100 ether;
    address private owner;
    uint256 private nftId;
    uint256 private bucket;
    uint256 private main;
    uint256 private oldLiquidity;
    uint256 private credit;

    function _prepare() private {
        (owner,nftId,bucket) = _installMaintenanceGraph();
        main = vault.group(bucket).lpTokenId;
        oldLiquidity = positions.getPositionLiquidity(main);
        donor = new PoolDonateTest(core);
        token.approve(address(donor), RECEIPT);
        // Independently apply the two fee-growth floors. Other liquidity is real.
        uint256 total = state.getLiquidity(PoolId.wrap(target));
        assertGt(total,oldLiquidity);
        uint256 growth = (RECEIPT << 128) / total;
        credit = Math.mulDiv(growth,oldLiquidity,1 << 128);
        assertGt(credit,20);
        assertEq(rewards.claimable(nftId,address(token)),0);
    }

    function _join(bool expectRejection) private {
        bytes32 fingerprint = ZZZProtocolPolicy(access.protocolPolicy()).entryFingerprint();
        ZZZActivationEntry.Request memory request = ZZZActivationEntry.Request(
            nftId,target,address(0),INPUT,1,block.timestamp+100,true
        );
        if(expectRejection) vm.expectRevert(ZZZModule.InvalidState.selector);
        vm.prank(owner);
        entry.executeReviewed{value:INPUT,gas:POLICY2_DIAGNOSTIC_GAS_BUDGET}(request,300,fingerprint);
    }

    function _arm(bool nativeFee) private {
        address executor = manager.positionOperator();
        // Test-only callback on the post-harvest Vault -> Executor pull.
        // Fee funding is separate from the Vault, Executor and NFT owner.
        vm.prank(address(vault));
        token.arm(executor,1,address(this),abi.encodeCall(this.fundReceipt,(nativeFee)));
    }

    function fundReceipt(bool nativeFee) external {
        require(msg.sender==address(token));
        ++callbackCount;
        if(nativeFee) donor.donate{value:RECEIPT}(targetKey,RECEIPT,0,"");
        else donor.donate(targetKey,0,RECEIPT,"");
    }

    function testCFDepHarvestBeforeIncreaseSettlesOldWeights() public {
        _prepare();
        donor.donate(targetKey,0,RECEIPT,"");
        _join(false);
        uint256 units = credit/20;
        // Vault has one incumbent. Dust goes to it before the weight change.
        (uint256 direct,uint256 shared) = rewards.claimableComponents(nftId,address(token));
        assertEq(direct,units*16 + credit%20);
        assertEq(shared,units*2);
        assertEq(fees.buybackBalance(address(token)),units);
        assertEq(fees.compoundBalance(bucket,address(token)),0);
        assertEq(fees.dust(bucket,address(token)),0);
        assertEq(fees.accounted(address(token)),units);
        assertGt(positions.getPositionLiquidity(main),oldLiquidity);
        assertGe(vault.group(bucket).idle1,units);
    }

    function testCFDepLateNativeReceiptRollsBack() public {
        _prepare();
        _arm(true);
        bytes32 beforeState = _entryAtomicState(owner,nftId);
        uint256 sponsor = address(this).balance;
        vm.expectCall(address(this),abi.encodeCall(this.fundReceipt,(true)));
        _join(true);
        assertEq(_entryAtomicState(owner,nftId),beforeState);
        assertEq(address(this).balance,sponsor);
        assertEq(callbackCount,0);
    }

    function testCFDepLateTokenReceiptCharacterizesNetSettlement() public {
        _prepare();
        uint256 snapshot = vm.snapshotState();
        _join(false);
        Position memory baseline = vault.group(bucket);
        uint256 baselineShares = vault.sharesOf(nftId);
        uint128 baselineLiquidity = positions.getPositionLiquidity(main);
        assertGt(baselineLiquidity,oldLiquidity);
        uint256 sponsorBalance = token.balanceOf(address(this));
        assertTrue(vm.revertToState(snapshot));

        _arm(false);
        _join(false);
        assertEq(callbackCount,1);
        assertEq(sponsorBalance - token.balanceOf(address(this)),RECEIPT);
        Position memory result = vault.group(bucket);
        assertEq(result.lpTokenId,main);
        assertEq(positions.getPositionLiquidity(main),baselineLiquidity);
        assertEq(result.idle0,baseline.idle0);
        // Negative admission control on the frozen source. A token with this
        // behavior must not be qualified even though its transfers are exact.
        assertEq(result.idle1 - baseline.idle1,credit);
        assertEq(rewards.claimable(nftId,address(token)),0);
        assertEq(fees.accounted(address(token)),0);
        assertGt(vault.sharesOf(nftId),baselineShares);
        vault.collectFees(bucket,block.timestamp+100);
        assertEq(rewards.claimable(nftId,address(token)),0);
        assertEq(fees.accounted(address(token)),0);
        emit log_named_uint("late ZZZ credited to idle (raw)",credit);
        emit log_named_uint("excess issued shares (raw)",vault.sharesOf(nftId) - baselineShares);
    }
}

