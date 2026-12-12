# Fixed-artwork operator ABI reference

This reference applies to the [fixed-artwork source capsule](manifest.json), built on revision `7b55c8900f657e29416c887f8223673b128081e9`. The candidate uses **NFT artwork profile 3, ProtocolPolicy 2 and canonical V12**. Production approval, deployment, sealing and integration adoption are separate decisions. The [historical function catalogue](../../docs/CONTRACT_FUNCTIONS.md) retains its original ABI and remains the operating reference for unchanged interfaces after their fresh versions and addresses have been verified.

The [admitted build](../../evidence/fixed-artwork-20261212/build/START.json) used Solidity 0.8.26, Cancun and the normal via-IR profile. The [complete Solidity compiler output](../../evidence/fixed-artwork-20261212/build/compiler-output.json.gz) includes every ABI at `contracts["src/<contract>.sol"]["<contract>"]["abi"]`. Its decompressed SHA-256 is `aeff91e40715dc791ad29ccea3c84eabde15cec754319d0ac3c0c7aefbbe46f4`. The [bitmap/payload7 V10 compiler output](../../evidence/activation-q03-20261202/build/compiler-output.json.gz) has decompressed SHA-256 `4f138f57851613554eda09521fca80d2e8b34cec6c77d01185b27eed67f4f2a4` and provides the comparison ABI.

The comparison finds five added and twenty-five removed function signatures across the deployed project contracts. Five retained NFT getters name their input `id`. Their selectors, output types and mutability match V10. Constructor signatures, other return layouts and coordinator selectors also match. Changes to values, hashes, row encodings and state guards are described below.

## Verify the profile before using it

| Target and call | Input | Output to verify | Caller |
| --- | --- | --- | --- |
| `NFT.MINT_ARTWORK_PROFILE()` | None | `uint8` equal to `3` | Anyone, read |
| `NFT.artworkOrderHash()` | None | `bytes32` equal to `0x971234fbc413a456b1c55820f805b7e4026206930c37c8bc7ef10a89353f3646` | Anyone, read |
| `Policy.PROTOCOL_POLICY_VERSION()` | None | `uint256` equal to `2` | Anyone, read |
| `Handoff.SCHEMA()` | None | `bytes32` equal to `0x61728f911777740a684212aa54db48e62f571653c44f7dd18cdf5b550d780e81` | Anyone, read |

Use the reviewed deployment addresses and runtime hashes for the complete graph. The schema digest is `keccak256("ZZZ_CANONICAL_SAME_CHAIN_EXACT_LP_SEADROP_FIXED_ART_V12")`. The artwork digest commits to 1,000 packed two-byte entries in ordinal order, with duplicate visual tuples retained. Future ordinals and artwork are publicly predictable. [NFT](src/ZZZNFT.sol) · [Artwork table](src/libraries/ZZZFixedArtwork.sol) · [Coordinator](src/ZZZCanonicalHandoff.sol)

## Read artwork, mint status and royalty eligibility

| Function | Input and example | Output and meaning | Caller |
| --- | --- | --- | --- |
| `artworkAtOrdinal(uint256)` | One-based ordinal `1` through `1000`. Example `artworkAtOrdinal(1)` | `(uint8 rarity, uint8 palette, uint8 pattern, uint8 color)`. Ordinal `1` returns `(1, 1, 0, 1)`. Values outside the range revert with `InvalidArtworkOrdinal()` | Anyone, pure |
| `tokenAtOrdinal(uint256)` | One-based minted ordinal, such as `1` | Full numeric ID or zero if the ordinal is unset | Anyone, read |
| `mintOrdinalOf(uint256)` | Full NFT ID obtained from `tokenAtOrdinal` or a confirmed mint | One-based ordinal or zero if the ID is unknown | Anyone, read |
| `traitsReady(uint256)` | Full NFT ID | `bool`. True after artwork assignment or authentic canonical import. Check ownership and lifecycle before enabling holder actions | Anyone, read |
| `rarityOf(uint256)` | Full NFT ID | `uint8`. `0` Commun, `1` Rare, `2` Legendary. Interpret alongside `traitsReady(id)` | Anyone, read |
| `paletteOf(uint256)`, `patternOf(uint256)`, `colorOf(uint256)` | Full NFT ID | Each returns `uint8`. Palette `0..57`, pattern `0..3`, primary color `0..7` | Anyone, read |
| `RoyaltyRewards.weightOf(uint256)` | Full NFT ID | `uint256`. Zero before eligibility is recorded. After the authorized contribution callback, rarity `0..2` maps to weight `1..3` | Anyone, read |
| `NFT.artworkBaseURI()` | None | The bound `ipfs://…` or `ar://…` base as `string` | Anyone, read |

