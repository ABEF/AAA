# Project Todo

**Reviewed 2026-12-13 | Contracts undeployed | Not approved for production**

The single task list for the whole PoPL project. Open a task's acceptance criteria for the detailed release requirements. There is no Todo page on the public website.

**7 To do | 40 In progress | 35 Implemented locally | 1 Not planned**

Implemented means built and locally checked, not deployed or independently audited. Source publication, installed-service adoption and production qualification are separate milestones; this checklist does not approve deployment or rollout.

[Feature and evidence reference](docs/IMPLEMENTATION_STATUS.md) | [Release approval record](docs/RELEASE_CHECKLIST.md) | [Update procedure](docs/TODO_WORKFLOW.md)

[Smart contracts](#smart-contracts) | [Backend](#backend) | [Frontend](#frontend) | [Creator tasks](#creator-tasks--zzz-team) | [Testing](#testing--qualification) | [Security](#security--audit) | [Operations](#launch--operations) | [Future migration](#future-migration)

## Smart contracts

Custody, ownership and reward accounting.

<a id="task-lp-eth-settlement"></a>

- [ ] **[Settle holder LP rewards in ETH](docs/LP_ETH_SETTLEMENT.md)** - In progress. Whole-unit LP fees are accounted as actual ETH+fixedZZZ; a separate guarded keeper conversion credits ETH to the SAME NFTs before normal ETH claiming. Fresh7 now sizes affordable subsets and rejects expired/new-day-unaffordable sends; v3 contract swaps preserve wrapper AND final-native reference floors. Routes/feeds, configured worker/consumer, actual gas/latency and independent approval remain open; conversion is not automatic inside a claim.

  <details>
  <summary>Acceptance criteria</summary>

  - Convert only already-earned individual/collective LP balances into the same NFT/components' ETH; never consume principal, compound/buyback reserves, quarantines, prefunds or another NFT's backing. Preserve pre-conversion entitlement, transfer rights and exact pending/phase/direct books.
  - Default loss is1%, governance ceiling10%, gas separate. Require fresh independent prices, pinned route/wrapper identity and18decimals, exact approvals/deltas, caller minimum/deadline, wrapper and final-native reference floors, and complete economical output/gas review.
  - Normal claims are ETH-only; show unconverted ZZZ explicitly and support separately reviewed source-currency outage recovery. Failed conversion leaves original backed rights intact; claims do not trigger conversion automatically.
  - Fresh automated conversion remains native-v4-only. Manual v3 requires a nonzero reviewed immutable wrapper fixed before seal plus admitted route/pricing and matching qualified consumers; numerical tiny quotes or wrapper support alone do not qualify a complete route.
  - Preserve at most six independently re-priced prefix preparations, suffix fairness, pending-first recovery and original gas/economy/day/price checks; expiry/new-day affordability refuses before send, with no uncertain resend or wider-cap fallback.
  - Qualify actual deployment bindings, complete conversion receipts/history/lineage, restart/backlog and worst-case collection waiting time, economical batch sizes, real1%-eligible depth/fees/provider behavior and independent approval.

  </details>

<a id="task-royalty-eth-settlement"></a>

- [ ] **[Qualify original-currency royalty claims](docs/ROYALTY_SETTLEMENT.md)** - In progress. Royalty4 pays original currencies after final sale end plus1hour. GCD-normalized rarity weights and a rotating exact-unit cursor assign every allocated raw unit without an allocated rounding remainder. Initial/prefund/zero-cohort and unsupported-token recovery remain distinct. Qualify actual OpenSea timing/currencies, mint3/canonical V12/reporting5 integration, gas/workloads and independent audit.

  <details>
  <summary>Acceptance criteria</summary>

  - Pay every admitted royalty currency as received, with exact decimals and no swap/unwrap. Preserve activated rarity1/2/3, current-owner unpaid rights, successful activation-time cohorts, outage isolation, atomic claims and zero dormant dilution; LP conversion remains separate.
  - Match final OpenSea/NFT mint ends and all mint paths; claims open at end+3600s and only activations completed strictly before cutoff join the initial pool. Old-end expiry, zero participants, delayed first allocation, faults and later activations retain their explicit rules; no keeper or swap is required to open.
  - Keep openingPool, constructor/preadmission prefunds, orphaned/unallocated and earned/deferred/ticket liabilities separate. Review/admit tokens before governance allocateUnallocated/allocateAllUnallocated at current active weights; never invent historical beneficiaries, sweep earned backing or choose a custody recipient.
  - Assign every allocated whole unit with GCD-normalized weights and saved rotating cursor; preserve full-width round/phase data, fault cohorts, full V12 records and exact rollback/backing. Unknown or permanently failed tokens cannot be forced to pay.
  - Authenticate settlement4/recovery2/reporting5/converter:null, mint3/canonical V12, the full helper graph and both inert data children and explicit royalty_settlement_version4; keep conversion disabled and historical runtime/event/checkpoint profiles unchanged.
  - Initial capacity16ERC20+ETH may expand only after review to64+ETH. Before expansion qualify cold/faulted activation, claims, canonical/history/API/checkpoints, recovery and gas with unchanged50k/1M internal allowances, selected32M/full20% contribution and24M/full25% maintenance limits; smaller fresh claim batches remain necessary when required.
  - Qualify actual marketplace payment/recipient/currencies, token behavior, source-matching unsigned consumer and separately authorized rollout, maximum-state execution/provider/complete fees and independent audit; source tests and payload optimizations do not approve operation.

  </details>

<a id="task-pons-qualification"></a>

- [ ] **[Qualify the selected hookless ETH/ZZZ pool](docs/POOL_SELECTION.md)** - In progress. Final production-pool selection is deferred; the supplied pool remains authorized for isolated fork testing, including zero-active-liquidity and locally seeded-depth cases. Existing integration target: Robinhood v4 pool 0x5011...afe1b: native ETH/ZZZ, static 1.002% LP fee, no hook; observed combined fee about 1.101%. Runtime-pinned native admission, post-seal static fee-tier destinations and atomic same-actual-pair pool moves are implemented. ETH/WETH are different actual assets; current in-protocol moves remain native ETH/fixed ZZZ only. A different pair needs reviewed redevelopment after collective holder return, not an external-custody executor. Real routes, feeds, gas/operations, inventory and audit remain open. The new current-F6 controlled physical LP partition now passes on this test pool with explicit local funding and fixtures; the later composed partition adds finite single-asset Entry/NFT coverage with the same explicit fixture boundary. Actual-market approval stays open. See reports/pool-integration-20261120/REVIEW.md. The 12 December readback confirms zero active liquidity and 1.1010% directional fees. The 0.025 ETH quote loses 14.20% against own spot and 100/1,000 ZZZ cannot fill in reverse. No qualifying route emerged from the bounded venue screen. The supplied pool stays integration-only. [V10 launch observations](reports/CURRENT_REVIEW.md#v10-launch-dependency-qualification).

  <details>
  <summary>Acceptance criteria</summary>

  - Keep the recorded integration PoolKey(address(0),fixedZZZ,10020,200,address(0)), recomputed pool ID, creation/block/hash and dependency/runtime wiring. Production-pool selection is operator-deferred; the supplied pool remains authorized for isolated empty-state or explicitly seeded-depth testing only.
  - Qualify actual initialized static hookless native ETH/fixed-ZZZ destination, both-direction executable depth, independent prices/reference-band compatibility, complete contribution/settlement/gas/fees and actual current-owner ETH conversion; historical fee/depth observations do not approve launch.
  - Preserve current3% contribution/maintenance defaults, captured policies, stronger caller/venue bounds and separate gas. Fail closed on insufficient depth or incompatible bands; never subsidize a newcomer, relax a guard or automatically select/fund/admit a replacement.
  - Same-actual-pair fee-tier moves require admitted initialized destinations, actual Vault-owned LP, capacity and deliberate contribution/route cutover. ETH and WETH remain distinct; no external-custody/different-pair executor is restored.
  - Authenticate release inventory and matching keeper/API/consumer settings; separately qualify token/proxy controls, actual provider completeness and independent review. Preserve original configuration/observations and Anvil8902; synthetic prices/depth/roles/VRF or finite fork receipts are not external qualification.

  </details>

<a id="task-activation-assets"></a>

- [ ] **[Qualify ETH and ZZZ contributions only](docs/ACTIVATION_ENTRY.md)** - In progress. Only native ETH and fixed ZZZ are accepted. November9 unmodified-market fork100USD activation in each asset reverted atomically under recorded guards;5USD growth was blocked without a genuine active NFT. Traces distinguish configured1% pool/reference and2% per-swap floors from the2% total contribution cap and5% idle gate. Qualify actual independent prices, reviewed pool/venue settings, executable depth and separate gas; do not count synthetic depth or guard relaxation as acceptance. Fresh total contribution default is now3%/97%LP only; these recorded2% rehearsal conditions and all stricter swap/spot/idle guards remain explicit. Current F6 two-NFT supplied-pool integration now passes both assets for activation and growth under unchanged3%/32M-full20% safeguards with explicit controlled feeds/depth; this does not close actual-market or maximum-state qualification. See reports/pool-integration-20261120/REVIEW.md.

  <details>
  <summary>Acceptance criteria</summary>

  - Only native ETH and fixed ZZZ are inputs. Direct Entry3 forwards exact source allowance/native value to the fixed Vault using a seven-field Request; no preliminary conversion catalogue, receiver, wrapper input or routed Entry2 fallback.
  - Verify original conservative input, captured actual marginal-main-LP floor(default97% at3% loss), incumbent both-leg NAV, callbacks, dust/top-ups and nonredeemability. Freeze prices/limits before pull/balancing; preserve exact approvals, final fingerprints, atomically reverted source/LP state and entrant-only budget.
  - Governed minima default$100 activation/$5 growth, each at least$1 with growth<=activation, subject to stronger pool minima. Qualify both assets and complete balancing/LP placement at the actual selected minima, units, ticks, fees and independent prices; a$1 quote or synthetic depth is not$100 acceptance.
  - Keep the selected32M/full20% contribution candidate, legacy12M defaults,24M/full25% maintenance,50k balance reads/1M optional-currency allowance and every swap/spot/idle/caller/retained-value guard separate. Do not raise limits to force a route or count incumbent/idle funds as new LP.
  - Require exact runtime/parent/token/dependency and approved Vault-venue bindings, complete operation traces and economical actual depth/fees/provider support. Team responses, transport failures, tiny point quotes, historical lower-floor fixtures and local funding do not establish real qualification.
  - Qualify cold1,000-NFT/64-currency/two-LP/all-order workloads and complete consumer/wallet/operating admission; original refused fixtures/configuration and existing services/journals remain unchanged.

  </details>

<a id="task-fair-draw"></a>

- [ ] **[Assign fixed artwork and rarity at mint](docs/OPERATOR_MANUAL.md#fixed-artwork-at-mint)** - In progress. The selected fresh source assigns the next public artwork slot in the mint transaction. All 1,000 ordinal assignments and the 600 Commun / 300 Rare / 100 Legendary inventory pass the isolated check. Royalties retain rarity weights ×1/×2/×3 and start with activation. No randomness service is needed for this profile. Actual content publication and marketplace delivery remain open. [Fixed-artwork qualification](reports/CURRENT_REVIEW.md#fixed-artwork-at-mint-candidate).

  <details>
  <summary>Acceptance criteria</summary>

  - Review the exact fixed table and immutable content root. Publish the ordinal order before sale so buyers can see future rarities.
  - Verify the complete catalogue, instant mint assignment, exact rarity weights, mint-only pause and atomic rollback of artwork, payment and phase counters.
  - Verify the same-order successor preserves buyers, owners, assigned traits, unissued slots and financial rights. Require a closed sale and finalized royalty opening. Neither commit nor funded abort may reopen minting.
  - Keep earlier mint2 evidence and deployments unchanged. Verify real OpenSea metadata and checkout before release, with no pending reveal step in the fresh candidate.

  </details>

<a id="task-custody-composition"></a>

- [ ] **[Qualify collective LP return to NFT holders](docs/HOLDER_COLLECTIVE_EXIT.md)** - In progress. Implemented fresh accounting7/custody5: governance alone starts/closes terminal LP exit, allocates actual ETH+ZZZ by shares and submits isolated current-owner payout batches. Holders retain reward/royalty claims and exceptional principal fallback. Keeper principal_distribution is disabled on5; actual target gas/services and independent review remain open.

  <details>
  <summary>Acceptance criteria</summary>

  - Only governance starts paused terminal exit, closes both physical legs, allocates actual native ETH/fixedZZZ by exact per-NFT shares and submits bounded current-owner payout batches. No ordinary redemption, custodian/sweep/conversion exit or operator-selected beneficiary.
  - Final harvest preserves80/10/5/5; pending compound follows shares while earned LP/royalty rights, buyback reserves, quarantines/prefunds and holder principal stay separately backed. Retain transfers, future royalties and no double payout.
  - Rejecting/gas-consuming recipients cannot block other payouts; unpaid liabilities remain backed for current-owner fallback. Qualify1,000 distinct holders and mixed-wallet grouped sums, token/venue faults, batching and recovery at target gas.
  - Fresh custody5 disables/rejects keeper principal_distribution; earlier optional custody4 keeper distribution is historical only. Authenticate exact current graph/runtime/version, explicit API/keeper/lineage and separate principal/history/metadata; do not count payouts as earned fees.
  - Same-pair movement/parking is pre-exit only; current canonical replacement is permanently blocked after exit starts. Preserve old codecs/journals and qualify final-source residual/terminal interaction, actual services, maximum gas and independent approval.
  - For Ready, a paid allocation requires ETH or ZZZ originally positive. Keep single-leg and zero-unpaid cases distinct. Reconcile every ID after low-gas batch stops, even without a deferral event. The current owner can use fallback before any batch.
  - Reconcile actual post-receipt per-ordinal ETH and ZZZ against the reviewed allocation and current owner. Cover interleaved buckets, partial batches, zero shares and interrupted distribution.

  </details>

<a id="task-opensea-mint"></a>

- [ ] **[Qualify OpenSea primary mint integration](docs/OPENSEA_MINT.md)** - In progress. Qualify [standard OpenSea publication](docs/MINT_INTEGRATION_QUALIFICATION.md#v12-checkout-decision) first. Check an authentic [PUBLIC-only payload](docs/OPERATOR_MANUAL.md#review-public-separately-while-presale-support-is-pending) separately. Keep V12 Merkle TEAM and ALLOWLIST while exact prices, authority, timing and reserved supply lack a verified standard equivalent. Obtain supported publication, all three original checkouts and actual settlement evidence.

  <details>
  <summary>Acceptance criteria</summary>

  - Qualify the selected custom OpenSea path with the current Merkle design; preserve initial20free TEAM/500same-price AL(one per distinct listed address)/480public, unused AL rollover, unused TEAM reservation and lifetime original-recipient public limits. Counts/supply do not reset; standard signed adaptation is not selected.
  - AL/public price equals the governed gross price(default0.05ETH), gas separate. Authenticate pinned Robinhood SeaDropV1/runtime, accepted recipient/authority and exact single-hashed leaves/sorted Merkle pairs; prove gross/platform/net conservation and actual fee/payer terms.
  - Preserve zero-ETH dormant issuance, immediate ordinal artwork assignment, bounded phase books and atomic payment/receiver rollback, including a failure on a later receipt in the same batch. Qualify maximum launch gas separately.
  - Use mint3/helper1/ProtocolPolicy2/fixed-artwork canonical V12 and the existing three-argument NFT constructor. Canonical peers need matching artwork, content and SeaDrop identities.
  - Obtain OpenSea confirmation of custom Merkle proof delivery and typed Access publishing. Bind the actual drop and capture one original unsigned payload per verified stage. Record authenticated stage UUID/type/windows, reviewed caller, fee recipient and gross wei, then review the payload offline with the exact source capsule. Preserve buyer ownership, artwork/royalty weight and operating evidence in separately authorized execution qualification.
  - Offline review-mint checks saved public/Merkle calldata against reviewed source-bound manifest and normalized caller/minter/phase/quantity/time intent only; chain/runtime/authority/simulation/platform/readiness flags remain false. Changed self-source manifests need explicit rebuild/review, never edited hashes.
  - Keep inclusive team, allowlist and public windows strictly disjoint. Match the final public end to NFT mintEnd and preserve the one-hour royalty activation window, original-recipient/phase books and fixed5% ERC2981 request. Preserve the original journals, existing consumers and null public signing. Public transactions and sealing require separate approval.
  - Bind three independent stage IDs and exact UTC windows to one sale manifest. Require the original request price guard, payer, ABI/proof and gross wei including fee. Resolve absent or incompatible platform fields without rewriting captures. Recheck the royalty deadline and configured sale at a fresh confirmed hash.
  - Prioritize the standard signed TEAM and ALLOWLIST plus public flow. Compare who enforces each rule, owner and signer powers, revocation, exact prices, stage transitions, lifetime limits, reserved supply, support and recovery costs. Preserve the selected V12 Merkle path until an explicit switch decision and separate qualification.
  - Keep schema 2 public-only evidence separate from complete schema 1. Reject a signer-floor-only price, overlapping inclusive phases, paid settlement into protocol dependencies and release of any unused TEAM slot. Verify 13 TEAM and 400 ALLOWLIST permit 580 public with 7 still reserved.

  </details>

<a id="task-native-custody-recovery"></a>

- [ ] **[Qualify native ETH holder return and failed-payout recovery](docs/NATIVE_ETH_ARCHITECTURE.md)** - In progress. Native ETH/fixedZZZ accounting7 closes both physical legs to per-NFT holder backing without WETH, swaps or USD-feed dependence. Owner-selected fallback handles rejecting direct recipients; no external-custodian recovery remains.

  <details>
  <summary>Acceptance criteria</summary>

  - Close/park both actual native ETH/fixedZZZ legs without wrapping, swaps or USD-feed dependency; require reviewed raw-token minima and exact classified backing, not a promised USD-loss ceiling.
  - Allocate by per-NFT shares and pay current owners; failed direct recipients retain backed owner-selected fallback, without external-custodian recovery or an arbitrary operator recipient.
  - Preserve reward/royalty claims, transfers, terminal no-reopen behavior and old profile/journal identities; qualify actual token/venue/recipient faults, maximum target gas and independent operation.
  - After Migration Ready(principal allocated, payouts may remain), only validated deposits-disabled reserve-only venues may be restored for buyback; preserve unpaid owner backing and ordinary keeper/unpause/price/route/quality controls. Explicit both-zero raw-close floors and emergency sample/cooldown selections keep their separately reviewed contexts.

  </details>

<a id="task-post-seal-configuration"></a>

- [ ] **[Keep operational settings configurable after sealing](docs/POST_SEAL_POLICY.md#configuration-boundary)** - In progress. ProtocolPolicy2 and Portfolio2 bound future sale, contribution, gas, idle, display, range and buyback settings. Mint3 assigns fixed artwork at mint. Verify deployment-specific settings, permanent bindings and matching consumers. Keep earlier mint2 operating procedures scoped to their original builds.

  <details>
  <summary>Acceptance criteria</summary>

  - Permit only reviewed bounded future ProtocolPolicy2/Portfolio2 terms: mint/entry minima, distinct idle/gas/display limits, main-floor/gap and buyback ceiling. Preserve fixed token/core/parent identities and economic rights.
  - Randomness provider/lane/subscription/payment rotation applies only after every old draw finalizes; request settings remain3–200 confirmations/200,000–10,000,000 callback gas. Buyback USD operating/max ceilings use conservative upper input rounded upward; fixed ZZZ/reserve ownership and original pending words/order/quotas cannot change.
  - Bind explicit mint3/V12, all required helpers and both inert data children, reinvest1/raw-exit1 and current runtime/revision fingerprints; old capabilities do not appear through matching tuple lengths.
  - Direct Entry3/review2 captures caller loss maximum and exact scoped policy; changed/callback-mutated or stale terms invalidate unsigned reviews. Governance cannot widen a signed review silently.
  - Keep irreversible sale-end, sealed-binding, permanent reservation, terminal-exit and source-retirement boundaries. A setter is not a code/provider/worker/site rollout, and manual emergency bypass is explicit trusted governance, never an automatic fallback.
  - Qualify actual economic/provider/gas/consumer/operating consequences and independent approval before adoption; preserve original configurations, artifacts, services and journals.
  - After Ready, deposits-disabled configureNative may restore validated reserve-only venues while principal remains closed and unpaid allocations untouched; buyback still requires normal keeper/unpause/pricing/route/quality checks. Engineering bounds and same-block observations do not qualify economics or actual deployment.

  </details>

<a id="task-reviewed-contribution-policy"></a>

- [ ] **[Qualify caller-bound activation review policy](docs/EXECUTION_LOSS_POLICY.md#review-time-policy-binding)** - In progress. Fresh direct Entry3/review-policy2/Pricing2 bind both caller loss maximum and exact scoped entry fingerprint (minima/idle/revision), with matching accounting7 read/unsigned preparation. Stale/callback-mutated terms fail; actual website/deployment/route/provider qualification remains through poplint, with public signing disabled and old profiles preserved.

  <details>
  <summary>Acceptance criteria</summary>

  - Direct Entry3/review2/Pricing2 bind both caller loss maximum and exact scoped entry fingerprint(minima, idle and revision) before funds move; validate the same source/pair value through exact Vault execution. Caller maximum is0–1000bps; governed cap must not exceed it before pulls, while tighter current policy may apply. Direct owner-Vault calls are not reviewed-Entry calls, and this fingerprint does not freeze every price/range/strategy/dependency setting.
  - Reject stale, widened or callback-mutated terms and preserve allowance/native value, current-owner intent, atomic rollback and incumbent-backing isolation; governed limits cannot silently expand an existing signed review.
  - Use matching accounting7 graph/runtime/API/unsigned consumer and complete operation simulation; routed Entry2 and older public profiles remain explicit with no fallback.
  - Qualify actual destination/venues, independent prices, provider/fee/gas and poplint wallet/site deployment separately; public signing remains disabled and existing environments/journals unchanged.

  </details>

<a id="task-lp-execution-routing"></a>

- [ ] **[Reviewed best-route LP execution and operator-selected upkeep](docs/LP_EXECUTION_POLICY.md)** - In progress. Fresh optional execution-price1/LP-routing3 extends the fixed typed LP child/read-only math child and bounded reviewed-venue sizing with captured two-source bounds and exact actual-core output/full-state proofs. Ordinary single/hybrid replacements require an active main; entrant and explicit emergency policies stay separate. In ordinary captured execution a reviewed external reference may also swap, but cannot be the same-core principal destination. Explicit matching consumers, full-operation gas and real venue/source qualification remain open; omitted/0 retains LP2. The new supplied-pool partition exercises production direct swaps and Entry Manager.balance with one configured venue; it does not prove comparison among multiple live pools. See reports/pool-integration-20261120/REVIEW.md.

  <details>
  <summary>Acceptance criteria</summary>

  - Current optional execution-price1/LP3 uses fixed typed physical/math children and at most four reviewed actual-core venues, exact reciprocal runtime/parent/token wiring and bounded route sizing; omitted/0 and LP2 remain explicit historical profiles.
  - Solver defaults8iterations/200,000quote gas, governance4–12iterations/100,000–300,000gas; venue slippage1–1000bps remains separately governed. Exact output/impact after known fees, final raw deltas and atomic rollback persist; diagnostic500k quotes do not alter production limits.
  - Capture original two-source valuation, financial/caller/venue/idle limits and exact actual-core swap output/full-state proof plus later live source/control checks. A reviewed external reference may swap, but the same-core principal destination remains excluded.
  - Ordinary single/hybrid replacement must create a physically active main before/after callbacks; hybrid main>=60% and residual<=40% at captured post-cost value, with zero/one swap and bounded search rather than a global-optimum promise.
  - Preserve entrant-only budgets, at-most-one residual, all-leg accounting/harvest/close and exact tick/key/fingerprint/callback settlement. Ordinary, guarded/forced same-main and forced full replacement keep distinct timing and financial contexts with no automatic fallback.
  - Qualify comparison across actual multiple venues, post-close depth/fees, complete target gas/price/MEV economics and matching worker/consumer/operator adoption. A single configured local venue or synthetic depth does not establish best live routing.
  - Compound defaults3600seconds(governed600seconds–7days) after max(lastCompound,lastRebalance). Manual Vault.rebalance still needs its keeper grant; governance paused emergency is separate. Full normal-loop RPC/fee affordability and immutable original clocks remain required, not a stale cross-block cache or larger cap.

  </details>

<a id="task-rebalance-confirmation-buffer"></a>

- [ ] **[Add configurable rebalance confirmation buffer](docs/LP_EXECUTION_POLICY.md#requested-rebalance-confirmation-buffer)** - In progress. Fresh confirmation3 uses85%actual centre-to-boundary human-price threshold with independent same-side evidence,600-second sampled window/maxgap300,240-second source checks, hard initial12hours and60–300service jitter. Raw cooldown checks and late paid enrollment are implemented; exact operating inclusion/restart qualification remains open.

  <details>
  <summary>Acceptance criteria</summary>

  - Confirmation3 uses85% actual centre-to-main-boundary human ZZZ-in-ETH price distance with physical and independent reference on the same side; raw candidate, recorded readiness and manual geometry exception are distinct.
  - Retain600s sampled duration, exact300s maximum gap,240s source polling, hard initial12h cooldown and one durable60–300s jitter; raw checks continue during cooldown and paid enrollment starts only near eligibility.
  - Changed side/source/policy/revision/custody resets required evidence; preserve actual confirmed observations, pending-first reset/receipt recovery and deadline-driven polling. Samples prove recorded observations, not every intervening market price.
  - Compound yields to raw rebalance candidates; hourly harvest is independent. maxGap0 blocks sampled readiness without silently blocking deliberate geometry exceptions; optional width selection incompatibility remains enforced.
  - Qualify actual inclusion timing, independent-source outages, restart/role revocation/callbacks, gas and provider behavior without resetting clocks, widening gaps or treating local logical-time evidence as soak.

  </details>

<a id="task-lp-only-simplification"></a>

- [x] **[Simplify the current ETH/ZZZ release](docs/SIMPLIFIED_RELEASE.md)** - Implemented. Fresh accounting7 retains eight-word local Positions/direct governance2 and removed creator/bridge/external-custody paths. ProtocolPolicy2/Portfolio2 and fixed-artwork canonical V12 make current policy/implementation boundaries explicit; compatible parked handoff requires all physical legs closed. Historical deployments/readers/journals keep their original profiles.

  <details>
  <summary>Acceptance criteria</summary>

  - Keep fresh accounting7's eight-word local Positions, direct governance2, fixed native ETH/ZZZ admission and fixed-artwork canonical V12; retired creator, bridge, external-custody and routed Entry2 paths do not become current features.
  - Preserve explicit historical runtime/event/codec/journal profiles; tuple length, a new source checkout or a documentation link never upgrades an existing deployment or pending record.
  - Bind the same fixed ZZZ across source admission, immutable Buyback and holder return; no post-seal buyback retargeting, arbitrary recipient or issuer/chain executor.
  - Retain shared settlement, typed helpers, converter-specific custody, callback/backing/authority guards and exact source/build pins; qualify actual constructor arguments, markets, services and independent approval separately.

  </details>

<a id="task-immediate-governance"></a>

- [x] **[Immediate governance without timelocks](docs/GOVERNANCE.md)** - Implemented. The governance wallet now calls target modules directly. No timelock, scheduling/executor roles or generic controller executor remains. Two-step no-delay governance handover, guardian/keeper separation, immutable bindings and lifecycle/custody guards remain.

  <details>
  <summary>Acceptance criteria</summary>

  - Governance calls target modules directly; no timelock, queued operation, proposer/executor/canceller roles or generic controller executor.
  - Use two-step no-delay proposal/acceptance; zero proposal cancels, and preparation/frozen/retired lifecycle blocks handover. The wallet's own signatures and nonce policy remain external trust.
  - Preserve keeper/guardian separation, sealed immutable module bindings and custody/lifecycle checks; immediate governance has no advance-warning guarantee and still requires actual authority and independent review.

  </details>

<a id="task-operator-stop-controls"></a>

- [x] **[Independent mint and pool stop controls](docs/OPERATOR_MANUAL.md#stop-controls)** - Implemented. Governance can pause new NFT mints independently and disable pool deposits/operations without token, price or venue calls. Reopening still requires full pool validation; existing rights and lifecycle guards remain. The confirmed API reports mint pause separately.

  <details>
  <summary>Acceptance criteria</summary>

  - Distinguish mint-only pause, global PoPL pause, pool deposit/operation flags, converter/input stops, desired residual mode, Parked and terminal exit; disabling may not depend on token/feed/venue liveness, but reopening requires complete validation.
  - Use the current management matrix for mode changes, residual close, same-main consolidation, full replacement, idle recovery, park/resume and holder return; settings alone move no funds and cannot enable implicit force or reopen terminal exit.
  - Before manual work confirm pause and one canonical custody/main/bounds snapshot, obtain fresh exact-call simulation/floors, re-read changed settings and recover pending hashes; fixed LP bounds and live spot are distinct, and custodyHash does not commit every setting.
  - Keep ordinary full replacement, guarded same-main, forced same-main and forced full replacement separate. maxGap0 stops sampled-market readiness only; force checks14 alone does not promise active placement or an automatic fallback.
  - New bucket reservations must match VaultCanonical.bucketIdentity(pool), require complete Migration/validator binding and consume permanent bounded capacity; preserve existing registered aliases without inventing activation domains.
  - Rehearse actual wallet/operator/provider/gas and recovery behavior; source completion does not change sealed contracts or close release qualification.

  </details>

<a id="task-price-security"></a>

- [x] **[Dual-source USD checks and factual LP contribution security](docs/PRICE_SECURITY.md)** - Implemented. Undeployed pricing-V2 implementation requires two reviewed USD sources per priced asset. Entry freezes source/pair prices and contribution/venue limits before source transfers and Vault balancing; a fixed Oracle-created companion checks consistent NAV, conservative upper-input/lower-LP execution floors and unchanged final fingerprints/spot alongside exact physical LP/balance checks. Live source qualification and independent audit remain open. User-selected source disagreement tolerance is 3% (300 bps); the separate default 3% contribution execution floor still applies.

  <details>
  <summary>Acceptance criteria</summary>

  - Require two independently defensible USD sources per priced asset, exact source/runtime/round/decimal/age pins, bounded sequencer calls and 300bps agreement; matching addresses/answers or two ETH feeds on one ZZZ pool do not prove independence. No single-source, spot or peg fallback.
  - Freeze original source/pair prices and contribution/venue terms before source pull or Vault balancing; preserve conservative upper-input/lower-marginal-LP measurement, final fingerprint/spot/callback checks and incumbent NAV isolation.
  - Current contribution default is300bps/97% actual marginal LP ($97/$4.85 from exact $100/$5 conservative upper values), maintenance300, conversion100, additional loss100 and source agreement300bps; gas, caller, pool-spot, swap and retained-value guards remain separate.
  - Use explicit execution-price1/LP3 for reviewed reference-as-swap with exact actual-core output/full-state and later live control proofs; preserve historical LP2/single-source/epoch profiles rather than inferring capabilities by failure.
  - Qualify actual fresh publication, upstream controls/liveness, independent ZZZ paths, complete routes/depth/fees/gas and matching consumer adoption; historical substituted-source gas or local size passes do not qualify them.

  </details>

<a id="task-nft-lifecycle"></a>

- [x] **[Minting, activation & NFT ownership](src/ZZZVault.sol)** - Implemented. 1,000-NFT cap; direct mint defaults0.05ETH and activation defaults$100 original value, now future-governed with reviewed policy fingerprints. Captured actual marginal-LP floor defaults97% with the3% contribution limit, governance ceiling10%, gas separate. Ownership and funded rights follow the NFT.

<a id="task-reward-ledgers"></a>

- [x] **[LP fees & separate royalty shares](docs/ECONOMICS.md)** - Implemented. Funded80/10/5/5 LP allocation preserves raw-unit carry/incumbent flush and equal activated collective shares. Fresh accounting7 assigns every ALLOCATED LP unit through exact share/membership trees; royalty4 separately assigns original-currency rarity1/2/3 units. Current-owner claims and same-NFT conversion preserve both components; actual ETH conversion routes remain separately qualified. The current supplied-pool fee extension independently reconciles actual receipts/splits/reserves and current-owner direct ETH/ZZZ payouts; all allocated LP liabilities drain while classified reserves/carry remain backed. See reports/pool-fees-20261121/REVIEW.md.

  <details>
  <summary>Acceptance criteria</summary>

  - Allocate actual received LP fees once at80/10/5/5: bucket-share individual rights, one equal activated collective membership, separate compound and buyback reserves; preserve split carry and incumbent checkpoint ordering.
  - Fresh accounting7 assigns every allocated LP unit through whole-unit share/membership books; royalty4 separately uses original-currency rarity weights1/2/3. Keep zero-cohort/unallocated funds and historical fractional profiles distinct.
  - Claims pay already funded current-owner entitlement, never reallocate, compound or burn. Mode changes/top-ups do not duplicate membership, deactivate an NFT or fabricate income; include both physical legs and all backing classifications.
  - Reinvestment, burn and same-NFT earned conversion are separate guarded jobs. Qualify actual token/burn/wrapper/routes, economical thresholds, waiting time, backlog, gas and operating behavior without spending principal or another ledger.

  </details>

<a id="task-lp-exact-unit-allocation"></a>

- [x] **[Assign every allocated LP reward unit](docs/EXACT_LP_ALLOCATION.md)** - Implemented. Fresh accounting7 integrates whole-unit LP books with authenticated Vault/Membership hooks, current-owner claims, same-NFT conversion and lossless raw accounting; fixed-artwork V12 retains the V10 full-node LP records. Original profile7/schema16/source9 readers and actual event/getter replay reconcile exact rights. Local host/canonical/consumer verification is source-scoped; target maximum-workload gas, operating rollout and independent audit remain release work. A new eager Q128 prefix/extension replay matches the saved two-NFT real-core fee and transfer/claim journey, preserving dynamic-weight phase rather than adopting the old reset model. This finite proof does not replace larger workloads. See reports/pool-fees-20261121/REVIEW.md.

  <details>
  <summary>Acceptance criteria</summary>

  - Conserve fixed80/10/5/5 receipts, bucket shares, equal activated membership, current-owner unpaid rights and separate principal/compound/buyback/royalty backing; assign every allocated whole unit while retaining explicit zero-cohort/orphan rules.
  - Settle both asset books under old weights before authenticated Vault/Membership post-write synchronization; no top-up collective dilution, entrant subsidy, clock reset or loss of prior rights on zero weight.
  - LP assets are native ETH and fixed ZZZ only, bound before seal. Claims/router batches preserve exact components and atomic payout rollback; conversion credits the same NFT/components in ETH without new income or redistribution at current weights.
  - V12 retains the full LP domain. seed every weight first, then preserve raw node pending/high/low phases and direct credits, exact totals/backing, prefund exclusion and funded abort. RewardsCanonical remains a fixed typed companion, not an arbitrary executor.
  - Authenticate LP-allocation1, exact graph/runtime/consumer/history/checkpoint pins; reject implicit6/V8/fractional conversion and checkpoint1 reuse. Keep maximum-workload gas, provider/recovery/operating adoption and independent review open.

  </details>

<a id="task-shared-custody"></a>

- [x] **[Shared LP, maintenance & custody controls](docs/ARCHITECTURE.md)** - Implemented. One shared LP per pool/strategy serves many NFTs. The local four-historical-bucket safety bound, permanent allocations, pool-level upkeep, governance approvals, parking and guarded resumption are implemented. Ordinary rebalances now also enforce the captured aggregate fixed-start-price cap(default3%, governance maximum10%) and separate captured maintenance idle ceiling(default5%, governed0–40%); gas is separate. Approved range changes can now trigger the ordinary keeper rebalance at a flat price after cooldown; successful application clears the mismatch. The registry now restricts new activations/top-ups to one contribution pool at a time, while preserving governed future switches and historical custody.

  <details>
  <summary>Acceptance criteria</summary>

  - Use one contribution pool at a time and at most four lifetime historical/reserved buckets; many NFTs share the Vault-owned main and optional one residual in the same native ETH/fixed-ZZZ pool.
  - Preserve permanent bucket identity/reservations, both-leg custody/NAV/harvest/close, nonzero dust funding/settlement, incumbent reward exclusion and deliberate contribution-pool cutover after a validated move.
  - Maintain captured fixed-start-price ordinary maintenance loss(default3%, maximum10%), separate maintenance idle ceiling(default5%, governed0–40%) and gas; reviewed range changes may apply after cooldown without resetting old rights.
  - Retain explicit old codecs/journals, governance approvals, raw parking and fully guarded resume; qualify actual venues, workloads and operating behavior separately.

  </details>

<a id="task-typed-v4-conversion"></a>

- [x] **[Typed v4 earned LP conversion routes](docs/TYPED_V4_ROUTES.md)** - Implemented. Parent-bound static hookless single-hop conversion is implemented for already-earned LP balances, with actual native settlement, exact prefund/callback guards and explicit converter/keeper profiles. Current royalties stay in their original currencies; earlier royalty-converting profiles remain historical. Fresh Entry3 has no preliminary conversion routes or executor child; Vault balancing is separate. Actual market, feed and operating qualification remain open under the linked settlement/service tasks.

  <details>
  <summary>Acceptance criteria</summary>

  - Use parent-bound static hookless single-hop typed v4 routes for already-earned LP balances, exact native settlement, prefund isolation, authenticated callbacks, exact approvals/deltas and explicit converter/keeper runtime profiles.
  - Preserve per-NFT original entitlement and separate principal/reserves; current royalties remain original-currency and direct Entry3 has no preliminary conversion route or executor child. Historical royalty-converting profiles remain explicit.
  - Qualify actual market/independent prices/token-wrapper behavior/complete fees and economical operating gas under the LP-settlement task; route implementation alone authorizes no adoption.

  </details>

<a id="task-governed-loss-limits"></a>

- [x] **[Governance-adjustable execution-loss ceilings](docs/EXECUTION_LOSS_POLICY.md)** - Implemented. All three categories are configurable after sealing by immediate governance, up to a hard 10%. Defaults stay 3% contribution, 1% conversion and 3% maintenance. Captured policy, original pending custody floors, independent caller/venue guards and separate gas remain.

  <details>
  <summary>Acceptance criteria</summary>

  - Defaults remain3% contribution,1% conversion and3% maintenance; immediate governance may change each deliberately after seal only within its hard10% ceiling, with gas separate.
  - Capture the applicable policy before callbacks and preserve original pending/custody floors, exact actual marginal-LP measurement and stronger independent caller/venue/spot/swap/retained-value checks. A paused governance-only emergency can explicitly bypass selected financial checks and risk nearly all principal; normal ceilings are not unconditional protection against governance. Preserve the independently binding emergency retained-check and final aggregate maintenance denominators.
  - Re-read policy/revisions, invalidate stale unsigned reviews and qualify selected real economics before rollout; no quote failure permits automatic widening or journal rewriting.

  </details>

<a id="task-liquidity-placement-idle"></a>

- [x] **[Bounded placement and attributed-idle reinvestment](docs/IDLE_AND_DUST.md)** - Implemented. Bounded placement and attributed-idle reinvestment are implemented. Fresh Budget compound4/maintenance3 uses its own governed interval after max(lastCompound,lastRebalance). The worker waits below the main85%adjustment threshold with no pending geometry, including during rebalance cooldown. Hourly harvest/holder claims stay independent. Idle-only scheduling and actual-currency thresholds remain opt-in operating qualification; contribution3%/conversion1%/maintenance3% defaults remain.

  <details>
  <summary>Acceptance criteria</summary>

  - Retain bounded actual-main placement, attributed idle ownership and both-leg NAV; incoming contributions use only entrant funds and cannot spend incumbent compound/residual/reward backing or reset rebalance geometry/clocks.
  - Compound4/maintenance3 uses its independently governed interval after max(lastCompound,lastRebalance). Automation waits for an in-range main below the85% adjustment threshold and no pending geometry, including during rebalance cooldown; harvest/claims remain independent. Compound defaults3600seconds, bounded600seconds–7days; idle-only may stay off when no fresh reserve exists. Review useful reinvestment and the separate whole-bucket5% ceiling without making entry depend on subsidizing old idle.
  - Keep captured contribution3%/conversion1%/maintenance3% and separate idle/utilization/gas controls, raw-currency thresholds, exact dust classification and meaningful rollback/refusal behavior.
  - Idle-only scheduling and actual-currency economics are opt-in qualification, not automatic activation. Qualify target fees/depth/keeper/provider behavior and retain reviewed mode/revision/source identities.
  - Open dependency-qualified question: determine whether an admitted mutable token/Permit2/periphery callback after final harvest can net new fees against an LP increase debit. No accounting effect/unprivileged exploit is reproduced and ordinary transactions cannot interleave atomically; retain the question without silently changing accounting.

  </details>

<a id="task-adaptive-range-policy"></a>

- [x] **[Reviewed keeper selection of ZZZ-price ranges](docs/RANGE_POLICY_UPDATES.md)** - Implemented. Explicit version1 orientation supports ZZZ priced in ETH while preserving legacy raw-ratio profiles. Default-disabled governance policy lets the keeper select only±25%/±50% using reviewed displacement, configuration and cooldown rules; ordinary guarded rebalance applies physical ticks separately. Scoped range/fuzz, API/keeper and normal-size verification is recorded; no production thresholds or service activation are assumed.

  <details>
  <summary>Acceptance criteria</summary>

  - Explicit orientation1 measures ZZZ priced in ETH; preserve separately declared historical raw-ratio profiles and exact tick/spacing/rounded-bound validation.
  - Default-disabled keeper selection is restricted to reviewed±25%/±50% widths, displacement/configuration/cooldown policy and atomic governed application; policy choice is distinct from physical LP execution. For the selected operating policy the operator manually chooses±25%/±50%; automatic selection remains implemented but disabled, not silently enabled by this completed task.
  - Preserve ordinary financial/custody/price guards, independent-confirmation incompatibility rules and pending-first recovery; actual thresholds/market economics/provider/gas and separately authorized service activation remain open.

  </details>

<a id="task-callable-reference"></a>

- [x] **[Explain callable contract reads and writes](docs/V12_CALLS.md)** - Implemented. The complete [V12 call sheet](docs/V12_CALLS.md) maps 948 functions, 40 constructors and 13 receivers across 40 contracts to inputs, outputs, examples, permissions and capsule declarations. The earlier generated tables and zero-gap result apply to their original source only.

  <details>
  <summary>Acceptance criteria</summary>

  - Cover the exact current public reads/writes, constructors/receivers, outputs, tuples, permissions, value/units, examples and irreversible/recovery boundaries with no annotation gap; bind generated references to current source/ABI.
  - Distinguish operator governance, current-owner claims, restricted keeper, constructor-fixed children and authenticated module/callback work; templates and read hashes are not execution permission.
  - Preserve exact historical counts/source profiles as provenance rather than current coverage; synchronize affected references/operator examples after real source changes without inventing qualification.
  - Recheck the capsule-generated sheet and the 80 V12 record layouts. Keep the SeaDrop sale commitment separate from operator review hashes.

  </details>

<a id="task-manual-reference-swap-proof"></a>

- [x] **[Preserve safeguards for manual swaps through a price reference](docs/REFERENCE_SWAP_EXECUTION.md)** - Implemented. Priced manual C/D now use a whole-operation captured vector and exact caller-selected actual-core swap/output/full-state proof. Live source/control/callback validation remains. Original inputs/masks/floors, governance-only permission, unpriced recovery choices and defaults stay. Fresh exact pins/reviews required; no automatic deployment or adoption.

  <details>
  <summary>Acceptance criteria</summary>

  - Priced manual C/D captures the whole-operation original valuation/limits and exact caller-selected actual-core swap/output/full-state proof; keep later live source/control/callback validation.
  - Preserve governance-only paused authority, exact custody/main/bounds, original mask/floors/minimum liquidity/expiry and unpriced recovery choices; no new authority, automatic force or recipient.
  - Require fresh exact runtime/configuration pins and reviewHash after changed state/settings; simulate the precise call and recover any pending hash before adoption. Full actual gas/provider/operator qualification remains separate.

  </details>

<a id="task-manual-emergency-rebalance"></a>

- [x] **[Manual paused-governance LP recovery](docs/EMERGENCY_REBALANCE.md)** - Implemented. Implemented and locally verified in fresh accounting7/emergency capability2. Governance alone, while paused, reviews an exact custody-bound close/optional swap/redeploy with per-call retained-check mask. No ordinary keeper fallback, external recipient or terminal reopening; financial bypass expressly accepts near-total economic-loss risk.

  <details>
  <summary>Acceptance criteria</summary>

  - Only governance while paused may prepare exact custody-bound close/optional swap/redeploy with explicit retained-check mask, raw floors, minimum liquidity and expiry; authenticate both-leg live liquidity-sensitive fingerprints.
  - Preserve structural ownership/accounting/callback/settlement and same-pair recipient constraints; no keeper fallback, external beneficiary, terminal reopening or source-journal mutation.
  - Disclose each financial/timing bypass and near-total economic-loss risk. Bit16 does not imply bit1; Active and Parked masks/contexts remain separate, and checks14 alone does not promise active placement.
  - Rehearse current exact guarded/forced paths and failures with fresh pins/reviews and actual gas/provider/operator acceptance; preserve failed attempts and independently reconcile known transaction hashes before retry.

  </details>

<a id="task-passive-inventory"></a>

- [x] **[Bounded optional main-plus-residual LP adjustment](docs/OPERATOR_MANUAL.md#portfolio-management-controls)** - Implemented. Implemented locally in explicit accounting7: default main-only, optional active main>=60% and one residual<=40%, latest half-side width default5000bps,85%centre-to-boundary trigger,600/240/300sampled confirmation,60–300service jitter and hard initial12hours. Both-leg accounting/recovery/readers/keeper are integrated under their explicit profiles; V12 consumer admission is separate; actual release qualification remains separate.

  <details>
  <summary>Acceptance criteria</summary>

  - Default main-only; optional one residual in the same Vault-owned native ETH/fixedZZZ pool. Both actual legs count in NAV/harvest/close, while entrants increase main only and preserve incumbent backing/geometry/clocks.
  - Whole replacement requires active main>=60% and residual<=40% at captured post-cost value; these are admission constraints, not perpetual weights. Residual defaults to half-side5000bps with positive spacing gap; governance reviews bounded geometry and main-floor settings.
  - Retain85% physical/reference same-side trigger,600/240/300 sampled confirmation, durable60–300s jitter, initial12h and separate compound/harvest timing; deliberate reviewed mode/range changes retain their distinct exception.
  - Enable/disable changes desired mode only; mixed/filled residual stays accounted until guarded adjustment. Separate residual-only close, same-main reinvestment, full replacement, park/resume and terminal return preserve shares/current-owner rights and exact nonces/clocks.
  - Authenticate accounting7/portfolio2/custody5/Entry3/mint3/V12 graph and actual typed helper versions; old5/6/source9/service profiles remain unchanged. Qualify real markets, multiple venues, maximum gas, faults and independent operating adoption.
  - Separate main-width work remains pending. Desired enable-disable-enable revisions stay monotonic; enabled mode may legitimately have no residual when natural placement suffices. Re-read the actual main after replacement; same-main consolidation is not recentering or a future-active promise.

  </details>

<a id="task-royalty-factory-gas"></a>

- [x] **[Reduce fixed royalty factory deployment gas](docs/FACTORY_CODE_STORAGE.md)** - Implemented. Fixed creation bytes move from SSTORE into two immutable REVERT-prefixed data contracts, with exact part/whole authentication and unchanged typed receiver code. Fresh schema14 makes both addresses explicit; no accounting or authority change.

  <details>
  <summary>Acceptance criteria</summary>

  - Store fixed typed royalty creation bytes in exactly two immutable REVERT-prefixed data children with exact part/whole hash, length and returned-code authentication; no caller-provided code/salt/recipient or new custody authority.
  - Current F6 explicitly selects payload6/allocation2/code-storage2 and exact build/runtime/data pins; payload3/4/5 and older inventory schemas remain historical, not upgraded storage.
  - Preserve royalty accounting, receiver/controller/parent bindings and normal runtime/initcode gates; qualify actual constructor arguments/fees/gas and final release observation separately.

  </details>

<a id="task-pool-spot-price-source"></a>

- [x] **[Optional external-pool spot × ETH/USD valuation reader](docs/POOL_SPOT_PRICE_SOURCE.md)** - Implemented. Read-only native-v4 spot composite for the existing dual-source Oracle. Current main placement stays unchanged; exact pool/runtime/round/liquidity checks and original ETH timestamps bind the snapshot. No TWAP, automatic highest-TVL switch, source admission or environment change. Actual market/second-source qualification stays open.

  <details>
  <summary>Acceptance criteria</summary>

  - Use the selected read-only native-v4 spot×ETH/USD composite inside the dual-source Oracle, preserving exact pool/runtime/orientation/round/liquidity checks and original ETH timestamp.
  - Spot is selected for both placement and independent valuation; no automatic TWAP, highest-TVL switch, source admission or principal-destination change. Exclude PoPL LP from independent external depth and retain same-core principal-reference restrictions.
  - Qualify actual independent ZZZ paths, ETH source/updater/funding/liveness, two-way executable depth and price agreement; two ETH feeds sharing one ZZZ pool do not establish independence. Existing source/configuration/environment stays unchanged absent reviewed adoption.
  - Changed pool/source/age/depth requires a separately reviewed replacement reader and governance setDualFeed; preserve append-only policy/ordinal,3% agreement and execution/custody guards rather than inventing freshness or updating an immutable reader in place.

  </details>


## Backend

The data and services behind the app.

<a id="task-activation-quotes"></a>

- [ ] **[Complete activation & top-up quotes](docs/ACTIVATION_PREPARATION.md)** - In progress. Fresh direct Entry3 prepares ETH/fixed-ZZZ activation and growth with a seven-field Request, exact unsigned calldata, captured pricing2/review-policy2, factual marginal-LP measurement and network gas separate. Entry no longer converts the entire input before Vault balancing. Default contribution loss remains3%, governance ceiling10%; current deployment/source/runtime, actual feeds, reviewed Vault venues and provider tracing still need qualification. Historical routed Entry2 remains explicit and incompatible, with no fallback. Operator-selected32M/full20% preparation is available as a non-live candidate;12M defaults and24M maintenance remain, with actual provider/fees/workloads still unqualified. [V12](docs/ACTIVATION_PREPARATION.md#v12-entry-review) pins the read configuration and reconciles exact entrant settlement in both simulated traces.

  <details>
  <summary>Acceptance criteria</summary>

  - Prepare exact seven-field direct Entry3 ETH/fixed-ZZZ activation/growth with current owner, matching graph/runtime/selector/parent and scoped caller/policy fingerprint; reject routed Entry2 or missing/historical helpers instead of fallback.
  - Check actual governed minima(default$100/$5 and stronger pool minimum), conservative original value and97% default marginal-main-LP floor before approval/trace. Missing allowance produces only exact approval/reset and requires fresh preparation after confirmation; no state override, signer or broadcast.
  - Require complete canonical-hash callTracer-with-logs and estimation for exact Entry/Vault/Manager source value, approved balancing venue, typed child calldata/value/output, source budget and final callbacks/physical LP. Preserve sqrt/tick/fee consistency, current LP IDs/geometry and exact rollback/approvals.
  - Display confirmed currentLPValue, marginal new LP, funded claims, cooldown and known scheduling separately; missing valuation/execution time stays unavailable. No simulation failure permits wider floors, known-failing submission or incumbent subsidy; reverted transactions may still spend gas.
  - Use fresh full estimates and exact full20%-padded calls under the reviewed contribution budget(selected32M candidate, legacy12M defaults);24M/full25% maintenance and50k/1M internal allowances remain separate. Historical20M/point-quote/body arithmetic is not a new provider limit or qualified envelope.
  - Qualify both actual$100/$5 paths, independent feeds, two-way depth, cohorts/callbacks, complete inclusive data/execution fees, numerical transaction/block/RPC/trace capacity and actual Linux/HTTP/ingress deadlines. Limited history, a paced probe or anonymous endpoint is not lifetime/archive/provider-plan acceptance.
  - Retain explicit synthetic depth/VRF/price seams and original refusals; qualify cold1,000-NFT/64-currency/two-LP/all-order workloads and matching website/wallet/provider deployment separately with public signing disabled.
  - Bind projection_sha256 and independently verify original identity, enrolled weight, entrant-only plan, route, range, execution revision, quote, signed deltas and exact settlement. Prove V12 on actual provider traces after controlled verification.

  </details>

<a id="task-financial-history"></a>

- [ ] **[Qualify processed earnings & current-price USD](docs/EARNINGS_HISTORY.md)** - In progress. Fresh7 supports raw replay, original-deployment checkpoint2 and authenticated-lineage checkpoint3. One cumulative exact epoch cursor preserves LP trees/pending/high-low phase/direct credits and original-currency royalty tickets; completed local payout books remain separate. All later handoffs and the full24-hour window stay raw. Explicit offline import now extends reviewed compatible exact2/shorter3 prefixes. Offline history backup/verify/separate restore now preserves every retained row and exact checkpoint/review bytes without changing accounting, full24h or limits. Other consumers, actual archive/off-host/host and lifetime workloads remain unqualified. A controlled 1,000-NFT/three-epoch recovery rehearsal now verifies exact local results and bounded chunk coverage; actual provider and lifetime/host qualification remain open. Optional read profile2 removes the NFT/currency cross-product; actual provider/F6/site adoption remains open. R10 exact-unit/full24h grouped proofs now pass the controlled1000NFT/66descriptor/eight-card complete-wallet journey and independent raw totals within120s. Provider/lineage/concurrency and reviewed adoption remain separate; no financial state is cached across requests. [V12 evidence](reports/CURRENT_REVIEW.md#v12-backend-integration) covers a new three-NFT checkpoint, complete 24-hour replay and separate restore under synthetic RPC. Maximum V12 and live archive proofs remain open. V12 Ubuntu checked all 17 currency pages and the full 86,400-second window on a synthetic 6,400-event history. Real ingestion, moving heads and predecessor coverage remain open.

  <details>
  <summary>Acceptance criteria</summary>

  - Keep exact earned/claimable/claimed semantics: individual LP+equal collective+royalties, original raw assets valued at today's confirmed prices, never historical USD. Claims/conversions/imports/principal return are not new income, and funded receipts do not prove organic yield.
  - Require complete deployment-to-present seven-emitter and same-chain lineage ingestion, canonical ancestry/retirement cutoffs, exact transaction/log ordering and complete same-snapshot priced components. Allow equal L2 timestamps and valid legacy index gaps, but reject contradictory interleaving/prefix times, duplicate/nonfinite/malformed data and missing native rows; missing coverage/prices/chunks stay unavailable, never zero.
  - Keep bounded replay/audit windows(up to128blocks/10,000logs), existing work/request limits and complete86,400s raw suffix. Head checks do not prove dust-only receipts; do not truncate history, repair timestamps or accept unauthenticated cached totals to reach lifetime limits.
  - Checkpoint1 stays accounting6-only; reviewed checkpoint2 preserves exact7 trees/pending/high-low phase/direct credits/tickets and all-NFT owner/share/component/paid reconciliation. Checkpoint3 adds exact epoch/cursor lineage with raw later events; other readers remain full replay. Rebuild/review/re-pin after semantic-source changes, preserving original DB/WAL/checkpoint/review bytes.
  - Offline prefix import authenticates an approved exact2/shorter3 prefix, full ordered extended graph/handoffs/cursors and identical ETH/fixed-ZZZ pair using unchanged strict readers; no source-hash override, limit increase, pruning or automatic adoption. Exclusive two-file publication is not jointly atomic: preserve partial outputs.
  - History backup parses strict current7 config without network, snapshots all retained SQLite rows/committed WAL and exact checkpoint/import-review bytes, binds14 semantic pins/public anchors/fixed sanitized paths/external manifest trust, enforces bounds before writing and restores independent new files only; readiness stays false.
  - Consumers must completely assemble fixed-block NFT/currency pages with exact identity/order/count/digest and final raw/component/USD/freshness proofs. Large cross-products may leave earnings unavailable while holdings remain complete; no limit or stale-snapshot bypass.
  - Qualify actual complete archive/authenticity, reorgs, Unix SQLite/storage/WAL/restore/off-host behavior, lifetime/max-currency/all-bucket latency and matching consumer/service adoption; controlled1,000-NFT/three-epoch recovery and thin wallet freshness margins remain finite evidence.
  - Optional wallet_read_batch1/profile2 separates16-ID ownership/LP pages from four-currency complete-wallet earnings:1000NFT/65–66descriptor core reads80 versus1071. Preserve per-NFT exact-unit/current-owner/history/paid proofs and full86400s; fixed constructor-only STATICCALL gas/cache/request bounds and no public signing. Qualify actual F6/V10/provider/max-lineage/freshness separately; rebuild/review/re-pin matching checkpoints without rewriting old artifacts.
  - 27November approved500k LP reads/three-NFT groups retain24M total and all API/financial limits. Actual normal32NFT/65-currency checkpoint construction passes3098reads/6194POST/5.400401s with exact rights; original failures remain. The original eight-card Source10 journey expires after33requests/117.628s before final assertions. New request-local raw/digest reuse completes the actual32NFT/66-descriptor wallet plus eight cards in83.708s/36GETs with independent raw totals and final freshness; all limits remain. First83.825s capture remains NONPASS from artifact size, followed by output-only bounded capture correction. This finite fixed-head local pass does not qualify full1000F6/lineage/provider/moving-chain operation; CWR09 now has separate explicit fixed-block source and finite moving-head proof; sustained/provider/maximum acceptance stays open. Use the source-scoped F6/consumer/provider outcomes in reports/CURRENT_REVIEW.md. The1000NFT/66-descriptor model fits individual requests but17pages take121.438s without physicalHTTP; those earlier sources do not qualify complete120s/maximum-normal-F6. The newer R10 finite normal1000-NFT/66-descriptor/eight-card pass is recorded in the current review; lineage/provider/concurrency/adoption remain open.
  - CWR07 acceptance: qualify the genuine normal1000-NFT/66-descriptor wallet and eight cards within actual120s including final independent raw totals/canonical checks and full86400-second history. Retain every own monetary/identity/code/pin proof, 15-ID completed groups, source-bound reviewed catalogue/checkpoint, typed default-off admission/summary selectors, independent metric unavailability and unchanged request/cache/gas/memory/queue/signing limits. Keep original failures/source scopes; do not relabel old checkpoints or repeat passed construction/suites. Correctly bound wrapper gas and matching browser-prefix routing are required. Provider, lineage, residual, concurrency and site/service/checkpoint adoption remain separately qualified. Current finite outcomes: reports/CURRENT_REVIEW.md#maximum-wallet-follow-through-cwr07.
  - Rebuild the V12 reader from reviewed sources. Verify the separately retained external runtime catalogue, new checkpoint, full day and all-time parity, reorg refusal and restored identity. Qualify maximum dimensions and real same-chain predecessor coverage separately.
  - Compare new V12 source-bound checkpoint2 and raw history against complete wallet and individual proofs, including transfers, claims and unavailable currencies on the chosen provider.

  </details>

<a id="task-host-services"></a>

- [ ] **[Host and monitor the API & indexer](docs/FRONTEND_API.md#local-operation-and-verification)** - In progress. API/indexer source has bounded requests and confirmed ancestry. The November4 audit snapshots/validates the original indexer anchor and streams ownership replay;33affected Python checks pass. Current-profile offline history backup/verification/new-directory restore is implemented; actual service installation, complete history, storage/off-host/host recovery, ingress, monitoring and sustained operating qualification remain open. A controlled 1,000-NFT/three-epoch recovery rehearsal now verifies exact local results and bounded chunk coverage; actual provider and lifetime/host qualification remain open. R10 isolated Ubuntu35GET maximum journey passes98.230088s with final age102.712s/120s. Passed construction/review/micro are reused byte-exact; new real-UTC anchor/indexer catch-up and bounded exact-port/PID/inode readiness precede full read. All owned lab units stop; existing services/environments/journals/signer/paused monitor remain. Provider/concurrency/sustained memory and adoption stay open. R11 isolated mixed four-worker checks pass16.216s with481.207/512MiB charged peak; separate HTTP2/third429/disconnect/stock30s timeout and same-supervisor recovery pass41.836s. All kernel memory.events are zero, actual exits0 and owned groups/node stop. Source/checkpoint/provider/sustained/adoption scopes stay distinct; no journals/services/heartbeat change. On 12 December, two more public RPCs refused the first read. Managed QuickNode and Chainstack archive are separate plan-review candidates. Identical canonical estimate/trace, archive/proof horizon, capacity, failover and complete fees for the V12 launch remain open. [V10 launch observations](reports/CURRENT_REVIEW.md#v10-launch-dependency-qualification). [Regional Ubuntu checks](reports/CURRENT_REVIEW.md#v12-regional-archive-checks) confirmed Frankfurt historical reads on NodeFlare and 16 controls on a retained Pinax connection. NodeFlare public fails the daily quota. Screen a provisioned regional archive plan and verify all four helpers, peak capacity and complete wallet latency. Use the [new traffic model](docs/OPERATOR_MANUAL.md#screen-a-robinhood-wallet-provider) for the grouped reader. RPC method quotas remain unchanged.

  <details>
  <summary>Acceptance criteria</summary>

  - Deploy only matching reviewed API/proxy/frontend/indexer/configuration/runtime profiles; read/preparation API never hosts a signer, public configuration stays null and unconfigured integration cannot use demo data or expose local Anvil.
  - Qualify actual Linux/TLS/default-host/CDN/origin policy, strict Nginx GET/unsigned-preparation allowlists, client identity/shared-NAT fairness, rate/concurrency/connection/body/response/work limits, bounded independent workers and aggregate provider quotas.
  - Qualify explicit redundant RPC/archive/trace endpoints with chain/genesis recheck, canonical-hash logs/traces, discarded Approval(0) witness, numerical32M/24M/full-operation/fee capacity and exact gas/time/body/rate/trace-weight/plan/SLA/submission terms. The [public RPC matrix](evidence/canonical-v11-maximum-screen-20261212/RPC_CANDIDATES.json) has split capabilities. Require the complete path on the intended authenticated endpoint. A refusal does not establish missing state or archive completeness.
  - Require complete deployment/predecessor backfill, exact runtime/ABI/semantics/retirement-cutoff history, raw reconciliation and independently proved bounded rollback. Invalid/duplicate logs, bad start anchors or poisoned DB evidence must be preserved; configuration edits never authorize guessed rollback or silent repair.
  - Qualify DNS/headers/chunk metadata/stalled-read containment, progress watchdog/failover, worker disconnect/termination and sanitized total timeout handling; a socket timeout is not a total work deadline. Never return partial financial results or leave backend work after timeout.
  - Qualify actual SQLite/WAL/index build/disk backups, canonical source-bound checkpoint rebuild, full raw-day retention, independent new-file restore/off-host fencing and lifetime/max-lineage load; preserve partial outputs and original DB/journals/services.
  - Define supervised restart/start-limit/lock/key/receipt recovery, sanitized structured logs/retention, real off-host/host-down alerts and sustained operation under actual host/provider limits. Keep the dedicated10/25/100 campaign user-deferred; installed legacy or finite model recovery is not current production qualification.
  - Capture final diagnostic/physical vectors before stopping dependent nodes; after interruption continue saved status/stop/export only, with no source restart/resend or result relabel. Preserve Anvil8902/sites/services and user-paused heartbeat; separate source publication, adoption and independent approval.
  - CWR07 acceptance: qualify the genuine normal1000-NFT/66-descriptor wallet and eight cards within actual120s including final independent raw totals/canonical checks and full86400-second history. Retain every own monetary/identity/code/pin proof, 15-ID completed groups, source-bound reviewed catalogue/checkpoint, typed default-off admission/summary selectors, independent metric unavailability and unchanged request/cache/gas/memory/queue/signing limits. Keep original failures/source scopes; do not relabel old checkpoints or repeat passed construction/suites. Correctly bound wrapper gas and matching browser-prefix routing are required. Provider, lineage, residual, concurrency and site/service/checkpoint adoption remain separately qualified. Current finite outcomes: reports/CURRENT_REVIEW.md#maximum-wallet-follow-through-cwr07.
  - R11 bounded concurrent-read acceptance: retain poisoned supervisors/resources in exactly the original bounded pool; qualify actual four mixed fresh workers and fifth no-work refusal, separate default HTTP2/third429/disconnect, unchanged30s timeout and same-supervisor recovery. Preserve exact units, every live/source/context check, full86400s,120s and all512MiB/request/cache/queue/gas/client limits; capture actual group peak/events through child cleanup and actual exit status. Retain original C861/C862 refusals and R10 source scopes. This is not four full wallet journeys, distinct-owner/lineage/residual/provider/rollout or the deferred10/25/100 benchmark. Evidence: reports/CURRENT_REVIEW.md#four-worker-wallet-isolation-and-cleanup-r11.
  - Measure end-to-end fixed-block age with an already-aged tip, shared ingress, uneven inventories and sustained load. Require memory, worker cleanup and provider capacity evidence using the [V12 procedure](docs/OPERATOR_MANUAL.md#qualify-v12-wallet-reads-on-ubuntu).
  - Screen V12 grouped calls, canonical historical state and real quotas before load. Require genuine matched targets, full exact accounting, 86,400-second history and final age under 120 seconds for U7 and U6. Check actual provider failover and preserve refusals. See docs/OPERATOR_MANUAL.md#screen-a-robinhood-wallet-provider.
  - With wallet_proof_batch enabled verify the actual regional endpoint against old code and decimals, groups of 16 reads and up to six fixed helpers, and exact final balances. Include method quotas, bursts, aggregate gas limits, 24-hour log coverage, full-wallet timing and shared-IP backoff. Preserve refusals. See docs/OPERATOR_MANUAL.md#screen-a-robinhood-wallet-provider.
  - Confirm quota, throughput, compute charges and remaining snapshot time at 38,940 upstream methods for the single-owner fixture and 119,760 for the concurrent fixture. Confirm actual historical execution and shared-IP behavior separately before adoption.
  - Require all 16 wallet controls, historical state and logs, the three actual helper workloads and complete 120 s timings on an authorized regional provider. Reject header-only, precompile-only and extrapolated acceptance.
  - Additionally compare all 105 binding words on reviewed contracts at one confirmed hash. Measure the complete 6,042 and 16,968 POST fixture workloads or reconciled successors under real archive, billing, latency and quota conditions. Separate distinct clients from shared-IP admission.
  - Verify direct HTTP/1.1 over trusted TLS, connection lifetime, quota and burst costs for two simultaneous groups per worker, provider interruptions, shared-IP admission and sustained full wallet timing. Multi-provider serial failover requires separate measurement.
  - Size both K2 and K1 on the same plan. Count individual methods, POSTs, retries, compute, logs and bursts. Require historical coverage, direct TLS and regional route evidence on that plan before an authorized full trial.

  </details>

<a id="task-native-production-preflight"></a>

- [ ] **[Qualify the accounting7 production inventory and preflight](docs/PRODUCTION_PREFLIGHT.md)** - In progress. Compare [V12 sale and Policy2 readback](docs/OPERATOR_MANUAL.md#extend-the-sale-check-to-policy2-and-lp-bindings) to the [binding pass](docs/OPERATOR_MANUAL.md#check-v12-contract-links) at one anchor. Only the original sale scope has isolated deployment snapshots. Verify role history, actual authorities, dependencies, services, markets and checkout before release.

  <details>
  <summary>Acceptance criteria</summary>

  - Authenticate accounting7/custody5/ProtocolPolicy2/Portfolio2/direct Entry3/mint3/canonical V12 with reviewed helper identities and two inert Factory children, exact module/parent/controller/runtime/code/configuration and both physical LP legs; never infer Registry admission from arbitrary LP views.
  - Read actual current governed values/revisions, not constructor provenance or guessed defaults: buyback maximum, main/residual mode/floor/gap(default half-side5000; reviewed1–10000), confirmation600/300, terminal/canonical state and explicit reinvest1/raw-exit1; keeper principal_distribution is rejected on5.
  - Keep schema16 and schema14/10/9/8/6 historical inspection and per-peer LP2 omission0 versus execution-price1/LP3 explicit; freshly collect changed observations rather than relabel old source/private slots/payloads.
  - Unsigned pre-seal planning orders typed configuration families and exact units/orientation/native/decimal/ZZZ/venue/converter/artwork/OpenSea fields. Unknown own/dependent values block/null calldata; bootstrap/getter helpers/code/state/authority/simulation/readiness remain unverified until actually observed.
  - Use the [assembled V12 pins](docs/DEPLOYMENT_PREPARATION.md#fixed-artwork-release-candidate) with bitmap/payload7 and the reviewed contribution budget/full20%. Preserve legacy12M defaults, 24M maintenance and internal allowances. Size and source admission do not qualify constructors, markets, gas or actual fees.
  - Qualify independently established chain4663 genesis, real addresses/dependencies/authority wallets, archive/trace/provider capacities, complete transaction/day/native funding policies and matching consumer/host/writer-checker operation before named release approval.
  - Require independent intent and confirmed deployed reads for 19 pins, Policy2 domain revisions and configuration history, fixed LP assets, converter and authority links. A successful scoped check or an interim unset deadline cannot substitute for full admission.
  - Require both schema 2 and 3 reports to agree on the anchor, policy plan and Merkle manifest. Reconcile all deployed links and grants including revocations and unknown historical grantees independently.

  </details>

<a id="task-operation-review"></a>

- [ ] **[Unify operation readiness and financial diagnostics](docs/KEEPER_COORDINATION.md#read-only-operation-review)** - In progress. V12 [read-only keeper diagnostics](docs/OPERATOR_MANUAL.md#inspect-v12-keeper-decisions) verify the fixed-artwork profile without a journal or simulation. The matching [V12 backend](reports/CURRENT_REVIEW.md#v12-backend-integration) and unsigned governance reviews pass controlled checks. Qualify the exact operating package, provider and authority separately. Earlier profiles retain their own scope. Read-only keeper reports cover rebalance, compound and harvest. Direct-EOA unsigned tools prepare Active B/C/D plus park/resume/residual-only close and begin/close/allocate/distribute collective return, with exact snapshots, explicit floors and gas envelopes. Explicit schema2 Parked D and manual stage/cause/uncertain-output diagnostics are implemented; contract-wallet envelopes, universal diagnostics and actual provider/operator qualification remain open; no signing or execution approval.

  <details>
  <summary>Acceptance criteria</summary>

  - Bind exact chain/deployment/profile/runtime/configuration, action/caller/input units, canonical snapshots and original expiry. Pending/lifecycle/authority come first; missing timing/financial inputs stay null/unavailable and unsupported functions do not become arbitrary-call drafts.
  - Separate physical/reference sides, cooldown, sampled readiness, jitter/reset/nonce recovery and execution feasibility; a timing lower bound is not next-execution promise. Report actual financial denominators, caller/venue/idle/fee/all-in/marginal margins and provenance; opaque Slippage/RPC/400/503 stays unclassified and sanitized.
  - Active schema1 B/C/D and explicit schema2 Parked D use direct empty-code governance only, exact custody/control/main/residual, added-L versus new-L floors and fresh precise calldata simulations at two snapshots. Reject contract/delegated-wallet envelopes without changing contract authority; no automatic force/floor choice/deadline extension/signing.
  - Typed park/resume/residual-close and terminal begin/close/allocate/distribute preserve exact request hashes/nonces, original expiry, frozen gas/fee/funding envelope, selected IDs/current owners/cursor and explicit partial payout budgets. Count-only distribution cannot pin later owner/cursor changes: revalidate and reconcile actual receipts.
  - Zero/malformed signer hashes preserve durable hashless intent; same-inode protected locks, profile2 diagnostic envelopes and tracked compound observations remain strict/read-only. Recover original transaction before retry; confirmed contract success and API catch-up are separate.
  - Missing maintenance idle policy blocks eligible principal simulation while independent harvest may remain valid. Preserve both-leg/price-outage availability with geometry_sources_independent:false; compound reserve release is not total LP deployed and reviewHash is provenance, not executed simulation.
  - Keep ordinary24M/full25% maintenance distinct from selected32M/full20% contribution and explicit paused emergency masks; current royalties need no converter. Universal diagnostics, full canonical cutover/all masks, actual contract-wallet/host/provider/market/maximal fees and independent approval remain open.
  - Refuse a mismatched V12 schema, shadowed address, existing journal, unbound empty bucket or missing runtime proof. Missing local timing stays unavailable.

  </details>

<a id="task-read-api"></a>

- [x] **[Confirmed balances & ownership API](docs/FRONTEND_LINEAGE.md)** - Implemented. Confirmed balances, lifecycle guards and complete configured same-chain predecessor claim history are implemented. Lifetime totals include LP fees, royalties and past owners. Accounting7 physical-only reads keep owners/raw funded claims available during maintenance-price outages, with missing USD valuation explicit; hosting and accounting7 frontend acceptance remain release gates. Future-chain history is deferred outside this release; the current lineage is same-chain only. Current LP ID/share denominator and historical gross contributions are exposed separately from current marked NAV; local custody mismatches fail closed. R10 complete-summary source and NEW matching reviewed checkpoint pass the actual controlled1000NFT/66descriptor/eight-card journey in98.230088s/35GETs, with final independent accounting and age102.712s/120s. Existing paged wires/limits stay. Provider/load/lineage and matching adoption remain separate. R11 now retains every original supervisor when a slot is quarantined; three NEW ownership methods and a NEW matching reviewed checkpoint pass. Actual mixed four-worker/two-anchor checks retain exact amounts/full24h and all budgets; existing release/consumer adoption remains separate. [V12 read source](docs/FRONTEND_API.md#fixed-artwork-v12) now checks the confirmed fixed order, original ID and activated weights with Policy2. Match the private reader package, runtime catalogue, checkpoint, website and provider before adoption. [Grouped V12 proofs](reports/CURRENT_REVIEW.md#v12-wallet-request-reduction) reduced the 1,000-NFT wallet from 6,042 to 5,076 POSTs and four 250-NFT views from 16,969 to 14,257. Exact amounts and all accepted method counts matched. [Wallet integrity](reports/CURRENT_REVIEW.md#v12-wallet-integrity-and-recovery) adds opening checks, contribution and exit consistency, reconnect protection and expiry through worker cleanup. Use 31,660 and 90,640 accepted methods for planning, plus one interrupted check across both trials. Verify the fourth helper on actual V12 contracts and qualify full regional provider and consumer performance within 120 s.

  <details>
  <summary>Acceptance criteria</summary>

  - Authenticate one confirmed chain/block, exact accounting/runtime/parent/owner/key/tick/liquidity and both-leg aggregate principal; reject contradictory active/parked/exited evidence. Physical-only reads may skip maintenance-price diagnostics, never claim readiness or replace missing NAV with zero.
  - Preserve complete pinned same-chain predecessor history, original NFT IDs and lifetime claims; at most eight predecessors and one million configured replay events. Shared dependencies may alias only by the same reviewed role/runtime; no cross-chain or consensus-finality claim.
  - Keep exact admitted currency/core/lifecycle/canonical/work-limit checks strict while isolating genuine optional currency faults. Inactive ghost credits, malformed activation/owner/count/inventory data and missing native claim rows reject; healthy ownership/raw funded claims survive price outages.
  - Serve at most16 IDs per fixed-block ownership page with unchanged1,024-call/1MiB bounds; consumers must assemble every coherent identity/order/digest/count page. Legacy complete inventory stays complete-or-failed; huge currency cross-products may make earnings unavailable without discarding complete holdings.
  - Indexer ingestion/rollback requires strict bounded canonical quantities, unique log identities and independently proved contiguous ancestry/start anchor; preserve missing/malformed/unstable or rejected DB evidence before any atomic guarded rollback.
  - Keep principal-return allocations separate from income, accurate supply and confirmed fixed artwork (legacy pending reveals only on mint2), complete history and final canonical/freshness proofs. Immutable selector caching cannot cache mutable ownership/balances/prices; semantic-source changes require checkpoint rebuild/re-pin.
  - Qualify actual providers/complete archive, default HTTP25s/1,024-call/16-NFT chunks, ingress, latency/freshness, full V12 and required predecessor reads and matching consumer/service adoption; synthetic constructor/history/state exports do not supply it.
  - 27November approved500k LP reads/three-NFT groups retain24M total and all API/financial limits. Actual normal32NFT/65-currency checkpoint construction passes3098reads/6194POST/5.400401s with exact rights; original failures remain. The original eight-card Source10 journey expires after33requests/117.628s before final assertions. New request-local raw/digest reuse completes the actual32NFT/66-descriptor wallet plus eight cards in83.708s/36GETs with independent raw totals and final freshness; all limits remain. First83.825s capture remains NONPASS from artifact size, followed by output-only bounded capture correction. This finite fixed-head local pass does not qualify full1000F6/lineage/provider/moving-chain operation; CWR09 now has separate explicit fixed-block source and finite moving-head proof; sustained/provider/maximum acceptance stays open. Use the source-scoped F6/consumer/provider outcomes in reports/CURRENT_REVIEW.md. The1000NFT/66-descriptor model fits individual requests but17pages take121.438s without physicalHTTP; those earlier sources do not qualify complete120s/maximum-normal-F6. The newer R10 finite normal1000-NFT/66-descriptor/eight-card pass is recorded in the current review; lineage/provider/concurrency/adoption remain open.
  - CWR07 acceptance: qualify the genuine normal1000-NFT/66-descriptor wallet and eight cards within actual120s including final independent raw totals/canonical checks and full86400-second history. Retain every own monetary/identity/code/pin proof, 15-ID completed groups, source-bound reviewed catalogue/checkpoint, typed default-off admission/summary selectors, independent metric unavailability and unchanged request/cache/gas/memory/queue/signing limits. Keep original failures/source scopes; do not relabel old checkpoints or repeat passed construction/suites. Correctly bound wrapper gas and matching browser-prefix routing are required. Provider, lineage, residual, concurrency and site/service/checkpoint adoption remain separately qualified. Current finite outcomes: reports/CURRENT_REVIEW.md#maximum-wallet-follow-through-cwr07.
  - R11 bounded concurrent-read acceptance: retain poisoned supervisors/resources in exactly the original bounded pool; qualify actual four mixed fresh workers and fifth no-work refusal, separate default HTTP2/third429/disconnect, unchanged30s timeout and same-supervisor recovery. Preserve exact units, every live/source/context check, full86400s,120s and all512MiB/request/cache/queue/gas/client limits; capture actual group peak/events through child cleanup and actual exit status. Retain original C861/C862 refusals and R10 source scopes. This is not four full wallet journeys, distinct-owner/lineage/residual/provider/rollout or the deferred10/25/100 benchmark. Evidence: reports/CURRENT_REVIEW.md#four-worker-wallet-isolation-and-cleanup-r11.
  - Authenticate explicit mint3/artwork3/Policy2/canonical12/execution-price1. Compare complete and paged wallet totals and eight cards to independently replayed amounts at a fixed hash. Reject mixed pages, wrong original IDs and post-anchor reorganizations under unchanged limits.
  - Require a fresh V12 catalogue and checkpoint, every grouped chain and canonical check, complete 35-GET views including eight cards, and final age below 120 seconds. Check actual provider quotas, malformed batches, reorgs and sustainment.
  - With wallet_royalty_batch enabled, compare all three modes to plain reads on the reviewed canonical ledger. Preserve the recorded and opening-aware counts, full history, health checks and limits. Verify malformed or inconsistent replies stop the view.
  - Reconcile every canonical chain and financial check against the prior workload when reducing serial round trips. Retain the complete 86,400 s history, eight cards, all 66 descriptors and the 120 s deadline under single and concurrent reads.
  - For the binding option require all six flags, a new matched catalogue and checkpoint, one preflight per data row, all 105 sealed links and original logical budgets. Compare full per-owner raw totals across modes. Reject mismatches without fallback.
  - For paired V12 reads require the fresh 41-file checkpoint2 identity, unchanged per-request limits and matched preflights before either data group. Discard failed stages. Prove exact single and concurrent reads under transport pressure and real provider conditions.
  - Require fresh ordered header pairs, exact main and residual and LP-tree proofs, full successful preflights and independent validation of both six-helper groups before cache publication. Preserve the 64 KiB helper bounds and all 86,400 seconds.

  </details>

<a id="task-royalty-reporting"></a>

- [x] **[Report royalty eligibility & conversion history](docs/ROYALTY_REPORTING.md)** - Implemented. Confirmed original-currency royalty4 balances, exact-unit income/claim replay and deferred-currency eligibility are implemented through reporting5 and current source9/10 read/unsigned consumers. Historical royalty-converter books remain separately decoded; current royalties are not swapped. Claims/conversions are not new income. Actual currencies, workloads, current-price USD availability and live service/site qualification remain open.

  <details>
  <summary>Acceptance criteria</summary>

  - Use explicit reviewed settlement4/reporting5/runtime/epoch/canonical profiles; preserve original-currency amounts, exact decimals, deferred eligibility and current-owner rights. Historical converter events remain separately decoded.
  - Claims/conversions are not new revenue; native claimable already includes unclaimed converted credits. Reject inactive ghost credits, missing native rows and contradictory lifecycle/coverage while isolating genuine currency-null/backing-unavailable states.
  - Preserve one-hour opening/fault cohorts, exact whole-unit events/round books and full V12 rows; never reinterpret old raw storage/checkpoints or historical3/4 runtimes. Fresh pins require reviewed matching source/consumer adoption.
  - Keep activation-only balance cap default50,000gas(governed10,000–1,000,000) separate from full1M optional sync allowance and transaction limits; qualify maximum-state actual currencies/providers/gas, history and current-price reporting without changing rights or financial guards.

  </details>

<a id="task-unsigned-actions"></a>

- [x] **[Prepare unsigned mint & claim requests](docs/FRONTEND_TRANSACTIONS.md)** - Implemented. Reviewed claim drafts retain explicit selections, current-owner/canonical/runtime checks, exact simulation and separate gas review, without signing or broadcasting. Historical mint1/V9 supports direct mint preparation; explicit mint2/V10 and mint3/V12 refuse direct mint and keep OpenSea eligibility unverified. V12 checks original IDs and assigned weights for direct and planned claims. Source9/10 read/unsigned consumers remain separate from served sites and the unchanged local-only signer. Live service/browser/OpenSea qualification remains open.

  <details>
  <summary>Acceptance criteria</summary>

  - Bind exact typed intent/current owner/ledger/asset, canonical/runtime/configuration snapshot, mint/global/preparation/retirement gates, short client expiry and exact simulation; no arbitrary target, override, signer, broadcast or future queue. HTTP is opt-in/supervised; default GET-only.
  - Require independently reviewed fee policy, read-config/fee-evidence binding, gas-price and total network-fee ceilings; native value and upfront gas are separate, and future claims cannot fund gas.
  - Reject never-activated positive credits and malformed/unreadable global activation state with bounded per-distinct-NFT proof; preserve historical/parked/deferred rights and complete owner/ordinal/asset/final-snapshot checks.
  - Explicit transaction policy2/schema2 uses reviewed engineering21k–64M gas(default example12M), confirmed-block cap and full20% headroom with matching consumer support; policy1/schema1 and old pending journals stay unchanged. Mint2 direct mint preparation rejects Use OpenSea.
  - Cache only request-local pinned immutable selectors/metadata, never mutable ownership/balances/prices/active scope/revision. Healthy funded claims need no live Oracle data; qualify actual manifests/fixed artwork/RPC/fees, ingress, browser receipt behavior and separately authorized rollout.

  </details>

<a id="task-api-client-admission"></a>

- [x] **[Bound per-client API work and validate proxy identity](docs/API_INGRESS.md)** - Implemented. Both CLI services now separate read/preparation rate budgets, cap concurrent work per client and bound client state. An explicit local-proxy/HTTPS-origin boundary and restricted Nginx profile are locally verified. Actual public hosting remains under the service task. R11 actual loopback default2-active/client, third429, disconnect bounded finish and subsequent healthy reads pass. Four internal mixed requests and memory/timeout cleanup have separate exact evidence; TLS/proxy/Origin/public-provider and sustained capacity remain unqualified.

  <details>
  <summary>Acceptance criteria</summary>

  - Separate read/preparation rate budgets, bounded concurrent independent workers and per-client state with exact proxy/client identity; untrusted forwarding headers cannot bypass admission.
  - Use reviewed local-proxy/HTTPS-origin and restricted Nginx method/path/cursor/size/connection policy; preserve aggregate provider budgets, fairness for shared NAT and sanitized refusal behavior.
  - Qualify real Linux/TLS/DNS/slow-body/RPC stalls, cancellation/cleanup and public ingress capacity before adoption; the deferred10/25/100 campaign does not remove basic overload and recovery obligations.
  - CWR07 follow-through: qualify the genuine normal1000-NFT/66-descriptor wallet plus eight cards within120s including independent totals and final live proofs. New15-ID proof groups, request-local cohort arithmetic, bounded all-currency checkpoint groups and optional reviewed exact-runtime catalogue retain all rights/limits/full86400s. Rebuild/review a NEW source-bound checkpoint; provider/lineage/site adoption remain separate. See reports/CURRENT_REVIEW.md#maximum-wallet-follow-through-cwr07.
  - R11 bounded concurrent-read acceptance: retain poisoned supervisors/resources in exactly the original bounded pool; qualify actual four mixed fresh workers and fifth no-work refusal, separate default HTTP2/third429/disconnect, unchanged30s timeout and same-supervisor recovery. Preserve exact units, every live/source/context check, full86400s,120s and all512MiB/request/cache/queue/gas/client limits; capture actual group peak/events through child cleanup and actual exit status. Retain original C861/C862 refusals and R10 source scopes. This is not four full wallet journeys, distinct-owner/lineage/residual/provider/rollout or the deferred10/25/100 benchmark. Evidence: reports/CURRENT_REVIEW.md#four-worker-wallet-isolation-and-cleanup-r11.
  - Distinguish four distinct clients from four wallets sharing one IP. Current 140 GETs on a single key require at least 128 seconds. Preserve rate limits and trusted identity. Verify backoff and fresh complete views without mixing blocks. See docs/AUDIT_FINDINGS.md#v12-wallet-provider-capacity.

  </details>

<a id="task-holder-preflight"></a>

- [x] **[Inventory NFT holders before replacement](docs/HOLDER_PREFLIGHT.md)** - Implemented. Confirmed owner/code inventory, bounded pages and complete coverage checks flag contracts and delegated accounts for review. The procedure requires a frozen rescan and exact escrow release/claim evidence; actual compatibility qualification remains under canonical recovery.

  <details>
  <summary>Acceptance criteria</summary>

  - Read the complete holder/current-owner/escrow inventory from exact reviewed chain/deployment/snapshot and reconcile every NFT and escrow release/claim; no actual escrow/marketplace approval is inferred from a report.
  - Bound reads before allocation; reject duplicate/nonfinite/overflow JSON and parser-resource errors, preserve strict normalized units/flags and sanitized argument failures.
  - Publish only an exclusive new review artifact with unresolved escrow/nonapproval explicit; input validation and static help authorize no transaction or guessed ownership.

  </details>

<a id="task-manual-recovery-gas-rehearsal"></a>

- [x] **[Rehearse actual local manual C/D and Parked recovery](docs/OPERATOR_MANUAL.md#local-manual-recovery-rehearsal)** - Implemented. Current-profile actual CLI-to-local-governance receipts verify C14 existing-main consolidation, D14 whole replacement, complete park→Parked D14 and separately selected oracle-outage D0. Exact25% padding fits24M without raising defaults or relaxing safeguards. This bounded controlled milestone is separate from production market/provider/fee/host approval.

  <details>
  <summary>Acceptance criteria</summary>

  - Use exact current reviewed graph, real Access/governance and actual v4 with explicitly labelled Registry/token/feed/VRF/Permit2/depth seams; controlled local evidence does not select production inputs.
  - Require actual CLI/governance calldata, retained masks, raw floors/minimum liquidity and original expiry to equal the review for C14/ActiveD14/ParkedD14 and separately selected outageD0; keeper impersonation rejects and0 is never automatic fallback.
  - Preserve full25% padded simulation under24M/defaults and independent state/rights/reserve/receipt reconciliation; keep prior failed fixtures and source-scoped counts separate from real target fees/provider/maximum-state/operator approval.

  </details>

<a id="task-manual-lp-diagnostics"></a>

- [x] **[Explain manual LP review failures and uncertain output](docs/MANUAL_LP_PREPARATION.md#manual-lp-failure-diagnostics)** - Implemented. Active B/C/D and explicit Parked D report failing stage and typed known local cause, safe bounded RPC/work categories and preserved/uncertain output. Successful manual artifacts and RPC order, original safeguards/permissions/limits stay. No automatic retry, signing or fallback; actual provider/gas/operator acceptance remains separate.

  <details>
  <summary>Acceptance criteria</summary>

  - Report first observed typed local authority/state/custody/geometry/gas/fee/funding/expiry cause and bounded work/RPC category; opaque helper/decoder/provider errors stay unavailable, never invented as an exact financial inequality.
  - Refuse occupied output, including dangling symlinks, before input/RPC work. After writer entry or final reporting failure a complete artifact may exist: expose publication uncertainty and never overwrite/delete/retry it automatically.
  - Keep exact successful artifact/call order, input/calldata/floors/original expiry/permissions and false approval flags. A higher later requirement rejects; a lower estimate cannot shrink frozen gas/fee/funding envelope.
  - Update management source commitments to exact shared helper pins without rewriting old artifacts/journals; actual provider/target-gas/operator and independent qualification remain separate.

  </details>

<a id="task-parked-emergency-preparation"></a>

- [x] **[Prepare explicit unsigned Parked emergency recovery](docs/MANUAL_LP_PREPARATION.md#parked-emergency-recovery-explicit-schema2)** - Implemented. Schema2/actionD explicitly requires Parked state, authenticates the empty physical portfolio and attributed idle/compound, preserves original floors/expiry and simulates exact calldata at two snapshots. Selected retained/bypassed categories are disclosed; impossible Active-only guards reject. Schema1 and governance permissions stay. Source completion is not actual provider/operator/gas approval.

  <details>
  <summary>Acceptance criteria</summary>

  - Require explicit schema2/actionD/expected_position_status:parked, exact admitted current pool, empty physical portfolio, positive shares and nonempty attributed idle/designated compound; preserve separate reward/buyback/royalty backing. Schema1 remains Active-only with no coercion.
  - Reject Active-only bits1/16; select2/4/8 explicitly, and bit4 still requires USD when2 is bypassed. Mask0 retains governance/pause/seal/lifecycle, structural/custody/balance/callback checks, caller floors and expiry without promising economical or active placement.
  - Keep original floors/expiry and exact calldata through two-snapshot simulations and frozen gas/fee bounds; exclusive new output adds no transaction nonce/gas/signing, journal write, unpause, service or chain action.
  - Separate controlled direct-EOA C/D/Parked receipts from actual target complete fees/providers/max-state/contract-wallet/host/independent approval; preserve failed/partial artifacts and all earlier profile scopes.

  </details>

<a id="task-operator-management-preparation"></a>

- [x] **[Prepare unsigned custody and holder-return operations](docs/MANUAL_LP_PREPARATION.md)** - Implemented. Typed direct-EOA preparations now cover park, resume, residual-only closure and all four collective-return steps. Exact inputs/hashes are read automatically; caller floors/expiry, frozen gas, phase permissions and two-snapshot controls remain explicit. Source completion is separate from live operator/provider/gas qualification. [V12 preparation](docs/MANUAL_LP_PREPARATION.md#fixed-artwork-v12) requires the matching assembled source and Policy2 projection.

  <details>
  <summary>Acceptance criteria</summary>

  - Cover typed park/resume/residual-only close and all four governance terminal-return stages with exact fetched request/hash, actual phase permissions and direct-empty-code wallet boundary; no signer, queue or arbitrary call.
  - Raw closes remain price-independent, guarded resume retains financial protections, and distribution uses explicit reviewed gas/count budget while preserving every selected ID, current-owner right and original caller floors/expiry.
  - Use confirmed/latest controls and exact simulations with frozen gas/fee/funding, cursor/owner revalidation and actual receipt reconciliation; ABI cannot pin later ownership/cursor. Refuse occupied/dangling output before input/RPC; preserve exclusive uncertain artifacts.
  - Contract-wallet envelopes, actual provider/fees/gas/host operation and independent acceptance remain separate; new preparers do not change underlying authority or existing journals/services.
  - Rebuild unsigned management reviews against the selected tool hashes. Refuse empty paid allocations independently of matching totals and reconcile all submitted IDs before a retry.
  - Verify per-bucket cumulative floors in mint order, paid versus spent and pending versus backing. Rebuild on drift or conflicting identical simulations. Partial selections require full-prefix evidence for exact rounding disputes.
  - Reject a mismatched assembled catalogue or projection before simulation. Recheck both snapshots, original mint namespace, payout rows and live operator wallet before use.

  </details>

<a id="task-claim-batch-planner"></a>

- [x] **[Plan gas-aware exact claim batches](docs/CLAIM_PLANNING.md)** - Implemented. Opt-in claims/plan returns the next freshly simulated unsigned batch and accounts for every selected NFT, asset and ledger. The current isolated real39 bitmap graph with 1,000 activated NFTs paid all 32 funded LP and royalty entries in one batch at 6,494,308 padded gas, then replanned all 32 to zero. Separate actual fault and transfer controls preserved unpaid rights and paid the current owner. Real providers, complete fees, heavier selections and rollout remain open.

  <details>
  <summary>Acceptance criteria</summary>

  - Preserve every selected NFT/asset/ledger entry and classify zero/blocked/unresolved explicitly; return only the next freshly simulated unsigned safe prefix, never a future queue, automatic skip or signature.
  - Keep32-entry count ceiling,12M/full20% gas, fee/funding/time/1,024-RPC limits and complete fresh final owner/canonical/runtime/asset validation. Stop at first successful prefix rather than exhaust work maximizing batch size; replan remaining entries after receipt.
  - Retain the five actual HTTP plans and three included batches on the current 1,000-active-NFT graph, including separate fault/ownership checks and exact funded amounts. Keep the recovered two-unit currency draft and actual selected payouts distinct. Qualify heavier selections, real currencies/receivers, provider and complete fees, and service/website rollout separately.

  </details>


## Frontend

What holders see and use.

<a id="task-wallet"></a>

- [ ] **[Connect real wallet transactions](docs/BROWSER_WALLET.md)** - In progress. Explicit source9/schema4/V9 and source10/schema5/mint2/V10 website reads and unsigned reviews implement accounting7/ETH-fixedZZZ admission, exact module/runtime/canonical checks; source9 retains LP2 and source10 alone supports optional execution-price1/LP3 compatibility. Served current3 poplint and popldemo retain their older separate environments. Actual contracts/API/feeds/routes/extension/hosting acceptance and rollout remain open; source9/10 do not construct the signer and public signing stays disabled.

  <details>
  <summary>Acceptance criteria</summary>

  - Production minting is intended for qualified OpenSea, not website mint preparation; prioritize activation/growth/ownership/claims. Source9/schema4/V9 and source10/schema5/mint2/V10 are unsigned even on Anvil and reject signer construction; only explicit legacy schemas1–3/chain31337 may use the unchanged local signer. Public DEPLOYMENT remains null. Admit V12 through a separate matching consumer before using its ownership, artwork or action data.
  - Select a separately reviewed production submission route and independently reviewed chain/RPC/contracts/runtime/profile configuration; no fixture-manifest relabel, public-signing expansion or browser draft sent by the local service signer.
  - Require explicit fresh wallet permissions/account choice and correct network; refresh/restoration must not prompt, an unauthorized saved sender cannot return, new sessions require choice and pending journals block switching. Actual Chrome/MetaMask/Rabby rejection/delayed-prompt/account/network acceptance remains open.
  - Exact approval proceeds to a fresh contribution review; confirmation uses pinned independent read RPC and exact chain/nonce/from/to/value/calldata/paid-gas/fee bounds. Normalize only safe numeric nonce values; changed/queued nonces, stale review, ownership/lifecycle/gas changes stop or require review.
  - Persist original operation ID/payload across ambiguous responses and exact pre-handler busy retry; submissions/confirmed approvals are never resent. Separate wallet prompt/preflight/submitted/canonical receipt/API catch-up/reorg/replacement/failure states; allowance success is not completed LP.
  - Respect current ETH/fixedZZZ inputs,$100 activation minimum/$5 growth, captured3%/97% marginal-LP floor and full gas/fee/funding review; local fixed-$100 rounding and production minimum-$100 quotes need explicit alignment. Policy2/schema2 bounds(default12M, engineering21k–64M/full20%/block cap) do not upgrade old policies/journals.
  - Retain original unmined local mint and pending journal/nonce-history/temporary-overlay incident for separately authorized review; applicability is not revalidated by this consolidation and no reset, deletion or payment replay is authorized.
  - Qualify actual extensions/providers/routes/feeds/receipts/concurrent independent wallets and matching site/API rollout; RPC shims/mock markets, user-reported local acceptance or connection timing do not close it. Keep dedicated10/25/100 load campaign deferred and existing Anvil/NFT/session data intact.
  - CWR07 follow-through: qualify the genuine normal1000-NFT/66-descriptor wallet plus eight cards within120s including independent totals and final live proofs. New15-ID proof groups, request-local cohort arithmetic, bounded all-currency checkpoint groups and optional reviewed exact-runtime catalogue retain all rights/limits/full86400s. Rebuild/review a NEW source-bound checkpoint; provider/lineage/site adoption remain separate. See reports/CURRENT_REVIEW.md#maximum-wallet-follow-through-cwr07.

  </details>

<a id="task-portfolio"></a>

- [ ] **[Show actual holdings & claimable fees](docs/FRONTEND_API.md#implemented-endpoint)** - In progress. Source9/source10 implement capability-gated complete ownership, LP/funded ETH and currency-paged earnings with final confirmed-state checks. Controlled actual Ubuntu source9/V9 now completes1000 NFTs/3currencies plus eight cards in80GETs/98.834s, leaving3.982s freshness margin. This finite synthetic pass does not qualify actual F6/V10, providers/load, portable history recovery or live adoption. Exact rights and all limits remain. Optional read profile2 removes the NFT/currency cross-product; actual provider/F6/site adoption remains open. R10 Source10 read candidate now completes the actual normal-F6 controlled1000NFT/66descriptor/eight-card35GET journey in98.230088s, including independent raw/canonical proofs and full24h; final age102.712s/120s. Provider/load/mixed-owner/rarity/residual/lineage and source/checkpoint/site adoption remain open. The V12 lab client completed exact balances, full-day and lifetime earnings plus eight cards per owner. The deployed website remains a separate profile.

  <details>
  <summary>Acceptance criteria</summary>

  - Assemble every fixed-block ownership/NFT/currency page with exact owner/chain/deployment/config/block/order/count/digest and final canonical/freshness proof;The unchanged16-ID profile needs63 ownership pages for1,000IDs; explicitly selected summary1 instead proves the complete inventory in one request. Both retain complete summaries/history. Partial pages/unknown marks are incomplete or unavailable, never a fabricated zero.
  - Preserve complete raw/current-price LP+collective+royalty earnings separately from claimable and lifetime actual payouts; source ZZZ is not ETH, conversion credits add no income, and principal allocations/unpaid returns are separate. Missing history/prices may leave financial sections unavailable without hiding valid holdings.
  - Unrevealed traits stay unknown; dormant fixed rarity labels do not imply active economic weight and dormant cards omit reward/claim/history. Preserve sticky eligibility through visual downgrade, honest out-of-range/earliest eligibility and only fresh authenticated next-check telemetry.
  - Decide current UI label treatment of stable hashed token IDs versus mint ordinals without changing custody identity. Scope Updating/effects to the acted NFT and confirmed actual LP; terminal LP-exited/Dormant/paid-pending principal are distinct, with no ordinary holder exit button.
  - Keep existing admission/freshness/work bounds(1/s burst12,120s snapshot age,1,024calls/1MiB,16-ID chunks) and explicit earnings-unavailable behavior for huge cross-products. Thin finite source9 latency does not qualify full V12/provider/history/max-wallet operation.
  - Keep source9/source10 and served current3/popldemo/legacy profiles separate, public configurations null and signer Anvil-only. Qualify actual current-profile extension/site/service/market rollout; do not relabel old sessions or infer signing permission from read balances.
  - Optional wallet_read_batch1/profile2 separates16-ID ownership/LP pages from four-currency complete-wallet earnings:1000NFT/65–66descriptor core reads80 versus1071. Preserve per-NFT exact-unit/current-owner/history/paid proofs and full86400s; fixed constructor-only STATICCALL gas/cache/request bounds and no public signing. Qualify actual F6/V10/provider/max-lineage/freshness separately; rebuild/review/re-pin matching checkpoints without rewriting old artifacts.
  - 27November approved500k LP reads/three-NFT groups retain24M total and all API/financial limits. Actual normal32NFT/65-currency checkpoint construction passes3098reads/6194POST/5.400401s with exact rights; original failures remain. The original eight-card Source10 journey expires after33requests/117.628s before final assertions. New request-local raw/digest reuse completes the actual32NFT/66-descriptor wallet plus eight cards in83.708s/36GETs with independent raw totals and final freshness; all limits remain. First83.825s capture remains NONPASS from artifact size, followed by output-only bounded capture correction. This finite fixed-head local pass does not qualify full1000F6/lineage/provider/moving-chain operation; CWR09 now has separate explicit fixed-block source and finite moving-head proof; sustained/provider/maximum acceptance stays open. Use the source-scoped F6/consumer/provider outcomes in reports/CURRENT_REVIEW.md. The1000NFT/66-descriptor model fits individual requests but17pages take121.438s without physicalHTTP; those earlier sources do not qualify complete120s/maximum-normal-F6. The newer R10 finite normal1000-NFT/66-descriptor/eight-card pass is recorded in the current review; lineage/provider/concurrency/adoption remain open.
  - CWR09 implemented through explicit fixed_block_nft_view_profile1: detail/history use the same captured number AND hash, legacy omitted profile remains. Nine NEW checks plus actual normal32NFT/eight-card36GET moving-head/indexer-lag-ahead proof complete84.262s; final age114.514s leaves5.486s under unchanged120. Keep exact accounting/full86400/canonical/depth/cancel checks; match NEW checkpoint/API/worker/proxy/consumer before separate adoption. This finite proof does not qualify sustained/provider/1000NFT operation.
  - CWR07 acceptance: qualify the genuine normal1000-NFT/66-descriptor wallet and eight cards within actual120s including final independent raw totals/canonical checks and full86400-second history. Retain every own monetary/identity/code/pin proof, 15-ID completed groups, source-bound reviewed catalogue/checkpoint, typed default-off admission/summary selectors, independent metric unavailability and unchanged request/cache/gas/memory/queue/signing limits. Keep original failures/source scopes; do not relabel old checkpoints or repeat passed construction/suites. Correctly bound wrapper gas and matching browser-prefix routing are required. Provider, lineage, residual, concurrency and site/service/checkpoint adoption remain separately qualified. Current finite outcomes: reports/CURRENT_REVIEW.md#maximum-wallet-follow-through-cwr07.
  - Validate exit payment against original raw principal in the API and consumer, including one positive leg, zero unpaid and inconsistent paid-zero data. Qualify actual mint3/Policy2 consumers with matching checkpoints before adoption.
  - Use canonical allocated-bucket checks and fresh checkpoint and runtime pins. Verify partial and complete cohort reads, full 86,400-second history and stable request limits with the V12 profile.
  - Qualify the matching V12 website consumer against the reviewed reader and provider with identical currency coverage, inventory, anchor and final proofs. Do not mix in legacy data after a refusal.

  </details>

<a id="task-transaction-ui"></a>

- [ ] **[Handle the complete transaction journey](docs/CLAIM_ROUTER.md)** - In progress. Main website tracks per-NFT actions, commits cross-tab previews safely, caches only immutable exact-version demo state, expires suspended intents and rejects malformed/stale local confirmations. Current3 receipt/reorg/account recovery and service qualification remain open. Public signing is deliberately disabled and needs separate explicit authorization; the optional large-load campaign remains deferred by user decision.

  <details>
  <summary>Acceptance criteria</summary>

  - Production OpenSea handles mint only; website activation/growth/claims still need a separately reviewed submission route. Source9/10 stay unsigned, public configuration null and shared signer Anvil-only; historical schema1/2/current3 sessions keep their own rules.
  - Use exact decimal uint256 NFT IDs and ETH/fixedZZZ units, raw-unit round-up,$100 activation/$5 growth, captured caller/policy and3%/97% marginal-LP floor plus stronger venue limits. Never cosmetically relabel generic/source-token balances as ETH or change historical fixtures to match new source.
  - Handle permission/account/network changes, approval-to-Entry interruption, stale/expired drafts, prompt rejection, ambiguous submission, nonce queue/replacement, failure and canonical receipt/reorg recovery. Persist exact original operation ID/payload; only exact pre-handler busy responses may retry, never a new paid write.
  - Separate submitted/confirmed/API-lag/unavailable states; failed balance refresh cannot trigger duplicate action. Use bounded single-flight read retry, per-NFT/mint resource locks, atomic overlapping-batch rejection, latest-state Web Locks commits, reset epochs and explicit storage failures.
  - Only the affected NFT shows Updating; commit artwork/financial changes after confirmed actual LP, preserve exact currencies and unavailable values, dormant presentation and immutable exact-version demo caching. Source conversion must actually occur before an ETH payout label.
  - Governance handles custody5 terminal batches; normal delivery needs no holder action and failed/deferred payments remain honestly backed, with current-owner fallback exceptional. Older optional keeper-distribution descriptions remain historical, not current authority.
  - Qualify multiple independent devices/wallets with shared-pool quote changes, same-NFT transfer/claim races, nonce/reorgs and isolated sessions under policy2 gas/fee/block bounds. Serial Anvil/shared signer/browser locks do not prove production concurrency; dedicated10/25/100 campaign remains deferred.
  - Preserve the original unmined local mint/journal and pending nonce-history/overlay incident for separately authorized review; no automatic reset or resend. Actual extension/provider/current-profile site acceptance remains open.

  </details>

<a id="task-live-history-ui"></a>

- [ ] **[Connect live history & cumulative claims](docs/EARNINGS_HISTORY.md)** - In progress. The shared production API profile displays NFT/wallet 24h/all-time earnings and collection holder allocations at current prices. Transfers retain NFT history; claims/conversions add no income. Actual ingestion, predecessor/price availability and deployment qualification remain open. Optional read profile2 removes the NFT/currency cross-product; actual provider/F6/site adoption remains open.

  <details>
  <summary>Acceptance criteria</summary>

  - Display verified24h/all-time earned LP+collective+royalties at today's confirmed prices separately from claimable and lifetime actual payouts across current/prior owners and complete same-chain predecessors.
  - Preserve raw source amounts when USD is unavailable; claims/conversions/imports/principal returns are not new income, and credited conversion ETH cannot be added twice to earned/claimable totals.
  - Require complete same-snapshot ownership/currency/history chunks, full86,400s raw boundary and final identity/canonical/freshness proofs under existing work limits; show unavailable rather than partial/zero earnings when coverage or prices fail.
  - Keep legacy/current3/source9/source10 profiles, null public configurations and local-only signer separate; qualify actual ingestion/archive/market prices/maximum-wallet latency and matching site/service rollout, not merely synthetic handler/DTO or fixture recovery.
  - Optional wallet_read_batch1/profile2 separates16-ID ownership/LP pages from four-currency complete-wallet earnings:1000NFT/65–66descriptor core reads80 versus1071. Preserve per-NFT exact-unit/current-owner/history/paid proofs and full86400s; fixed constructor-only STATICCALL gas/cache/request bounds and no public signing. Qualify actual F6/V10/provider/max-lineage/freshness separately; rebuild/review/re-pin matching checkpoints without rewriting old artifacts.
  - 27November approved500k LP reads/three-NFT groups retain24M total and all API/financial limits. Actual normal32NFT/65-currency checkpoint construction passes3098reads/6194POST/5.400401s with exact rights; original failures remain. The original eight-card Source10 journey expires after33requests/117.628s before final assertions. New request-local raw/digest reuse completes the actual32NFT/66-descriptor wallet plus eight cards in83.708s/36GETs with independent raw totals and final freshness; all limits remain. First83.825s capture remains NONPASS from artifact size, followed by output-only bounded capture correction. This finite fixed-head local pass does not qualify full1000F6/lineage/provider/moving-chain operation; CWR09 now has separate explicit fixed-block source and finite moving-head proof; sustained/provider/maximum acceptance stays open. Use the source-scoped F6/consumer/provider outcomes in reports/CURRENT_REVIEW.md. The1000NFT/66-descriptor model fits individual requests but17pages take121.438s without physicalHTTP; those earlier sources do not qualify complete120s/maximum-normal-F6. The newer R10 finite normal1000-NFT/66-descriptor/eight-card pass is recorded in the current review; lineage/provider/concurrency/adoption remain open.
  - CWR09 implemented through explicit fixed_block_nft_view_profile1: detail/history use the same captured number AND hash, legacy omitted profile remains. Nine NEW checks plus actual normal32NFT/eight-card36GET moving-head/indexer-lag-ahead proof complete84.262s; final age114.514s leaves5.486s under unchanged120. Keep exact accounting/full86400/canonical/depth/cancel checks; match NEW checkpoint/API/worker/proxy/consumer before separate adoption. This finite proof does not qualify sustained/provider/1000NFT operation.
  - CWR07 follow-through: qualify the genuine normal1000-NFT/66-descriptor wallet plus eight cards within120s including independent totals and final live proofs. New15-ID proof groups, request-local cohort arithmetic, bounded all-currency checkpoint groups and optional reviewed exact-runtime catalogue retain all rights/limits/full86400s. Rebuild/review a NEW source-bound checkpoint; provider/lineage/site adoption remain separate. See reports/CURRENT_REVIEW.md#maximum-wallet-follow-through-cwr07.

  </details>

<a id="task-preview"></a>

- [x] **[Collection, artwork & portfolio preview](docs/NFT_METADATA.md#fixed-visual-inventory)** - Implemented. Browse designs, explore positions, and simulate minting, activation and both reward claims. Twin circuit routes replaces Vertical ribs in its existing slot; all 1,000 NFT assignments remain unchanged.

<a id="task-purchase-rights"></a>

- **[Show execution-time rights when buying an NFT](docs/SITE_ENVIRONMENTS.md#decisions-and-remaining-qualification)** - Not planned. User decision2026-10-26: the proposed extra NFT sale-rights UI disclosure is not required and is not scheduled. This is not an implementation claim; current-owner/unclaimed-reward rights and accurate confirmed balances remain unchanged.

  <details>
  <summary>Acceptance criteria</summary>

  - The user excluded the proposed extra purchase-rights disclosure flow; do not add or schedule it as a launch blocker. Preserve accurate confirmed balances/current-owner unpaid rights without a marketplace listing-balance guarantee or new purchase flow.

  </details>


## Creator tasks / ZZZ team

Questions and decisions to resolve with the ZZZ token/pool creator. Answers are not yet confirmed; technical implementation stays under its linked task. Record dated answers, responsible contacts and supporting evidence here.

<a id="task-creator-zzz-price"></a>

- [ ] **[Identify two defensible independent ZZZ USD sources](docs/PRODUCTION_SERVICES.md#dependency-inventory)** - To do. Obtain two actual independently defensible on-chain USD valuation paths for fixedZZZ, with exact contracts/markets, controls, timestamps, publication/funding/cost and outages. The16November review establishes no approved pair. Earlier XT/LBank USDT leads remain dated and require depth and USD-normalization review; no service was ordered. The 12 December spot/reference screen still lacks two qualifying fixed-ZZZ markets. Supply actual independent market or publisher identities, original timestamps and upstream coverage for engineering qualification. [V10 launch observations](reports/CURRENT_REVIEW.md#v10-launch-dependency-qualification).

  <details>
  <summary>Acceptance criteria</summary>

  - Obtain two independently defensible on-chain ZZZ/USD paths with exact chain/token/source/adapter contracts, denomination/decimals, upstream reporters/markets/admins/upgrades, heartbeat/deviation/history, ownership/funding/cost and outage support.
  - Team/ticker/catalog/market leads are inputs, not qualification. No assumed stablecoin peg, unverified web API, target contribution-pool instantaneous-price fallback, two wrappers of one feed or two ETH services on one ZZZ spot masquerading as independent ZZZ sources.
  - If suitable services do not exist, discuss a supportable authenticated publication/adaptation design and genuinely independent market coverage with engineering; a branded direct-USD feed is not mandatory, and no source age/review hash/admission may be invented.
  - Qualify common-mode/proxy/round/bounds/liveness/gas and useful external depth excluding PoPL LP, plus a named owned/funded ETH secondary publication service. Optional spot composite/larger pool remains a candidate; no Pons creator-payment agreement is required.

  </details>

<a id="task-creator-input-liquidity"></a>

- [ ] **[Confirm ETH/ZZZ market and token references](docs/ACTIVATION_ENTRY.md)** - To do. Ask the ZZZ team to confirm the exact token identity, issuer-migration plans and actual ETH/ZZZ market/liquidity references. Only ETH and reviewed ZZZ are contribution inputs; public evidence must independently qualify prices and execution.

  <details>
  <summary>Acceptance criteria</summary>

  - Ask for exact fixed token identity, issuer-migration plans and sustainable actual ETH/ZZZ contracts/liquidity references; engineers independently verify code/approval/provenance, prices and complete$100 activation/$5 growth under current3% marginal-LP floor, gas separate.
  - Qualify useful bidirectional executable external depth and reference-band compatibility before and after PoPL LP withdrawal; TVL/raw activeL/our own deposited LP/one forward quote is not future two-way capacity.
  - Agree an explicit market/liquidity plan or deliberate reviewed alternative without automatically changing destination, relaxing guards or admitting unsupported inputs. Deeper native prices, tiny quotes and WETH/v3 discoveries do not establish native-profile compatibility or default1%-eligible conversion.

  </details>

<a id="task-creator-market-controls"></a>

- [ ] **[Confirm ZZZ token and pool controls](docs/POOL_SELECTION.md)** - In progress. Current fixed-ZZZ runtime matches the retained explorer-verified ordinary ERC20Burnable source: deployer/curve/factory references grant no token privileges; no owner/upgrade/pause/tax/post-constructor mint interface is present in the inspected source. Independent upstream verification and issuer/liquidity plans remain open. Current principal admission supports static hookless native ETH/fixedZZZ; final production-pool selection is deferred. No creator-payment or Pons-hook integration is required by this profile.

  <details>
  <summary>Acceptance criteria</summary>

  - Confirm exact intended chain/token/hookless ETH/ZZZ pool identities, creation/provenance, verified source/runtime and actual independent token/pool controller/upstream powers and issuer migration/liquidity plans; do not assume the creator controls Uniswap, wrappers or feeds.
  - Independently verify fixed ZZZ transfer/approval, proxy/upgrade/blacklist/tax/pause/mint/callback and burn(uint256) behavior, exact holder-balance/totalSupply reduction and actual reviewed routes before buyback; token/pool existence is insufficient.
  - Team addresses do not authorize arbitrary hook admission or new PoPL authority. Former Pons fee-recipient/hook questions remain conditional historical research; final production-pool choice stays deferred.
  - Retain the dependency-qualified late-fee/callback question: exact transfer deltas do not prove absent fee creation after final harvest. Review actual token/Permit2/periphery powers before accounting hardening; source inspection alone does not close full upstream qualification.

  </details>


## Testing & qualification

Three required testing layers, with source-bound evidence.

<a id="task-testnet-rehearsal"></a>

- [ ] **[Robinhood Testnet end-to-end rehearsal](docs/RELEASE_CHECKLIST.md#required-testing-layers)** - To do. Exercise wallet flows, the website, keeper operations and deployment with explicit records of unavailable or mocked dependencies.

  <details>
  <summary>Acceptance criteria</summary>

  - Exercise actual supported Robinhood Testnet wallet/website/keeper/deployment and physical host-loss/key-rotation paths with exact reviewed configuration and records of every unavailable/mocked dependency; Sepolia/Anvil supplement, not substitute.
  - Use a separately reviewed testnet/test-only venue/runtime binding where needed; never weaken production pins, promote reduced minima, patch old hashes or call a mock byte-identical production qualification.
  - Qualify real mainnet-fork venue admission, current Linux process/systemd/writer-checker/providers/feeds/routes/gas and public-testnet frontend/service behavior; any real production defect needs a focused source fix and refreshed evidence before independent approval.
  - Preserve original environments/journals and require separate rollout/public-signing authorization; a documented rehearsal request is not approval to deploy, spend or reset.

  </details>

<a id="task-capacity-campaign"></a>

- [ ] **[Deferred: 10/25/100-user load campaign](reports/CURRENT_REVIEW.md)** - To do. Deferred by the user on 2026-10-20; revisit after launch if needed or on explicit request. Production capacity remains unverified. This campaign is not the next development priority and is not scheduled.

  <details>
  <summary>Acceptance criteria</summary>

  - User-deferred10/25/100 simultaneous-user campaign remains unscheduled and is not next priority; resume only on explicit request or an actual post-launch need, with separately approved scope.
  - When authorized, measure independent-wallet preparation/read latency, accounting, overload/provider quotas, queue/nonce behavior, slow body/header/provider faults and one-minute recoveries; two serial wallets or a shared signer/global lock is not production capacity.
  - Deferral does not waive basic bounded API concurrency, independent user signing, safe recovery, configured hosting/RPC qualification, dependency review or independent release approval.

  </details>

<a id="task-mainnet-rehearsal-retirement"></a>

- [ ] **[Qualify a separate real-funds rehearsal and cleanup plan](docs/POST_SEAL_POLICY.md#testing-with-real-funds-on-robinhood)** - To do. Plan an isolated, clearly named Robinhood mainnet rehearsal before a fresh final collection. The current contracts have no burn/reset or independent empty retirement. This design request does not authorize deployment, public signing or real transactions.

  <details>
  <summary>Acceptance criteria</summary>

  - Before any operator public action require independently reviewed exact candidate/configuration, clearly separate rehearsal identity, dedicated funds/authority/service addresses, real signer permissions, per-operation/campaign spending caps, simulations/receipts and stop conditions; shared website signer remains Anvil-only.
  - Qualify actual OpenSea primary mint and real providers/fees; local direct mint or a reduced-minimum dollar fixture does not qualify production. Any reduced-minimum public experiment is a separately reviewed candidate, not existing authorization.
  - Public chain/marketplace history and minted NFTs cannot be erased or reset. Funded same-chain replacement preserves rights; contracts have no burn/reset/independent empty-retirement shortcut.
  - Deploy final collection freshly after qualification; never reuse consumed mint/rarity inventory, relabel rehearsal NFTs as final or infer deployment/signing approval from this planning task.

  </details>

<a id="task-mainnet-fork"></a>

- [ ] **[Robinhood mainnet-fork qualification](reports/CURRENT_REVIEW.md)** - In progress. Current F6 physical LP and composed integration pass on the supplied native ETH/ZZZ test pool at block119107223. New real Manager swaps cover both directions and a simulation-only impossible output floor; a separate normal39-instance/two-NFT graph covers ETH/ZZZ activation and growth, shares/membership/custody and stable main geometry/rebalance clock. All four contributions fit32M/full20%. Correlated prices, controlled VRF/SeaDrop materialization, local funding and synthetic external depth remain explicit. This is not multiple-venue selection, maximum-state, independent pricing/depth, complete fees/provider or release acceptance. Original physical and historical accounting3 evidence keep their source scopes. The next saved-graph extension now verifies actual fee intake,80/10/5/5/carry/reserves and current-owner direct claims through a controlled feed outage; ETH conversion and broader qualification remain separate. See reports/pool-fees-20261121/REVIEW.md.

  <details>
  <summary>Acceptance criteria</summary>

  - Qualify exact current release sources/runtime/dependencies and actual selected hookless native ETH/fixed-ZZZ pool with genuine swaps/Entry/maintenance, approvals/settlement/callback/adversarial-price/donation/failure paths; historical Pons/wrapped-accounting fixtures are not current coverage.
  - Use the maintained independent current-native runner and checksum-pinned0.8.26 compiler, whole expected method identity/no-skip gates, relay/process cleanup, strict bounded JSON/redaction and exact published revision/state/source pins. Retired fixtures must fail/skip explicitly, never rename to a current pass or restore wrapped principal support.
  - Authenticate chain4663/recent canonical hashes/core code and actual provider transaction/block/numerical estimate/trace/archive behavior; a900-block public tier or accepted20M/24M field is not full historical state, withLog tracing or complete-operation/fee qualification.
  - Label local funding, controlled feeds/VRF/roles/depth, implicit deployment admission and old chain31337/source9-mint1 override graphs; prepare fresh launch-state provenance after actual markets/provider capacity qualify, without relabelling clocks or repeating unchanged financial setup.
  - Preserve original failed/interrupted/skipped fixture and provider records and protected dirty legacy runner. Multiple-venue/max-state/independent pricing/real wallet/keeper/sustained operation and independent approval remain open.
  - Requalify the selected pool and provider under actual V12 workloads. [Two-provider getter checks](docs/ROBINHOOD_GAS.md#v12-provider-screen) do not cover execution and posting fees, failover or complete event history.

  </details>

<a id="task-audit-release"></a>

- [ ] **[Independent audit and release approval](docs/RELEASE_CHECKLIST.md)** - In progress. Complete independent review and remediation of the exact final source, dependencies, economic/accounting rules, workloads, actual authorities, platform/provider configuration and operating recovery. Reuse finite source-scoped evidence without relabelling failures, synthetic seams or overlaps. All 23 acceptance packages remain unapproved; deployment, sealing and public opening require separate approval.

  <details>
  <summary>Acceptance criteria</summary>

  - Freeze exact repository/dependency/build/configuration/authority inputs, compile every contract/test/script under normal runtime/initcode limits including actual constructor arguments, and obtain fresh complete final-release regression plus source-bound static analysis/manual triage and independent external audit/remediation verification.
  - Separate targeted/new/reused/claim-only/partial/skipped/retired-source evidence from fresh full workflow/published CI or branch coverage; exact selected methods and failed fixture/tool/timeout records remain visible. Refresh applicability after source changes without adding overlapping counts or treating old green CI as current.
  - Complete all seven security workstreams, per-callable input depth and whole-workload/max-state/current-currency gas/economics, including same-chain funded handoff, adversarial callbacks/receivers and accepted governance/replacement-code trust; fixed percentage splits remain unless separately decided.
  - Qualify actual independent feeds/routes/authorities/OpenSea/content/current consumers, provider complete fees/trace/archive capacities, real Linux/key/host/storage/restore/alerts/sustained operation and matching rollout before final configuration approval.
  - Frozen review packages bind committed Git/tree/source/dependency/required-input identities and preserve historical schemas, with independently authenticated Git for reproduction; no extraction, arbitrary execution, overwrite, source-hash bypass or forged readiness.
  - Follow all83 stable task owners and23 ordered acceptance packages with separate deployment, unsealed runtime/immutable/role readback, full seal readiness and public-opening approvals. Local consistency/internal consolidation is not independent security or real-funds authorization.
  - Resolve [V12 package review](reports/CURRENT_REVIEW.md#v12-package-review) blockers against the exact release, with independent review of dependency assumptions, changing service pins and all irreversible setup decisions. No carryover of older runtime approvals.

  </details>

<a id="task-local-verification"></a>

- [x] **[Local contract and integration tests](reports/CURRENT_REVIEW.md)** - Implemented. Source-scoped unit, invariant and integration evidence remains available at its original revision. Reuse unchanged evidence only where source, dependencies and fixture scope match; verify changed behavior and missing compositions explicitly. Local checks are not actual-provider acceptance, a fresh universal regression or independent release approval. The bitmap static refresh now covers604 retained records with source-valid reuse and three new default/CLI and two affected current-default checks; unchanged suites are not rerun. See the current static scope.

  <details>
  <summary>Acceptance criteria</summary>

  - Run only new/missing or implementation/dependency-affected cases; reuse unchanged evidence only with exact source/test/dependency/build/selector pins. Inventory-only means zero execution; empty/custom/duplicate selections, custom loaders, drift, skips or omitted method identities cannot count as a pass.
  - Validate effective compiler/EVM/profile/tool/filter/fuzz/invariant settings and normal runtime/initcode gates, truthful method/branch/source scope and meaningful independent conservation/rollback controls; mocks/arithmetic/body traces are not actual market or whole-operation gas.
  - Preserve original failures, partial/interrupted producer markers, skips, tool/driver errors, changed fixtures and overlapping stages. Authenticate raw logs/artifact/source records where available; claim-only tiers without independent raw logs stay explicitly weaker.
  - Keep historical source profiles and fixtures separate, including explicit stronger-floor negatives, genuine native runtime/approval/trace checks and Unix-only permission limitations; do not restore retired architecture or weaken a guard for green tests.
  - Maintain source-bound named/lambda/workload/ABI inventories and affected reference/static analysis; prior CI, local selected passes or reused size gates are not fresh full regression, published CI, actual services/Unix storage/restore or independent release approval.

  </details>

<a id="task-activation-gas-six-cases"></a>

- [x] **[Resolve recorded activation and growth gas cases](reports/CURRENT_REVIEW.md)** - Implemented. Historical13 F6/20M and optional paid pre-sync keep their exact scopes. Bitmap/payload7 fixes the recorded cold refusal. Four real39 healthy ETH/ZZZ cases pass; five NEW faulty-currency/aged-state profiles also fit32M/full20%. Their new worst26,850,183 does not replace the earlier healthy27,622,400 maximum. Three recovered final branches independently reconcile all1000NFTx65 royalty entitlements and LP backing;15 actual royalty claims/two NFT transfers preserve exact current-owner rights. All64 ERC20 books naturally cross223-bit storage through synthetic large receipts and organic calls over30 local simulated days. Production source, guards and defaults are unchanged. This finite task remains done; Q03/MW01 wider token/input/order/lifetime/claim/smart-wallet/provider/fees and adoption remain open. Scope: reports/CURRENT_REVIEW.md#q03-faulty-currency-recovery-and-aged-accounting.

  <details>
  <summary>Acceptance criteria</summary>

  - Retain the exact thirteen controlled full calls, sender/calldata/value/anchor and earlier baseline comparisons, unchanged entitlements/guards and original20M/full20% scope; do not relabel them as different-profile or universal workload acceptance.
  - Keep selected32M/full20% and separately paid24M/full25% preparation explicit. Preserve the original F6 refusal and simplified-control bitmap result. Require real Access/Registry and actual normal children for the separate four-case extension, genuine1000 mint/999 prior entries, fresh exact estimates, padded calls/traces, included receipts, exact royalty-model and LP-backing checks. Those four cases imply no holder payout or universal workload proof; optional sync stays optional.
  - Retain the five NEW real39 fault/aged-state profiles, three all1000-NFT recovered-rights proofs and actual selected original-currency payout/ownership evidence. Keep unavailable currency views explicit, old-cohort-first recovery, growth without reenrollment, natural all64 coefficient spills and exact32M/full20%; claims12M/full20%, sync24M/full25%. Thirty local simulated days and selected royalty payouts do not qualify sustained operation, every holder, LP payouts, fullgraph modulo256 wrap or arbitrary tokens. Preserve missing full-header capture limits and exact reused source scopes.
  - Preserve original suites/reports/private states/environments and fixture refusals. Qualify actual independent prices/routes/assets/provider/complete fees, remaining input/order/fault/lifetime/claim/smart-wallet rectangles and independent release approval separately; a replay of known included fixture construction is not additional coverage or authorization to resend uncertain transactions.
  - The current bitmap internal static refresh covers604 retained records:40 freshly reviewed library/royalty contexts and564 exact-description/referenced-source reuses. Three new default/CLI and two affected current-default admission checks pass; matcher policy, safeguards and32M/full20% stay. Re-review after relevant changes, preserve F6 evidence and do not infer independent audit or green full CI. Scope: reports/CURRENT_REVIEW.md#refreshed-bitmap-static-analysis.

  </details>

<a id="task-economic-rights-audit"></a>

- [x] **[Verify NFT economic rights at full collection size](reports/CURRENT_REVIEW.md)** - Implemented. Internal ownership, 1,000-NFT payouts, buyback rollback and dual-ledger invariants verified: 531 offline Solidity passes, two intentional fork setup skips; extended rights invariants completed 65,536 calls. This closes the scoped local verification task, not independent audit or production qualification.

<a id="task-local-dollar-rehearsal"></a>

- [x] **[Isolated $1 activation rehearsal](docs/ONE_DOLLAR_REHEARSAL.md)** - Implemented. Fresh accounting7 refuses the legacy source-patch generator before copying, compiling or creating output. A separately authorized isolated test deployment can configure ProtocolPolicy minima down to$1, subject to stronger pool minima, while preserving mint terms/loss caps/rights. Compatible historical source snapshots keep their explicit legacy generator and evidence; no current service or deployment is changed.

<a id="task-local-browser-stack"></a>

- [x] **[Run a disposable local browser integration stack](docs/LOCAL_TEST_STACK.md)** - Implemented. Disposable Anvil core, indexed confirmed balances/history, launcher wallets and an opt-in independent browser-wallet path are implemented. The native fixture supports exact approval/Entry and ETH claims. Venue, prices and randomness are substitutes; actual extension acceptance and production qualification remain open.

  <details>
  <summary>Acceptance criteria</summary>

  - Use a newly owned disposable Anvil/local-core/indexer/API/browser setup with launcher-owned accounts and explicit independent browser-wallet opt-in; source/profile/runtime/approval/native Entry/ETH-claim and history bindings must match.
  - Preserve original historical run directories, owners/NFT/LP/activation/session/artwork data and journals; no public transaction, automatic reset or dedicated load campaign follows from a local launcher.
  - Label price/venue/VRF/RPC shims and user-reported manual acceptance; actual extension/current-profile fixture/service/provider/production qualification remains separate.

  </details>


## Security & audit

Seven audit workstreams. Local checks are partial evidence; independent review and release sign-off remain open. See [the security audit plan](docs/SECURITY_AUDIT_PLAN.md) for acceptance criteria and priorities.

<a id="task-security-governance"></a>

- [ ] **[Governance, permissions & sealing](docs/SECURITY_AUDIT_PLAN.md#1-governance-permissions-and-sealing)** - In progress. Audit every role, governance controller, configuration and external-module trust boundary for a path around nonredeemable custody. Prove sealed bindings stay fixed and supported asset/feed/route/parameter changes remain bounded; review malicious destinations, lost keys and emergency powers.

  <details>
  <summary>Acceptance criteria</summary>

  - Audit actual direct governance wallet/signatures and every keeper/guardian/bootstrap/module/receiver trust boundary; no timelock, generic executor, queue or automatic successor authority. Sealed fixed bindings/token identities cannot be changed by documentation or a new runtime label.
  - Independently review disable/re-enable of ETH/fixedZZZ, separate royalty admission, bounded feed/route/pool/range/role policy, exact callback/canonical locks and original absolute custody floors. Pause is not a custody freeze, and ordinary3%/10%-bounded ceilings do not constrain deliberately bypassed emergency loss.
  - Rehearse sealed paused parking with failed/stale feeds, token/venue faults, exact both-leg share/custody snapshot, close-only minima excluding idle/compound/donations, one-sided principal, replay/expiry invalidation, claims/transfers and fully guarded fresh-oracle resume.
  - Canonical preparation notice must bind controller start/cancel, block new economic/configuration work, preserve trailing callback guards and permitted parking/cancellation drains, without granting freeze/export/successor authority. Guardian pause, governance unpause and lifecycle handover constraints remain distinct.
  - Review actual approved successor economics/code, same-chain source retirement/funding and governance-only custody5 terminal return; preserve exact80/10/5/5, current-owner principal/reward/royalty rights, backing and no arbitrary recipient/sweep/post-exit replacement.
  - Before seal qualify exact home-chain, nonempty valid artwork URI/root/content, immutable graph, SeaDrop/converter/order commitment and viable mint end. Generic seal checks are not release approval; bootstrap configures pre-seal, keeper is inactive until seal and distinct governance/guardian pause powers do not imply configuration authority.
  - Qualify actual authority/wallet lost-key/emergency/stop-restart paths and independent review, preserving caller-bound Entry policies and exact historical profiles rather than treating local input/role fixtures as complete live acceptance.

  </details>

<a id="task-security-share-accounting"></a>

- [ ] **[Shared LP accounting & economic manipulation](docs/SECURITY_AUDIT_PLAN.md#2-shared-lp-accounting-and-economic-manipulation)** - In progress. Verify 1,000 independent NFT share accounts through deposits, top-ups, compounding, rebalancing and migrations. Extend local conservation and gas evidence with adversarial prices, donation/front-running, dilution, rounding and multi-asset economic tests on qualified venues. New finite actual-core two-NFT evidence reconciles Q128 dynamic-weight history and fee allocation/current-owner claims/reserve backing across transfer and a controlled price fault; no market-manipulation immunity or1000-NFT acceptance is inferred. See reports/pool-fees-20261121/REVIEW.md.

  <details>
  <summary>Acceptance criteria</summary>

  - Independently reconcile1,000 per-NFT shares/current-owner rights through activation/growth, both-leg harvest/compound/replacement/moves/parking/return, transfers/claims and raw dust/reserves; preserve entrant-only marginal main LP and complete funded backing.
  - Test adversarial donations/front-running, dilution, callbacks, rounding/weight changes, out-of-range/mixed/filled residuals and price/route outages with actual selected venues; controlled feed/role/VRF/Permit2/admission fixtures are not market/manipulation assurance.
  - Qualify complete actual Entry/token/feed/selected-pool gas and configured maximum-state economics/MEV, not retired creator-inbox or generic gas counts.3% source agreement does not guarantee a feasible3% contribution operation.
  - Use independent literal/raw/eager-phase models and canonical receipt/backing reconciliation; reporting repairs/local integration are not changes to economic rights or a proof of no exploit. Target venue/provider/strategy and independent release qualification remain open.

  </details>

<a id="task-security-ownership-rewards"></a>

- [ ] **[Ownership, claims & allocation rules](docs/SECURITY_AUDIT_PLAN.md#3-nft-ownership-and-reward-distribution)** - In progress. Verify all unclaimed whole-unit LP/royalty balances and historical6fractions under their actual profile follow the NFT, including transfer/claim ordering, callbacks, operators and pending receipt synchronization. Preserve fixed 80/10/5/5 with documented dust and separate funded rarity royalties. Assess configurable splits against practical benefit and added governance risk before any proposal; no percentage setter is implemented or authorized.

  <details>
  <summary>Acceptance criteria</summary>

  - Independently verify cap1,000/600/300/100 fixed inventory, atomic payment/receiver/ordinal rollback and no administrator reassignment. Review timing advantages from public order. Confirm that free TEAM and governed-price AL/public/default0.05ETH gross preserve actual recipient/platform terms.
  - Conserve exact current whole-unit LP/royalty components and historical fractional profiles through transfer/claim/callback/operator/top-up ordering; do not demand unconditional initial-view/payout equality when a valid callback changes state.
  - Keep fixed80/10/5/5, equal activated membership and separate rarity royalties/compound/buyback/principal backing. Partial claims/mode changes cannot erase other rights or duplicate membership; no percentage setter is implemented or authorized without a separate benefit/trust decision.
  - Claims/conversions/imports/principal payouts are not new earnings; historical remote90% events do not become local receipts. Preserve exact raw pending/high/low phase, original currencies, ticket/cohort and current-owner inheritance across canonical V12.
  - Configure actual OpenSea creator earnings to NFT.royaltyRewards at5%, verify collection administration/admitted assets and stage genuine paid sale→weighted claim→transfer; ERC2981 cannot universally enforce marketplace payment.
  - Fresh custody5 terminal allocation/push is governance-only; holders retain LP/royalty and exceptional principal fallback. Qualify mixed holders/current-owner changes after allocation, all remaining backing, maximum target gas, matching consumers/recovery and independent approval.

  </details>

<a id="task-security-strategy"></a>

- [ ] **[Oracles, keepers, strategies & MEV](docs/SECURITY_AUDIT_PLAN.md#4-oracle-keeper-and-strategy-vulnerabilities)** - In progress. Test compromised keepers, stale/manipulated prices, repeated rebalances, unfavorable swaps and sandwich/MEV costs. Qualify execution bounds, cooldowns, fee/gas budgets and outage policies with actual venues; access control alone does not prevent economic loss or impermanent loss.

  <details>
  <summary>Acceptance criteria</summary>

  - Qualify actual configured1/100/1,000-NFT/max-currency/four-bucket work and whole Entry/harvest/checkpoint/close/swap/mint gas, including actual constructor limits, independent sources/depth, fees, callbacks, MEV and repeated moves; upkeep scales per shared bucket, not per holder.
  - Preserve captured starting-price contribution3%/conversion1%/maintenance3% defaults, governance ceilings10%, gas separate and additional execution-quality default1% after known directional fees(governed0–10%) plus stronger gross/caller/venue/idle controls.
  - The selected policy is per-operation only: no rolling/cumulative breaker or new24h default. A ceiling/cooldown is not target cost, cumulative safety, profitable strategy or immunity to impermanent loss; qualify erosion, turnover and outage handling before funding.
  - Review actual rounded physical/reference geometry, deliberate cooldown-gated range changes,600/240/300 confirmation/jitter, hybrid60/40 admission, residual gap/fill and bounded-search eligibility/completeness; no optimality, future-active or always-feasible placement promise.
  - Keep service-only extra in-range compound wait distinct from on-chain compromised-key constraints; rebalance priority, exact runtime/revision/health pins and pending truth persist. Never silently remove captured-price proofs or add target-pool/single-source/$1 fallback.
  - Assess current reference-as-swap resolution and actual live venue/source/provider/gas/host economics plus independent audit; retain old LP2/confirmation/40%-proposal source scopes without treating discussion or model clocks as current policy.

  </details>

<a id="task-security-keeper-manipulation"></a>

- [ ] **[Assess keeper-originated manipulation and repeated maintenance losses](docs/SECURITY_AUDIT_PLAN.md#keeper-originated-manipulation)** - In progress. Source review maps keeper timing, deterministic sizing and remaining execution discretion. Local rebalance/compound/buyback completion guards now recheck keeper/pause after callbacks, and paid-revert health reporting is corrected. Actual attacker-profit, post-close depth/fee and real-service qualification remain open; no new24-hour default or cumulative cap.

  <details>
  <summary>Acceptance criteria</summary>

  - Map real limited-key authority, deterministic route/size/range controls, caller minima and remaining discretion/collusion; governance-only movement/emergency is separate. A service jitter can be bypassed by a key and is not an on-chain defense.
  - Measure attacker/protocol raw asset and fee/gas profit/loss from one fixed starting-price vector, including useful depth after old LP withdrawal and repeated operations; neither inevitable profit/loss nor manipulation immunity is established by caps/cooldowns.
  - Respect per-operation-only decision: add independent turnover/loss/paid-revert alerts and pause/revoke/replace procedures without inventing a cumulative budget,24h default or new economic right.
  - Keep rebalance priority over compound, zero/one exact chosen venue/size swap, entrant-only budgets, independently corroborated samples/resets and all final pause/key/callback rollback checks. Optional service waits never widen authority or remove normal checks.
  - Paid reverts remain visible under original per-action retry cooldown after restart/unrelated success; preserve nonce/spend/backoff/independent job clocks and no resend. Distinguish privileged dependency callbacks from demonstrated unprivileged economic exploitation.
  - Maintain current contract/service/adjustable-limit/residual-risk safeguards and source-bound attack/negative evidence; actual post-close depth/source timing/gas/profitability/authorized-key economics and independent operating approval remain open.

  </details>

<a id="task-security-external-manipulation"></a>

- [ ] **[Assess outside-actor price manipulation, ordering and MEV exposure](docs/SECURITY_AUDIT_PLAN.md#outside-actor-manipulation)** - In progress. Source exposure review separates Robinhood sequencer/provider risks from Ethereum public-mempool assumptions, and identifies post-LP-close execution depth, buyback discretion and route-fee feasibility as remaining qualification. No outside-actor profitability proof or protected provider is approved; the delegated simulation was blocked by a platform security screen.

  <details>
  <summary>Acceptance criteria</summary>

  - Distinguish Robinhood sequencer/provider/private-order behavior from Ethereum public-mempool assumptions; test flash/multiblock/JIT/sandwich/backrun, liquidity changes around our close, failed-gas grief and fresh correlated/stale source faults at pinned real-pool states.
  - Capture attacker/protocol raw balances, actual trading/gas costs, fee receipts and final pool/LP state; useful depth after withdrawal, quote-size/reference-band compatibility and upstream/proxy changes need independent proof, not TVL or source names.
  - Evaluate depth-aware limits, stricter fee-aware output/spot bounds or direct/protected submission only with reviewed provider confidentiality/fees/availability/failure/recovery policy; do not add TWAP or conflate time-sliced execution with valuation policy.
  - Retain bounded venue sizing, exact same chosen swap/output, entrant isolation,0/1 swap, source agreement/reset and normal/caller/quality/loss guards. Per-operation caps, deterministic routes or jitter do not prove profitable attacks impossible or inevitable.
  - Ordinary transactions cannot interleave inside an atomic call; distinguish before-inclusion ordering and admitted callbacks from impossible intra-transaction market movement. Platform-blocked or inert/callback-only simulations remain explicit missing profitability evidence.
  - Qualify actual independent markets/providers/post-close routes/fees and independent review, preserving original financial/authority/environment limits and honest recorded unknowns.

  </details>

<a id="task-security-dependencies"></a>

- [ ] **[External dependencies & receipt backing](docs/SECURITY_AUDIT_PLAN.md#5-external-dependencies-and-revenue-accounting)** - In progress. Review selected hookless Uniswap v4, actual tokens, LP converter wrappers, two-source pricing, fixed artwork and SeaDrop for upgrades, compromise, outages and unexpected behavior. Reconcile every liability to actual receipts; qualify reviewed unallocated balances, delayed/duplicate recognition and token/dependency faults. Current holder-only principal return has no external custodian or bridge.

  <details>
  <summary>Acceptance criteria</summary>

  - Audit current frozen compiler/dependency closure against official advisories and exact source/build pins, plus Uniswap/native/token/wrapper/Oracle/SeaDrop runtime, implementation, admin, upgrades and upstream behavior; proxy bytecode alone does not freeze implementations.
  - Verify actual fixed ZZZ transfer/approval/callback and burn(uint256), exact holder/totalSupply reduction, current route and mutable powers before buyback. Failed burn must revert; transfer-to-wallet is not burn, and pool transfers alone do not prove compatibility.
  - Review actual ZZZ/Permit2/PositionManager/periphery callback reachability for the unresolved post-final-harvest late-fee-netting question; no accounting effect or unprivileged exploit has been reproduced and ordinary transactions cannot interleave atomically. Do not silently change accounting or claim runtime pins remove upstream risk.
  - Optional royalty balance faults defer only that currency's new eligibility; preserve old receipt/checkpoint/cohort/backing and healthy currency/LP rights, with no required royalty swap/wrapper/price feed. Unreadable exact backing may still block canonical handoff.
  - Require independent source/round/decimal/confidence/age/depth and complete actual fee/collection/conversion evidence under default1% LP loss(max10%) and separate gas/caller/venue minima. Consistent fabricated RPC data or correlated sources remain external risks, not single-source fallback permission.
  - Reconcile every liability to actual received funds, preserve quarantine/prefund/unallocated/late-receipt distinctions and retained source-inspection limits; full transfer/periphery/updater/fault/recovery and independent qualification remain open.
  - Match the V12 links and payload parts against the reviewed artifact and the deployed runtime. Independently confirm control history, upstream upgrade permissions and price-source independence.

  </details>

<a id="task-security-chain-recovery"></a>

- [ ] **[Whole-protocol recovery & canonical chain loss](docs/CANONICAL_HANDOFF.md)** - In progress. Isolated matched V12 commit and funded abort preserve three NFTs and actual next claims. Both keep the sale closed. Qualify maximum full-node workloads, escrow, provider gas and total fees for V12. Compact V11 remains deferred. [Recovery scope](docs/CANONICAL_HANDOFF.md#sequence-and-point-of-no-return).

  <details>
  <summary>Acceptance criteria</summary>

  - Qualify planned same-chain whole-collection replacement while the source works: one successor epoch, authenticated preparation/freeze/retirement, exact ownership/immutable traits/supply/remaining quotas/inventory/shares and all classified LP/royalty backing.
  - Require complete bounded ordered cutoff/export/import, exact pending/high/low/direct/ticket state and funded abort; no source reopening after retirement, duplicate backing or old-epoch replay. Preserve late royalty receipt/old marketplace receiver forwarding to authenticated successors.
  - For V12, verify the final sale end plus 3,600 seconds, opening finalization and every admitted currency synchronized before freeze. Import the original end into an unset destination. Never reopen the sale. Legacy VRF builds still require original-request fulfillment and a full drain before freeze.
  - Use matching fixed-artwork V12 peers before terminal exit. Compact V11 remains separate. V10 peers retain their separate wire, artifacts and journals. Future-chain/post-halt and post-exit royalty-only successors remain unsupported.
  - If future-chain support is separately designed, require independently qualified chain-specific finalized source-retirement proof/commitment before irreversible destination rights, with exact verifier/provider/configuration and a new compatibility boundary; do not import historical bridge rows as current state.
  - Approved code hashes do not prove honest successor economics. Import without ERC721 callbacks cannot prove an old escrow releases a replacement NFT; retain read-only holder/code inventory and unresolved holders.
  - Use the [maximum calldata and fee screen](docs/ROBINHOOD_GAS.md#recovered-1000-nft-v11-calldata-and-fee-screen) and [matched Nitro evidence](reports/CURRENT_REVIEW.md#verified-v11-nitro-commit-and-funded-abort) within their recorded scopes. For a selected V11 release, require complete estimates at exact predecessors for both paths, actual escrow compatibility, full workload dimensions, recovery, matching consumers and independent review. Keep V10 successors matched to a sealed V10 source.
  - At actual minted count and currency breadth, budget full V12 export, import, funding and abort by domain including all aliases. At 1,000 NFTs and 17 royalty currencies even a one-bucket example requires at least 6,054 commit or 6,078 funded-abort calls. Obtain real time and fee estimates.

  </details>

<a id="task-security-integration"></a>

- [ ] **[Cross-contract & infrastructure audit](docs/SECURITY_AUDIT_PLAN.md#7-cross-contract-and-infrastructure-vulnerabilities)** - In progress. Audit complete transaction paths and failure rollback across contracts, frontend, API/indexer, deployment, keys and keeper services. Rehearse reorgs, replay, stale or compromised data, wrong-chain signing, RPC failure, restore/rotation and monitoring. Independent review and operational sign-off remain open.

  <details>
  <summary>Acceptance criteria</summary>

  - Independently audit complete contract→API/indexer→website/wallet→deployment/key/keeper paths with exact source/configuration/runtime/profile, authority and immutable dependencies; targeted source/static/mock improvements are not blanket exploit absence, exhaustive coverage or live qualification.
  - Preserve entrant marginal-LP/caller policy, both-leg backing, exact80/10/5/5/carry/whole-unit rights, callbacks/reentrancy/atomic rollback, lifecycle/principal-versus-income and current-owner transfer/claim semantics across entry, compound, merge, parking and terminal return.
  - Keep current Entry3 removal scope and historical Entry2/event/codec/journal boundaries explicit; do not resurrect retired conversion/custody paths or label synthetic native binding overrides as actual admission.
  - Review narrow-candidate ranking/bounded external gas, metadata URI size, malformed core/history strict rejection, genuine unavailable states, token/venue/receiver failure with both legs closing and backing retained while movement may be unavailable; no arbitrary recipient/executor/sweep.
  - Rehearse real reorg/replay/wrong-chain/stale-compromised data, RPC and storage/restore/startup/restart faults, pending-first same-hash recovery, key rotation and real alerts; retain canonical quantities, terminal budgets, source-bound publication and sanitized failure behavior.
  - Keep governance emergency exposure and software-only constraints explicit. Actual contract-wallet envelopes, full canonical cutover, maximum-state/host/provider/fees and independent approval remain separate; separate read observations do not become an atomic future-chain guarantee.
  - Preserve the [configured V12 lab evidence](evidence/fixed-artwork-launch-20261212/SALE.json) for both deadline states. Repeat against separately authorized actual deployment and review any state changes after the anchor. Verify the full graph, owner, deployment and runtime identities independently before any operating adoption. Reject unset sale end for opening and legacy VRF assumptions in V12 consumers.

  </details>

<a id="task-historical-findings"></a>

- [x] **[Reconcile historical findings against the current implementation](reports/CURRENT_REVIEW.md)** - Implemented. Consolidated all 818 report narratives and all 40 human assessment ledgers into one current report and one findings register, retaining original IDs and exact Git provenance. Current defects, superseded requirements, accepted limits and external qualification remain distinct. Reconciliation does not mean every obligation is solved.

  <details>
  <summary>Acceptance criteria</summary>

  - Account for every original finding/report/partial checkpoint with exact source/revision/path/hash, stable original ID/JSON pointer, current mechanism/disposition and existing task owner; overlapping rows/groups are not counts of independent bugs or executions.
  - Distinguish corrected defects, superseded/retired architecture, accepted trust, structural/dependency limits, incomplete evidence and actual qualification. Current findings supersede stale active-guide conclusions without retroactively changing an original source's result.
  - Reuse unchanged build/static/test evidence only at authenticated applicable pins; new context reviews, raw-log gaps, fixture failures/skips, anonymous code and unreviewed remainders remain explicit, never all-fixed by narrative consolidation.
  - Current user-approved Markdown retirement is allowed only after exact Git preservation/provenance; retain raw/structured evidence/privacy, original source/profile/failure meanings, protected four dirty files and unrelated work. Historical immutability instructions are not permission to lose evidence or block approved narrative consolidation.
  - Keep real feed/route/artwork/authority/OpenSea/current consumer/service/gas/economics/host/recovery/sustained and independent approval under unchanged task owners; reconciliation completion is not universal resolution or release qualification.

  </details>


## Launch & operations

Decisions and rehearsals before real funds.

<a id="task-authorities-prices"></a>

- [ ] **[Select authorities & price services](docs/DEPLOYMENT_ADDRESSES.md)** - To do. The sole human operator controls governance and project services. Select the actual wallet/signature policy and limited service accounts; independently qualify two-source USD pricing for every enabled input/LP currency. Public authority addresses and provider decisions remain open.

  <details>
  <summary>Acceptance criteria</summary>

  - The sole human operator selects/verifies actual governance wallet/signature policy, guardian, limited keeper, mint recipient and temporary bootstrap; one signer/threshold1 is allowed and service accounts do not require extra people.
  - Complete exact current17core(controller+16sealed modules),20callable helpers+2inert Factory data children and dependency/token/parent/controller/address inventory; prohibit governance/protocol/dependency and mint/LP/royalty receiver collisions, with no royalty converter/deployed allocator.
  - Qualify independently controlled USD source paths for ETH/fixedZZZ with actual proxy implementations/upstreams/ages/publication and correct-chain liveness policy; bootstrap references and runtime pins alone are not independent review.
  - Keep unresolved team-dependent ZZZ proposals under creator pricing, owned/funded ETH secondary/updater and actual public-wallet selection explicit. Do not invent another chain's uptime-feed address, always-up policy or source; service funding cannot use locked principal/earned rewards.

  </details>

<a id="task-asset-liveness-dust"></a>

- [ ] **[Approve reward-token liveness and dust economics](docs/SECURITY_AUDIT_PLAN.md#5-external-dependencies-and-revenue-accounting)** - To do. Review admitted token upgrade, blacklist, rebase and transfer behavior. Optional royalty-token read failures now defer only new eligibility for that currency, while exact unreadable backing can still block handoff. Sub-20-raw-unit owner dust is bounded per settlement, not cumulatively; qualify every asset before admission. The new [idle and dust guide](docs/IDLE_AND_DUST.md) distinguishes attributed principal reinvestment from whole-unit LP books/nonmonetary phase and historical6fractions, fee dust and quarantines; it adds no arbitrary sweep.

  <details>
  <summary>Acceptance criteria</summary>

  - Review each admitted token's exact transfer/balance/rebase/upgrade/blacklist/callback/decimal behavior and economic value of repeated at-most19raw-unit incumbent dust settlement before membership changes; per-settlement bounds are not a cumulative loss bound.
  - Distinguish actual received-unit LP allocation, upstream core collection rounding, fee-split dust, current whole-unit/nonmonetary phase, historical fractional liabilities, attributed idle/compound, quarantine/prefund/zero-cohort/opening and earned/deferred/ticket backing; no arbitrary sweep.
  - Failed optional royalty reads defer only new currency eligibility; previously earned rights persist, while unreadable exact backing or broken tokens can block transfer/handoff. Reviewed admission then recovery2 allocates only unallocated original units at current normalized active weights; unsupported late receipts forward only to authenticated successor.
  - Rehearse residual close→same-bucket idle→guarded reinvest/park/terminal holder return with destination mode checked before resume, both-leg backing and failed-recipient isolation. No forced active placement, universal payout guarantee or operator custody recipient; broken/zero-L/uneconomic dust needs an explicit review decision.

  </details>

<a id="task-dual-price-qualification"></a>

- [ ] **[Qualify two independent USD sources per input and LP asset](docs/PRICE_SECURITY.md)** - In progress. 20November canonical119000058 still establishes no qualified pair: checked Chainlink ETH proxies share one aggregator; stored Pyth ETH is stale(age1147315s/disagreement2758.072051bps), API3 read reverts. No two independent fixedZZZ paths are approved. Largest-known-L venue passes only a forward pointwise screen; reverse1000ZZZ is incomplete, selected activeL0 and5.811926×price mismatch prevent ordinary selected-destination acceptance. No source/route/provider is adopted. The 12 December reads confirm shared Chainlink aggregator, stale Pyth and reverted API3. Squidlor's apparent fresh timestamp tracked the canonical block while its answer and observation time stayed fixed. Reject it as a direct feed. Both independent fixed-ZZZ paths remain open. [V10 launch observations](reports/CURRENT_REVIEW.md#v10-launch-dependency-qualification).

  <details>
  <summary>Acceptance criteria</summary>

  - Record exact network/token/source/adapter/runtime/implementation/admin/upstream/ordinal policy, USD denomination/decimals and publication ownership/funding/cost; choose ages/disagreement from actual heartbeat/deviation/history/depth, not values invented to pass.
  - Qualify two genuinely independent ETH and fixed-ZZZ paths, including both-source outage/recovery, stale/future/incomplete rounds, sequencer policy, proxy upgrades, depeg and sustained manipulation. Never duplicate an aggregator, borrow another chain, assume stablecoin$1 or use single-source/target-pool/web-API fallback.
  - For spot composite qualify largest useful independently controlled external native ETH/ZZZ reference, same-block ranking/orientation/depth excluding PoPL LP, exact source/control identity and fresh owned/funded ETH publication. Two ETH feeds on one ZZZ pool remain correlated; no automatic pool, age, L, TWAP or route choice.
  - Pyth/API3/other candidates require actual Core/round-compatible adapter/denomination/confidence/updater/payment/activation/renewal review; confidence is a screening ceiling, not added Oracle mathematical bounds, and a catalogue/deployment lead is not admitted service.
  - Qualify complete$100 activation/$5 growth at conservative source-upper/marginal-LP-lower bounds through actual funded approval/balance/swap/physical-LP/callback operations and current3% execution floor, with gas separate.3% source agreement may still be economically infeasible; never average answers or widen caller limits.
  - If two defensible ZZZ sources cannot be qualified, leave pricing/contributions unavailable. Keep fresh fixed-pair LP, royalty capacity/historical profiles, actual provider/gas/recovery/adoption and independent approval separate; dated captures/fixtures produce no on-chain qualification.

  </details>

<a id="task-metadata-ops"></a>

- [ ] **[Publish artwork & operate metadata refresh](docs/ARTWORK_PUBLICATION.md)** - In progress. Metadata2 lifecycle/settlement labels, notifications and opt-in watcher are implemented;20 controlled cold read cases and changed constructor/binding code now pass locally. Four art paths/rights remain. Qualify actual source-call gas, final content, provider/OpenSea cache refresh and matching-host integration rollout.

  <details>
  <summary>Acceptance criteria</summary>

  - Verify immutable1,000-entry inventory,542selected base looks and complete2,784-state renderer manifest/root; fixed600/300/100 draw quotas, rarity1/2/3 and Twin circuit routes replacing Vertical ribs in stable ribs/3 slot preserve original assignments/SVG identities.
  - Select/publish independently verified complete IPFS/CID/content paths and ongoing pin availability; reject duplicate/nonfinite/overflow catalogs, invalid/Boolean/fractional codes/masks and bare URI schemes. Nonempty root or a constructed URI does not establish real content.
  - Preserve fixed dormant rarity labels versus zero economic eligibility, actual oracle/NAV tiers and downgrade, confirmed unavailable fallback, Parked/closed-Dormant/LP-exited/principal-paid-pending/canonical-successor states; claims and migration cannot depend on metadata price reads.
  - Stage actual cold tokenURI/source-call gas and final chain/collection/media plus OpenSea JSON/SVG/cache/ERC4906/initial assignment/activation/growth/transfer/exit refresh and eventual delivery; synthetic20case reads or preloaded assets do not qualify marketplace behavior.
  - Optional metadata_refresh.lifecycle_version2 requires exact accounting7/renderer/runtime and durable identity, with legacy0 separate; watcher uses confirmed read limits/serial keeper nonce/gas/pending recovery, up-to50batch work and20-or-more passes for1,000NFTs, backlog/outage/restart/reorg review and unchanged-repeat suppression.
  - Keep notifications/read-only lenses in their fixed companion without new custody authority or wire reinterpretation; actual provider/host/watcher/site rollout and independent qualification remain open, with no public signer/service/Anvil/journal change.
  - Keep the [4,000 file lookups](evidence/v12-audit-20261213/CHECKS.json) separate from the release directory proof. Verify actual served bytes, tokenURI, gateway availability, marketplace refresh and activated artwork with LP-exited status.

  </details>

<a id="task-keeper-guardrails"></a>

- [ ] **[Harden keeper recovery and monitoring](docs/KEEPER_RECOVERY.md)** - In progress. Keeper diagnostics now use compact logs/health with honest32-ID previews and full counts/digests, while exact publication and desktop archive bounds preserve original journals and recovery data. Earlier desktop-kit once-only recovery remains source-scoped. Matching release/policy adoption, actual OS/second-host/signer fencing, public canonical reconciliation, real channels/providers, durability, sustained operation and independent approval remain open.

  <details>
  <summary>Acceptance criteria</summary>

  - Default dry-run and one serial nonce lane: validate explicit jobs/settings/canonical uint256 overrides, exact deployment/runtime/configuration/capabilities/health writer-checker before new work. Preserve durable intent before signer, zero-hash refusal, original same-hash/hashless recovery, nonce/spend/fee-day/receipt and canonical cost-anchor revalidation before final proof/new signing; no guessed reset/resend or extra successful job per cycle.
  - Retain confirmation3 physical/reference85%,600s duration/240s checks/300s strict gap, hard initial12h and durable60–300s jitter; handle reset/clear/foreign-window acknowledgements, identity/side/fault/re-entry changes and failed-save/receipt recovery. Earlier deadlines outrank ordinary240s refresh; missing/bad metadata never refreshes healthy time or downgrades required evidence.
  - Compound uses current per-pool interval after max(lastCompound,lastRebalance) and service-only in-range/below-trigger/no-pending-geometry wait; rebalance priority, hourly harvest and independent royalty/buyback/metadata work survive unrelated failures. Current standalone harvest default3600 versus historical omitted14400, bucket override precedence and successful receipt/event coalescing remain explicit; simulated/ambiguous/reverted work cannot advance success clocks.
  - Bound initial eth_call/estimate by loaded max_gas_limit, then full125% gas, original price/fee/day/funding/nonce/head/deadline checks; preserve included/separate L1 and explicit future-only profile2. Probe keeps optional pacing(default0),401/403/429 endpoint stop and90s/100logical/200POST bounds; test/lab6,000RPC/900s profiles do not become production defaults or justify larger limits.
  - Use systemd>=240 main-process progress/watchdog120s, whole-cgroup termination/no core, persistent same-inode safe Unix locks and no overlapping writer. Cast keeps64KiB combined30/90s work+2s cleanup and<=50ms bounded reap masking; stop/capture failure never proves no broadcast, and actual DNS/kernel/escaped-child containment remains a host obligation.
  - Health binds exact config/source/policy and canonical conversion headers/depth/chronology, paid reverts/cooldowns, explicit stopped/incompatible/unavailable states and original pending truth. Sanitized original cycle failure precedes fallible health write; fixed os_errno/reported-hash candidate is diagnostic, not validated transaction acceptance. Fresh install rejects foreign/nonregular tool ownership; config changes need controlled same-journal restart.
  - Compact logs preserve every event/field/order/flush;32-ID previews retain full counts/completeness/full sorted-list digest and the entire journal. Enforce exact64KiB selection/1MiB export/10,000-entry serial desktop archive bounds before publication; identical existing snapshots may verify at cap. Preserve originals/partials on refusal, with no automatic prune, journal reformat, source rebind or heartbeat restart.
  - Unsigned backup/scheduler/alert/sidecar tools retain external trust, exact original raw config/policy/release/source13/19, protected paths/signer masks, shared nonblocking locks and exact selected generation/outbox IDs/sequence/pending first_seen. Missing state, raced capture or uncertain fsync needs review, never init/repair/reset. Qualify real providers/full jobs/max-state/cadence/fees/host/OS/second-host signer fencing/live channels/durability/sustained operation and independent adoption; source publication closes none.
  - Qualify V12 ProtocolPolicy2 with matching keeper and health checks, actual source/runtime pins and sale lifecycle. Reject mixed builds. Preserve existing journal, recovery package and provider identities. No new configuration can authorize adopting an old journal.
  - Keep [V12 diagnostics](docs/OPERATOR_MANUAL.md#inspect-v12-keeper-decisions) separate from live admission. Verify all seven keeper-only calls and public harvesting through the selected operating release.

  </details>

<a id="task-keeper-recovery"></a>

- [ ] **[Rehearse keeper outage & server recovery](docs/KEEPER_REHEARSALS.md)** - In progress. Keeper diagnostics now use compact logs/health with honest32-ID previews and full counts/digests, while exact publication and desktop archive bounds preserve original journals and recovery data. Earlier desktop-kit once-only recovery remains source-scoped. Matching release/policy adoption, actual OS/second-host/signer fencing, public canonical reconciliation, real channels/providers, durability, sustained operation and independent approval remain open.

  <details>
  <summary>Acceptance criteria</summary>

  - Rehearse actual multi-day outage/lost-server/stale-or-missing-state/role-key rotation and full normal encrypted-Cast scheduling under exact reviewed production roles/configuration, including pool/input stops, range changes, feed/venue failure, parking/resume, royalty opening synchronization and canonical abort; inert recovery dispatchers/local clocks are finite partial evidence only.
  - Fence every old writer/restart path and terminate all descendants before replacement, retain safe persistent lock inode and original config/journal/pending/signed-transaction/hash/nonce/spend/inclusion-day fee review/anchor. Same key or explicit unused replacement sender has separate reviewed state/lock/health; per-sender budgets are not a global spending cap. Hashless uncertainty blocks new sends until independent no-live reconciliation.
  - Recover original paid/accepted hash once, validate canonical transaction/receipt/confirmations/full L1+L2 fees and booked anchor across midnight/reorg/slow reads, and preserve cooldown/reset/jitter/priority clocks. Degraded receipt recovery may settle accounting before a separate fresh healthy/dry cycle;240s is not minimum sleep and earlier confirmation deadlines retain priority.
  - Rehearse actual permission/disk-full/quota/readonly/EIO/corruption/serialization and pre/post-rename-directory-fsync failures. Strict duplicate/nonfinite/top-level validation, original-error diagnostics and preserved complete/partial files prohibit deleting anchors, changing timestamps, resetting nonce/spend, guessing defaults or rolling back an uncertain commit by assumption.
  - Capture exact native journal and scheduler/alert sidecars with external trusted manifests, raw/semantic config/policy and matching original release/source13/19; restore only fresh independent private files/new empty locks and unsigned plans. Native default16MiB/60s/current900s capture age, real time/trusted floors and exact pending/outbox/sequence/first_seen remain; old86400s synthetic review is not operating freshness and new locks prove no ownership/fencing.
  - Reconstruct complete off-host application kit with original logical paths and reviewed protected layout/signer separation; inventory actual interpreter/stdlib/ELF aliases/root/mount/UID/copy identities, with original app folders unavailable. Retained same-host OS/runtime/running isolated chain is not lost OS/chain/second-host recovery; include an original harvest before exact180s deadline without clock/cap override.
  - Preserve observer pending clock/outbox through unavailable/final-invalid input, exact source/policy/config rebind rules, dual-existing capture locks, signer masks and partial-generation capacity. Lost observer state/temp residue/uncertain selection cannot auto-init/rebind/prune; qualify hard supervisor timeout, actual backup/alert/off-host/host-down delivery and retention independently.
  - Capture final financial/diagnostic vectors before dependent-node teardown; interruption continues only saved status/stop/export, no setup/source/capture/send replay or repaired-result relabel. Rehearse real DNS/slow-body/provider stalls, restart storms, loaded settings, Unix storage/locks, RPO/RTO/key fencing and sustained observation gaps with existing limits and independent approval; keep original environments/Anvil8902 and user-paused heartbeat untouched.
  - Preserve matching releases for pending recovery. A bounded journal review cannot authorize signer or writer adoption. Verify explicit V12 recovery, health and source closure before operation.

  </details>

<a id="task-deployment-initcode"></a>

- [ ] **[Qualify exact constructor arguments and deployment size](docs/DEPLOYMENT_PREPARATION.md)** - In progress. The [isolated V12 rehearsal](reports/CURRENT_REVIEW.md#v12-launch-and-recovery) verified 25 CREATEs, 19 bindings, 39 instances and 124 state checks. Peak padded gas was 13,346,994 locally. Verify actual dependencies, content root, fees, nonce and authority envelope separately. Preserve prior F6 and compact V11 results in their original scopes.

  <details>
  <summary>Acceptance criteria</summary>

  - Freeze exact assembled V12/payload7 source/build/dependency/ABI/runtime/data pins and actual dynamic NFT URI/constructor arguments, including controller3addresses/96ABI bytes, fixed renderer/typed children/RewardsCanonical parent and all intended getter-derived helpers. Historical build families and consumed dummy roots/local addresses are not release inputs.
  - Enforce EIP-170/EIP-3860 and full normal runtime/initcode/returned-code limits without compiler/profile/gate relaxation; current tight byte margins are source-specific, not future edit allowance or actual constructor/provider qualification. Keep frozen qualified source unchanged solely for an editorial comment.
  - Reject source/order drift, nonce overflow/exhaustion, forward references, known protocol/dependency/governance collisions and disagreeing manual addresses. EOA nonce/address math assumes exactly25CREATE/19interleaved ordinary bindings without inserted/failed/replaced/delegated-wallet work; actual control/code/confirmed-pending nonce and extra setup capacity require separate proof.
  - Before adoption require actual bootstrap/role/module/helper/token/venue/artwork/mint/policy/readback, the complete 39-instance graph and all 124 V12 construction reads plus configured settings and complete source/receipt/runtime/immutables; unknown values remain blocked/null/unverified, not guessed from an offline plan.
  - Qualify complete target constructor/calldata/setup fees and actual maximum cold workload with fresh full padding, original gas/fee/day/native-funding and internal allowances. Historical2.5M keeper example/body measurements/local constructor doubles cannot justify raising limits or imply public deployment acceptance.
  - Keep separately authorized stages: fresh exact construction/bindings, actual deployed readback, complete seal readiness and public opening. Old private slots/payloads/journals, mint/rarity inventory and local rehearsal addresses are never relabelled as final; independent approval remains required.
  - Require exact V12 compiler input/output and object identity in addition to size. Refuse collisions between known contracts, sequencer, paid recipients and authority roles before transaction planning. Independently validate unknown children, wallet control and payment acceptance.

  </details>


## Future migration

Current source-chain custody and destination qualification, plus explicitly deferred future scope. External token/chain conversion does not relocate NFT ownership or reward accounting.

<a id="task-migration-framework"></a>

- [ ] **[Qualify same-pair pool moves and collective holder exit](docs/GOVERNED_CUSTODY_HANDOFF.md)** - In progress. Same-native-ETH/ZZZ moves and parking remain before collective exit. External custody/bridge/different-pair return paths are removed. Governance shutdown returns actual principal to NFT holders; post-exit whole-collection handoff is unsupported.

  <details>
  <summary>Acceptance criteria</summary>

  - Before terminal exit allow only reviewed admitted same-native-ETH/fixed-ZZZ moves or paused raw parking/fully guarded resume with exact current runtime/custody/bucket/share and captured execution controls; close/harvest both physical legs.
  - Pause/park does not clear depositsEnabled; deliberately review destination capacity, sole contribution pool and balancing/conversion routes. No bucket merge/reassignment, arbitrary custody recipient, different-pair executor, main-only close or bridge.
  - Irreversible governance holder return preserves exact allocated ETH/ZZZ, earned rewards, royalties/current-owner fallback and no reopening. Current whole-collection canonical V12 is pre-exit only; post-exit royalty successor or issuer/chain exchange needs a separately reviewed implementation/fresh deployment.

  </details>

<a id="task-destination-slots"></a>

- [ ] **[Qualify destination LP capacity and contribution cutover](docs/GOVERNED_CUSTODY_HANDOFF.md)** - In progress. Permanent bucket reservations and one contribution pool at a time are implemented. Qualify actual destination LP, available capacity, preserved bucket shares and deliberate contribution-destination cutover, direct Entry source policies and reviewed Vault balancing venues after movement.

  <details>
  <summary>Acceptance criteria</summary>

  - Reserve/admit actual initialized native ETH/fixed-ZZZ destination before pre-exit move/park/resume; verify permanent bucket capacity/identity, custody epoch/currencies, actual Vault-owned minted LP/both-leg closure and unchanged shares.
  - Switch the one contribution pool and exact qualified direct Entry/Vault balancing/conversion policies deliberately after movement; pause/park alone does not disable deposits or merge bucket domains.
  - Issuer/chain/different-pair changes require collective holder return and a separately reviewed new deployment, with no operator custody address or implicit NFT/accounting continuity.

  </details>


---

Generated from [the task ledger](docs/project-todo.json). Update that ledger, then run `python scripts/sync-project-todo.py`; use `--check` to detect stale generated content.

Snapshot SHA-256: `e7419fa3b6a04d5835bf3d696ee7e3aa1552ff1fc0b5bc46f87da78ded79e672`.
