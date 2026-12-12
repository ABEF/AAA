// SPDX-License-Identifier: MIT
pragma solidity 0.8.26;

import {Test} from "forge-std/Test.sol";
import {MockAccess} from "./mocks/Mocks.sol";
import {NativeConvertedCreditFixture} from "./NativeFeeRewards.t.sol";
import {ZZZRewardsCanonical} from "../src/ZZZRewardsCanonical.sol";
import {ZZZExactLPRewardsCanonical as Records} from "../src/base/ZZZExactLPRewardsCanonical.sol";
import {Ids} from "../src/libraries/ZZZTypes.sol";

// Test-only collection, custody and membership views. Book writes use the real Rewards parent.
contract CompactLPEntitlements {
    uint256 public constant ACCOUNTING_VERSION = 7;
    uint256 public constant bucketCount = 1;
    uint256 public constant mintedCount = 2;
    uint256 public totalEligible;

    mapping(uint256 => uint256) public sharesOf;
    mapping(uint256 => uint256) public bucketTotalShares;
    mapping(uint256 => bool) public eligible;
    mapping(uint256 => address) public ownerOf;
    mapping(uint256 => uint256) public nftBucket;

    function bucketAt(uint256 index) external pure returns (uint256) {
        require(index == 0);
        return 11;
    }

    function tokenAtOrdinal(uint256 ordinal) external pure returns (uint256) { return ordinal; }
    function mintOrdinalOf(uint256 id) external pure returns (uint256) { return id; }

    function enroll(NativeConvertedCreditFixture rewards, uint256 id, address owner, uint256 shares, bool sync) external {
        ownerOf[id] = owner;
        sharesOf[id] = shares;
        nftBucket[id] = 11;
        bucketTotalShares[11] += shares;
        if (sync) rewards.syncShares(id);
        eligible[id] = true;
        ++totalEligible;
        if (sync) rewards.syncMembership(id);
    }

    function fixtureChangeTotalEligible(uint256 count) external { totalEligible = count; }
}

