# Qualify OpenSea primary mint and fixed artwork

The selected [fixed-artwork candidate](OPERATOR_MANUAL.md#fixed-artwork-at-mint)
uses immutable mint ordinals for artwork and requires no randomness service.
As implemented, V12 needs supported Merkle publication and actual checkout. The
following VRF records apply to the pinned mint2 paths and retain their
original scope.

The [fixed-artwork checkout qualification](../reports/CURRENT_REVIEW.md#fixed-artwork-opensea-checkout-qualification)
records the documented Studio incompatibility and the supporting local
evidence. The custom route still needs OpenSea confirmation and an original
unsigned platform payload for each stage.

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
| Can the standard editor publish our proofs? | [Studio stage rules](https://docs.opensea.io/reference/save_drop_edits) reject `merkle_presale`. SeaDrop itself accepts Merkle mints. Check any newly documented support against the real Robinhood drop. |
| Can Studio publish through the current permissions? | Compare [publish calldata](https://docs.opensea.io/reference/build_drop_publish_transaction) and [custom contract requirements](https://docs.opensea.io/docs/customize-a-seadrop-contract) with [typed token configuration](../src/base/ZZZSeaDropToken.sol) and [the helper](../src/ZZZSeaDropMint.sol). Studio expects owner-based `multiConfigure`. V12 keeps Access control and excludes signed stages. |
| Would a signed list preserve prices? | [SeaDrop V1](../reports/opensea-integration-20261109/official-seadrop/verified-sources/src/SeaDrop.sol) checks the exact payment for the signed ticket. Signer validation sets a minimum mint price. A free minimum permits a positive price and a paid minimum permits a higher price. The NFT callback receives only minter and quantity. A [buyer's request ceiling](https://docs.opensea.io/reference/build_drop_mint_transaction) alone cannot enforce the sale-wide rule. |
| Can the supply and timing rules be represented? | Check cumulative caps, lifetime counts after transfer, inclusive on-chain endpoints and Studio's contiguous stages. At each transition check the second before, at and after it. With 13 TEAM and 400 ALLOWLIST mints, 7 team slots remain reserved and 580 paid public slots are available. A total supply cap alone cannot express this. |

For a simpler alternative require documented support, authenticated unsigned
publication and checkout examples, exact stage/price enforcement and a review
of any new signing, censorship, revocation and outage risks. If a guarantee
would change, document the smallest necessary change and obtain a decision
before switching. Keep the three original V12 captures and their reviewer
separate. Never transform signed calldata into Merkle evidence.

## V12 checkout decision

**13 December 2026. Reuse PUBLIC where proven. Keep the existing Merkle
presales until equivalent support is demonstrated.** The simplest next
step is a read-only comparison with OpenSea's actual Robinhood publication
proposal and an original unsigned public checkout. Neither is in hand.

| Gate | Finding and smallest discriminating check |
| --- | --- |
| Eligibility | [Studio](https://docs.opensea.io/reference/save_drop_edits) documents signed presales and public sale, lists public first and runs it last. V12 disables signing and uses two Merkle stages with one root. Require actual support for this NFT, stage encoding, price and recipient proof. A successful public mint cannot certify either list. |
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

## V10 qualification, 12 December 2026

The official V1 SeaDrop deployment on Robinhood 4663 returned the pinned
21,081-byte runtime at canonical safe block 136,075,133, with the same block
hash on readback. The runtime check passes. Custom PoPL primary-drop
onboarding and checkout remain open. [Runtime and source observation](../evidence/v10-launch-20261212/MINT_RUNTIME.json).

| Gate | Finding and acceptance required |
| --- | --- |
| Studio publishing | The documented standard API rejects Merkle presales, publishes through `multiConfigure`, and requires adjacent presale and public boundaries at the same timestamp. PoPL uses Access and typed setters, with strictly disjoint inclusive on-chain windows. Confirm the custom publishing, authority, proof delivery and display path, including the exact encoding at each boundary. [Studio edit API](https://docs.opensea.io/reference/save_drop_edits) · [SeaDrop customization](https://docs.opensea.io/docs/customize-a-seadrop-contract) |
| Buyer checkout | The official mint builder returns destination, calldata, stage and gross native value. Obtain saved unsigned PoPL payloads for all three stages and compare with the actual stage clock, leaves and payer. At the example 1,000 bps fee, a 0.05 ETH gross mint nets 0.045 ETH to the creator, with buyer gas separate. The actual fee recipient, floor and payer still need custom-drop confirmation. [Mint builder](https://docs.opensea.io/reference/build_drop_mint_transaction) · [Primary fee guide](https://docs.opensea.io/docs/part-4-edit-drop-settings) |
| Chainlink / Pyth | Robinhood is absent from the published VRF v2.5 and Entropy deployment lists at this review. A feed on this chain supplies no randomness-provider evidence. [Chainlink VRF networks](https://docs.chain.link/vrf/v2-5/supported-networks) · [Pyth Entropy chains](https://docs.pyth.network/entropy/chainlist) |
| RH-VRF | Published subscription ABI is a lead. Its documented refund can permanently invalidate the original request after 7,200 L1 blocks. That fails the V10 recovery requirement. [RH-VRF recovery policy](https://rh-vrf.com/) |
| OpenVRF | The rechecked pinned source uses payable `requestRandomness(uint32)` and a one-word `rawFulfillRandomness` callback. V10 needs the subscription tuple and authenticated two-word callback. A new reviewed adapter/provider design would need to address proof and beacon timing, original-result retry, fees, funded relayer, key recovery and independent review. There is no provider to bind from this check. [Exact OpenVRF source](https://github.com/Robinhood-OSS/OpenVRF/blob/9fb960cfc4d41e38f9d3057bf547e0d9cdcd4cc2/src/OpenVRF.sol) |

Keep the custom Merkle choice and original request policy. Obtain the actual
custom OpenSea route and an ABI/recovery-compatible randomness service before
finalizing mint configuration. Prepare and independently verify the current
unsigned configuration and payloads once those inputs exist.

## Selected path: custom Merkle integration

The earlier mint2 decision selected custom OpenSea qualification with Merkle proofs.
Preserve exact free-team/paid prices, quotas and original requests; standard signed
adaptation is not selected. Offline current-source TEAM/ALLOWLIST examples support
preparation, not actual OpenSea acceptance.

See the [new compatibility diagnostics and preparation](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/recommendations-execution-20261120/platform/REVIEW.md) and [recorded decision](../reports/recommendations-execution-20261120/DECISIONS.json). No platform approval, signed mint authority, contract or live deployment change follows.

[Current preparation and provider research](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/readiness-advance-20261120/REVIEW.md)
adds a strict offline saved-mint reviewer, a standard OpenSea adaptation PLAN and
a pinned OpenVRF source lead. None approves onboarding, signed-stage authority,
a provider adapter, public signing or deployment. Standard Studio explicitly
rejects Merkle presales; see the plan's preserved-rights and trust questions.

The [20 November platform assessment](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/platform-provider-gate-20261120/REVIEW.md)
identifies a concrete compatibility question: Studio documents signed allowlists,
`multiConfigure` and collection authority verification, while this NFT uses Merkle
stages/typed setters/Access governance and lacks `multiConfigure`/`owner()`.
Confirm a supported custom route; this is not a demonstrated Studio rejection.
The current Chainlink catalog omits Robinhood; candidate refund/expiry rules must
preserve PoPL's original randomness request rather than silently add a reroll.


Fresh [SeaDrop mint2/helper1](OPENSEA_MINT.md) implements the canonical NFT
callback, shared supply/quota bookkeeping, authenticated buyer issuance and
atomic SeaDrop fee/creator settlement. Initial sale:20free team,500paid
allowlist(one per distinct address),480public FCFS; unsold AL rolls public,
unused team remains reserved. Paid price defaults0.05ETH total, gas separate.
Actual OpenSea onboarding/fee/payer/provider and operating acceptance remain
unqualified. Website minting remains demonstrative.

## Versioned production inventory

The blocked [schema17 production template](../config/production.example.json)
requires mint integration2, `seadrop_sequential_v1`, the fixed helper and
canonicalV10. The checker/observer authenticate source-matching configuration,
original-recipient lifetime books and actual admitted drop state separately
from proof review, actual onboarding, fees, VRF and operating evidence. A
manifest cannot approve its own deployment or make opaque root contents safe.

The exact prior [schema16 template](../config/production.schema16.example.json)
and direct `vault_direct_v1` checker remain explicitly historical; that path
does not gain SeaDrop functionality by relabeling. Existing reader/source9,
site/runtime/journal/signer profiles remain unchanged. No checker signs or
authorizes deployment, sealing or public spending.

```text
python scripts/validate-production-config.py --config config/production.example.json
```

The checked-in template stays blocked. Exact addresses, platform fee/payer,
wallet limits, sale windows, source hashes and independent evidence must
come from actual qualification; do not fabricate them to silence blockers.

## Qualify the original randomness request

Production minting is intended for OpenSea; website minting is demonstrative. This decision is not marketplace acceptance. Current PoPL needs the subscription-v2.5 tuple request selector `0x9b1c385e`,
exactly two words, the reviewed provider/lane/subscription/payment mode fixed
for that request, and authenticated asynchronous callback. Future provider changes
require the fully drained ProtocolPolicy rotation procedure; no pending reroll or retargeting. The version-1 randomness record
contains:

| Field | Required reviewed meaning |
| --- | --- |
| `request_profile` | `subscription_v25_two_words_v1`, matching actual request and callback behavior. |
| `request_selector`, `num_words` | `0x9b1c385e` and integer 2. |
| `recovery_policy.unserved_request` | `original_request_remains_valid`. |
| `recovery_policy.refund_or_expiry` | `cannot_invalidate_original_fulfillment`. A provider's irreversible refund/expiry is incompatible with this policy. |
| `recovery_policy.failed_callback` | `same_request_same_result`. |
| `recovery_policy.reroll` | `none`. |
| `funding.source`, `funding.owner` | `external_subscription_reserve` and its actual public owner address. LP principal and accrued holder rewards do not fund the service. |

The independent coordinator review and actual staged integration still bind
chain, coordinator, NFT, key, subscription, payment mode, runtime and release.
In the staged integration, `recovery_request_id` must equal the original
`fulfilled_request_id`. `original_result_sha256` and `recovered_result_sha256`
are the identical SHA-256 digest of the original two words encoded as two ABI
uint256 words. `request_selector` and `callback_words_count` must also match.
Retain hashed negative-case evidence in `invalid_proof_rejection_sha256` and
`unauthenticated_callback_rejection_sha256`. These fields index actual reviewed
evidence; their existence is not cryptographic verification of a provider.

Before funding or sealing, obtain the exact provider source, code/configuration
and upgrade/key authority history. Review fees, supported confirmation/gas
bounds, callback authorization, duplicate behavior, compromised/wrong proofs,
subscription consumer authorization and original-request recovery. Exercise
those paths on the exact test network and then the separate approved rehearsal
deployment. A mock coordinator, runtime presence or ABI match does not pass.

The [dated candidate review](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/release-services-20261025/vrf-opensea/RESEARCH.md)
finds no selected compatible provider. Do not copy a zero key into PoPL or remove
the nonzero guard merely to fit another service. An adapter is new reviewed code,
not a configuration substitute. If a provider can permanently cancel an unanswered
request, resolving that requires an explicit design decision before integration;
a fee refund supplies no randomness and does not refund the NFT mint price.

## Operate reveal recovery

1. Observe `/v1/mint-readiness` at its confirmed block: unfinished draws include
   fulfilled requests still awaiting ordered finalization. It does not prove
   subscription funding or provider liveness.
2. If fulfillment or funding is unhealthy, governance can call
   `NFT.setMintPaused(true)` to stop new mints independently. This does not cancel
   pending draws or stop existing claims and LP operations by itself.
3. Inspect the exact oldest request at its original coordinator. Follow only the
   reviewed original-result recovery path; never create another request, change
   traits or pretend a refund is a fulfilled result.
4. Anyone may call `NFT.finalizeTraits(id)` when that original result exists and
   its ordinal is next. Drain existing requests in order; do not skip one.
5. Resume with `NFT.setMintPaused(false)` only after actual provider/funding
   checks and applicable global/lifecycle controls. Future callback tuning does
   not repair a request already submitted with insufficient gas.

Planned provider rotation requires all old draws finalized and cannot bypass a
stuck original request. An unanswered draw can block later reveals, activation of unrevealed NFTs and
whole-collection replacement. It does not block ordinary LP pool movement merely
because randomness is pending. No promise of post-provider-failure recovery is
made without a genuine still-valid original result.

## Current OpenSea investigation and remaining acceptance

The [November9 source/runtime investigation](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/opensea-integration-20261109/REVIEW.md)
supersedes the historical missing-chain conclusion: the pinned official
registry lists Robinhood4663 and an independent RPC read matches verified
SeaDrop V1. The canonical callback is implemented against that exact runtime.
Protocol compatibility is still not custom collection onboarding/API
acceptance; generic marketplace support or a generic fee guide is insufficient.

Use the [complete plan, inputs and stop/restart procedure](OPENSEA_MINT.md).
Before production approval retain the actual OpenSea collection/drop URL and
accepted configuration; generated unsigned platform mint; buyer receipt and
canonical ownership; gross/platform/net balance changes; original request,
fulfillment and ordered reveal; royalty receiver; negative/duplicate/last-slot/
receiver/payer cases and actual maximum-batch gas. Source-local tests and
mock VRF do not qualify that campaign. Public transaction authorization is
separate. No deployment, website mint or signer rollout is implied.
