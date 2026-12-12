// SPDX-License-Identifier: MIT
pragma solidity 0.8.26;

import {Test} from "forge-std/Test.sol";
import {ZZZAccessController} from "../src/ZZZAccessController.sol";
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
import {IZZZSeaDrop, AllowListData} from "../src/interfaces/IZZZSeaDrop.sol";
import {Ids, PoolConfig, PoolKey, Position, PositionStatus} from "../src/libraries/ZZZTypes.sol";
import {MockToken, MockFeed} from "./mocks/Mocks.sol";
import {MockVRF} from "./mocks/MockVRF.sol";
import {ProtocolPolicyFixture} from "./helpers/ProtocolPolicyFixture.sol";
import {CanonicalFixture} from "./helpers/CanonicalFixture.sol";
import {CanonicalNativeVenue} from "./helpers/CanonicalNativeVenue.sol";
import {PreparationPools, PreparationPolicy} from "./helpers/CanonicalPreparationFixtures.sol";
import {DualOracleFixture} from "./helpers/DualOracleFixture.sol";
import {PortfolioFixture} from "./helpers/PortfolioFixture.sol";
import {VerifiedSeaDropV1} from "./fixtures/VerifiedSeaDropV1.sol";

/// @dev Fixture-only admission of physically funded same-NFT native credits.
contract CompactE18CreditSource is ZZZRewards {
    constructor(address controller) ZZZRewards(controller) {}

    function fundNativeDirect(uint256 id, uint256 individual, uint256 collective) external payable {
        require(msg.value == individual + collective && rewardBucket[id] != 0);
        directIndividual[id][address(0)] += individual;
        directCollective[id][address(0)] += collective;
        directLiabilities[address(0)] += msg.value;
        liabilities[address(0)] += msg.value;
    }
}