contract LPCompactCanonicalTest is Test {
    struct Peer {
        MockAccess access;
        CompactLPEntitlements views;
        NativeConvertedCreditFixture rewards;
        ZZZRewardsCanonical codec;
    }

    uint256 private constant FIRST_PAGE = 4;
    uint256 private constant LAST_PAGE = FIRST_PAGE + 252;
    address private constant ALICE = address(0xA11CE);
    address private constant BOB = address(0xB0B);

    function _peer(bool source) private returns (Peer memory p) {
        p.access = new MockAccess();
        p.views = new CompactLPEntitlements();
        p.rewards = new NativeConvertedCreditFixture(address(p.access));
        p.codec = ZZZRewardsCanonical(payable(p.rewards.canonicalModule()));
        p.access.bind(Ids.VAULT, address(p.views));
        p.access.bind(Ids.NFT, address(p.views));
        p.access.bind(Ids.MEMBERSHIP, address(p.views));
        p.access.bind(Ids.FEES, address(this));
        p.access.bind(Ids.CANONICAL, address(this));
        p.access.seal();
        p.views.enroll(p.rewards, 1, ALICE, 1 << 191, source);
        p.views.enroll(p.rewards, 2, BOB, (3 << 191) + 1, source);
        if (!source) p.access.setCanonicalState(2);
    }

    function _start(Peer memory source, Peer memory target) private {
        source.access.setCanonicalState(1);
        source.codec.canonicalCapture();
        assertEq(source.codec.canonicalCount(), LAST_PAGE + 1);
        for (uint256 row; row < FIRST_PAGE; ++row) {
            target.codec.canonicalImport(row, source.codec.canonicalExport(row));
        }
    }

    function testEmptyPageChecksRootsAndRejectsBadFraming() external {
        Peer memory source = _peer(true);
        Peer memory target = _peer(false);
        _start(source, target);
        assertEq(source.codec.canonicalExport(FIRST_PAGE), hex"00");
        target.views.fixtureChangeTotalEligible(3);
        vm.expectRevert(ZZZRewardsCanonical.CanonicalState.selector);
        target.codec.canonicalImport(FIRST_PAGE, hex"00");
        target.views.fixtureChangeTotalEligible(2);

        vm.expectRevert(ZZZRewardsCanonical.CanonicalState.selector);
        target.codec.canonicalImport(FIRST_PAGE, hex"01");
        vm.expectRevert(ZZZRewardsCanonical.CanonicalState.selector);
        target.codec.canonicalImport(FIRST_PAGE, hex"0000");

        Records.CanonicalNode memory node;
        node.node = 1;
        vm.expectRevert(ZZZRewardsCanonical.CanonicalState.selector);
        target.codec.canonicalImport(FIRST_PAGE, abi.encodePacked(hex"01", abi.encode(node)));
        node.pending[0] = 1;
        vm.expectRevert(ZZZRewardsCanonical.CanonicalState.selector);
        target.codec.canonicalImport(FIRST_PAGE, abi.encodePacked(hex"02", abi.encode(node)));
        uint256[10] memory invalidHigh;
        invalidHigh[0] = uint256(1) << 128;
        vm.expectRevert();
        target.codec.canonicalImport(
            FIRST_PAGE, abi.encodePacked(hex"01", abi.encode(node.node, node.pending, invalidHigh, node.low))
        );

        for (uint256 row = FIRST_PAGE; row < LAST_PAGE; ++row) {
            target.codec.canonicalImport(row, hex"00");
        }
        vm.expectRevert(ZZZRewardsCanonical.CanonicalState.selector);
        target.codec.canonicalImport(LAST_PAGE, hex"80");
        assertEq(source.codec.canonicalExport(LAST_PAGE), hex"00");
        target.codec.canonicalImport(LAST_PAGE, hex"00");
        target.codec.canonicalValidate();
    }

    function testSparseRoundTripPreservesWideCarryDirectCreditsAndClaims() external {
        Peer memory source = _peer(true);
        Peer memory target = _peer(false);
        vm.deal(address(this), 100);
        source.rewards.creditPool{value: 2}(11, address(0), 1, 1);
        vm.prank(ALICE);
        assertEq(source.rewards.claim(1, address(0)), 0);
        source.rewards.creditPool{value: 21}(11, address(0), 13, 8);
        source.rewards.convertedCredit{value: 5}(1, 3, 2);
        _start(source, target);

        vm.prank(address(source.codec));
        Records.CanonicalNode memory node = source.rewards.canonicalNode(512);
        assertTrue(node.high[2] != 0 && node.low[2] > type(uint128).max);
        uint256 expectedAlice = source.rewards.claimable(1, address(0));
        uint256 expectedBob = source.rewards.claimable(2, address(0));
        for (uint256 row = FIRST_PAGE; row <= LAST_PAGE; ++row) {
            target.codec.canonicalImport(row, source.codec.canonicalExport(row));
        }
        assertEq(target.rewards.rawTreeDigest(11), source.rewards.rawTreeDigest(11));
        assertEq(target.rewards.directLiabilities(address(0)), 5);
        assertEq(target.rewards.liabilities(address(0)), 28);

        source.codec.canonicalRelease(0, address(target.codec));
        target.codec.canonicalAccept(0, address(source.codec));
        target.codec.canonicalValidate();
        assertEq(address(target.rewards).balance, 28);
        target.access.setCanonicalState(0);
        vm.prank(ALICE);
        uint256 alicePaid = target.rewards.claim(1, address(0));
        vm.prank(BOB);
        uint256 bobPaid = target.rewards.claim(2, address(0));
        assertEq(alicePaid, expectedAlice);
        assertEq(bobPaid, expectedBob);
        assertEq(alicePaid + bobPaid, 28);
        assertEq(target.rewards.liabilities(address(0)), 0);
    }
}
