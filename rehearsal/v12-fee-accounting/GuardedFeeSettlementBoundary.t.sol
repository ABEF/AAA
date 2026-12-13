// SPDX-License-Identifier: MIT
pragma solidity 0.8.26;

import {ReferenceExecutionContextTest} from "../../test/ReferenceExecutionContext.t.sol";
import {ZZZActivationEntry} from "../../src/ZZZActivationEntry.sol";
import {ZZZProtocolPolicy} from "../../src/ZZZProtocolPolicy.sol";
import {ZZZModule} from "../../src/base/ZZZModule.sol";
import {PoolDonateTest} from "@uniswap/v4-core/src/test/PoolDonateTest.sol";

/// @dev Only for the principal-debt overlay in a separate, source-pinned copy.
/// The historical characterization has its own file and opposite expectation.
/// Neither test grants admission to a dependency or authorizes a live action.
contract GuardedFeeSettlementBoundaryTest is ReferenceExecutionContextTest {
    PoolDonateTest private donor;

    function fundReceipt() external {
        require(msg.sender==address(token));
        ++callbackCount;
        donor.donate(targetKey,0,1 ether,"");
    }

    function _review(address owner,uint256 id,bool growth) private {
        uint256 amount = growth ? 100 ether : 1000 ether;
        address source = growth ? address(0) : address(token);
        if (!growth) {
            vm.prank(owner);
            token.approve(address(entry),amount);
        }
        ZZZActivationEntry.Request memory request = ZZZActivationEntry.Request(
            id,target,source,amount,1,block.timestamp+100,growth
        );
        bytes32 fingerprint = ZZZProtocolPolicy(access.protocolPolicy()).entryFingerprint();
        uint256 value = growth ? amount : 0;
        address executor = manager.positionOperator();
        donor = new PoolDonateTest(core);
        token.approve(address(donor),1 ether);
        vm.prank(address(vault));
        token.arm(executor,1,address(this),abi.encodeCall(this.fundReceipt,()));

        bytes32 beforeState = _entryAtomicState(owner,id);
        uint256 beforeSponsor = token.balanceOf(address(this));
        uint256 beforeApproval = token.allowance(owner,address(entry));
        uint256 beforeShares = vault.sharesOf(id);
        vm.expectCall(address(this),abi.encodeCall(this.fundReceipt,()));
        vm.expectRevert(ZZZModule.InvalidState.selector);
        vm.prank(owner);
        entry.executeReviewed{value:value,gas:POLICY2_DIAGNOSTIC_GAS_BUDGET}(request,300,fingerprint);
        assertEq(_entryAtomicState(owner,id),beforeState);
        assertEq(token.balanceOf(address(this)),beforeSponsor);
        assertEq(token.allowance(owner,address(entry)),beforeApproval);
        assertTrue(token.armed());
        assertEq(callbackCount,0);

        // A fresh run without a callback must still work with identical terms.
        vm.prank(address(vault));
        token.arm(executor,0,address(0),"");
        vm.prank(owner);
        entry.executeReviewed{value:value,gas:POLICY2_DIAGNOSTIC_GAS_BUDGET}(request,300,fingerprint);
        assertGt(vault.sharesOf(id),beforeShares);
        assertEq(token.allowance(owner,address(entry)),0);
        assertEq(callbackCount,0);
    }

    function testGuardedGrowthRejectsLateTokenAndCleanRetryWorks() public {
        (address owner,uint256 id,) = _installMaintenanceGraph();
        _review(owner,id,true);
    }

    function testGuardedSecondActivationPreservesOtherHolderOnRevert() public {
        (,uint256 first,uint256 bucket) = _installMaintenanceGraph();
        address owner = address(0xB0B);
        vm.deal(owner,1 ether);
        token.mint(owner,1000 ether);
        uint256 id = _mint(owner);
        uint256 incumbent = vault.sharesOf(first);
        _review(owner,id,false);
        assertEq(vault.sharesOf(first),incumbent);
        assertEq(vault.nftBucket(id),bucket);
        assertEq(vault.bucketTotalShares(bucket),incumbent + vault.sharesOf(id));
    }
}
