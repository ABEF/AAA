// SPDX-License-Identifier: MIT
pragma solidity 0.8.26;
import {ERC721} from "@openzeppelin/contracts/token/ERC721/ERC721.sol";
import {ReentrancyGuard} from "@openzeppelin/contracts/utils/ReentrancyGuard.sol";
import {ZZZSeaDropToken} from "./base/ZZZSeaDropToken.sol";
import {Ids, PositionStatus} from "./libraries/ZZZTypes.sol";
import {IZZZVault, IZZZAccess} from "./interfaces/IZZZ.sol";
import {ZZZRoyaltyRewards} from "./ZZZRoyaltyRewards.sol";
import {ZZZClaimRouter} from "./ZZZClaimRouter.sol";
import {ZZZNFTMetadata} from "./ZZZNFTMetadata.sol";
import {ZZZRoyaltyFactory} from "./ZZZRoyaltyFactory.sol";
import {IZZZCanonicalAccess} from "./interfaces/IZZZCanonical.sol";
import {CanonicalNFTRecord} from "./interfaces/IZZZNFTCanonical.sol";
import {ZZZFixedArtwork} from "./libraries/ZZZFixedArtwork.sol";
interface IZZZNFTSuccessor {
    function destinationController() external view returns (address);
}

/// @notice Canonical ownership and immutable mint-assigned traits. NFT-sale royalties
/// have their own funded ledger; rarity never changes LP or collective rewards.
contract ZZZNFT is ERC721, ZZZSeaDropToken, ReentrancyGuard {
    string private metadataBase;
    bool private metadataConfigured;
    ZZZRoyaltyRewards public immutable royaltyRewards;
    ZZZClaimRouter public immutable claimRouter;
    ZZZNFTMetadata public immutable metadataRenderer;
    uint256 public constant MAX_SUPPLY = 1000;
    uint256 public constant MAX_METADATA_REFRESH_BATCH = 50;
    uint8 public constant MINT_ARTWORK_PROFILE = 3;
    uint256 public mintedCount;
    mapping(uint256 => uint256) public mintOrdinalOf;
    mapping(uint256 => uint256) public tokenAtOrdinal;
    mapping(uint256 => address) public originalMintRecipient;
    // Store the fixed artwork once. Zero means no completed artwork assignment.
    mapping(uint256 => uint16) private artwork;
    bool public mintPaused;
    event MintPauseChanged(bool paused);
    event MetadataBaseChanged(string newBase);
    event TraitsFinalized(uint256 indexed nftId, uint8 rarity, uint8 color);
    event ArtworkFinalized(uint256 indexed nftId, uint8 palette, uint8 pattern);
    event MetadataUpdate(uint256 tokenId);
    event BatchMetadataUpdate(uint256 fromTokenId, uint256 toTokenId);

    constructor(address controller, string memory baseURI,address renderer)
        ERC721("ZZZ Permanent Liquidity Rights", "ZZZLP") ZZZSeaDropToken(controller) {
        if(renderer.code.length==0 || address(ZZZNFTMetadata(renderer).access())!=controller)
            revert InvalidConfiguration();
        metadataRenderer=ZZZNFTMetadata(renderer);
        metadataRenderer.validateBaseURI(baseURI);
        metadataBase = baseURI;
        metadataConfigured = bytes(baseURI).length != 0;
        royaltyRewards = ZZZRoyaltyFactory(access.royaltyFactory()).create();
        if (royaltyRewards.canonicalController() != controller || royaltyRewards.nft() != address(this)) revert InvalidConfiguration();
        claimRouter = new ZZZClaimRouter(controller, address(this), address(royaltyRewards));
    }

    function artworkOrderHash() external pure returns (bytes32) {
        return ZZZFixedArtwork.orderHash();
    }

    /// @notice Public sale order. Ordinals start at one and span all mint stages.
    function artworkAtOrdinal(uint256 ordinal) external pure returns (uint8 rarity, uint8 palette, uint8 pattern, uint8 color) {
        return _unpack(ZZZFixedArtwork.at(ordinal));
    }

    function _unpack(uint16 entry) private pure returns (uint8, uint8, uint8, uint8) {
        return (uint8(entry >> 11), uint8(entry >> 5) & 63, uint8(entry >> 3) & 3, uint8(entry) & 7);
    }

    function traitsReady(uint256 id) public view returns (bool) { return artwork[id] != 0; }
    function rarityOf(uint256 id) public view returns (uint8) { return uint8(_artworkEntry(id) >> 11); }
    function paletteOf(uint256 id) external view returns (uint8) { return uint8(_artworkEntry(id) >> 5) & 63; }
    function patternOf(uint256 id) external view returns (uint8) { return uint8(_artworkEntry(id) >> 3) & 3; }
    function colorOf(uint256 id) external view returns (uint8) { return uint8(_artworkEntry(id)) & 7; }

    function _artworkEntry(uint256 id) private view returns (uint16) {
        uint16 stored = artwork[id];
        return stored == 0 ? 0 : stored - 1;
    }
    /// @notice Event-only invalidation from fixed policy/lifecycle modules.
    /// Never reads valuations or changes ownership, traits or earned rights.
    function policyMetadataChanged() external {
        if(msg.sender!=address(access) && msg.sender!=access.protocolPolicy() &&
            msg.sender!=access.module(Ids.MIGRATION)) revert Unauthorized();
        emit BatchMetadataUpdate(0,type(uint256).max);
    }

    /// @notice Stop new mints independently of existing NFT rights and
    /// LP work. Governance can resume; global pause/lifecycle guards still apply.
    function setMintPaused(bool state) external onlyGovernance {
        mintPaused = state;
        emit MintPauseChanged(state);
    }

    /// @notice Match the final OpenSea stage; governance can revise it during
    /// the sale. Its close starts the fixed 1-hour royalty activation window.
    function setMintEnd(uint64 end) external onlyGovernance {
        royaltyRewards.setMintEnd(end);
    }
    /// @notice Increase royalty currency capacity after reviewed gas rehearsal.
    /// No currency is removed and no earned entitlement changes.
    function increaseRoyaltyAssetCapacity(uint8 capacity,bytes32 reviewHash) external onlyGovernance {
        royaltyRewards.increaseAssetCapacity(capacity,reviewHash);
    }

    function mint(address to, uint256 id) external onlyModule(Ids.VAULT) operating principalOperating nonReentrant {
        if(address(seaDropMint)!=address(0))revert Unauthorized();
        _mintDormant(to,id);
    }

    /// @notice SeaDrop validates gross payment and calls with zero ETH. Its
    /// atomic fee/creator settlement follows this callback. Free team NFTs use
    /// the same dormant issuance and public ordinal-based artwork assignment.
    function mintSeaDrop(address minter,uint256 quantity)
        external payable live operating principalOperating nonReentrant {
        if(msg.value!=0)revert InvalidAmount();
        (uint256 first,bytes32 review,)=seaDropMint.beginMint(msg.sender,minter,quantity);
        IZZZVault vault=IZZZVault(access.module(Ids.VAULT));
        for(uint256 i;i<quantity;++i) {
            if(mintedCount+1!=first+i)revert InvalidState();
            _mintDormant(minter,vault.mintDormant(review));
        }
        seaDropMint.finishMint(review);
    }

    function mintStageOf(uint256 id) external view returns(uint8) {
        return address(seaDropMint)==address(0) ? 0 : seaDropMint.mintStage(mintOrdinalOf[id]);
    }

    function _mintDormant(address to,uint256 id) private {
        if (mintPaused) revert Paused();
        uint64 end = royaltyRewards.mintEnd();
        if (end == 0 || block.timestamp > end) revert NotReady();
        if (id == 0 || mintedCount == MAX_SUPPLY) revert InvalidState();
        address recipient = IZZZVault(access.module(Ids.VAULT)).mintProceedsRecipient();
        if (recipient == address(royaltyRewards) || recipient == address(this)) revert InvalidConfiguration();
        uint256 ordinal = ++mintedCount;
        mintOrdinalOf[id] = ordinal; tokenAtOrdinal[ordinal] = id;
        originalMintRecipient[id]=to;
        // The receiver cannot activate the NFT before issuance completes.
        _safeMint(to, id);
        if (mintPaused) revert Paused();
        if (royaltyRewards.mintEnd() != end) revert InvalidState();
        uint16 entry = ZZZFixedArtwork.at(ordinal);
        artwork[id] = entry + 1;
        (uint8 rarity, uint8 palette, uint8 pattern, uint8 color) = _unpack(entry);
        emit TraitsFinalized(id, rarity, color);
        emit ArtworkFinalized(id, palette, pattern);
        emit MetadataUpdate(id);
    }

    /// @notice Called after the Vault commits successful share issuance.
    /// Eligibility persists through market decreases and migration states.
    function notifyContribution(uint256 id) external onlyModule(Ids.VAULT) operating {
        _requireOwned(id);
        if (!traitsReady(id) || IZZZVault(msg.sender).sharesOf(id) == 0) revert NotReady();
        if (royaltyRewards.weightOf(id) == 0) royaltyRewards.activate(id, uint256(rarityOf(id)) + 1);
        emit MetadataUpdate(id);
    }

    function addRoyaltyAsset(address token) external onlyGovernance { royaltyRewards.addAsset(token); }

    /// @notice Fixed 5% marketplace request, wholly payable to the holder pool.
    /// ERC2981 cannot enforce marketplace payment.
    function royaltyInfo(uint256, uint256 salePrice) external view returns (address receiver, uint256 royaltyAmount) {
        // floor(salePrice * 500 / 10000), without intermediate multiplication.
        return (address(royaltyRewards), salePrice / 20);
    }

    function supportsInterface(bytes4 interfaceId) public view override returns (bool) {
        return interfaceId == 0x2a55205a || interfaceId == 0x49064906 ||
            (interfaceId == 0x1890fe8e && address(seaDropMint)!=address(0)) || super.supportsInterface(interfaceId);
    }

    /// @notice Current local marked principal, idle and compound NAV share.
    /// External/parked custody or stale dependencies report unavailable.
    function currentLPValue(uint256 id) public view returns (bool available, uint256 valueUSD) {
        _requireOwned(id);
        return metadataRenderer.markedValue(id);
    }

    function evolution(uint256 id) public view returns (bool available, uint8 stage) {
        _requireOwned(id);
        return metadataRenderer.evolutionOf(id);
    }

    function tokenURI(uint256 id) public view override returns (string memory) {
        _requireOwned(id);
        return metadataRenderer.tokenMetadata(id);
    }

    /// @notice Permissionless indexer notification after market moves.
    function refreshMetadata(uint256 id) external { _requireOwned(id); emit MetadataUpdate(id); }

    /// @notice Notify a bounded inclusive range of mint ordinals without reading valuations.
    /// Ordinals are not token IDs: each notification uses the actual minted ID.
    function refreshMetadataRange(uint256 firstOrdinal, uint256 lastOrdinal) external {
        if (firstOrdinal == 0 || firstOrdinal > lastOrdinal || lastOrdinal > mintedCount ||
            lastOrdinal - firstOrdinal >= MAX_METADATA_REFRESH_BATCH) revert InvalidAmount();
        for (uint256 ordinal = firstOrdinal; ordinal <= lastOrdinal; ++ordinal) {
            uint256 id = tokenAtOrdinal[ordinal];
            _requireOwned(id);
            emit MetadataUpdate(id);
        }
    }

    function artworkBaseURI() external view returns (string memory) { return metadataBase; }

    /// @notice Only an initially empty base can be populated, once before seal.
    function setBaseURI(string calldata baseURI) external onlyGovernance {
        if (access.isSealed() || metadataConfigured || bytes(baseURI).length == 0) revert InvalidConfiguration();
        metadataRenderer.validateBaseURI(baseURI);
        metadataConfigured = true; metadataBase = baseURI;
        emit MetadataBaseChanged(baseURI);
        emit BatchMetadataUpdate(0, type(uint256).max);
    }
    function transferFrom(address from, address to, uint256 tokenId) public override canonicalAccounting {
        super.transferFrom(from, to, tokenId);
    }
    function safeTransferFrom(address from, address to, uint256 tokenId, bytes memory data)
        public override canonicalAccounting {
        super.safeTransferFrom(from, to, tokenId, data);
    }
    /// @dev Imports deliberately mint inert ownership without receiver callbacks;
    /// ordinary transfers/mints cannot execute while either deployment is frozen.
    function _update(address to, uint256 tokenId, address auth) internal override returns (address) {
        uint8 state = IZZZCanonicalAccess(address(access)).canonicalState();
        if (state != 0 && !(state == 2 && canonicalImporting && msg.sender == canonicalModule())) revert InvalidState();
        return super._update(to, tokenId, auth);
    }

    bool private canonicalImporting;
    function canonicalModule() public view returns (address) { return access.module(Ids.NFT_CANONICAL); }
    modifier onlyCanonicalWriter() {
        if (msg.sender != canonicalModule() || !access.isSealed() || access.canonicalState() != 2) revert Unauthorized();
        _;
    }
    function canonicalWriteHeader(uint256 count) external onlyCanonicalWriter {
        if (mintedCount != 0 || count > MAX_SUPPLY) revert InvalidState();
        mintedCount = count;
    }
    function canonicalWriteRecord(uint256 row, CanonicalNFTRecord calldata value) external onlyCanonicalWriter {
        if (row == 0 || row > mintedCount || tokenAtOrdinal[row] != 0 || value.id == 0 ||
            mintOrdinalOf[value.id] != 0) revert InvalidState();
        mintOrdinalOf[value.id] = row; tokenAtOrdinal[row] = value.id;
        originalMintRecipient[value.id]=value.originalRecipient;
        if(address(seaDropMint)!=address(0))seaDropMint.restoreMint(row,value.originalRecipient,value.mintStage);
        artwork[value.id] = ZZZFixedArtwork.at(row) + 1;
        canonicalImporting = true; _mint(value.owner, value.id); canonicalImporting = false;
    }
    function canonicalSuccessor() external view returns (address controller, address replacementNFT) {
        if (access.canonicalState() != 3) return (address(0), address(0));
        controller = IZZZNFTSuccessor(access.canonicalHandoff()).destinationController();
        replacementNFT = IZZZAccess(controller).module(Ids.NFT);
    }
    function canonicalRetire() external onlyHandoff {
        if (access.canonicalState() != 3) revert InvalidState();
        emit BatchMetadataUpdate(0, type(uint256).max);
    }
    // No burn or principal-redemption entrypoint. Standard ERC721 safe transfers.
}