The same paid or free mint transaction assigns traits after the ERC-721 receiver accepts the NFT and before successful completion. A rejected receiver rolls back the full batch, its ordinals and its payment. Dormant NFTs carry visible rarity and zero active royalty weight. `notifyContribution(id)` is the bound Vault's internal call after successful share issuance. [NFT mint and royalty gate](src/ZZZNFT.sol) · [Royalty ledger](../../src/ZZZRoyaltyRewards.sol)

Example read-only calls using already verified addresses and RPC configuration.

```bash
cast call "$NFT" 'artworkAtOrdinal(uint256)(uint8,uint8,uint8,uint8)' 1 --rpc-url "$RPC_URL"
cast call "$NFT" 'tokenAtOrdinal(uint256)(uint256)' 1 --rpc-url "$RPC_URL"
cast call "$ROYALTY_LEDGER" 'weightOf(uint256)(uint256)' "$TOKEN_ID" --rpc-url "$RPC_URL"
```

## Configure future sale terms and check bootstrap bindings

Use the current bootstrap address before sealing and current governance afterward when the controller's `canConfigure(account)` permits it. Policy writes below require ordinary operating state. All input `reviewHash` values are exact nonzero commitments from the reviewed policy change and confirmed input snapshot. [Policy 2](src/ZZZProtocolPolicy.sol) · [Access](src/ZZZAccessController.sol) · [OpenSea mint procedure](../../docs/OPENSEA_MINT.md)

| Target and call | Inputs and example | Return or postcondition | Caller |
| --- | --- | --- | --- |
| `Policy.salePolicy()` | None | `(uint128 mintPrice, address recipient, address pendingRecipient, uint64 revision)`. Price is wei. Default gross `50000000000000000` equals `0.05 ETH` | Anyone, read |
| `Policy.setMintPrice(uint128,bytes32)` | Positive gross wei price and reviewed digest. Example `(50000000000000000, reviewHash)` | No ABI return. Check `salePolicy()` and synchronize the separately reviewed SeaDrop terms | Bootstrap or governance, as authorized |
| `Policy.proposeMintRecipient(address,bytes32)` | Exact future payee and reviewed digest. Zero `candidate` cancels a proposal | No ABI return. Check `salePolicy().pendingRecipient` | Bootstrap or governance, as authorized |
| `Policy.acceptMintRecipient()` | None | No ABI return. Candidate becomes the future primary-sale recipient | Proposed recipient itself |
| `NFT.setMintEnd(uint64)` | Approved final sale end as a Unix timestamp in seconds, matching the actual marketplace window | No ABI return. Check royalty `mintEnd` and `mintEndRevision`. Royalty opening remains end plus 3,600 seconds | Bootstrap or governance, as authorized |
| `NFT.setMintPaused(bool)` | Example `true` to stop mints, `false` for deliberate resumption | No ABI return. Check `mintPaused()` | Bootstrap or governance, as authorized |
| `NFT.setBaseURI(string)` | Reviewed nonempty `ipfs://<approved-CID>/` or `ar://<approved-id>/`, once if the constructor base was empty | No ABI return. Confirm exact `artworkBaseURI()` and underlying immutable content | Bootstrap, before seal |
| `Access.bindProtocolPolicy(address)` | Address of the reviewed Policy 2 already bound to this Access | No ABI return. Verify `protocolPolicy()`, `Policy.access()` and `PROTOCOL_POLICY_VERSION()` | Bootstrap, before seal, one time |
| `Access.seal()` | None. A separately authorized deployment-finalization call | No ABI return. `isSealed()` becomes true, `bootstrap()` becomes zero | Current bootstrap, one time |

