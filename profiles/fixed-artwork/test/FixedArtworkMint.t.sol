// SPDX-License-Identifier: MIT
pragma solidity 0.8.26;

import {Test} from "forge-std/Test.sol";
import {IERC721Receiver} from "@openzeppelin/contracts/token/ERC721/IERC721Receiver.sol";
import {ZZZNFT} from "../src/ZZZNFT.sol";
import {ZZZNFTMetadata} from "../src/ZZZNFTMetadata.sol";
import {ZZZVault} from "../src/ZZZVault.sol";
import {ZZZVaultCanonical} from "../src/ZZZVaultCanonical.sol";
import {ZZZMigrationBudget} from "../src/ZZZMigrationBudget.sol";
import {ZZZSeaDropMint} from "../src/ZZZSeaDropMint.sol";
import {ZZZProtocolPolicy} from "../src/ZZZProtocolPolicy.sol";
import {ZZZModule} from "../src/base/ZZZModule.sol";
import {IZZZSeaDrop, AllowListData, MintParams} from "../src/interfaces/IZZZSeaDrop.sol";
import {Ids, PositionStatus} from "../src/libraries/ZZZTypes.sol";
import {MockAccess} from "./mocks/Mocks.sol";
import {VerifiedSeaDropV1} from "./fixtures/VerifiedSeaDropV1.sol";

contract FixedArtworkFixtureAccess is MockAccess {
    /// @dev The local fixture reports the live state without invoking sealing.
    function exposeSyntheticLiveState() external { isSealed = true; }
}

contract FixedArtworkReceiver is IERC721Receiver {
    error RejectSecond(uint256 id);
    ZZZNFT private immutable collection;

    constructor(ZZZNFT nft) { collection = nft; }

    function onERC721Received(address, address, uint256 id, bytes calldata) external view returns (bytes4) {
        require(msg.sender == address(collection), "wrong collection");
        require(collection.ownerOf(id) == address(this), "missing safe mint ownership");
        require(!collection.traitsReady(id), "artwork visible before receipt is accepted");
        require(collection.royaltyRewards().weightOf(id) == 0, "dormant receiver has royalty weight");
        uint256 ordinal = collection.mintOrdinalOf(id);
        if (ordinal == 2) {
            require(collection.traitsReady(collection.tokenAtOrdinal(1)), "first receipt did not complete");
            revert RejectSecond(id);
        }
        require(ordinal == 1, "unexpected receipt ordinal");
        return IERC721Receiver.onERC721Received.selector;
    }
}

/// @dev The focused royalty check exercises the actual NFT and royalty ledger.
/// This fixture only supplies the Vault's boundary signal of committed shares.
contract FixedArtworkShareProof {
    ZZZNFT private immutable collection;
    mapping(uint256 id => uint256 shares) public sharesOf;

    constructor(ZZZNFT nft) { collection = nft; }

    function report(uint256 id, uint256 shares) external {
        sharesOf[id] = shares;
        collection.notifyContribution(id);
    }
}

