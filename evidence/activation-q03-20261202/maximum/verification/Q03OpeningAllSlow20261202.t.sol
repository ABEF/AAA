// SPDX-License-Identifier: MIT
pragma solidity 0.8.26;
import {MaximumWorkload20261119Test} from "./MaximumWorkload20261119.t.sol";

/// @dev NEW candidate-source case only. The inherited helpers retain the
/// actual 999 Entry contributions, mint2 population, 65-currency entitlement
/// checks and two-position backing checks. No old test method is selected.
contract Q03OpeningAllSlow20261202Test is MaximumWorkload20261119Test {
    function testQ03OpeningZZZAllSlowCandidate20261202() public {
        vm.pauseGasMetering();
        vm.pauseTracing();
        this.roundsSetupPopulation();
        this.roundsPrepareOpening();
        for (uint256 i; i < 64; ++i) currencies[i].slowFor(address(royalty));
        this.roundsMeasure("max64-twolp-999-opening-zzz-allslow", address(token), false, true, 0);
        vm.resumeTracing();
        vm.resumeGasMetering();
    }
}