Policy 2 initializes `configurationHash()` from `abi.encode("ZZZ_PROTOCOL_POLICY_V2", chainId, policyAddress, controller, entry, maintenance, gasLimits, royaltyBalanceGas, sale, metadata)`. Reviewed changes roll the hash forward with the previous hash, domain, `uint64 configurationRevision` and reviewed value hash. Each deployment has its own live hash. Read `configurationHash()` and `configurationRevision()` together at the confirmed block. Policy `mintFingerprint()` and `saleFingerprint()` both return `keccak256(abi.encode(policyAddress, salePolicy))`.

On the direct Vault mint path, `Vault.mintPolicyFingerprint()` remains the complete review value for `mintDormant(bytes32 expectedMintPolicy)`. The wrapped digest includes domain `keccak256("ZZZ_MINT_POLICY_WITH_ROYALTY_END_V2")`, Policy `mintFingerprint()`, NFT address, royalty receiver, `mintEnd` and `mintEndRevision`. Refresh it before a newly reviewed direct mint. For the SeaDrop path use the reviewed public or Merkle checkout from the market contract. SeaDrop calls `NFT.mintSeaDrop(address minter,uint256 quantity)` with zero ETH, and the bound NFT hands the helper's in-flight review to the Vault. The user pays gross through SeaDrop. [Vault mint validation](src/ZZZVaultCanonical.sol) · [SeaDrop helper](../../src/ZZZSeaDropMint.sol)

The seal guard checks Policy 2 and its controller, sixteen distinct nonempty bound module implementations, binding of each canonical companion to its NFT, Vault or fee parent, the nonzero fixed-ZZZ source and matching Migration identity, and valid mint recipient. It requires a populated artwork base, artwork profile `3` and a nonzero order digest. Independently compare the exact order digest above, compiled runtime pins, content availability, sale and consumer readiness before requesting authorization. The NFT constructor arguments remain `(address controller, string baseURI, address renderer)`. The renderer must reference that controller. [Seal implementation](src/ZZZAccessController.sol) · [Deployment preparation](../../docs/PRODUCTION_PREFLIGHT.md)

## Canonical V12 same-chain handoff

Both peers must match the V12 schema, accounting `7`, exact LP allocation `1`, artwork profile `3` and order digest. The NFT codec checks matching metadata thresholds, immutable base URI and matching SeaDrop helper mode. When enabled on both peers, their helpers must bind their local NFT and Access, use helper version `1`, expose matching configuration values, and use the same SeaDrop address and runtime digest. The controller rejects cross-chain and mixed-version paths through its preparation and freeze checks. V12 keeps the flat V10 exact-LP records for slot `3`. Slot `0` now contains one header plus the minted NFT records. [Coordinator](src/ZZZCanonicalHandoff.sol) · [NFT codec](src/ZZZNFTCanonical.sol) · [Tuple definitions](src/interfaces/IZZZNFTCanonical.sol).

