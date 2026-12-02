// SPDX-License-Identifier: MIT
pragma solidity 0.8.26;

import {Test} from "forge-std/Test.sol";
import {ExactRoyaltyAllocation as Allocation} from "../src/libraries/ExactRoyaltyAllocation.sol";

/// @dev Independent old representation and linear successor search. No bitmap
/// or production birth/round helpers participate in the expected result.
contract RoyaltySortedCohortReference20261202 {
    uint256[] private boundaries;
    mapping(uint256 => uint256) private coefficients;
    error InvalidReferenceBoundary();

    function enroll(uint256 end, uint256 coefficient) external {
        if (end == 0) return;
        if (end > 1000) revert InvalidReferenceBoundary();
        uint256 length = boundaries.length;
        if (length != 0) {
            uint256 last = boundaries[length - 1];
            if (end == last) return;
            if (end < last) revert InvalidReferenceBoundary();
        }
        boundaries.push(end);
        coefficients[end] = coefficient;
    }

    function birth(uint256 ordinal) external view returns (uint256 end, uint256 coefficient) {
        if (ordinal == 0 || ordinal > 1000) revert InvalidReferenceBoundary();
        for (uint256 i; i < boundaries.length; ++i) {
            end = boundaries[i];
            if (end >= ordinal) return (end, coefficients[end]);
        }
        revert InvalidReferenceBoundary();
    }
}

contract RoyaltyBitmapBoundaryHost20261202 {
    using Allocation for Allocation.Cohorts;
    Allocation.Cohorts private cohorts;
    uint256 private last;

    function enroll(uint256 end, uint256 coefficient) external {
        cohorts.enroll(end, coefficient);
        if (end > last) last = end;
    }

    /// @dev Preserve the fast library entry's documented caller obligations.
    /// Invalid input reverts here; no library validation claim is made for it.
    function appendValidated(uint256 end, uint256 coefficient) external {
        require(end > last && end <= 1000);
        cohorts.enrollValidated(end, coefficient);
        last = end;
    }

    function birth(uint256 ordinal) external view returns (uint256, uint256) {
        return cohorts.birth(ordinal);
    }

    function birthActivated(uint256 ordinal) external view returns (uint256, uint256) {
        return cohorts.birthActivated(ordinal);
    }

    function word(uint256 index) external view returns (uint256) { return cohorts.ends[index]; }
}

/// @dev Component caller for the actual production Book and Cohorts. A toggled
/// settlement decision models a currency fault, not token/RPC integration.
/// The test's separate individual-unit walk is the monetary expected result.
contract RoyaltyBitmapEconomicsHost20261202 {
    using Allocation for Allocation.Book;
    using Allocation for Allocation.Cohorts;
    mapping(uint256 => Allocation.Book) private books;
    Allocation.Cohorts private cohorts;
    mapping(uint256 => uint256) public weightOf;
    mapping(uint256 => uint256) public firstTicket;
    mapping(uint256 => uint256) public paid;
    uint256 public active;
    uint256 public totalWeight;
    uint256 public eligible;
    uint256 public eligibleWeight;
    uint256 public cursor;
    uint256 public pending;
    uint256 public liability;
    uint256 public backing;
    uint256 public orphaned;

    function _gcd(uint256 a, uint256 b) private pure returns (uint256) {
        while (b != 0) { uint256 next = a % b; a = b; b = next; }
        return a;
    }

    function unit(uint256 count) public view returns (uint256 result) {
        for (uint256 id = 1; id <= count; ++id) result = _gcd(result, weightOf[id]);
    }

    function _enroll() private {
        if (active == eligible) return;
        uint256 allocationUnit = unit(active);
        cohorts.enrollValidated(active, books[allocationUnit].rounds());
        eligible = active;
        eligibleWeight = totalWeight;
    }

    function _sync() private {
        uint256 amount = pending;
        pending = 0;
        if (amount != 0) {
            if (eligibleWeight == 0) orphaned += amount;
            else {
                uint256 allocationUnit = unit(eligible);
                require(cursor % allocationUnit == 0);
                uint256 next;
                (next, liability) = books[allocationUnit].credit(
                    amount, eligibleWeight / allocationUnit, cursor / allocationUnit, liability);
                cursor = next * allocationUnit;
            }
        }
        _enroll();
    }

    function join(uint256 weight, bool settlementAvailable) external returns (uint256 id) {
        require(weight != 0 && weight <= 3 && active < 1000);
        if (settlementAvailable) _sync();
        id = ++active;
        firstTicket[id] = totalWeight + 1;
        weightOf[id] = weight;
        totalWeight += weight;
        if (settlementAvailable) _enroll();
    }

    function fund(uint256 amount) external { pending += amount; backing += amount; }
    function recover() external { _sync(); }
    function birth(uint256 id) external view returns (uint256, uint256) { return cohorts.birth(id); }
    function round(uint256 allocationUnit) external view returns (uint256) { return books[allocationUnit].rounds(); }

    function claimable(uint256 id) public view returns (uint256 amount) {
        require(id != 0 && id <= active);
        if (id > eligible) return 0;
        (uint256 end, uint256 birthRound) = cohorts.birthActivated(id);
        uint256 allocationUnit = unit(end);
        uint256 first = firstTicket[id];
        uint256 weight = weightOf[id];
        uint256 gross = books[1].gross(first, first + weight - 1);
        unchecked {
            if (allocationUnit == 1) gross -= birthRound * weight;
            else {
                require(allocationUnit == weight);
                uint256 key = (first - 1) / weight + 1;
                gross += books[weight].gross(key, key) - birthRound;
            }
            amount = gross - paid[id];
        }
        require(amount <= liability);
    }

    function claim(uint256 id) external returns (uint256 amount) {
        amount = claimable(id);
        unchecked { paid[id] += amount; }
        liability -= amount;
        backing -= amount;
    }
}

