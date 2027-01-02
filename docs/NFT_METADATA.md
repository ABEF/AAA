# NFT traits, royalties and live artwork

For the [fixed-artwork candidate](DEPLOYMENT_PREPARATION.md#fixed-artwork-release-candidate),
one public order maps the first through the thousandth completed mint to
prepared artwork slots. A successful mint fixes rarity, palette, pattern
and primary color in that transaction. At full supply the catalogue still
contains 600 Commun, 300 Rare and 100 Legendary slots. Rarity sets the
displayed and eventual royalty weight, with entitlement starting at
activation. Transfers and LP evolution preserve those traits. The older
random reveal procedures on this page apply to pinned mint2 builds.

The [selective metadata2 rehearsal](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/metadata2-rehearsal-20261116/REVIEW.md)
measures actual current constructor/binding code and 20 cold read snapshots on a
fresh isolated node. Worst tested read: 826,831 gas (992,198 with 20% padding),
using a 41-byte URI and full-width ID. Real pricing-source cost, final content,
provider and OpenSea acceptance remain open; images and economic rights stay.

Current [profile identities](POSITION_V7.md) and [holder-return rights](HOLDER_COLLECTIVE_EXIT.md) apply; historical deployments retain their own rules.


## Lifecycle inventory and current boundary

The [80-case lifecycle matrix](METADATA_LIFECYCLE.md) separates fixed traits,
current-NAV tiers, valuation availability, LP lifecycle, settlement and marketplace
caches. It statically checks activation/growth, market-driven upgrades/downgrades,
one/two-position operations, parking, partial/full exit, payout/transfer races,
canonical replacement, publication and restart. The original static inventory and
current implementation evidence have separate scopes. Metadata2 below adds
explicit lifecycle/settlement presentation and notification support while
preserving the four artwork variants and every economic right. Exit remains
**LP exited**, using Activated art; Dormant means never activated, including a
Dormant NFT whose future activation is permanently closed by collective exit.
Watcher success means an on-chain notification, not that OpenSea has updated.
Actual marketplace qualification remains open; the sole
[metadata task](../TODO.md#task-metadata-ops) owns progress.

## Fixed royalty trait versus activation

Revealed metadata always reports the fixed rarity weight (Commun1 / Rare2 /
Legendary3), including while Dormant. Unrevealed weight is the string
`Unrevealed`, not zero or an invented rarity. Top-level `royalty_activated` reports
whether the economic ledger has registered activation; it is not per-currency
readiness, canonical-deployment authority or a payment promise. The dormant ledger remains weight0 and cannot
claim older royalties. No rarity, art path, allocation or ownership rule changes.
[Review/evidence](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/comprehensive-improvement-20261025/VERIFICATION.md).


The development candidate caps minting at **1,000 NFTs** with **600 Commun / 300 Rare / 100 Legendary**. Eight base colors form 58 palettes and four circuit patterns. The renderer supports 2,784 SVG artwork states (58×4×3×4), separate from minted identities. The earlier six-color/72-PNG library remains historical artwork.

## Fixed visual inventory

The base colors are Cyan, Blue, Violet, Emerald, Amber (yellow), Crimson (red), Ivory and Onyx. Bicolor palettes require at least one Ivory, Amber, Crimson or Onyx. A tricolor palette is an allowed pair plus a distinct Amber, Crimson or Onyx. Palette ordering is canonical; swapping color order does not create another palette. This produces eight monochrome, 22 bicolor and 28 tricolor palettes.

The immutable 1,000-entry inventory contains 200 monochrome, 500 bicolor and 300 tricolor entries. Each style separately has 60% Commun / 30% Rare / 10% Legendary. Remainders are balanced across its palettes. Four purely visual circuit patterns are Flowing arcs, Segmented panels, Orbital rings and Twin circuit routes. On 2026-10-20 the user replaced Vertical ribs with two groups of four continuous static traces. Stable pattern ID `ribs` and index 3, the packed catalogue and all 1,000 assignments are unchanged; 696 corresponding artwork states and reference JSONs are regenerated, with the original textures preserved. An identical palette/pattern/rarity appears at most four times; Legendary finished looks have no duplicates. The 1,000 entries use 542 distinct finished base looks. Evolution is a state of that same artwork, not an additional minted NFT. Every palette and every pattern is represented across all three rarities.

`design/nft-metadata/palette-system-v1/inventory.json` defines the finite entries. `packed-catalog.json` filters those entries by rarity and packs each as palette-index×4 + pattern-index. `scripts/generate-artwork-library.py --check` verifies the generated immutable `ZZZArtwork` source. The generator rejects duplicate JSON keys, nonfinite/overflowing numbers, boolean or fractional codes, and zero/invalid color masks before emitting source; normal and optimized Python retain those checks. The reviewed catalogue and existing generated library remain byte-identical in this hardening pass. The preview's deterministic seed fixes catalogue contents and illustrative token order; it never supplies production mint randomness or lets an owner choose a mint's traits.

## Read the fixed artwork lifecycle

Use the ordered slot and the confirmed `tokenURI` fields together. The
[RC1 exercise](../evidence/popl-offline-20261231/VAULT_RC_CONTINUITY.json)
decoded 15 snapshots and checked six image paths against the reviewed
order. It covered Commun, Rare and Legendary. An isolated threshold change
exercised Singularity without adding shares. It did not change launch settings.

| Observation | Interpretation |
| --- | --- |
| Dormant, including activation closed | The rarity weight is known. Royalty participation has never started. |
| LP parked, with Activated image | Shares and royalty participation persist. Marked value is unavailable. Check the bucket before diagnosing a feed issue. |
| Operating with valuation unavailable | Check feeds and other valuation dependencies. The LP value is null. Do not record a zero. |
| LP exit in progress | Read the close and allocation state before interpreting principal. |
| LP exited, with Activated image | The NFT keeps royalty participation. Check the allocation and payment fields to distinguish unpaid and paid principal. |

The [park and resume exercise](../evidence/popl-offline-20261231/VAULT_RC_SERVICE_CONTINUITY.json)
decoded every URI twice. All 999 activated holdings reported `LP parked`
with a null mark while parked. They returned to `Operating` with positive
marks on resume. The dormant NFT retained its original eligibility.
Neither action emitted an automatic metadata update. Both explicit scans
matched all 1,000 token IDs. The in-test call costs include prior reads.
Measure cold RPC cost separately.

The lifecycle changed when principal was paid even though the image stayed
the same. [Check on-chain metadata](OPERATOR_MANUAL.md#diagnose-artwork-after-an-lp-change)
before requesting a marketplace refresh. The rehearsal checked on-chain
notifications for 1,000 allocation IDs. It did not test a live marketplace cache.

## Random reveal

**Historical mint2 only.** Skip this section for fixed-artwork V12.

Before sealing/import preparation, bootstrap configures a reviewed VRF-v2.5-compatible coordinator, expected runtime, key, funded subscription, confirmations, callback gas and payment mode through ProtocolPolicy. Governance may later perform planned provider/subscription/lane/payment rotation only after every existing draw finalizes; no pending retargeting, reroll or trait setter exists. Production must verify actual proof-verifying code and availability on the selected chain; the matching ABI and mock tests are not proof of a working oracle.

Mint records its ordinal and one request for two words. The authenticated callback only stores words. Anyone may finalize the next mint ordinal. The first word draws a rarity from the remaining quotas; the second independently selects one remaining entry from that rarity's fixed visual inventory, using a sparse Fisher-Yates draw without replacement. Consuming an entry swaps the final remaining index into its place. Neither callback ordering nor token ownership selects an entry. The first rarity odds are 60/30/10; later odds depend on remaining quotas. Color-style and palette odds likewise follow their remaining finite inventories, rather than promising fixed independent odds throughout a sellout. No reroll or cancellation exists. An unavailable earlier request blocks later finalization, so subscription backing, callback gas and fulfillment recovery need explicit operational review. Activation requires revealed traits.

Governance may tune future request confirmations and callback gas through
`ProtocolPolicy.setRandomnessRequestSettings(uint16,uint32,bytes32 reviewHash)` after initial setup.
The bounds remain 3-200 and 200,000-10,000,000; actual provider limits may be
narrower. Planned rotation uses the separately governed drain-first procedure.
Pending requests retain their original provider-recorded arguments, so this
cannot repair an already-submitted callback or create another draw. Ordinary
pause permits tuning; preparation/canonical locks prevent configuration. A policy
change during a mint callback invalidates that mint atomically. Review
[operator steps](OPERATOR_MANUAL.md#mint-and-metadata), [rotation limits](ADAPTABLE_POLICY.md#planned-vrf-rotation)
and [current scoped evidence](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/adaptable-policy-20261031/VERIFICATION.md).

Traits remain bound to the NFT through transfers, additions and migration. `paletteOf` and `patternOf` identify the immutable visual entry; the compatibility getter `colorOf` reports its first canonical color. Metadata publishes Color style, Palette, Color 1/2/3 as applicable, Circuit pattern, Rarity, Evolution and fixed revealed NFT-sale royalty weight (activation is separate). Unrevealed NFTs return an embedded placeholder. Revealed SVG filenames are `palette-pattern-rarity-evolution.svg`, such as `cyan-amber-onyx-arcs-rare-enhanced.svg`. The root can only be populated once before sealing; it is not a post-seal governance image switch. Production admission requires the entire supported 2,784-path publication with independent content-root/manifest review. No SVG publication, website preview or local VRF mock establishes deployment readiness.

## Current LP value and ERC-4906

`currentLPValue` returns availability and current 18-decimal oracle-USD marked principal/idle/compound NAV proportional to NFT shares. Fresh7 values both authenticated main/residual token amounts, attributed idle and designated compound; it does not sum raw liquidity across ranges. It does not include unclaimed rewards, arbitrary donations or historical contribution USD. Enhanced/Singularity thresholds default to$1,000/$10,000 and are governed
display-only positive increasing USD18 values; losses or threshold changes may alter artwork, never economic rights. An activated NFT below$100 remains activated.

Parked local custody, stale feeds or unavailable dependencies return valuation unavailable and explicitly labelled Activated fallback art. They never fabricate prices. Claims and collective principal return do not require metadata/oracle evaluation. ERC-4906 events accompany reveal/contribution. Anyone can notify one token with `refreshMetadata(id)` or up to 50 inclusive mint ordinals with `refreshMetadataRange(firstOrdinal,lastOrdinal)`. Ordinals are not token IDs: the bounded call emits one `MetadataUpdate` per actual hashed ID, without reading prices or modifying custody.

Fresh accounting7/custody5 uses canonical
`ZZZ_CANONICAL_SAME_CHAIN_EXACT_LP_SEADROP_V10`. Confirmed collective closure marks
Exited5 and `currentLPValue` returns available/zero without a price-feed read.
`evolution` returns terminal stage4 and metadata labels `LP exited`; it reuses
the existing Activated image, not a new fifth artwork evolution or a Dormant NFT.
The original four visual evolutions and immutable rarity/palette/pattern remain.
Royalty weight and future receipt eligibility persist; unpaid principal follows
NFT ownership separately from fees/royalties. Governance alone starts/closes
retirement. Operator-submitted bounded batches directly pay current owners;
holders take no action in the normal flow. A rejecting receiver can retry or
use the exceptional owner-authorized fallback; universal receipt cannot be
forced. Fresh custody5 allocation/direct delivery requires governance; its
wallet pays batch gas. Keep keeper principal_distribution disabled/rejected on5;
historical custody4 jobs retain their original behavior. Current-owner reward
claims remain independent; real full-collection operating qualification is open.
Mint/activation/growth cannot restart, and canonical import/replacement is
blocked permanently after exit begins. Historical profiles keep their old ABI.

## Metadata2 lifecycle and settlement

The fresh renderer exposes `METADATA_LIFECYCLE_VERSION() == 2`. Canonical
`tokenURI` JSON identifies `metadata_schema:2`, its read block/time, canonical
state, preparation, verified retired successor, collection exit phase,
permanent activation closure and principal allocation/payment status. Frozen,
importing, retired and cancelled deployments are described distinctly; a retired
NFT is not presented as a second exercisable copy of successor rights.
Snapshot block/time identify the metadata read, **not** an oracle publication or
guarantee of price freshness. The stateless preview renderer is not an owned-NFT
or settlement proof.

The read-only [canonical lens](../src/ZZZNFTCanonical.sol)
`metadataLifecycleState(id)` derives this information from existing books. Its
ETH/ZZZ amounts are historical **assigned principal**, including after payment;
they are not remaining or newly claimable rewards. JSON publishes settlement
status rather than those raw amounts. For remaining funds, read the actual
Migration allocation/paid ledger and `claimablePrincipal` when Ready, or the
separate principal-return API. Missing bound lifecycle dependencies fail the
schema2 read rather than fabricating operating/paid status. Price-valuation
failure retains the separately labelled Activated artwork fallback.

Collection lifecycle/close/readiness transitions emit ERC-4906 invalidation;
funded-NFT allocation and successful principal payout notify the relevant NFT.
A failed isolated payment rolls its notification back too. These event-only
hooks do not introduce receiver callbacks, price checks or new custody rights.
An NFT can be LP exited while allocation or distribution remains pending. Once
paid, metadata says no principal remains payable. Existing rewards and future
royalty eligibility remain separate; a never-activated NFT gains neither merely
because the collection closes.

The optional keeper watcher defaults disabled. Historical omission/zero metadata
lifecycle configuration keeps its original reveal/availability/tier observations.
Explicit `metadata_refresh.lifecycle_version:2` additionally watches the opaque
`metadataLifecycleFingerprint(id)`: canonical/LP/preparation/settlement changes,
not numeric NAV or read block/time. Exact accounting7, renderer address/runtime,
NFT renderer binding, controller and version2 admission are required. An old
notification identity cannot be relabelled or silently downgraded; disabling a
version2 job can recover its original pending transaction without enabling new
work. Confirmed receipt state is reread before advancing its durable baseline.

This is a bounded NFT notification scan, not another LP maintenance loop or a
numeric price stream. At 1,000 NFTs and 50 per scan, at least 20 passes plus
shared nonce/receipt/gas/priority delays are needed. Neither a changed view nor
a notification receipt proves an instant OpenSea refetch or rendered image.
See [watcher configuration and recovery](OPERATIONS.md#optional-metadata-notifications),
[manual marketplace recovery](OPERATOR_MANUAL.md#metadata-lifecycle-and-marketplace-recovery)
and [artwork publication](ARTWORK_PUBLICATION.md). Exact content, supported-chain
collection ingestion, actual hosting/restart and marketplace cache acceptance
remain release requirements; no service is enabled by publishing this source.

## Separate marketplace royalties

`royaltyInfo` requests 5% of sale value, payable entirely to the immutable `ZZZRoyaltyRewards` helper. ERC-2981 reports a royalty request; it does not enforce payment. All actually received eligible funds are distributed to activated Commun/Rare/Legendary at 1/2/3, regardless of LP size/evolution. Dormant NFTs get zero weight. LP owner/collective rewards remain a separate ledger.

Fresh royalty settlement4/recovery2 pays each admitted currency as received.
There is no royalty converter, swap or unwrap. Governance may allocate only
reviewed admitted unallocated units in the SAME currency at current active
rarity weights using `allocateUnallocated(asset,amount,reviewHash)`. Previously
earned/deferred ticket rights remain excluded. Unsupported currencies require
review/admission first;ERC20 capacity starts16 and can be increased up to64 plus ETH after review. Original-currency claims
need no price feed; optional USD reporting and LP reward conversion are separate.
See [current settlement](ROYALTY_SETTLEMENT.md).

The [original-currency royalty policy](ROYALTY_SETTLEMENT.md) preserves ETH/WETH/USDC and every admitted currency as received. Activated rarity weights and prior rights remain unchanged; holders use direct or mixed claims. No separate activation payment, royalty swap or conversion worker is required.

Primary references: [ERC-2981](https://eips.ethereum.org/EIPS/eip-2981), [ERC-4906](https://eips.ethereum.org/EIPS/eip-4906), [Chainlink VRF security](https://docs.chain.link/vrf/v2-5/security), [VRF request ABI](https://docs.chain.link/vrf/v2-5/subscription/get-a-random-number). Actual coordinator/network review remains open.

## Current marked value guard

The renderer now checks the strategy's exit-price freshness/deviation guard before
marking actual current LP amounts. Operations-disabled pools may retain honest
valuation. Divergent spot/stale or unavailable dependencies return an unavailable
mark; ownership, activated royalty eligibility and claims persist. See
[dynamic liquidity](DYNAMIC_LIQUIDITY.md) and its scoped verification.

## Operator reveal-drain policy

**Historical mint2 only.** Fixed-artwork V12 has no reveal queue.

See [the operator manual](OPERATOR_MANUAL.md#mint-and-metadata). Qualify/fund and
monitor the original randomness service; for planned collection replacement stop
new mints through the supported lifecycle control and finalize all existing draws.
No pending request carry, reroll or admin trait choice exists. Planned post-seal provider rotation through ProtocolPolicy requires every existing draw finalized; [exact limits](ADAPTABLE_POLICY.md#planned-vrf-rotation).
The confirmed mint-readiness endpoint is an observation, not provider/recovery
qualification. A permanently unanswered request remains a replacement blocker.

Governance can pause new draws with `NFT.setMintPaused(true)` while the original
coordinator fulfills existing requests and ordered finalization continues.
Resume with `false` after provider checks; other lifecycle/global controls still
apply. The switch does not select, cancel or reroll traits. See the
[operator procedure](OPERATOR_MANUAL.md#mint-and-metadata) and
[scoped control verification](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/operator-controls/VERIFICATION.md).