| Slot 0 row | Exact encoding | Use |
| --- | --- | --- |
| `0` | `abi.encode(CanonicalNFTHeader(count, artworkOrderHash, base))`. Struct fields `uint256 count`, `bytes32 artworkOrderHash`, `string base` | `count` is the number of minted NFTs, `0..1000`. Confirm order digest and exact URI before relay |
| `1..count` | `abi.encode(CanonicalNFTRecord(id, owner, originalRecipient, mintStage))`. Struct fields `uint256 id`, `address owner`, `address originalRecipient`, `uint8 mintStage`. Exact record length is 128 bytes | Row index is the one-based ordinal. The NFT ID and ownership are copied. The source's original mint recipient and stage preserve lifetime and phase books. Stage `1/2/3` means team/allowlist/public. Stage `0` applies to peers without a SeaDrop helper |

`NFTCanonical.canonicalCount()` returns `1 + NFT.mintedCount()`. `NFTCanonical.canonicalExport(uint256 row)` returns source bytes on a frozen or retired source. On export the codec checks the owner's full NFT ID and that its stored traits exactly match that ordinal. The destination reconstructs traits from the fixed order and imports inert ownership. NFT slot `0` has zero backing legs. Principal and reward backing remain in their corresponding domains. Coordinate the remaining steps using the existing [same-chain procedure](../../docs/CANONICAL_HANDOFF.md).

| Step and target | Inputs and example | Return or checkpoint | Caller |
| --- | --- | --- | --- |
| Destination `Handoff.prepareImport(address)` | Source controller, `sourceAccess` | No ABI return. Destination Access enters importing state `2`, coordinator enters phase `4` | Destination bootstrap before seal |
| Destination `Handoff.deploymentCommitment()` | None | `bytes32` for the reviewed, sealed importer, its runtime/bound graph, applicable policy, mint helper and artwork identity | Anyone, read |
| Source `Access.startPreparation((uint256,address,bytes32,bytes32))` | `(4663, destinationAccess, destinationDeploymentCommitment, reviewHash)` on Robinhood | No ABI return. Read `preparationHash()` and `preparationReadyDestination()` | Sealed source governance |
| Source `Handoff.freeze()` and `settle(uint8)` | Freeze has no inputs. Settle slots `0..5` in order, for example `settle(0)` | No ABI returns. Source captures its parked state, then advances the settlement cursor | Governance freezes. Any caller may settle the authorized handoff |
| Source `exportRows(uint8,uint256)` and destination `importRows(uint8,bytes[])` | Slot and count `1..8`, then same slot and exact ordered source bytes. Example `exportRows(0, 1)` then `importRows(0, [headerBytes])` after source export completes | No ABI returns. Check confirmed `RecordExported` and `RecordImported`, cursors and roots | Any caller progressing the authorized handoff |
| Destination `completeImport()` and source `fund(uint8,uint256)` | Completion has no inputs. Funding uses a domain slot and a zero-based backing index below `assetCount(slot)`, for example `fund(1, 0)` when that leg exists | No ABI returns. Check `importComplete`, matching `stateRoot` and actual transferred assets | Any caller progressing the authorized handoff |
| Source `commit()` or `abort()` | None. Choose an allowed branch in the current phase | No ABI return. Commit retires the source and activates the funded replacement. Abort begins the coordinated return path | Sealed source governance |
| Source `returnFunds(uint8,uint256)` and `finishAbort()` | Return the exact previously funded leg by slot and zero-based index. Finish has no inputs | No ABI returns. Reconcile all backing and terminal state. Source stays paused after a funded abort | Any caller may return a funded leg. Governance finishes |

Domains are NFT `0`, Vault `1`, Membership `2`, LP Rewards `3`, Royalties `4` and Fees `5`. Use `recordCount(slot)`, `assetCount(slot)`, the confirmed cursors and `stateRoot()` when resuming. `canonicalBacking(index)` describes amounts in native wei or the ERC-20's smallest units. Relay exact bytes from confirmed source exports. Values may be unavailable until the relevant phase. The NFT codec functions `canonicalCapture()`, `canonicalSettle()`, `canonicalImport(uint256,bytes)` and `canonicalActivate()` are callable by the bound coordinator. The NFT writer functions below are restricted to its bound NFT codec while the sealed Access is importing. [Coordinator and permissions](src/ZZZCanonicalHandoff.sol) · [NFT writer](src/ZZZNFT.sol)

