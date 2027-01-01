# OpenSea primary mint: fresh source profile

For the [fixed-artwork candidate](OPERATOR_MANUAL.md#fixed-artwork-at-mint),
artwork assignment completes in the mint transaction. The exact same
SeaDrop helper, Merkle stage proofs, prices, allocations and authority rules
apply. The manifest and transaction review must use the matching fresh
sources. The VRF procedures and mint2 compatibility requirements below
apply to the frozen earlier source profiles.

The [checkout qualification](https://github.com/ABEF/AAA/blob/ed636580b72875d9f69d8d3cf1ec5d71b553fc2e/reports/CURRENT_REVIEW.md#fixed-artwork-opensea-checkout-qualification)
recorded a Studio restriction on Merkle stages and an owner-based
`multiConfigure` flow. SeaDrop V1 supports Merkle calls. The current public
[edit reference](https://docs.opensea.io/reference/save_drop_edits) does
not establish which stages OpenSea accepts for this collection. Ask OpenSea to confirm a supported custom
path and supply unsigned examples for TEAM, ALLOWLIST and PUBLIC. Production
pool selection is independent. [Operator procedure](OPERATOR_MANUAL.md#resume-unsigned-opensea-checkout-qualification).

**First evaluate standard OpenSea Studio** with two signed presales and public
FCFS. Compare its maintenance and operational costs with custom eligibility
and verify [every sale rule](#standard-studio-compatibility-review).
Until a replacement is approved, keep the Merkle configuration below.

For the fixed-artwork capsule, use these unsigned proof commands from the
repository root. Use the emitted source profile in the request and a fresh
output path.

```text
python scripts/prepare-opensea-drop.py profile --source-capsule /review/NEW-PoPL --output /review/NEW-proof-profile.json
python scripts/prepare-opensea-drop.py prepare /review/reviewed-drop-request.json --source-capsule /review/NEW-PoPL --output /review/NEW-proof.json
python scripts/prepare-opensea-drop.py check /review/NEW-proof.json --source-capsule /review/NEW-PoPL
```

Retain this exact manifest and source capsule for two distinct reviews.

1. [Review the three checkout captures offline](OPERATOR_MANUAL.md#resume-unsigned-opensea-checkout-qualification)
   using `scripts/review-opensea-checkout.py`. It checks the original builder
   request and response bytes against one independently approved plan.
   The caller comes from separate wallet intent. Verify the origin of the
   captures independently. The fee and creator net are expected amounts.
2. [Observe the original unsealed sale](OPERATOR_MANUAL.md#observe-the-unsealed-v12-sale)
   using `scripts/observe-fixed-artwork-mint.py` only if a separately authorized,
   configured deployment exists. A pre-TEAM match binds the canonical block,
   actual runtimes, policy, helper, royalty receiver and SeaDrop settings.
   Verify both pause flags separately. An interim result without a deadline
   still requires sale-end configuration and a fresh successful observation.

Neither review proves OpenSea supports the drop, that a checkout settled or
that a seal can proceed. Preserve failures and use fresh output names.

See the [current checkout decision](#v12-checkout-decision).
A [public-only capture](OPERATOR_MANUAL.md#review-public-separately-while-presale-support-is-pending)
now has its own schema, digest and explicit missing phases. Reserve all unused
TEAM slots. The V12 pre-seal planner refuses release-to-public even when a
lower-level configuration can represent it.

## Selected path: custom Merkle integration

The operator selected custom OpenSea qualification using the existing Merkle
design. Preserve exact free-team and paid prices, quotas, fixed artwork and
royalty weights. The unsigned proof examples establish preparation. Actual
OpenSea acceptance is separate.

See the [new compatibility diagnostics and preparation](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/recommendations-execution-20261120/platform/REVIEW.md) and [recorded decision](../reports/recommendations-execution-20261120/DECISIONS.json). No platform approval, signed mint authority, contract or live deployment change follows.

The [historical platform qualification](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/platform-provider-gate-20261120/REVIEW.md)
distinguishes the observed SeaDrop deployment from custom collection acceptance.
Studio's documented signed-allowlist/`multiConfigure` route does not establish
support for our Merkle/typed-setter/Access-authority route. Confirm the actual
builder/configuration/ownership-proof path before adding capabilities or sealing.
No mint authority or contract code changes in that assessment.

This is a source candidate, not an approved or deployed OpenSea collection.
The website Mint page remains demonstrative. Existing sites, Anvil deployments,
wallet signer and journals retain their original profiles.

## Current platform decision and safe preparation

The archived Studio review recorded a `merkle_presale` refusal. Keep
publication blocked until verified for this chain and collection. PoPL uses
Merkle stages and rejects signed-stage configuration. A standard adaptation is
now a [reviewable PLAN](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/readiness-advance-20261120/OPENSEA_ADAPTATION_PLAN.md),
not implemented or approved. Exact free-team/price enforcement, signer trust and
stage-boundary interpretation need decisions; simply enabling a setter is not
sufficient. Actual custom collection onboarding remains external acceptance.

For a single normalized public or Merkle intent, use the [offline
`review-mint` procedure](OPERATOR_MANUAL.md#review-a-saved-mint-transaction-offline).
It cannot replace the original three-stage captures, authenticate a builder
or authorize signing.

## Rehearse guarded V12 sale accounting

In the [two full campaigns](../evidence/popl-integrity-20261230/SALE_LIMITS.json),
20 TEAM + 500 ALLOWLIST + 480 PUBLIC sold out. With just 13 TEAM
and 400 ALLOWLIST, PUBLIC could mint 580. Supply stopped at 993 and the
seven remaining TEAM slots stayed reserved. A transfer did not restore
allowlist eligibility or reset a wallet's cumulative count. The losing
final buyer and a rejected creator payment left supply and balances intact.
Verify the actual quotas, terms and final checkout response independently.

The [local simulations](../evidence/v12-sale-content-20261213/SALE.json)
exercise actual SeaDrop bytecode and the guarded V12 pre-mint fixture.
Eight positive branches include the first and last second of each sale,
delegated payment and cumulative public mints. The **synthetic** 250 bp fee
leaves 0.04875 ETH from a 0.05 ETH paid mint and sends 0.00125 ETH to the
fee recipient. TEAM pays zero. Confirm the real fee and recipient separately.
Twenty negative controls check rollback on invalid proof, wrong stage, wrong
price, wallet limits, invalid payer, wrong fee recipient, NFT rejection and
rejected ETH payments. The normal plan is 20/500/480. A separate 998/2/0
stress plan leaves one unsold ALLOWLIST slot for PUBLIC and rejects a second
sale into TEAM reserves. Royalty opening is false at end + 3,599 seconds
and true at +3,600 and +3,601, with supply still unsold.

Use the Windows [guarded graph inputs](ROBINHOOD_GAS.md#reproduce-the-populated-graph)
and a fresh private directory. Supply the original populated fixture, Q03
cache, pinned Anvil, matching fixed-artwork source capsule and the
[verified bundle parent](ARTWORK_PUBLICATION.md#verify-the-v12-assignment-and-content).
These tools use owned loopback processes, temporary call overlays and empty
blocks only. Do not pass an endpoint, operator key or live state.

~~~powershell
$tools = "rehearsal/v12-sale-content"
$common = @("--cache",$q03,"--population",$pop,"--anvil",$anvil)
python -I -B "$tools/render.py" @common --output "$scratch/render"
if ($LASTEXITCODE -ne 0) { throw "Renderer refused" }
python -I -B "$tools/checkout.py" @common --source-capsule $capsule --output "$scratch/sale"
if ($LASTEXITCODE -ne 0) { throw "Settlement refused" }
python -I -B "$tools/review.py" --bundle $bundle --render "$scratch/render" --sale "$scratch/sale" --output "$scratch/review"
if ($LASTEXITCODE -ne 0) { throw "Cross-check refused" }
~~~

Compare all [recorded digests](../evidence/v12-sale-content-20261213/INDEX.json).
Keep refusals for review. Retain the platform, external wallet and delivery
gates. These simulations neither authenticate an OpenSea response nor exercise
its publication workflow.

## Sale rules

| Phase | Initial allocation | Buyer payment | Unused supply |
| --- | --- | --- | --- |
| Team | 20 NFTs | Free; gas separate | Remains reserved |
| Allowlist | 500 NFTs; one per listed address | Governed mint price, initially0.05ETH total | Released to public FCFS |
| Public FCFS | Initially480 NFTs | Same governed mint price | Cannot consume unminted team reservations |

The total collection cap remains1,000. Governance may review future allocations,
price, wallet/batch limits and sequential sale windows. Counts never reset;
allocations cannot be reduced below issued NFTs or reserve already-sold supply.
Set `releaseUnusedTeamToPublic=false` for the selected launch policy. Changing
allocations or proof terms requires reviewing and publishing the matching proofs.

Team and allowlist addresses are distinct in the maintained proof builder.
SeaDrop's wallet limits count **lifetime original mints across all phases**, not
current balances or one allowance per phase. Transferring an NFT does not restore
allowance. Choose the public cumulative wallet limit explicitly, including any
earlier team/allowlist mints; it is not a per-human or Sybil-resistance guarantee.

All three windows are inclusive and strictly disjoint: team, then allowlist,
then public. A reserved team NFT is not publicly sold after its team window;
it also does not become mintable outside a valid team window. Reopening or
rescheduling must respect the still-open official sale end. The existing mint-end
rule forbids reopening after that final end has passed. Under-subscription is
valid: neither royalties nor protocol operation wait for a1,000-NFT sellout.
Inventory phase must match the same pinned block timestamp:0 before/between/after
stages,1/2/3 inside the inclusive windows. This consistency check does not prove
OpenSea eligibility or require the sale to be currently open.

The official final public end must match `NFT.royaltyRewards().mintEnd()`.
The **one-hour** royalty activation window starts after that end. Free or paid
minting creates a dormant NFT with zero LP and no royalty entitlement; activation
still follows the separate contribution policy.

## Actual platform boundary

See the [12 December V10 qualification](https://github.com/ABEF/AAA/blob/ed636580b72875d9f69d8d3cf1ec5d71b553fc2e/docs/MINT_INTEGRATION_QUALIFICATION.md#v10-qualification-12-december-2026).
The rechecked Robinhood runtime passes. Confirm the custom onboarding path with
OpenSea before binding the fixed helper. Request the actual authority proof,
proof delivery, stage-boundary interpretation, fee and payer rules, and saved
unsigned payloads for all three stages. The default 0.05 ETH remains the gross
buyer price with gas separate.

The [pinned official deployment registry](https://github.com/ProjectOpenSea/seadrop/blob/d368f55f609a7f4b2245f89ff49c1a933fbeff83/docs/Deployments.md)
lists Robinhood Chain4663 as a standard SeaDrop V1 drop network. The independently
read runtime at `0x00005EA00Ac477B1030CE78506496e8C2dE24bf5` matches the
[verified deployment](https://robinhoodchain.blockscout.com/address/0x00005EA00Ac477B1030CE78506496e8C2dE24bf5?tab=contract):
21,081bytes, Keccak
`0x53e4b9339cf624803c9a7d0195576cca5b917920813508d86b3eb93dcbabeb5c`.
The verification record binds the observation block and original responses.

Protocol compatibility is separate from OpenSea accepting this custom PoPL
collection into its primary-drop/API product. No actual collection onboarding,
platform fee, fee recipient, payer/router permissions, provider funding or live
wallet execution is approved. Do not substitute a generic secondary-sale address
or fee guide for those exact launch terms. The
[custom-contract guidance](https://docs.opensea.io/docs/deploying-a-seadrop-compatible-contract)
does not make an arbitrary custom contract an accepted Studio collection.

The reviewed path is:

1. The buyer calls the pinned SeaDrop `mintAllowList` or `mintPublic` with exact
   gross ETH. Team proofs specify zero; paid proofs/public settings use the same
   reviewed governed price. Network gas is additional.
2. SeaDrop checks proof/window/payment, recipient lifetime allowance, fees and
   approved payer, then calls `NFT.mintSeaDrop(minter,quantity)` with **zero ETH**.
3. The fixed `ZZZSeaDropMint` reserves the complete batch's lifetime/phase counts
   before receiver callbacks. The Vault records canonical hashed IDs. The
   fixed-artwork NFT safely mints to the buyer and assigns the next artwork
   slot in the same transaction. The historical mint2 path requests an
   original two-word VRF result instead. Final policy/runtime/end checks
   must still match.
4. SeaDrop pays its actual fee and the creator's net proceeds. Failure anywhere
   reverts the complete mint, payment and sale bookkeeping. The NFT/helper
   never holds the sale proceeds or receives LP custody authority.

The NFT's checks finish before SeaDrop's fee/creator callbacks. SeaDrop caches
the current payout address and payment amounts before those transfers; subsequent
authorized configuration changes affect future operations. There is no invented
post-payment NFT callback or persistent settlement lock. This differs from the
historical direct-Vault review's post-payee fingerprint boundary.

SeaDrop's buyer calldata also does not carry PoPL's custom expected-policy hash.
It enforces the actual gross payment, but a governance change before inclusion
can change the current fee/net/payee while leaving that gross price unchanged.
The helper reviews current configuration within the NFT callback; it does not
claim to freeze earlier OpenSea UI settings. Pause and reconcile before live
configuration changes, and qualify the actual platform review experience.

`Vault.DormantMinted.mintPrice` records what the **Vault received**: zero on the
SeaDrop path, including paid mints. Use authenticated `SeaDropMint` receipts and
balance deltas for gross/platform/net revenue; never label that zero as a free
primary mint or treat mint proceeds as LP/royalty income.

## Deployment and compatibility

Use the [fixed-artwork build and planner](DEPLOYMENT_PREPARATION.md#fixed-artwork-release-candidate)
for the selected fresh graph. It uses mint3, helper1, ProtocolPolicy2 and
fixed-artwork canonical V12. V10/mint2, V9/16 and source9 tools remain exact
historical profiles. The common deployment order includes:

1. Deploy/bind Access and ProtocolPolicy as usual.
2. Separately deploy `ZZZNFTMetadata(controller)`; deploy
   `ZZZNFT(controller,baseURI,renderer)`. The constructor validates its fixed
   renderer/controller. Predeployment avoids embedding another large creation
   object inside the NFT's initcode. The [artwork directory](OPERATOR_MANUAL.md#fixed-artwork-at-mint)
   must include its trailing slash. Check retrieval before binding.
3. Deploy `ZZZSeaDropMint(controller,NFT,SeaDrop,expectedRuntimeHash)` and have
   bootstrap call `NFT.setSeaDropMint(helper)` once before seal and any mint.
4. On the original sale, configure the reviewed plan, NFT-keyed SeaDrop settings,
   actual royalties end and all ordinary protocol modules. Authenticate the
   whole final inventory. See the [isolated constructor rehearsal](OPERATOR_MANUAL.md#isolated-local-construction-rehearsal)
   and [V12 pre-seal plan](PRESEAL_CONFIGURATION.md) for separate checks.

Once bound, direct paid `Vault.mintDormant` attempts cannot bypass the primary
sale: the NFT's direct mint rejects them. The unbound direct path exists only as
an explicit local test configuration, not approved OpenSea production setup.
The SeaDrop implementation/helper cannot be rotated after seal. Signed and
token-gated minting, changing max supply or changing the allowed singleton through
`updateAllowedSeaDrop` are unsupported and revert.

The fixed-artwork codec and V10 record both **current owner** and **original recipient/phase**. Imports
rebuild lifetime counters from original recipients, never current owners. Peers
must match the mint configuration and implementation policy; old V9 NFT records
are rejected. The fixed NFT codec also binds the helper/runtime/configuration
into the deployment commitment. Ordinary LP accounting and reward economics are
unchanged. Actual complete handoff, service and marketplace cutover qualification
must match this exact release.

Both profiles require the **same SeaDrop address and runtime hash across peers**.
Canonical replacement cannot rotate a failed or obsolete mint transport. Record
acceptance of that boundary before sealing; supporting another transport needs
a separately reviewed design, not a new address in the current handoff inputs.

For [V12 replacement](CANONICAL_HANDOFF.md#royalty-opening-before-freeze)
wait for the original sale end plus 3,600 seconds and complete the opening
and each admitted currency's initial allocation. Match the fixed order,
content URI, thresholds, helper values and actual transport settings. Leave
the unused importer's royalty end unset. The authenticated header restores
the expired end. No mint follows commit or funded abort, even if undersold.

## Backend consumers

The following consumer instructions apply to historical mint2. The scoped
V12 pre-sale observer is separate from API, lineage and service qualification.

The [V12 backend](FRONTEND_API.md#fixed-artwork-v12) verifies assignment at
mint with no VRF and keeps direct mint preparation disabled. It cannot certify
OpenSea eligibility or platform publication.

For V10 the read/claim API and lineage verifier support explicit
`mint_integration_version:2` on accounting7 with pinned `seadrop_mint` and
`seadrop` roles. They authenticate the NFT/helper/controller/runtime at the same
canonical block and select V10. Omission remains mint1/V9, including on each
lineage peer; never inherit the successor setting into an older peer.
Direct mint preparation returns Use OpenSea before RPC or simulation. Protocol
status reports the OpenSea channel with stage availability unknown until actual
proof/platform eligibility is verified. Mutable sale-price or phase drift does
not disable unrelated LP/reward claims. See [API](FRONTEND_API.md),
[transactions](FRONTEND_TRANSACTIONS.md) and [lineage](FRONTEND_LINEAGE.md).
Source9 website, live services, configs and signer are unchanged.

## Prepare the plan and proofs offline

Retain the exact proof file used for the unsigned setup. Two [RC1
preparations](../evidence/popl-offline-20261231/VAULT_RC_SETUP.json)
produced the same decoded proofs and Merkle root with different JSON key
order and file hashes. Verify the original bytes against the recorded
SHA-256. If the file changes, review the new artifact and rebuild the
dependent review separately. Do not repin an old plan.

For RC1, use the [read-only proof comparison](OPERATOR_MANUAL.md#compare-rc1-sale-proof-files).
A change to the PUBLIC end can preserve the Merkle root but alter the
sale review and the royalty opening time. Check the exact file and full
terms before relying on any saved allowlist proof.

Use the [V12 source-capsule commands](#opensea-primary-mint-fresh-source-profile)
for the selected sale, always with the same [PoPL directory](DEPLOYMENT_PREPARATION.md#fixed-artwork-release-candidate).
Generate new source pins and proofs for that build. A missing capsule or an
earlier build stops the review.

Use exact decimal strings for ABI integers and fresh output names. Supply the
actual NFT/SeaDrop/payee, explicit fee recipient/BPS, cumulative public wallet
limit, batch limit, team quantities, allowlist addresses, windows and payer list.
Include reviewed source hashes and review-notes hash. The builder binds the
complete Solidity/dependency/tool closure and emits the combined Merkle root,
each proof and complete `configure_arguments`.

The proof leaf is **one** `keccak256(abi.encode(minter,MintParams))`, with sorted
Merkle pairs. Default double-hashed StandardMerkleTree leaves are incompatible.
The combined root includes only free-team and same-price allowlist leaves in
their proper windows. The helper independently caps the allowlist allocation;
SeaDrop's own stage ceiling is cumulative collection supply, not500 independent
allowlist mints. Public supply excludes unused reserved team slots.

The artifact is not a live snapshot, simulation, signature, transaction or
OpenSea acceptance. Its review hash is an audit fingerprint, not an on-chain proof
of opaque root contents. Initial roots and historically reused roots still need
review. `configure` additionally takes the **expected current mint price** so a
price change between preparation and execution cannot silently rebind old proofs.

## Recover a changed Merkle root

The [RC1 presale rehearsal](../evidence/popl-offline-20261231/VAULT_RC_CONTINUITY.json)
tested two independent synthetic campaigns. With the 20/500/480 policy
it minted two free TEAM, two paid ALLOWLIST and three PUBLIC NFTs.
A delegated payer did not acquire the recipient's allowance. Transfers
preserved mint counts. An interrupted root change, a removed proof and
a renewed proof for an already-used allowance were refused. The new
eligible recipient succeeded. At a synthetic 250 bps fee, the five paid
mints divided 0.25 ETH into 0.24375 ETH for the creator and 0.00625 ETH
for the fee recipient.

A separate 996/3/1 boundary case used one TEAM and one ALLOWLIST slot.
PUBLIC could take its own slot plus the two unused ALLOWLIST slots.
The 995 unused TEAM slots stayed reserved. This allocation was test
input only. [Keep minting paused through a root change](OPERATOR_MANUAL.md#recover-a-presale-root-change)
and reconcile the helper, singleton and distributed proofs. Independently
verify the actual platform and both presale paths.

## PUBLIC fee recipient recovery

The [isolated RC1 rehearsal](../evidence/popl-offline-20261231/VAULT_RC_SETTLEMENT.json)
used a synthetic 1,000 bps fee and 0.05 ETH per NFT. Rejection at the
third NFT callback or platform fee payment rolled back the entire batch.
The stale recipient, a mint during pause, one wei short or extra, and a
checkout one second late also failed. The exact final second succeeded.
Five issued NFTs cost 0.25 ETH in total. The creator received 0.225 ETH,
the first platform recipient 0.005 ETH and the replacement 0.020 ETH.
Neither the royalty cutoff nor prior ownership changed.

[Recover the helper and recipient list together](OPERATOR_MANUAL.md#recover-a-rejected-public-checkout).
Keep real fee terms, publication and checkout evidence separate. This
case exercises PUBLIC only. TEAM and ALLOWLIST still require their own
platform evidence.

## When sale terms change

**A matching PUBLIC transaction does not fix the platform fee rate.**
RC1 accepted the same PUBLIC input after a synthetic change from 250 to
333 bps at unchanged gross and platform address. For three mints at
50,000,000,000,000,019 wei each, the platform received 4,995,000,000,000,001 wei.
Rounding down separately for each mint would miss one wei. Compare the
fee on the entire batch and the actual creator transfer.

In a separate ALLOWLIST change, a nomination left the original creator
in place. Acceptance required synchronizing the payout address. The same
Merkle proof worked after synchronization. Changes to price or rate
required rebuilding the presale terms and root. A PUBLIC extension by
173 seconds moved royalty opening by the same amount. An attempted
late extension failed. [Pause and reconcile pending orders](OPERATOR_MANUAL.md#change-sale-terms-during-minting)
before making changes.

The [local evidence](../evidence/popl-offline-20261231/VAULT_RC_SALE_LIFECYCLE.json)
covers six successful checkouts, eight NFTs and six rejected checkouts.
The [offline checker](OPERATOR_MANUAL.md#reconcile-an-original-rc1-mint)
matched the Forge events in synthetic envelopes. A separate unsigned
Anvil simulation checked the direct PUBLIC call tree on a different
fixture. Its zero quotas cannot qualify the launch sale. Neither run
establishes live marketplace support or confirms an actual fee rate.

## Governance calls and recovery

| Call | Required input | Effect |
| --- | --- | --- |
| `Mint.configure(config,expectedMintPrice,reviewHash)` | Complete15-field plan, exact current price in wei, nonzero reviewed hash | Review future sale configuration |
| `NFT.updatePublicDrop(SeaDrop,publicDrop)` | `Mint.expectedPublicDrop()` tuple, reviewed singleton | Match public price/window/fee |
| `NFT.updateAllowList(SeaDrop,data)` | Manifest root, actual proof-publication URI metadata | Publish team/allowlist eligibility |
| `NFT.updateCreatorPayoutAddress(SeaDrop,payee)` | Current accepted Policy recipient | Select creator net recipient |
| `NFT.updateAllowedFeeRecipient(SeaDrop,recipient,allowed)` | Actual platform recipient, boolean | Match singleton approved recipient |
| `NFT.updatePayer(SeaDrop,payer,allowed)` | Reviewed payer address, boolean | Match exact reviewed payer set |
| `NFT.updateDropURI(SeaDrop,uri)` | Actual OpenSea drop metadata URI | Update drop metadata |
| `NFT.setMintEnd(publicEnd)` | Original sale only, reviewed public end in Unix seconds | Match one-hour royalty launch |
| `NFT.setMintPaused(true/false)` | Boolean | Stop/resume new mint requests |

These configuration calls use governance after seal, bootstrap before seal.
They do not require a keeper restart and never transfer LP or sale proceeds.
Helper-only callbacks are not operator entry points. The maintained operator
tables expand every tuple and distinguish management, reads and module callbacks.

Partial setup or drift intentionally blocks minting until public settings, root,
payee, singleton fee recipient, exact bounded payer set, price and final end agree.
Before changing a live sale, pause new mints, reconcile submitted transactions,
review/publish new proofs where terms changed, apply matching settings, simulate
the exact platform transaction and then deliberately unpause. Changing only the
Policy price does not update an existing proof root. A completed transaction must
never be resent because a later read failed.

New settings cannot reset minted counts. For historical mint2 provider outages,
follow [original-result recovery](https://github.com/ABEF/AAA/blob/ed636580b72875d9f69d8d3cf1ec5d71b553fc2e/docs/MINT_INTEGRATION_QUALIFICATION.md#qualify-the-original-randomness-request).
LP claims, royalties, transfers and independent maintenance keep their
own existing guards. No public deployment, signing or service change is
authorized by this procedure.

The [unsigned pre-seal configuration planner](PRESEAL_CONFIGURATION.md)
requires the explicit fixed-artwork build and capsule. It orders reviewed
settings, including the NFT-forwarded SeaDrop calls, and blocks unknown
inputs. Its outputs do not install configuration or authorize sealing.

## Standard Studio compatibility review

**12 December 2026. Pursue the standard integration first.** Qualify Creator
Studio signed presales for free TEAM and paid ALLOWLIST followed by public
FCFS. Reuse could simplify development and long-term operation considerably.
Compare the custom code, verification work, signer dependencies, on-call
responsibilities, availability and recovery procedures for both options.
Keep V12's Merkle implementation pending verification and an explicit
replacement decision. No new signer or ownership change has been approved.

| Question | Evidence and decision |
| --- | --- |
| Can the standard editor publish our proofs? | The prior [Studio stage review](https://docs.opensea.io/reference/save_drop_edits) recorded a `merkle_presale` refusal. SeaDrop itself accepts Merkle mints. Check any newly documented support against the real Robinhood drop. |
| Can Studio publish through the current permissions? | Compare [publish calldata](https://docs.opensea.io/reference/build_drop_publish_transaction) and [custom contract requirements](https://docs.opensea.io/docs/customize-a-seadrop-contract) with [typed token configuration](../src/base/ZZZSeaDropToken.sol) and [the helper](../src/ZZZSeaDropMint.sol). Studio expects owner-based `multiConfigure`. V12 keeps Access control and excludes signed stages. |
| Would a signed list preserve prices? | [SeaDrop V1](../reports/opensea-integration-20261109/official-seadrop/verified-sources/src/SeaDrop.sol) checks the exact payment for the signed ticket. Signer validation sets a minimum mint price. A free minimum permits a positive price and a paid minimum permits a higher price. The NFT callback receives only minter and quantity. A [buyer's request ceiling](https://docs.opensea.io/reference/build_drop_mint_transaction) alone cannot enforce the sale-wide rule. |
| Can the supply and timing rules be represented? | Check cumulative caps, lifetime counts after transfer, inclusive on-chain endpoints and Studio's contiguous stages. At each transition check the second before, at and after it. With 13 TEAM and 400 ALLOWLIST mints, 7 team slots remain reserved and 580 paid public slots are available. A total supply cap alone cannot express this. |

For a simpler alternative require documented support, authenticated unsigned
publication and checkout examples, exact stage/price enforcement and a review
of any new signing, censorship, revocation and outage risks. If a guarantee
would change, document the smallest necessary change and obtain a decision
before switching. Keep the three original V12 captures and their reviewer
separate. Never transform signed calldata into Merkle evidence.

The [operator checks](OPERATOR_MANUAL.md#verify-v12-pre-seal-permissions)
reject self-recipients and recompute the final local configuration event at
its historical revision. Review the [upstream event shapes](https://github.com/ProjectOpenSea/seadrop/blob/main/src/lib/SeaDropErrorsAndEvents.sol)
against the pinned implementation. Public sale fields must fit their ABI
types at every update. Dynamic URI fields must have canonical offsets, sizes
and padding. Matching bytes do not establish platform support or URI content.

## V12 checkout decision

**13 December 2026. Reuse PUBLIC where proven. Keep the existing Merkle
presales until equivalent support is demonstrated.** The simplest next
step is a read-only comparison with OpenSea's actual Robinhood publication
proposal and an original unsigned public checkout. Neither is in hand.

| Gate | Finding and smallest discriminating check |
| --- | --- |
| Eligibility | Reconfirm stage types and ordering with [Studio](https://docs.opensea.io/reference/save_drop_edits). V12 disables signing and uses two Merkle stages with one root. Require actual support for this NFT, stage encoding, price and recipient proof. A successful public mint cannot certify either list. |
| Authority | [Publication](https://docs.opensea.io/reference/build_drop_publish_transaction) expects an owner and `multiConfigure`. Decode the actual unsigned target, caller, fee recipients, signers, payers and every update against typed Access and the helper. Reject unsupported calls. No compatibility shim, key or change of custody is approved. |
| Price and availability | [SeaDrop V1](../reports/opensea-integration-20261109/official-seadrop/verified-sources/src/SeaDrop.sol) can enforce the ticket amount while the signer's floor still allows 1 wei for TEAM or 50,000,000,000,000,001 wei for a 0.05 ETH paid mint. A buyer [checkout ceiling](https://docs.opensea.io/reference/build_drop_mint_transaction) protects that request only. Require exact on-chain free and paid terms even with other callers, inclusive fees and separate gas. Signed service availability, refusal, replay and revocation also need review. |
| Supply | The [offline enumeration](../evidence/v12-audit-20261213/CHECKS.json) covers all 10,521 pairs of TEAM and ALLOWLIST fill counts at defaults. A bare overall cap exposes team reserves in 10,020. After 13 TEAM and 400 ALLOWLIST, public must stop at 580 even with 7 unminted. Check actual stage caps, lifetime counts after transfer, payer vs recipient and public rollover independently. This is a counterexample to a cap-only design, not an observed platform sale. |
| Timing | Copying a common boundary second into two inclusive windows activates both. Verify the actual publication encoding at −1, 0, +1 seconds, final end and the one-hour royalty opening. Neither a visible countdown nor a remaining-mints response proves on-chain eligibility. |
| Operations | [Review PUBLIC alone](OPERATOR_MANUAL.md#review-public-separately-while-presale-support-is-pending) using a distinct unsigned artifact. Require separate TEAM and ALLOWLIST captures for the full check, original provenance, wallet sender and funded settlement proof. Refuse silent changes to signing, roots, royalties or current-owner rights. |

Stop before a binding change. If the standard route demonstrably preserves every
term, present a reviewed simplification and migration cost for approval. Otherwise
obtain a supported custom route, or keep minting blocked if neither works.
No drop editing, authentication, signer enrollment or publishing is part of this review.

## V12 custom checkout evidence to request

Ask OpenSea whether its Robinhood team can onboard an ERC-721 using the
SeaDrop V1 singleton, Access-controlled typed setters and no owner-based
multiConfigure. Request the supported verification process, an approved
test or staging drop, and whether a deployment address is required first.

Confirm that a single Merkle root can issue free team and paid allowlist
proofs with separate inclusive windows. Public FCFS should release unused
allowlist slots and preserve unused team slots. Confirm exact gross native
price, fee basis points, authorized fee recipient, payer and proof delivery.
Obtain one original unsigned request/response pair for each stage with
independently reviewed IDs, windows and caller intent. Keep credentials,
private lists and raw checkout bodies out of the repository.

Use the [capture procedure](OPERATOR_MANUAL.md#resume-unsigned-opensea-checkout-qualification).
If the route uses another payload schema, preserve the original response for
review before changing any check. The [local rehearsal](../evidence/fixed-artwork-launch-20261212/SALE.json)
demonstrates on-chain settings only. This request has not been sent.

## Historical mint2 operations

Keep the [mint2 inventory and original randomness recovery](https://github.com/ABEF/AAA/blob/ed636580b72875d9f69d8d3cf1ec5d71b553fc2e/docs/MINT_INTEGRATION_QUALIFICATION.md#versioned-production-inventory)
with the exact earlier build. V12 assigns artwork directly at mint.
Track the [current sale checks](../TODO.md#p14) and [delivery checks](../TODO.md#p16)
in the project Todo.