/// @dev Actual six domains and coordinators with a deterministic venue, token,
/// feeds, VRF and a test-only source funding seam. Gas values are EVM call-frame measurements.
contract CompactE18HandoffTest is Test {
    using DualOracleFixture for ZZZOracle;

    struct Peer {
        ZZZAccessController access;
        ZZZVault vault;
        ZZZNFT nft;
        ZZZNFTMetadata metadata;
        ZZZSeaDropMint mint;
        ZZZRoyaltyRewards royalties;
        ZZZRewards rewards;
        ZZZMembership members;
        ZZZFeeController fees;
        ZZZMigration migration;
        CanonicalNativeVenue venue;
        ZZZOracle oracle;
        MockVRF vrf;
        ZZZCanonicalHandoff handoff;
    }

    struct Gas { uint256 calls; uint256 sum; uint256 peak; }
    Peer private source;
    Peer private target;
    MockToken private token;
    MockFeed private feed;
    IZZZSeaDrop private seaDrop;
    ZZZSeaDropMint.MintConfig private sale;
    bytes32 private pool;
    uint256 private bucket;
    uint256 private claimId;
    uint256 private claimLP;
    uint256 private claimRoyalty;
    bytes32 private exactRights;
    bytes32 private exactBacking;
    bytes32 private exactArtwork;
    uint256 private populatedNodes;
    uint256 private highWords;
    uint256 private lowWords;
    Gas[5] private gasByStage;

    uint256 private constant PRICE = 0.05 ether;
    uint256 private constant PAGE_BUDGET = 24_000_000;
    address private constant ALICE = address(0xA11CE);
    address private constant BOB = address(0xB0B);
    address private constant KEEPER = address(0xBEEF);
    address private constant GUARDIAN = address(0x600D);
    address private constant CREATOR = address(0xCAFE);
    address private constant PLATFORM = address(0xFEE);
    bytes32 private constant REVIEW = keccak256("TEST ONLY compact E18 SeaDrop handoff");

    function setUp() public {
        vm.chainId(4663);vm.warp(1_000_000);
        seaDrop=IZZZSeaDrop(VerifiedSeaDropV1.install(vm));
        token=new MockToken(0);feed=new MockFeed(8,1e8);
        // Public-only is an explicit supported configuration. Other phase
        // quotas/proofs are exercised by the separate actual issuance suites.
        sale.publicWalletLimit=1000;sale.feeBps=1000;sale.maxBatch=10;
        sale.teamStart=uint48(block.timestamp-4);sale.teamEnd=uint48(block.timestamp-3);
        sale.allowlistStart=uint48(block.timestamp-2);sale.allowlistEnd=uint48(block.timestamp-1);
        sale.publicStart=uint48(block.timestamp);sale.publicEnd=uint48(block.timestamp+100);
        sale.feeRecipient=PLATFORM;
        sale.allowedPayersHash=keccak256(abi.encode(new address[](0)));
        source=_deploy(true);target=_deploy(false);
        target.handoff.prepareImport(address(source.access));target.access.seal();
        vm.deal(ALICE,100 ether);vm.deal(BOB,10 ether);vm.deal(address(this),10 ether);
        token.mint(ALICE,2_000_000);
        vm.prank(ALICE);token.approve(address(source.vault),2_000_000);
    }

    function _deploy(bool sealNow) private returns(Peer memory s) {
        s.access=new ZZZAccessController(address(this),KEEPER,GUARDIAN);
        ProtocolPolicyFixture.bind(address(s.access),CREATOR);
        PreparationPools pools=new PreparationPools(address(s.access));
        s.venue=new CanonicalNativeVenue(address(s.access),address(token),address(0));
        vm.deal(address(s.venue),1 ether);
        s.vault=new ZZZVault(address(s.access),block.chainid,address(new ZZZMigrationBudget(address(s.access))));
        s.metadata=new ZZZNFTMetadata(address(s.access));
        s.nft=new ZZZNFT(address(s.access),"ipfs://TEST-ONLY-COMPACT-E18/",address(s.metadata));
        s.royalties=s.nft.royaltyRewards();
        s.rewards=sealNow ? new CompactE18CreditSource(address(s.access)) : new ZZZRewards(address(s.access));s.members=new ZZZMembership(address(s.access));
        s.fees=new ZZZFeeController(address(s.access));s.migration=new ZZZMigration(address(s.access));
        s.oracle=new ZZZOracle(address(s.access),address(0));
        s.access.bind(Ids.VAULT,address(s.vault));s.access.bind(Ids.NFT,address(s.nft));
        s.access.bind(Ids.LIQUIDITY,address(s.venue));s.access.bind(Ids.REWARDS,address(s.rewards));
        s.access.bind(Ids.MEMBERSHIP,address(s.members));s.access.bind(Ids.FEES,address(s.fees));
        s.access.bind(Ids.STRATEGY,address(new PreparationPolicy(address(s.access))));
        s.access.bind(Ids.COMPOUNDER,address(new ZZZCompounder(address(s.access))));
        s.access.bind(Ids.BUYBACK,address(new ZZZBuyback(address(s.access),address(token),1e30)));
        s.access.bind(Ids.MIGRATION,address(s.migration));s.access.bind(Ids.ORACLE,address(s.oracle));
        s.access.bind(Ids.POOLS,address(pools));
        s.oracle.setTestFeed(address(0),address(feed),3600);
        s.oracle.setTestFeed(address(token),address(feed),3600);
        pools.setTestZZZIdentity(address(token));s.rewards.addAsset(address(token));
        s.migration.configureZZZ(address(token),address(token).codehash,REVIEW);
        s.nft.addRoyaltyAsset(address(token));
        s.vrf=new MockVRF();
        ProtocolPolicyFixture.randomness(address(s.access),address(s.vrf),bytes32(uint256(1)),1,3,500000,false);
        PoolConfig memory c;c.key=PoolKey(address(0),address(token),3000,60,address(0));
        c.operationsEnabled=true;c.depositsEnabled=true;c.minDepositUSD=1e18;
        c.maxPositionUSD=1e30;c.maxSlippageBps=100;
        pool=keccak256(abi.encode(c.key));pools.set(pool,c);
        s.mint=new ZZZSeaDropMint(address(s.access),address(s.nft),address(seaDrop),address(seaDrop).codehash);
        s.nft.setSeaDropMint(address(s.mint));s.mint.configure(sale,uint128(PRICE),REVIEW);
        s.nft.setMintEnd(sale.publicEnd);
        s.nft.updatePublicDrop(address(seaDrop),s.mint.expectedPublicDrop());
        s.nft.updateAllowList(address(seaDrop),AllowListData(bytes32(0),new string[](0),"ipfs://TEST-ONLY-PUBLIC/"));
        s.nft.updateCreatorPayoutAddress(address(seaDrop),CREATOR);
        s.nft.updateAllowedFeeRecipient(address(seaDrop),PLATFORM,true);
        CanonicalFixture.bind(address(s.access));
        s.handoff=ZZZCanonicalHandoff(s.access.canonicalHandoff());
        assertEq(s.handoff.SCHEMA(),keccak256("ZZZ_CANONICAL_SAME_CHAIN_EXACT_LP_SEADROP_V11"));
        if(sealNow)s.access.seal();
    }

    function _mint(uint256 count) private {
        for (uint256 offset; offset < count; offset += 10) {
            uint256 quantity = count - offset > 10 ? 10 : count - offset;
            vm.prank(ALICE);
            seaDrop.mintPublic{value: quantity * PRICE}(address(source.nft), PLATFORM, address(0), quantity);
        }
        for (uint256 ordinal = source.nft.nextToFinalize(); ordinal <= source.nft.mintedCount(); ++ordinal) {
            uint256 id = source.nft.tokenAtOrdinal(ordinal);
            source.vrf.fulfill(source.nft.requestOf(id), ordinal * 157, ordinal * 139 + 72);
            source.nft.finalizeTraits(id);
        }
    }

    function _fees(uint256 nativeAmount, uint256 zzzAmount) private {
        source.venue.setFees(nativeAmount, zzzAmount);
        vm.prank(KEEPER);
        source.vault.collectFees(bucket, block.timestamp + 100);
    }

    function _seedEconomy(uint256 count, bool dense) private {
        uint256 active = dense ? count : 2;
        feed.set(1e8, block.timestamp, block.timestamp);
        for (uint256 ordinal = 1; ordinal <= active; ++ordinal) {
            uint256 id = source.nft.tokenAtOrdinal(ordinal);
            uint256 amount = 100 + ordinal;
            vm.prank(ALICE);
            source.vault.activate{value: amount}(id, pool, amount, amount, 1, block.timestamp + 100);
        }
        bucket = source.vault.nftBucket(source.nft.tokenAtOrdinal(1));
        _fees(10_000_003, 11_000_007);
        if (dense) {
            // Genuine alternate-ordinal claims populate both asset books.
            for (uint256 ordinal = 1; ordinal <= count; ordinal += 2) {
                uint256 id = source.nft.tokenAtOrdinal(ordinal);
                vm.prank(ALICE);
                source.rewards.claim(id, address(0));
                vm.prank(ALICE);
                source.rewards.claim(id, address(token));
            }
            for (uint256 ordinal = 2; ordinal <= count; ordinal += 2) {
                CompactE18CreditSource(payable(address(source.rewards))).fundNativeDirect{value: 6}(
                    source.nft.tokenAtOrdinal(ordinal), 4, 2
                );
            }
            _fees(12_000_011, 13_000_017);
            assertGt(source.rewards.directLiabilities(address(0)), 0);
        }
        claimId = source.nft.tokenAtOrdinal(2);
        vm.prank(ALICE);
        source.nft.transferFrom(ALICE, BOB, claimId);
        token.mint(address(source.royalties), 11_000_019);
        (bool funded,) = address(source.royalties).call{value: 1 ether + 3}("");
        assertTrue(funded);
        vm.warp(uint256(sale.publicEnd) + 3601);
        source.royalties.syncAll();
        assertTrue(source.royalties.royaltiesOpen());
        assertEq(source.members.totalEligible(), active);
    }

    function _freeze() private {
        source.access.startPreparation(ZZZAccessController.PreparationNotice(
            block.chainid, address(target.access), target.handoff.deploymentCommitment(), REVIEW
        ));
        vm.prank(GUARDIAN);
        source.access.setPaused(true);
        Position memory p = source.vault.group(bucket);
        ZZZMigration.ParkingRequest memory req = ZZZMigration.ParkingRequest(
            bucket, p.poolId, p.lpTokenId, source.vault.bucketTotalShares(bucket), p.depositUSD,
            source.migration.custodyEpoch(bucket), source.migration.parkingNonce(bucket), address(0),
            address(token), 1, 1, block.timestamp + 100, REVIEW,
            PortfolioFixture.executionHash(address(source.venue), p.lpTokenId)
        );
        feed.set(1e8, block.timestamp, block.timestamp);
        source.migration.park(req);
        assertEq(uint8(source.vault.group(bucket).status), uint8(PositionStatus.Parked));
        _step(0, address(source.handoff), abi.encodeCall(source.handoff.freeze, ()));
        for (uint8 slot; slot < 6; ++slot) _step(0, address(source.handoff), abi.encodeCall(source.handoff.settle, (slot)));
        assertEq(source.access.canonicalState(), 1);
        assertEq(target.access.canonicalState(), 2);
    }

    function _cool(Peer storage p) private {
        bytes32[16] memory ids = [Ids.VAULT, Ids.NFT, Ids.LIQUIDITY, Ids.REWARDS, Ids.MEMBERSHIP, Ids.FEES,
            Ids.STRATEGY, Ids.COMPOUNDER, Ids.BUYBACK, Ids.MIGRATION, Ids.ORACLE, Ids.POOLS,
            Ids.CANONICAL, Ids.NFT_CANONICAL, Ids.VAULT_CANONICAL, Ids.FEES_CANONICAL];
        for (uint256 i; i < ids.length; ++i) vm.cool(p.access.module(ids[i]));
        vm.cool(p.access.protocolPolicy());
        vm.cool(p.rewards.canonicalModule());
        vm.cool(address(p.royalties));
        vm.cool(address(p.mint));
        vm.cool(address(p.access));
        vm.cool(address(p.metadata));
    }

    function _step(uint8 stage, address targetAddress, bytes memory data) private {
        _cool(source);
        _cool(target);
        vm.cool(address(token));
        vm.cool(address(feed));
        vm.cool(address(seaDrop));
        uint256 beforeCall = gasleft();
        (bool success, bytes memory reason) = targetAddress.call(data);
        uint256 used = beforeCall - gasleft();
        if (!success) assembly ("memory-safe") { revert(add(reason, 32), mload(reason)) }
        assertLe((used * 5 + 3) / 4, PAGE_BUDGET, "cold call-frame gas with full padding");
        Gas storage measured = gasByStage[stage];
        ++measured.calls;
        measured.sum += used;
        if (used > measured.peak) measured.peak = used;
    }

    function _emitGas(string memory prefix, uint8 stage) private {
        Gas memory measured = gasByStage[stage];
        emit log_named_uint(string.concat(prefix, " calls"), measured.calls);
        emit log_named_uint(string.concat(prefix, " total cold call-frame gas"), measured.sum);
        emit log_named_uint(string.concat(prefix, " peak cold call-frame gas"), measured.peak);
    }

    function _exportImport(uint256 count, bool dense) private {
        assertEq(source.handoff.recordCount(0), 33 + count);
        assertEq(source.handoff.recordCount(3), 256 + count);
        for (uint8 slot; slot < 6; ++slot) {
            uint256 n = source.handoff.recordCount(slot);
            uint256 limit = dense && slot == 3 ? 2 : 8;
            for (uint256 offset; offset < n; offset += limit) {
                vm.resetGasMetering();
                this.exportOne(slot, n - offset > limit ? limit : n - offset);
            }
        }
        assertNotEq(source.handoff.stateRoot(), bytes32(0));
        for (uint8 slot; slot < 6; ++slot) {
            uint256 n = source.handoff.recordCount(slot);
            uint256 limit = dense && slot == 3 ? 2 : 8;
            for (uint256 offset; offset < n; offset += limit) {
                vm.resetGasMetering();
                this.importOne(slot, offset, n - offset > limit ? limit : n - offset, count);
            }
        }
        if (dense) {
            assertGt(populatedNodes, 900, "dense case must populate most used tree paths");
            assertGt(highWords, 0, "genuine fees and claims produced high carry");
            assertGt(lowWords, 0, "genuine fees and claims produced low carry");
        } else assertLe(populatedNodes, 4, "sparse case remains sparse");
        emit log_named_uint("populated LP nodes", populatedNodes);
        emit log_named_uint("nonzero LP high carry words", highWords);
        emit log_named_uint("nonzero LP low carry words", lowWords);
        _step(0, address(target.handoff), abi.encodeCall(target.handoff.completeImport, ()));
        assertEq(source.handoff.stateRoot(), target.handoff.stateRoot());
    }

    // Independent memory frames bound the harness's ABI buffers to one call.
    function exportOne(uint8 slot, uint256 rows) external {
        require(msg.sender == address(this));
        _step(1, address(source.handoff), abi.encodeCall(source.handoff.exportRows, (slot, rows)));
    }

    function importOne(uint8 slot, uint256 offset, uint256 length, uint256 count) external {
        require(msg.sender == address(this));
        IZZZCanonicalModule module = IZZZCanonicalModule(source.handoff.moduleAt(slot));
        bytes[] memory rows = new bytes[](length);
        for (uint256 i; i < length; ++i) {
            uint256 logical = offset + i;
            rows[i] = module.canonicalExport(logical);
            if (slot == 3 && logical >= count + 3) _countNodeWords(rows[i]);
        }
        _step(2, address(target.handoff), abi.encodeCall(target.handoff.importRows, (slot, rows)));
    }

    function _countNodeWords(bytes memory row) private {
        uint256 cursor = 1;
        for (uint8 offset; offset < 8; ++offset) {
            if ((uint8(row[0]) & (uint8(1) << offset)) == 0) continue;
            ++populatedNodes;
            for (uint256 i = 11; i < 31; ++i) {
                uint256 word;
                uint256 start = cursor + 32 * i;
                assembly ("memory-safe") { word := mload(add(add(row, 32), start)) }
                if (word != 0) {
                    if (i < 21) ++highWords;
                    else ++lowWords;
                }
            }
            cursor += 992;
        }
        assertEq(row.length, cursor);
    }

    function _artwork(Peer storage s) private view returns (bytes32 digest) {
        for (uint8 rarity; rarity < 3; ++rarity) {
            uint256 bound = rarity == 0 ? 600 : rarity == 1 ? 300 : 100;
            digest = keccak256(abi.encode(digest, s.nft.rarityRemaining(rarity)));
            for (uint256 item; item < bound; ++item) {
                digest = keccak256(abi.encode(digest, s.nft.canonicalArtwork(rarity, item)));
            }
        }
    }

    function _rights(Peer storage s, uint256 count) private view returns (bytes32 digest) {
        for (uint256 ordinal = 1; ordinal <= count; ++ordinal) {
            uint256 id = s.nft.tokenAtOrdinal(ordinal);
            digest = keccak256(abi.encode(digest, id, s.nft.ownerOf(id), s.nft.originalMintRecipient(id),
                s.nft.mintStageOf(id), s.nft.rarityOf(id), s.nft.paletteOf(id), s.nft.patternOf(id),
                s.vault.sharesOf(id), s.vault.nftBucket(id), s.members.eligible(id), s.royalties.weightOf(id)));
            for (uint256 index; index < 2; ++index) {
                address currency = index == 0 ? address(0) : address(token);
                (uint256 personal, uint256 collective) = s.rewards.claimableComponents(id, currency);
                digest = keccak256(abi.encode(digest, personal, collective, s.royalties.claimable(id, currency)));
            }
        }
    }

    function _backing(Peer storage s) private view returns (bytes32 digest) {
        address[4] memory ledgers = [address(s.vault), address(s.rewards), address(s.royalties), address(s.fees)];
        for (uint256 i; i < ledgers.length; ++i) {
            digest = keccak256(abi.encode(digest, ledgers[i].balance, token.balanceOf(ledgers[i])));
        }
        return keccak256(abi.encode(digest, s.vault.group(bucket), s.vault.bucketTotalShares(bucket),
            s.members.totalEligible(), s.royalties.totalWeight()));
    }

    function _proveClaim(Peer storage s) private {
        assertGt(claimLP, 0);
        assertGt(claimRoyalty, 0);
        vm.prank(ALICE);
        vm.expectRevert();
        s.rewards.claim(claimId, address(0));
        uint256 beforeBalance = BOB.balance;
        vm.prank(BOB);
        assertEq(s.rewards.claim(claimId, address(0)), claimLP);
        vm.prank(BOB);
        assertEq(s.royalties.claim(claimId, address(0)), claimRoyalty);
        assertEq(BOB.balance, beforeBalance + claimLP + claimRoyalty);
        assertEq(s.rewards.claimable(claimId, address(0)), 0);
    }

    function _commit(uint256 count) private {
        for (uint8 slot; slot < 6; ++slot) {
            for (uint256 i; i < source.handoff.assetCount(slot); ++i) {
                _step(3, address(source.handoff), abi.encodeCall(source.handoff.fund, (slot, i)));
            }
        }
        _step(3, address(source.handoff), abi.encodeCall(source.handoff.commit, ()));
        assertEq(source.access.canonicalState(), 3);
        assertEq(target.access.canonicalState(), 0);
        assertEq(_rights(target, count), exactRights);
        assertEq(_backing(target), exactBacking);
        assertEq(_artwork(target), exactArtwork);
        assertEq(target.mint.totalMinted(), count);
        assertEq(target.mint.lifetimeMinted(ALICE), count);
        assertEq(target.mint.lifetimeMinted(BOB), 0);
        _proveClaim(target);
        vm.prank(BOB);
        vm.expectRevert();
        source.rewards.claim(claimId, address(0));
        _emitGas("commit branch", 3);
    }

    function _abort(uint256 count) private {
        (address principal, uint256 nativeAmount) = IZZZCanonicalModule(source.handoff.moduleAt(1)).canonicalBacking(0);
        (address royaltyToken, uint256 tokenAmount) = IZZZCanonicalModule(source.handoff.moduleAt(4)).canonicalBacking(1);
        assertEq(principal, address(0));
        assertEq(royaltyToken, address(token));
        assertGt(nativeAmount, 0);
        assertGt(tokenAmount, 0);
        uint256 srcNative = address(source.vault).balance;
        uint256 srcToken = token.balanceOf(address(source.royalties));
        _step(4, address(source.handoff), abi.encodeCall(source.handoff.fund, (1, 0)));
        _step(4, address(source.handoff), abi.encodeCall(source.handoff.fund, (4, 1)));
        assertEq(address(source.vault).balance, srcNative - nativeAmount);
        assertEq(token.balanceOf(address(source.royalties)), srcToken - tokenAmount);
        vm.expectRevert();
        source.handoff.commit();
        _step(4, address(source.handoff), abi.encodeCall(source.handoff.abort, ()));
        vm.expectRevert();
        source.handoff.finishAbort();
        vm.expectRevert();
        source.handoff.returnFunds(1, 1);
        _step(4, address(source.handoff), abi.encodeCall(source.handoff.returnFunds, (1, 0)));
        _step(4, address(source.handoff), abi.encodeCall(source.handoff.returnFunds, (4, 1)));
        vm.expectRevert();
        source.handoff.returnFunds(1, 0);
        _step(4, address(source.handoff), abi.encodeCall(source.handoff.finishAbort, ()));
        assertEq(source.access.canonicalState(), 0);
        assertEq(target.access.canonicalState(), 4);
        assertTrue(source.access.paused());
        assertEq(_rights(source, count), exactRights);
        assertEq(_backing(source), exactBacking);
        assertEq(_artwork(source), exactArtwork);
        assertEq(address(target.vault).balance, 0);
        assertEq(token.balanceOf(address(target.royalties)), 0);
        _proveClaim(source);
        vm.prank(BOB);
        vm.expectRevert();
        target.rewards.claim(claimId, address(0));
        _emitGas("funded abort branch", 4);
    }

    function _predictedLast(Peer storage s) private view returns (bytes32) {
        assertEq(s.nft.remainingToReveal(), 1);
        uint8 rarity = s.nft.rarityRemaining(0) != 0 ? 0 : s.nft.rarityRemaining(1) != 0 ? 1 : 2;
        assertEq(s.nft.rarityRemaining(rarity), 1);
        uint16 item = s.nft.canonicalArtwork(rarity, 0);
        (uint8 palette, uint8 pattern, uint8 color) = s.metadata.artworkItem(rarity, item == 0 ? 0 : item - 1);
        return keccak256(abi.encode(rarity, palette, pattern, color));
    }

    function _saleClosed(Peer storage s) private {
        vm.prank(ALICE);
        vm.expectRevert();
        seaDrop.mintPublic{value: PRICE}(address(s.nft), PLATFORM, address(0), 1);
    }

    function _run(uint256 count, bool dense) private {
        vm.pauseGasMetering();
        _mint(count);
        bytes32 expectedDraw;
        if (count == 999) {
            // Check the remaining draw against the actual legal final mint on
            // the open original branch. The handoff remains closed to minting.
            expectedDraw = _predictedLast(source);
            uint256 open = vm.snapshotState();
            _mint(1);
            uint256 last = source.nft.tokenAtOrdinal(1000);
            assertEq(keccak256(abi.encode(source.nft.rarityOf(last), source.nft.paletteOf(last),
                source.nft.patternOf(last), source.nft.colorOf(last))), expectedDraw);
            assertTrue(vm.revertToStateAndDelete(open));
        }
        _seedEconomy(count, dense);
        vm.resumeGasMetering();
        _freeze();
        exactRights = _rights(source, count);
        exactBacking = _backing(source);
        exactArtwork = _artwork(source);
        claimLP = source.rewards.claimable(claimId, address(0));
        claimRoyalty = source.royalties.claimable(claimId, address(0));
        _exportImport(count, dense);
        _emitGas("shared freeze settlement completion", 0);
        _emitGas("export", 1);
        _emitGas("import", 2);
        uint256 beforeFunding = vm.snapshotState();
        _commit(count);
        if (count == 999) assertEq(_predictedLast(target), expectedDraw);
        else assertEq(target.nft.remainingToReveal(), 0);
        _saleClosed(target);
        assertTrue(vm.revertToStateAndDelete(beforeFunding));
        _abort(count);
        if (count == 999) assertEq(_predictedLast(source), expectedDraw);
        else assertEq(source.nft.remainingToReveal(), 0);
        _saleClosed(source);
    }

    function testCompactE18SparseThousandCommitAndFundedAbort() public { _run(1000, false); }
    function testCompactE18DenseThousandCommitAndFundedAbort() public { _run(1000, true); }
    function testCompactE18LastDrawMatchesOriginalWithoutReopeningMint() public { _run(999, false); }

}