| New internal selector | Inputs and representative data | Result |
| --- | --- | --- |
| `0xbd99a332` `canonicalWriteHeader(uint256)` | `count`, for example `5` in a verified five-NFT header | Sets import count once from the authenticated header |
| `0xa9246bab` `canonicalWriteRecord(uint256,(uint256,address,address,uint8))` | One-based `row` and `(id, owner, originalRecipient, mintStage)` obtained from the source | Rebuilds ordinal artwork and issuance books and imports ownership |

## Selector and event changes from V10

The three new public reads are `MINT_ARTWORK_PROFILE()` (`0xb2351c59`), `artworkOrderHash()` (`0xb117dd2e`) and `artworkAtOrdinal(uint256)` (`0xe55ed044`). The two new writer selectors are documented above. The five retained trait selectors are `traitsReady(uint256)` (`0x87b96e43`), `rarityOf(uint256)` (`0xdd3b5f9a`), `paletteOf(uint256)` (`0x1497faa4`), `patternOf(uint256)` (`0x959e6b7a`) and `colorOf(uint256)` (`0x23994729`).

| Removed surface | Original V10 signatures |
| --- | --- |
| NFT provider and request configuration reads | `callbackGasLimit()`, `keyHash()`, `nativePayment()`, `randomnessConfigured()`, `randomnessCoordinator()`, `requestConfirmations()`, `subscriptionId()` |
| NFT request, draw and fulfillment | `finalizeTraits(uint256)`, `nextToFinalize()`, `randomnessEpoch()`, `rarityRemaining(uint256)`, `rawFulfillRandomWords(uint256,uint256[])`, `remainingToReveal()`, `requestEpochOf(uint256)`, `requestOf(uint256)` |
| NFT V10 canonical raw state | `canonicalArtwork(uint8,uint256)`, `canonicalRandomness(uint256)`, `canonicalWriteArtwork(uint8,uint256,uint16)`, `canonicalWriteHeader(uint256,uint256,uint256,uint16[3],uint256)`, `canonicalWriteRecord(uint256,(uint256,address,uint8,uint8,uint8,uint8,uint256,uint256,uint256,uint256,address,uint8))` |
| ProtocolPolicy V10 VRF configuration | `configureRandomness(address,bytes32,bytes32,uint256,uint16,uint32,bool,bytes32)`, `rotateRandomness(address,bytes32,bytes32,uint256,uint16,uint32,bool,bytes32)`, `setRandomnessRequestSettings(uint16,uint32,bytes32)`, `vrfPolicy()`, `vrfRevision()` |

The fresh launch procedure skips randomness provider configuration, funding, request polling and finalize calls. Wallets and indexers read confirmed mint results and track the retained `TraitsFinalized(uint256,uint8)`, `ArtworkFinalized(uint256,uint8,uint8)` and ERC-4906 metadata events. The four removed events are `RandomnessRequested(uint256,uint256,uint256)`, `RandomnessReceived(uint256)`, `RandomnessConfigured(address,uint64,uint64,bytes32)` and `RandomnessSettingsConfigured(uint16,uint32,uint64,bytes32)`. The new bounds error is `InvalidArtworkOrdinal()` (`0x86af83b6`). For the complete interfaces, including errors and tuple component names, use the [fresh compiled ABI](../../evidence/fixed-artwork-20261212/build/compiler-output.json.gz).

The ABI audit compared canonical input signatures and full compiler ABI entries across the project contracts. Internal interfaces expose the corresponding new artwork and writer methods and remove VRF declarations. These aliases grant no additional caller authority. The compiler evidence describes the source candidate. See the [operator manual](../../docs/OPERATOR_MANUAL.md) for running services, recovery and release decisions.