contract FixedArtworkMintTest is Test {
    uint256 private constant PRICE = 0.05 ether;
    address private constant TEAM = address(0x7EA0);
    address private constant ALICE = address(0xA11CE);
    address private constant BOB = address(0xB0B);
    address private constant FEE = address(0xFEE);
    address private constant CREATOR = address(0xCAFE);
    bytes32 private constant REVIEW = keccak256("fixed artwork mint fixture review");
    // Independent SHA-256 sorting of the old flattened catalogue slots by the
    // documented domain and uint16 big-endian index determines this digest.
    bytes32 private constant ORDER_HASH = 0x971234fbc413a456b1c55820f805b7e4026206930c37c8bc7ef10a89353f3646;

    FixedArtworkFixtureAccess private access;
    ZZZNFTMetadata private renderer;
    ZZZNFT private nft;
    ZZZVault private vault;
    IZZZSeaDrop private seaDrop;
    ZZZSeaDropMint private helper;
    ZZZSeaDropMint.MintConfig private config;
    MintParams private teamTerms;
    MintParams private allowlistTerms;
    bytes32 private teamLeaf;
    bytes32 private allowlistLeaf;

    function setUp() public {
        vm.chainId(4663);
        vm.warp(1_000_000);
        seaDrop = IZZZSeaDrop(VerifiedSeaDropV1.install(vm));
        access = new FixedArtworkFixtureAccess();
        ZZZProtocolPolicy policy = new ZZZProtocolPolicy(address(access), CREATOR);
        access.setProtocolPolicy(address(policy));
        renderer = new ZZZNFTMetadata(address(access));
        nft = new ZZZNFT(address(access), "ipfs://TEST-ONLY/", address(renderer));
        vault = new ZZZVault(address(access), block.chainid, address(new ZZZMigrationBudget(address(access))));
        access.bind(Ids.NFT, address(nft));
        access.bind(Ids.VAULT, address(vault));
        access.bind(Ids.VAULT_CANONICAL, address(new ZZZVaultCanonical(address(access), address(vault), block.chainid)));
        helper = new ZZZSeaDropMint(address(access), address(nft), address(seaDrop), address(seaDrop).codehash);
        nft.setSeaDropMint(address(helper));

        config.teamAllocation = 20;
        config.allowlistAllocation = 500;
        config.publicWalletLimit = 10;
        config.feeBps = 1000;
        config.maxBatch = 10;
        config.teamStart = uint48(block.timestamp);
        config.teamEnd = config.teamStart + 100;
        config.allowlistStart = config.teamEnd + 1;
        config.allowlistEnd = config.allowlistStart + 100;
        config.publicStart = config.allowlistEnd + 1;
        config.publicEnd = config.publicStart + 100;
        config.feeRecipient = FEE;
        config.allowedPayersHash = keccak256(abi.encode(new address[](0)));
        teamTerms = MintParams(0, 20, config.teamStart, config.teamEnd, 1, 20, 0, true);
        allowlistTerms = MintParams(PRICE, 1, config.allowlistStart, config.allowlistEnd, 2, 520, 1000, true);
        teamLeaf = keccak256(abi.encode(TEAM, teamTerms));
        allowlistLeaf = keccak256(abi.encode(ALICE, allowlistTerms));
        config.merkleRoot = teamLeaf < allowlistLeaf ? keccak256(abi.encodePacked(teamLeaf, allowlistLeaf))
                                                    : keccak256(abi.encodePacked(allowlistLeaf, teamLeaf));
        helper.configure(config, uint128(PRICE), REVIEW);
        nft.setMintEnd(config.publicEnd);
        nft.updatePublicDrop(address(seaDrop), helper.expectedPublicDrop());
        nft.updateAllowList(address(seaDrop), AllowListData(config.merkleRoot, new string[](0), "ipfs://TEST/"));
        nft.updateCreatorPayoutAddress(address(seaDrop), CREATOR);
        nft.updateAllowedFeeRecipient(address(seaDrop), FEE, true);
        access.exposeSyntheticLiveState();
        vm.deal(TEAM, 1 ether);
        vm.deal(ALICE, 1 ether);
        vm.deal(BOB, 1 ether);
    }

    function _pack(uint8 rarity, uint8 palette, uint8 pattern, uint8 color) private pure returns (uint16) {
        assertLt(rarity, 3);
        assertLt(palette, 58);
        assertLt(pattern, 4);
        assertLt(color, 8);
        return (uint16(rarity) << 11) | (uint16(palette) << 5) | (uint16(pattern) << 3) | uint16(color);
    }

    function testExactOrdinalOrderPreservesAllCatalogueMultiplicitiesAndRarityCounts() public view {
        uint256[3] memory quotas = [uint256(600), 300, 100];
        uint16[8192] memory remaining;
        for (uint8 rarity; rarity < quotas.length; ++rarity) {
            for (uint256 item; item < quotas[rarity]; ++item) {
                (uint8 palette, uint8 pattern, uint8 color) = renderer.artworkItem(rarity, item);
                ++remaining[_pack(rarity, palette, pattern, color)];
            }
        }

        bytes memory ordered = new bytes(2000);
        uint256[3] memory seen;
        for (uint256 ordinal = 1; ordinal <= 1000; ++ordinal) {
            (uint8 rarity, uint8 palette, uint8 pattern, uint8 color) = nft.artworkAtOrdinal(ordinal);
            uint16 packed = _pack(rarity, palette, pattern, color);
            assertGt(remaining[packed], 0, "ordinal repeats a catalogue item too many times");
            --remaining[packed];
            ++seen[rarity];
            ordered[2 * (ordinal - 1)] = bytes1(uint8(packed >> 8));
            ordered[2 * (ordinal - 1) + 1] = bytes1(uint8(packed));
        }
        for (uint8 rarity; rarity < quotas.length; ++rarity) assertEq(seen[rarity], quotas[rarity]);
        assertEq(keccak256(ordered), ORDER_HASH);
        assertEq(nft.artworkOrderHash(), ORDER_HASH);
        assertEq(nft.MINT_ARTWORK_PROFILE(), 3);
    }

    function testOrdinalLookupRejectsOutsideOneThroughOneThousand() public {
        vm.expectRevert();
        nft.artworkAtOrdinal(0);
        vm.expectRevert();
        nft.artworkAtOrdinal(1001);
    }

    function _publicMint(address buyer, uint256 quantity) private {
        vm.prank(buyer);
        seaDrop.mintPublic{value: PRICE * quantity}(address(nft), FEE, address(0), quantity);
    }

    function _id(uint256 ordinal) private view returns (uint256) {
        return uint256(keccak256(abi.encode(block.chainid, address(vault), ordinal)));
    }

    function _assertCompletedMint(uint256 ordinal, address minter, uint8 stage) private view {
        uint256 id = _id(ordinal);
        assertEq(nft.tokenAtOrdinal(ordinal), id);
        assertEq(nft.mintOrdinalOf(id), ordinal);
        assertEq(nft.originalMintRecipient(id), minter);
        assertEq(nft.ownerOf(id), minter);
        assertEq(nft.mintStageOf(id), stage);
        assertTrue(nft.traitsReady(id));
        (uint8 rarity, uint8 palette, uint8 pattern, uint8 color) = nft.artworkAtOrdinal(ordinal);
        assertEq(nft.rarityOf(id), rarity);
        assertEq(nft.paletteOf(id), palette);
        assertEq(nft.patternOf(id), pattern);
        assertEq(nft.colorOf(id), color);
        assertEq(uint8(vault.nftStatus(id)), uint8(PositionStatus.Dormant));
        assertEq(vault.sharesOf(id), 0);
        assertEq(nft.royaltyRewards().weightOf(id), 0);
        assertFalse(nft.royaltyRewards().eligibleFor(id, address(0)));
    }

    function testRealTeamMerkleAllowlistAndPublicMintCompleteTraitsAndPaymentsAtomically() public {
        bytes32[] memory proof = new bytes32[](1);
        proof[0] = allowlistLeaf;
        vm.prank(TEAM);
        seaDrop.mintAllowList(address(nft), FEE, address(0), 2, teamTerms, proof);
        _assertCompletedMint(1, TEAM, 1);
        _assertCompletedMint(2, TEAM, 1);
        assertEq(TEAM.balance, 1 ether);
        assertEq(FEE.balance + CREATOR.balance, 0);

        vm.warp(config.allowlistStart);
        proof[0] = teamLeaf;
        vm.prank(ALICE);
        seaDrop.mintAllowList{value: PRICE}(address(nft), FEE, address(0), 1, allowlistTerms, proof);
        _assertCompletedMint(3, ALICE, 2);

        vm.warp(config.publicStart);
        _publicMint(BOB, 2);
        _assertCompletedMint(4, BOB, 3);
        _assertCompletedMint(5, BOB, 3);
        assertEq(helper.phaseMinted(1), 2);
        assertEq(helper.phaseMinted(2), 1);
        assertEq(helper.phaseMinted(3), 2);
        assertEq(nft.mintedCount(), 5);
        assertEq(helper.totalMinted(), 5);
        assertEq(vault.sequence(), 5);
        assertEq(FEE.balance, 0.015 ether);
        assertEq(CREATOR.balance, 0.135 ether);
        assertEq(address(vault).balance + address(nft.royaltyRewards()).balance, 0);
    }

    function testSecondReceiverRejectionRollsBackBothOrdinalsAndAllPaymentAndBooks() public {
        FixedArtworkReceiver rejecting = new FixedArtworkReceiver(nft);
        vm.deal(address(rejecting), 1 ether);
        vm.warp(config.publicStart);
        uint256 first = _id(1);
        uint256 second = _id(2);
        vm.expectRevert(abi.encodeWithSelector(FixedArtworkReceiver.RejectSecond.selector, second));
        _publicMint(address(rejecting), 2);
        assertEq(address(rejecting).balance, 1 ether);
        assertEq(FEE.balance + CREATOR.balance, 0);
        assertFalse(helper.minting());
        assertEq(helper.activeRecipient(), address(0));
        assertEq(helper.totalMinted() + nft.mintedCount() + vault.sequence(), 0);
        assertEq(helper.lifetimeMinted(address(rejecting)), 0);
        assertEq(helper.phaseMinted(3), 0);
        for (uint256 ordinal = 1; ordinal <= 2; ++ordinal) {
            uint256 id = ordinal == 1 ? first : second;
            assertEq(nft.tokenAtOrdinal(ordinal), 0);
            assertEq(nft.mintOrdinalOf(id), 0);
            assertFalse(nft.traitsReady(id));
            assertEq(nft.originalMintRecipient(id), address(0));
            assertEq(helper.originalMintRecipient(ordinal), address(0));
            vm.expectRevert();
            nft.ownerOf(id);
        }
        _publicMint(BOB, 2);
        _assertCompletedMint(1, BOB, 3);
        _assertCompletedMint(2, BOB, 3);
        assertEq(FEE.balance, 0.01 ether);
        assertEq(CREATOR.balance, 0.09 ether);
    }

    function testMintedTraitsEnableImmediateRarityWeightOnlyAfterAuthorizedShares() public {
        vm.warp(config.publicStart);
        _publicMint(BOB, 10);
        _publicMint(ALICE, 10);
        FixedArtworkShareProof shareProof = new FixedArtworkShareProof(nft);
        access.bind(Ids.VAULT, address(shareProof));
        uint256 total;
        uint8 observedRarities;
        uint256 first = _id(1);
        vm.prank(BOB);
        vm.expectRevert(ZZZModule.Unauthorized.selector);
        nft.notifyContribution(first);
        vm.expectRevert(ZZZModule.NotReady.selector);
        shareProof.report(first, 0);
        for (uint256 ordinal = 1; ordinal <= 20; ++ordinal) {
            uint256 id = _id(ordinal);
            assertFalse(nft.royaltyRewards().eligibleFor(id, address(0)));
            (uint8 rarity,,,) = nft.artworkAtOrdinal(ordinal);
            uint256 weight = uint256(rarity) + 1;
            shareProof.report(id, 1);
            assertEq(nft.royaltyRewards().weightOf(id), weight);
            assertTrue(nft.royaltyRewards().eligibleFor(id, address(0)));
            observedRarities |= uint8(1) << rarity;
            total += weight;
        }
        shareProof.report(first, 2);
        assertEq(observedRarities, 7, "all three rarity weights were exercised");
        assertEq(nft.royaltyRewards().totalWeight(), total);
        assertEq(nft.royaltyRewards().activationCount(), 20);
    }
}
