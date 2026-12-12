// SPDX-License-Identifier: MIT
pragma solidity 0.8.26;

import {Test} from "forge-std/Test.sol";
import {ZZZAccessController} from "../src/ZZZAccessController.sol";
import {ZZZProtocolPolicy} from "../src/ZZZProtocolPolicy.sol";
import {ZZZVault} from "../src/ZZZVault.sol";
import {ZZZNFT} from "../src/ZZZNFT.sol";
import {ZZZNFTMetadata} from "../src/ZZZNFTMetadata.sol";
import {ZZZSeaDropMint} from "../src/ZZZSeaDropMint.sol";
import {ZZZRewards} from "../src/ZZZRewards.sol";
import {ZZZMembership} from "../src/ZZZMembership.sol";
import {ZZZFeeController} from "../src/ZZZFeeController.sol";
import {ZZZCompounder} from "../src/ZZZCompounder.sol";
import {ZZZBuyback} from "../src/ZZZBuyback.sol";
import {ZZZRoyaltyRewards} from "../src/ZZZRoyaltyRewards.sol";
import {ZZZMigration} from "../src/ZZZMigration.sol";
import {ZZZMigrationBudget} from "../src/ZZZMigrationBudget.sol";
import {ZZZOracle} from "../src/ZZZOracle.sol";
import {ZZZCanonicalHandoff} from "../src/ZZZCanonicalHandoff.sol";
import {IZZZCanonicalModule} from "../src/interfaces/IZZZCanonical.sol";
import {IZZZSeaDrop, AllowListData, MintParams} from "../src/interfaces/IZZZSeaDrop.sol";
import {Ids, PoolConfig, PoolKey, Position, PositionStatus} from "../src/libraries/ZZZTypes.sol";
import {MockToken, MockFeed, MockPools} from "./mocks/Mocks.sol";
import {ZZZCanonicalLedger} from "../src/base/ZZZCanonicalLedger.sol";
import {CanonicalFixture} from "./helpers/CanonicalFixture.sol";
import {CanonicalNativeVenue} from "./helpers/CanonicalNativeVenue.sol";
import {DualOracleFixture} from "./helpers/DualOracleFixture.sol";
import {PortfolioFixture, NoHybridPolicyFixture} from "./helpers/PortfolioFixture.sol";
import {VerifiedSeaDropV1} from "./fixtures/VerifiedSeaDropV1.sol";

/// @dev Local testing only. Supply the live-state flags without invoking seal().
/// Only the inherited Access lifecycle operations are exercised after setup.
contract FixtureController is ZZZAccessController {
    constructor(address keeper, address guardian) ZZZAccessController(msg.sender, keeper, guardian) {}

    function exposeSyntheticLiveState() external {
        require(msg.sender == bootstrap && !isSealed);
        isSealed = true;
        bootstrap = address(0);
    }
}

contract FixtureRegistry is MockPools {
    address public immutable access;

    constructor(address controller) {
        access = controller;
    }
}

contract FixtureStrategy is NoHybridPolicyFixture {
    address public immutable access;

    constructor(address controller) {
        access = controller;
    }

    function target(bytes32) external pure returns (int24, int24, uint160) {
        return (-600, 600, uint160(1 << 96));
    }

    function validatePrice(bytes32) external pure returns (uint160) {
        return uint160(1 << 96);
    }

    function validateExitPrice(bytes32) external pure returns (uint160) {
        return uint160(1 << 96);
    }
}