/// @notice NEW production-library bitmap tests. These are storage/allocator
/// component checks, not full NFT/market/canonical or32M gas qualification.
contract RoyaltyCohortBitmap20261202Test is Test {
    uint256[1001] private modelWeights;
    uint256[1001] private modelFirst;
    uint256[1001] private modelUnits;
    uint256 private modelCount;
    uint256 private modelWeight;
    uint256 private modelCursor;

    function _coefficient(uint256 id) private pure returns (uint256) {
        uint256 key = id % 8;
        if (key == 0) return 0;
        if (key == 1) return (uint256(1) << 223) - 1;
        if (key == 2) return uint256(1) << 223;
        if (key == 3) return (uint256(1) << 255) - 1;
        if (key == 4) return uint256(1) << 255;
        if (key == 5) return type(uint256).max;
        if (key == 6) return type(uint256).max - 1;
        return 17;
    }

    function _compareAll(RoyaltyBitmapBoundaryHost20261202 actual, RoyaltySortedCohortReference20261202 expectedModel) private view {
        for (uint256 ordinal = 1; ordinal <= 1000; ++ordinal) {
            (uint256 expectedEnd, uint256 expectedRound) = expectedModel.birth(ordinal);
            (uint256 end, uint256 coefficient) = actual.birth(ordinal);
            assertEq(end, expectedEnd); assertEq(coefficient, expectedRound);
            (end, coefficient) = actual.birthActivated(ordinal);
            assertEq(end, expectedEnd); assertEq(coefficient, expectedRound);
        }
    }

    function testDenseAll1000OrdinalsMatchIndependentSortedReference() public {
        RoyaltyBitmapBoundaryHost20261202 actual = new RoyaltyBitmapBoundaryHost20261202();
        RoyaltySortedCohortReference20261202 expectedModel = new RoyaltySortedCohortReference20261202();
        for (uint256 end = 1; end <= 1000; ++end) {
            uint256 coefficient = _coefficient(end);
            actual.appendValidated(end, coefficient); expectedModel.enroll(end, coefficient);
        }
        _compareAll(actual, expectedModel);
        assertEq(actual.word(0), type(uint256).max);
        assertEq(actual.word(1), type(uint256).max);
        assertEq(actual.word(2), type(uint256).max);
        assertEq(actual.word(3), (uint256(1) << 232) - 1);
    }

    function testSparseAll1000QueriesCrossEveryWordEdgeAndKeepFullWidthCoefficients() public {
        RoyaltyBitmapBoundaryHost20261202 actual = new RoyaltyBitmapBoundaryHost20261202();
        RoyaltySortedCohortReference20261202 expectedModel = new RoyaltySortedCohortReference20261202();
        uint256[8] memory ends = [uint256(1), 256, 257, 512, 513, 768, 769, 1000];
        for (uint256 i; i < ends.length; ++i) {
            actual.enroll(ends[i], _coefficient(i)); expectedModel.enroll(ends[i], _coefficient(i));
        }
        _compareAll(actual, expectedModel);
        assertEq(actual.word(0), uint256(1) | (uint256(1) << 255));
        assertEq(actual.word(1), uint256(1) | (uint256(1) << 255));
        assertEq(actual.word(2), uint256(1) | (uint256(1) << 255));
        assertEq(actual.word(3), uint256(1) | (uint256(1) << 231));
    }

    function testDuplicateLatestNeverRewritesRoundAndBackwardsBoundariesRefuse() public {
        RoyaltyBitmapBoundaryHost20261202 actual = new RoyaltyBitmapBoundaryHost20261202();
        actual.enroll(256, type(uint256).max); actual.enroll(256, 0);
        (uint256 end, uint256 coefficient) = actual.birth(256);
        assertEq(end, 256); assertEq(coefficient, type(uint256).max);
        actual.enroll(513, 0); actual.enroll(1000, 7); actual.enroll(1000, 99);
        (end, coefficient) = actual.birth(1000); assertEq(end, 1000); assertEq(coefficient, 7);
        vm.expectRevert(Allocation.InvalidAllocation.selector); actual.enroll(999, 1);
        vm.expectRevert(Allocation.InvalidAllocation.selector); actual.enroll(513, 1);
        vm.expectRevert(Allocation.InvalidAllocation.selector); actual.enroll(257, 1);
        vm.expectRevert(Allocation.InvalidAllocation.selector); actual.enroll(256, 1);
        (end, coefficient) = actual.birth(512); assertEq(end, 513); assertEq(coefficient, 0);
    }

    function testEmptyMissingAndOutOfDomainOrdinalsRefuseWithoutGhostBoundary() public {
        RoyaltyBitmapBoundaryHost20261202 actual = new RoyaltyBitmapBoundaryHost20261202();
        actual.enroll(0, type(uint256).max);
        assertEq(actual.word(0) | actual.word(1) | actual.word(2) | actual.word(3), 0);
        vm.expectRevert(Allocation.InvalidAllocation.selector); actual.birth(1);
        vm.expectRevert(Allocation.InvalidAllocation.selector); actual.birth(0);
        vm.expectRevert(Allocation.InvalidAllocation.selector); actual.birth(1001);
        vm.expectRevert(Allocation.InvalidAllocation.selector); actual.birth(type(uint256).max);
        vm.expectRevert(Allocation.InvalidAllocation.selector); actual.enroll(1001, 0);
        actual.enroll(768, 31);
        vm.expectRevert(Allocation.InvalidAllocation.selector); actual.birth(769);
        (uint256 end, uint256 coefficient) = actual.birth(257); assertEq(end, 768); assertEq(coefficient, 31);
    }

    function testFaultCohortGapsChooseFirstEndAtOrAfterOrdinal() public {
        RoyaltyBitmapBoundaryHost20261202 actual = new RoyaltyBitmapBoundaryHost20261202();
        RoyaltySortedCohortReference20261202 expectedModel = new RoyaltySortedCohortReference20261202();
        uint256[6] memory ends = [uint256(4), 9, 257, 512, 769, 1000];
        for (uint256 i; i < ends.length; ++i) {
            actual.appendValidated(ends[i], i == 2 ? type(uint256).max : i);
            expectedModel.enroll(ends[i], i == 2 ? type(uint256).max : i);
        }
        _compareAll(actual, expectedModel);
    }

    function _join(RoyaltyBitmapEconomicsHost20261202 host, uint256 weight, bool healthy) private {
        if (healthy) _modelCredit(host.pending(), host.eligible());
        uint256 id = ++modelCount; modelWeights[id] = weight; modelFirst[id] = modelWeight + 1; modelWeight += weight;
        assertEq(host.join(weight, healthy), id); assertEq(host.active(), modelCount);
    }

    function _gcd(uint256 a, uint256 b) private pure returns (uint256) {
        while (b != 0) { uint256 next = a % b; a = b; b = next; } return a;
    }

    function _modelCredit(uint256 amount, uint256 eligible) private {
        if (amount == 0) return;
        uint256 unit; uint256 weight;
        for (uint256 id = 1; id <= eligible; ++id) { unit = _gcd(unit, modelWeights[id]); weight += modelWeights[id]; }
        assertGt(weight, 0); assertEq(modelCursor % unit, 0);
        uint256 slot = modelCursor / unit;
        for (uint256 n; n < amount; ++n) {
            bool found;
            for (uint256 id = 1; id <= eligible; ++id) {
                uint256 first = (modelFirst[id] - 1) / unit;
                if (slot >= first && slot < first + modelWeights[id] / unit) { ++modelUnits[id]; found = true; break; }
            }
            assertTrue(found); slot = (slot + 1) % (weight / unit);
        }
        modelCursor = slot * unit;
    }

    function _recover(RoyaltyBitmapEconomicsHost20261202 host) private {
        _modelCredit(host.pending(), host.eligible()); host.recover(); _assertModel(host);
    }

    function _assertModel(RoyaltyBitmapEconomicsHost20261202 host) private view {
        uint256 sum;
        for (uint256 id = 1; id <= modelCount; ++id) { assertEq(host.claimable(id), modelUnits[id]); sum += modelUnits[id]; }
        assertEq(host.liability(), sum); assertEq(host.cursor(), modelCursor);
        assertEq(host.backing(), sum + host.pending() + host.orphaned());
    }

    function testProductionBooksDifferentialFaultRecoveryMixedUnitsAndClaims() public {
        RoyaltyBitmapEconomicsHost20261202 host = new RoyaltyBitmapEconomicsHost20261202();
        _join(host, 3, true); _join(host, 3, true); host.fund(1); _recover(host);
        _join(host, 2, false); _join(host, 1, false); _join(host, 3, false);
        host.fund(11); _recover(host); // Old two-NFT cohort receives all delayed units.
        assertEq(host.claimable(3), 0); assertEq(host.claimable(4), 0); assertEq(host.claimable(5), 0);
        host.fund(17); _recover(host);
        uint256 paid = host.claim(2); assertEq(paid, modelUnits[2]); modelUnits[2] = 0; _assertModel(host);
        host.fund(5); _join(host, 1, true); _assertModel(host);
        host.fund(31); _recover(host);
        for (uint256 id = modelCount; id != 0; --id) {
            assertEq(host.claim(id), modelUnits[id]); modelUnits[id] = 0;
        }
        _assertModel(host); assertEq(host.backing(), 0);
        for (uint256 id = 1; id <= modelCount; ++id) assertEq(host.claim(id), 0);
    }

    function testZeroRoundsAtDifferentUnitsKeepDistinctBirthMeaning() public {
        RoyaltyBitmapEconomicsHost20261202 host = new RoyaltyBitmapEconomicsHost20261202();
        _join(host, 3, true); _join(host, 3, true); host.fund(1); _recover(host);
        assertEq(host.round(3), 0); _join(host, 2, true);
        (uint256 end, uint256 coefficient) = host.birth(2); assertEq(end, 2); assertEq(coefficient, 0);
        (end, coefficient) = host.birth(3); assertEq(end, 3); assertEq(coefficient, 0);
        assertEq(host.claimable(1), 1); assertEq(host.claimable(2), 0); assertEq(host.claimable(3), 0);
        host.fund(7); _recover(host); // Cursor3 transitions from unit3 to unit1.
        _assertModel(host);
    }

    function testFullWidthBirthCoefficientSurvivesActualRoundWrapAndClaims() public {
        RoyaltyBitmapEconomicsHost20261202 host = new RoyaltyBitmapEconomicsHost20261202();
        host.join(1, true); host.fund(type(uint256).max); host.recover();
        assertEq(host.round(1), type(uint256).max);
        assertEq(host.claim(1), type(uint256).max); assertEq(host.backing(), 0);
        host.join(1, true);
        (uint256 end, uint256 coefficient) = host.birth(2);
        assertEq(end, 2); assertEq(coefficient, type(uint256).max);
        host.fund(2); host.recover(); assertEq(host.round(1), 0);
        assertEq(host.claimable(1), 1); assertEq(host.claimable(2), 1); assertEq(host.liability(), 2);
        assertEq(host.claim(2), 1); assertEq(host.claim(1), 1);
        assertEq(host.liability(), 0); assertEq(host.backing(), 0);
        assertEq(host.claim(1), 0); assertEq(host.claim(2), 0);
    }
}