/// @notice Only for the assembled fixed-artwork source capsule. The six canonical
/// books, both coordinators and SeaDrop runtime are real. This fixture uses
/// synthetic live flags, one synthetic LP leg, a zero-decimal mock token and
/// correlated feeds. No chain access, production price, gas or seal qualification.
contract FixedArtworkHandoffTest is Test {
    using DualOracleFixture for ZZZOracle;

    struct System {
        FixtureController access;
        ZZZProtocolPolicy policy;
        ZZZVault vault;
        ZZZNFT nft;
        ZZZSeaDropMint mint;
        ZZZRoyaltyRewards royalties;
        ZZZRewards rewards;
        ZZZMembership members;
        ZZZFeeController fees;
        ZZZMigration migration;
        FixtureRegistry pools;
        CanonicalNativeVenue venue;
        ZZZOracle oracle;
        ZZZCanonicalHandoff handoff;
    }

    struct Rights {
        uint256 first;
        uint256 second;
        uint256 dormant;
        uint256 firstLP;
        uint256 secondLP;
        uint256 firstRoyalty;
        uint256 secondRoyalty;
        uint256 firstTokenRoyalty;
        uint256 secondTokenRoyalty;
    }
    System private source;
    System private destination;
    Rights private expectedRights;
    MockToken private token;
    MockFeed private feed;
    IZZZSeaDrop private seaDrop;
    ZZZSeaDropMint.MintConfig private mintConfig;
    bytes32 private pool;
    uint256 private peakStepGas;
    uint256 private constant STEP_BUDGET = 12_000_000;
    uint256 private constant PRICE = 0.05 ether;
    address private constant TEAM = address(0x7EA0);
    MintParams private teamTerms;
    MintParams private allowlistTerms;
    bytes32 private teamLeaf;
    bytes32 private allowlistLeaf;
    address private constant ALICE = address(0xA11CE);
    address private constant BOB = address(0xB0B);
    address private constant KEEPER = address(0xBEEF);
    address private constant GUARDIAN = address(0x600D);
    address private constant CREATOR = address(0xCAFE);
    address private constant PLATFORM = address(0xFEE);
    bytes32 private constant REVIEW = keccak256("TEST ONLY V12 SeaDrop handoff");

    function setUp() public {
        vm.chainId(4663);
        vm.warp(1_000_000);
        seaDrop = IZZZSeaDrop(VerifiedSeaDropV1.install(vm));
        token = new MockToken(0);
        feed = new MockFeed(8, 1e8);
        mintConfig.teamAllocation = 20;
        mintConfig.allowlistAllocation = 500;
        mintConfig.publicWalletLimit = 10;
        mintConfig.feeBps = 1000;
        mintConfig.maxBatch = 10;
        mintConfig.teamStart = uint48(block.timestamp);
        mintConfig.teamEnd = mintConfig.teamStart + 100;
        mintConfig.allowlistStart = mintConfig.teamEnd + 1;
        mintConfig.allowlistEnd = mintConfig.allowlistStart + 100;
        mintConfig.publicStart = mintConfig.allowlistEnd + 1;
        mintConfig.publicEnd = mintConfig.publicStart + 100;
        mintConfig.feeRecipient = PLATFORM;
        mintConfig.allowedPayersHash = keccak256(abi.encode(new address[](0)));
        teamTerms = MintParams(0, 20, mintConfig.teamStart, mintConfig.teamEnd, 1, 20, 0, true);
        allowlistTerms = MintParams(PRICE, 1, mintConfig.allowlistStart, mintConfig.allowlistEnd, 2, 520, 1000, true);
        teamLeaf = keccak256(abi.encode(TEAM, teamTerms));
        allowlistLeaf = keccak256(abi.encode(ALICE, allowlistTerms));
        mintConfig.merkleRoot = teamLeaf < allowlistLeaf
            ? keccak256(abi.encodePacked(teamLeaf, allowlistLeaf))
            : keccak256(abi.encodePacked(allowlistLeaf, teamLeaf));
        source = _deploy(true);
        source.access.exposeSyntheticLiveState();
        vm.deal(ALICE, 10 ether);
        vm.deal(BOB, 10 ether);
        vm.deal(address(this), 10 ether);
        token.mint(ALICE, 1_000_000);
        vm.prank(ALICE);
        token.approve(address(source.vault), 10_000);
    }

    function _deploy(bool original) private returns (System memory s) {
        s.access = new FixtureController(KEEPER, GUARDIAN);
        s.policy = new ZZZProtocolPolicy(address(s.access), CREATOR);
        s.access.bindProtocolPolicy(address(s.policy));
        s.pools = new FixtureRegistry(address(s.access));
        s.venue = new CanonicalNativeVenue(address(s.access), address(token), address(0));
        vm.deal(address(s.venue), 1 ether);
        s.vault = new ZZZVault(address(s.access), block.chainid, address(new ZZZMigrationBudget(address(s.access))));
        s.nft = new ZZZNFT(
            address(s.access), "ipfs://TEST-ONLY-FULL-HANDOFF/", address(new ZZZNFTMetadata(address(s.access)))
        );
        s.royalties = s.nft.royaltyRewards();
        s.rewards = new ZZZRewards(address(s.access));
        s.members = new ZZZMembership(address(s.access));
        s.fees = new ZZZFeeController(address(s.access));
        s.migration = new ZZZMigration(address(s.access));
        s.oracle = new ZZZOracle(address(s.access), address(0));
        s.access.bind(Ids.VAULT, address(s.vault));
        s.access.bind(Ids.NFT, address(s.nft));
        s.access.bind(Ids.LIQUIDITY, address(s.venue));
        s.access.bind(Ids.REWARDS, address(s.rewards));
        s.access.bind(Ids.MEMBERSHIP, address(s.members));
        s.access.bind(Ids.FEES, address(s.fees));
        s.access.bind(Ids.STRATEGY, address(new FixtureStrategy(address(s.access))));
        s.access.bind(Ids.COMPOUNDER, address(new ZZZCompounder(address(s.access))));
        s.access.bind(Ids.BUYBACK, address(new ZZZBuyback(address(s.access), address(token), 1e30)));
        s.access.bind(Ids.MIGRATION, address(s.migration));
        s.access.bind(Ids.ORACLE, address(s.oracle));
        s.access.bind(Ids.POOLS, address(s.pools));
        s.oracle.setTestFeed(address(0), address(feed), 3600);
        s.oracle.setTestFeed(address(token), address(feed), 3600);
        s.pools.setFixedZZZ(address(token));
        s.rewards.addAsset(address(token));
        s.migration.configureZZZ(address(token), address(token).codehash, REVIEW);
        s.nft.addRoyaltyAsset(address(token));

        PoolConfig memory c;
        c.key = PoolKey(address(0), address(token), 3000, 60, address(0));
        c.operationsEnabled = true;
        c.depositsEnabled = true;
        c.minDepositUSD = 1e18;
        c.maxPositionUSD = 1e30;
        c.maxSlippageBps = 100;
        pool = keccak256(abi.encode(c.key));
        s.pools.set(pool, c);
        s.mint = new ZZZSeaDropMint(address(s.access), address(s.nft), address(seaDrop), address(seaDrop).codehash);
        s.nft.setSeaDropMint(address(s.mint));
        s.mint.configure(mintConfig, uint128(PRICE), REVIEW);
        // An importer prepared after sale cannot set a past end. The royalty
        // header must import the original deadline, never a new future window.
        if (original) s.nft.setMintEnd(mintConfig.publicEnd);
        s.nft.updatePublicDrop(address(seaDrop), s.mint.expectedPublicDrop());
        s.nft
            .updateAllowList(
                address(seaDrop), AllowListData(mintConfig.merkleRoot, new string[](0), "ipfs://TEST-ONLY/")
            );
        s.nft.updateCreatorPayoutAddress(address(seaDrop), CREATOR);
        s.nft.updateAllowedFeeRecipient(address(seaDrop), PLATFORM, true);
        CanonicalFixture.bind(address(s.access));
        s.handoff = ZZZCanonicalHandoff(s.access.canonicalHandoff());
        assertEq(s.handoff.SCHEMA(), keccak256("ZZZ_CANONICAL_SAME_CHAIN_EXACT_LP_SEADROP_FIXED_ART_V12"));
    }

    function _fresh() private {
        feed.set(1e8, block.timestamp, block.timestamp);
    }

    function _cool(System memory s) private {
        bytes32[16] memory ids = [
            Ids.VAULT,
            Ids.NFT,
            Ids.LIQUIDITY,
            Ids.REWARDS,
            Ids.MEMBERSHIP,
            Ids.FEES,
            Ids.STRATEGY,
            Ids.COMPOUNDER,
            Ids.BUYBACK,
            Ids.MIGRATION,
            Ids.ORACLE,
            Ids.POOLS,
            Ids.CANONICAL,
            Ids.NFT_CANONICAL,
            Ids.VAULT_CANONICAL,
            Ids.FEES_CANONICAL
        ];
        address royalties = address(s.royalties);
        address mint = address(s.mint);
        address rewardCanonical = s.rewards.canonicalModule();
        for (uint256 i; i < ids.length; ++i) {
            vm.cool(s.access.module(ids[i]));
        }
        vm.cool(royalties);
        vm.cool(mint);
        vm.cool(rewardCanonical);
        vm.cool(address(s.policy));
        vm.cool(address(s.access));
        vm.cool(address(token));
        vm.cool(address(feed));
    }

    function _measure(uint256 started) private {
        uint256 used = started - gasleft();
        assertLt(used, STEP_BUDGET, "step exceeds unchanged 12M local budget");
        if (used > peakStepGas) peakStepGas = used;
    }

    function _govern(address target, bytes memory data) private {
        _fresh();
        _cool(source);
        _cool(destination);
        uint256 started = gasleft();
        (bool ok, bytes memory result) = target.call(data);
        if (!ok) assembly ("memory-safe") { revert(add(result, 32), mload(result)) }
        _measure(started);
    }

    function _seed() private {
        Rights storage r = expectedRights;
        assertEq(address(source.nft.seaDropMint()), address(source.mint));
        bytes32[] memory proof = new bytes32[](1);
        proof[0] = allowlistLeaf;
        vm.prank(TEAM);
        seaDrop.mintAllowList(address(source.nft), PLATFORM, address(0), 1, teamTerms, proof);
        vm.warp(mintConfig.allowlistStart);
        proof[0] = teamLeaf;
        vm.prank(ALICE);
        seaDrop.mintAllowList{value: PRICE}(address(source.nft), PLATFORM, address(0), 1, allowlistTerms, proof);
        vm.warp(mintConfig.publicStart);
        vm.prank(ALICE);
        seaDrop.mintPublic{value: PRICE}(address(source.nft), PLATFORM, address(0), 1);
        assertEq(CREATOR.balance, 0.09 ether);
        assertEq(PLATFORM.balance, 0.01 ether);
        r.first = source.nft.tokenAtOrdinal(1);
        r.second = source.nft.tokenAtOrdinal(2);
        r.dormant = source.nft.tokenAtOrdinal(3);
        vm.prank(TEAM);
        source.nft.transferFrom(TEAM, ALICE, r.first);
        assertEq(source.nft.rarityOf(r.first), 1);
        assertEq(source.nft.rarityOf(r.second), 0);
        _fresh();
        vm.prank(ALICE);
        source.vault.activate{value: 1000}(r.first, pool, 1000, 1000, 1, block.timestamp + 100);
        _fresh();
        vm.prank(ALICE);
        source.vault.activate{value: 500}(r.second, pool, 500, 500, 1, block.timestamp + 100);
        source.venue.setFees(2000, 0);
        uint256 bucket = source.vault.nftBucket(r.first);
        vm.prank(KEEPER);
        source.vault.collectFees(bucket, block.timestamp + 100);
        token.mint(address(source.royalties), 101);
        (bool funded,) = address(source.royalties).call{value: 1 ether + 3}("");
        assertTrue(funded);
        assertEq(source.royalties.totalWeight(), 3);
        vm.prank(ALICE);
        source.nft.transferFrom(ALICE, BOB, r.second);
        vm.warp(uint256(mintConfig.publicEnd) + 3599);
        _fresh();
        destination = _deploy(false);
        assertEq(destination.royalties.mintEnd(), 0);
        destination.handoff.prepareImport(address(source.access));
        destination.access.exposeSyntheticLiveState();
        _parkAndCheckCutoff(r.first);
        r.firstLP = source.rewards.claimable(r.first, address(0));
        r.secondLP = source.rewards.claimable(r.second, address(0));
        r.firstRoyalty = source.royalties.claimable(r.first, address(0));
        r.secondRoyalty = source.royalties.claimable(r.second, address(0));
        r.firstTokenRoyalty = source.royalties.claimable(r.first, address(token));
        r.secondTokenRoyalty = source.royalties.claimable(r.second, address(token));
        assertGt(r.firstLP, 0);
        assertGt(r.secondLP, 0);
        assertEq(r.firstLP + r.secondLP, 1800);
        assertGt(r.firstRoyalty, 0);
        assertGt(r.secondRoyalty, 0);
        assertEq(r.firstRoyalty + r.secondRoyalty, 1 ether + 3);
        assertEq(r.firstTokenRoyalty + r.secondTokenRoyalty, 101);
        assertEq(source.rewards.claimable(r.dormant, address(0)), 0);
        assertEq(source.royalties.claimable(r.dormant, address(0)), 0);
        assertEq(source.royalties.weightOf(r.dormant), 0);
        assertEq(source.mint.lifetimeMinted(ALICE), 2);
        assertEq(source.mint.lifetimeMinted(BOB), 0);
    }

    function _parkAndCheckCutoff(uint256 first) private {
        ZZZAccessController.PreparationNotice memory notice = ZZZAccessController.PreparationNotice(
            block.chainid, address(destination.access), destination.handoff.deploymentCommitment(), REVIEW
        );
        _govern(address(source.access), abi.encodeCall(source.access.startPreparation, (notice)));
        vm.prank(GUARDIAN);
        source.access.setPaused(true);
        uint256 bucket = source.vault.nftBucket(first);
        Position memory p = source.vault.group(bucket);
        ZZZMigration.ParkingRequest memory request = ZZZMigration.ParkingRequest(
            bucket,
            p.poolId,
            p.lpTokenId,
            source.vault.bucketTotalShares(bucket),
            p.depositUSD,
            source.migration.custodyEpoch(bucket),
            source.migration.parkingNonce(bucket),
            address(0),
            address(token),
            1,
            1,
            block.timestamp + 100,
            REVIEW,
            PortfolioFixture.executionHash(address(source.venue), p.lpTokenId)
        );
        _govern(address(source.migration), abi.encodeCall(source.migration.park, (request)));
        assertEq(uint8(source.vault.group(bucket).status), uint8(PositionStatus.Parked));
        // A live opening cohort cannot be flattened, even if all LP is parked.
        assertFalse(source.royalties.royaltiesOpen());
        _expectFreezeRefusal();
        vm.warp(uint256(mintConfig.publicEnd) + 3600);
        assertTrue(source.royalties.royaltiesOpen());
        _expectFreezeRefusal();
        vm.expectEmit(false, false, false, true, address(source.royalties));
        emit ZZZRoyaltyRewards.RoyaltyOpeningFinalized(block.timestamp, 2, 3);
        source.royalties.sync(address(0));
        // Opening the cohort alone is insufficient. Every admitted asset's
        // initial allocation must have completed before the snapshot.
        _expectFreezeRefusal();
        source.royalties.syncAll();
    }

    function _expectFreezeRefusal() private {
        vm.expectRevert(ZZZCanonicalLedger.CanonicalState.selector);
        source.handoff.freeze();
        assertEq(source.access.canonicalState(), 0);
        assertEq(source.handoff.handoffId(), bytes32(0));
        assertEq(destination.handoff.handoffId(), bytes32(0));
        assertTrue(source.access.preparationActive());
    }

    function _freezeAndSettle() private {
        _govern(address(source.handoff), abi.encodeCall(source.handoff.freeze, ()));
        assertEq(source.handoff.recordCount(0), 4);
        for (uint8 slot; slot < 6; ++slot) {
            _cool(source);
            _cool(destination);
            uint256 started = gasleft();
            source.handoff.settle(slot);
            _measure(started);
        }
        assertEq(source.access.canonicalState(), 1);
        assertEq(destination.access.canonicalState(), 2);
    }

    function _exportImportFund() private {
        for (uint8 slot; slot < 6; ++slot) {
            uint256 count = source.handoff.recordCount(slot);
            for (uint256 offset; offset < count; offset += 8) {
                vm.resetGasMetering();
                this.exportOneBatch(slot, count - offset > 8 ? 8 : count - offset);
            }
        }
        assertNotEq(source.handoff.stateRoot(), bytes32(0));
        // A substituted row must fail before changing the importer cursor.
        bytes[] memory bad = new bytes[](1);
        bad[0] = abi.encode("unreviewed header");
        vm.expectRevert(ZZZCanonicalHandoff.InvalidRecord.selector);
        destination.handoff.importRows(0, bad);
        assertEq(destination.handoff.importCursor(0), 0);
        for (uint8 slot; slot < 6; ++slot) {
            uint256 count = source.handoff.recordCount(slot);
            for (uint256 offset; offset < count; offset += 8) {
                vm.resetGasMetering();
                this.importOneBatch(slot, offset, count - offset > 8 ? 8 : count - offset);
            }
        }
        _cool(source);
        _cool(destination);
        uint256 completion = gasleft();
        destination.handoff.completeImport();
        _measure(completion);
        assertEq(destination.handoff.stateRoot(), source.handoff.stateRoot());
        vm.expectRevert(ZZZCanonicalHandoff.InvalidBacking.selector);
        source.handoff.commit();
        for (uint8 slot; slot < 6; ++slot) {
            for (uint256 index; index < source.handoff.assetCount(slot); ++index) {
                _cool(source);
                _cool(destination);
                uint256 started = gasleft();
                source.handoff.fund(slot, index);
                _measure(started);
            }
        }
        assertTrue(source.handoff.funded(3, 0));
        assertEq(address(source.rewards).balance, 0);
        assertGt(address(destination.rewards).balance, 0);
        assertGt(address(destination.royalties).balance, 0);
    }

    /// @dev TEST ONLY transaction-frame boundaries. Retaining every ABI buffer
    /// for thousands of rows in one caller frame exhausts the harness memory,
    /// whereas real batches run as separate transactions. Reset metering only
    /// between operations; each real call still has its unchanged 12M check.
    function exportOneBatch(uint8 slot, uint256 count) external {
        require(msg.sender == address(this));
        _cool(source);
        _cool(destination);
        uint256 started = gasleft();
        source.handoff.exportRows(slot, count);
        _measure(started);
    }

    function importOneBatch(uint8 slot, uint256 offset, uint256 length) external {
        require(msg.sender == address(this));
        IZZZCanonicalModule module = IZZZCanonicalModule(source.handoff.moduleAt(slot));
        bytes[] memory rows = new bytes[](length);
        for (uint256 i; i < length; ++i) {
            rows[i] = module.canonicalExport(offset + i);
        }
        _cool(source);
        _cool(destination);
        uint256 started = gasleft();
        destination.handoff.importRows(slot, rows);
        _measure(started);
    }

    function _assertRights(System memory active, System memory inert) private {
        Rights memory r = expectedRights;
        assertEq(active.nft.mintedCount(), 3);
        assertEq(active.vault.sequence(), 3);
        assertEq(active.mint.totalMinted(), 3);
        assertEq(active.mint.lifetimeMinted(ALICE), 2);
        assertEq(active.mint.lifetimeMinted(TEAM), 1);
        assertEq(active.mint.lifetimeMinted(BOB), 0);
        assertEq(active.mint.allowlistMinted(ALICE), 1);
        assertEq(active.mint.allowlistMinted(BOB), 0);
        assertEq(active.royalties.mintEnd(), mintConfig.publicEnd);
        assertTrue(active.royalties.royaltiesOpen());
        assertEq(active.royalties.totalWeight(), 3);
        assertEq(active.nft.artworkOrderHash(), 0x971234fbc413a456b1c55820f805b7e4026206930c37c8bc7ef10a89353f3646);
        for (uint8 row = 1; row <= 3; row++) {
            uint256 id = uint256(keccak256(abi.encode(block.chainid, address(source.vault), uint256(row))));
            address original = row == 1 ? TEAM : ALICE;
            assertEq(active.nft.tokenAtOrdinal(row), id);
            assertEq(active.nft.mintOrdinalOf(id), row);
            assertEq(active.nft.ownerOf(id), row == 2 ? BOB : ALICE);
            assertEq(active.nft.originalMintRecipient(id), original);
            assertEq(active.mint.originalMintRecipient(row), original);
            assertEq(active.mint.phaseMinted(row), 1);
            assertEq(active.nft.mintStageOf(id), row);
            assertTrue(active.nft.traitsReady(id));
            (uint8 rarity, uint8 palette, uint8 pattern, uint8 color) = source.nft.artworkAtOrdinal(row);
            assertEq(active.nft.rarityOf(id), rarity);
            assertEq(active.nft.paletteOf(id), palette);
            assertEq(active.nft.patternOf(id), pattern);
            assertEq(active.nft.colorOf(id), color);
            assertEq(active.royalties.weightOf(id), row == 3 ? 0 : uint256(rarity) + 1);
            // Both assets are marked $1 here. Each raw mock ZZZ is one token
            // while one wei of native principal contributes one USD18 unit.
            // With a 1:1 NAV/share and no fees during entry, these fixed values
            // check both branches independently of the source after cutover.
            uint256 raw = row == 1 ? 1000 : row == 2 ? 500 : 0;
            uint256 expected = raw * (1e18 + 1);
            assertEq(active.vault.sharesOf(id), expected);
            assertEq(active.vault.contributionUSD(id), expected);
            assertEq(
                uint8(active.vault.nftStatus(id)), uint8(row == 3 ? PositionStatus.Dormant : PositionStatus.Parked)
            );
        }
        assertEq(active.nft.tokenAtOrdinal(4), 0);
        assertEq(
            active.vault.canonicalModule().mintIdentity(4),
            uint256(keccak256(abi.encode(block.chainid, address(source.vault), uint256(4))))
        );
        assertEq(active.mint.currentPhase(), 0);
        // The next ordinal remains unused. Import cannot reopen the expired
        // sale, whether or not its original supply was fully minted.
        vm.expectRevert(ZZZRoyaltyRewards.InvalidState.selector);
        active.nft.setMintEnd(uint64(block.timestamp + 1 days));
        vm.prank(ALICE);
        vm.expectRevert();
        seaDrop.mintPublic{value: PRICE}(address(active.nft), PLATFORM, address(0), 1);
        assertEq(active.vault.sequence(), 3);
        assertEq(active.nft.tokenAtOrdinal(4), 0);
        assertEq(active.rewards.claimable(r.dormant, address(0)), 0);
        assertEq(active.royalties.claimable(r.dormant, address(token)), 0);
        assertEq(active.rewards.claimable(r.first, address(0)), r.firstLP);
        assertEq(active.royalties.claimable(r.first, address(0)), r.firstRoyalty);
        assertEq(active.royalties.claimable(r.first, address(token)), r.firstTokenRoyalty);
        assertEq(active.rewards.claimable(r.second, address(0)), r.secondLP);
        assertEq(active.royalties.claimable(r.second, address(0)), r.secondRoyalty);
        assertEq(active.royalties.claimable(r.second, address(token)), r.secondTokenRoyalty);
        assertEq(active.vault.totalIdle(address(token)), 1500);
        assertEq(active.vault.totalIdle(address(0)), 1500);
        assertEq(token.balanceOf(address(active.vault)), 1500);
        assertEq(address(active.vault).balance, 1500);
        uint256 bucket = active.vault.nftBucket(r.first);
        assertGt(bucket, 0);
        assertEq(active.vault.nftBucket(r.second), bucket);
        assertEq(active.vault.bucketTotalShares(bucket), 1500 * (1e18 + 1));
        assertEq(active.fees.compoundBalance(bucket, address(0)), 100);
        assertEq(active.fees.buybackBalance(address(0)), 100);
        assertEq(address(active.fees).balance, 200);
        assertEq(address(inert.fees).balance, 0);
        assertEq(address(inert.rewards).balance, 0);
        assertEq(address(inert.vault).balance + token.balanceOf(address(inert.vault)), 0);
        assertEq(address(inert.royalties).balance + token.balanceOf(address(inert.royalties)), 0);
        vm.prank(BOB);
        vm.expectRevert();
        inert.rewards.claim(r.second, address(0));
        vm.prank(BOB);
        vm.expectRevert();
        inert.royalties.claim(r.second, address(0));
        vm.prank(ALICE);
        vm.expectRevert();
        active.rewards.claim(r.second, address(0));
        vm.prank(ALICE);
        vm.expectRevert();
        active.royalties.claim(r.second, address(0));
        uint256 beforeETH = BOB.balance;
        uint256 beforeToken = token.balanceOf(BOB);
        vm.startPrank(BOB);
        assertEq(active.rewards.claim(r.second, address(0)), r.secondLP);
        assertEq(active.royalties.claim(r.second, address(0)), r.secondRoyalty);
        assertEq(active.royalties.claim(r.second, address(token)), r.secondTokenRoyalty);
        vm.stopPrank();
        assertEq(BOB.balance, beforeETH + r.secondLP + r.secondRoyalty);
        assertEq(token.balanceOf(BOB), beforeToken + r.secondTokenRoyalty);
        assertEq(active.rewards.claimable(r.second, address(0)), 0);
        assertEq(active.royalties.claimable(r.second, address(0)), 0);
        assertEq(active.royalties.claimable(r.second, address(token)), 0);
        assertEq(address(active.royalties).balance, r.firstRoyalty);
        assertEq(token.balanceOf(address(active.royalties)), r.firstTokenRoyalty);
        assertEq(address(active.rewards).balance, r.firstLP);
    }

    function testV12CommitPreservesTraitsOriginalBuyersClosedSaleAndFundedRights() public {
        _seed();
        _freezeAndSettle();
        _exportImportFund();
        _govern(address(source.handoff), abi.encodeCall(source.handoff.commit, ()));
        assertEq(source.access.canonicalState(), 3);
        assertEq(destination.access.canonicalState(), 0);
        (address controller, address successor) = source.nft.canonicalSuccessor();
        assertEq(controller, address(destination.access));
        assertEq(successor, address(destination.nft));
        _assertRights(destination, source);
        // Subsequent marketplace receipts to the retired address must still
        // reach the canonical owners, with no change to the original token book.
        token.mint(address(source.royalties), 3);
        assertEq(source.royalties.forwardLate(address(token)), 3);
        destination.royalties.sync(address(token));
        assertEq(destination.royalties.claimable(expectedRights.second, address(token)), 1);
        assertEq(
            destination.royalties.claimable(expectedRights.first, address(token)), expectedRights.firstTokenRoyalty + 2
        );
        emit log_named_uint("V12 commit peak bounded coordinator/parking step (local)", peakStepGas);
    }

    function testV12FundedAbortPreservesTraitsOriginalBuyersClosedSaleAndFundedRights() public {
        _seed();
        _freezeAndSettle();
        _exportImportFund();
        _govern(address(source.handoff), abi.encodeCall(source.handoff.abort, ()));
        vm.expectRevert(ZZZCanonicalHandoff.InvalidBacking.selector);
        source.handoff.finishAbort();
        for (uint8 slot; slot < 6; ++slot) {
            for (uint256 index; index < source.handoff.assetCount(slot); ++index) {
                _cool(source);
                _cool(destination);
                uint256 started = gasleft();
                source.handoff.returnFunds(slot, index);
                _measure(started);
                assertTrue(source.handoff.returned(slot, index));
            }
        }
        _govern(address(source.handoff), abi.encodeCall(source.handoff.finishAbort, ()));
        assertEq(source.access.canonicalState(), 0);
        assertEq(destination.access.canonicalState(), 4);
        assertTrue(source.access.paused());
        source.access.setPaused(false);
        _assertRights(source, destination);
        vm.expectRevert(ZZZCanonicalHandoff.InvalidState.selector);
        destination.handoff.completeImport();
        emit log_named_uint("V12 funded abort peak bounded coordinator/parking step (local)", peakStepGas);
    }
}
