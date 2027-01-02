# PoPL project Todo

**PoPL · Guarded fixed-artwork V12 · Reviewed 2027-01-02 · Undeployed · Production NOT APPROVED**

<!-- progress -->
**83 tasks** · 6 to do · 41 in progress · 35 implemented · 1 excluded
<!-- /progress -->

[Start here](#what-to-do-next) · [Plan](#completion-plan) · [Blockers](#open-findings) · [Release order](#release-order) · [23 packages](#acceptance-packages) · [Tasks](#tasks-by-area) · [Evidence](#verification-and-history)

## What to do next

**Unified RC1 · Published and rebuilt from clean GitHub checkouts.**
[AAA `2bb3097d`](https://github.com/ABEF/AAA/commit/2bb3097d0a044f944ae6a79c5905ccd15aec1e55)
and [AAA-website `2a2c672c`](https://github.com/ABEF/AAA-website/commit/2a2c672c01c304c2a4302edf031c43863b210584)
reproduced the exact [2,466-file candidate](evidence/popl-offline-20261231/VAULT_RC_UNIFIED_PUBLICATION.json)
with fresh compiler output. The website source was already current.
[Build and verify one tree](docs/OPERATOR_MANUAL.md#build-and-verify-unified-rc1)
for the keeper correction, both price feeds and the Robinhood payout reader.
The [earlier integration review](evidence/popl-offline-20261231/VAULT_RC_UNIFIED.json)
ran the consumer checks against 39 synthetic contract projections.
The combined build retains the contracts, website, limits and 38 keeper
sources from the keeper-only candidate. Use the joined [history and restore](docs/OPERATOR_MANUAL.md#verify-unified-history-and-restoration)
and [Safe payout](docs/OPERATOR_MANUAL.md#verify-a-safe-payout-with-unified-rc1)
commands with this tree. Earlier standalone tools remain for their own inputs.
Use the [clean source procedure](docs/OPERATOR_MANUAL.md#reconstruct-unified-rc1-from-clean-checkouts)
to check publication. Operator approval, a fresh operating checkpoint, actual
provider checks and the keeper state transition remain open.

**Published reference.** Start with [PoPL assembly](docs/DEPLOYMENT_PREPARATION.md#fixed-artwork-release-candidate).
Match the [manifest](release/popl.json), service sources, operator review and
matching local `../../aaa-website/v12` modules together. The earlier website revision predates the shared read queue.
The [assembled release](docs/OPERATOR_MANUAL.md#verify-the-assembled-release-before-adoption)
includes the corrected indexer and earnings replay. Use newly reviewed
checkpoints for this release. See [website contributions](evidence/popl-readiness-20261218/ENTRY.json),
[operator controls](evidence/popl-readiness-20261218/CONTROLS.json) and
[replacement recovery](evidence/popl-readiness-20261218/HISTORY.json).
Earlier checks covered [interrupted exit](evidence/popl-continuity-20261218/EXIT.json),
[history recovery](evidence/popl-continuity-20261218/HISTORY.json) and
[authority transfer](evidence/popl-continuity-20261218/ROLES.json). Verify pending
mint-payment nominations and independent role grants before changing governance.
Before adoption, verify real configuration, checkpoint identity, RPC performance
and the complete wallet path. Preserve old records under their original pins.

**Vault RC1 source is published for review.** [Assemble and verify the candidate](docs/DEPLOYMENT_PREPARATION.md#assemble-the-optimized-vault-candidate)
separately. The [candidate manifest](release/vault-rc1/popl.json) and its operator
tools belong together. The original manifest, sites and services are unchanged.
[RC1 recovery, pool moves, contract recipients and setup](#published-compiler-and-holder-checks)
passed in isolation. The new [unsigned setup check](docs/OPERATOR_MANUAL.md#compare-rc1-setup-before-any-write)
compares all 12 setup families against a separately prepared binding graph.
The [interruption checker](docs/OPERATOR_MANUAL.md#check-rc1-setup-after-an-interruption)
now includes both independent pause calls. Check the [original sale file](docs/OPERATOR_MANUAL.md#compare-rc1-sale-proof-files)
and [escrow grants on both collections](docs/HOLDER_PREFLIGHT.md#escrow-deposit-records-and-approvals).
The [RC1 operations checks](evidence/popl-offline-20261231/VAULT_RC_OPERATIONS.json)
now cover interrupted ZZZ contributions, keeper restore identity and
the local artwork delivery. [Review both collections' transfer permissions](docs/HOLDER_PREFLIGHT.md#review-transfer-permissions-on-both-collections)
before finishing a handoff or abort. An empty result cannot prove log coverage.
The [RC1 transition checks](evidence/popl-offline-20261231/VAULT_RC_TRANSITIONS.json)
cover native contributions after trades, revenue from both positions
and a governance change. Use the [new sealed authority review](docs/OPERATOR_MANUAL.md#compare-governance-and-role-history)
to compare grants and nominations between two confirmed blocks. Pending
wallet operations require independent reconciliation before address reuse.
The [RC1 reward checks](evidence/popl-offline-20261231/VAULT_RC_REWARDS.json)
cover compounding, conversion after a direct ZZZ claim, a sale with zero
activations at opening and a token that refuses reads by the royalty ledger.
[Check the backing of each original currency](docs/OPERATOR_MANUAL.md#check-royalty-backing-by-currency)
before reviewing an allocation. The checker needs the actual registry,
runtime pins and a confirmed block for a live review.
[RC1 settlement](evidence/popl-offline-20261231/VAULT_RC_SETTLEMENT.json)
now covers liquid reserves, both burn paths, reward continuity after
principal payout and recovery of a rejected PUBLIC checkout. [Compare each
LP balance with its own book](docs/OPERATOR_MANUAL.md#check-liquid-lp-balances-by-contract)
before responding to a shortage or surplus. The reviewed buyback maximum
is configurable. Verify the current value separately from the constructor.
[RC1 continuity](evidence/popl-offline-20261231/VAULT_RC_CONTINUITY.json)
covers a guarded two → one → two LP change, presale proof replacement,
metadata through holder payout and an offline four-wallet history restore.
[Check the restored reader and its separate catalogue](docs/OPERATOR_MANUAL.md#verify-the-restored-reader-files-together)
before live canonical verification. A valid backup by itself cannot pass that check.
[RC1 price and authority checks](evidence/popl-offline-20261231/VAULT_RC_SAFETY.json)
now cover contribution retries, ordinary adjustments in both directions
and an offline [wallet queue review](docs/OPERATOR_MANUAL.md#check-outstanding-wallet-operations-offline).
A price outage or handover can leave earlier authorizations usable.
Resolve the original submission before retrying or reusing an address.
[RC1 reconstruction](docs/OPERATOR_MANUAL.md#reproduce-rc1-from-both-repositories)
matched all 2,465 files from clean GitHub checkouts of
[AAA `a60e1168`](https://github.com/ABEF/AAA/commit/a60e11685371a25336233d0fde38b11a4b483a54)
and [AAA-website `2a2c672c`](https://github.com/ABEF/AAA-website/commit/2a2c672c01c304c2a4302edf031c43863b210584).
The [publication check](evidence/popl-offline-20261231/VAULT_RC_PUBLICATION.json)
resolves five missing source inputs. It reused the reviewed compiler output.
[Fresh RC1 compilation](docs/OPERATOR_MANUAL.md#recompile-rc1-without-a-saved-build)
now reproduces the same 2,465 files from those local commits without
a saved build. No branch or release adoption is implied.
The original [offline evidence](evidence/popl-offline-20261231/VAULT_RC_REPRODUCTION.json)
covers contribution shares and the 1,000-ID holder payout continuation.
[Cold RC1 simulations](docs/ROBINHOOD_GAS.md#cold-rc1-entry-and-payout-checks)
fit the 32M contribution budget with full padding for ETH activation and
post-transfer ZZZ growth. On exit, two groups of 32 IDs returned identical
low estimates and paid nobody at those limits. Use the reviewed distribution
budget and [compare the final wallet draft](docs/OPERATOR_MANUAL.md#compare-the-final-payout-draft).
[Additional cold RC1 checks](docs/ROBINHOOD_GAS.md#rc1-contribution-and-maintenance-budgets)
cover the opposite contribution direction, the website's minimums, both
harvests, compounding, LP conversions and royalty recovery. ZZZ activation
peaked at 27,941,610 padded gas in these new branches. The keeper can
[defer a small conversion on cost](docs/OPERATOR_MANUAL.md#check-whether-an-lp-conversion-pays-for-gas)
even with sufficient gas capacity. Keep the limits and check live economics
before scheduling real work.
[RC1 recovery checks](docs/ROBINHOOD_GAS.md#rc1-allowance-mode-and-claim-recovery)
now cover nonzero allowances, two → one → two positions and 32 reward
entries after principal payment. **A transfer cannot cancel a wallet call.**
If the NFT returns, an old unexpired call can become executable again.
For governance, [reconcile disappearing operations](docs/OPERATOR_MANUAL.md#explain-a-disappearing-wallet-operation)
between pinned reviews. Actual cancellation evidence still needs independent
verification.
[Extended RC1 checks](evidence/popl-offline-20261231/VAULT_RC_STRESS.json)
covered seven LP replacements, overlapping price failures and interrupted
keeper settlement. Four old LP targets became too high. An earlier growth
call remained executable. Reconcile submissions before requesting a new
signature. After a keeper restart, [clear old samples](docs/OPERATOR_MANUAL.md#resume-after-an-interrupted-observation)
before relying on a new ordinary window.
[Joined RC1 checks](evidence/popl-offline-20261231/VAULT_RC_INTERLEAVED.json)
now cover contributions during LP replacement, prefunded balances through
999 payouts and history recovery after two blocks were replaced.
**Carry retirement history across operator reviews.** A keeper could
regain access without an alert from either review alone. Use the
[continuity check](docs/OPERATOR_MANUAL.md#explain-a-disappearing-wallet-operation)
with the independently saved capture digest before resuming.
**Before changing sale terms**, [check pending checkouts](docs/OPERATOR_MANUAL.md#change-sale-terms-during-minting).
In RC1, identical PUBLIC calldata could pay a different platform fee at
unchanged gross. [Local settlement and policy checks](evidence/popl-offline-20261231/VAULT_RC_SALE_LIFECYCLE.json)
cover this change, two staggered royalty recoveries and restored entry settings.

[RC1 payout and recovery checks](evidence/popl-offline-20261231/VAULT_RC_ALERTS_AND_PAYOUTS.json)
now cover deferred principal after transfer, mixed claim failures and backup
continuity. A successful outer wallet transaction can pay zero claims. Verify
the [actual claim result](docs/OPERATOR_MANUAL.md#verify-claims-from-a-contract-wallet)
before preparing another batch. Before keeper recovery, [compare retained
backups](docs/OPERATOR_MANUAL.md#compare-keeper-backups-before-restoration)
and resolve missing transaction or alert records independently.

**1 January review.** [Joined claims, portfolio and keeper checks](evidence/popl-offline-20261231/VAULT_RC_WALLET_AND_RESTART.json)
settled all 134 selected rights in simulation, reconciled 12 mixed-owner
views and resumed from the last interrupted reset. The original catalogue
collector could omit both sources for a valid price policy. Use the
[separate reader review](docs/OPERATOR_MANUAL.md#check-the-corrected-dual-price-reader)
to reproduce the correction. Preserve the verified RC1 assembly. The
corrected source needs new catalogue and checkpoint review before any use.

[Clean source verification](evidence/popl-offline-20261231/VAULT_RC_WALLET_PUBLICATION.json)
at [AAA `8df90375`](https://github.com/ABEF/AAA/commit/8df90375f0e494550dc2783ab384d3c590815655)
and [AAA-website `2a2c672c`](https://github.com/ABEF/AAA-website/commit/2a2c672c01c304c2a4302edf031c43863b210584)
reproduced the original 2,465 files with the pinned compiler output and
independently rebuilt the 175-file reader. The source pair adds offline
review tools. It changes no live services or selected contract inputs.

[RC1 offline follow-up](evidence/popl-offline-20261231/VAULT_RC_SERVICE_CONTINUITY.json)
covers a full Claim all without a process restart, restored dual-price
wallet views, interrupted keeper replacement and metadata for a parked
and resumed bucket. Use the [corrected reader's restore tool](docs/OPERATOR_MANUAL.md#restore-the-corrected-rc1-reader)
and [compare replacement records](docs/OPERATOR_MANUAL.md#compare-rc1-keeper-rotation-records)
before considering adoption. Parking and resuming need a separate
[metadata check](docs/OPERATOR_MANUAL.md#diagnose-artwork-after-an-lp-change).

**2 January · Wallet cancellation, delivery and recovery.**
[Seven RC1 records](evidence/popl-offline-20261231/VAULT_RC_CANCEL_DELIVERY_RECOVERY.json)
cover competing approvals, displayed metadata and an unsigned keeper restart.
A cancellation at one nonce left a later approved keeper grant usable on both
Safe variants. Compare every affected nonce. Parking and resuming changed
999 metadata records without changing any picture. Check both ordinal
directions, because identical art can belong to different NFTs. The Ubuntu
receiver recovered once after interruption using a fresh synthetic transfer
from Windows.


**2 January · Principal payouts and holder checks.** [Six RC1 results and
two public height readings](evidence/popl-offline-20261231/VAULT_RC_PRINCIPAL_REVIEW.json)
show why two successful wallet calls can have different payout results.
The [new rollup reader](docs/OPERATOR_MANUAL.md#verify-the-robinhood-principal-reader)
keeps the canonical hash and checks the actual Robinhood height through
ArbSys. The original batched reader compared a different number. Keep both
identities separate. The 1,000-row local comparison used a simulated rollup
reply. No existing package or live service adopted this candidate.

For a holder return, compare the [final direct wallet simulation](docs/OPERATOR_MANUAL.md#check-the-final-direct-wallet-simulation)
or [Safe execution and ledger](docs/OPERATOR_MANUAL.md#reconcile-a-safe-principal-payment)
as appropriate. For the separate replacement path, [compare owner and
permission pages](docs/OPERATOR_MANUAL.md#compare-owners-and-permissions-before-commit-or-recovery)
before commitment or recovery. Actual authority, complete canonical history,
real recipient behavior, funding, escrow release and finality remain open.

**Consecutive blocks and recovery.** [New evidence](evidence/popl-offline-20261231/VAULT_RC_ADJACENT_BLOCKS.json)
covers a keeper read that could precede a confirmed reset, two consecutive
Safe payment inventories and the history boundary. Both public RPCs observed
the same two Robinhood blocks with identical timestamps. Require the
[reset block check](docs/OPERATOR_MANUAL.md#verify-the-reset-block-before-resuming),
[receipt-pinned inventory](docs/OPERATOR_MANUAL.md#capture-the-two-payout-blocks)
and [independent earnings comparison](docs/OPERATOR_MANUAL.md#compare-rc1-history-with-an-independent-provider).
The first keeper correction is an intermediate build.

**Keeper integration and Ubuntu recovery.** The [guarded RC1 candidate](docs/OPERATOR_MANUAL.md#verify-the-integrated-keeper-candidate)
checks both the reset and the latest receipt through the final gas review.
[Isolated Ubuntu](evidence/popl-offline-20261231/VAULT_RC_GUARDED_KEEPER_UBUNTU.json)
held nine conflicting reads, accepted three healthy cases and recovered
two synthetic receipts without resending or double charging. This covers
the keeper only. Production provider failover, signer fencing and a reviewed
state transition remain open.

Next, verify the chosen authority wallet and live grants, custody, complete
history, actual content and OpenSea indexing, independent signer exclusion
and off-host recovery, provider capacity and the selected market.
Complete separate release review before adoption.
Do not carry over approval or use a published-build journal with RC1.

**31 December offline follow-up.** [Compiler, dependencies and holder exposure](#published-compiler-and-holder-checks)
now have additional evidence for the published sources. The fresh compile
matched the complete reviewed output. The market exercise separates a
trader’s wallet from the rights attached to their 999 NFTs. No change to
LP settings, NFT rights or launch approval follows.

**31 December published source.** [AAA `20e0821c`](https://github.com/ABEF/AAA/commit/20e0821cc6906fcf31b64c1b1b8f28cea23c1cce)
and [AAA-website `2a2c672`](https://github.com/ABEF/AAA-website/commit/2a2c672c01c304c2a4302edf031c43863b210584)
reproduced [all 2,464 files](#clean-assembly-and-economic-boundaries) from
clean checkouts. The 25 previous input mismatches are resolved. Preserve these
source IDs when comparing later documentation commits. Production approval
and live adoption remain open.
The same offline pass covered overlapping ZZZ approvals, a revised royalty
deadline and execution of the 5% burn reserve.

**31 December deadline and recovery checks.** Use the [new keeper identity](evidence/v12-keeper-wakeup-20261231/INDEX.json)
and release `31cc730dd4d064af5f12a7eb2b5512e9fa5f6d3a2939e69e4c21abc840b605a1`.
The unsigned keeper wakes once for a check missed during another job.
The [new local checks](#scheduler-payout-and-refresh-recovery) also cover
omitted direct payouts and interrupted metadata refreshes. The prior
[automatic gas guard](#automatic-observation-gas-review) used `bc1a9b27…`.
Keep the original assembly with any saved request or journal. Verify live
timing, recovery and delivery separately.

**31 December offline checks.** [New evidence](#construction-wallet-cost-and-refresh-checks)
covers all 39 construction inputs and returns, contract-wallet claims, paid
keeper and trader accounting, and recovery of a 50-ID refresh. The initial
[observation timing boundary](docs/OPERATOR_MANUAL.md#check-observation-gas-across-a-timing-boundary)
control exhausted its padded allowance at maturity. Keep the diagnostic as
independent evidence alongside the automatic guard. Public execution,
provider fees, actual construction and OpenSea delivery remain unverified.

**31 December authority, sale and payout checks.** [New evidence](#operator-turnover-and-sale-limits)
covers retained permissions, both mint-recipient orderings, complete sale
campaigns and contract receivers. The [updated operator tool](docs/OPERATOR_MANUAL.md#reconcile-a-ready-exit-before-another-payment)
now checks historical payment senders and direct owner fallback receipts.
These results used `f4d577c2…`. Its predecessor remains
the source for the Entry timing evidence.

**31 December replacement checks.** [Current results](#replacement-safety-and-recovery)
cover cold relay groups, budget reductions, interrupted submissions, contract
owners and late royalties. Use [fresh V12 holder pages](docs/HOLDER_PREFLIGHT.md)
and [receipt reconciliation](docs/OPERATOR_MANUAL.md#recover-one-interrupted-relay-submission).
Real custody compatibility, chain execution costs and separate release approval remain open.

**30 December offline replacement and holder checks.** [New results](#offline-replacement-and-accounting-checks)
cover interrupted settlement and relay, separate commit and abort budgets,
two-bucket fee carry and final payout checks. Use [the recovery
calculator](docs/OPERATOR_MANUAL.md#size-a-paused-v12-replacement)
before sizing a replacement. Real fees, receiver behavior, escrow access
and independent acceptance remain open.

**30 December RPC quotas and billing.** [The current workload](#entry-rpc-quotas-and-billing)
exceeds Pinax Free even for one preview. Two Ubuntu waves within one
minute require 4,414 methods and project $0.026484 before credits. The
public endpoint returned no quota headers. No team plan or usage export
exists. Check paid burst capacity and the actual meter before adoption.

**30 December optimized Entry previews.** [Entry release `6f571e6d…`](#entry-binding-reads)
uses 430–434 RPC methods per preview. The [Ubuntu check](#ubuntu-entry-binding-checks)
verified all 301 reader outputs on Robinhood with synthetic targets.
Eight private unsigned previews finished within 13.719 s using recorded
network delays. Keep the 25 s deadline. Verify provider quotas, real
PoPL execution and billing before adoption.

**30 December Ubuntu preview capacity.** All eight [unsigned previews](#ubuntu-entry-capacity)
and four wallet reads passed on isolated Ubuntu. The slowest preview took
17.181 s under the 25 s deadline. Pinax passed both paced live checks.
This earlier release reached 650 calls/s. Verify current quotas and actual
closed-deployment traces before considering adoption.

**30 December grouped Entry checks.** Earlier offline assembly `0d640103…`
reduces [unsigned activation and LP growth](#grouped-entry-checks)
to 110–112 POSTs in the one-main fixture. Six paired comparisons matched.
Eight Windows HTTPS previews with recorded delays finished within
16.420 s alongside four reads. Actual provider throughput, live Entry
execution and adoption remain open. See the [Ubuntu follow-up](#ubuntu-entry-capacity).

**30 December Robinhood Entry TLS.** Two [live Pinax checks](#robinhood-entry-tls)
passed from Ubuntu. Replaying the measured delays in isolation gave
23.272–24.022 s for eight concurrent unsigned previews across two waves.
Direct ZZZ growth left 0.978 s under the 25 s limit and missed the
separate processing reserve target. Full live previews remain unqualified.

**30 December request-local Entry connections.** Earlier offline assembly
`abf01080…` adds [optional TLS reuse](#request-local-entry-connections)
for unsigned ETH and ZZZ activation, growth and exact approvals.
Eight previews shared traffic with four reads. Each preview used its own
connection and finished within 25 s. The slowest took 20.521 s with
simulated upstream delay. Provider qualification and adoption remain open.

**30 December grouped contribution previews.** Earlier local assembly
`f6b0ce00…` groups pinned reads for unsigned ETH and ZZZ activation, LP
growth and exact approvals when a reviewed operator policy enables it.
[Six paired cases](#grouped-contribution-previews) reduced sequential
POSTs by 83.1% with unchanged method counts and matching drafts. Both
growth checks with 25 ms added per POST finished within 25 seconds.
[Operator procedure](docs/OPERATOR_MANUAL.md#group-activation-and-growth-reads).
[Ubuntu worker and Robinhood results](#grouped-contribution-previews)
now cover all six paths under private concurrency and separate public
RPC controls. The slowest delayed preview took 20.808 s. The public
transport misses the projected budget. Live previews remain unqualified.

**30 December HTTPS and unsigned previews.** Earlier assembly
`e7095a92…` keeps the [measured read path](#https-wallet-qualification)
and changes two unsigned validators. Pair the reader and preview identities
offline. [Private Ubuntu HTTPS](#https-wallet-qualification) passed both
routing layouts. On the root layout, Chrome then verified all five unsigned
actions while two clients read wallets. The subsequent
[supervised run](#shared-ip-previews-and-provider-sizing) passed 61 dispatches
with two browser sessions, two additional readers and all three worker pools.
Use the [provider screen](docs/OPERATOR_MANUAL.md#size-wallet-reads-and-unsigned-previews)
to compare the combined workload with a prospective plan. Maximum mixed
wallets, sustained traffic, real archive/finality and the independently
hosted service layout remain open.

**30 December paired wallet reads.** [Reader](#shared-wallet-reads-and-prices)
`525216f9…` combines each card and its earnings under one confirmed snapshot.
It passed a 1,000-NFT Chrome lookup, four browsers behind one client key
and three consecutive Ubuntu waves. The last shared lookup took 119.16 s
including admission. Production HTTPS, providers, sustained traffic and successor
coverage remain open. Use the [new checkpoint procedure](docs/OPERATOR_MANUAL.md#check-paired-wallet-reads).

**30 December linked browser and payout checks.** [New evidence](#browser-and-payment-recovery)
covers the packaged browser with real loopback API requests, six unsigned
claim plans and a discarded payout block. That earlier reader
`d835f0b0…` retains its own checkpoint and the original failures.

**30 December release, payout and metadata follow-through.** [The isolated review](#clean-release-and-recovery-rehearsal)
matched 2,460 assembled files from the two Git indexes and reviewed external
inputs. The 616 remaining NFTs were paid across five restarts. Two complete
1,000-NFT metadata scans covered active and exited positions. Before adoption,
verify the approved commits in fresh checkouts, actual governance and RPC costs,
and delivery through the intended host and marketplace. No service changed.

**30 December payout and wallet recovery.** [The paging rehearsal](#payout-pages-and-competing-wallet-histories)
covers faster inventory, partial simulations, owner changes, two competing
histories and interrupted wallet refreshes. Use [the operator procedure](docs/OPERATOR_MANUAL.md#reconcile-a-ready-exit-before-another-payment).
Qualify exact-hash creation calls, governance funding, complete fees and
hosted recovery against the intended provider before adopting this release.

**30 December full population.** [The new checks](#full-population-and-receipt-recovery)
covered 1,000 active NFTs across four buckets, interrupted principal payments
and two wallets backed by local receipts. Use the [new unsigned inventory](docs/OPERATOR_MANUAL.md#reconcile-a-ready-exit-before-another-payment).
Before adoption, test the actual operator envelope and provider at full size.
Keep the production pool decision separate.

**30 December four-bucket follow-up.** [The joined check](#30-december-four-bucket-exit-and-wallet)
reconciled all 1,000 mint ordinals and 17 positive principal payments. The
new reader checks wallet totals against visible cards. Use the new release
manifest. A real archive, provider and hosted end-to-end replay remain open.

**30 December accounting and permission review.** [New results](#30-december-accounting-and-permission-checks)
cover two active buckets, governance handover and the replacement keeper's
first observation. Use the updated pre-seal observer and repeat the full
witness check on actual records before seeking approval.

**30 December follow-up.** [Wallet and recovery checks](#30-december-wallet-and-recovery-checks)
cover same-browser admission, interrupted keeper rotation on Ubuntu and two
1,000-NFT replacement layouts. The new website pins require a matching
checkout. Production traffic, independent signer recovery and real handoff
costs remain open.

**19 December audit.** [Current results and open risks](#19-december-release-review)
cover all 23 packages. [Follow-up checks](#19-december-combined-recovery-and-wallet-checks)
now include delayed inclusion, interrupted keeper writes, combined royalty
faults, updated unsigned sale reviews and fresh lab checkpoints. Actual
checkout, live checkpoints and provider acceptance remain open.

**While the production pool is undecided.** Review the [pool-independent results](#checks-without-a-production-pool). The guarded V12 planner, backend and keeper now agree on the [offline graph](evidence/v12-guard-admission-20261214/INDEX.json). The [Ubuntu outage comparison](evidence/v12-keeper-faults-20261214/UBUNTU.json), [key replacement model](evidence/v12-rotation-20261214/INDEX.json) and [ordinary adjustment checks](evidence/v12-market-risk-20261214/INDEX.json) passed in their separate labs. The [historical ETH/ZZZ comparison](docs/LP_EXECUTION_POLICY.md#historical-eth-and-zzz-replay) keeps 85% / 12h as the baseline. The [deeper venue check](docs/POOL_SELECTION.md#rebalance-depth-at-1-5-and-40-eth) found no qualifying alternate at 1, 5 or 40 ETH. The [low-swap comparison](docs/LP_EXECUTION_POLICY.md#smaller-and-zero-swaps-at-1-5-and-40-eth) found no reliable 40 ETH solution. Keep centered V12 unchanged and recheck new or materially deeper markets before admission. The [opening replay](evidence/v12-rights-20261216/OPENING.json), [royalty recoveries](evidence/v12-rights-20261216/OUTAGES.json) and [moving-block previews](evidence/v12-rights-20261216/PREVIEWS.json) now have isolated evidence. The [unsigned batch preview](evidence/v12-claims-delivery-20261218/CLAIMS.json), [transfer failure recovery](evidence/v12-claims-delivery-20261218/PAYMENTS.json) and [local image fallback](evidence/v12-claims-delivery-20261218/GATEWAY.json) passed isolated checks. Next, check the [keeper](#p20) on an independently fenced host, verify live content delivery and obtain genuine OpenSea checkout evidence. Size the RPC and replacement budgets before approving currency capacity. Keep [CF-DEP-01](#open-findings), deployment and sealing blocked pending independent acceptance.

**Start four external decisions at the same time.**

| Who | Evidence or decision needed | If unavailable |
| --- | --- | --- |
| Operator and OpenSea | Confirm a supported Robinhood publication route and how to obtain genuine unsigned examples for all three stages. Evaluate standard Studio first against the exact V12 sale terms. | Keep the current Merkle design and pursue supported custom checkout. Keep mint closed if neither path qualifies. |
| Operator and ZZZ team | The ZZZ team supplies [market and token details](#creator-tasks--zzz-team). Verify pricing independence. The operator selects the production pool and candidate routes. | Continue isolated work with the test pool. Keep actual pricing, depth and contribution approval open. |
| Infrastructure | Compare regional archive plans against the [measured demand](#wallet-qualification), tracing, billing and failover needs. Verify permitted traffic before a full trial. | Reject plans below the required capacity. A shared service can qualify. Keep the 120-second limit. |
| Operator | Identify actual governance, guardian, keeper, bootstrap and recipient roles, operating budget and responder. Choose a separately reviewed submission route for activation, growth and claims. | Continue unsigned preparation. Keep the public configuration null and the current browser signer Anvil-only. |

Use the [operator manual](docs/OPERATOR_MANUAL.md) for procedures, [call sheet](docs/V12_CALLS.md) for inputs and [approval record](docs/RELEASE_CHECKLIST.md) for decisions. This plan grants no transaction, deployment, sealing, service or launch authority.

## Completion plan

Begin the first seven workstreams in parallel. Prepare the evidence for the eighth as each result arrives. **Start** identifies work that can proceed before external dependencies arrive. **Finish** identifies the result to prove, sometimes on a separately authorized deployment. Use the [release order](#release-order) for timing. Each task open on 13 December 2026 has one primary workstream. Its linked packages still apply across workstreams. Record progress once in the [task rows](#tasks-by-area). Update the linked findings, package requirements and evidence when they change.

### 1. Release build and operator controls

**Start — Engineering.** Use the [separate guarded capsule](docs/DEPLOYMENT_PREPARATION.md#prepare-the-guarded-v12-candidate). Independently review the manager and executor together, including transitive dependencies, and qualify the actual configuration and full observer. Compare the constructor, bootstrap and [schema 4 history](docs/PRODUCTION_PREFLIGHT.md#v12-permission-history) with independent records. Preserve the refusal checks for missing history, unexpected grants and mismatched dependencies.

**Finish — Operator and engineering.** Rehearse key rotation, independent stops and emergency recovery. Match the intended wallet, all 25 creations, 19 bindings, 39 instances, 124 construction checks and 12 configuration families. Verify the irreversible settings before proposing a seal. Repeat the unsealed readback against the actual deployment before TEAM.

[Dependencies](#task-security-dependencies) · [Editable settings](#task-post-seal-configuration) · [Authorities](#task-authorities-prices) · [Permissions](#task-security-governance) · [Construction](#task-deployment-initcode) · [Full observer](#task-native-production-preflight)

### 2. OpenSea and artwork

**Start — Sale integration.** Use the [verified order and content](docs/ARTWORK_PUBLICATION.md#verify-the-v12-assignment-and-content) and [three local sale branches](docs/OPENSEA_MINT.md#rehearse-guarded-v12-sale-accounting) as references. Arrange access to an admitted drop. Match the actual fee and final sale end, including royalty opening exactly one hour later.

**Finish — Operator and sale integration.** Check publishing authority and actual unsigned TEAM, ALLOWLIST and PUBLIC responses. Rehearse exact payments, fee settlement, partial sales and rollback. Prove unused TEAM slots stay reserved. Verify served artwork and marketplace refresh through activation, growth, parking and exit on a rehearsal collection.

[Checkout](#task-opensea-mint) · [Order](#task-fair-draw) · [Delivery](#task-metadata-ops)

### 3. Prices, pool and execution

**Start — Market integration.** Review fixed ZZZ controls, upstream market overlap, token transfers and burns. Screen candidate routes for earned ZZZ separately. At equal prices the lab venue charges 1.002% before impact, already above the default 1% conversion allowance.

**Finish — Operator and market integration.** At pinned blocks, qualify two independent paths per priced asset. On a fork, compare both swap directions after removing both PoPL positions. Include shared reference venues, $100 activation, $5 growth, conversion and full replacement sizes. Reject insufficient depth or stale prices. Give the selected market inputs to workstreams 4, 5 and 8.

[Token](#task-creator-market-controls) · [Price sources](#task-creator-zzz-price) · [Depth](#task-creator-input-liquidity) · [Pool](#task-pons-qualification) · [Independent pricing](#task-dual-price-qualification) · [Routes](#task-lp-execution-routing)

### 4. Accounting, gas and strategy

**Start — Protocol engineering.** Extend the [fee-offset controls](docs/ECONOMICS.md#fees-during-an-lp-increase) and [guarded simulations](#checks-without-a-production-pool) beyond the [five sampled fee cycles](evidence/v12-aging-20261214/INDEX.json) to asymmetric inventory changes, multiple simultaneous real token faults and actual wallet wrappers. Reconcile attributed idle, claims, final fees, reserves and the last indivisible unit across changing cohorts.

**Finish — Protocol engineering.** Use the selected assets, routes and exact outer wallet calls. Check the 80/10/5/5 split separately from original-currency royalties. Verify one → two → one transitions, reversals, delayed observations, repeated costs and failed transactions at supported scale. Retain the [gas limits and full padding](#evidence-by-release). Any unexplained difference in holder rights or backing blocks release.

[Entry](#task-activation-assets) · [Owner limits](#task-reviewed-contribution-policy) · [Quotes](#task-activation-quotes) · [Shares](#task-security-share-accounting) · [LP settlement](#task-lp-eth-settlement) · [Royalties](#task-royalty-eth-settlement) · [Ownership](#task-security-ownership-rewards) · [Dust and faults](#task-asset-liveness-dust) · [Timing](#task-rebalance-confirmation-buffer) · [Strategy](#task-security-strategy) · [Keeper exposure](#task-security-keeper-manipulation) · [Market exposure](#task-security-external-manipulation)

### 5. Principal recovery and replacement

**Start — Protocol engineering.** Keep pool moves, terminal returns and pre-exit replacement on separate branches. Use [the confirmed exit inventory](docs/OPERATOR_MANUAL.md#reconcile-a-ready-exit-before-another-payment) after each batch. Use the [1,000-owner check](docs/HOLDER_COLLECTIVE_EXIT.md#guarded-v12-holder-rehearsal) for comparison. Price both [V12 replacement branches](docs/CANONICAL_HANDOFF.md#plan-direct-v12-calls-and-interruptions) at planned currency capacity before adopting it.

**Finish — Operator and protocol engineering.** Reconcile each owner after interrupted batches, transfers and rejected payouts. Verify no reopening after exit. For replacement, prove escrow access, classified backing, the next payout and fully funded abort. Record actual gas, cost and recovery time for the supported scale.

[Moves](#task-migration-framework) · [Slots](#task-destination-slots) · [Distribution](#task-custody-composition) · [Rejected payouts](#task-native-custody-recovery) · [Replacement](#task-security-chain-recovery)

### 6. Wallet, history and website

**Start — Backend and website engineering.** Use the [V12 browser](docs/FRONTEND_API.md#v12-browser-profile) separately from Source10. Compare raw replay with newly reviewed checkpoints and restored history. Verify mixed portfolios in a browser with real network latency. Check account changes, rejected approvals, receipts, pending recovery and stale views.

**Finish — Backend and website engineering.** On a matching sealed rehearsal deployment, compare all 105 binding results from the fourth helper with direct reads at the same confirmed block. With an approved provider, verify the [complete wallet workloads](#wallet-qualification) in the browser, including all eight cards. Repeat the [isolated TLS check](#https-wallet-qualification) with real browser traffic through the intended proxy. Four views require at least 96 seconds for 108 admissions on one idle key. Verify both same-browser waits and independent-device retries. Use a fresh snapshot for each admitted view. Measure queue time separately and retain the limits. Require the separately approved submission path and confirmed receipts for actions.

[Wallet choice](#task-wallet) · [Portfolio](#task-portfolio) · [History](#task-financial-history) · [Display](#task-live-history-ui) · [Interrupted actions](#task-transaction-ui)

### 7. Provider, keeper and Ubuntu recovery

**Start — Operations engineering.** Screen provider quotas and costs before benchmarking. Use the [matched Windows and Ubuntu results](evidence/v12-keeper-faults-20261214/UBUNTU.json) as the control for measuring real provider delays and alert delivery. Preserve prior recovery results with their original writer. Agree alert thresholds, response owner and trial duration with the operator before a separate clean-host rehearsal.

**Finish — Operator and operations engineering.** Prove archive reads, real fees, failover, the normal scheduler and independent hourly harvest. Interrupt pending work in rehearsal, fence the prior signer and restore on a clean second host. Verify off-host alerts, exact journals, original receipts and no resend. Repeat end to end with the V12 consumer.

[Provider and host](#task-host-services) · [Readiness](#task-operation-review) · [Keeper](#task-keeper-guardrails) · [Restore](#task-keeper-recovery) · [Integration](#task-security-integration)

### 8. Integrated qualification and approval

**Start — Release engineering.** Use the [package map](#checks-without-a-production-pool) and [all 23 acceptance requirements](#acceptance-packages). Reuse evidence only where release, dependencies, inputs and workload match. Carry forward each failure and its resolution. Arrange independent review of the exact candidate.

**Finish — Operator and independent reviewer.** Follow the gates below. Require traceable evidence for every applicable package and record outstanding decisions explicitly. A missing proof stays open. Repeat affected checks after any change.

### Checks without a production pool

These results narrow the work for each [acceptance package](#acceptance-packages). Each row separates local evidence from what still needs proof. [Operator instructions](docs/OPERATOR_MANUAL.md#review-the-v12-checks-before-choosing-a-market).

| Packages | Completed in isolation | Remaining qualification |
| --- | --- | --- |
| P01–P02, P11, P22 | Guarded compiler reproduction, internal static review, 39 projected contracts, governance change, keeper and guardian revocation, independent stops. Matched 90 privileged call-sheet entries including nominee and keeper calls. | Review the exact release and authorities. Obtain real construction records, independent permission history and current dependency review. |
| P03–P05 | Refused an uneconomic conversion and moved to another synthetic same-pair market at full bucket capacity. [102 native pool keys](evidence/v12-venues-20261214/POOLS.json) yielded four active alternatives within the modeled fee screen. None passed. | Select pool and independent sources, prove depth after withdrawal, approve affordable routes and verify regional RPC, full fees and failover. |
| P06–P10 | [Repeated contributions](evidence/v12-continuity-20261214/INDEX.json) passed through one and two positions in four separate scenarios. Checked two-way threshold timing, range and mode changes, four NFT conversion credits, mixed claims, buybacks and post-exit royalties. Separate guarded runs reconciled LP allocation from the first activation, 32 conversions and three overlapping royalty faults. Four further [ordinary adjustments](evidence/v12-turnover-20261214/INDEX.json) preserved shares while reducing marked LP value on every turn. [Four synthetic paths](evidence/v12-strategies-20261214/RESULTS.json) showed that fewer trades can leave an adjustment outstanding. [Historical replay](docs/LP_EXECUTION_POLICY.md#historical-eth-and-zzz-replay) compared three policies on 8,684 real swaps. At 1 ETH, 14 of 15 full-period arms completed no adjustment. The [smaller-swap paths](evidence/v12-low-swap-20261214/PATHS.json) separate successful no-trade replacements from refusals. Inventory-shaped ranges remain research only. | The [1,095-day projection](evidence/popl-integration-20261218/YEARS.json) extended the [730-day work](evidence/v12-aging-20261214/INDEX.json) with overlapping outages, late activation, transfers and six replacements. Verify sustained workloads, real wallet calls, actual assets and delays, independent trader outcomes, measured depth reductions and operating costs. |
| P12–P13 | Settled principal for 1,000 distinct owners in an earlier rehearsal. A separate interrupted run paid 1,000 unequal shares across two final owners with a receiver failure and transfers. Replayed [both replacement outcomes](evidence/v12-replacement-20261214/INDEX.json) with 1,000 active NFTs and two owners, then [600 and 1,000 owners](evidence/popl-next-20261230/HOLDERS.json). | [Safe wrapper controls](docs/ROBINHOOD_GAS.md#safe-principal-payments) and [cross-scan checks](docs/HOLDER_PREFLIGHT.md#freeze-final-review-and-recovery) now cover incomplete payments, owner conflicts and partial imports locally. Check independently prepared peers, actual operator wallet costs, escrow, finality and interruption duration. |
| P14–P16 | Verified the public order, metadata states, offline IPFS root, CAR contents and direct sale outcomes. | Confirm platform support, real unsigned checkouts and platform fees. Verify immutable hosting, delivery and refresh. |
| P17–P19 | Chrome displayed the original V12 fixture and five separately modelled unsigned previews. The newer V12 source handles two confirmed blocks without changing the displayed portfolio. Guarded binding and LP reads matched direct calls. The offline check compared 26 backend contract pins with the guarded graph. [Four queued tabs](evidence/popl-next-20261230/TABS.json) passed the same recorded portfolio. | The [joined claim check](evidence/popl-integration-20261218/CLAIMS.json) and [release restore](evidence/popl-integration-20261218/RESTORE.json) cover offline integration. Verify the production browser, wallet decision, live history, independent restore, provider and sustained concurrent reads. |
| P20–P21 | Matched unsigned V12 writer, health, backup, scheduler and recovery. Two earlier Ubuntu recovery branches passed. The earlier timing model reloaded 29 pending records. The Windows and isolated Ubuntu outage checks matched exactly. Each charged three synthetic receipts once. [V12 rotation](evidence/v12-rotation-20261214/INDEX.json) covered three settled alternatives and two unresolved ones. The [combined replay](evidence/popl-next-20261230/KEEPER.json) adds competing jobs and interrupted recovery on Ubuntu. | Prove independent host fencing, off-host alerts, live provider behavior, signing and sustained operation under separate approval. |
| P23 | Linked release-specific evidence and limits below. | Freeze only after resolving discrepancies. Require independent audit, remediation and separate operator approvals. |

[Pinned fork](#task-mainnet-fork) · [Authorized testnet](#task-testnet-rehearsal) · [Audit and approval](#task-audit-release)

**Separate decisions.** Keep the [larger load campaign](#task-capacity-campaign) deferred until requested or needed. A [funded mainnet rehearsal](#task-mainnet-rehearsal-retirement) requires separate approval, a separate collection and an explicit retirement plan. Preserve the [excluded disclosure](#task-purchase-rights). Neither optional exercise replaces required concurrency, fork or testnet checks.

## Open findings

Each finding maps to the work below. **Do not add these rows to the task count.** A passing local case closes only that case.

| ID | Evidence and unresolved condition | Where to close it |
| --- | --- | --- |
| **Q01** | The [historical pool reconstruction](evidence/v12-history-20261214/INDEX.json) reached zero active liquidity at block 110,428,709 and remained there through 137,000,000. The [alternate venue screen](evidence/v12-venues-20261214/INDEX.json) found no qualifying substitute for 1, 5 or 40 ETH. The [matched inventory screen](evidence/v12-low-swap-20261214/NEAR.json) found two conditional small trades at 1 ETH with alternative geometry and quote sizing. Neither qualifies a centered V12 route. Prior price checks found a timestamp incompatibility and shared ZZZ exposure. Select actual markets and demonstrate fresh, independent prices and usable post-withdrawal depth. The conditional [conversion](evidence/v12-lifecycle-20261213/CONVERSION.json) passed only after a favorable price change. Qualify an affordable independent route. [RC1 synthetic checks](#published-compiler-and-holder-checks) cover independent reader faults and reference disagreement. [Trading during overlapping outages](docs/ACTIVATION_PREPARATION.md#trades-during-a-feed-outage) gave different results for the two original requests. Source independence and real depth remain open. | [Prices](#p03) · [Markets](#p04) |
| **Q02** | Small archive, trace and fee samples exist. A keyless plan failed the earlier quota. The [combined screen](#shared-ip-previews-and-provider-sizing) now covers read waves, preview timing and daily calls. The [grouped entry comparison](#grouped-contribution-previews) reduces POSTs while retaining method demand. Pinax accepted 16-row groups and a discarded token trace. The stock timing projection failed for all six paths. The chain endpoint returned HTTP 403. [Entry TLS](#robinhood-entry-tls) passed two live connection checks and isolated timing replay. Direct ZZZ growth missed the planning reserve on that release. [Ubuntu replay](#ubuntu-entry-capacity) met it with 110–112 POSTs per preview. Pinax controls passed again. The [optimized Ubuntu replay](#ubuntu-entry-binding-checks) used 430–434 methods per preview. Both read programs passed on Pinax with synthetic targets. The [team quota and price screen](#entry-rpc-quotas-and-billing) rejects Pinax Free. No anonymous quota or paid throughput is proven. Reconcile actual metering and qualify sustained capacity, exact contribution traces and failover. The [principal reader](docs/OPERATOR_MANUAL.md#verify-the-robinhood-principal-reader) now has a separately pinned rollup candidate after two public probes confirmed that RPC height differs from Solidity NUMBER. Both public RPCs also agreed on adjacent blocks with the same timestamp. The [pair reader](docs/OPERATOR_MANUAL.md#capture-the-two-payout-blocks) now checks the actual parent and repeated ZZZ identity. Verify deployed batch reads, receipt shape and completion before the parent's expiry. Prove complete state retention, limits, real V12 estimates, posting fees and funding. | [RPC](#p05) · [Deployment](#p22) |
| **Q03 / MW01** | The [guarded V12 graph](docs/ROBINHOOD_GAS.md#populated-guarded-v12-graph) fits the selected two-position, 1,000-NFT inputs including recovery from one and 64 failing lab currencies. The [aged run](evidence/v12-aging-20261214/INDEX.json) added full-width recovery, activation and growth after dust. The [dual outage](evidence/v12-cohorts-20261214/INDEX.json) and [independent component check](evidence/v12-lp-oracle-20261214/INDEX.json) passed on the same guarded branch. The [three-fault branch](evidence/v12-rights-20261216/OUTAGES.json) and [32-NFT LP conversion](evidence/v12-rights-20261216/SETTLEMENT.json) fit their existing budgets. Qualify other supported combinations, actual wallet wrappers, market, provider and fees. Keep the earlier bitmap results separate. The new 32-entry post-exit claim used 7,161,849 gas with padding. The [transfer models](evidence/v12-claims-delivery-20261218/PAYMENTS.json) check atomic rollback and individual recovery. The [joined claim check](evidence/popl-integration-20261218/CLAIMS.json) verifies actual guarded claim calls after a transfer failure and three fee splits. The [combined restriction](evidence/popl-follow-20261219/PROLONGED.json) preserved protected receipts and unpaid entries. The [two-bucket checks](evidence/popl-integrity-20261230/BUCKETS.json) add fee growth, share pricing and a partial claim. [Four funded buckets](#30-december-four-bucket-exit-and-wallet) now cover the mixed-owner exit. [Dense check](#full-population-and-receipt-recovery) adds a 1,000-active four-bucket graph. The [partial payout and fee checks](#offline-replacement-and-accounting-checks) cover two-anchor review and asymmetric fee carry. [Contract receiver controls](#operator-turnover-and-sale-limits) passed with synthetic wallets. [Mixed reward claims](#construction-wallet-cost-and-refresh-checks) now cover inner contract-wallet failures. [Royalty recovery](#published-compiler-and-holder-checks) reconciled 2,000 payments after two token faults. Check actual wallet gas and final payments. The first RC1 activation and growth measurements cover internal frames only. Keep the 32M budget, full 20% padding and provider gate. The [native and harvest checks](#published-compiler-and-holder-checks) add two price changes, a transfer during pause and a duplicate collection. Provider estimates remain separate. [RC1 recovery](evidence/popl-offline-20261231/VAULT_RC_REWARDS.json) covers a smaller conversion selection, a second compound collection and an unreadable ledger balance at maximum registry size. [Cold estimates](docs/ROBINHOOD_GAS.md#rc1-contribution-and-maintenance-budgets) now cover 3 and 32 funded IDs, compounding, new harvests, direct claims and ledger recovery after one or 64 failures. The [RC1 post-exit scenario](#published-compiler-and-holder-checks) settled 3,996 reward claims individually. Harness gas does not qualify a real batch. The [RC1 outage checks](docs/PRICE_SECURITY.md#contribution-recovery-after-a-feed-failure) used bounded call frames only. Real padded estimates and fees remain open. The [RC1 share and payout checks](evidence/popl-offline-20261231/VAULT_RC_REPRODUCTION.json) cover only the tested prices, holders and call frames. [Cold RC1 estimates](docs/ROBINHOOD_GAS.md#cold-rc1-entry-and-payout-checks) now cover ETH activation, post-transfer ZZZ growth and three direct payout selections. Separate exact approvals from zero used 55,168 padded gas. [Nonzero replacement](docs/ACTIVATION_PREPARATION.md#when-an-old-allowance-remains) passed at 34,662 padded gas and ZZZ activation at 27,942,111. [Mode replacements and a paid-group claim](docs/ROBINHOOD_GAS.md#rc1-allowance-mode-and-claim-recovery) fit their respective ceilings. [Seven replacements and two interrupted entries](docs/ROBINHOOD_GAS.md#rc1-moving-market-and-outage-checks) peaked at 15,365,923 and 27,971,375 padded gas respectively. [Entry during adjustments](docs/LP_EXECUTION_POLICY.md#contributions-during-a-pending-adjustment) peaked at 28,073,830 padded gas for activation. A separate [prefunded close](docs/HOLDER_COLLECTIVE_EXIT.md#principal-when-contracts-already-hold-extra-funds) accounted for all principal, including final compound, without absorbing extra funds. [Mixed wallet claims](docs/CLAIM_PLANNING.md#compare-a-saved-claim-with-its-receipt) exposed both an outer success with zero paid and an oversized selection. Fresh smaller estimates fit the unchanged limit. [Two-holder continuation](docs/CLAIM_PLANNING.md#two-holders-and-an-interrupted-selection) reconciled the last six claims after reaching the local read ceiling. The [later grouped run](evidence/popl-offline-20261231/VAULT_RC_SERVICE_CONTINUITY.json) settled that selection in one process with synthetic calls. [Safe and SafeL2 wrapper checks](docs/ROBINHOOD_GAS.md#safe-principal-payments) reproduced successful transactions paying nobody at padded estimates. Verify deployed tokens, actual governance and holder wallets, sustained provider behavior and full fees separately. | [Gas](#p06) · [LP](#p07) · [Fees](#p08) · [Royalties](#p09) |
| **Q04** | Schema 4 now checks all 39 instances and replays reviewed PoPL grants through a confirmed anchor. [Injected histories](#30-december-accounting-and-permission-checks) now cover handover, forgotten permissions, conflicting logs and all 65 royalty slots. The [threshold wallet](#operator-turnover-and-sale-limits) adds a populated local exercise. The [offline check](#construction-wallet-cost-and-refresh-checks) refused a different original governor under identical runtime. Real permission history remains unverified. The last local mint event must now match its revision-specific commitment. Verify actual constructor inputs, control transfers, revoked grants, key replacement, proxy and dependency powers, every configuration family and irreversible settings. Simulated key changes passed. [Handover](docs/OPERATOR_MANUAL.md#transfer-authority-without-leaving-old-grants) leaves other grants and the outstanding proceeds nomination intact. Resolve these separately. Runtime hashes alone missed a constructor-only governance change. The [RC1 constructor](#published-compiler-and-holder-checks) also accepted another compatible budget. The independent graph comparison rejected the substitution. [RC1 setup](#published-compiler-and-holder-checks) needs separate global and mint pauses before schema 4. The new receipt check diagnoses interrupted setup. The [paired NFT approvals scan](docs/HOLDER_PREFLIGHT.md#review-transfer-permissions-on-both-collections) is distinct from PoPL role history. Neither certifies the other. The [sealed authority reviewer](scripts/review-authority-turnover.py) compares confirmed grant changes and nominations. It cannot certify prior mapping completeness or the wallet queue. Old cancellation calldata can clear a replacement nominee. The [new queue check](docs/OPERATOR_MANUAL.md#check-outstanding-wallet-operations-offline) flags competing and stored actions against a pinned comparison. [Receipt continuity](scripts/check-authority-receipts.py) now checks competing nonces and intervening receipt history for supplied direct EOA records. [The extended check](scripts/check-authority-continuity.py) fixes an offline blind spot across adjacent reviews. It flags dropped retirement records and renewed access even if each review alone has no alerts. It cannot discover omitted signatures, prove finality or enforce a nominee ID. [Safe 1.4.1 controls](docs/OPERATOR_MANUAL.md#verify-wallet-cancellation-by-nonce) verified nonce competition and surviving approvals on two runtime variants. Verify actual owner signatures, modules, guards and cancellation on the selected wallet. | [Build](#p02) · [Authority](#p11) · [Seal](#p22) |
| **Q05** | Standard Studio equivalence remains unproved. The offline review now rejects the collection as its own mint recipient and as a positive-rate fee recipient. A total supply cap alone can release reserved TEAM slots. A price floor can admit overpayment. Check publication, checkout, immutable content and marketplace refresh. The [guarded sale review](evidence/popl-follow-20261219/SALE.json) passed with synthetic checkout inputs. [Two campaigns](#operator-turnover-and-sale-limits) reached 1,000 and 993 mints. A [saved refresh survived process loss](#scheduler-payout-and-refresh-recovery). Match genuine platform responses to those cases and verify [refresh delivery](docs/OPERATOR_MANUAL.md#recover-a-direct-metadata-refresh). The [RC1 proof tool](rehearsal/popl-offline/rc_proof.py) distinguished a changed PUBLIC end from file ordering drift. The [local RC1 content check](docs/OPERATOR_MANUAL.md#match-rc1-artwork-to-the-setup-plan) leaves OpenSea rendering and platform support unverified. The [fee-recipient exercise](docs/OPENSEA_MINT.md#public-fee-recipient-recovery) used synthetic PUBLIC terms only. The [RC1 presale rehearsal](docs/OPENSEA_MINT.md#recover-a-changed-merkle-root) checks the local Merkle path only. The [settlement checker](docs/OPERATOR_MANUAL.md#reconcile-an-original-rc1-mint) checks fee drift even when PUBLIC calldata still matches. [Delivery checks](docs/OPERATOR_MANUAL.md#check-indexed-artwork-against-confirmed-metadata) found unchanged images across different lifecycle states. Verify the real root, image bytes, index and refresh delay. Obtain authenticated receipt, trace and finality evidence on a supported route. | [Sale](#p14) · [Order](#p15) · [Delivery](#p16) |
| **Q06** | V12 backend and unsigned keeper have isolated proofs. [One paid observation](#construction-wallet-cost-and-refresh-checks) exhausted its earlier estimate at maturity. The [gas guard](#automatic-observation-gas-review) and [full scheduler check](#scheduler-payout-and-refresh-recovery) passed distinct local timing cases. Verify pinned estimates, failure alerts and reset handling on the actual operating stack before any live writer. [Ubuntu recovery](evidence/v12-keeper-20261213/INDEX.json) settled synthetic pending work once with matching release bytes. The [earlier scheduler](evidence/v12-continuity-20261214/UBUNTU.json) shortens waits during active sampling. The [new Windows](evidence/v12-keeper-faults-20261214/INDEX.json) and [isolated Ubuntu](evidence/v12-keeper-faults-20261214/UBUNTU.json) runs agreed on the return to normal polling, pending recovery and cumulative spend. The [rotation model](evidence/v12-rotation-20261214/INDEX.json) preserved unresolved work across restarts. An isolated [role and timing check](evidence/v12-market-risk-20261214/DISAGREEMENT.json) showed that changing the key leaves sampled evidence on-chain. The [combined recovery checks](#19-december-combined-recovery-and-wallet-checks) now cover interrupted writes, modeled inclusion and fresh wallet checkpoints. The [combined rotation](evidence/popl-next-20261230/KEEPER.json) matched across Windows and Ubuntu with synthetic receipts. The [reset rehearsal](evidence/popl-integrity-20261230/RESET.json) adds an explicit clear while paused and interrupted acknowledgment. Confirm receipts, replacement startup, alerting and costs across real inclusion delays. The real consumer, provider, authority wallet, alert delivery, signer isolation and independent clean-host recovery need operating evidence. The [RC1 restore rehearsal](docs/OPERATOR_MANUAL.md#check-the-rc1-keeper-before-recovery) kept pending state through a reorg. Live second-host and signer fencing remain open. [RC1 restore](docs/HISTORY_RECOVERY.md#verify-the-separate-v12-runtime-catalogue) now detects missing receipts, mismatched Vault runtimes and corrupt external files offline. [Interrupted RC1 writes](docs/KEEPER_COORDINATION.md#rc1-interruption-and-clock-checks) preserved pending or settled state. A separate restart refused a mature stale timer and required an empty observation read after reset. The [restored RC1 reader](docs/HISTORY_RECOVERY.md#competing-blocks-after-a-restore) discarded two orphaned blocks and resumed across the exact rolling-day cutoff. [RC1 backup and alert comparisons](docs/OPERATOR_MANUAL.md#compare-keeper-backups-before-restoration) now flag missing pending hashes, changed clocks and uncommitted receiver acknowledgements. [Dual-price reader review](docs/OPERATOR_MANUAL.md#check-the-corrected-dual-price-reader) covers the omitted source pins and the first recovered page after code drift. [Interrupted cycles](docs/KEEPER_RECOVERY.md#multiple-interruptions-on-one-journal) verified six settlements and the healthy reset boundary. [Windows to Ubuntu](docs/OPERATOR_MANUAL.md#reconstruct-an-unsigned-keeper-on-a-separate-host) passed on synthetic inputs. A [keeper regression](docs/OPERATOR_MANUAL.md#verify-the-reset-block-before-resuming) accepted a pre-reset block in the same second. The first guard rejected eight inconsistent reads. The [integrated candidate](docs/OPERATOR_MANUAL.md#verify-the-integrated-keeper-candidate) passed the isolated Ubuntu recheck through gas estimation. The [unified source](docs/OPERATOR_MANUAL.md#build-and-verify-unified-rc1) keeps that keeper identity and includes the corrected reader. Approve a matched release and state transition before use. Independent canonical reads, real signer fencing and recovery from actual host loss remain open. | [Reads](#p17) · [History](#p18) · [Wallet](#p19) · [Keeper](#p20) · [Host](#p21) |
| **Q07** | Independent audit, remediation, release freeze and separate launch decisions remain outstanding. The [RC1 published rebuild](evidence/popl-offline-20261231/VAULT_RC_PUBLICATION.json) resolved the missing inputs at AAA `a60e1168`. [Fresh compilation](docs/OPERATOR_MANUAL.md#recompile-rc1-without-a-saved-build) reproduced 290,799,165 bytes using those local commits and the pinned compiler. The [unified source pair](evidence/popl-offline-20261231/VAULT_RC_UNIFIED_PUBLICATION.json) reproduced exactly from fresh GitHub checkouts and a fresh compilation. The evidence commit is separate from the verified source pair. Independent approval remains open. | [Reproduction](#p02) · [Approval](#p23) |
| **CWR07 / NCA04 / CWR09** | Same-block cards and history are implemented. After the [prior timeouts](#browser-and-payment-recovery), [paired Chrome](#shared-wallet-reads-and-prices) passed under shared-IP pressure with changing heads. [Private Ubuntu TLS](#https-wallet-qualification) passed finite GETs and split preview routing. [Chrome with the unsigned services](evidence/popl-ingress-20261230/BROWSER.json) passed a small fixed-block run. [Supervised mixed traffic](#shared-ip-previews-and-provider-sizing) added two Chrome contexts and an interrupted lookup. Verify real RPC latency, production proxy identity, successors, reorgs and sustained concurrent views through the intended browser. The earlier isolated consumer checked all 35 responses and rejected 32 invalid variants. A separate [unsigned preview review](evidence/v12-rights-20261216/PREVIEWS.json) checked modeled head changes, expiry and changed ownership. The [batch review](evidence/v12-claims-delivery-20261218/CLAIMS.json) adds changed accounts, currency failures and gas splits. The [release restore](evidence/popl-integration-20261218/RESTORE.json) matched four complete summaries and 68 earnings pages across two locations. A synthetic 57-block rollback and missing-event rescan passed with the revised writer. [Same-browser scheduling](evidence/popl-next-20261230/TABS.json) passed replay. An [independent comparison](docs/OPERATOR_MANUAL.md#compare-rc1-history-with-an-independent-provider) caught missing events and a one-second error that local replay accepted. Verify real coverage across all controllers, live reorgs, shared ingress and latency. | [Results](#wallet-qualification) · [P17](#p17) · [P18](#p18) · [P19](#p19) |
| **E18** | The [guarded V12 replay](evidence/v12-replacement-20261214/INDEX.json) matched all 1,000 NFT rights and 71 backing legs after commit and fully funded rollback. [Additional layouts](evidence/popl-next-20261230/HOLDERS.json) matched 1,000 distinct owners and 600 mixed owners. The [interruption calculator](#offline-replacement-and-accounting-checks) covers remaining pages, matched backing flags and separate recovery budgets. Qualify actual peer setup, direct costs, escrow and recovery time. V11 results cannot qualify V12. The [capacity planner](evidence/v12-replacement-20261213/INDEX.json) counts 18,114 commit or 18,186 funded-abort calls at 65 royalty assets using eight-row pages. The [bounded relay candidate](#grouped-replacement-and-funded-abort) retains all 18,034 coordinator pages and per-asset transfers. The mixed-owner VM replay matched both branches with 2,471 or 2,484 modeled outer submissions. The [cold replay and recovery tools](#replacement-safety-and-recovery) cover smaller groups, competing work and receipt checks. No production relay or fee approval. [Recovery evidence](evidence/popl-readiness-20261218/HISTORY.json) now covers matching aborts and two successors in the reader. The [RC1 escrow case](#published-compiler-and-holder-checks) reproduced a missing beneficiary record and separate approval changes. Recheck both peers before commitment or abort completion. [Approval review](docs/HOLDER_PREFLIGHT.md#review-transfer-permissions-on-both-collections) now handles an incomplete import and cancelled peer. Missing provider logs and last-minute approval changes require independent checks. | [Handoff](#p13) |
| **CF-DEP-01** | The frozen path counted a synthetic late ZZZ fee offset as idle and issued extra shares. The [candidate](docs/ECONOMICS.md#fees-during-an-lp-increase) rejects either gross-debt mismatch. [Pinned dependency review](evidence/v12-guard-dependencies-20261213/CONTROL_REVIEW.json) found no ordinary token callback for this ZZZ. Six [full-graph simulations](evidence/v12-guard-graph-20261213/ACCOUNTING.json) reconcile both debts, holder rights and reserves. The [new projections](#30-december-accounting-and-permission-checks) check share issuance against independent principal arithmetic through venue changes. Keep release blocked pending independent admission of the pair, actual market, subscribers, controls, authority history and costs. An offline rebuild reproduced both compiler streams. [The guarded planner and observer](evidence/v12-guard-admission-20261214/INDEX.json) match the private constructor and runtime controls separately. No deployed graph, service cutover or independent acceptance yet. | [Fee conservation](#p08) |
| **Q08 / E21 / WPA-comments** | Corrected the [royalty fields](docs/EXACT_ROYALTY_ALLOCATION.md#royalty-status-word-correction) and [obsolete terminology](docs/POSITION_V7.md#frozen-source-comment-corrections) in active documentation. Three frozen source comments remain deferred to the next justified source rebuild. The [Oracle loader review](docs/DEPLOYMENT_PREPARATION.md#transient-and-persistent-storage) also identifies unused offset helpers. Keep these separate from live execution checks. Recheck artifact pins and bytecode headroom then. | [Build](#p02) · [Call reference](#task-callable-reference) |

## Release order

For each gate record the evidence, remaining uncertainty and decision owner. A blocked item stops its dependent steps. Continue independent work.

| Gate | Decision and evidence |
| --- | --- |
| A · Feasibility | Agree on the V12 feature set, capacity, assumptions and unresolved dependencies. Confirm a viable sale path, markets, provider, authority model and wallet approach before finalizing their integrations. |
| B · Implementation and rehearsal | Close defects and missing proofs locally. Exercise real markets on a pinned Robinhood mainnet fork. Obtain separate authorization for a testnet rehearsal covering construction, unsealed checks, sealing, wallets, operations and recovery. Identify all substitutes and reconcile receipts, changes in balances and failed actions. |
| C · Independent review | Freeze source, build, dependencies, configuration, authority and operating artifacts. Combine matching regression evidence with new checks for gaps and changed paths. Obtain independent review, verify remediation and re-freeze. Prepare an unsigned deployment package with risks and a list of checks that require actual deployment. |
| D · Closed deployment | Only with separate authorization, deploy closed and unsealed. Before TEAM, compare actual runtimes, children, receipts, privileges, grant history, sale timings and bindings with the reviewed plan. Resolve any discrepancy before seeking seal approval. |
| E · Sealing | Requires a separate decision on the deployed evidence and irreversible settings. Keep mint and entry closed. Recheck sealed bindings, financial API, wallet, provider, keeper and marketplace integration within the approved scope. Never test terminal exit on launch principal. |
| F · Public opening | Obtain a separate decision on the exact release, funded services, alerts, stop and recovery procedures. Open only qualified features. Record approvals and residual risk in the [decision record](docs/RELEASE_CHECKLIST.md). |

After opening, monitor fees, balances, service health, backups and dependency changes. Reopen the affected checks whenever release inputs or operating conditions change. Review any future pool move, holder return or same-chain replacement against the state at that time.

## Acceptance packages

Each package links to its procedure or evidence. The [task rows](#tasks-by-area) identify which work contributes to each package. Complete only the scope proved for the selected release.

| Package | What to verify before accepting it |
| --- | --- |
| <a id="p01"></a>**P01** [Release scope](docs/DEPLOYMENT_PREPARATION.md#fixed-artwork-release-candidate) | Use the [single manifest](release/popl.json) and the [guarded build](docs/DEPLOYMENT_PREPARATION.md#prepare-the-guarded-v12-candidate). The earlier compiler inputs are reproduction evidence. Verify schema17, mint3, Policy2, factory payload7, accounting7 and canonical V12. Record enabled features, capacity, assets, authorities, limits and defaults. Freeze disabled features and their mandatory bindings too. [Candidate selection](docs/OPERATOR_MANUAL.md#reproduce-rc1-from-both-repositories) now distinguishes committed, staged and working files. Verify the [joined manifest](docs/OPERATOR_MANUAL.md#build-and-verify-unified-rc1) before using both corrections together. |
| <a id="p02"></a>**P02** [Build and dependencies](docs/DEVELOPMENT.md) | Reproduce exact compiler input, runtime, initcode, storage, ABI and pinned dependencies independently. Use the [published compiler, package and generated-code checks](#published-compiler-and-holder-checks). Reassess compiler advisories, the [guarded static findings](evidence/v12-guard-static-20261214/INDEX.json) and source manifests. Apply the [25-warning review](docs/DEPLOYMENT_PREPARATION.md#disposition-of-all-25-diagnostics) and [runtime and creation limits](docs/DEPLOYMENT_PREPARATION.md#runtime-and-creation-margins). Vault, MigrationBudget and RoyaltyRewards retain 32, 69 and 94 runtime bytes. The [RC1 assembly](docs/DEPLOYMENT_PREPARATION.md#assemble-the-optimized-vault-candidate) has 766 Vault bytes free. Its offline checks passed and adoption remains open. [Windows checkout](docs/DEPLOYMENT_PREPARATION.md#verify-the-rc1-git-inputs) preserved all 313 selected file hashes after per-path rules. The [clean RC1 comparison](docs/DEPLOYMENT_PREPARATION.md#published-rc1-source-pair) also matched the pinned compiler stream. |
| <a id="p03"></a>**P03** [Independent valuation](docs/PRICE_SECURITY.md) | Validate two actual exposures per priced asset at coherent blocks. Check denominations, freshness, sequencer recovery, updater control, depeg and divergence. Placement uses live spot. An ETH feed cannot independently confirm a shared ZZZ pool. [Four synthetic feeds](docs/PRICE_SECURITY.md#contribution-recovery-after-a-feed-failure) exercised age, spread, zero price and reverting reads. |
| <a id="p04"></a>**P04** [Pool and routes](docs/POOL_SELECTION.md) | Verify the real pool key, initialization, ticks, hooks, actual LP and protocol fees, router and upstream powers. Recheck the [depth study](docs/POOL_SELECTION.md#rebalance-depth-at-1-5-and-40-eth) and [one-leg and two-leg cases](evidence/v12-low-swap-20261214/LEGS.json) when fees, depth or candidates change. Quote and execute both directions after removing both owned ranges. Include thin depth, unavailable routes and a route sharing a reference pool. |
| <a id="p05"></a>**P05** [RPC and fees](docs/ROBINHOOD_GAS.md) | Prove chain 4663 identity, finality, canonical hash reads, logs, traces, receipts, failover and archive depth. Estimate each exact predecessor state and outer call. Reconcile compute, posting, fee ceilings, actual billing and funding without double counting. Use [paired provider quotas](#https-wallet-qualification), [combined preview demand](#shared-ip-previews-and-provider-sizing), the [grouped Ubuntu measurements](#grouped-contribution-previews) and [Entry TLS](#request-local-entry-connections) with [Robinhood timings](#robinhood-entry-tls). Compare [earlier Ubuntu demand](#ubuntu-entry-capacity) with [current Ubuntu proofs and replay](#ubuntu-entry-binding-checks). Check [same-minute traffic and team costs](#entry-rpc-quotas-and-billing), then verify real contract outputs, provider billing and sustained mixed traffic. |
| <a id="p06"></a>**P06** [Maximum workloads](docs/WORKLOAD_COVERAGE.md) | Measure cold, dense, aged and faulty cases at supported capacity. Include 1,000 NFTs, 64 ERC-20 royalty currencies plus ETH, mixed claims, conversion, two LP positions and complete contract wallets. Keep estimates, padding, traces and receipt gas distinct. [Two RC1 cold estimates](evidence/popl-offline-20261231/VAULT_RC_COLD.json) fit 32M after full 20% padding. Keep other workloads, operating fees and real wallets open. [Additional RC1 estimates](docs/ROBINHOOD_GAS.md#rc1-contribution-and-maintenance-budgets) cover separate approval, reverse entry, maintenance and recovery. [Thirteen new budget checks](docs/ROBINHOOD_GAS.md#rc1-allowance-mode-and-claim-recovery) cover nonzero allowances, geometry and post-payment claims. |
| <a id="p07"></a>**P07** [Contribution lifecycle](docs/ACTIVATION_ENTRY.md) | Reconcile before and after deposits, repricing, entrant-only swaps, net NAV, actual deployed LP, idle and shares. Exercise growth during one-to-two-to-one transitions, pending settings and price movement. A passing total-loss check alone cannot waive venue or caller limits. [RC1 interruption](#published-compiler-and-holder-checks) covers exact ZZZ allowance, pauses, policy revisions and late liquidity refusal in a two-leg fixture. [Native ETH](docs/OPERATOR_MANUAL.md#retry-a-native-eth-contribution-after-a-trade-or-transfer) passed after fresh quotes for activation and growth. [Price recovery](docs/OPERATOR_MANUAL.md#recover-after-a-price-source-outage) preserved the entrants’ exact allowances on failure. [Independent NAV](docs/OPERATOR_MANUAL.md#reconcile-shares-at-the-final-pool-price) matched minted shares in two repriced cases. [Cold floor controls](docs/OPERATOR_MANUAL.md#check-a-cold-rc1-contribution-estimate) reverted both contributions one liquidity unit above the measured result. [ZZZ activation and ETH growth](rehearsal/popl-offline/rc_reverse_entry.py) preserved incumbent shares after trades and transfers. [Ownership return](docs/ACTIVATION_PREPARATION.md#when-an-old-allowance-remains) restored the prior calls on both branches before expiry. |
| <a id="p08"></a>**P08** [LP revenue](docs/ECONOMICS.md) | Prove both-position deltas by asset before changing weights. Include dust, partial claims, refunds, transfers, fee callbacks, ETH settlement, compounding and actual fixed-ZZZ destruction. Reconcile every reserve independently. Compare the [opening replay](evidence/v12-rights-20261216/OPENING.json) with multiple buckets and independent gross fee inputs. For CF-DEP-01 compare gross principal owed with measured spending on every increase and reject late offsets before attributing idle. Use the [populated graph](evidence/v12-guard-graph-20261213/INDEX.json) as a local control. Distinguish the reserve released before a swap from fees earned during that swap. The [1,095-day projection](evidence/popl-integration-20261218/YEARS.json) replayed 207 actions across ten checkpoints. The [RC1 harvest review](#published-compiler-and-holder-checks) compared independent fee growth by leg with both reserve books and all 1,000 NFT balances. The [RC1 conversion and compound cases](#published-compiler-and-holder-checks) checked both liabilities across 1,000 IDs, direct ZZZ recovery and the next reserve. The [LP checker and burn exercise](#published-compiler-and-holder-checks) compared both designated reserves and actual supply reduction. [Cold maintenance](evidence/popl-offline-20261231/VAULT_RC_WORKLOAD.json) covers the second collection, changed conversion minimum, direct claims and remaining backing. |
| <a id="p09"></a>**P09** [Royalties](docs/EXACT_ROYALTY_ALLOCATION.md) | Verify original-currency receipts and exact claims before, at and after the one-hour opening. Exercise partial sales, end changes, no eligible NFTs, prefunds, late admission, unreadable tokens and recovery. Confirm actual payments separately from the ERC-2981 quote. The [overlapping read faults](evidence/v12-rights-20261216/OUTAGES.json) and [two payout models](evidence/v12-claims-delivery-20261218/PAYMENTS.json) are separate checks. The [combined fault model](evidence/popl-follow-20261219/PROLONGED.json) now passes. Repeat for actual proposed tokens before admission. The [1,095-day projection](evidence/popl-integration-20261218/YEARS.json) reconciled 65,000 NFT-currency pairs, including the final activation during two outages. The [currency review](docs/ROYALTY_SETTLEMENT.md#check-backing-before-recovery) includes a zero-member cutoff and a separate 65-currency opening with one ledger-specific read fault. [RC1 post-exit receipts](docs/HOLDER_COLLECTIVE_EXIT.md#verify-post-exit-entitlements) settled two royalty currencies after 30 simulated days with 999 eligible NFTs. [RC1 opening recovery](docs/ROYALTY_SETTLEMENT.md#rc1-opening-recovery) compared all 65,000 NFT-currency amounts in each of two fault branches. |
| <a id="p10"></a>**P10** [Strategy](docs/LP_EXECUTION_POLICY.md) | Exercise both directions, failed observations, reversals, deliberate range changes, competing transactions and keeper restart. The [paid synthetic replay](#construction-wallet-cost-and-refresh-checks) separates keeper and trader gas. [Holder attribution](#published-compiler-and-holder-checks) now includes the trader’s NFT positions. Extend the [matched paths](docs/LP_EXECUTION_POLICY.md#matched-v12-strategy-comparison) and [historical screen](evidence/v12-history-20261214/COMPARISON.json) to independent selected-market samples, matched order flow that responds to our trades and qualified references. Compare holder value, costs, price impact and repeated turnover through settlement of delayed work. Check pending geometry and policy revisions before retrying. Any [asymmetric range proposal](docs/LP_EXECUTION_POLICY.md#smaller-and-zero-swaps-at-1-5-and-40-eth) must keep ordinary confirmation distinct from deliberate operator changes. [RC1 compounding](docs/KEEPER_COORDINATION.md#distinguish-a-new-reserve-from-a-failed-compound) increased main liquidity with the second position open and the rebalance clock unchanged. [RC1 mode changes](docs/OPERATOR_MANUAL.md#confirm-a-change-from-two-positions-to-one-and-back) checked both positions, the cooldown and all 1,000 NFT records. [RC1 ordinary execution](docs/OPERATOR_MANUAL.md#diagnose-an-interrupted-ordinary-rebalance) replaced both positions after a confirmed restart in both price directions. [RC1 replacement estimates](rehearsal/popl-offline/rc_cold_adjust.py) preserved all NFT and LP weights through a two → one → two change. |
| <a id="p11"></a>**P11** [Operator and permissions](docs/OPERATOR_MANUAL.md) | For every call verify sender, inputs, decimals, fresh hashes, approvals, expiry, wallet envelope, receipt and rollback. Rehearse key loss, revocation, alternate signers, stops and paused recovery. Require explicit financial bypass choices. The [control matrix](evidence/popl-readiness-20261218/CONTROLS.json) separates exercised controls from setup, lifecycle and provider requirements. [Lost signer and proposal ordering](#operator-turnover-and-sale-limits) passed in a synthetic threshold wallet. [RC1 recovery](docs/OPERATOR_MANUAL.md#rc1-recovery-checks) covered forced operations and a price outage. Verify actual wallet recovery and cancellation. [Compare post-seal histories](docs/OPERATOR_MANUAL.md#compare-governance-and-role-history) and reconcile outstanding signatures. Cancellation does not identify the expected nominee. [Buyback controls](docs/OPERATOR_MANUAL.md#tune-or-stop-buyback-trading) now distinguish mutable limits from initial values. [Queue review](scripts/review-authority-queue.py) decodes nine direct calls and stops on all outstanding records. [Offline receipt comparison](docs/OPERATOR_MANUAL.md#explain-a-disappearing-wallet-operation) checks linked headers and EOA nonces against two confirmed queue inventories. |
| <a id="p12"></a>**P12** [Terminal exit](docs/HOLDER_COLLECTIVE_EXIT.md) | Reconcile every ordinal and remaining ETH and ZZZ after each batch, including gas interruption before an event, rejecting receivers and multiple NFTs per address. Positive unpaid claims in Ready can use the owner fallback without prior rejection. No reopening. Use the configured, bounded distribution budget. A successful gas estimate can cover zero payments. [Four-bucket rehearsal](#30-december-four-bucket-exit-and-wallet) covers interruption, retry and transfer. [Dense check](#full-population-and-receipt-recovery) adds 1,000 positive payments and separate direct receipt and silent-stop controls. [Page and split checks](#payout-pages-and-competing-wallet-histories) cover the interrupted inventory and recipient changes. [Replaced payout](#browser-and-payment-recovery) covers a transfer at the same height and a fresh plan for eight remaining pairs. [Historical senders, owner fallback and wrapped payouts](#operator-turnover-and-sale-limits) passed on separate branches. Check [interval completeness](#scheduler-payout-and-refresh-recovery) against independent block and payment history. [RC1 payout checks](#published-compiler-and-holder-checks) include mixed holders and 1,000 distinct owners. [Separate contract-recipient checks](docs/HOLDER_COLLECTIVE_EXIT.md#check-gas-before-distribution) show why an outer allowance cannot guarantee a successful inner payment. [Verify payment and surviving rewards](docs/OPERATOR_MANUAL.md#verify-rewards-after-principal-distribution) separately. [Receiver settlement](docs/HOLDER_COLLECTIVE_EXIT.md#settle-a-mixed-receiver-batch) required 15 owner claims alongside governance payouts. Escrow liveness remains open. [Check draft gas](scripts/check-principal-draft.py) against the explicit budget. A low-gas success can attempt zero payments. [Mixed claims](docs/HOLDER_COLLECTIVE_EXIT.md#rewards-while-principal-distribution-continues) settled while principal payouts continued. |
| <a id="p13"></a>**P13** [Same-chain replacement](docs/CANONICAL_HANDOFF.md) | Before collective exit, pause and park both LP legs before freezing. Prove matching V12 peers, identities, sale closure, escrow release, full-width phase, classified backing, next payout and fully funded rollback. Estimate downtime and both branches at actual breadth. Count [remaining exports and imports](docs/OPERATOR_MANUAL.md#size-a-paused-v12-replacement) separately and include interruption recovery, receipts and escrow funding. Independently review the [optional relay](docs/OPERATOR_MANUAL.md#review-grouped-v12-calls), cold group sizes and direct fallback before use. Reconcile late payments at both addresses and verify all contract holders against the actual replacement. Match the [attempt and destination](docs/EARNINGS_CHECKPOINTS.md#validate-each-replacement-attempt) through abort, retry and retirement. [RC1 paired replay](#published-compiler-and-holder-checks) passed for one mixed-owner layout. Actual escrow, full fees and downtime remain open. [Review escrow deposits and grants](docs/HOLDER_PREFLIGHT.md#escrow-deposit-records-and-approvals) before either cutover or recovery. The [permission scanner](docs/HOLDER_PREFLIGHT.md#review-transfer-permissions-on-both-collections) covers individual and global grants through partial import and cancellation. Keep real escrow, log and release checks. |
| <a id="p14"></a>**P14** [OpenSea checkout](docs/OPENSEA_MINT.md#v12-checkout-decision) | Prove supported publisher authority and actual TEAM, ALLOWLIST and PUBLIC requests and responses. Verify roots, stage boundaries, mint caps, exact gross price, fees, receiver settlement and rollback. A public-only capture cannot qualify presales. [Full and partial inventory](#operator-turnover-and-sale-limits) passed in isolation. [RC1 PUBLIC rollback](docs/OPERATOR_MANUAL.md#recover-a-rejected-public-checkout) covered payment, callbacks and stale fee recipients. Actual checkout remains open. [Presale rotation and rollover](docs/OPERATOR_MANUAL.md#recover-a-presale-root-change) passed against synthetic platform terms. |
| <a id="p15"></a>**P15** [Fixed assignment](profiles/fixed-artwork/FUNCTIONS.md) | Verify root, immutable order, ordinal identity, receiver rollback and all weights. Disclose predictable public assignment. No VRF request, callback, redraw or delayed reveal belongs to V12. [RC1 artwork](docs/NFT_METADATA.md#read-the-fixed-artwork-lifecycle) links the checked order to decoded metadata for ordinals 1, 18 and 1,000. |
| <a id="p16"></a>**P16** [Content delivery](docs/ARTWORK_PUBLICATION.md) | Verify actual bytes and tokenURI cost, gateways, cache behavior, ERC-4906 and marketplace observations across mint, activation, growth, price shifts, parking and exit. [One direct refresh](evidence/popl-integrity-20261230/WATCHER.json) recovered after a read failure. The [saved request check](#scheduler-payout-and-refresh-recovery) recovered a 50-ID direct receipt across process loss. Verify the actual watcher, off-host recovery and delivery. [Loopback recovery](evidence/v12-claims-delivery-20261218/GATEWAY.json) covers all 5,000 lookups. Independent live gateways and marketplace refresh remain open. The [RC1 content comparison](docs/ARTWORK_PUBLICATION.md#verify-the-v12-assignment-and-content) binds the intended setup to local bytes. [RC1 lifecycle evidence](docs/OPERATOR_MANUAL.md#diagnose-artwork-after-an-lp-change) covers on-chain metadata and allocation events only. |
| <a id="p17"></a>**P17** [Portfolio reads](docs/FRONTEND_API.md) | Reconcile raw amounts for all pages and cards under one confirmed anchor. Include differing owners, dormant and exited holdings, residuals, outages, proxies, concurrency and backpressure. Keep the 120-second limit and all admission safeguards. [Wallet and card reconciliation](#30-december-four-bucket-exit-and-wallet) covers one mixed wallet with a synthetic history envelope. [Two wallets](#full-population-and-receipt-recovery) now use local mined receipts, a restarted indexer and a checkpoint older than one full day. [Competing suffixes](#payout-pages-and-competing-wallet-histories) add provider failures and concurrent refreshes. [Linked Chrome](#browser-and-payment-recovery) covers a single wallet and four concurrent clients through the local API. [Paired reads](#shared-wallet-reads-and-prices) add common-IP admission and advancing heads. [Loopback TLS](#https-wallet-qualification) covers both URL layouts with synthetic upstream state. The [four restored wallet views](#published-compiler-and-holder-checks) used synthetic chain responses. |
| <a id="p18"></a>**P18** [History and restore](docs/EARNINGS_CHECKPOINTS.md) | Compare independent replay, new matching checkpoints and restored SQLite data through transfers, handoffs, reorgs and index lag. Check exact current, lifetime and rolling 24-hour amounts. The [price replay](#shared-wallet-reads-and-prices) checks missing quotes and two alternative payment histories. Retain the original release and data for rollback. The [release restore](evidence/popl-integration-20261218/RESTORE.json) verified a fresh checkpoint and separate restored history through block 99. [Three synthetic generations](evidence/popl-readiness-20261218/HISTORY.json) passed restored schema 3 replay across 64 wallets. [Recovered history](#full-population-and-receipt-recovery) covers an interrupted cursor write and exact fee and claim totals. [Canonical rollback](#payout-pages-and-competing-wallet-histories) covers an outage before and after ancestry verification. [Fresh reader checkpoints](#browser-and-payment-recovery) preserve the full 86,400-second window. [Joint file verification](scripts/review-history-restore.py) checks the restored reader and its external code dependencies offline. Use [package-specific verification](docs/OPERATOR_MANUAL.md#restore-the-corrected-rc1-reader) for the corrected RC1 reader. The [unified reader](docs/OPERATOR_MANUAL.md#verify-unified-history-and-restoration) passed a separate restore and synthetic log comparison. |
| <a id="p19"></a>**P19** [Website and wallets](docs/BROWSER_WALLET.md) | Choose and authorize a production submission path separately. Keep [paired GET recovery](#shared-wallet-reads-and-prices) isolated from payment preparation. Match V12 versions, review exact calldata and current owner, test account changes, rejection and pending recovery. Confirm receipts before changing LP or artwork. For a newer draft, verify each distinct selected NFT at both confirmed hashes. Check partial batches and every excluded reward in the [claim preview](docs/CLAIM_PLANNING.md#review-a-v12-wallet). Demo and unsigned consumers stay separate. Verify that optional dust and unpriced controls include all qualifying entries in real moving-head and expiry conditions. The [joined claim check](evidence/popl-integration-20261218/CLAIMS.json) verified the browser selection and revalidation modules against actual projected guarded calls. The [unsigned contribution check](evidence/popl-readiness-20261218/ENTRY.json) verifies the website modules against projected settlement and fresh artwork stages. [Claim replay](#browser-and-payment-recovery) covers six plans, the exact $1 boundary and interrupted reviews. [HTTPS previews](#https-wallet-qualification) passed five Chrome actions using both preparation services and concurrent reads. The [three supervised pools](#shared-ip-previews-and-provider-sizing) passed small shared-client traffic. The [grouped worker waves](#grouped-contribution-previews) and [upstream TLS checks](#request-local-entry-connections) were separate from Chrome. Verify moving heads, maximum mixed wallets and live RPC under combined load. [Minimum review](docs/ACTIVATION_PREPARATION.md#review-a-minimum-contribution-under-rc1) covers actual unsigned JS and API logic with controlled snapshots only. [Claim recovery](rehearsal/popl-offline/rc_exit_claims.py) after transfer or token refusal passed at the router. Verify those branches with actual wallets. |
| <a id="p20"></a>**P20** [Keeper loop](docs/OPERATIONS.md) | Extend the [unsigned rehearsal](docs/KEEPER_REHEARSALS.md#unsigned-v12-recovery-rehearsal) to the approved operating scheduler, writer, health and recovery tools. Measure inclusion lag, interrupted pending work, prioritized observations, economic thresholds, gas, alerts and independent harvest. The [automatic observation guard](#automatic-observation-gas-review) binds estimates to a fresh canonical review. The [outer loop](#scheduler-payout-and-refresh-recovery) also accounts for time spent reviewing other work. Confirm the [timing behavior](docs/OPERATOR_MANUAL.md#check-observation-gas-across-a-timing-boundary) with the actual provider and scheduler. Simulate crashes around durable intent and signing. Prove signer fencing and the replacement worker's acknowledged reset before resuming. [RC1 scratch recovery](#published-compiler-and-holder-checks) covers the changed Vault runtime, pending nonce, reorg and UTC rollover. [Conversion cost replay](rehearsal/popl-offline/rc_conversion_cost.py) checked both sides of two dry fee boundaries without signing. The [integrated reset review](docs/OPERATOR_MANUAL.md#verify-the-integrated-keeper-candidate) covers lagging and conflicting synthetic reads through the final recheck. |
| <a id="p21"></a>**P21** [Hosting and recovery](docs/KEEPER_REHEARSALS.md) | Agree operating duration, alarm thresholds and accountable responder. The [three-wave check](#shared-wallet-reads-and-prices) covers a finite API run only. Prove clean-host recovery, independent fencing and off-host delivery. Include disk loss, timeout, malformed data, loss of a provider, restore, alert failure and safe stop. Include all three [listener budgets](docs/API_INGRESS.md#split-the-paired-reader-and-previews). |
| <a id="p22"></a>**P22** [Construction and sealing](docs/PRESEAL_CONFIGURATION.md) | Require a fresh [V12 graph and permission history](docs/OPERATOR_MANUAL.md#verify-v12-pre-seal-permissions) on actual state with independent witnesses. Check exact live addresses, immutables, dependencies, child contracts, 12 configuration families, sealing order and irreversible inputs. Keep missing or ambiguous observations blocked. Compare the [44 construction captures](docs/DEPLOYMENT_PREPARATION.md#compare-all-construction-records-with-the-reviewed-inputs) with original inputs, including governance even when every projected runtime matches. [Check direct setup interruptions](docs/OPERATOR_MANUAL.md#check-rc1-setup-after-an-interruption) before treating the graph as configured. |
| <a id="p23"></a>**P23** [Approval and longevity](docs/RELEASE_CHECKLIST.md) | Tie audit, fixes, operating evidence and each decision to the exact release. Review spend ceilings, monitoring, restoration, future dependency changes, pause, recovery and retirement. Reopen affected gates when code, configuration or dependencies change. The [RC1 checker](rehearsal/popl-complete/rc1.py) cannot authorize release. |

## Tasks by area

**Implemented** covers the stated source or local result. Live adoption, independent review and release approval have their own gates. **In progress** means part of the proof or implementation is missing. **To do** includes explicitly deferred work. **Excluded** records a scope decision. Open the task title for the procedure and the package number for its acceptance requirements.

[Smart contracts](#smart-contracts) · [Backend](#backend) · [Frontend](#frontend) · [ZZZ team](#creator-tasks--zzz-team) · [Testing](#testing--qualification) · [Security](#security--audit) · [Operations](#launch--operations) · [Migration](#future-migration)

## Smart contracts

| Task | Status | Package | Result and acceptance check |
| --- | --- | --- | --- |
| <a id="task-lp-eth-settlement"></a>[Convert earned LP rewards to ETH](docs/LP_ETH_SETTLEMENT.md) | In progress | [P08](#p08) | Qualify native v4 automation, 1% default loss, final output floors, gas, backlog and recovery. Conversion preserves the same NFT's individual and collective credits. Claims never trigger swaps. Retain backed ZZZ on failure and require a prebound wrapper for manual v3. One simulated conversion credited both LP components across four NFTs. The same venue failed at aligned spot. A separate [32-NFT conversion](evidence/v12-rights-20261216/SETTLEMENT.json) preserved both components through transfer and payout. Real route depth and sustained operation remain open. [Requote a reduced selection](docs/OPERATOR_MANUAL.md#resume-lp-conversion-after-a-direct-zzz-claim) if a holder takes ZZZ before conversion. [Cost breakpoints](docs/LP_ETH_SETTLEMENT.md#when-a-conversion-fits-the-gas-limit-but-costs-too-much) now cover 3 and 32 funded rows in a dry scan. |
| <a id="task-royalty-eth-settlement"></a>[Pay royalties in their original currencies](docs/ROYALTY_SETTLEMENT.md) | In progress | [P09](#p09) | Verify receipt and exact rotating allocation at Commun ×1, Rare ×2 and Legendary ×3. Only activations before sale end plus one hour join the opening cohort. Reconcile outages, zero participants and governance allocation separately before expanding capacity from 16 to 64 ERC-20s plus ETH. [Payout recovery](evidence/v12-claims-delivery-20261218/PAYMENTS.json) kept an unpaid token attached across transfer until the new owner could collect it. The [new opening checks](evidence/popl-readiness-20261218/CONTROLS.json) distinguish an eligible opening cohort from an empty one and verify explicit allocation after late activation. [Revised cutoff and outage](#clean-assembly-and-economic-boundaries) passed in isolation. [Reconcile each currency](docs/OPERATOR_MANUAL.md#check-royalty-backing-by-currency) before allocating unassigned receipts. [Staggered token recovery](docs/ROYALTY_SETTLEMENT.md#when-two-currencies-recover-at-different-times) matched all 2,000 final rights for two impaired tokens, including payments after transfers. |
| <a id="task-pons-qualification"></a>[Select and qualify the production pool](docs/POOL_SELECTION.md) | In progress | [P04](#p04) | Selection remains with the operator. Keep the supplied pool for isolated testing. No alternative passed the [1, 5 and 40 ETH comparison](evidence/v12-venues-20261214/RESULTS.json). Verify the initialized hookless native ETH and fixed-ZZZ key, fees, runtime, independent prices, and executable depth both ways after removing PoPL liquidity. Reject inadequate routes. |
| <a id="task-activation-assets"></a>[Verify ETH and ZZZ activation and growth](docs/ACTIVATION_PREPARATION.md#v12-entry-review) | In progress | [P07](#p07) | Test both inputs at the governed $100 activation and $5 growth defaults. Require exact allowance or native value and at least 97% actual added main LP under the 3% default cap. Prove incumbent isolation, rollback and cold two-position gas. [RC1 native ETH](#published-compiler-and-holder-checks) now covers two market moves and a transfer between activation and growth. [RC1 feed recovery](docs/PRICE_SECURITY.md#contribution-recovery-after-a-feed-failure) covered activation and growth in ETH and ZZZ on a two-position fixture. [RC1 approval recovery](docs/ACTIVATION_PREPARATION.md#when-an-old-allowance-remains) verified an existing approval short by one unit and a surplus of one unit. |
| <a id="task-fair-draw"></a>[Publish the fixed artwork order](docs/OPERATOR_MANUAL.md#fixed-artwork-at-mint) | In progress | [P15](#p15) | Publish all 1,000 ordinal assignments and verify the immutable root, 600 Commun, 300 Rare and 100 Legendary entries. Check immediate assignment, payment rollback, OpenSea delivery and preservation on replacement. V12 has no random draw. The [one-based order](evidence/v12-sale-content-20261213/ORDER.csv) now matches the contract and renderer in isolation. |
| <a id="task-custody-composition"></a>[Reconcile terminal holder returns](docs/HOLDER_COLLECTIVE_EXIT.md) | In progress | [P12](#p12) | Governance starts irreversible exit while paused, closes both positions, allocates actual ETH and ZZZ by NFT shares and pays current owners in batches. Verify final harvest, compound backing, 1,000 owners, mixed holdings, transfers, interruptions, continued royalties and no reopening. The 1,000-owner branch reconciled to zero remaining ETH and ZZZ. A separate [positive final harvest](evidence/v12-lifecycle-20261213/CLOSING_FEES.json) passed. Verify actual governance overhead. [Dense check](#full-population-and-receipt-recovery) covers full allocation and distribution across all four buckets in isolation. [Resumed all 616 payouts](#clean-release-and-recovery-rehearsal). [Replacement block](#browser-and-payment-recovery) exercised loss of the final receipt after 992 payouts. [Operator turnover and owner claims](#operator-turnover-and-sale-limits) reconciled the funded pair against each NFT on two separate cuts. [RC1 continuation](docs/HOLDER_COLLECTIVE_EXIT.md#settle-a-mixed-receiver-batch) reconciled both principal amounts for 1,000 IDs with cooperative holders. [RC1 cold transfers](docs/HOLDER_COLLECTIVE_EXIT.md#check-the-wallets-final-gas-limit) separated unattempted, paid and deferred IDs under identical estimates. [RC1 paid group](docs/HOLDER_COLLECTIVE_EXIT.md#rewards-while-principal-distribution-continues) retained rewards and outstanding backing through two claim recoveries. [Extra balances on 11 contracts](docs/HOLDER_COLLECTIVE_EXIT.md#principal-when-contracts-already-hold-extra-funds) stayed separate through 32 allocation and 32 distribution batches. [Deferred payout rehearsal](docs/HOLDER_COLLECTIVE_EXIT.md#reconcile-deferred-payouts-over-time) reconciled both principal assets and 4,000 balances across 35 simulated days. Check actual receivers and full fees before use. [Check the rollup height](docs/OPERATOR_MANUAL.md#verify-the-robinhood-principal-reader) before batched reads and [verify Safe settlement](docs/OPERATOR_MANUAL.md#reconcile-a-safe-principal-payment) separately from the outer receipt. [Capture exact payout blocks](docs/OPERATOR_MANUAL.md#capture-the-two-payout-blocks) and check independent events. The ordinary head reader cannot select both historical blocks. |
| <a id="task-opensea-mint"></a>[Verify all three OpenSea stages](docs/OPENSEA_MINT.md#v12-checkout-decision) | In progress | [P14](#p14) | Initial plan of 20 free TEAM, 500 ALLOWLIST at one per address and 480 PUBLIC FCFS. Verify the final quotas, one exact gross paid price (initially 0.05 ETH), stage boundaries, recipients and net settlement after platform fees. Only unused allowlist supply rolls over. [Eight fresh intent matches and 20 refusals](evidence/popl-follow-20261219/SALE.json) used a lab fee. Obtain supported publication and real checkout responses. Rebuild source-bound proofs and check [recipient and event rules](docs/OPERATOR_MANUAL.md#verify-v12-pre-seal-permissions). [Whole campaigns](#operator-turnover-and-sale-limits) confirmed rollover and reserved TEAM capacity. [Proof comparison](docs/OPERATOR_MANUAL.md#compare-rc1-sale-proof-files) now separates byte changes and new terms even with an unchanged root. [Synthetic RC1 checkout](docs/OPENSEA_MINT.md#public-fee-recipient-recovery) includes full rollback on a third NFT callback failure and a platform fee recipient change. [Merkle replacement](docs/OPENSEA_MINT.md#recover-a-changed-merkle-root) covered TEAM and ALLOWLIST proofs with the public rollover in isolation. [Changing sale terms](docs/OPENSEA_MINT.md#when-sale-terms-change) preserved prior sales and exposed a pending PUBLIC fee change. Review both creator and platform legs. |
| <a id="task-native-custody-recovery"></a>[Recover rejected principal payouts](docs/NATIVE_ETH_ARCHITECTURE.md) | In progress | [P12](#p12) | Close both legs with raw minima without wrapping, swapping or requiring USD feeds. Reconcile every allocation after partial batches. Failed recipients keep backed current-owner fallback. After Ready, restore only validated reserve trading for buyback with deposits disabled and unpaid backing intact. [Mixed-owner payout and deferred transfer](#30-december-four-bucket-exit-and-wallet) passed in isolation alongside separate outstanding-reserve examples. Check actual receiver and fee constraints. Use the [Ready inventory](docs/OPERATOR_MANUAL.md#reconcile-a-ready-exit-before-another-payment) for exact unpaid IDs and separate deferred reviews. [Deferred pair recovery](#clean-release-and-recovery-rehearsal) and [two-anchor simulation](#offline-replacement-and-accounting-checks) passed separately. [Schema 2 recovery](#operator-turnover-and-sale-limits) verifies both direct payment paths and separates contract inventory from sending. The [offline interval review](docs/OPERATOR_MANUAL.md#check-for-omitted-direct-payouts) now detects omitted direct calls including silent successes. [RC1 gas-sensitive contracts](docs/OPERATOR_MANUAL.md#resolve-a-deferred-contract-payment) reconciled retries, transfer and owner fallback. Test each real contract wallet and its recovery authority. [RC1 post-exit claims](docs/HOLDER_COLLECTIVE_EXIT.md#verify-post-exit-entitlements) checked payment and transfer before and after settlement. [Retry and fallback](docs/OPERATOR_MANUAL.md#finish-a-partially-paid-contract-batch) settled the original 28 deferred pairs only after owner intervention. Confirm actual receiver capabilities. [Offline draft comparison](docs/OPERATOR_MANUAL.md#compare-the-final-payout-draft) blocks substituted wallet gas and changed IDs. Verify the actual final wallet independently. [Wrapper simulations](docs/ROBINHOOD_GAS.md#safe-principal-payments) attempted all 32 payments at adequate gas but left 30 incompatible recipients owed. Verify actual receiver recovery separately. The [joined Safe review](docs/OPERATOR_MANUAL.md#verify-a-safe-payout-with-unified-rc1) retained 30 deferred entitlements in a mixed 32-ID simulation. |
| <a id="task-post-seal-configuration"></a>[Verify which settings remain editable](docs/POST_SEAL_POLICY.md#configuration-boundary) | In progress | [P01](#p01) [P22](#p22) | Check future sale terms, entry minima, separate 5% idle defaults bounded at 40%, gas, metadata, range and buyback under ProtocolPolicy2 and Portfolio2. Verify permanent identities, both data children, conservative buyback rounding, stale review rejection and irreversible sale, exit and retirement boundaries. Check [independent grants and nominations](docs/OPERATOR_MANUAL.md#transfer-authority-without-leaving-old-grants) and verify both one-time helper bindings before sealing. [Paired settings and boundary checks](docs/OPERATOR_MANUAL.md#restore-settings-and-check-pending-work) verified that the restored geometry still needed an adjustment. Confirm the actual authority, venue and source bindings before adoption. [Change the operating and reviewed buyback limits in order](docs/OPERATOR_MANUAL.md#tune-or-stop-buyback-trading). [Entry policy changes](docs/POST_SEAL_POLICY.md#when-an-entry-review-expires) rejected eight superseded requests, including restored values. Maintenance-only edits preserved both reviews at one anchor. |
| <a id="task-reviewed-contribution-policy"></a>[Bind the owner's reviewed contribution](docs/EXECUTION_LOSS_POLICY.md#review-time-policy-binding) | In progress | [P07](#p07) | Verify Entry3's seven-field request, caller maximum of 0 to 1,000 basis points and fingerprint covering minima, idle and revision. Reject stale or widened terms before pulling funds and revert callback changes. Simulate the exact owner call. [Concurrent approval and revision checks](#clean-assembly-and-economic-boundaries) passed on isolated state. |
| <a id="task-lp-execution-routing"></a>[Qualify swap selection and replacement](docs/LP_EXECUTION_POLICY.md) | In progress | [P04](#p04) | The [historical substitutions](evidence/v12-venues-20261214/ARCHIVE.json) found no passing venue across 462 inventory snapshots. Compare up to four reviewed venues using post-withdrawal depth, exact output, fees and final pool state. Distinguish a [bounded search miss](evidence/v12-low-swap-20261214/NEAR.json) from a proven inventory shortfall. A reviewed external reference may also execute swaps under captured-price checks. Measure full gas and execution under moving markets. |
| <a id="task-rebalance-confirmation-buffer"></a>[Verify live rebalance timing](docs/LP_EXECUTION_POLICY.md#requested-rebalance-confirmation-buffer) | In progress | [P10](#p10) | Require pool and reference on the same side at or beyond 85% of centre-to-boundary distance. Rehearse 12-hour cooldown, 600-second sampling, 240-second checks, 300-second maximum gap and durable 60 to 300-second jitter. Verify resets, delayed inclusion, restart and deliberate geometry changes. Both directions passed at 85.8%, with a reset at 301 seconds. The original 300-second wait was fixed for the test. The [restart model](evidence/v12-continuity-20261214/UBUNTU.json) reached 241 seconds maximum gap. The [keeper reset rehearsal](evidence/popl-integrity-20261230/RESET.json) rejects reuse after clear and a fresh adjustment at 599 seconds. Verify tail latency on real infrastructure. The [crossed deadline control](#scheduler-payout-and-refresh-recovery) covers two seconds of competing work near expiry. The [RC1 replay](docs/LP_EXECUTION_POLICY.md#ordinary-adjustment-at-the-threshold) covered both sides around 85% and an interrupted delay. The [extended timing case](docs/LP_EXECUTION_POLICY.md#repeated-adjustments-while-trades-continue) required fresh samples after a 301-second gap. Verify real inclusion delays and jitter separately. |
| <a id="task-lp-only-simplification"></a>[Limit principal to ETH and fixed ZZZ](docs/ARCHITECTURE.md) | Implemented | [P01](#p01) | Accounting7 keeps eight-word local positions. Entry, buyback and holder return share one fixed ZZZ identity. Preserve direct governance and V12 replacement without restoring creator inboxes, bridges, external custody exits or preliminary Entry swaps. |
| <a id="task-immediate-governance"></a>[Govern directly and replace keys safely](docs/GOVERNANCE.md) | Implemented | [P01](#p01) | Governance calls modules directly without delay. Handover requires proposal and acceptance. A zero nomination cancels it. Preparation, freeze or retirement blocks it. Verify the actual wallet and keep guardian and revocable keeper privileges separate. Resolve [stale wallet instructions](docs/GOVERNANCE.md#resolve-queued-wallet-actions) before replacing or reusing addresses. [Verify receipts for prior pending operations](docs/OPERATOR_MANUAL.md#explain-a-disappearing-wallet-operation) before reusing a wallet. |
| <a id="task-operator-stop-controls"></a>[Stop minting and pool activity independently](docs/OPERATOR_MANUAL.md#stop-controls) | Implemented | [P11](#p11) | Governance can pause mints separately and disable deposits or operations without calling a failing token, feed or venue. Validate fully before reopening. Check pending transactions, custody and live prices again before moving funds. A pause blocks harvesting but preserves transfers and funded claims. [Reconcile before resumption](docs/OPERATOR_MANUAL.md#resume-harvesting-after-a-pause-or-owner-change). |
| <a id="task-price-security"></a>[Verify prices and actual LP added](docs/PRICE_SECURITY.md) | Implemented | [P03](#p03) | Require two independent USD paths per priced asset with fresh rounds, correct decimals and at most 3% disagreement. Capture terms before transfer, compare upper input value against lower marginal LP value and recheck after callbacks. Qualify actual sources and sequencer behavior. [RC1 spread and age checks](docs/PRICE_SECURITY.md#contribution-recovery-after-a-feed-failure) preserve separate oracle acceptance and execution limits. |
| <a id="task-nft-lifecycle"></a>[Preserve NFT ownership and funded rights](profiles/fixed-artwork/src/ZZZNFT.sol) | Implemented | [P15](#p15) | Up to 1,000 ERC-721s mint dormant. Activation attaches nonredeemable LP shares and starts eligibility. Transfers carry unpaid rights to the new owner, while growth preserves membership and the shared rebalance clock. |
| <a id="task-reward-ledgers"></a>[Split only fees actually collected](docs/ECONOMICS.md) | Implemented | [P08](#p08) | Allocate 80% by bucket shares, 10% equally among activated NFTs, 5% to compounding and 5% to fixed-ZZZ buyback and burn. Preserve carry and settle incumbents first. Claims, reinvestment, burns and royalty distribution remain separate. [Two-leg RC1 review](docs/ECONOMICS.md#check-both-positions-after-an-interruption) checked the split during owner turnover and an interrupted harvest. [Check both collections](docs/ECONOMICS.md#check-the-reserve-across-both-collections) when a successful compound leaves a reserve. [Compare LP balances](docs/OPERATOR_MANUAL.md#check-liquid-lp-balances-by-contract) by contract and currency. Do not net deficits against donations. |
| <a id="task-lp-exact-unit-allocation"></a>[Account for every allocated LP unit](docs/EXACT_LP_ALLOCATION.md) | Implemented | [P08](#p08) | Bind ETH and fixed ZZZ before sealing. Settle both books under old weights before changing shares or membership. Preserve every allocated unit, direct credit, tree phase and classified balance through claims, transfers, conversion, V12 replacement and funded abort. |
| <a id="task-shared-custody"></a>[Manage one shared contribution pool](docs/ARCHITECTURE.md) | Implemented | [P07](#p07) | Allow one contribution pool and four permanent bucket slots. Require the computed identity for new reservations. Include the Vault's main and optional same-pool residual in valuation, harvest and closure. Preserve approved aliases, raw parking, guarded restart and explicit cutover. |
| <a id="task-typed-v4-conversion"></a>[Restrict earned-fee swaps to reviewed routes](docs/TYPED_V4_ROUTES.md) | Implemented | [P04](#p04) | Single-hop static hookless v4 conversion checks parent identity, callbacks, approvals, balance changes, prefunds and native settlement. Keep principal and royalty currencies outside this path. Verify actual routes and costs under LP settlement. |
| <a id="task-governed-loss-limits"></a>[Bound governance changes to loss limits](docs/EXECUTION_LOSS_POLICY.md) | Implemented | [P10](#p10) | Contribution, conversion and maintenance default to 3%, 1% and 3% with a 10% ceiling each. Keep the separate 1% additional loss after known fees, stronger caller and venue floors, and separate gas. Never widen limits automatically. |
| <a id="task-liquidity-placement-idle"></a>[Reinvest attributed idle funds safely](docs/IDLE_AND_DUST.md) | Implemented | [P07](#p07) | The keeper waits for an in-range main below the adjustment trigger with no pending geometry. Compound defaults to one hour after the latest compound or rebalance. Keep hourly harvesting independent. Qualify idle-only economics and investigate fee netting during callbacks. |
| <a id="task-adaptive-range-policy"></a>[Keep range selection under operator control](docs/RANGE_POLICY_UPDATES.md) | Implemented | [P01](#p01) | The operator chooses the 25% or 50% range on either side of the ZZZ price in ETH. Automatic width selection stays disabled. Verify orientation, tick spacing and cooldown before applying a change through a guarded rebalance. |
| <a id="task-callable-reference"></a>[Maintain the V12 contract call sheet](docs/V12_CALLS.md) | Implemented | [P11](#p11) | The V12 reference covers 948 functions, 40 constructors and 13 ETH receivers. Recheck inputs, units, outputs, value, authority and examples against the source capsule after changes. Keep sale commitments and operation review hashes distinct. The [guarded operator layouts](release/management.json) are checked against the selected ABI. Review live authority and target pins independently. |
| <a id="task-manual-reference-swap-proof"></a>[Protect manual swaps through reference venues](docs/REFERENCE_SWAP_EXECUTION.md) | Implemented | [P11](#p11) | Priced manual operations capture initial prices and limits, prove actual swap output and final state, and recheck live controls. Verify paused governance, custody, ticks, retained checks, raw floors and expiry. Refresh the review hash after changes. |
| <a id="task-manual-emergency-rebalance"></a>[Keep forced recovery explicit](docs/EMERGENCY_REBALANCE.md) | Implemented | [P11](#p11) | While paused, only governance may bypass selected financial and timing checks. Require the custody snapshot, retained-check mask, raw floors, minimum liquidity and expiry. Preserve ownership, settlement and callback checks. Rehearse Active and Parked separately and disclose potential near-total loss. |
| <a id="task-passive-inventory"></a>[Handle one optional residual position](docs/OPERATOR_MANUAL.md#portfolio-management-controls) | Implemented | [P10](#p10) | Main-only is the default. At replacement require at least 60% active main and at most 40% residual, normally half the corresponding side with a spacing gap. Mode changes move no funds. Verify separate closure, same-main consolidation and full replacement. [Repeated replacements](evidence/v12-continuity-20261214/JOURNEY.json) retired old liquidity and retained shares. [Resolved the test trader refusal](evidence/v12-market-move-20261214/INDEX.json) under the unchanged per-order cap. Qualify actual depth after LP withdrawal separately. [Guarded RC1 adjustments](docs/LP_EXECUTION_POLICY.md#rehearsed-mode-change) exercised both operator mode changes with a moving pool and unchanged NFT shares. [Cold RC1 costs](docs/ROBINHOOD_GAS.md#rc1-allowance-mode-and-claim-recovery) distinguish both governance requests from both keeper calls. [Three consecutive cycles](docs/LP_EXECUTION_POLICY.md#repeated-adjustments-while-trades-continue) retired both IDs when paired and reconciled idle across every change. |
| <a id="task-royalty-factory-gas"></a>[Authenticate royalty deployment data](docs/FACTORY_CODE_STORAGE.md) | Implemented | [P06](#p06) | The factory stores creation code in two immutable data contracts. Verify both parts, combined bytes and returned runtime against V12 schema17, payload7, allocation2 and code storage2. Check exact constructor inputs and deployment fees separately. |
| <a id="task-pool-spot-price-source"></a>[Validate independent spot pricing](docs/POOL_SPOT_PRICE_SOURCE.md) | Implemented | [P03](#p03) | Placement uses live pool proportions. For independent valuation, multiply the external ZZZ price in ETH by the ETH price in USD. Verify orientation, runtime, liquidity and original timestamps. Two ETH feeds using one ZZZ pool share that risk. Review replacements before governance updates. |

## Backend

| Task | Status | Package | Result and acceptance check |
| --- | --- | --- | --- |
| <a id="task-activation-quotes"></a>[Verify activation and growth quotes](docs/ACTIVATION_PREPARATION.md#v12-entry-review) | In progress | [P06](#p06) | Trace all seven Entry3 fields for native ETH and fixed ZZZ. Verify $100 activation and $5 growth defaults, stronger minima, exact approval followed by fresh review, entrant-only settlement and at least 97% added main LP by default. Check full fees and 32M gas including 20% padding. [Six Entry projections](evidence/popl-readiness-20261218/ENTRY.json) passed with both LP legs present. The [grouped worker](#grouped-contribution-previews) matched six single-main previews. Four concurrent Ubuntu waves covered both native actions and the direct and approval branches for both ZZZ actions. [TLS reuse](#request-local-entry-connections) preserved those checks and workloads. The [earlier replay](#robinhood-entry-tls) left under one second for ZZZ growth. [Earlier grouped checks](#grouped-entry-checks) matched all six paths and passed synthetic Windows and [Ubuntu HTTPS concurrency](#ubuntu-entry-capacity). The [binding reader](#entry-binding-reads) preserves both-leg activation and growth and first-bucket approval in ABI fixtures. [Two Ubuntu waves](#ubuntu-entry-binding-checks) passed for a synthetic existing main. Budget [fresh reviews after approval](#entry-rpc-quotas-and-billing). Verify first opening and residuals with real provider state. Provider and wallet qualification remain open. [Interrupted RC1 reviews](docs/OPERATOR_MANUAL.md#recover-an-interrupted-rc1-contribution-review) can survive a pause. Verify pending transactions and ZZZ allowance before resuming. [Resolve the old request](docs/OPERATOR_MANUAL.md#recover-after-a-price-source-outage) even after a feed error. [RC1 cold activation and growth](docs/ROBINHOOD_GAS.md#cold-rc1-entry-and-payout-checks) preserved both LP floors. Approval gas is separate. [RC1 minimum inputs](docs/ACTIVATION_PREPARATION.md#review-a-minimum-contribution-under-rc1) and the separate approval matched projected state. [Interrupted reviews](docs/ACTIVATION_PREPARATION.md#trades-during-a-feed-outage) rejected a stale activation floor but allowed the original growth amount when recovered execution improved. |
| <a id="task-financial-history"></a>[Reconcile earnings and restore history](docs/EARNINGS_HISTORY.md) | In progress | [P18](#p18) | Match raw events from all seven emitters to new checkpoint2 and successor checkpoint3 records. Preserve the full 86,400-second window, lifetime balances and exact contribution order through transfers and handoffs. Verify archive completeness, reorg rollback and independent SQLite recovery without overwriting original records. The [release restore](evidence/popl-integration-20261218/RESTORE.json) preserved all synthetic rolling and lifetime totals. The [recovery rehearsal](evidence/popl-continuity-20261218/HISTORY.json) confirms a clean rescan after omitted fees, with a matching checkpoint and independent totals. Provider completeness remains open. The [handoff replay fix](evidence/popl-readiness-20261218/HISTORY.json) rejects mismatched aborts, retirements and incomplete attempts. Use a new reviewed checkpoint. Require [receipt-bound replay](docs/EARNINGS_CHECKPOINTS.md#validate-each-replacement-attempt) before adopting a successor checkpoint. [Check the separate runtime files](docs/HISTORY_RECOVERY.md#verify-the-separate-v12-runtime-catalogue) and the restored checkpoint together before serving. [Reorg and restart](docs/HISTORY_RECOVERY.md#competing-blocks-after-a-restore) recovered the canonical owner and earnings at the 86,400-second boundary on a restored working copy. [Restore the corrected RC1 package](docs/OPERATOR_MANUAL.md#restore-the-corrected-rc1-reader) with its own tools. All 128 synthetic response comparisons passed. Real canonical and off-host verification remain open. The [separate RC1 launcher](docs/OPERATOR_MANUAL.md#compare-rc1-history-with-an-independent-provider) now checks the reader and both file pins. Complete contiguous real comparisons before admission. Unified RC1 verified a fresh checkpoint including LP and royalty credits. A 23h 59m 59s window was refused. |
| <a id="task-host-services"></a>[Qualify Ubuntu hosting and providers](docs/API_INGRESS.md) | In progress | [P05](#p05) [P17](#p17) [P21](#p21) | Verify restricted HTTPS ingress, redundant regional archive and trace access, all 105 binding results, quotas, failover and alerts. Exercise four workers under 512 MiB, 25-second requests and 30-second supervision. A [disconnected read and three waves](#shared-wallet-reads-and-prices) passed in isolation. Check sustained load, real edge disconnects, cleanup, stale backups and off-host restore. [Private HTTPS](#shared-ip-previews-and-provider-sizing) passed 61 requests with three supervised pools in one parent. The [grouped entry worker](#grouped-contribution-previews) passed isolated Ubuntu concurrency with and without added delay. Real RPC samples exposed a latency constraint. [Request-local reuse](#request-local-entry-connections) passed two private TLS waves. [Two live checks](#robinhood-entry-tls) verified Pinax persistence for 16 POSTs each. [Prior Ubuntu workload](#ubuntu-entry-capacity) passed. The [new Ubuntu workload](#ubuntu-entry-binding-checks) passed with recorded delays. The [billing check](#entry-rpc-quotas-and-billing) counts both waves and optional post-approval previews. Confirm actual endpoint quotas and full live preview latency. Qualify independently hosted services under sustained mixed traffic with the intended provider. Include the [detached runtime catalogue](docs/OPERATOR_MANUAL.md#verify-the-restored-reader-files-together) and body directory in off-host recovery. |
| <a id="task-native-production-preflight"></a>[Verify the full V12 deployment](docs/PRODUCTION_PREFLIGHT.md) | In progress | [P01](#p01) [P05](#p05) [P22](#p22) | The offline schema 4 checks cover all 39 instances, Policy2 revisions, fixed ZZZ, LP links, Merkle terms, royalty admission order and permission history. Compare the two histories at shared blocks and verify the inventory against reviewed currency addresses. Require the [guarded runtime projection](docs/OPERATOR_MANUAL.md#match-guarded-v12-consumers) for the corrected pair. Match audited records at one actual confirmed Robinhood block before TEAM. Verify external authority and market configuration independently. Do not reuse the V10 observer. Check the mint event at its local revision separately from the current getter. [Index reconstruction](#clean-release-and-recovery-rehearsal). [RC1 setup comparison](docs/OPERATOR_MANUAL.md#compare-rc1-setup-before-any-write) passed two synthetic plans. Obtain real history separately. [RC1 receipt review](docs/PRESEAL_CONFIGURATION.md#capture-the-confirmed-rc1-setup-prefix) now detects interrupted setup. Keep independent history and actual getter checks. |
| <a id="task-operation-review"></a>[Explain maintenance readiness](docs/KEEPER_COORDINATION.md#read-only-operation-review) | In progress | [P11](#p11) [P20](#p20) | Check authority, pending receipts, cooldown, sampled evidence, jitter, both price references, execution floors, gas and funding. The [timing check](scripts/check-observation-window.py) reads V12 review output offline. Show missing inputs and opaque failures honestly. Qualify the exact V12 keeper, provider and authority wallet before relying on timing or execution estimates. |
| <a id="task-read-api"></a>[Read confirmed holdings and balances](docs/FRONTEND_API.md#fixed-artwork-v12) | Implemented | [P17](#p17) | The V12 reader verifies mint identity, ownership, both LP positions and funded claims at one block. Compare complete and 16-ID paged views against independent replay, and test the separate lineage path up to eight predecessors. Reject mixed snapshots and leave missing valuations unavailable. |
| <a id="task-royalty-reporting"></a>[Report royalties in their original currencies](docs/ROYALTY_REPORTING.md) | Implemented | [P09](#p09) | Reporting schema 5 checks each currency, activation weight, one-hour opening and deferred eligibility independently. Verify live decimals, fault recovery and exact claim amounts against ledger receipts. Keep historical conversions separate and count each earned unit once. |
| <a id="task-unsigned-actions"></a>[Prepare unsigned claims](docs/FRONTEND_TRANSACTIONS.md) | Implemented | [P19](#p19) | The API checks the current owner, original NFT, activated weight, selected assets, contract identities, expiry and simulated fees before returning a draft. V12 refuses direct mint preparation. Verify actual provider fees and wallet receipts before enabling any submission route. The V12 browser checks one [simulated batch](docs/CLAIM_PLANNING.md#review-a-v12-wallet) at a time and preserves individual reviews. [Six retained plans](#browser-and-payment-recovery) covered the optional $1 filter across NFTs and ledgers, unknown balances and fresh prices. Verify exclusions against real confirmations. |
| <a id="task-api-client-admission"></a>[Protect shared API capacity](docs/API_INGRESS.md) | Implemented | [P17](#p17) | The proxy enforces two active requests per client. Per-process admission allows one read per second with burst 12 and six preparations per minute with burst two on each enabled preparer. The old 140-read minimum was 128 seconds. [Four paired views](#shared-wallet-reads-and-prices) now use 108 successes with a 96-second minimum. [Four tabs](evidence/popl-next-20261230/TABS.json) passed paced replay. Verify independent devices behind shared ingress and measure waiting separately. [Edge and upstream refusals](#https-wallet-qualification) passed on isolated Ubuntu, including an edge POST 429 without forwarding. |
| <a id="task-holder-preflight"></a>[Check every holder before replacement](docs/HOLDER_PREFLIGHT.md) | Implemented | [P13](#p13) | The V12 tool inventories owners, contracts and delegated accounts at one confirmed snapshot. Require [schema 2 pages](#replacement-safety-and-recovery) and both verified peers for a frozen scan. Repeat after freezing transfers, reconcile every ID and prove each escrow can release the replacement NFT and exercise its rights. Preserve unresolved cases and issue a new review without overwriting evidence. [Check approvals](docs/HOLDER_PREFLIGHT.md#escrow-deposit-records-and-approvals) even while frozen. Confirm the beneficiary record on each collection. [Scan both peers](docs/HOLDER_PREFLIGHT.md#review-transfer-permissions-on-both-collections) using grant history, import cursor and live getters. Confirm independent archive coverage. [Cross-check ordinary and permission scans](docs/OPERATOR_MANUAL.md#compare-owners-and-permissions-before-commit-or-recovery) by ordinal, ID, owner and code. Preserve the frozen inventory for a separate abort review. |
| <a id="task-manual-recovery-gas-rehearsal"></a>[Rehearse manual LP recovery](docs/OPERATOR_MANUAL.md#local-manual-recovery-rehearsal) | Implemented | [P11](#p11) | Local governance receipts verify existing-main consolidation, active and parked replacement with mask 14, and separately selected outage recovery with mask 0. Keep 24M gas including 25% padding. Reconcile balances, reserves, caller floors and actual target fees before use. |
| <a id="task-manual-lp-diagnostics"></a>[Explain manual LP failures](docs/MANUAL_LP_PREPARATION.md#manual-lp-failure-diagnostics) | Implemented | [P11](#p11) | Diagnostics identify the first failing stage and supported cause for active and parked operations. Preserve uncertain outputs, original expiry, calldata and funding limits. Reject occupied paths, including dangling links. Confirm opaque provider errors never trigger automatic retries or weaker safeguards. |
| <a id="task-parked-emergency-preparation"></a>[Prepare emergency recovery while parked](docs/MANUAL_LP_PREPARATION.md#parked-emergency-recovery-explicit-schema2) | Implemented | [P11](#p11) | Schema 2 action D verifies empty physical custody, positive shares and attributed funds. Reject active-only bits 1 and 16. Review bits 2, 4 and 8 explicitly and require USD prices for bit 4. Simulate twice without relaxing caller floors or expiry. |
| <a id="task-operator-management-preparation"></a>[Prepare custody and exit transactions](docs/MANUAL_LP_PREPARATION.md) | Implemented | [P11](#p11) | Unsigned tools cover parking, resuming, closing the residual and all four governance exit stages for a direct operator wallet. Recheck hashes, ownership, payout cursor and gas at both snapshots. Reconcile each receipt and cumulative allocation in mint order before any retry. Compare [the exact final direct wallet request](docs/OPERATOR_MANUAL.md#check-the-final-direct-wallet-simulation) independently at all three anchors. |
| <a id="task-claim-batch-planner"></a>[Plan affordable claim batches](docs/CLAIM_PLANNING.md) | Implemented | [P06](#p06) | The planner accounts for up to 32 entries and returns the first safe simulated batch within 12M gas including 20% padding. Preserve blocked or unpaid entries, then replan after confirmation. The [prolonged restriction](evidence/popl-follow-20261219/PROLONGED.json) drained all seven healthy entries before recovery. Qualify heavier selections, receiver failures, transfers and full provider fees. The [mixed selection](evidence/popl-release-20261218/CLAIMS.json) isolates healthy currencies within ten trials. Check actual provider error classes and fees before opening. The [joined claim check](evidence/popl-integration-20261218/CLAIMS.json) cleared 72 entries exactly once across six batches, including optional dust and unpriced rows. [Compare one confirmed batch](docs/CLAIM_PLANNING.md#compare-a-saved-claim-with-its-receipt) against its saved preview. Live wallet trace, finality and balance reconciliation remain separate. [One uninterrupted local run](docs/CLAIM_PLANNING.md#two-holders-and-an-interrupted-selection) now matches the previous seven reviews within the original request budget. |

## Frontend

| Task | Status | Package | Result and acceptance check |
| --- | --- | --- | --- |
| <a id="task-wallet"></a>[Choose a production wallet route](docs/BROWSER_WALLET.md) | In progress | [P19](#p19) | Approve a separate submission path for activation, growth and claims. Keep minting on OpenSea, public configuration null and the shared signer Anvil-only. Verify MetaMask and Rabby permissions, account and network changes, rejection and silent session restoration on the intended chain. |
| <a id="task-portfolio"></a>[Connect the V12 portfolio](docs/FRONTEND_API.md#fixed-artwork-v12) | In progress | [P17](#p17) [P19](#p19) | Use only the packaged PoPL browser for new reviews. Verify 1,000 NFTs, 66 currencies and eight cards within 120 seconds, including final proofs. Distinguish dormant, active, exited, paid and pending states. Show verified holdings even when earnings or prices are unavailable. The [browser source](docs/FRONTEND_API.md#v12-browser-profile) passed isolated replay. [Fresh checkpoints](evidence/popl-follow-20261219/WALLETS.json) passed separate single and concurrent loopback reads. The [two-block check](evidence/v12-rights-20261216/PREVIEWS.json) passed with synthetic head changes during preparation. The [grouped claim preview](evidence/v12-claims-delivery-20261218/CLAIMS.json) and [independent image retry](docs/ARTWORK_PUBLICATION.md#verify-artwork-recovery) stay unsigned. The [queued reader](#30-december-wallet-and-recovery-checks) passed a synthetic four-tab replay. [New reader](#30-december-four-bucket-exit-and-wallet) checks totals and exited shares across seven lifecycle stages. Verify full live transport, moving heads, paging, provider limits and separate signing decisions before adoption. [Receipt replay](#full-population-and-receipt-recovery) covers ten cards split across two owners. [Chrome with live loopback HTTP](#browser-and-payment-recovery) passed the single and concurrent workloads. [Paired Chrome](#shared-wallet-reads-and-prices) adds 27-GET views, a common client key and changing heads. The [small HTTPS browser run](#https-wallet-qualification) used [paired projection pins](docs/OPERATOR_MANUAL.md#pair-the-reader-and-unsigned-previews) for all five unsigned actions. |
| <a id="task-transaction-ui"></a>[Recover interrupted wallet actions](docs/BROWSER_WALLET.md) | In progress | [P19](#p19) | Require exact allowances, fresh quotes after approval and independent receipt checks. Preserve pending transactions across refreshes and tabs without resending. Test competing transfers, claims, nonce gaps, replacements and reorgs. Change only the affected artwork after confirmed LP growth or activation. The [unsigned previews](evidence/v12-delivery-20261216/WEB.json) keep the old state. The [updated preview](docs/FRONTEND_API.md#verify-unsigned-previews-across-blocks) refuses stale ownership, position or payout proofs. Changing accounts cancelled a pending batch in Chrome. The [HTTPS rehearsal](#https-wallet-qualification) verified expiry and unchanged holdings. The [supervised run](#shared-ip-previews-and-provider-sizing) cleared a stale approval on amount edit and recovered the second wallet after cancellation. Live receipts and recovery remain open. [Partial selection recovery](docs/OPERATOR_MANUAL.md#recover-a-partial-claim-all-selection) matched 12 retained private artifacts and rejected the previous owner. Verify actual wallet inclusion separately. |
| <a id="task-live-history-ui"></a>[Display complete earnings and payouts](docs/EARNINGS_HISTORY.md) | In progress | [P18](#p18) | Show each NFT’s and wallet’s 24-hour and lifetime LP, collective and royalty earnings at current prices. Match ownership and all currency pages at one block. Separate claimable balances, prior payouts and returned principal. Preserve raw amounts when USD prices are missing. [Price replay](#shared-wallet-reads-and-prices) verified raw balances and independent period availability. Verify mixed-owner, priced and unavailable histories over live transport. [Mixed portfolios](rehearsal/popl-offline/rc_wallet_ledger.py) preserved raw earnings at the exact 24-hour boundary through stale and disagreeing feeds, a changed runtime and recovery. Confirm live markets and independent provider delivery separately. |
| <a id="task-preview"></a>[Preview the collection](docs/NFT_METADATA.md#fixed-visual-inventory) | Implemented | [P19](#p19) | The demo simulates minting, activation and both reward claims. Twin circuit routes replaced Vertical ribs without changing any of the 1,000 assignments. Keep simulated positions and balances separate from confirmed data. |
| <a id="task-purchase-rights"></a>[Exclude the extra purchase disclosure](docs/SITE_ENVIRONMENTS.md#decisions-and-remaining-qualification) | Excluded | [P19](#p19) | The additional marketplace purchase disclosure was declined. Keep confirmed balances and unpaid rights tied to the current owner without promising listing-time balances or adding a purchase flow. |

## Creator tasks / ZZZ team

| Task | Status | Package | Result and acceptance check |
| --- | --- | --- | --- |
| <a id="task-creator-zzz-price"></a>[Identify independent ZZZ prices](docs/PRODUCTION_SERVICES.md#dependency-inventory) | To do | [P03](#p03) | Obtain two genuinely independent on-chain ZZZ/USD paths. Verify contracts, decimals, upstream markets, administrators, freshness, outage handling and publication funding. Two ETH feeds using the same ZZZ pool share one risk. Review external depth excluding PoPL liquidity. |
| <a id="task-creator-input-liquidity"></a>[Confirm sustainable ETH and ZZZ liquidity](docs/ACTIVATION_ENTRY.md) | To do | [P04](#p04) | Ask the ZZZ team for exact token and market references and their liquidity plans. Once the operator selects a pool, verify both directions before and after removing PoPL liquidity, including $100 activation, $5 growth and the separate 1% conversion limit. |
| <a id="task-creator-market-controls"></a>[Confirm token and market controls](docs/POOL_SELECTION.md) | In progress | [P04](#p04) | Independently verify fixed ZZZ source and runtime, controller powers, transfer and approval behavior, callbacks and exact burn effects on balances and supply. Resolve possible late fees involving Permit2 or periphery callbacks. Ask the issuer about migration plans without granting new authority. |

## Testing & qualification

| Task | Status | Package | Result and acceptance check |
| --- | --- | --- | --- |
| <a id="task-testnet-rehearsal"></a>[Rehearse on Robinhood Testnet](docs/RELEASE_CHECKLIST.md#required-testing-layers) | To do | [P23](#p23) | After separate authorization, exercise the reviewed deployment, website, wallets, keeper, host recovery and key rotation on Robinhood Testnet. Identify every substitute, retain receipts and recheck fixes without weakening production bindings. |
| <a id="task-capacity-campaign"></a>[Larger load campaign (deferred)](docs/API_INGRESS.md) | To do | [P23](#p23) | Resume only on request or after a demonstrated post-launch need. Measure 10, 25 and 100 independent users under provider limits, slow responses, queue pressure and one-minute outages. Keep normal concurrency and recovery gates in scope now. |
| <a id="task-mainnet-rehearsal-retirement"></a>[Separate any funded rehearsal from launch](docs/POST_SEAL_POLICY.md#testing-with-real-funds-on-robinhood) | To do | [P23](#p23) | Require explicit authorization, distinct identities, spending caps, simulations, receipts and stop conditions before using real funds. Public history and minted NFTs cannot be erased. Use a fresh final collection and preserve rehearsal rights. |
| <a id="task-mainnet-fork"></a>[Exercise the selected pool on a Robinhood fork](docs/POOL_SELECTION.md) | In progress | [P23](#p23) | Pin a canonical chain 4663 block and the exact V12 graph. Verify both trade directions, approvals, activation, growth, harvest, claims and position changes against actual depth, prices and fees. Label any synthetic liquidity and substituted dependencies. |
| <a id="task-audit-release"></a>[Obtain independent review and approval](docs/RELEASE_CHECKLIST.md) | In progress | [P02](#p02) [P23](#p23) | Freeze the exact code, dependencies, build, authorities and configuration. Complete release regression, static review, independent audit and verified remediation across all 23 packages. Record separate decisions for closed deployment, deployed readback, sealing and public opening. The [published source pair](#clean-assembly-and-economic-boundaries) reproduced the reviewed assembly. Verify any change to the selected inputs independently. [RC1 verification](docs/DEPLOYMENT_PREPARATION.md#published-rc1-source-pair) recovered the five inputs absent from AAA `afa3c9c6`. Independent review of the exact source pair and auxiliary tools remains open. |
| <a id="task-local-verification"></a>[Keep local verification reproducible](docs/DEVELOPMENT.md) | Implemented | [P02](#p02) | Local checks cover selected contract and integration behavior. Reuse evidence only when source, dependencies, compiler, selectors and fixtures match. Refresh changed or missing cases with independent rollback and conservation checks. Preserve skips, failures and overlap. [Offline reproducibility](#published-compiler-and-holder-checks) now covers the exact published assembly and all six separately compiled readers. [Offline RC1 rebuild](rehearsal/popl-complete/rebuild_rc1.py) reproduced the recorded Git pair with fresh compiler output and six refusal controls. Check the [175-file reader](rehearsal/popl-complete/rc1_reader.py) independently of the 2,465-file RC1 assembly. Use clean Git test helpers for the mixed-wallet evidence. |
| <a id="task-activation-gas-six-cases"></a>[Verify gas under maximum load](docs/ROBINHOOD_GAS.md) | Implemented | [P06](#p06) | The isolated bitmap graph handled the recorded 1,000-NFT ETH and ZZZ cases, including faulty currencies, within 32M gas including 20% padding. The [guarded V12 rehearsal](docs/ROBINHOOD_GAS.md#populated-guarded-v12-graph) peaks at 27,634,071 padded gas for direct ZZZ activation. Further qualify actual wallets, aged and faulty currencies and target fees on the selected market. Retain separate 12M claims with 20% padding and 24M maintenance with 25%. [RC1 maximum-registry faults](docs/ROYALTY_SETTLEMENT.md#rc1-opening-recovery) recovered both opening allocations. Retain the live token and target fee checks. |
| <a id="task-economic-rights-audit"></a>[Preserve verified NFT rights](docs/ECONOMICS.md) | Implemented | [P23](#p23) | Local checks covered ownership changes, exact holder payouts at 1,000 NFTs, separate ledgers and failed buyback rollback. Keep the original build and fixture scope. Independently confirm the same rights on the selected release. [Both burn paths](#clean-assembly-and-economic-boundaries) passed against synthetic reserves. [RC1 supply reconciliation](docs/ECONOMICS.md#check-liquid-reserves-and-new-burn-funding) included both burn paths, a venue stop and the next harvest. |
| <a id="task-local-dollar-rehearsal"></a>[Isolate the $1 contribution rehearsal](docs/ONE_DOLLAR_REHEARSAL.md) | Implemented | [P23](#p23) | The governed policy supports $1 test minima on a separately authorized isolated deployment. Check the pool minimum too. Preserve mint terms, caller floors and loss limits. The legacy source patch must refuse this build. |
| <a id="task-local-browser-stack"></a>[Keep browser tests disposable](docs/LOCAL_TEST_STACK.md) | Implemented | [P23](#p23) | The Anvil stack checks confirmed holdings, exact approvals, native contributions and ETH claims using disposable accounts. Keep historical profiles and saved state separate. Real extension, V12 consumer and provider acceptance remain open. |

## Security & audit

| Task | Status | Package | Result and acceptance check |
| --- | --- | --- | --- |
| <a id="task-security-governance"></a>[Verify permissions before sealing](docs/SECURITY_AUDIT_PLAN.md#1-governance-permissions-and-sealing) | In progress | [P11](#p11) | Check actual wallet signatures, keeper revocation, guardian pause, bootstrap removal and sealed bindings. Validate artwork, sale end and dependency identities. Rehearse parking, restart, lost keys and governance-only emergency bypasses. Document possible principal loss and prevent arbitrary withdrawals. [Wallet handover](#operator-turnover-and-sale-limits) confirmed that pause alone leaves mint nominations active. [RC1 unsealed controls](#published-compiler-and-holder-checks) verified different authority for the global and mint switches. Use the separate [sealed change review](docs/OPERATOR_MANUAL.md#compare-governance-and-role-history) and verify outstanding wallet operations before reusing a nominee. [Offline queue comparison](docs/OPERATOR_MANUAL.md#check-outstanding-wallet-operations-offline) covers displaced nominees, prior grants and competing nonces. Verify actual wallet history and signer control independently. [Two-period comparison](docs/GOVERNANCE.md#check-consecutive-handovers) identifies a reinstated keeper across a changed retirement list. [Wallet cancellation](docs/OPERATOR_MANUAL.md#verify-wallet-cancellation-by-nonce) can leave future approvals executable. Check current and future nonces, nominee state and surviving grants separately. |
| <a id="task-security-share-accounting"></a>[Prove each NFT's share of both positions](docs/SECURITY_AUDIT_PLAN.md#2-shared-lp-accounting-and-economic-manipulation) | In progress | [P06](#p06) [P07](#p07) | Reconcile 1,000 share accounts against both LP positions, idle balances and reserves through entry, growth, transfers, harvesting, compounding, replacement, parking and exit. Check entrant-only marginal LP, dilution, donations, callbacks, rounding and outages against an independent model. [Staggered entry](evidence/v12-continuity-20261214/STAGGERED.json) preserved six active entitlements and four dormant exclusions. The [aged run](evidence/v12-aging-20261214/INDEX.json) checked 2,000 LP component views against reserves. The [new model](evidence/v12-lp-oracle-20261214/INDEX.json) independently followed per-NFT units and phases over eight snapshots from 999 activations through 1 → 2 → 1 → 2 positions. The [zero-balance replay](evidence/v12-rights-20261216/OPENING.json) now includes the first activation. [Settlement](evidence/v12-rights-20261216/SETTLEMENT.json) checked 32 conversions on a separate continuation. [Two-bucket projections](#30-december-accounting-and-permission-checks) checked independent share pricing and gross fees. [Four funded buckets](#30-december-four-bucket-exit-and-wallet) add changing owners and interleaved claims. [Dense check](#full-population-and-receipt-recovery) covers 250 active NFTs per bucket in the same graph. Verify real depth, concurrent ordering and actual fees. [Independent two-leg reconstruction](docs/ECONOMICS.md#reprice-both-positions-before-issuing-shares) matched ETH activation and post-transfer ZZZ growth with and without Vault surplus. [One continuous RC1 path](docs/LP_EXECUTION_POLICY.md#contributions-during-a-pending-adjustment) joined six contributions with three replacements and preserved all 999 incumbents. |
| <a id="task-security-ownership-rewards"></a>[Verify payment and reward ownership](docs/SECURITY_AUDIT_PLAN.md#3-nft-ownership-and-reward-distribution) | In progress | [P09](#p09) | Check the 600/300/100 fixed inventory, payment and receiver rollback. [Contract wallets](docs/CLAIM_PLANNING.md#check-contract-wallet-outcomes) passed partial payment and ownership change in isolation. Preserve the 80/10/5/5 split and 1/2/3 royalty weights through transfers and partial claims. Verify actual marketplace receipts against the 5% royalty request. Exclude claims, conversions and principal returns from earnings. [RC1](evidence/popl-offline-20261231/VAULT_RC_REWARDS.json) covered a holder transfer before ETH settlement and three NFTs across two owners after an empty opening. |
| <a id="task-security-strategy"></a>[Check pricing, triggers and cumulative costs](docs/SECURITY_AUDIT_PLAN.md#4-oracle-keeper-and-strategy-vulnerabilities) | In progress | [P10](#p10) | Verify independent same-side confirmation at 85%, the 12-hour floor, 600-second window, 240-second checks, 300-second maximum gap and 60–300-second jitter. The [synthetic paths](evidence/v12-strategies-20261214/INDEX.json), [historical comparison](evidence/v12-history-20261214/INDEX.json) and [small-swap sensitivity](evidence/v12-low-swap-20261214/SENSITIVITY.json) show size, path and timing sensitivity. Recheck turnover and results against passive LP and holding both tokens. Measure sustained activity, time outside the main, fee income and costs through the next eligible action on the selected pool. Measure repeated losses under 3%/1%/3% contribution, conversion and maintenance defaults, 1% additional loss after fees and 10% ceilings. |
| <a id="task-security-keeper-manipulation"></a>[Measure authorized keeper abuse](docs/SECURITY_AUDIT_PLAN.md#keeper-originated-manipulation) | In progress | [P10](#p10) | The [initial-mark comparison](evidence/v12-market-risk-20261214/ECONOMICS.json) used one synthetic keeper/trader wallet. The [four-cycle replay](evidence/popl-integrity-20261230/MARKET_COST.json) separated these wallets and measured local gas at fixed prices. The [combined trader and holder calculation](#published-compiler-and-holder-checks) now covers the original five snapshots. Verify actual fees and alternate holder positions at independent market prices. Check sizing, post-withdrawal depth, callback revocation, paid-revert alerts and key replacement. Treat jitter and the extra compounding wait as software controls. |
| <a id="task-security-external-manipulation"></a>[Measure external price and ordering risk](docs/SECURITY_AUDIT_PLAN.md#outside-actor-manipulation) | In progress | [P10](#p10) | Extend the [pool-only move](evidence/v12-market-risk-20261214/DISAGREEMENT.json) and [increased depth](evidence/v12-turnover-depth-20261214/INDEX.json) with Robinhood ordering, sustained distortion, actual depth withdrawals, tick crossings and failed-gas costs. Compare actual post-close depth, attacker and LP outcomes at common prices. Distinguish before-inclusion trades from callbacks. Verify any proposed protected submission service independently. |
| <a id="task-security-dependencies"></a>[Verify dependencies and funded receipts](docs/SECURITY_AUDIT_PLAN.md#5-external-dependencies-and-revenue-accounting) | In progress | [P02](#p02) | Check compiler advisories, proxy upgrades, token controls, Permit2, Uniswap, feeds and SeaDrop. [Package verification](#published-compiler-and-holder-checks) covers the selected Solidity files. Upstream authority and live behavior still require independent review. Five pinned runtimes reviewed and used on the complete synthetic guarded graph. Review the [remaining static risks](evidence/v12-guard-static-20261214/INDEX.json) independently. Recheck callable paths, fee controller and subscribers on the exact release and launch market. Verify real ZZZ burns reduce both balance and supply, revert on failure and leave all other liabilities backed. |
| <a id="task-security-chain-recovery"></a>[Qualify V12 replacement and funded abort](docs/CANONICAL_HANDOFF.md) | In progress | [P13](#p13) | Before exit, require matched peers and synchronized royalties 3,600 seconds after sale closes. Reconcile all rights, backing, late receipts and escrow access. Estimate both paths at full scale. Budget at least 6,054 direct commit or 6,078 direct funded-abort calls for 1,000 NFTs and 17 currencies. Keep the sale closed. At 65 assets both outcomes passed in [the isolated test](evidence/v12-replacement-20261214/INDEX.json). [Both new owner layouts](evidence/popl-next-20261230/HOLDERS.json) resumed export, import, funding and return. The [offline restart model](#offline-replacement-and-accounting-checks) sizes both branches after partial relay and checks all six cursors. The [new comparison](#grouped-replacement-and-funded-abort) sizes grouped calls and sparse returns. The [isolated cold and interruption checks](#replacement-safety-and-recovery) cover all four grouped stages. Qualify both peers, actual gas, time and fees, including smaller groups and a direct fallback. Keep unapproved grouping out of the production budget. The [restored history](evidence/popl-readiness-20261218/HISTORY.json) extends reader evidence independently of the earlier funded contract proof. |
| <a id="task-security-integration"></a>[Audit the complete operating path](docs/SECURITY_AUDIT_PLAN.md#7-cross-contract-and-infrastructure-vulnerabilities) | In progress | [P21](#p21) | Trace contracts through the indexer, API, website, wallets and keeper on one confirmed V12 deployment. Verify exact bindings, malformed inputs, receiver failures, reorganizations, outages, storage loss and restart. Require original transaction recovery and independent approval of any emergency exposure. See [current cross-component results](#19-december-release-review). |
| <a id="task-historical-findings"></a>[Maintain traceable finding decisions](#historical-sources) | Implemented | [P23](#p23) | Historical findings retain their original IDs, evidence and disposition. Keep corrected defects, retired designs, accepted risks and unresolved qualification distinct. Reopen affected work when underlying code or dependencies change and preserve the original failures. |

## Launch & operations

| Task | Status | Package | Result and acceptance check |
| --- | --- | --- | --- |
| <a id="task-authorities-prices"></a>[Confirm authorities and funded services](docs/DEPLOYMENT_ADDRESSES.md) | To do | [P11](#p11) | Verify the operator's governance wallet and threshold, guardian, limited keeper, mint recipient and temporary bootstrap. Check address collisions and replacement procedures. Name and fund independent price publishers, infrastructure and service accounts without spending locked principal or holder rewards. |
| <a id="task-asset-liveness-dust"></a>[Account for token faults and dust](docs/SECURITY_AUDIT_PLAN.md#5-external-dependencies-and-revenue-accounting) | In progress | [P08](#p08) [P09](#p09) | Check transfer restrictions, upgrades, rebasing and cumulative impact of up to 19 raw units at each weight-change barrier. Preserve older royalty cohorts during outages. Reconcile deferred funds, idle LP, reserves and unallocated receipts separately. Require controlled recovery and prohibit arbitrary sweeps. Guarded checks cover faulty reads and a final rotating royalty wei after LP exit. The [staggered recovery](evidence/v12-cohorts-20261214/INDEX.json) checked two simultaneous failures, a healthy control and 65,000 final entitlements against balances. The [180-day branch](evidence/v12-rights-20261216/OUTAGES.json) checked three overlapping failures, a repeated failure, 4,000 balances and 65 backing totals. [Two transfer implementations](evidence/v12-claims-delivery-20261218/PAYMENTS.json) covered six mixed failures. An [offline replay](#offline-replacement-and-accounting-checks) settled old two-bucket dust before entry. Check actual token behavior and sustained operation. [Two RC1 currencies](docs/OPERATOR_MANUAL.md#separate-missing-royalty-backing-from-new-income) settled in full after restored backing and delivery. |
| <a id="task-dual-price-qualification"></a>[Qualify two independent price paths](docs/PRICE_SECURITY.md) | In progress | [P03](#p03) | Prove two independent paths for ETH and ZZZ. Check spot references, actual publication times, decimals, outages, depth excluding PoPL and both directions. Two ETH feeds using one ZZZ pool share that risk. Require 3% agreement and separate $100/$5 contribution checks or keep contributions unavailable. |
| <a id="task-metadata-ops"></a>[Publish artwork and verify marketplace refresh](docs/ARTWORK_PUBLICATION.md) | In progress | [P16](#p16) | Verify the immutable order, all 4,000 evolution lookups, served bytes, tokenURI gas and gateway availability. Test marketplace refresh through activation, price changes, parking and exit. Preserve activated artwork and royalty rights after exit. Check watcher recovery with batches of at most 50. The [offline CID and CAR](evidence/v12-delivery-20261216/CAR.json) passed independent local verification. The [local delivery rehearsal](evidence/v12-claims-delivery-20261218/GATEWAY.json) verified the pinned backup and rejection of corrupted bytes. Obtain separate approval for redundant pinning and verify actual retrieval, the final base URI and marketplace delivery. [Two full lifecycle scans](#clean-release-and-recovery-rehearsal) and [one interrupted refresh](#construction-wallet-cost-and-refresh-checks) passed locally. Use [durable refresh review](docs/OPERATOR_MANUAL.md#preserve-and-recover-an-interrupted-refresh) for a saved direct transaction. [RC1 setup comparison](docs/OPERATOR_MANUAL.md#match-rc1-artwork-to-the-setup-plan) checks local content. Real availability and approval remain open. [Read back artwork and eligibility](docs/NFT_METADATA.md#read-the-fixed-artwork-lifecycle) through price outages and final holder payout. [Parking and resume](docs/OPERATOR_MANUAL.md#diagnose-artwork-after-an-lp-change) passed for 999 activated NFTs and one dormant NFT. Check actual watcher delivery and marketplace indexing. [Compare confirmed and indexed fields](docs/OPERATOR_MANUAL.md#check-indexed-artwork-against-confirmed-metadata) at two anchors. The fixture URI failed the real content root check. Keep its browser evidence separate. |
| <a id="task-keeper-guardrails"></a>[Qualify the V12 keeper and monitoring](docs/KEEPER_RECOVERY.md) | In progress | [P20](#p20) | Unsigned V12 now checks source identity, runtime bindings and nonce continuity. Projected V12 role changes distinguished restricted rebalancing from public harvesting. Verify these calls under the installed release. Test hourly harvest, rebalance priority, compounding waits, gas limits, watchdog and alerts. Persist intent before signing and reconcile pending work before any new transaction. The isolated 38-file writer cannot sign or send. For a fresh rehearsal verify the [current source pin](evidence/v12-keeper-wakeup-20261231/INDEX.json), [timing guard](#automatic-observation-gas-review) and [deadline recovery](#scheduler-payout-and-refresh-recovery). The prior [Ubuntu rehearsal](evidence/v12-keeper-faults-20261214/UBUNTU.json) matched the interrupted-write and cumulative cost model. Verify physical crash recovery and independent host fencing separately. Never rebind an old journal across releases. Live approval remains open. The assembled reader recognized both LP positions after the [1,095-day projection](evidence/popl-integration-20261218/YEARS.json) and withheld scheduling without journal evidence. [Metadata interruption checks](#clean-release-and-recovery-rehearsal). [Compounding refusal and collection](docs/KEEPER_COORDINATION.md#distinguish-a-skipped-operation-from-a-blocked-keeper) are distinct from a service outage. [Restart after an observation timeout](docs/OPERATOR_MANUAL.md#resume-after-an-interrupted-observation) required a confirmed reset and a healthy empty read in the synthetic recovery check. [Rebuild the post-reset guard](docs/OPERATOR_MANUAL.md#verify-the-reset-block-before-resuming) offline. The [Ubuntu rehearsal](docs/KEEPER_REHEARSALS.md#verify-the-integrated-reset-guard-on-ubuntu) covered simulated failover, a changed final estimate input and interrupted settlement. Qualify actual provider failover and the release transition before adoption. |
| <a id="task-keeper-recovery"></a>[Recover safely on a second Ubuntu host](docs/KEEPER_REHEARSALS.md) | In progress | [P20](#p20) [P21](#p21) | Same-host interruption, fresh-copy restart and missing-hash recovery passed. New [write interruptions](evidence/popl-follow-20261219/PENDING.json) and [key replacement](evidence/popl-follow-20261219/RECOVERY.json) used private synthetic journals. [Six modeled cases](evidence/popl-next-20261230/KEEPER.json) retained the old reset across rotation. Independently fence the old signer before any separate-host exercise. Restore exact journals, alert state and configuration onto a clean host with fresh locks and separate signer recovery. Reconcile hashes, nonces, spending and fees across outages, reorgs and rotation. Test storage failures, off-host alerts and recovery without resending. [RC1 keeper identity](docs/OPERATOR_MANUAL.md#check-the-rc1-keeper-before-recovery) rejected another Vault pin before RPC. Test separately on the actual recovery host. [Offline continuity](docs/KEEPER_RECOVERY.md#compare-retained-backups) checks consecutive captures and [alert receipts](docs/KEEPER_ALERTS.md#receiver-evidence-for-a-restore). Real host loss, sender fencing and independent receiver evidence remain open. [Last-backup restart](rehearsal/popl-offline/rc_keeper_cycle_resume.py) retained a pending reset through outage, required a fresh observation and reconciled three modeled alert recoveries. [Compare two pinned rotation records](docs/OPERATOR_MANUAL.md#compare-rc1-keeper-rotation-records) for sender fees and role order. [Cross-host synthetic recovery](docs/OPERATOR_MANUAL.md#reconstruct-an-unsigned-keeper-on-a-separate-host) preserved the pending hash through exit 73. Independent fencing, replacement of an operating Ubuntu host, live canonical checks and off-host alert delivery remain open. The [guarded restart](docs/KEEPER_REHEARSALS.md#verify-the-integrated-reset-guard-on-ubuntu) held pending bytes at depth 11 and settled at 12 using isolated synthetic journals. |
| <a id="task-deployment-initcode"></a>[Verify construction and binding order](docs/DEPLOYMENT_PREPARATION.md) | In progress | [P05](#p05) [P22](#p22) | Reproduce V12 artifacts, actual constructor inputs and EIP-170 and EIP-3860 size gates. Confirm sender, nonce, fees and collision-free addresses for 25 creations and 19 bindings. Verify all 39 instances, 124 construction reads and live settings before a separate seal decision. Two local constructor plans reproduced the projected graph and differentiated governance inputs. The [synthetic comparison](evidence/popl-integrity-20261230/CONSTRUCTION.json) matched all 39 returned runtimes. The [offline selection](evidence/popl-release-20261218/RELEASE.json) refuses earlier builds and preserves the incomplete-input block. [RC1 constructor](docs/DEPLOYMENT_PREPARATION.md#check-the-rc1-vault-constructor) matched the optimized runtime. Confirm the exact budget address and deployment traces. [RC1 setup](docs/DEPLOYMENT_SEQUENCE.md#account-for-rc1-setup-after-the-last-binding) counts both pause calls separately. |

## Future migration

| Task | Status | Package | Result and acceptance check |
| --- | --- | --- | --- |
| <a id="task-migration-framework"></a>[Verify pool moves and holder returns](docs/GOVERNED_CUSTODY_HANDOFF.md) | In progress | [P12](#p12) | Rehearse closing both positions, same-pair moves, paused parking and guarded restart. For irreversible exit, verify governance allocates and distributes actual ETH and ZZZ by shares to current owners. Preserve failed-payment recovery, transfers, earned rewards and future royalties. Exclude bridges and external custody. The synthetic market move, owner settlement and post-exit reserve cases passed on separate branches. [RC1 moved an active bucket out and back and resumed a parked bucket on a new fee tier](#published-compiler-and-holder-checks). Qualify the actual pair of venues with independent depth and wallet simulation. |
| <a id="task-destination-slots"></a>[Verify destination capacity and cutover](docs/GOVERNED_CUSTODY_HANDOFF.md) | In progress | [P12](#p12) | Check capacity for at most four permanent buckets, derived IDs, destination initialization, custody and unchanged shares. Explicitly switch the sole contribution pool and recheck Entry, balancing and conversion routes. Parking alone leaves the deposit setting unchanged. A different token requires exit and redeployment. At four occupied slots the simulated same-pair alias moved both legs into one main and preserved shares. [RC1 cutover](docs/OPERATOR_MANUAL.md#move-an-existing-bucket-to-a-different-pool) passed at four slots with one funded bucket. Early activation on the preassigned alias reverted. Rehearse the service and wallet switch on the selected configuration. [RC1 wallet cutover](docs/OPERATOR_MANUAL.md#move-an-existing-bucket-to-a-different-pool) exposed a spent wallet nonce after internal rollback. Inspect and cancel stale proposals. |

## Verification and history

### Published compiler and holder checks

These checks use the source pair below and earlier synthetic accounting data.
They require no paid RPC or production pool. The previous index reconstruction
reused compiler output. The new compiler check invokes the pinned executable.

| Package | Result | Remaining gate |
| --- | --- | --- |
| P02 | [Package check](evidence/popl-offline-20261231/SUPPLY.json) authenticated three local npm archives against lockfile SHA-512 entries. All 39 selected installed files matched their archive bytes and compiler digests. Four focused test methods covered six refusals. The initial synthetic cache path exceeded the local path limit. Only its corrected fixture was repeated. | Separate publisher trust, upstream changes and live code verification. [Procedure](docs/DEVELOPMENT.md#check-the-selected-solidity-packages-offline). |
| P02 | [Fresh compile and generated-code screen](evidence/popl-offline-20261231/COMPILER.json) reproduced the complete 101-source output and 49 size records. Diagnostic compiles covered 70 code-producing targets and six separate read helpers. [Advisory screen](docs/DEPLOYMENT_PREPARATION.md#reproduce-the-published-compiler-and-inspect-generated-calls) found no `runtimeCode` access or recursive calls in the generated trees. Eight guard increases represent six distinct runtime objects. Seven focused control methods passed after correcting a missing expression in one synthetic AST. The additional capture digest check matched the initial measurements. | See the warning and assembly review below. Retain the 25 diagnostics and original artifacts for independent audit. |
| P02 | [Compiler warnings and assembly](evidence/popl-offline-20261231/ASSEMBLY.json) reviewed 11 naming, 13 unused-parameter or mutability and one transient-lifetime warning. Inventoried 47 project, 75 package and 14 helper blocks. Checked the eight persistent write sites against storage layouts. Corrected the [share formula](docs/ARCHITECTURE.md#entry-and-membership). Six focused control methods passed. The first strict constructor screen missed the spot adapter's nested `uint128 minimumLiquidity`. Corrected the checker and matched all 49 gates. | [Operator procedure](docs/OPERATOR_MANUAL.md#check-compiler-warnings-and-size-margins). Independently review dynamic keys, storage masks, generated memory behavior, external dependencies and callbacks. Keep the two royalty gas limits qualified together. |
| P02 | [Transient word model](evidence/popl-offline-20261231/TRANSIENT.json) exercised two distinct 49-word records, both 15-word projections, clear loops, price marks, 13 basis words and the 34-entry list on the pinned Yul AST. Separate in-memory controls caught pending flag index 37 instead of 38 and a 64-byte clearing stride instead of 32. | This models typed memory and supplied slot bases. Verify target support, real same-transaction success, borrowed returns and caught revert recovery on the exact build. |
| P02 | [Isolated Vault size experiment](evidence/popl-offline-20261231/VAULT_PROBE.json) reduced runtime from 24,544 to 23,810 bytes with matching public ABI and normalized storage shape. The published release still has 32 bytes left. First royalty data part reaches 24,576 bytes as designed. | Keep current pins. See the bounded execution comparison below. Verify actual constructor inputs and returned code independently. |
| P02 | [Vault execution and gas](evidence/popl-offline-20261231/VAULT_EQUIVALENCE.json) checked all 26 immutable reads in 21 functions. Matched 61 simulated successful calls including 32 exit allocation batches, plus 17 refusals. Six reused references also matched at identical original allowances. The 1,000-NFT fixture covered 1 and 64 failing currencies, eight simulated days of LP changes, residual close, parking, recovery and 999 funded principal allocations and one dormant NFT. Trial headroom 766 bytes. Trace gas rose by 0–918. Peak padded entry 27,635,157/32M and maintenance 14,688,839/24M. | [Keep the published build](docs/OPERATOR_MANUAL.md#check-compiler-warnings-and-size-margins). Distinct code hashes and canonical commitments. The RC1 assembly below addresses the build and offline consumer checks. See the separate RC1 recovery, pool and callback rows below. Real provider gas and fees remain open. No production approval. |
| P02 | [Optimized Vault RC1](evidence/popl-offline-20261231/VAULT_RC.json) assembled and verified 2,465 files. Pinned compiler over 101 sources, 235 compiled definitions, 49 size gates. Only Vault creation and runtime changed. All interfaces and normalized layouts matched. [Static dispositions](evidence/popl-offline-20261231/VAULT_RC_STATIC.json) cover 591 analyzer reports, 535 exact direct matches and 56 reassessments. | [Candidate procedure](docs/DEPLOYMENT_PREPARATION.md#assemble-the-optimized-vault-candidate). Independently review the 72 High reports and transitive risks. Preserve the earlier findings even where output changed. Review generated code and the exact release from clean sources before adoption. |
| P02 | [RC1 consumer checks](docs/OPERATOR_MANUAL.md#review-vault-rc1-without-adoption) matched 39 constructor payloads against the expected single change, 44 ordered steps, 1,141 immutable words, 26 backend and 22 keeper roles, two sale proofs, 80 management actions and 1,001 call rows. Old inputs failed constructor, management, graph, backend and keeper checks. Mixed checkout imports invalidated the first rehearsal. The corrected run isolated fixture generation and verified every loaded service module came from the candidate. | Synthetic addresses only. The example pre-seal plan stays blocked with 23 missing inputs. Obtain actual getter results, authority history, provider and platform evidence. Fresh reviews, both service identities, history checkpoints and recovery plans are required before any adoption. |
| P13 | [RC1 canonical replacement and funded abort](evidence/popl-offline-20261231/VAULT_RC_RECOVERY.json) matched all 39 runtimes per peer and rejected the earlier destination commitment. One 1,000-active fixture held by 600 owners. Parked both legs, checked 72,104 rows, resumed export/import at cursor 32,064 and refused duplicate backing movements after leg 36. Both branches preserved the same rights across 65 royalty currencies and both LP assets. All 71 positive legs reconciled on funding and return. Four claims settled on the authorized peer after each outcome. | Synthetic prepared importer, one bucket. Distinct deployment commitment and root required. The 2,450 harness groups model 18,034 page calls. Verify real transport, gas, full fees, pauses, finality, approvals and each escrow or receiver separately. |
| P11 | [RC1 emergency checks](docs/OPERATOR_MANUAL.md#rc1-recovery-checks) compared eight successful paths and 32 refusal controls across active and parked custody. All successes stayed paused. Peak estimate with 25% padding was 11,476,623 of 24M. Stale ETH blocked both price-dependent paths. Renewal restored the parked mask-14 path. A separate nonce check corrected the generated emergency hash guidance. | Explicit weaker masks were isolated governance branches. No automated fallback. Parking invalidation does not cancel full replacement. A no-swap waiver left 23.739 ETH idle. Check live depth, inventory and real wallet cancellation. |
| P12 | [RC1 principal](docs/HOLDER_COLLECTIVE_EXIT.md#check-gas-before-distribution) settled 1,000 distinct owners in 32 batches. Separate case with 999 active and one dormant NFT reconciled two final fees, 998 automatic payouts and one holder fallback. Receiver rejection, owner changes, original-currency claims and future royalty weights were checked. Both final ETH and ZZZ principal balances were zero. First 32-ID simulation at 94,303 gas paid nobody. Peak completed distribution trace used 3,609,243 gas under the reviewed lab allowance. | The 1,000-owner fixture reused the funded growth and transfer predecessor only. The 32-entry claim used 7,141,329 gas including 20% padding. Keep distribution budgets separate from claim estimates. Check all unpaid IDs and actual callbacks. No adoption. |
| P07, P11, P12 | [RC1 pool cutover](evidence/popl-offline-20261231/VAULT_RC_CUTOVER.json) matched seven call projections and 20 refusals against the reference Vault. The 999-active source harvested both assets and moved two legs to one on a different fee tier. After enabling deposits, NFT 1,000 activated with ETH and an incumbent grew with ZZZ. Returning to the original pool created two legs. The final check covered 4,094 LP allocation nodes and 65,000 NFT-currency pairs. | Active move, return and separate parked resume used 12,952,887, 10,633,724 and 10,547,815 padded gas of 24M. Entry used 26,207,331 and 11,614,728 of 32M. Parking used one funded and three reserved buckets. The first run stopped at local process verification. A separate incorrect parked enum assertion was fixed. Synthetic depth and time only. Verify actual proposals, changing conditions, fees and finality. |
| P12 | [RC1 contract recipients](docs/OPERATOR_MANUAL.md#resolve-a-deferred-contract-payment) paid two of 32 IDs at 180,000 gas per payment. Thirty pairs remained fully backed. One costly retry deferred again. Owner fallback and payment after transfer settled two, leaving 28 selected unpaid. | A separate reverted simulation with 500,000 per payment reached 29 costly receivers. The refusing owner used its fallback. No policy change. Check actual owners, escrow capabilities, callbacks and unpaid balances before retry. [Continuation](docs/HOLDER_COLLECTIVE_EXIT.md#settle-a-mixed-receiver-batch) settled those 28 under the original policy with owner action. |
| P08, P09, P14, P15 | [RC1 contract claims](docs/CLAIM_PLANNING.md#check-contract-wallet-outcomes) rolled back four entries on either native rejection or mid-call transfer. A 32-entry selection settled and a four-entry repeat paid zero. Separate token-only and new-owner native claims passed. [Delegated checkout](evidence/popl-offline-20261231/VAULT_RC_CUTOVER.json) rolled back the NFT receiver and creator payment failures independently before the same Merkle proof succeeded with both callbacks. | Synthetic wallet and 250 bps sale fee. Direct Vault mint refused. Controlled call frames do not qualify wallet gas, provider fees or genuine OpenSea checkout. |
| P01, P22 | [RC1 construction and setup evidence](evidence/popl-offline-20261231/VAULT_RC_SETUP.json) matched the optimized Vault's 25,174 bytes of initcode to a 23,810-byte body with 28 immutable words. The companion checked 25 direct and 14 nested records and 19 bindings. Four constructor and four independent review refusals passed. | Simulated constructor call with 38 prior outputs reused. A compatible alternate budget passed construction but failed address and body checks. Real creation, receipts and gas remain open. |
| P11, P14, P22 | [Unsigned setup](rehearsal/popl-offline/rc_preseal.py) compared 12 families and 39 projected instances with artwork supplied at construction (24 calls) or set once with an optional royalty balance-read change (26 calls). Cast matched 26 distinct encodings. Sixteen inconsistent inputs were refused. | The original local file publication failed before producing a plan. Fresh outputs used the original pinned planner. Preserve exact proof bytes even for identical Merkle roots. All 20 groups of live checks, permission history and real checkout remain open. |
| P07, P11, P12 | [Governance wallet move](docs/OPERATOR_MANUAL.md#move-an-existing-bucket-to-a-different-pool) preserved both legs, ownership, rewards, shares and the old pool after a late failure with 999 active NFTs. The outer wallet consumed its nonce. Reuse failed. An earlier proposal remained executable after a swap on a discarded branch. The refreshed move reconciled. | Synthetic wallet and changed pool price. The 99% raw liquidity floor applied only to the fixture. Verify the actual wallet's inner outcome, cancellation and fees separately. |
| P09 | [Royalty backing and delivery](docs/OPERATOR_MANUAL.md#separate-missing-royalty-backing-from-new-income) covered an 11-unit deficit, partial and exact restoration, separate false delivery, a healthy payout, transfer and two stale-owner refusals. Each recovered currency settled 1,000 current-owner claims. Both balances reached zero and repeats paid zero. | The first harness used an ambiguous overloaded selector. The corrected harness used the exact signature. Synthetic faults and restored tokens only. A real deficit requires separate restoration and a failed transfer path may remain unusable. |
| P11, P22 | [RC1 unsealed pauses](evidence/popl-offline-20261231/VAULT_RC_INTERRUPTION.json) checked distinct bootstrap, governance, guardian and keeper callers. Neither switch started paused. Only bootstrap could set the mint flag. With both set, the original deadline call produced end 399 and opening 3,999 at synthetic time 50. No mints and the same 17 uncredited wei. | Three projected runtimes and synthetic storage. Before any seal decision verify the actual caller, both independent reads, deadline and complete history. The planner excludes these two writes. |
| P11, P14, P22 | [Direct setup receipt check](rehearsal/popl-offline/rc_setup.py) matched two synthetic sequences with 26 and 28 setup receipts, including both pauses. All 54 shorter prefixes stayed incomplete. The final checker refused 29 inconsistent captures. CLI exits 0, 2 and 1 distinguished completion, interruption and a reverted creator-payout update. | Each capture starts with the last binding. Compared 21 local event signatures and topic counts with the compiler. Selected event fields only. Synthetic envelopes do not prove execution, finality, authorization, schema 4 or launch approval. |
| P14 | [Sale evidence](evidence/popl-offline-20261231/VAULT_RC_INTERRUPTION.json) verified the original bytes, detected file ordering drift and distinguished two changed reviews. A one-second PUBLIC extension kept the same root. Removing an allowlisted address changed the root. Seven invalid inputs refused. | Two synthetic artifacts and a pinned local producer. Retain the original SHA-256. Actual platform and recipient evidence remain open. |
| P13 | [RC1 escrow](docs/HOLDER_PREFLIGHT.md#escrow-deposit-records-and-approvals) exported 72,104 rows, imported the NFT header and two IDs and aborted before funding. Successor ownership matched without creating a beneficiary record. Source token approval could outlive an operator revocation. A delegate could transfer on the paused source after abort. Revocation and escrow withdrawal on a separate branch led to four beneficiary payouts. | One callback-based test escrow. An existing successor grant survived import. The cancelled importer retained an owner read. Check actual owners, authority history and canonical state. This case does not cover funding or commitment. |
| P13 | [Transfer permissions](evidence/popl-offline-20261231/VAULT_RC_OPERATIONS.json) checked 26 reads and the approval event against compiled RC1 ABIs. Ten new methods covered partial and complete imports, abort phases, missing slices, conflicting logs, block changes and 1,000 NFTs across three owners. A separate injected HTTP test covered 1,000 distinct owners and 1,010 operator pairs in 67 pages. | Corrected the separate test's nested owner lookup and repeated only that method. No actual provider, complete archive or real escrow clearance. The source and destination may receive new approvals after a scan. |
| P07 | [Interrupted entry](evidence/popl-offline-20261231/VAULT_RC_OPERATIONS.json) grew from 999 to 1,000 active NFTs with both LP legs open. Two exact ZZZ approvals and 12 rejected calls preceded final activation and growth with zero allowance left. A pause alone retained validity on a discarded branch. Reverting policy values did not restore an old fingerprint. | Initial inherited allowance refused, then explicitly revoked in scratch state. Checked 999 incumbent positions and sampled fees. Internal frames 21,587,859 and 9,590,270 gas exclude provider estimation and fees. No ETH input or market qualification in this run. |
| P16 | [RC1 delivery](evidence/popl-offline-20261231/VAULT_RC_OPERATIONS.json) matched both synthetic setup paths to the reviewed local CAR, 2,168 SVG pairs, 600/300/100 assignments and 4,000 evolution paths. Eleven controls refused divergent inputs. | One shared content check and full setter CLI. Reused the original CAR audit. LP exited and unavailable use activated art. No live rendering, gateway, independent content approval or platform proof. |
| P20 | [RC1 keeper restore](evidence/popl-offline-20261231/VAULT_RC_OPERATIONS.json) rejected the prior Vault pin despite matching addresses and 38 keeper files. A matching scratch restore retained nonce 8 through a receipt reorg and settled it once across UTC midnight. Reload found nonce 9 and required a healthy read. Seven original files stayed unchanged. | Synthetic Windows reads only. Preserved fixture refusals for missing interval, stale head and missing chain ID. No signer, Ubuntu adoption, resend or cross-host recovery. |
| P07 | [RC1 ETH](evidence/popl-offline-20261231/VAULT_RC_TRANSITIONS.json) exercised two positions and 999 incumbents. Small intervening trades invalidated both original liquidity floors. The final activation accepted 0.05 ETH and growth by the new owner accepted 0.0025 ETH at synthetic prices. All 13 negative calls rolled back. The main grew and the residual liquidity and adjustment clock stayed intact. | Internal frames 21,408,342 and 9,443,664 gas. No provider estimates, production pricing, signed wallet, paid gas or budget admission. |
| P08 | [RC1 harvest](evidence/popl-offline-20261231/VAULT_RC_TRANSITIONS.json) compared both legs' v4 fee growth with 38,551,850,540,707,408,196 raw ZZZ units and 27,220,699,120,290,295 wei collected. Verified the 80/10/5/5 split with prior carry and 1,000 NFT liabilities twice. A transfer during pause left only the new owner able to claim. Repeat collection returned zero. | Final split remainders 11 raw ZZZ units and 19 wei. 999 activated, one dormant. Direct ZZZ recovery and ETH claim are separate from conversion. Two earlier synthetic trade setup failures retained. |
| P11 | [RC1 turnover](evidence/popl-offline-20261231/VAULT_RC_TRANSITIONS.json) checked 15 refusals and preserved all 1,000 NFT records and backing. Earlier acceptance calldata worked again after renomination. Old cancellation calldata could clear a different nominee. An old preparation notice hash was refused. Revoking a keeper grant left other powers independent. | Discarded synthetic branches. No replay of mined transactions, real signatures or wallet nonce proof. Check the actual queue before another nomination. |
| P11 | [Sealed authority comparison](docs/OPERATOR_MANUAL.md#compare-governance-and-role-history) matched 19 reads and nine event definitions to the RC1 ABI. Thirteen distinct injected methods passed across targeted runs. They include cancellation, grants reversed before the final anchor, missing logs, receipt errors, anchor change, read limits and output preservation. | Corrected CLI fixture arguments and verified Windows exclusive output without hard links. Requires independent starting rosters, endpoints and wallet checks. No live grant proof. |
| P08 | [RC1 LP conversion](evidence/popl-offline-20261231/VAULT_RC_REWARDS.json) checked five refusals. During a route pause one NFT took 937,580,789,363,158 raw ZZZ. The old four-ID minimum failed. Three remaining IDs converted at 3,152,424,169,100 wei above the fresh 1% floor. The new owner of a transferred NFT received its ETH. | Both positions existed. The funding trade used only the main. Two royalty assets were sampled unchanged. No live venue, gas or automation proof. |
| P08, P10 | [RC1 compound](evidence/popl-offline-20261231/VAULT_RC_REWARDS.json) collected twice, recorded 650,786,302,260 new raw ZZZ reserve units and rejected seven invalid calls. Both LP scenarios reconciled the funded ETH and ZZZ obligations against 1,000 IDs. | First timing fixture was already due. The retry one second before the next deadline failed as intended. A local harness variable shadows another. No scheduler or provider qualification. |
| P09 | [Empty opening](evidence/popl-offline-20261231/VAULT_RC_REWARDS.json) used 20 public mints. The first activation exactly at cutoff inherited nothing. Recovery covered token failure, partial allocation, a new member, a contribution stop and six refusals. Three NFTs across two owners received all 27 wei and 24 raw token units. | No real marketplace, production token or resumption of disabled contributions. Governance still decides how to allocate unassigned receipts. |
| P09 | [Read-only currency checker](scripts/reconcile-royalties.py) passed nine focused methods. [RC1 getter replay](evidence/popl-offline-20261231/VAULT_RC_REWARDS.json) checked 37 ABI signatures, 805 distinct calls and seven pages across 65 currencies at 999 activations. Opening funds were outstanding in all 65. | First harness expected a direct read failure. Only the ledger read failed at index 18. Corrected the caller check. Headers and transport were synthetic. Eight watched tokens tested separately. No automatic discovery, authorization or provider proof. |
| P08 | [Liquid LP checker](scripts/reconcile-lp-reserves.py) compared individual, collective and direct liabilities, compound, buyback, dust, idle and unpaid principal. Eight distinct focused methods covered four buckets, four exit phases, matching pins, deficits and interrupted reads. [RC1 capture](evidence/popl-offline-20261231/VAULT_RC_SETTLEMENT.json) identified excesses of 23 wei and 17 raw ZZZ in separate contracts. | Seven initial methods and four after diagnostic changes overlap. Reused the 72 captured responses for the diagnostic revision. The local harness retained two shadow warnings. No live RPC or per-NFT payment proof from this checker. |
| P08, P11 | [RC1 buyback](evidence/popl-offline-20261231/VAULT_RC_SETTLEMENT.json) checked 12 execution and four policy refusals. Direct and purchased ZZZ reduced supply by exactly 19,773,765,105,507,650,737 units. Both positions and 1,000 holder records remained intact. The next harvest added 17,708,534,211 wei of buyback funding. | Initial smaller case passed. Two expanded harness builds hit stack limits before splitting test helpers. No actual ZZZ issuer, market, gas or service proof. |
| P09, P12 | [RC1 terminal exit](docs/HOLDER_COLLECTIVE_EXIT.md#verify-post-exit-entitlements) paid 999 active NFTs in 32 batches. A dormant NFT received nothing. All four selected reward balances per eligible NFT settled after 30 simulated days, including new royalties. Nine invalid calls reverted. | Initial wrapper timeout and compiler stack failure resolved by grouping test bookkeeping. Each actual claim stayed separate. One funded bucket, two physical positions, synthetic assets. |
| P14 | [RC1 PUBLIC](docs/OPENSEA_MINT.md#public-fee-recipient-recovery) checked seven refusals, one fee-recipient rotation and five successful mints including the exact last second. Creator and both fee payments equalled gross proceeds. | Synthetic 1,000 bps fee only. Real OpenSea integration, fees and presales remain open. |
| P10 | [RC1 guarded adjustments](evidence/popl-offline-20261231/VAULT_RC_CONTINUITY.json) merged two positions into one and restored two after a market move. Four refusals included a retry at 43,199 seconds. All 999 active NFTs and one dormant NFT kept their ownership and shares. Both currency liabilities reconciled. | Pending governance geometry changes with simulated waits. Ordinary price triggers, real keeper timing, gas estimates and market capacity are separate. |
| P14 / P15 | [RC1 presales](docs/OPENSEA_MINT.md#recover-a-changed-merkle-root) checked 7 mints and 11 refusals at 20/500/480. Five paid mints settled 0.24375 ETH to creator and 0.00625 ETH in trial fees. A separate 996/3/1 boundary case retained 995 TEAM slots after 5 mints and 2 refusals. | Synthetic roots, payer and 250 bps fee. No production terms, live checkout, full campaign or platform acceptance. |
| P15 / P16 | [RC1 lifecycle](docs/NFT_METADATA.md#read-the-fixed-artwork-lifecycle) decoded 15 metadata responses across three ordinals, covered stale prices and transfer, checked 1,000 allocation event IDs across 32 batches and followed one payout through LP exit with royalty weight preserved. | Controlled tier thresholds. No marketplace refresh, hosted asset availability or production gas claim. |
| P17 / P18 | [RC1 recovery](docs/HISTORY_RECOVERY.md#verify-the-separate-v12-runtime-catalogue) compared four complete wallet summaries and 68 earnings pages across 1,000 NFTs and 66 descriptors before and after restoring the same block 99 state. The new block 21 checkpoint precedes the tip by 92,494 seconds. Each location-specific configuration identity was verified separately. | Synthetic history, RPC and helper responses with the RC1 Vault runtime supplied for identity. The first Windows atomic file creation was denied. A fresh directory succeeded with the protection retained. No real-provider timing, canonical history or off-host qualification. |
| P18 | [Offline restore review](scripts/review-history-restore.py) passed seven focused methods. The CLI accepted the intact restore with 93 runtime addresses and refused a receiptless archive, an incorrect Vault code hash and a one-byte change in a copied body. | Requires trusted digests, the separate catalogue and frozen restored files. No service adoption or release approval. |
| P03 / P07 | [RC1 activation and growth](evidence/popl-offline-20261231/VAULT_RC_SAFETY.json) on two positions from 999 active NFTs. ETH and ZZZ independently activated NFT 1,000 then grew it. Checked 64 feed failures, four below-minimum refusals and four expired requests. Recovery preserved incumbents and the residual, with exact wallet settlement. The original unexpired request worked again in discarded simulations. | Controlled feeds and ledger checks only. The 32M call allowance does not establish a padded cold estimate or actual fees. |
| P10 | [RC1 rising and falling ZZZ](docs/LP_EXECUTION_POLICY.md#ordinary-adjustment-at-the-threshold) exercised 84.99% and 85.01% of the actual distance, 300/301-second gaps, 599/600-second maturity, disagreement during the delay and fresh execution after 300 seconds of waiting. Five refusals per direction. Both runs reconciled all 1,000 NFT records and both funded currencies. | The original harness literal and two simulated clock failures remain recorded. Corrected the harness only. No live market, continuous observation or real scheduler proof. |
| P11 | [Wallet queue checker](scripts/review-authority-queue.py) passed eight focused methods. [RC1 ABI exercise](rehearsal/popl-offline/rc_queue.py) matched nine direct selectors, identified seven competing operations at one wallet nonce and stopped with exit 2 on a seven-wallet synthetic inventory. | No real queue, signatures, signer control or cancellation. The operator must verify wallet coverage, inner execution and current state. |
| P01 / P02 / P23 | [RC1 Git review](evidence/popl-offline-20261231/VAULT_RC_REPRODUCTION.json) passed seven new focused checks. Windows checkout mismatches fell from 139 to zero across 313 files. Temporary AAA index, website index and 39 installed dependencies reproduced 2,465 files. | Captured compiler output reused. At that point AAA `afa3c9c6` and its index lacked five of 249 candidate inputs. All 2,179 website inputs matched. No publication or approval. |
| P01 / P02 / P23 | [Published Vault RC1](evidence/popl-offline-20261231/VAULT_RC_PUBLICATION.json) matched all 249 AAA inputs, 2,179 website inputs, 39 dependency files and 2,465 assembled files. Both clones stayed clean. The staged and committed Python import checks agreed on 645 files. | Reused compiler output. The original manifest, operating profiles and services remain unchanged. No new compile, provider or market qualification, deployment, sealing or approval. |
| P06 / P07 | [RC1 cold entry](evidence/popl-offline-20261231/VAULT_RC_COLD.json) at 999→1,000 active NFTs used 27,265,869 gas padded for ETH activation and 12,865,924 padded for post-transfer ZZZ growth. Both matched independent shares and net value. | Synthetic two-leg state, exact minimum LP, plus-one rollback, separate approval. No actual provider qualification. |
| P06 / P12 | [RC1 cold payouts](rehearsal/popl-offline/rc_cold_payout.py) paid zero at raw or padded estimates. At 24M the same 32 IDs paid 32 before transfer and two after. Retrying the 30 incompatible contracts deferred all. | The [nine management checks](rehearsal/popl-offline/rc_cold_payout_review.py) used captured counts and synthetic fee controls. No receiver allowance change. |
| P12 | [Final wallet draft](docs/OPERATOR_MANUAL.md#compare-the-final-payout-draft) passed eight focused methods on whole and split [planner outputs](rehearsal/popl-offline/rc_payout_draft.py). Verified exact call, explicit budget, fee limits, reviewed nonce and expiry. | Standalone offline tool, direct governance only. Synthetic RPC, no signature, nonce reservation, inclusion guarantee or change to published RC1. |
| P06 · P07 · P10 | [RC1 recovery and gas](evidence/popl-offline-20261231/VAULT_RC_RECOVERY_GAS.json) checked nonzero ZZZ replacement, single-unit surplus, revocation and ownership returning before expiry. Keeper replacements needed 12,581,359 and 11,350,954 padded gas. All 1,000 records and 4,094 LP nodes matched. | Synthetic direct envelopes, a deliberate mode change, controlled waits and trades. No live keeper, wallet, price or complete fee acceptance. |
| P12 · P19 | [Post-payment ClaimRouter](rehearsal/popl-offline/rc_exit_claims.py) settled 32 entries at 6,055,491 padded gas. Replanning 28 + 4 after a transfer and 31 + 1 after token recovery reached identical final books. | Nine principal pairs settled, further distributions pending. Explicit LP ZZZ source recovery included. No live token or browser proof. |
| P11 | [Wallet receipt comparison](scripts/check-authority-receipts.py) passed 13 focused methods and three standalone CLI outcomes. Includes competing pending calls, retired wallets, missing nonce history, a quiet cancellation interval and reordered authority transactions. | Offline evidence consistency only. A matching self-transfer cannot certify other saved approvals, control of the signer or the authenticity of the underlying chain. |
| P02 · P23 | [RC1 fresh compiler and recheck](evidence/popl-offline-20261231/VAULT_RC_STRESS.json) matched both recorded Git object maps, the compiler input and output and every assembled byte. Refused the wrong compiler, a different main commit, reused output, changed catalogue, incomplete output and invalid verify options. | Same host and compiler. No current remote-head claim, relocation, launch or independent approval. |
| P03 · P06 · P07 | [Two interrupted contributions](rehearsal/popl-offline/rc_entry_stress.py) had six expected refusals. The final activation and growth reconciled marginal NAV, shares, cohort weights and 999 incumbent NFT records. | One fixed block. Earlier harness assumptions about trade direction and a shared fixture actor were corrected and retained in the receipt. |
| P06 · P07 · P08 · P10 | [Seven adjustments](rehearsal/popl-offline/rc_stress.py) across 304,640 seconds of simulated time, 10 fills, 13 position IDs, 19 expected refusals and all 4,094 LP allocation nodes. Both assets reconciled through the fee split and dust carry. | Two synthetic owners, 999 active NFTs, feeds following spot and predetermined delays. Separate from the entry branch. Require real depth, prices, execution costs and service timing. |
| P20 | [Four interrupted settlements](rehearsal/popl-offline/rc_interrupt.py) charged once each. [Restart continuation](rehearsal/popl-offline/rc_observation_restart.py) reached a fresh observation request after a reset receipt and an empty read. | Synthetic RPC and storage faults with fresh keeper instances. No live reset log, crash durability, multi-host fencing or service adoption proof. |
| P06 · P07 · P08 · P10 | [Joined RC1 path](rehearsal/popl-offline/rc_joined.py) linked a late activation, five increases, nine trades and three replacements. Both pending mode quotes changed after growth. An increase 240 seconds into ordinary confirmation kept valid samples. All nine excessive minima reverted. | Controlled prices following spot, two synthetic owners and scripted waits. Qualify actual ordering, depth and provider fees separately. |
| P08 · P12 | [Direct prefunding](rehearsal/popl-offline/rc_surplus.py) preserved clean fee and compound balances. Both excessive close floors reverted. All 999 active payouts followed the correct owner, including a transfer after allocation. Final dust credited the individual tree. | One fixed block, synthetic ETH balances and simulated ZZZ transfers. Reviewed distribution allowance, no live recipient or fee approval. |
| P11 | [Authority continuity](scripts/check-authority-continuity.py) passed eight new methods with clean, blocked and invalid CLI outcomes. A reinstated retired keeper can evade separate comparisons. The new warning spans two adjacent periods. | Independently verify captures, older grants, delegation, signatures and real finality. No role changes. |
| P14 · P15 · Q05 | [Sale changes](rehearsal/popl-offline/rc_mint_changes.py) exercised creator turnover, changed price and fee, recipient failures and a 173-second extension. The [offline checker](rehearsal/popl-offline/rc_mint_settlement.py) matched 52 recorded logs, six checkouts and eight original IDs. [33 refusal checks](rehearsal/popl-offline/rc_mint_settlement_checks.py) include a stale fee split, reverted leg, receipt mismatch and wrong artwork. | Synthetic RPC envelopes. A [separate PUBLIC call trace](rehearsal/popl-offline/rc_sale_trace.py) checked direct payments only. Real checkout, accepted terms, buyer wallets, fees, delivery and finality remain open. |
| P01 · P06 · P07 · P22 | [Ten RC1 policy edits](rehearsal/popl-offline/rc_policy_changes.py) checked equality and one USD18 unit below the threshold with two physical positions. ZZZ activation and ETH growth used 27,623,810 and 11,608,290 padded gas respectively. The exact allowance survived rejected calls and was consumed once. | Synthetic 999 to 1,000 active NFTs at one timestamp. Check real governance execution, competing transactions, live prices and full fees separately. |
| P06 · P09 · Q03 | [Two royalty outages](rehearsal/popl-offline/rc_royalty_transfer.py) during activation kept the opening cohort intact at 27,005,352 padded gas. Seven selected claims, four transfers and a rolled-back batch left 2,996 and 4,494 raw units owed and backed. [Combined evidence](evidence/popl-offline-20261231/VAULT_RC_SALE_LIFECYCLE.json) includes the gas and rights checks. | Synthetic currencies at a fixed timestamp. Real token behavior, live provider, longer operation and complete costs remain open. |
| P05 · P11 · P12 | [Receipt-pinned pairs](evidence/popl-offline-20261231/VAULT_RC_ADJACENT_BLOCKS.json) used the heights and times of Robinhood blocks 151,622,602–603 with synthetic transactions and state. Each pair checked both 1,000-row ledgers in 64 pages. Three distinct results covered 32 unattempted, 2 paid with 30 deferred, and all 32 paid. Seventeen capture faults and eight file or review controls held. | A real Safe, actual deployment reads and independent events, finality, age budget, provider and fee acceptance remain open. |
| P18 | [History controls](evidence/popl-offline-20261231/VAULT_RC_ADJACENT_BLOCKS.json) covered 36 raw reads across 12 heights. The separate audit caught an interior timestamp drift and two missing events. Eleven CLI cases used 113 loopback requests. | Synthetic sources only. Require independent archive evidence, complete windows, matching checkpoints and live API checks. |
| P01 · P02 · P23 | [Clean unified RC1 reconstruction](evidence/popl-offline-20261231/VAULT_RC_UNIFIED_PUBLICATION.json) verified 249 AAA inputs, 39 dependencies, 2,179 website files and three separate public configuration and signer files. All 176 service files and the complete 2,466-file tree match. | Source and build verification only. The Windows checkout needed long paths enabled. Existing runtime, rollout, independent review and operating gates remain separate. |
| P01 · P02 · P20 · P22 | [Unified release](evidence/popl-offline-20261231/VAULT_RC_UNIFIED.json) reconstructed 2,466 files twice, with 2,458 unchanged from the keeper candidate. Reviewed 39 contract projections, 1,141 immutable substitutions and 26 backend and 22 keeper roles. Fourteen invalid release inputs and three inconsistent drafts were refused. | Reuses the exact prior keeper source proof. No rerun of unchanged compilation, Ubuntu or browser suites. No operational configuration or approval. See the separate publication check. |
| P17 · P18 | [Joined checkpoint, recovery and history](docs/OPERATOR_MANUAL.md#verify-unified-history-and-restoration) verified 46 catalogue targets including 12 price sources. The old pre-correction checkpoint was refused. At 86,400 and 86,401 seconds, 64 synthetic replies including 40 cards matched. A separate 16-block check detected two missing events among 64 and held a moving config. | Three synthetic wallets and loopback RPC only. Keep the initial fixture formatting and filesystem refusals. Real independence, history completeness and provider capacity remain open. |
| P12 | [Unified payout review](docs/OPERATOR_MANUAL.md#verify-a-safe-payout-with-unified-rc1) reconciled 1,000 ordinal records at each of two blocks in both simulations. One selection paid 32 and another paid 2 with 30 deferred. Standalone provenance, wrong build and extra files were refused. | Simulated RPC, Safe receipts and payouts only. Verify actual authority, live capture, contract receivers, gas, finality and unpaid rights. |
| P20 · P21 | [Integrated keeper and Ubuntu](evidence/popl-offline-20261231/VAULT_RC_GUARDED_KEEPER_UBUNTU.json) verified 2,466 files, refused 19 invalid builds or inputs and rejected three mismatched source checks. Twelve synthetic cases and a separate interrupted recovery passed. The first worker failed during fixture setup. The corrected repository import path reproduced the same Ubuntu payload apart from the fresh nonce. | Original reader retained. No actual provider, signing, journal migration, host replacement or adoption. |
| P20 · P21 | [Reset guard](evidence/popl-offline-20261231/VAULT_RC_ADJACENT_BLOCKS.json) held eight conflicting provider responses and accepted two healthy reads. Hourly harvest remained independently estimable. The [source builder](rehearsal/popl-complete/rc1_keeper_guard.py) verified the 38-file candidate twice and rejected 12 invalid cases. | The original release still admits the faulty read. Use the first guard as an intermediate build only. |
| P05 · P12 | [Robinhood height check](evidence/popl-offline-20261231/VAULT_RC_PRINCIPAL_REVIEW.json) at 151,529,973 returned Solidity NUMBER 26,761,722. [New operator package](rehearsal/popl-complete/rc1_principal.py) matched all 1,000 rows and both totals with 32 pages and six refusal cases. | Public RPC height sample only. [Local comparison](rehearsal/popl-offline/rc_principal_rollup.py) used a modeled ArbSys reply. No deployment, service adoption or production capacity proof. |
| P06 · P11 · P12 | [Safe wrapper](rehearsal/popl-offline/rc_safe_payout.py) tested two variants at the retained 24M ceiling. [Per-ID comparison](rehearsal/popl-offline/rc_safe_settlement.py) reused the same 28 traces with 25 additional holds. [Direct wallet capture](rehearsal/popl-offline/rc_final_payout.py) matched three examples and refused 42 discrepancies. | Projected blocks and receipts. Check actual owners, production wallet, signatures, fees, receiver behavior, canonical ancestry and all omitted or earlier operations. |
| P13 | [Holder evidence comparison](rehearsal/popl-offline/rc_holder_check.py) matched five sets and held 19, including an owner conflict, partial commit and late history start. Partial import remains reviewable before finishing abort. | Seven synthetic IDs and three repeated owners. No independent live logs, verified escrow delivery, funded cutover or real authority proof. |
| P11 | [Wallet control](rehearsal/popl-offline/rc_wallet_cancel.py) checked eight rollback branches and retained state at 1,000 NFTs. [Safe and SafeL2 1.4.1](rehearsal/popl-offline/rc_safe_cancel.py) checked six outcomes per proxy. Nonce consumption depends on how inner failure is handled. | Separate control and published bytecode models. In-memory approvals only. No live wallet, owner signature, guard or module qualification. |
| P16 | [Browser delivery](rehearsal/popl-offline/rc_market_delivery.mjs) replayed 2,000 URIs, 543 distinct artwork files and 1,086 decodes through fallback and recovery. [Display comparison](rehearsal/popl-offline/rc_market_observation_checks.py) matched 16 synthetic cases and held 24. | Local replay and synthetic GETs. Different lab root rejected. Anonymous catalogue reads returned HTTP 403. No real PoPL indexing, external gateway or refresh timing proof. |
| P20 · P21 | [Windows control](rehearsal/popl-offline/rc_keeper_isolated.py) and [fresh transfer](rehearsal/popl-offline/rc_keeper_posix.py) to an isolated [Ubuntu receiver](rehearsal/popl-offline/rc_keeper_posix_receive.py) verified the same 38 sources. Eight Linux workers checked lock exclusion, interruption, recovery, changed fee, sender, fork and restart. Nonce 8→9 and 3,200,000 wei charged once. | Separate synthetic sessions, fresh unsigned backup, simulated stop witness and no resubmission. [Pins and scope](evidence/popl-offline-20261231/VAULT_RC_CANCEL_DELIVERY_RECOVERY.json). No real signer, existing journal, provider or service adoption. |
| P06 · P19 | [One uninterrupted pass](evidence/popl-offline-20261231/VAULT_RC_SERVICE_CONTINUITY.json) used 10,616 of 13,000 local calls with 481 scalar comparisons. All seven drafts and seven synthetic receipts matched the earlier interrupted run. Two failures paid zero and 134 entries settled once. | Grouped getters in the fixture only. Peak padded estimate 7,290,057 of 12M. No live inclusion or provider capacity proof. |
| P16 | [Park and resume](rehearsal/popl-offline/rc_metadata_park.py) preserved all 1,000 holder records and decoded 2,000 metadata outputs. Neither operation automatically notified. Each explicit scan emitted 1,000 correct IDs in 20 batches. | Private RC1 allocation with two starting legs. Four invalid ranges and eight modified outputs refused. No cold gas, content hosting or marketplace proof. |
| P17 · P18 | [Corrected reader restore](rehearsal/popl-offline/rc_wallet_restore_review.py) matched three wallets at four heights, 24 pages and 80 cards, with a full day of history. All 248 database rows matched. Eleven adverse checks refused. | Catalogue and checkpoint verified independently. Only the reviewed configuration identity changed in response comparisons. Synthetic headers. No live or off-host proof. |
| P20 · P21 · Q06 | [Rotation checks](rehearsal/popl-offline/rc_keeper_rotation.py) preserved prior pending state during lost reads and reconciled three independent receipt orderings. Replacement spend started at zero and the reset remained due. | The original rehearsal and the later 16 comparison checks have distinct source pins. [Evidence](evidence/popl-offline-20261231/VAULT_RC_SERVICE_CONTINUITY.json) includes three additional CLI cases. Verify actual grants, sender fencing and provider agreement separately. |
| P06 · P19 | [Claim all continuation](rehearsal/popl-offline/rc_claim_flow.py) settled 134 entries once across five batches. Two failures paid zero. All 264 balances and 67 liabilities matched. Peak padded gas 7,290,057 of 12M. | Initial local request cap reached after six drafts. A new process verified the prefix and finished. Synthetic holders, JavaScript modules, projected calls and constructed receipts. No live wallet or finality proof. |
| P02 · P17 · P18 | [Corrected reader](rehearsal/popl-complete/rc1_reader.py) covered 34 original targets plus 12 source pins. [Mixed-owner accounting](rehearsal/popl-offline/rc_wallet_ledger.py) verified 18 active then exited NFTs, two dormant, six currencies, 24 pages, 80 cards, 3,336 components and the 86,400-second boundary. | Synthetic replies and three owners. The untouched RC1 catalogue omitted feed pins. A separately built reader uses clean test helpers. Missing prices, stale pages, wrong owners and expiry at 120 seconds were checked. No live throughput or adoption. |
| P20 · P21 | [Six interrupted cycles](rehearsal/popl-offline/rc_keeper_cycle.py) over 35 simulated days restored matching backups, charged six receipts once and left three incidents. [Continuation](rehearsal/popl-offline/rc_keeper_cycle_resume.py) verified a healthy empty read, fresh 240-second schedule and three recoveries. [Combined evidence](evidence/popl-offline-20261231/VAULT_RC_WALLET_AND_RESTART.json) retains original failures. | Windows, synthetic chain and modeled incidents, real loopback delivery. No signer, host loss, Ubuntu scheduler or production receiver proof. |
| P06 · P08 · P09 · P19 | [Contract-wallet claims](rehearsal/popl-offline/rc_mixed_batch.py) checked 65,000 opening rights. One caught failure paid zero. Successful groups of 31, 1, 16 and 16 consumed 11,461,253, 341,469, 7,916,084 and 7,244,868 padded gas by estimate. Eleven liabilities reconciled. The [receipt checker](rehearsal/popl-offline/rc_claim_receipt.py) separately matched 1 and 32 entries and identified changed amounts. | Synthetic forwarding wallet. Retain the 32-entry refusal at 12M. Group choices are fixture-specific. Constructed receipts do not verify a provider, signer or live wallet. |
| P12 · P08 · P09 | [Terminal exit](rehearsal/popl-offline/rc_exit_rights.py) settled 999 principal pairs over 32 pages plus one retry and one owner fallback. Day 35 matched 4,000 balances after transfers, a currency outage and a one-wei return. | One two-position bucket, one dormant NFT, selected payouts. No live receiver, cold gas or full currency coverage. |
| P20 · P21 | [Backup comparison](rehearsal/popl-offline/rc_keeper_continuity.py) held 16 of 19 pairs for review across 18 synthetic backups. [Alert comparison](rehearsal/popl-offline/rc_alert_reconcile.py) checked a lost response and one exact retry. [Five scoped records](evidence/popl-offline-20261231/VAULT_RC_ALERTS_AND_PAYOUTS.json) retain the fixture refusal and verification limits. | Stubbed chain reads and a loopback receiver. Off-host restore, independent completeness, lost-host fencing, authentication and live delivery remain open. |
| P17 · P18 | [Restored history](rehearsal/popl-offline/rc_history_reorg.py) removed three orphaned logs, recovered after interruption, rejected four inconsistent reads or extensions and checked the exact day boundary. [Combined evidence](evidence/popl-offline-20261231/VAULT_RC_INTERLEAVED.json) preserves the separate cases. | Six first-page wallet reads and three all-asset NFT reads. Synthetic headers and replies. No archive, timing, complete wallet or second-host acceptance. |
| P06 · P07 · P19 | [RC1 workload evidence](evidence/popl-offline-20261231/VAULT_RC_WORKLOAD.json) includes a ZZZ activation and ETH growth after trades. A separate [website and API journey](rehearsal/popl-offline/rc_entry_preview.py) accepted $100 ETH and $5 ZZZ inputs, rejected each minus one raw unit, and verified ownership, shares, LP and artwork after the exact approval and contribution. | New local estimates and projected results. The HTTP transport, public fees, browser signing and real operating wallets remain outside this check. |
| P08 · P20 | [Compound and harvest](rehearsal/popl-offline/rc_cold_compound.py) preserved the residual and both ranges. [LP conversion](rehearsal/popl-offline/rc_cold_conversion.py) rejected six calls including a stale minimum. Three IDs and a separate 32-ID subset fit 24M with padding. The [cost replay](docs/LP_ETH_SETTLEMENT.md#when-a-conversion-fits-the-gas-limit-but-costs-too-much) blocked each selection one wei per gas above its own threshold. | Same-timestamp contract checks and a separate synthetic dry scan. The dense 32-ID refusal still applies to that workload. Real sustained fees, monitoring and schedules require dedicated review. |
| P09 | [Opening recovery](rehearsal/popl-offline/rc_cold_ledger.py) preserved 999 incumbents across ETH and 64 tokens. Activation with one or 64 faulty token readers passed, followed by recovery and an old and new holder claim per branch. | Two synthetic owners and reversible reader faults. Complete opening comparison, selected payouts only. |
| P07 | [Independent share check](rehearsal/popl-offline/rc_share_nav.py) repriced both LP positions after each swap at 999→1,000 active NFTs and after transfer. Exact issuance matched. Unattributed 1 ETH and 100 ZZZ made no difference. | Two setup refusals preserved. Pre-swap quantities gave incorrect issuance in both cases. Synthetic ticks and prices only. |
| P12 | [RC1 deferred payout continuation](rehearsal/popl-offline/rc_settle_deferred.py) settled 1,000 allocations, 985 by governance and 15 by owners. Both liabilities reached zero. Checked LP and 65-currency royalty rights on the first 32. | 28 retries paid nothing. Fourteen needed a voluntary transfer and fourteen used owner fallback. Test-only shadowing warning. No payout policy change or evidence for incapable owners. |
| P10 | [Combined exposure](evidence/popl-offline-20261231/HOLDER_EXPOSURE.json) reconciled both owners on five snapshots across 1,000 active NFTs. All 20,000 personal and collective amounts matched independent integer calculations. At opening marks the trader’s 999 positions changed by −$13,240.61 and the entrant’s position by −$23.40 after contributions. The trader’s wallet plus NFT positions changed by −$329,548.04 after trading and approval gas. | The [attribution method](docs/LP_EXECUTION_POLICY.md#count-the-traders-own-nft-exposure) combines prior snapshots with 127 separate synthetic gas debits. No live loss, causal inference or manipulation resistance is established. Verify on independently priced market paths, real costs and other ownership mixes. |

### Clean assembly and economic boundaries

The following checks require neither a paid provider nor a launch pool.
They preserve the original release, limits and prior failures. All four
results are scoped to the offline inputs indicated.

| Packages | Verified result | Remaining gate |
| --- | --- | --- |
| P01 | [Release check](evidence/popl-offline-20261231/RELEASE.json) fixes the obsolete 172-file support assumption. The [verifier](rehearsal/popl-complete/clean.py) checks all 175 support files and the entire reference before building. Working inputs and a separate scratch index pair reproduced 2,464 files using the reviewed compiler output. [Eight focused checks](tests_python/test_popl_clean_release.py) passed. | The original indexes failed despite 610 files passing static imports. The paired follow-up below supersedes only that local mismatch. |
| P01 | [Actual index rebuild](evidence/popl-offline-20261231/STAGED.json) added five missing AAA inputs to the index and aligned 15 AAA and five website files. No unrelated index entries changed. All 25 exported files matched, static imports passed across 612 indexed Python sources, and the complete two-index rebuild reproduced every reviewed file with 39 pinned local dependencies. | The clean-checkout step below verifies the published attributes and assembly tool. Keep the prior refusal. |
| P01 | [Published checkout evidence](evidence/popl-offline-20261231/PUBLISHED.json) binds the two GitHub commits and trees to the verified release. Both clean checkouts matched all 243 AAA and 2,179 website inputs. All 39 dependency pins, both index digests and the 2,464-file output digest matched. The final index and commit passed static import checks over 626 Python files, including newly published companion checks. Both checkouts remained clean. | This used local Git object references, verified dependency files and previously reviewed compiler output. Keep separate compiler, configuration, independent review and launch gates. |
| P07, P19 | [Overlapping requests](evidence/popl-offline-20261231/ENTRY.json) started from 999 active of 1,000 NFTs, 66 assets and two positions. A transfer, changed then restored terms and competing ZZZ spending invalidated stale reviews. Fresh $100 activation and $5 and $8 growth fit 27,648,863 / 12,734,621 / 12,271,601 gas respectively with full 20% padding. Both independent branches ended with zero allowance. | The initial combined run exceeded the isolated call limit. The two branches used 6,729 and 8,631 calls under separate 13,000 limits. Synthetic scalar API and unsigned module checks leave actual wallet, latency and fee gates open. |
| P08 | [Buyback verification](evidence/popl-offline-20261231/BURN.json) covered both LP positions and 1,000 active NFTs. Direct and ETH-funded burns reduced synthetic ZZZ supply by 1,016,367,668,475,895,427 raw units in total. All 16 adverse cases rejected, including one unit above reserve and incomplete burns after swapping. | Verify actual token semantics, route depth, fees and keeper execution. Retain the original harness failure. |
| P09, P14 | [Royalty opening](evidence/popl-offline-20261231/OPENING.json) used a 20-mint sale with a revised final end. Three eligible NFTs shared the initial 13 wei and 17 token units. Activation exactly at the revised cutoff joined later receipts only. Nine claims settled 20 wei and 24 token units including transfer and recovery from an unreadable currency. | Actual OpenSea checkout, receipt delivery and real currency behavior remain separate. |

### Scheduler, payout and refresh recovery

The 31 December checks used isolated state or recorded inputs. No operator
journal, service, live transaction or public deployment was involved.
The two read-only recovery companions run from the trusted checkout.

| Package | What changed and what passed | Still open |
| --- | --- | --- |
| P10, P20 · Q06 [Keeper timing](evidence/v12-keeper-wakeup-20261231/RESULT.json) | With a renewal valid through second 610, an independent harvest review ran from 599 to 601. The prior scheduler woke at 661 and lost the sample. The new one woke at 602, repriced and retained the full jitter. Eight focused controls cover the unsigned loop, pending-first restart, frozen heads, crossed jitter, reset persistence and heartbeat reporting. | Simulated timing and RPC. Verify actual inclusion, provider support, scheduler, alerts and independent host recovery. A one-second wake does not extend the sample. |
| P12 [Direct payments](evidence/v12-keeper-wakeup-20261231/PAYOUT.json) | On `31cc730d…` a fresh local chain replayed six blocks across 1,000 positions. Three batches, one holder fallback and two transfers took paid count from 384 to 387. Both remaining balances matched 613 unpaid pairs, including one deferred twice. Each omitted direct call stopped review, even the silent success. Ten focused offline checks include reviewed reverts. | One node. Verify independent canonical sources, real receivers, actual fees and wallet execution. Unconfirmed or silent internal calls cannot be ruled out. |
| P16, P20 · Q05 [Refresh interruption](evidence/popl-integrity-20261230/WATCHER_RESTART.json) | At `bc1a9b27…` the recovery process stopped after event reads. A new process verified all 50 IDs without resending. Payment changed ordinal 435 by inclusion and 484 afterward. Only 484 needed another scan. Seven separate offline controls on `31cc730d…` include expiry, runtime and fingerprint checks, reorgs and existing output. | Use the original release for recovery. No operational watcher checkpoint, real content delivery, OpenSea pickup or host-loss proof. |

[Keeper procedure](docs/OPERATOR_MANUAL.md#check-observation-gas-across-a-timing-boundary) ·
[Payout captures](docs/OPERATOR_MANUAL.md#check-for-omitted-direct-payouts) ·
[Refresh archive](docs/OPERATOR_MANUAL.md#preserve-and-recover-an-interrupted-refresh).
The new assembly matched 101 compiler sources, 175 support files including
38 keeper sources, 11 website files and 2,168 images. Earlier live timings
retain their original scopes. No service adoption or signing approval.

### Automatic observation gas review

P10 / P20 · Q06. The [paid failure](evidence/popl-integrity-20261230/MARKET_COST.json)
remains the earlier negative control. The [new local rehearsal](evidence/v12-keeper-maturity-20261231/RESULT.json)
used the unsigned keeper on the populated guarded graph. The old services,
journals, checkpoints and historical captures keep their original identities.

| Check | Result |
| --- | --- |
| Scheduling | With observations at 0, 240 and 480 seconds, the 599-second wake skipped the cheap estimate. At 600 the keeper priced the mature branch. A separate local fixture confirmed one observation at 601 with unchanged first sample and identity. |
| Gas | 1,121,849 estimated, 1,402,312 padded, 1,119,049 used. Retained 24M, full 25% padding, price, transaction and daily limits. |
| Faults and continuity | Twelve distinct focused cases across development cover early renewal, exact expiry, cooldown, preserved jitter, changed sample and market, canonicality, outage, pending work and the exact gas ceiling. No unchanged suite was repeated. |
| Source checks | The [38-file keeper](evidence/v12-keeper-maturity-20261231/INDEX.json) changes monitor and health only. Verified the new 175-file support assembly, 101 contract sources, 11 website files and 2,168 images. Rebuilt mixed and concurrent browser inputs and the provider screen offline. Capacity checks reconstruct prior source scope. No new browser load or provider result. |

[Runbook](docs/OPERATOR_MANUAL.md#check-observation-gas-across-a-timing-boundary) ·
[Rehearsal](docs/KEEPER_REHEARSALS.md#check-an-observation-at-confirmation-maturity).
A sample expiring exactly at maturity has no inclusion margin. A later
confirmation must restart. Before adoption qualify the actual scheduler,
canonical pinned calls and explicit-height estimates, sustained timing,
receipt and reset recovery on the new Ubuntu release and independent review.
The source remains unsigned. No public transaction, service change or deployment.

### Construction, wallet cost and refresh checks

All results below are isolated or offline. Use the same reviewed PoPL source
and private fixtures. The new comparison tools are separate read-only companions.
The release, contracts, gas budgets, balances, journals and running services are unchanged.

| Scope and evidence | Result | Remaining acceptance |
| --- | --- | --- |
| P05, P22 · Q04 [Constructor inputs](evidence/popl-integrity-20261230/CONSTRUCTION.json) | [Synthetic comparison](rehearsal/popl-integrity/construction_review.py) joined 44 ordered records, 19 Access events, 25 direct and 14 nested creations, 19 bindings and all 39 guarded runtime outputs. Eighteen controls refused, including different original governance with identical code. | Prior Q03 frame shapes and ABI slots plus guarded runtime bytes with synthetic envelopes and observer fields. No fresh CREATE execution, signed records, actual authority proof or independent chain confirmation. |
| P06, P08, P09 · Q03 [Contract wallet](evidence/popl-integrity-20261230/WALLET_CLAIM.json) | On a 1,000-active-NFT two-position cut, both LP assets and 65,000 NFT/royalty balances reconciled before and after recovery. One 32-entry claim across eight NFTs settled once. Three inner failures preserved rights. With one token failing, 24 paid. After transfer, seven and one paid their respective owners. | 5,156,866 mixed VM gas delta is a harness measurement. Verify actual outer wallet, approvals, transaction estimates and complete fees. |
| P10 [Separate gas payers](evidence/popl-integrity-20261230/MARKET_COST.json) | Four timed replacements and 127 local operations matched 24 earlier accounting cuts. Keeper spent 0.059314575 ETH at 1 gwei. Trader approval and trading consumed 1,189,553 gas. Separate fixture feed writes used 4,467,744. Setup excluded. | [Common-price comparison](docs/LP_EXECUTION_POLICY.md#separate-gas-from-holder-value) retains the prior adverse holder result. [Combined exposure](#published-compiler-and-holder-checks) now covers the original synthetic holder split. Actual prices, fees and ordering remain open. |
| P10, P20 · Q06 [Timing check](evidence/popl-integrity-20261230/OBSERVATION_WINDOW.json) | Estimating at +599 then including at +600 used all 1,056,627 padded gas with status zero. Prior +480 sample still yielded ready. A separate +601 control used 1,119,049 of 1,402,312. Five focused checks passed against the unsigned review producer with synthetic RPC replies. | The initial [operator diagnostic](docs/OPERATOR_MANUAL.md#check-observation-gas-across-a-timing-boundary) now has a [separate automatic follow-up](#automatic-observation-gas-review). Confirm actual scheduling and failure recovery before adoption. |
| P16, P20 · Q05 [Refresh interruption](evidence/popl-integrity-20261230/WATCHER.json) | One direct call used 338,717 receipt gas and emitted 50 exact IDs for ordinals 385–434. Only 385 changed after an intervening principal payment. A restarted synthetic observer reconciled the saved request without resending. Seven inconsistent captures refused. | Preserve the earlier TCP refusal. Verify the production watcher, durable restart, provider, content and actual marketplace pickup separately. |

### Operator turnover and sale limits

31 December. Only the two operator support files in [the assembly](docs/DEPLOYMENT_PREPARATION.md#fixed-artwork-release-candidate)
changed relative to `6f571e6d…`. Fresh `f4d577c2…` matched all 175 support
files, 101 contract inputs, 38 keeper files, 11 website files and 2,168
images. The new operator tooling is local. This does not publish, authorize
or adopt a release. Preserve the earlier fixtures and evidence separately.

| Package | What the isolated checks established | Still required |
| --- | --- | --- |
| P11 / Q04 [Authority](evidence/popl-integrity-20261230/TURNOVER.json) | With one unavailable signer, a synthetic two-of-three wallet recovered after a failed inner acceptance consumed a nonce. Preparation blocked revocation and acceptance. Cancelling the exact notice kept the protocol paused. Old grants needed explicit revocation. A mint nominee could accept first, leaving a changed recipient even after successful cancellation. Verified 1,000 active NFTs, both LP positions and unchanged native balances. | Rehearse the chosen wallet's actual signatures, nonce behavior and recovery. Independently confirm grants, policy revisions and recipient after each action. |
| P12 / Q03 [Receiver gas](evidence/popl-integrity-20261230/WRAPPER.json) | On the 384-paid cut, 30 of 32 paid immediately through the synthetic wallet. Both pairs owed to one expensive receiver stayed backed. One recovered through owner fallback and one after a transfer. Repeat paid zero. Compared all 1,000 rows and checked LP and ETH royalty rights for those 32. The 500,000 gas receiver control was isolated. The policy stayed at 180,000. | Check actual receivers, wrapper and fees. A receiver that cannot accept funds or exercise owner rights can remain owed. |
| P12 [Direct receipts](evidence/popl-integrity-20261230/RECEIPT_TURNOVER.json) | A separate fresh loopback chain used the 384-paid cut. A prior governance payout, a holder-directed fallback and a new governor payout reconciled out of order. An already paid NFT transferred. The new batch skipped both paid IDs. All 1,000 rows and both balances matched, with 387 paid and 613 owed. Eight focused Python checks covered receipt and inventory changes. | Check archive capacity and actual transaction envelopes. The tool rejects missing events inside known unpaid runs. It cannot discover omitted sends. The initial local sandbox refused a TCP ownership query. The successful run verified its isolated child. |
| P14 / Q05 [Campaigns](evidence/popl-integrity-20261230/SALE_LIMITS.json) | At the original Entry assembly, 20/500/480 sold out. 13/400/580 stopped at 993, reserving seven TEAM slots. Each campaign had 980 paid mints at 0.05 ETH, 49 ETH gross, 1.225 ETH synthetic fee and 47.775 ETH proceeds. Competing final buyers, transfer and payment refusal preserved counts and balances. | Actual OpenSea publication, proof delivery, checkout, fee and recipient evidence remain required. These runs cannot establish platform support. |

To reproduce, use the [guarded graph inputs](docs/ROBINHOOD_GAS.md#reproduce-the-populated-graph)
and a new private output directory per check. The original snapshots stay
private. Use the exact input digests from the four linked records. The
[handover](rehearsal/popl-integrity/turnover.py), [receiver](rehearsal/popl-integrity/wrapper_exit.py)
and [sale](rehearsal/popl-integrity/sale_capacity.py) checks run in offline
Forge. Use the original `6f571e6d…` assembly for the sale. For [direct
receipts](rehearsal/popl-integrity/receipt_turnover.py), pass the new
`f4d577c2…` assembly **last**. Use only its fresh loopback child and
synthetic 384-paid cut. No existing chain or journal is an input.

~~~powershell
python -I -B rehearsal/popl-integrity/receipt_turnover.py --cache $Q03 --population $GuardedPopulation --dense $DenseFixture --anvil $PinnedAnvil --output $FreshOutput $NewAssembly
~~~

### HTTPS wallet qualification

[Machine summary](evidence/popl-ingress-20261230/INDEX.json) ·
[Ubuntu receipts](evidence/popl-ingress-20261230/RUNS.json) ·
[Operator procedure](docs/OPERATOR_MANUAL.md#pair-the-reader-and-unsigned-previews)

P05, P17–P19 and P21. The paired reader `525216f9…` ran behind real
Nginx on a private Ubuntu 24.04 loopback network with certificate checks,
a Python client and synthetic chain replies. Each wallet included 17 earnings
pages, 66 currencies, eight cards, the full 86,400 seconds, final canonical
checks and 602 raw checks. Four clients used distinct IPs. The separate
[shared-IP browser measurement](#shared-wallet-reads-and-prices) still applies.

| HTTPS workload | Successful GETs | Upstream POSTs | Method attempts | Elapsed | Final age / 120 s |
| --- | ---: | ---: | ---: | ---: | ---: |
| Root, one × 1,000 NFTs | 27 | 4,572 | 27,540 | 65.3745 s | 66.1089 s |
| `/api`, four × 250 NFTs | 108 | 12,241 | 74,161 | 69.0191 s | 69.5636 s |

The four-wallet count includes one interrupted chain preflight. Combined
demand is 101,701 methods for one run of each. The highest rolling second
used 372 POSTs and 2,658 methods. The [calculator](rehearsal/v12-provider/capacity.py)
now checks daily totals, time remaining, batch width and burst limits.
Neither measured latency nor a quota comparison qualifies a provider.

Both prefixes exercised origin, method, unknown path, client, proxy and
service limits. Corrected duplicate nosniff on successful responses.
429 and 503 each carried one 10-second retry header. Only a 429 allows
bounded read retries. The five transient systemd units were collected.

The grouped GET service cannot admit a transaction policy. The original
proxy would send claims to a read-only listener. The [route generator](rehearsal/popl-ingress/listeners.py)
separates claims and matches scalar preparation with the reader after
checking every configuration difference. Assembly `e7095a92…` changes
only `prepare.js` and `claims.js` in the manifest. Local tests accepted
both projection identities only in their assigned roles, validated direct
claims, an unsigned 16-entry plan, approval, activation and growth, and
rejected crossed digests. Reader configuration, accounting and signer stay
unchanged. This is separate from the earlier TLS timing run.

**P19 / P21 · [Ubuntu HTTPS preview routing](evidence/popl-ingress-20261230/PREVIEWS.json).**
After explicit approval the first isolated run stopped on a JSON decoding
error. The status of that response was not captured. Only the test client
changed. It now paces groups of requests and checks HTTP status before
decoding previews. Both runs used identical Nginx templates and API code.

| Verified on both `/v1` and `/api/v1` | Combined result |
| --- | --- |
| Protocol GET → 8787, claim preparation and planning → 8789, contribution preparation → 8788 | 8 expected successes |
| Wrong method, foreign origin and duplicate JSON field on each preview route | 6 each of 405, 403 and 400. No extra callback reached a preparer. |
| Separate malformed POST burst on the root layout | 9 upstream 400s then an edge 429. One `Retry-After: 10` header, no forwarding of the refused request and no retry. |

All 26 routing checks passed over verified TLS 1.3. The ten burst requests
are separate. Python drove real Nginx and HTTP handlers with marker callbacks.
Both temporary units stopped and were collected. No existing service changed.

**P17 / P19 / P21 · [Chrome and Ubuntu unsigned services](evidence/popl-ingress-20261230/BROWSER.json).**
Ubuntu 24.04 hosted the packaged site, private Nginx and the actual reader,
Entry and claim handlers. A fresh Windows Chrome client reached `/v1` over
the pinned TLS connection through SSH. The first lab stopped before browser
startup because the traffic generator received a nested portfolio instead
of the full fixture. Correcting that argument changed only the lab runner.

| Check | Result |
| --- | --- |
| Browser portfolio | Five GETs in 4.636 s. One active and one dormant card. The synthetic owner had $700 in LP and 40 wei of claimable ETH. |
| Unsigned actions | ETH activation, ETH growth, single ETH LP claim, Claim all and exact ZZZ allowance. Four unique LP and royalty entries across three currencies with both small and unpriced balances enabled. |
| Concurrent reads | Two additional clients verified 28 GETs across two owners and three NFTs. Two of five preview computations overlapped a read. All 38 API requests returned 200. |
| Expiry and isolation | Real-clock expiry and clearing passed. Balances and artwork stayed unchanged. Both temporary units were collected. Seven separate local cleanup controls passed after the run. |

The [procedure](docs/OPERATOR_MANUAL.md#rehearse-unsigned-previews-with-concurrent-reads)
uses a fresh SQLite history and checkpoint, the full 86,400-second window
and synthetic RPC and execution responses at block 99. The 32M contribution
and 12M claim limits retained full 20% padding. No signing or deployment.

### Shared-IP previews and provider sizing

**P05 / P17 / P19 / P21** · [Supervised receipts](evidence/popl-ingress-20261230/SUPERVISED.json)
· [Operator procedure](docs/OPERATOR_MANUAL.md#check-concurrent-wallets-and-worker-recovery)

Ubuntu hosted private Nginx, a grouped reader and separate scalar contribution
and claim services. The same parent owned three real four-slot pools. Two
Windows Chrome contexts shared one client IP through pinned TLS. Two extra
read clients had separate private IPs. The same small ledger as above was
rebuilt from synthetic inputs. Each dispatch used a new supervised process.

| Workload or control | Verified outcome |
| --- | --- |
| 14 browser GETs, 5 browser POSTs and 42 background GETs | 61 HTTP 200s and 61 successful worker outcomes. Four simultaneous service calls at peak. All 12 supervisor slots returned. |
| Two accounts | Independent $700 and $300 positions, 40 and 49 wei claimable ETH, raw currency balances and both earnings windows. Cancellation after the protocol reply released the second browser for two complete reads. |
| Activation, growth, individual claim, Claim all and exact approval | All five overlapped a server read. Two overlapped a successful GET in the other browser. No retries. Editing the approval amount cleared the old preview. No balances or images changed. |
| Resource use | 120,401,920 of 536,870,912 bytes in the measured cgroup, zero memory events. Longest measured handler call 3,179 ms. |
| Synthetic RPC | 7,875 POSTs and 15,959 methods, including 4 traces and 6 gas estimates. Highest rolling second 898 POSTs and 1,155 methods. Largest batch 16. |

The first package lacked the correct helper directory depth. A local
preflight needed temporary hard-link support. The second Ubuntu attempt
hit the 12-channel lab transport cap during static startup before any RPC.
Preserving that cap, the harness now loads the static pages in sequence and
expires idle static connections after one second. API policies are unchanged.
All three transient units were collected.

**Provider planning.** The [offline comparison](rehearsal/v12-provider/preview_capacity.py)
adds the full mixed session once. One of each earlier read wave plus one
mixed run used 24,688 POSTs and 117,660 methods. Earlier scalar Windows checks
recorded 1,028 serial POSTs for ETH growth. Even before overhead, 25 ms per
POST would exceed 25 seconds. Two incorrect preview routes were refused
before RPC work. Seven focused planner checks covered quota and timer edges,
source drift, missing inputs and extra previews. The [27-file package](rehearsal/v12-provider/screen_package.py)
uses the current reader and seven extra dependencies for decoder refusals.
Three packaging checks covered isolation, drift and preservation. The
older 20-file provider record remains historical.

**Open.** Qualify the actual archive provider, failover, trace capabilities,
complete fees, moving heads, independent service processes and sustained
maximum-wallet traffic with concurrent previews. The fixed three-NFT run
cannot prove these. Public signing remains disabled. No deployment or sealing.

### Grouped contribution previews

**P05 / P06 / P19 / P21** · [Worker results](evidence/popl-ingress-20261230/ENTRY.json) · [Setup and recovery](docs/OPERATOR_MANUAL.md#group-activation-and-growth-reads)

The earlier assembly `f6b0ce00…` adds one helper and changes two preparation
modules relative to `e7095a92…`. Offline assembly passed with 172 supporting
files, 101 contract sources and the original compiler output. The new
private browser package builds offline. The earlier Chrome and Ubuntu
receipts retain their original scalar preparation scope.

| Unsigned action | Activation POSTs, before → after | Growth POSTs, before → after |
| --- | ---: | ---: |
| ETH | 1,026 → 172 | 1,028 → 174 |
| ZZZ approval required | 1,026 → 172 | 1,028 → 174 |
| ZZZ already approved | 1,028 → 174 | 1,030 → 176 |

[Paired workers](rehearsal/popl-browser/entry_compare.py) used a fresh
synthetic ledger on Windows. The same 6,166 method calls took 1,042 HTTP
POSTs, including one chain check per read. After independently verifying
policy IDs and deadlines, the drafts, getter replies with repetitions,
gas checks, approvals and direct-entry traces matched. Added delay of at
least 25 ms per POST gave 9.094 s for ETH growth and 8.171 s for ZZZ
growth. The first delay check refused coarse timer measurements. The lab
then measured each wait with a high-resolution counter.

[Seven altered replies](rehearsal/popl-browser/entry_refusals.py) covering
runtime, pricing and LP custody or principal failed before any simulation.
[Transport checks](tests_python/test_entry_rpc_batch.py) include bad IDs,
widths, stale scope, mixed blocks and work limits. [Additional ABI
checks](tests_python/test_entry_portfolio_rpc.py) matched both ETH actions
with main and residual open and a first-bucket ZZZ approval without an LP.
A changed residual owner blocked growth before tracing. These cases used
an in-memory RPC fixture and are separate from the timed worker samples.
The offline provider calculator keeps methods and POSTs separate and rejects mixing new entries
into the earlier supervised session.

**Ubuntu worker qualification.** [Receipts and limits](evidence/popl-ingress-20261230/GROUPED.json)
· [Concurrent driver](rehearsal/popl-browser/entry_concurrent.py)
· [Repeat and interpret](docs/OPERATOR_MANUAL.md#qualify-grouped-entry-traffic)

Each isolated wave held four simultaneous preview workers for one owner
and two read workers for two owners. The preview requests covered activation
and growth in both ETH and ZZZ. Only ZZZ needed allowance. The waves used
a synthetic single-main ledger, real worker supervision and one parent.
The last two waves added 102 ms per POST, with 468 ms instead for a full
16-code batch. Those delays approximate two Pinax observations. They
exclude public contention, new TLS handshakes and actual PoPL trace cost.

| ZZZ allowance | Parallel reads | ZZZ activation / growth | Slowest preview | Combined POSTs / methods | Peak POSTs / methods in 1 s |
| ---: | --- | --- | ---: | ---: | ---: |
| 5 | Two summaries | Approval / direct | 2.429 s | 798 / 4,466 | 664 / 4,000 |
| 5 | Two cards | Approval / direct | 2.457 s | 900 / 4,716 | 739 / 4,070 |
| 100, delayed | Two cards | Direct / direct | 20.808 s | 902 / 4,718 | 60 / 688 |
| 0, delayed | Two summaries | Approval / approval | 20.537 s | 796 / 4,464 | 60 / 700 |

All 16 unsigned previews and eight reads passed. Checks covered exact
approval and fresh-review requirements, each direct probe and final trace,
owner, principal, marginal LP, shares, policy, canonical block, deadlines
and unchanged 32M gas with full 20% padding. Deducting the prior standalone
entry counts left identical demand within each read pair across runs.
Peak worker-group memory was 168,042,496 / 536,870,912 bytes with no
memory events. All children were reaped and the temporary units stopped.
Keep the earlier scalar HTTPS and Windows receipts separate.

**Robinhood remains open.** [Stock public controls](rehearsal/v12-provider/entry_screen.py)
passed on Pinax at block 149755554. The 32 paced POSTs covered distinct
controls, including four code pins, 16-row batches, block-hash reads,
agreement with scalar pool reads, missing-hash refusals and a discarded
ZZZ `approve(0)` estimate and event trace. No live PoPL state exists for
an Entry simulation. The chain endpoint refused `eth_chainId` with HTTP 403.
Neither public endpoint was load-tested.

Pinax response time excluding deliberate pacing had a 310.324 ms median.
Applying that to 176 sequential POSTs projects 54.617 s before worker time.
A separate [one-connection experiment](rehearsal/v12-provider/entry_connection.py)
reused TLS for 15 of 16 POSTs. Its median was 101.239 ms and its mean
137.955 ms, including one 467.969 ms code group. The samples differ in
method mix. With 3 s reserved for processing, the mean-based screen
missed all six paths in both samples. These measurements predate the
opt-in Entry connection change. The 25 s request and 120 s wallet limits
remain unchanged.

### Request-local Entry connections

**Q02 / P05 / P06 / P19 / P21** · [Evidence](evidence/popl-ingress-20261230/ENTRY_TLS.json)
· [Operator setup and rollback](docs/OPERATOR_MANUAL.md#reuse-one-connection-per-entry-preview)

Assembly `abf01080…` changes only the activation builder and its policy
relative to `f6b0ce00…`. A separately reviewed setting lets each grouped
preview keep one verified HTTP/1.1 connection to its provider. No sharing
across requests. Chain checks still precede every read and group. Retries
keep the original budget and repeat chain verification. The old grouped
and scalar policies retain their behavior. The sizing tool checks both
earlier manifest identities before using historical results.

[Two private Ubuntu HTTPS waves](rehearsal/popl-browser/entry_tls.py)
used a synthetic single-main ledger, four simultaneous Entry workers for
one owner and two reads for two owners. The server waited 102 ms per
POST, or 468 ms for 16 code reads. Connection setup and worker time
were additional. Counts below cover only the four previews per wave.

| Concurrent reads | ZZZ allowance | ETH activate / grow | ZZZ activate / grow | Connections | POSTs / methods |
| --- | ---: | ---: | ---: | ---: | ---: |
| Two cards | 100 ZZZ | 20.183 / 20.372 s | 20.332 / 20.521 s direct | 4 | 696 / 4,112 |
| Two summaries | 0 ZZZ | 20.128 / 20.272 s | 19.809 / 20.164 s approval | 4 | 692 / 4,108 |

All eight previews and four reads passed. Each preview kept its own
socket for all 172–176 POSTs. Combined RPC counts by method matched
the corresponding earlier delayed waves. The slowest preview had
4.479 s left. The worker group peaked at 165,535,744 / 536,870,912 bytes
with zero memory events. The temporary unit was collected.
[Focused checks](tests_python/test_entry_http_reuse.py) covered policy
identity, isolation, rechecking after disconnect, refusal and expiry.
No inferred speedup from separate runs. Preserve both older public
samples, including the HTTP 403 refusal.

**Follow-up.** The [Robinhood checks below](#robinhood-entry-tls) cover bounded samples. Still qualify representative
code and trace sizes, exact state, complete fees, burst and daily quotas,
failure recovery and sustained simultaneous wallet and preview traffic.
Include first opening, both LPs, prior compounding and moving heads.
Keep unsigned previews closed on failed qualification. No rollout,
public transactions, deployment or sealing.

### Robinhood Entry TLS

**Q02 / P05 / P06 / P19 / P21** · [Measurements and source hashes](evidence/popl-ingress-20261230/ENTRY_ROBINHOOD.json)
· [Operator procedure](docs/OPERATOR_MANUAL.md#check-entry-tls-against-robinhood)

**Live read-only checks.** From isolated Ubuntu, assembly `abf01080…`
used [Pinax on Robinhood](https://docs.robinhood.com/chain/connecting/)
at chain 4663, confirmed block 149777138. Each independent stage opened
one TLS connection and reused it 15 times. The market and execution
checks took 22.640 and 22.665 s respectively, including deliberate
1.5 s spacing. The 32 POSTs covered 92 method calls, seven code pins,
scalar and grouped reads, traces, pricing, balance and canonical rechecks.
The 32M trace and 28,091 gas estimate covered a pool getter. A separate
discarded zero-approval trace checked event handling. Neither exercises
a deployed PoPL contribution. The recorded pool remains a test target.

**Concurrent replay.** The first isolated card wave stopped on an RPC
error. Offline reproduction identified a missing timing rule for paired
wallet headers. The corrected fixture charges two scalar reads for that
pair and rejects unmeasured shapes. Keep the original refusal. Replay
uses the slower cold opening and maximum sampled method times, charging
16-row costs for shorter groups. Local TLS and worker processing are
additional. Public test spacing is excluded.

Each wave ran four unsigned previews on a synthetic single-main ledger
alongside two reads for two owners. The preview counts below match the
[earlier TLS workload](#request-local-entry-connections) exactly.

| Concurrent reads | ETH activate / grow | ZZZ activate / grow | Preview POSTs / methods |
| --- | ---: | ---: | ---: |
| Two cards | 23.580 / 23.900 s | 23.894 / 24.022 s direct | 696 / 4,112 |
| Two summaries | 23.517 / 23.783 s | 23.272 / 23.502 s approval only | 692 / 4,108 |

All eight previews and four reads passed. One connection per preview.
ZZZ growth with allowance used 176 POSTs and left 0.978 s under 25 s.
Its modeled RPC time of 22.053396 s missed the three-second processing
reserve target by 53 ms. Peak group memory was 165,703,680 / 536,870,912
bytes with zero memory events. Temporary units were collected.

**Open.** Each `abf01080…` preview needed 172–176 POSTs. At the public probe's chosen
spacing, 176 POSTs span at least 262.5 s. This spacing is a test constraint,
not a measured provider quota. Obtain verified burst and daily capacity,
then measure exact unsigned Entry previews against real closed-deployment
state, both LPs, first opening, moving heads, full fees and mixed load.
Keep the single 25 s deadline, all financial checks and 32M with full
20% gas padding. No live preview approval, adoption or deployment.

### Grouped Entry checks

**Q02 / P05 / P06 / P19 / P21** · [Measurements and source hashes](evidence/popl-ingress-20261230/ENTRY_GROUPS.json)
· [Operator checks](docs/OPERATOR_MANUAL.md#verify-the-reduced-entry-request-count)

The new assembly `0d640103…` changes only the activation builder and its
grouping helper within the 172 service files. The offline release and
bundle checks passed. The same optional grouped policy now checks more
independent getters in groups of at most 16. Each method retains its
chain preflight. Ordinal, owner, deployment, pool, terms, source price,
LP, custody and allowance remain checked at one canonical hash.
Conditional venue and residual IDs still come from the verified state.

[Six paired local HTTP comparisons](rehearsal/popl-browser/entry_compare.py)
matched the prior `abf01080…` worker on one synthetic main LP. The
comparison checks each policy hash and deadline before normalizing time
differences, then compares the draft, every repeated static read within
its phase and the ordered simulations, estimates and closing checks.

| Unsigned preview | Prior POSTs | Current POSTs | RPC methods including chain checks | Modeled RPC time |
| --- | ---: | ---: | ---: | ---: |
| ETH activation | 172 | 112 | 1,026 | 15.065 s |
| ETH growth | 174 | 112 | 1,028 | 15.065 s |
| ZZZ activation, sufficient allowance | 174 | 112 | 1,028 | 15.065 s |
| ZZZ growth, sufficient allowance | 176 | 112 | 1,030 | 15.065 s |
| ZZZ activation, approval only | 172 | 110 | 1,026 | 14.851 s |
| ZZZ growth, approval only | 174 | 110 | 1,028 | 14.851 s |

[Windows HTTPS replay](rehearsal/popl-browser/entry_windows.py) added
[recorded Pinax delays](#robinhood-entry-tls) to real local worker and
TLS time. Each wave used four simultaneous previews and two wallet reads
for two owners. Each preview used its own connection. All 12 requests
finished within 25 s. Combined demand below includes wallet reads.

| Reads and allowance | ETH activate / grow | ZZZ activate / grow | Preview POSTs | Combined POSTs / methods |
| --- | ---: | ---: | ---: | ---: |
| Two cards, 100 ZZZ | 16.329 / 16.375 s | 16.297 / 16.344 s | 448 | 654 / 4,718 |
| Two summaries, zero ZZZ | 16.420 / 16.406 s | 16.015 / 16.061 s approval | 444 | 548 / 4,464 |

Slowest observed preview margin was 8.580 s. All six modeled transport
costs left at least three seconds for processing. [Focused ABI checks](tests_python/test_entry_portfolio_rpc.py)
covered first opening, both physical positions, exact and one-unit-short
allowance, changed terms, execution-price bindings, custody and malformed
monetary rows. The direct simulations still require the same economic
outputs, 32M gas cap and full 20% padding. No settings or services changed.

**Open.** Method counts are unchanged. The two local waves peaked at
666 and 656 methods per second. Measure burst quotas, billing, realistic
trace sizes, retries and sustained traffic on the intended provider.
The [Ubuntu repeat](#ubuntu-entry-capacity) is complete. Check actual closed deployment
state, first opening, residuals, changing heads and full fees separately.
These timings use synthetic state and earlier public measurements. No
new public RPC traffic, public transaction, deployment or approval.

### Entry binding reads

**Q02 / P05 / P06 / P19 / P21** · [Measurements](evidence/popl-ingress-20261230/ENTRY_BINDINGS.json) · [Operator checks](docs/OPERATOR_MANUAL.md#verify-the-reduced-entry-request-count) · [Capacity](docs/OPERATOR_MANUAL.md#size-grouped-entry-requests-separately)

Source `6f571e6d…` adds optional `entry_binding_batch: 1` to the original
grouped, connection-reusing V12 Entry worker. It executes 301 checks in
three read-only constructor calls at one confirmed hash. Each of the 105
sealed links, 125 configuration reads and 71 physical portfolio bindings
still runs and consumes its logical budget. Every actual RPC row keeps its
chain preflight. There is no cross-request state or omitted duplicate.
The initial opening omits the physical plan. No contract deployment, signing,
keeper, website, checkpoint source, transaction limit or authority change.

| Unsigned action on one main LP | Prior calls | New calls | Prior → new POSTs |
| --- | ---: | ---: | ---: |
| ETH activation | 1,026 | 430 | 112 → 80 |
| ETH growth | 1,028 | 432 | 112 → 80 |
| ZZZ direct activation | 1,028 | 432 | 112 → 80 |
| ZZZ direct growth | 1,030 | 434 | 112 → 80 |
| ZZZ approval for activation | 1,026 | 430 | 110 → 78 |
| ZZZ approval for growth | 1,028 | 432 | 110 → 78 |

[Paired comparisons](rehearsal/popl-browser/entry_compare.py) against
`0d640103…` verified both policy digests and deadlines before comparing
the normalized drafts, calldata, repeated getters by phase, simulations,
estimates, fees and closing checks. The saving is 298 data calls plus
298 preflights per preview. Each ZZZ approval still needs a fresh review
after confirmation.

[Windows HTTPS replay](rehearsal/popl-browser/entry_windows.py) used
recorded network delays. Each wave had four simultaneous unsigned
previews, two wallet reads for two owners and one synthetic main LP.

| Reads and ZZZ allowance | ETH activate / grow | ZZZ activate / grow | Combined POSTs / calls | Peak POSTs / calls per second |
| --- | ---: | ---: | ---: | ---: |
| Two cards, 100 ZZZ | 14.704 / 14.766 s | 14.532 / 14.579 s | 526 / 2,334 | 56 / 461 |
| Two summaries, zero | 15.233 / 15.063 s | 14.641 / 14.422 s approval only | 420 / 2,080 | 48 / 449 |

The slowest preview had 9.767 s spare. The later [Ubuntu control
sample](#ubuntu-entry-capacity) projects 10.838–11.038 s of transport
alone, using ordinary call timings for the helpers. Actual constructor
costs, execution trace sizes, retries and contention can differ.

- [Isolated Anvil](rehearsal/v12-backend/verify_entry_helper.py) matched
  all 196 new static reads against direct synthetic getters. Altered
  plans, wrong chain or arguments, short, long, empty, reverting and
  write-attempting getters all failed. The original node state was
  unchanged. Offline assembly verified 175 support files and reused the
  guarded compiler output.
- [Six focused checks](tests_python/test_entry_binding_batch.py) include
  both real leg IDs in a synthetic portfolio, first-bucket approval,
  duplicate binding disagreement, work limits, residual custody failure,
  seal refusal and invalid proof data. [Ten affected sizing checks](rehearsal/v12-provider/test_preview_capacity.py)
  distinguish Windows and historical Ubuntu profiles and reject stale evidence.
- Initial sandbox node timeout and temporary hard-link refusal preceded
  successful isolated runs. The first helper build used an interim
  checkpoint builder edit. Its bytes were restored. The [separate build
  check](scripts/build-principal-page.py) reproduced the same artifact.
  Only final checkpoint-bound concurrent waves are counted.

The [Ubuntu follow-up](#ubuntu-entry-binding-checks) below uses separate
receipts for the public reader check and private workload.

### Ubuntu Entry binding checks

**Q02 / P05 / P06 / P19 / P21** · [Ubuntu receipts](evidence/popl-ingress-20261230/ENTRY_BINDINGS_UBUNTU.json) · [Procedure](docs/OPERATOR_MANUAL.md#check-the-entry-readers-on-robinhood) · [Sizing](docs/OPERATOR_MANUAL.md#size-grouped-entry-requests-separately)

**Public RPC.** Ubuntu 24.04 ran the two pinned reader programs on Pinax
at Robinhood block 149835926. Three canonical `eth_call` requests used
the actual getter plans against synthetic SHA-256 and RIPEMD-160 targets.
All 301 words matched independently computed values. The checks included
the original genesis, eight chain preflights, closing hash and latest head.
Sixteen POSTs over one TLS connection took 22.638 s including 1.5 s spacing.
That measures the paced control. It does not time a PoPL preview.

| Plan | Words | Response data | Observed call | Charged in replay |
| --- | ---: | ---: | ---: | ---: |
| Sealed links | 105 | 3,488 bytes | 114.769 ms | 114.769 ms |
| Configuration | 125 | 4,128 bytes | 134.040 ms | 134.040 ms |
| Existing portfolio | 71 | 2,400 bytes | 107.820 ms | 109.011 ms |

**Isolated Ubuntu.** The same release used two loopback HTTPS waves.
Each wave ran four simultaneous previews and two wallet reads for two
owners with one synthetic main LP. The [TLS driver](rehearsal/popl-browser/entry_tls.py)
charged the larger of each observed call and the prior scalar delay.
This added 30.787 ms per preview to the earlier replay model. Unchanged
transport classes used the [original timings](#ubuntu-entry-capacity).

| Reads and ZZZ allowance | ETH activate / grow | ZZZ activate / grow | Total POSTs / methods | Peak POSTs / methods per second |
| --- | ---: | ---: | ---: | ---: |
| Two cards, 100 ZZZ | 13.464 / 13.663 s | 13.702 / 13.693 s | 526 / 2,334 | 55 / 472 |
| Two summaries, zero | 13.719 / 13.708 s | 13.105 / 13.227 s approval only | 420 / 2,080 | 49 / 449 |

All eight previews passed with at least 11.28 s to spare. Both zero-allowance
drafts required fresh contribution review after approval. Four wallet
reads passed with the full history window. Each preview used a dedicated TLS
connection. Peak API group memory was 188,403,712 of 536,870,912 bytes with
zero memory events. Both temporary units were confirmed inactive and removed.
[Two proof checks](rehearsal/v12-provider/test_entry_bindings.py) reconstructed
all input and output digests and rejected altered proofs. [Three focused
calculator checks](rehearsal/v12-provider/test_preview_capacity.py) covered
scope, time and quota boundaries, including a 2,333-method minute refusal.

**Open.** Real PoPL contracts are undeployed. Precompile timings cannot
establish actual storage costs, Entry traces or gas estimates. Require a
suitable endpoint, independently verified billing, cold and sustained
mixed load, retries and failover. At separately authorized closed deployment
check first opening, both physical positions, moving heads, actual fees and
all six unsigned paths within 25 s. No public transaction, service change,
deployment, sealing or provider approval.

### Entry RPC quotas and billing

**Q02 / P05 / P06 / P21** · [Evidence and scenarios](evidence/popl-ingress-20261230/ENTRY_QUOTAS.json) · [Operator procedure](docs/OPERATOR_MANUAL.md#check-pinax-quotas-and-billing) · [Offline calculator](rehearsal/v12-provider/entry_billing.py)

**Published terms checked 30 December 2026.** [Pinax RPC rates](https://pinax.network/pricing/rpc)
count each batched method for the team quota across networks. [Robinhood
archive pricing](https://pinax.network/chain/robinhood) is $6 per million
requests. The following gross USD estimates assume one billing unit per
RPC method, including preflights and traces. No holder gas is included.
The [isolated Ubuntu workloads](#ubuntu-entry-binding-checks) were reused.

| Scenario | Methods | Estimated RPC usage |
| --- | ---: | ---: |
| ETH activation / growth | 430 / 432 | $0.002580 / $0.002592 |
| ZZZ direct activation / growth | 432 / 434 | $0.002592 / $0.002604 |
| ZZZ approval preview plus fresh activation / growth preview | 862 / 866 | $0.005172 / $0.005196 |
| Four direct previews and two cards | 2,334 | $0.014004 |
| Two ETH previews, two approval drafts and two summaries | 2,080 | $0.012480 |
| Both waves in one minute | 4,414 | $0.026484 |

The 946 POSTs carry 4,414 methods including 2,220 chain checks and
12 trace calls. The 472 methods/s peak belongs to one
wave. The two waves omit subsequent direct reviews after the approvals.
Reserve independent room for other wallets, keeper, indexing, retries,
other team services and traffic crossing minute boundaries.

- **Free fails.** The 120 calls/minute team limit cannot fit any of the
  six previews under 25 s. Monthly credits cannot fix throughput.
- **Pro remains a candidate.** [Plan pricing](https://pinax.network/pricing)
  shows $49/month with $200 shared usage included. No fixed RPC minute cap
  is published. There is no guaranteed performance result. For 100 combined
  windows/day over 30 days with no other team usage, 13,242,000 methods
  project $79.452 usage and a $49 bill before tax or discounts. At 300
  windows/day the same assumptions project an $87.356 bill.
- **Anonymous quota unknown.** A [paced Ubuntu check](rehearsal/v12-provider/entry_quota.py)
  of the [listed Pinax endpoint](https://docs.robinhood.com/chain/connecting/)
  verified chain 4663 and genesis across three POSTs and four reads. No
  standard quota or retry headers were returned. The temporary unit was
  collected. No quota exhaustion or load test was attempted.
- **Open.** No account or usage export exists. Obtain confirmed burst,
  trace, batch and timeout terms, then compare isolated call and gross
  usage deltas. Verify actual deployed-state latency under authorized
  load and failover. Eight [focused checks](rehearsal/v12-provider/test_entry_billing.py)
  cover quotas, billing, source counts, refusal and meter behavior.
  No public transactions, deployment, plan purchase or service changes.

### Ubuntu Entry capacity

**Q02 / P05 / P06 / P19 / P21** · [Exact receipts and timings](evidence/popl-ingress-20261230/ENTRY_UBUNTU.json)
· [Operator sizing](docs/OPERATOR_MANUAL.md#size-grouped-entry-requests-separately)
· [Current calculator](rehearsal/v12-provider/preview_capacity.py)

**Live read-only RPC.** From Ubuntu 24.04, release `0d640103…` checked
[Pinax on Robinhood](https://docs.robinhood.com/chain/connecting/) at
chain 4663, block 149821456. Both stages passed with one TLS opening and
15 reuses each. The 32 paced POSTs carried 92 methods. Market and
execution controls took 22.632 and 22.658 s, including the deliberate
1.5 s spacing. Seven code pins, 16-row groups, scalar agreement, hashes
and closing checks passed. The trace and 28,343 gas estimate were for
a pool getter. A separate discarded zero-approval trace checked the
event path. The market remains a test target.

**Concurrent worker rehearsal.** A separate loopback-only Ubuntu unit
used the [same delays as Windows](#grouped-entry-checks) with one synthetic
main LP. Each wave ran four unsigned previews and two wallet reads for two
owners. All 12 requests passed. The next table includes the reads in
traffic and peak counts. Each preview used a private TLS connection.

| Reads and ZZZ allowance | ETH activate / grow | ZZZ activate / grow | POSTs / methods | Peak POSTs / methods in 1 s |
| --- | ---: | ---: | ---: | ---: |
| Two cards, 100 ZZZ | 17.181 / 17.180 s | 17.103 / 17.087 s | 654 / 4,718 | 55 / 650 |
| Two summaries, zero | 17.064 / 17.056 s | 16.687 / 16.686 s approval only | 548 / 4,464 | 55 / 628 |

Slowest preview margin was 7.819 s. The worker group peaked at
189,009,920 / 536,870,912 bytes with zero memory events. Both units
were collected. The 25 s deadline, 120 s snapshot, 32M gas with full
20% padding, exact approvals, simulations and accounting checks remain.

**Capacity screen.** Applying the fresh sample to all six [request
shapes](#grouped-entry-checks) projects 14.201–14.401 s of transport
alone. Using the slower observation per method and batch class across
both samples raises the maximum to 15.077088 s. Neither estimate includes
CPU, retry delays, public test spacing, throttling or full Entry trace
sizes. The 3 s processing reserve remains a planning target.

The previous calculator charged 172–176 POSTs. The corrected calculator
charges 110–112 while retaining 1,026–1,030 RPC calls per preview. Five
focused checks covered release and evidence identity, expiry, quotas,
wave accounting and CLI output. They caught approval actions being
classified as deposits while checking timing. The corrected planner
retains separate approval and deposit profiles.

**Open.** [Pinax's published Free team allowance](https://pinax.network/pricing/rpc)
is 120 calls per minute and each batch row counts. That cannot support
one complete preview within 25 s. The anonymous endpoint's actual
quota is unverified. Confirm the selected plan's billing, burst capacity,
sustained combined traffic, archive and failover. Then verify complete
unsigned previews with actual closed-deployment state, opening, residuals,
moving heads and fees under separate authorization. No public load test,
transaction, service adoption, deployment or sealing.

### Shared wallet reads and prices

[Machine evidence](evidence/popl-shared-20261230/INDEX.json) ·
[Operator steps](docs/OPERATOR_MANUAL.md#check-paired-wallet-reads) ·
[Read contract](docs/FRONTEND_API.md#fixed-block-nft-detail-and-earnings)

Reader `525216f9…` changes three service and three website files relative
to `d835f0b0…`. Each combined card ran both closing checks inside one
budget. One measured 66-currency card used 577 of 1,024 logical calls
and 144 upstream POSTs including an interrupted preflight. The 25/30 s
limits, 120 s view, exact units, 86,400-second history and original
permissions remain. Offline assembly reused the guarded compiler output.
No change to the signer, contracts, keeper, hosted sites or running services.

| Scope | Verified | Remaining limits |
| --- | --- | --- |
| P17–P19 · [Chrome and API](rehearsal/popl-shared/shared.py) | One 1,000-NFT wallet displayed in 77.768 s, final snapshot age 78.483 s. Four 250-NFT wallets sharing one IP took 48.082–119.160 s from submit to display. Two recovered from two initial 429s each. Final ages stayed below 48.451 s. Each had 27 successes, 17 earnings pages, 66 currencies, eight cards and 602 raw checks. | Synthetic loopback RPC, actual client admission and modeled edge delay. The chain advanced without new events. The last display had only 0.840 s of margin against 120 s from submit. Real proxy, traffic, archive and sealed binding checks remain open. |
| P17 / P21 · [Ubuntu](rehearsal/popl-shared/endure.py) | A disconnected protocol request completed before three consecutive four-wallet waves at heights 100–102. Each passed 108 GETs in 68.835–69.339 s with 12,240 upstream POSTs. All 325 outcomes arrived. API peak 381,059,072 of 536,870,912 bytes. No memory events or surviving API processes. Temporary unit collected. | Three waves with separate client addresses and synthetic prices and transport. One interrupted upstream preflight. No sustained host, live provider, TLS, failover or rollout approval. |
| P18–P19 · [Mixed price replay](rehearsal/popl-shared/marks.py) | Six Chrome scenarios used retained four- and five-NFT histories including dormant and exited NFTs, a transfer, LP and royalty payouts, alternative block hashes, changing quotes, missing quotes and recovery. Each no-conversion lifetime credit matched paid plus still owed units. Missing ZZZ left the 24-hour USD figure available when there was no ZZZ credit that day. Eight malformed or unavailable cases refused. | Replayed receipts with a historical clock and synthetic marks. Repricing a fixed frame is a separate scenario. Real feed reads, concurrent event ingestion and finality remain unqualified. |

[Four focused backend checks](tests_python/test_combined_wallet_card.py)
cover budget, identity, admission and ingress syntax. The [retry check](rehearsal/popl-shared/limits.mjs)
covers cancellation, ceiling, invalid delays and no POST replay. Retain the
initial Windows setup refusals and timer harness error in the evidence.
No unchanged contract, keeper or browser suite reran.

### Browser and payment recovery

[Machine evidence](evidence/popl-linked-20261230/INDEX.json) ·
[Reader procedure](docs/FRONTEND_API.md#public-inputs-for-aggregate-wallet-reads) ·
[Claim recovery](docs/CLAIM_PLANNING.md#resume-after-an-interruption) ·
[Distribution recovery](docs/OPERATOR_MANUAL.md#recover-a-replaced-payout-block)

| Check | Result | Boundary |
| --- | --- | --- |
| P01, P17–P18 | The assembled reader `d835f0b0…` changes three service pins. Four [new checks](tests_python/test_wallet_public_inputs.py) cover exact inputs, changed groups and origins, malformed replies and scope cleanup. The reader prepares only public ID and helper digests. | New checkpoints required. The earlier staged reconstruction, six-plan review and payout branch retain `57c07b96…`. All 11 web and other 168 service pins, contract inputs, keeper and limits matched. Repeat clean checkout and memory review before adoption. |
| P17–P19 | [Chrome](rehearsal/popl-linked/browser.cjs) called the [four-worker API](rehearsal/popl-linked/http_view.py) through loopback without intercepted browser responses. One wallet with 1,000 NFTs finished at snapshot age 95.342 s, using 5,076 upstream POSTs. Four concurrent 250-NFT wallets finished by 76.255 s, using 14,257 POSTs including a broken preflight. | Each owner had 35 successful GETs, 17 earnings pages, 66 currencies, eight decoded images, 602 independent getters and final block verification. Full 86,400-second history and 120-second limit. Synthetic RPC, separate client addresses, fixed head and fresh prepared listener. No real provider or sustained load proof. |
| P19 | [Claim all](rehearsal/popl-linked/claims.mjs) compared 72 distinct rights across six retained planning responses. Accepted group sizes were 3, 8, 16, 16, 15 and 14. Checks included a one-unit miss, exactly $1, changed quotes, unreadable balances, unpriced tokens, expiry, cancellation and ownership changes. | Synthetic earlier anchors forced two reads per selected NFT. No payment inferred from a preview. Real provider, settlement, fee and wallet checks remain. |
| P12 | [Anvil branch](rehearsal/popl-linked/branch.py) replaced the final payout block with a transfer of ordinal 993. Both a missing and a noncanonical receipt stopped reconciliation. Rebuilding the inventory led to 992 → 995 → 1,000 paid. Both outstanding balances ended at zero. | Two new local payout transactions used 267,002 and 381,687 gas. Each skipped an already-paid ID. The unpaid pair followed the NFT. A controlled fork cannot establish production finality, nonce recovery or governance wallet costs. |

Retain the original timeouts. Before the reader change, single runs started
35 and 18 requests without completing. Four simultaneous clients started
26–28 each. The new concurrent fixture also prepares static mock headers
independently. The measured times exclude checkpoint and listener startup.
RPC request counts and the deadline remain unchanged. No live adoption.

### Clean release and recovery rehearsal

[Evidence, balances and receipt hashes](evidence/popl-complete-20261230/INDEX.json) ·
[Release procedure](docs/DEPLOYMENT_PREPARATION.md#reproduce-the-staged-release) ·
[Operator recovery](docs/OPERATOR_MANUAL.md#resume-an-interrupted-distribution)

| Package | Verified in isolation | Remaining work |
| --- | --- | --- |
| P01 | [Index reconstruction](rehearsal/popl-complete/clean.py) read 239 AAA and 2,179 website inputs. All 2,460 output paths and bytes matched the reviewed assembly, including 171 support files. Used 39 pinned dependency files and existing guarded compiler output. | Index scope only. Record both approved commits and repeat from clean checkouts before adoption. Keep separate compiler reproducibility and independent review gates. |
| P12 | [Continuation](rehearsal/popl-complete/settle.py) reused the original 384-paid snapshot. Across 21 new Anvil payout transactions and four transfers, all remaining 616 were paid once. Five restarts at 480, 608, 736, 864 and 992 paid preserved the receipt chain. One receiver refused ETH after preview. Its pair remained owed, then followed the NFT to the new owner. A paid NFT transfer created no second payment. | Direct synthetic governance only. Peak observed payout gas 2,052,736. Qualify actual wallet overhead, funding, provider history and fees. A permanently incompatible receiver can still defer payment. |
| P12 | Across four buckets all 1,000 allocations totalled exactly 39,384,749,625,577,297,090 wei and 33,681,882,100,425,335,615,050 raw ZZZ units. Both outstanding counters ended at zero. Vault, membership, fees, LP rewards and royalties accounts matched the initial snapshot byte for byte. | Prior 384 retain their original scope. The first continuation harness refused a historical header before payouts. The corrected lab reads anchored local history. No journal rewrite. |
| P16, P20 | [Lifecycle watcher](rehearsal/popl-complete/watch.py) traced 20 batches of 50 actual IDs per scan. Active counts were 997 Activated and three Enhanced. All 1,000 then showed LP exited on the exit fixture. Each scan recovered with a pending tenth batch. The resumed scan began at ordinal 51 and wrapped to 1 after 1,000. | The original exit check assumed a reset to 1. Corrected the harness and kept the saved cursor. Synthetic heads, traced events and simulated confirmations leave real scheduling, receipt transport, delivery and OpenSea refresh open. |
| P16, P20 | [Targeted checks](rehearsal/popl-complete/life.py) followed ordinal 925 from Dormant through activation, growth, price-driven tier changes, parking and recovery. Shares and royalty weight survived recovery. Ordinal 385 retained LP exited art across payment, with a changed fingerprint. Injected read and confirmation failures preserved pending state. | Verify actual pinned content, final tokenURI, gateway availability and marketplace behavior. No watcher activation, publication, deployment or sealing. |

### Payout pages and competing wallet histories

[Evidence and limits](evidence/popl-return-20261230/INDEX.json) ·
[Page reader](zzz_ops/principal_page.py) · [Unsigned planner](scripts/plan-principal.py) ·
[Rehearsal](rehearsal/popl-return/operations.py) · [Operator guide](docs/OPERATOR_MANUAL.md#reconcile-a-ready-exit-before-another-payment)

| Package | New evidence | Remaining work |
| --- | --- | --- |
| P01 | Offline assembly `57c07b96…` matched 171 support files. Four additions and one changed reconciler relative to `80c566ea…`. Verified the pinned helper with the reviewed compiler. Protocol, keeper, wallet and checkpoint logic stay unchanged. | Use only the matching package. Earlier receipts retain their original scope. No adoption or production approval. |
| P12 | On the same 1,000-NFT state, 32 static pages reproduced the entire earlier report except the added read-mode label. Local calls including setup fell from 8,447 to 479. The mined ten-NFT cut also matched all rows and its receipt, including three zero allocations. | Test provider support, latency, throttling and the real governance envelope. Retain the scalar option as a separate review. |
| P12 | At a deliberately smaller 750,000 gas test cap, the 32-ID simulation returned seven. Independent probes split into four groups of eight. Only the first received the full dual review. A separate simulation skipped one paid NFT, isolated a refusing receiver and reviewed both remaining IDs. Recipient drift stopped preparation. Eight new focused methods passed. | Probes cannot prove actual inclusion, payment, future ownership or provider honesty. Resolve pending work, check the exact receipt and reconcile again. A refusal leaves the owner owed. |
| P17–P19 | Two isolated branches from block 51 mined four transactions each. An ancestry outage retained cursor 56. A log outage after verified rollback left cursor 52. Reopening reached 56 on the other branch. The orphan hash failed. Five-card views matched claims and the full 86,400-second and lifetime totals per currency. Chrome discarded conflicting data and a failed refresh. A focused two-tab check verified cancellation, queue release and replacement balances. | Synthetic genesis, local receipts, restored state, one-confirmation model and intercepted GETs. The first combined browser check timed out at its final 15-second harness wait. The concurrent portion passed with the existing 120-second reader limit. Verify live provider, finality, hosting, extended contention and cost separately. |

### Replacement safety and recovery

**E18 / P13** · [Source hashes and isolated results](evidence/popl-integrity-20261230/RECOVERY.json) · [Operator review](docs/OPERATOR_MANUAL.md#review-grouped-v12-calls)

* **Cold groups.** [Storage isolation and split checks](docs/CANONICAL_HANDOFF.md#review-size-and-restart-evidence)
  matched the earlier mixed-owner root and backing. Each of four deliberate
  reduced-allowance failures rolled back. Two smaller calls completed each
  step. Peak import measured 15,731,706 gas. Use a fresh inclusive estimate
  with 25% padding within 24M and any tighter limit. The [budget tool](rehearsal/v12-replacement/relay_budget.py)
  halves an oversized prefix only with matching evidence.
* **Interrupted work.** The [offline checker](rehearsal/v12-replacement/relay_recovery.py)
  verified direct receipts, ordered events, roots and two-sided balance
  changes. It stopped on absent or conflicting evidence. An interrupted
  subprocess resumed from identical synthetic inputs. A joined CLI check
  accepted the reduced two-row receipt and refused the stale four-row
  intent. No resend or journal rewrite is available.
* **Owners.** [Holder inventory](docs/HOLDER_PREFLIGHT.md) now checks V12
  peers, artwork, reverse ordinals and attempt identity. A simulated scan
  of 1,000 distinct owners used 243/256 logical calls per 50-ID page.
  All 20 code-bearing owners stayed unresolved. The fixture used short
  code samples. Repeat against actual owner code and control paths.
* **Contract-owner and payment replay.** [The second isolated runner](rehearsal/v12-replacement/replay_receipts.py)
  covered 1,000 active NFTs, 600 owners and 65 currencies. Three modeled
  contract holders claimed and released NFTs on each branch. An original-only
  escrow could withdraw before freeze and could not release a successor NFT
  in an isolated negative control. The scanner cannot certify a real wallet.
* **Royalties.** Each branch reconciled all 71 funded legs, 65,000
  NFT-currency amounts, individual and collective LP rights, and 30,000
  additional base units each of ETH and an admitted test token. The live
  ledger matched the frozen rights after accounting for the exact new
  weight-based increments. A separate final one-unit token receipt
  increased the sum of all claims by exactly one. [Receiver procedure](docs/OPERATOR_MANUAL.md#reconcile-royalty-payments-during-replacement).
  The altered fixture's largest import group used 15,771,495 gas.

These are two isolated VM scenarios and focused offline checks. The group
deltas exclude the full live transaction envelope. Before adoption verify
real wallet behavior, independent contracts and actual operator authority,
provider limits, receipt finality, fees, live backing, interruption recovery
and direct fallback. No deployment, sealing or public transaction.

### Grouped replacement and funded abort

**E18 / P13** · [Measured results and source hashes](evidence/popl-integrity-20261230/RELAY.json) · [Operator inputs and recovery](docs/OPERATOR_MANUAL.md#review-grouped-v12-calls) · [Group bounds](docs/CANONICAL_HANDOFF.md#bounded-v12-relay-candidate)

The optional [relay](rehearsal/v12-replacement/V12Relay.sol) groups
permissionless work for one fixed pair. The existing V12 coordinators
still authenticate every row and transfer. All governance decisions,
six settlements and import finalization stay separate. Original peers,
accounting, direct calls and recovery permissions remain unchanged.

| 1,000 NFTs and 65 currencies | Direct submissions | Grouped submissions | Direct at 5 s | Grouped at 5 s |
| --- | ---: | ---: | ---: | ---: |
| Freeze through commit | 18,114 | 2,471 | 25 h 09 min 30 s | 3 h 25 min 55 s |
| Freeze through fully funding and aborting | 18,186 | 2,484 | 25 h 15 min 30 s | 3 h 27 min |
| Abort once fully funded | 73 | 14 | 6 min 05 s | 1 min 10 s |

The [isolated replay](rehearsal/v12-replacement/replay_relay.py) matched
the original 600-owner allocation, all 72,104 rows, six roots, 71 backing
legs, frozen and restored rights and eight follow-up payouts across
both branches. It exercised interruptions at royalty cursor 32,064 and
after 36 funding and return legs. Peak group deltas were 5,765,264 for
export, 15,731,710 for import, 2,083,176 for funding and 1,771,661 for
return under the unchanged 19M forwarded test allowance. Measured work
used about 1% more gas than the earlier page-grouping harness. The
direct-call gas difference remains unknown.

Four [injected failures and recovery checks](rehearsal/v12-replacement/RelayControls.t.sol)
cover mid-group rollback, stale inputs, invalid order and competing work.
Eight [planner checks](rehearsal/v12-replacement/test_grouped.py) include
a synthetic restart at every post-settlement step. The [offline planner](rehearsal/v12-replacement/grouped.py)
also compares 17 currencies and smaller groups. The 17-currency
result and all elapsed times are models. The five-second assumption
excludes setup, parking, retries, rechecks, escrow, service restoration
and actual chain delays. Independent review, deployed pair identity,
wallet gas estimates with full padding, posting fees and real finality
remain open. Keep the direct budget. No helper is deployed or approved.

### Offline replacement and accounting checks

**E18 / Q03 / P06–P09 / P12–P13** · [Source hashes, methods and worked estimates](evidence/popl-integrity-20261230/OFFLINE.json) · [Replacement procedure](docs/OPERATOR_MANUAL.md#size-a-paused-v12-replacement)

**Replacement.** The [offline calculator](rehearsal/v12-replacement/remaining.py)
checks the selected V12 coordinator and six domain sources against the
reviewed compiler input. It counts unprocessed rows, tail pages and exact
direct calldata from supplied cursors. It checks matching frozen counts,
phases, slot roots at completion, snapshot root and individual backing
flags. Seven [new checks](rehearsal/v12-replacement/test_remaining.py)
include partial pages, changing page sizes, partial sales, long alias
lists, malformed snapshots and missing return legs.

| Start or confirmed checkpoint | Calls to commit | Calls to abort immediately | Calls to complete funding and abort |
| --- | ---: | ---: | ---: |
| Before freeze, 17 currencies | 6,054 | No freeze to undo | 6,078 |
| Before freeze, 65 currencies | 18,114 | No freeze to undo | 18,186 |
| Royalty export cursor 32,064 | 13,342 | 2 | 13,414 |
| Royalty import cursor 32,064 | 4,325 | 2 | 4,397 |
| Imported all rows, before `completeImport()` | 73 | 2 | 145 |
| Funded 36 of 71 legs | 36 | 38 | 108 |
| Abort started, returned 36 of 71 | Unavailable | 36 remaining | Unavailable |

Examples use 1,000 minted NFTs, one bucket, one alias, a 40-byte URI and
eight rows per page. Interruptions model the [previous 65-currency owner
layouts](evidence/popl-next-20261230/HOLDERS.json) with synthetic identities
and roots. With five seconds per confirmed call, the full 17-currency
abort would take 8 h 26 min 30 s. The 65-currency case would take
25 h 15 min 30 s. These are sensitivity examples, excluding retries,
parking and restart. Fees and timing are never inferred from the grouped
experiment. The tool cannot prove a private snapshot, backing or finality.

**LP accounting.** Six [asymmetric controls](rehearsal/popl-integrity/test_asymmetric.py)
used synthetic positions, growth and events with the exact-unit replay
from release `6f571e6d…`. They covered two fee intervals, wrapping growth,
opposite inventories at eight prices, a 19-to-20 raw-unit carry at the
24-hour boundary, a partial claim and new membership. The entrant received
none of the old two-bucket dust. Incorrect credits, unfunded dust and
seven deliberate balance discrepancies were rejected. These checks do
not execute Solidity or establish live asset behavior.

**Holder returns.** Four [composed planner checks](rehearsal/popl-dense/test_payout_review.py)
ran the release's planner, decoder and management review on synthetic
confirmed and latest responses. The initial fixture import failed source
admission. Loading the assembled packages first fixed the test setup.
A failing ID was isolated without losing the other ID under the same owner.
The 100,000 estimate and 125,000 padded value did not replace the
1,000,000 fixture transaction limit. A partial final count, ownership
change or block limit of 999,999 blocked the draft. Actual inclusion,
receiver behavior, wallet overhead and final receipts remain separate.
The release, signer, deployment and journals were unchanged.

### Full population and receipt recovery

[Evidence and limits](evidence/popl-dense-20261230/INDEX.json) ·
[Operator tool](scripts/reconcile-principal.py) ·
[Population](rehearsal/popl-dense/dense.py) · [Payouts](rehearsal/popl-dense/terminal_all.py) · [History](rehearsal/popl-dense/tape.py) ·
[Ready procedure](docs/OPERATOR_MANUAL.md#reconcile-a-ready-exit-before-another-payment)

| Package | What passed | What remains |
| --- | --- | --- |
| Q03 · P06–P09 | Continued 16 funded NFTs with 984 more, alternating ETH and fixed ZZZ. The final graph has 250 per bucket, 1,000 different share quantities, four mains and one residual. Checked both reward components in both currencies for every NFT, fee dust, buyback, compounding and backing before transfers, after four claims, at closure and after principal return. Totals include nine top-ups, six standalone harvests and two compounds across the reused and new portions. | Two synthetic owners and simulated markets. No live depth, ordering, sustained load, network pricing or new maximum-currency qualification. |
| P12 | Closed five positions and verified 32 allocation and 32 distribution calls. Transfers on both sides of payment preserved exact ownership. All 1,000 positive ETH/ZZZ allocations paid once, both outstanding totals zero. The [tool](scripts/reconcile-principal.py) identified 384 paid and 616 unpaid in an interrupted projection. Separate local receipts distinguish paid, deferred, zero and no-event cases. Twelve focused tests passed. | The separate-call baseline used 8,447 lab calls including setup. [Optional batched reads](#payout-pages-and-competing-wallet-histories) reduced that to 479. Qualify remote latency, fee limits and the real governance wallet. A receiver can still refuse payment. A successful gas estimate can cover zero payouts. |
| P17–P19 | 48 mined local transactions. The indexer rolled back an interrupted SQLite cursor update after block 38, reopened and reached 51. A tip checkpoint was correctly refused for 24-hour reads. A restored block 25 prefix with matching state and receipt roots left the full window. Two wallets, seven exited and three dormant cards matched actual balances, claims and earnings. Headless Chrome rendered all ten. | Synthetic creation boundary and initial ETH registration, final state reloaded from a private capture, intercepted browser GETs, missing USD prices. Verify genuine creation history, provider, finality, hosting and concurrent live performance. |
| P01 | Offline assembly `80c566ea…` adds just the reconciler to the previous manifest. Verified all 167 support files, 101 contract inputs, 38 keeper files, 11 website files and 2,168 SVGs. | Original lab runs keep their `bb6ecce4…` capture identity. No deployment, service adoption, public signer or seal. |

### 30 December four-bucket exit and wallet

[Recorded results and scope](evidence/popl-four-20261230/INDEX.json) ·
[Scenario entry](rehearsal/popl-four/four.py) ·
[Operator procedure](docs/OPERATOR_MANUAL.md#resume-a-four-bucket-exit-and-check-the-wallet)

| Package | New evidence | Remaining limits |
| --- | --- | --- |
| P06–P09 · Q03 / CF-DEP-01 | Activated 17 of 1,000 fixed-artwork NFTs across four funded buckets with one deposit target at a time. Checked seven top-ups, one residual, four standalone harvests, compounding, exact LP credits, partial ETH/ZZZ claims, dust and both reserves. A late Legendary earned no earlier royalties and received ×3 on new ETH and original-token receipts. Three stale target drafts failed. | Simulated depth and feeds, two final holders. This does not combine the earlier dense population with four full buckets, maximum currencies, live trading or actual fee qualification. |
| P12 | Five physical positions closed across four buckets. Resumed after two closes, three allocation boundaries and a payout interruption. Checked all 1,000 ordinals after every allocation and distribution batch. Raw principal matched all 17 positive payouts and 983 zero allocations. An ETH rejection deferred both legs of one NFT. Only its new owner received the retry. No remaining principal. Previously earned rewards and later royalties remained payable, with zero on repeat. | Simulated rejecting receiver and projected calls. A recipient can remain unable to accept funds. Retain the owner fallback and budgeted retry procedure. LP restart and harvesting stayed locked. |
| P17–P19 | Matched contract-backed cards and summary accumulation to the ledger through seven states. Reconstructed exact earnings checked against per-credit records, including the exclusive 86,400-second boundary. The reader previously accepted inconsistent LP, ETH, earnings and zero exit shares. The corrected release refused nine negative controls. Chrome rendered 49 card instances over ten pages, including an unpriced royalty token. | Known ownership selection, modeled logs, prices and history envelopes, intercepted GETs. No real indexer, receipt archive, provider, signing or hosting acceptance. A partial page establishes only a lower bound. |

In the 34 projected distribution calls, even the padded estimates fell below
usage at the reviewed gas limit. See [the gas procedure](docs/HOLDER_COLLECTIVE_EXIT.md).
The service and contract projections used the earlier assembly. Only the
website reader changed in the [new manifest](release/popl.json). Preserve
original capture identities. No new contract deployment or service adoption.

### 30 December accounting and permission checks

[Source and evidence index](evidence/popl-integrity-20261230/INDEX.json) ·
[Operator checks](docs/OPERATOR_MANUAL.md#check-accounting-across-contribution-targets)

The [release](docs/DEPLOYMENT_PREPARATION.md#fixed-artwork-release-candidate)
was reassembled offline. Only the pre-seal observer and history checker changed
in the service manifest. The graph projections retain the prior assembly
identity. Both assemblies have identical compiler output. No live adoption.

| Area | Verified | Remaining |
| --- | --- | --- |
| Q03 / CF-DEP-01 | [Two projections](evidence/popl-integrity-20261230/BUCKETS.json) each started with 999 active NFTs and reached 1,000 across two funded buckets with one contribution target. Recomputed gross fees from per-leg Q128 growth and shares from net added NAV across two activations, six top-ups, four standalone harvests and one compound. Checked 80/10/5/5, dust, both asset reserves, all share records and an ETH claim leaving ZZZ unchanged. The other bucket's sampled NFT earned only collective credit from the new venue. A stale target failed. | Two owners and synthetic depth. Opening shares, price bounds and swap outputs are inputs. See the [later four-bucket check](#30-december-four-bucket-exit-and-wallet) for owner changes and interleaved claims. Actual routes remain open. |
| Q04 | The old observer accepted a synthetic duplicate ETH registration. Four new checks include full 65-slot readback in the original four passes, using injected fixed-artwork records. Separately, the [guarded projection](evidence/popl-integrity-20261230/HANDOVER.json) checked the 39 runtime identities and both history passes with 29 Access and 29 module events, two accepted governance transfers and 11 negative cases. | Verify actual deployments, authorizations, independent archives, proxy powers and currency behavior. A matching inventory does not approve any token. |
| Q06 | [Contract and keeper checks](evidence/popl-integrity-20261230/RESET.json) showed that a ready observation survives revocation. An authorized replacement cleared it while paused. After resume the 599-second attempt failed and the new guarded adjustment succeeded at 780 seconds with 999 active rights preserved. Four unsigned worker cases covered success and revert on both sides of a journal write, RPC loss, delayed depth and incorrect sender or calldata. | These are separate projections and modeled receipts. Verify the real replacement signer, alert delivery, inclusion, fees and clean-host fencing before operation. |

### 30 December wallet and recovery checks

[Source and evidence index](evidence/popl-next-20261230/INDEX.json) ·
[Operator procedure](docs/OPERATOR_MANUAL.md#verify-shared-reads-and-recovery)

The offline assembly matched the new browser pins and existing compiler,
backend and keeper inputs. Historical proofs retain their earlier sources.
All three exercises were isolated. Production approval remains closed.

| Area | Verified | Remaining |
| --- | --- | --- |
| P17–P19 | [Chrome replay](evidence/popl-next-20261230/TABS.json) queued four tabs on the same recorded 1,000-NFT portfolio with 66 currencies and eight cards. Each completed 35 GETs in 34.279–35.554 seconds after admission. The last waited 105.001 seconds, finishing at 139.368 seconds. A cancelled fifth tab sent no GET. A busy read recovered once. All 140 accepted starts fit the real limiter on one key using recorded offsets. Transport checks stopped invalid retries, bounded them per GET and view and never repeated any preparation POST. | The 120-second limit applies per admitted snapshot. Verify distinct devices, changing heads, live ingress and provider latency separately. |
| P20–P21 | [Six Windows and Ubuntu cases](evidence/popl-next-20261230/KEEPER.json) matched. A delayed rebalance succeeded before revocation or reverted after it. A public harvest could still settle. With competing jobs enabled, outage, sender mismatch and insufficient depth preserved pending work. Interruption on each side of journal replacement recovered once. New sender dry runs left the old reset intact. | Confirm reset on-chain, fence signers and verify live delivery, independent host restore and actual fees. |
| P13 | [Commit and fully funded abort](evidence/popl-next-20261230/HOLDERS.json) matched every active NFT and 71 backing legs for both owner distributions. Delayed export/import resumed at cursor 32,064. The job wrapper refused stale work. Contracts refused repeat funding and returns after leg 36. | The [historical cost example](docs/CANONICAL_HANDOFF.md#owner-layouts-and-interruptions) cannot price the 18,114 or 18,186 direct calls from freeze. Qualify wallets, real escrow, finality, posting and downtime. |

### 19 December combined recovery and wallet checks

[Source and evidence index](evidence/popl-follow-20261219/INDEX.json) ·
[Operator procedure](docs/OPERATOR_MANUAL.md#recheck-the-current-release-under-interruption)

These isolated checks used the 19 December guarded assembly. The guarded graph,
keeper receipts, SeaDrop branches and HTTP history are separate fixtures.
No production inputs, signer or service were adopted.

| Area | Observed result | Remaining work |
| --- | --- | --- |
| P07, P20–P21 | [Guarded adjustment](evidence/popl-follow-20261219/WINDOW.json) accepted 300-second gaps. A 301-second gap rejected replacement. After fresh samples and a renewal during a 300-second delay, replacement succeeded. [Eight interrupted writes](evidence/popl-follow-20261219/PENDING.json) covered successful and reverted observations and adjustments on both sides of journal replacement. Recovery charged once. [Revocation](evidence/popl-follow-20261219/RECOVERY.json) preserved the pending intent through a provider outage and the confirmation wait. | Confirm inclusion, signer isolation, resets and independent host recovery in the operating environment. |
| P06, P08–P09, P19 | With two LP positions and one unreadable currency, NFT 1,000 activated and grew in both ETH→ZZZ and ZZZ→ETH contribution sequences. The prior owner could not claim after transfer. A blocked last payout reverted earlier payments. [Early recovery](evidence/popl-follow-20261219/CLAIMS.json) paid 3 then 6 entries. [Prolonged restriction](evidence/popl-follow-20261219/PROLONGED.json) paid 3, 2 and 2, produced no draft for the blocked pair, then paid both after recovery. Repeats paid zero. Both runs reconciled 1,000 individual rights in each of two currencies, backing across 65 royalty assets and both LP assets. | One external token model, two selected NFTs per preview. Qualify actual currencies, receiver behavior, provider errors, gas and fees. |
| P14–P15 | [Current sale reviews](evidence/popl-follow-20261219/SALE.json) matched eight unsigned mint branches and 20 rollback cases, including exact payment, delegated payer and reserved TEAM capacity. Royalty opening checked at sale end + 3,599, 3,600 and 3,601 seconds. | Synthetic fee of 250 bps. Obtain supported OpenSea publication and authentic responses for all three stages. |
| P17–P19 | [New Windows checkpoints](evidence/popl-follow-20261219/WALLETS.json) covered 1,000 NFTs and four concurrent wallets of 250 each. Final snapshot ages were 107.019 s and 80.014 s respectively. Every completed wallet passed 35 GETs, 17 earnings pages, 66 currencies, eight cards, 602 raw checks and the full 86,400-second history at one anchor. The four summaries summed to the single wallet’s LP and claimable ETH. | The original single-wallet run timed out at 25/35. The successful run used precomputed static input hashes in the synthetic provider and a private checked bytecode cache. It still required 5,076 POSTs. Verify actual RPC capacity, sustained concurrency, fresh production checkpoints and live consumer behavior. |

### 19 December release review

[Exact scopes, source hashes and 15 targeted methods](evidence/popl-audit-20261219/INDEX.json)
cover the changes since `2e1f1300`. One fixture initially looked for a future
handoff before it existed. The corrected test passed. The first market run
refused mixed import paths. The accepted run loaded the assembled modules
first. No public operations or changes to deployed environments took place.

| Packages | What the review established | Remaining decision or proof |
| --- | --- | --- |
| P01–P02, P11, P22 | [Compiled interface comparison](evidence/popl-audit-20261219/CALLS.json) matched all 101 inputs, 39 instance templates and 1,001 documented calls across 40 contract types, including argument and output shapes. The [25 compiler warnings](#published-compiler-and-holder-checks) have individual source locations and grouped dispositions. [Build limits](docs/DEPLOYMENT_PREPARATION.md#check-the-compiled-interface) still apply. | Independently reproduce the build and actual initialization arguments. Verify final identities, authority history and each role in operation. A matching selector does not establish authorization. |
| P03–P05 | Traced how the execution context separates placement from valuation and validates the final marks. The market scenario uses synthetic depth. No new provider or fee claim. | Select pool and routes, qualify independent sources, post-withdrawal depth, finality, complete fees and archive capacity. |
| P06–P10 | [Two-position rehearsal](evidence/popl-audit-20261219/HARVEST.json) crossed the residual and returned. Both fee assets reconciled to individual, collective, compound, buyback and dust. A second collection paid zero. A failed last entry unwound two LP debits. A transfer changed who could claim. Recovered royalty units were 2, 1 and 0 for the three checked NFTs. | 999 active and one dormant, simulated trading and an unreadable mock. This does not certify all currencies, route sizes, prolonged volatility or maximum gas. |
| P12–P13, P17–P18 | [Receipt-bound history](evidence/popl-audit-20261219/HISTORY.json) reconciled 1,000 NFTs, 900 active, 65 wallet pages, two completed transitions and two aborts over three epochs. Full day and lifetime totals survived restore. Exit settlement and canonical backing rely on earlier evidence. | The history run preceded three sale-tool edits. Its reader sources are byte-identical. Use a new reviewed checkpoint. Qualify production RPC latency, actual replacement peers, settlement, escrow and off-host recovery. |
| P14–P16 | The sale review checks the last local mint commitment at its own revision, earlier public field widths, canonical URI encoding and incompatible self-recipients. The assembled website inventory matched 2,168 images. | Genuine three-stage checkout, receiver compatibility, settlement, content availability and marketplace refresh remain open. |
| P19–P21 | Reviewed draft and claim limits, pending-first keeper recovery and harvest priority. [Unsigned scheduler](evidence/popl-audit-20261219/SCHEDULE.json) exercised all 241 delays and 57,840 previous-delay combinations. An observed reversal, return inside or 301-second gap prevented immediate execution. | Synthetic immediate observations only. Qualify actual inclusion delays, contention, restart, alerts, off-host recovery and sustained operating cost. Public signing disabled. Production wallet path undecided. |
| P23 | No Solidity, permissions, NFT entitlements, budget, public configuration or journal changed. | Independent audit, remediation, release freeze, closed deployment, readback, sealing and opening remain separate decisions. |

### Wallet qualification

Use [HTTPS wallet qualification](#https-wallet-qualification) for the current
package. The following 35-GET Ubuntu results retain their original code
and synthetic provider scope.

[Final isolated Ubuntu trials](evidence/v12-integrity-20261213/INDEX.json) used a synthetic loopback provider. All 175 GETs and worker records passed after fixing concurrent log writes. Each wallet included 17 earnings pages, 66 currencies, eight NFT and earnings pairs, 602 independent getters and 86,400 seconds of raw history. Totals matched the earlier runs. The [first concurrent refusal](evidence/v12-integrity-20261213/FIRST.json) remains part of the evidence.

| Workload | HTTP POSTs | Accepted RPC methods | Elapsed | Final snapshot age | Remaining |
| --- | ---: | ---: | ---: | ---: | ---: |
| A2 · 1,000 NFTs in one wallet | 5,076 | 31,660 | 84.575 s | 85.321 s | 34.679 s |
| A1 · Four simultaneous 250-NFT wallets | 14,257 | 90,640 | 94.282 s | 95.181 s | 24.819 s |

Historical `--integrity` trials used **122,301 attempted methods** including A1's interrupted preflight. Use the [capacity calculator and provider procedure](docs/OPERATOR_MANUAL.md#screen-a-robinhood-wallet-provider). Earlier [regional samples](evidence/v12-regional-20261213/INDEX.json) cover narrower reads. Keep 1,024 logical calls and 2,048 POSTs per request, 25/30-second worker limits and a 120-second view. Those older 35-GET clients sharing one admission key would need at least 128 seconds. Preserve rate limits, reconcile identity and backoff, and measure complete views on an approved plan.

### Evidence by release

| Evidence | Proven scope and next boundary |
| --- | --- |
| [V12 build](evidence/fixed-artwork-20261212/INDEX.json) · [inventory](docs/WORKLOAD_COVERAGE.md#fixed-artwork-v12) | The call sheet covers 948 functions, 40 constructors and 13 receive hooks. Inventory is a review checklist. It cannot certify runtime behavior or independent audit. |
| [V12 replacement at full NFT and currency counts](evidence/v12-replacement-20261214/INDEX.json) | From the same day-ten cohort, parked both LP legs and relayed 72,104 rows into a synthetic empty importer. All 71 positive legs reconciled. The same funded state led to two separate outcomes, each with matching rights and four owner payouts. One bucket, one alias and two holder addresses. No constructor, approval, seal or network fee qualification. |
| [Local V12 construction and recovery](evidence/fixed-artwork-launch-20261212/INDEX.json) | Unsealed local rehearsal with 44 receipts, 39 instances and 124 checks. Three NFTs exercised commit and funded abort. At 1,000 NFTs even one bucket has modeled lower bounds of 6,054 or 6,078 calls with 17 royalty currencies and 18,114 or 18,186 with 65. Budget exact paths separately. |
| [Sale and artwork](evidence/v12-audit-20261213/CHECKS.json) | Of 10,521 partial-fill combinations, a supply-only solution overreleased in 10,020. The 4,000 evolution lookups resolved to 2,168 distinct tracked files. Market delivery, settlement and actual rendered content need separate proof. |
| [V12 operator and keeper](evidence/v12-operations-20261213/INDEX.json) | Earlier scoped readback covers 19 runtime pins, 14 Policy2 reads and 45 or 46 LP and authority reads. A correct selected grant cannot exclude hidden authority. |
| [V12 pre-seal checks and fee accounting](evidence/v12-preseal-20261213/INDEX.json) | 25 focused Python methods including injected graph and permission histories. Three prior LP characterization cases, four guarded cases and 36 arithmetic comparisons. Separate compiler delta passes 49 size gates and 235 ABI and storage comparisons. Manager has 546 creation bytes free after arguments. No live authority, dependency, gas or deployment approval. |
| [Guarded LP gas](evidence/v12-guard-gas-20261213/INDEX.json) · [dependency controls](evidence/v12-guard-dependencies-20261213/CONTROL_REVIEW.json) · [two-position accounting](evidence/v12-guard-maintenance-20261213/INDEX.json) | Robinhood block 137304670 matched five external runtimes, seven reads and 15 empty proxy slots. The guarded executor and manager on historical Q03 state preserved 443 ordered entry events. Four cold estimates peaked at 27,648,021/32M with 20% padding. Compound and guarded consolidation peaked at 11,246,704/24M with 25%. Two additional isolated tests checked both legs and reserve backing. Synthetic market, earlier mint and direct callers. This comparison predates the full-graph rehearsal below. |
| [Guarded V12 graph](evidence/v12-guard-graph-20261213/INDEX.json) · [gas](docs/ROBINHOOD_GAS.md#populated-guarded-v12-graph) · [controls](evidence/v12-guard-graph-20261213/REFUSALS.json) | 39 runtime instances, 124 operating reads, 1,000 fresh mints, 999 incumbent activations, two owners and two LP legs. Six direct estimates fit 32M/20% or 24M/25%. Both debts, shares, fee books and 65,000 NFT/currency cells reconciled per view. Recovery after one or 64 failed reads preserved opening rights. Eleven invalid inputs refused, including four late rollbacks. Initialized synthetic state, no guarded constructor execution, live authority history, public deployment or sealing. |
| [Guarded build](evidence/v12-guard-release-20261213/INDEX.json) · [controls](evidence/v12-guard-release-20261213/CONTROLS.json) | Reconstructed 101 sources, 235 ABI and storage checks, 49 size gates, 25 creations, 19 bindings and 124 planned reads. Governance-only change altered Access constructor and reads while all 39 projected runtimes stayed identical. Review identity only. |
| [Guarded V12 lifecycle](evidence/v12-lifecycle-20261213/INDEX.json) · [authority](evidence/v12-lifecycle-20261213/AUTHORITY.json) · [move](evidence/v12-lifecycle-20261213/MARKETS.json) | Separate synthetic branches from the pinned population. Eighteen authority actions and 14 refusals. Four occupied slots, one alias and 1,000 ordinals checked. A two-leg move to one main used 12,035,635 padded gas. Both directions verified 300 vs 301 seconds, disagreement reset, operator geometry changes and ordinary one-leg rebalances. |
| [Terminal](evidence/v12-lifecycle-20261213/TERMINAL.json) · [1,000 payouts](evidence/v12-lifecycle-20261213/PAYOUTS.json) · [claims](evidence/v12-lifecycle-20261213/REVENUE.json) · [burns](evidence/v12-lifecycle-20261213/RESERVE.json) | Separate 999-active and 1,000-active branches. Two positions closed with zero final fees. Verified individual raw amounts, failed receiver, fallback, transfer and zero remaining totals. From the same unpaid projection, separately verified a 32-entry claim, 1,501 wei across 1,500 tickets and both ZZZ burn paths with principal still backed. |
| [Positive final harvest](evidence/v12-lifecycle-20261213/CLOSING_FEES.json) | A new two-way trade path returned to the original spot. Verified the final 80/10/5/5 split plus 9 wei and 17 raw ZZZ units assigned to incumbents, the exact compound addition to principal, every allocation and both reward claims after transfer. The 999 active NFTs overlap the earlier fixture. |
| [Replacement](evidence/v12-replacement-20261213/INDEX.json) | 2,700 cursor boundaries, 64 page combinations and 15 refusals. One bucket and one alias, 65 royalty assets, two LP assets and 1,000 NFTs give 72,104 rows and 71 funding legs. Counts only. |
| [Website contributions](evidence/popl-readiness-20261218/ENTRY.json) · [procedure](docs/OPERATOR_MANUAL.md#recheck-a-contribution-after-a-change) | Six unsigned website → API → guarded Entry projections with two LP positions and 66 descriptors. Interleaved owner reviews, fresh ETH and ZZZ activation, growth through Enhanced, 5 USD growth, exact ZZZ allowance consumption, changed calldata and value refusals, previous-owner refusal and market divergence. All six matched actual projected marginal LP, net USD and issued shares. Peak padded estimate 27,648,878 of 32M. Earlier mixed imports and a combined portfolio read failed. Fresh bounded branches passed separately. No live wallet, settlement, market liquidity, paid fees or marketplace refresh proof. |
| [Settings and boundaries](evidence/popl-readiness-20261218/CONTROLS.json) · [procedure](docs/OPERATOR_MANUAL.md#restore-settings-and-check-pending-work) | Mapped all 90 restricted selectors. Successful projections covered 52 governance methods and both nominee acceptances, including execution-source disable only. Restored controls and verified compound, harvest, pending geometry, replacement of both LPs and cooldown. Matched all 1,000 ownership and share records. The pre-mint fixture exercised 10 mints, the one-hour boundary, later activation, 7 + 10 wei explicit allocation and exact payout. The separate positive-weight case allocated 2,996 opening units without governance reassignment. Verify actual feeds, optional converter dependencies, sale publication, authority wallet, operating configuration and lifecycle actions separately. |
| [Replacement earnings](evidence/popl-readiness-20261218/HISTORY.json) · [procedure](docs/EARNINGS_CHECKPOINTS.md#validate-each-replacement-attempt) | Corrected matching of freeze and terminal events. Four malformed transitions and two invalid destinations were refused. A valid retry preserved credits. New schema 3 checkpoint and restored databases matched an independent whole-unit model over three synthetic epochs with two aborts, two replacements, four ownership transfers, conversions and claims. 65 pages covered 1,000 NFTs, 900 active, across 64 wallets. The complete 86,400-second window excludes the exact lower boundary. A missing retirement receipt blocked history until restored. The [existing contract proof](evidence/v12-replacement-20261214/INDEX.json) separately covers funded abort and 71 backing legs. No live provider, target fees, escrows or cutover approval. |
| [Interrupted exit](evidence/popl-continuity-20261218/EXIT.json) · [procedure](docs/OPERATOR_MANUAL.md#resume-an-interrupted-holder-return) | Continued the pinned day-1,095 synthetic portfolio. Closed both positions with positive fees, verified 1,000 active NFTs with unequal LP shares, 32 allocation calls and 34 distribution calls including retries. Rebuilt progress after 320 payments. A rejected payment moved neither asset. After transfer, the new owner received the unpaid principal once. Both remaining counters and balances reached zero. A subsequent transfer and claim paid accrued LP and old plus new royalties once. This branch had two final beneficiaries, no dormant NFTs and no actual signatures. |
| [Current writer recovery](evidence/popl-continuity-20261218/HISTORY.json) · [procedure](docs/OPERATOR_MANUAL.md#recover-missing-or-inconsistent-history) | Fixed a log-query branch race and a cursor ahead of an empty block table. Three new regression methods passed including shorter retries. A transaction abort before cursor commit rolled back. A 56-block depth limit refused a 57-block fork. Within policy, the orphaned transfer disappeared. Missing credits caused a hard LP reconciliation error. A clean rescan indexed 6,400 logs. Fresh checkpoint, backup and restore matched 1,584 independently calculated raw components across four wallets, 1,000 NFTs, 66 assets, 68 pages and both time windows. The first harness expected a softer failure and was corrected. Synthetic RPC, no timing or live-provider qualification. |
| [Permissions and handover](evidence/popl-continuity-20261218/ROLES.json) · [procedure](docs/OPERATOR_MANUAL.md#transfer-authority-without-leaving-old-grants) | Reviewed 71 governance, 10 bootstrap, 2 nominee and 7 keeper entries against the guarded ABI and management list. Seal was static only. 259 minimal-input refusals plus two handover refusals in the isolated projection. Cancelled-import recovery stopped at its lifecycle guard. A pending mint nominee could accept after handover. On the alternative branch the new governor cancelled it and revoked stale grants. The harness initially compared the instance map with the runtime digest. Each now uses its own pin. No assurance of actual wallet recovery, pre-seal configuration or every valid parameter combination. |
| [Release restore](evidence/popl-integration-20261218/RESTORE.json) · [procedure](docs/OPERATOR_MANUAL.md#verify-the-assembled-release-before-adoption) | Added the omitted indexer writer to the manifest. Reassembled 101 contract inputs, 166 supporting files, 11 website files and 2,168 SVGs. Reused the same 38 keeper sources. A fresh private synthetic checkpoint at 21 and restored history through 99 matched four owner summaries and 68 earnings pages at 1,000 NFTs and 66 descriptors. Each reader verified its own configuration identity. No performance, provider, successor or off-host claim. |
| [Three-year accounting](evidence/popl-integration-20261218/YEARS.json) | Continued the projected 999-active guarded state. Six replacements in order 1→2→1→2→2→1→2, five standalone harvests, one compound, the last activation and five top-ups. Independent LP replay at ten checkpoints and 65,000 royalty comparisons. No earlier receipts credited to the newcomer during recovery. Time jumps and synthetic prices limit the result. |
| [Joined claim review](evidence/popl-integration-20261218/CLAIMS.json) · [procedure](docs/CLAIM_PLANNING.md#rehearse-claims-and-recovery-together) | Two NFTs, 134 ledger cells. The frozen-currency batch reverted atomically. Replanned 3 ETH entries, then 8 including optional dust after recovery. The 61 unpriced entries cleared in 16, 16, 15 and 14 under a stricter lab fee ceiling. Repeats paid zero. Chrome rejected 24 altered inputs across six plans. The keeper read both LP IDs without journal adoption. Unsigned projections and intercepted review modules only. |
| [Initial PoPL assembly](evidence/popl-release-20261218/RELEASE.json) · [procedure](docs/DEPLOYMENT_PREPARATION.md#fixed-artwork-release-candidate) | Assembled 101 compiler sources, 49 size records, 165 supporting files including the unchanged 38 keeper files, 11 website files and 2,168 SVGs. Reconstructed 80 management layouts and checked a synthetic unsigned mode review. Three missing-input plans remain blocked. Synthetic checkout covers all three phases. Real platform, final graph, operating adoption and approval remain open. |
| [Claim all](evidence/popl-release-20261218/CLAIMS.json) · [individual checks](evidence/popl-release-20261218/INDIVIDUAL.json) · [website](https://github.com/ABEF/AAA-website/tree/35974597c6acbc519caf82dc26c65621f907690f/v12) | Seven simulated plans and 32 controls. Kept 16 healthy ETH entries from 32, reduced four to two on gas limits, combined twenty $0.05 entries and checked 6/18 decimals, optional small and unpriced balances. Synthetic dormant discovery and five individual actions are separate. No live timing, signing, settlement or rollout. |
| [Claim groups](evidence/v12-claims-delivery-20261218/CLAIMS.json) · [website](https://github.com/ABEF/AAA-website/tree/86e3585089c4a564b373719d3313091236cbf686/v12) · [single actions](evidence/v12-claims-delivery-20261218/INDIVIDUAL.json) · [procedure](docs/CLAIM_PLANNING.md#reproduce-the-isolated-v12-checks) | Six real planner responses using simulated balances, faults and gas. Chrome checked a 32-entry preview across 16 NFTs, smaller batches or refusal, independent image retry and a wallet change. 26 controls include 32/32/2 paging, a missing balance recovering to zero and reordered rows. Five individual previews rejected owner changes. The earlier 1,000-dormant scan predates the funded cursor fix. No live timing, signing, settlement or rollout. |
| [Royalty transfers](evidence/v12-claims-delivery-20261218/PAYMENTS.json) · [replay](rehearsal/v12-claims-delivery/payments.py) | A token without a return value paid correctly in isolation. Six mixed claims rolled back the first successful leg on freeze, sender or receiver restrictions, false return, false success or short delivery. The former owner and a frozen transfer were refused. After 31 days the current owner received the exact remaining entitlement. Both repeated claims paid zero. Isolated call overlays only. Admission and sustained behavior remain open. |
| [Renderer](evidence/v12-claims-delivery-20261218/RENDERED.json) · [gateway](evidence/v12-claims-delivery-20261218/GATEWAY.json) · [procedure](docs/ARTWORK_PUBLICATION.md#verify-artwork-recovery) | 4,000 evolution and 1,000 LP-exited lookups matched the candidate root. Chrome verified 5,000 example metadata reads and decoded 5,000 fallback images across 2,168 files. Nine fault and recovery controls. The first run rejected example JSON as SVG. The corrected transport checks each type separately. No public pin, real gateway availability, live tokenURI or OpenSea acceptance. |
| [First activation](evidence/v12-rights-20261216/OPENING.json) · [replay](rehearsal/v12-rights/opening.py) | Reconstructed the first 999 activations from zero using 1,320 pinned receipts. Reconciled the initial population and eight later checkpoints across 100 retained actions, activation 1,000, growth, individual and collective credits, rounding, reserve releases, partial payouts and one ↔ two legs. The first reporting attempt lacked a fixture timestamp. The corrected comparison uses the pinned time. Single synthetic bucket, issued shares and gross collections as inputs, pinned merge state. |
| [Overlapping failures](evidence/v12-rights-20261216/OUTAGES.json) · [replay](rehearsal/v12-rights/outages.py) | Separate 180-day projection from the original two-leg population. Three simultaneous unreadable currencies, one healthy control, one repeat failure, recoveries on days 8, 45 and 180. The entrant received no earlier units. Checked 4,000 balances independently and backing across all 65 currencies. Mixed failure rolled back. ETH activation and ZZZ growth used 26,544,568 and 12,303,189 padded gas. One lab token implementation. |
| [LP settlement](evidence/v12-rights-20261216/SETTLEMENT.json) · [replay](rehearsal/v12-rights/conversion_rights.py) | Continued the recovered branch. The aligned quote failed the 1% floor. After a controlled price change, 32 NFT conversions used 21,868,398 padded gas under 24M. Reconciled 4,000 components and direct credits, transfer, former-owner refusal, new-owner payment and zero repeat. Royalty state stayed unchanged. No live venue qualification. |
| [Two-block previews](evidence/v12-rights-20261216/PREVIEWS.json) · [source](https://github.com/ABEF/AAA-website/tree/843b72d620ca89da3696702cc0792a2f8a04a90c/v12) · [replay](rehearsal/v12-rights/moving.mjs) | Rechecked the affected 1,000-NFT, 66-descriptor, eight-card reader and 86,400-second history. Five same-block and five later-block previews plus two claims without a USD quote passed. 28 negative cases refused. Chrome checked the five later-block forms and rejected a transferred NFT. One preparation with zero or two additional fixed-block reads. Synthetic HTTP responses only. No live timing, finality, signing or adoption. |
| [Offline IPFS root](evidence/v12-delivery-20261216/CAR.json) · [reproduction](docs/ARTWORK_PUBLICATION.md#reproduce-the-offline-v12-content-root) | Matched the private archive and independent UnixFS reader across 5,587 blocks, 5,571 files, 1,000 assignments and 4,000 image lookups. Checked all 2,168 scheduled SVG digests against the site. No upload, pin, gateway, base URI binding or marketplace check. |
| [Browser and previews](evidence/v12-delivery-20261216/WEB.json) · [source](https://github.com/ABEF/AAA-website/tree/1cf2e3e52e286cedc4ae0ce52509b353e275f2cf/v12) | Reused the original synthetic 1,000-NFT, 66-descriptor, eight-card responses in Chrome. Verified 35 GETs, raw 24-hour and lifetime components, 48 focused refusals, lifecycle UI variants and five unsigned form previews. The initial text assertion compared CSS uppercase to mixed case and now checks the actual label. After adding dormant-income checks, the final replay took 931 ms locally. Separate one-card form models used current Python outputs against injected state. No live latency, provider, signing, recovery or rollout claim. |
| [Sale and content](evidence/v12-sale-content-20261213/INDEX.json) · [order](evidence/v12-sale-content-20261213/ORDER.csv) | Verified 5,569 Git assets, 5,571 private archive members, 1,000 tokenURI reads, 4,000 evolution previews and 2,000 unavailable or exited previews. Eight synthetic checkout successes and 20 refusals. No upload or platform access. |
| [Consumer](evidence/v12-consumer-20261213/INDEX.json) · [guarded reads](evidence/v12-lifecycle-20261213/WALLET.json) | Original V12 JS fixture with 1,000 NFTs, 66 descriptors, 17 earnings pages and eight cards. Separate guarded comparison of 154 raw getter results including 105 sealed binding words. No combined live-browser claim. |
| [Earlier keeper](evidence/v12-ops-review-20261213/INDEX.json) · [recovery](evidence/v12-ops-review-20261213/recovery.json) | Five unit templates and 37 Python dependencies. Guarded decision used 267 of 512 calls. Eleven interruptions retained exact pending bytes and four terminal results advanced once. No operating journal or service used. |
| [Earlier unsigned V12 keeper](evidence/v12-keeper-20261213/INDEX.json) · [Ubuntu restart](evidence/v12-keeper-20261213/RESTART.json) · [missing hash](evidence/v12-keeper-20261213/DISCOVERY.json) | 38 exact sources and 16 new focused tests. Guarded Anvil simulation covered compound and harvest. Ubuntu replay used synthetic RPC data, a process interruption, fresh files, backup rotation and an ambiguous alert acknowledgement. Both recovery paths retained the orphaned intent, booked the confirmed cost once and refused nonce drift. Two earlier harness failures remain recorded. Offline verification accepted both exact trees and rejected a wrong pin, missing file and changed bytes. No live adoption, independent host or public transaction. |
| [V12 repeated adjustments](evidence/v12-continuity-20261214/INDEX.json) · [21 days](evidence/v12-continuity-20261214/JOURNEY.json) · [staggered](evidence/v12-continuity-20261214/STAGGERED.json) | Separate synthetic call-only scenarios on the guarded graph. The 999→1,000 active case carried eight top-ups through 1→2→2→1→2→2→1→1→2, three harvests, compounding and two holders' LP claims. Peak padded entry 26,986,707 of 32M and replacement 14,711,445 of 24M. The independent ten-mint branch reached six active over 21 days with five ETH royalty checkpoints. The single wide trader move failed with the test actor's shared error. The four-trade variant used the verified day-eight prefix. Its inherited `initial_merged` label is incorrect for this sparse branch. It used the authenticated genesis and day-eight overlay. See the follow-up below. |
| [Large market move](evidence/v12-market-move-20261214/INDEX.json) · [recovery](evidence/v12-market-move-20261214/RECOVERY.json) · [rounding](evidence/v12-market-move-20261214/COMPARISON.json) | The synthetic trader reverted at its final price check. The single order needed 12,596,214.959996192717664475 ZZZ against a 12M ZZZ cap. The swap rolled back and left the separate allowance available. Two independently sized test orders reached the target with zero allowance left. The pending mode change reopened both legs after cooldown. The sixth NFT then activated with ZZZ. Compared with four trades, pool-wide balances differed by one raw unit of each asset, fully explained by rounding. NFT rights, harvested fees, reserves and replacement positions matched. No ordinary-trigger, production depth or launch approval claim. |
| [Interruptions](evidence/v12-continuity-20261214/INTERRUPTIONS.json) · [both legs outside](evidence/v12-continuity-20261214/OUTSIDE.json) | A mixed residual, old owner, expired approval review, feed loss, 301-second gap and reversal during jitter were checked across 15 simulated days. A separate week allowed ZZZ activation and ETH growth into a one-sided main without recentering. Entry can leave capital outside fee range. Backend preparation now checks actual gross main debts, same-block policy and ticks, governed warnings and full-width wei. New source and checkpoint review required before adoption. |
| [Guarded V12 offline admission](evidence/v12-guard-admission-20261214/INDEX.json) | Fresh unsigned plans match 39 constructor hashes including two independently supplied getter values. Separate populated control matched all 39 runtimes with 1,166 immutable substitutions, five reviewed dependency pins, 26 backend and 22 keeper roles plus idle budget. Five planner and 14 consumer or observer refusals. Permission filters cover Access, 38 other instances and NFT-keyed SeaDrop. No actual history, deployed readback or adoption. |
| [Guarded static review](evidence/v12-guard-static-20261214/INDEX.json) | 598 Slither records. 181 contexts reviewed including all 55 manager or executor references, 417 direct matches carried over. Internal dispositions retain 202 accepted risks. Dependency findings excluded. No independent audit or full compiler proof. |
| [Overlapping faults](evidence/v12-cohorts-20261214/INDEX.json) · [LP model](evidence/v12-lp-oracle-20261214/INDEX.json) | Ten synthetic days, two holders, one pool, 100 simulated actions. Activation during two faults, growth while one persisted, recoveries on days 2 and 7. A failed mixed claim rolled back. All 4,000 LP components matched the independent calculation and 65,000 original-currency balances matched reconstructed storage. The model detected three injected one-unit errors despite conserved totals. Governed geometry changes exercised both directions. Separate from ordinary timed triggers and the 730-day sample. |
| [Two-position aging](evidence/v12-aging-20261214/INDEX.json) | Five harvests and four compounds over 730 simulated days. Two owners, 999 to 1,000 active NFTs, transfer, partial claims, 65 royalty books backed. Compared every NFT for the recovered currency. Padded gas peaks of 26,772,929 for activation, 12,600,416 for growth, 11,209,298 for compound and 1,063,833 for selected claims. Synthetic jumps do not prove continuous operation. |
| [Alternating price moves](evidence/v12-turnover-20261214/INDEX.json) · [rounding](evidence/v12-turnover-20261214/MINT_DEBT.json) · [NFT checks](evidence/v12-turnover-oracle-20261214/INDEX.json) | Continued from day ten, alternating directions on days 11–14 with both positions, ETH and ZZZ top-ups for NFT 1,000 and two harvests. Four mid-window actions credited fees before replacement. Six smallest units of each asset reconciled to mint rounding. Eight independent book snapshots and the final 1,000 LP values and 4,000 reward components matched. Peak padded replacement 14,735,077 of 24M. |
| [Market risk](evidence/v12-market-risk-20261214/INDEX.json) · [attribution](evidence/v12-market-risk-20261214/ECONOMICS.json) · [external depth](evidence/v12-turnover-depth-20261214/INDEX.json) | Each adjustment reduced marked principal by 24.20–29.52 bps at its own unchanged prices. At opening prices, principal plus funded LP rewards net of additions changed by −$13,264.00 on $108,298.50. This includes inventory changes. The keeper also traded in this fixture. Doubling depth improved the first result by $5.65. Thinner depth was modeled only. |
| [Paired V12 reversals](evidence/v12-compare-20261214/INDEX.json) · [90% NFT checks](evidence/v12-compare-rights-20261214/THRESHOLD.json) · [48h NFT checks](evidence/v12-compare-rights-20261214/INTERVAL.json) | Reused 85% / 12h, changed one setting at a time. Identical ETH and ZZZ top-ups, reference marks and absolute market targets. Both alternatives matched all 1,000 final LP values and 4,000 individual and collective reward components each. Initial-price changes net of inputs were −$13,264.00 baseline, +$3,168.09 at 90% and −$6,827.17 at 48h. The original targets favored waiting. |
| [Low-swap study](evidence/v12-low-swap-20261214/INDEX.json) · [paths](evidence/v12-low-swap-20261214/PATHS.json) · [sensitivity](evidence/v12-low-swap-20261214/SENSITIVITY.json) · [matched portfolios](evidence/v12-low-swap-20261214/LEGS.json) | Reused three 85% / 12h controls. Checked 36 new paths with 93 replacements and 39 timing or post-swap margin variants. At 1, 5 and 40 ETH, centered replacement with zero or ≤5% gross trading produced no adjustments. An asymmetric variant improved smaller cases on this path but trailed passive LP by 9.79% in one 40 ETH timing run. Of 216 one-step cases, 193 failed an optimistic depth bound, 15 needed no swap, two more fit an alternative search and six remain unresolved. No V12 policy, execution, gas or admission change. Q01, P04 and P10 remain open. |
| [External rebalance venues](evidence/v12-venues-20261214/INDEX.json) · [quotes](evidence/v12-venues-20261214/QUOTES.json) · [capacity bounds](evidence/v12-venues-20261214/BOUNDS.json) | At block 137,590,000 two providers agreed on all 102 keys and 80 probes. Of 46 fee-compatible external pools, four had open liquidity and one was price-aligned. Even optimistic free output failed to support the minimum main allocation. No alternative passed at the 154 historical blocks for each of three sizes. A synthetic continuous book passed, with no live price, venue, gas or release approval. Q01 and P04 remain open. |
| [Historical ETH/ZZZ comparison](evidence/v12-history-20261214/INDEX.json) · [market archive](evidence/v12-history-20261214/HISTORY.json) · [results](evidence/v12-history-20261214/COMPARISON.json) | Reconstructed 9,500 primary events and used 52,204 secondary swap marks for research. Compared three policies on 51 days plus 2 h 39 min, with 23 paired cases and seven missing-feed controls. At 0.1 ETH, 85% / 12h led four of five timer draws. Depth and execution checks blocked most larger cases. Secondary market unqualified. Modeled gross fees, holder balances and elapsed exposure exclude paid gas and feedback into future order flow. Keep P04 and P10 open. |
| [Additional paths](evidence/v12-strategies-20261214/INDEX.json) · [closing differences](evidence/v12-strategies-20261214/RESULTS.json) · [delayed settlement](evidence/v12-strategies-20261214/CATCHUP.json) | Three further paths per policy from day 11, including the first decision in every comparison. The 90% trigger beat 85% on the fall and lost on the rise and wider reversal. The 48-hour cooldown's $275.46 apparent advantage on the wider reversal disappeared at the delayed adjustment. Checked bucket and holder rights on these paths. No full per-NFT reread on the continuations. Real activity, costs, inclusion and market selection remain open. No policy change. |
| [Keeper replacement](evidence/v12-rotation-20261214/INDEX.json) · [independent reference and roles](evidence/v12-market-risk-20261214/DISAGREEMENT.json) | Windows unsigned writer settled an earlier success, a paid revert and a public harvest once each in separate models. Missing hash or receipt held the original bytes. In projected V12 calls a reference reversal canceled submission after 270 seconds of jitter. Restart preserved the reset requirement. Revocation blocked protected calls and left public collection available. The new key could use the existing window on-chain. No reset receipt, physical host change or signer exercised. |
| [Keeper outage on Windows](evidence/v12-keeper-faults-20261214/INDEX.json) · [Ubuntu 24.04](evidence/v12-keeper-faults-20261214/UBUNTU.json) | Identical results after a simulated 152-minute outage. Two healthy pending checks returned to 240 seconds. Three receipts including one paid revert charged exactly once. Conflicting header refused, unknown hash held for review, interrupted writes recovered, gas and daily spending limits enforced. No real fees or service adoption. |
| [Earlier cadence release](evidence/v12-continuity-20261214/CAPTURE.json) · [timing](evidence/v12-continuity-20261214/CADENCE.json) · [Ubuntu](evidence/v12-continuity-20261214/UBUNTU.json) | Same 38 names, new source pin. Simulated compound and harvest, zero submissions. The four-week model had 55 eligible adjustments. With pending reloads it handled 203 simulated receipts instead of 170 and never exceeded 241 seconds between recorded samples. Five new keeper timing checks passed. Both source releases verified separately and failed cross-selection. No real-time soak, physical host recovery, production provider, signer or live trading qualification. |
| [Read and history source](evidence/v12-backend-20261213/INDEX.json) · [latest reader](evidence/v12-integrity-20261213/INDEX.json) | Source integration and bounded replay exist. Mint identity, opening time, ticket eligibility, LP receipt sequence, exit phases, reconnect and final expiry checks advanced. Require fresh matching runtime, catalogue and checkpoint review before any use. Do not relabel old checkpoints or journals. |
| [Earlier Q03 gas](https://github.com/ABEF/AAA/blob/ed636580b72875d9f69d8d3cf1ec5d71b553fc2e/reports/CURRENT_REVIEW.md#q03-real-contract-composition-follow-through) · [mixed claims](https://github.com/ABEF/AAA/blob/ed636580b72875d9f69d8d3cf1ec5d71b553fc2e/reports/CURRENT_REVIEW.md#q03-mixed-claim-planning-and-settlement) | Earlier bitmap cases peaked at 27,622,400 padded gas for contributions. A selected 32-entry claim used 6,494,308. Retain the 32M contribution, 24M maintenance and 12M claim profiles with full 20%, 25% and 20% padding respectively. Earlier profiles and fallback defaults retain their own scopes. |

### Operating limits and accepted risks

- **L01, L06, L07, L15.** Additional compounding waits are keeper software controls. An authorized key can run other software. Revoke a compromised key. Sampled checks cannot prove continuous prices or prevent all trading manipulation. Loss caps are per operation. Explicit paused governance exceptions can cause severe loss.
- **L02, L04, L14.** Unallocated royalties can exist before opening, with no eligible holder or without an admitted currency. Governance allocation uses eligible weights at inclusion. A review hash does not freeze that cohort. Royalties stay in the original currency. Raw fixed-ZZZ LP claims remain available separately from ETH conversion.
- **L03, L13, E20.** Broken tokens or rejecting receivers may prevent payment. An atomic ETH and ZZZ return can defer both legs. Preserve backing and current-owner retry rights.
- **L05, CLP-20.** Split complete 20-unit fee baskets 80/10/5/5. At a weight-change barrier, assign the sub-20 remainder to incumbent individual shares. Released compound or a raw residual close can exceed the idle limit. Reinvest or consolidate separately before accepting new funds.
- **L08, L09, L10, L11, L12.** Verify nonempty, correct content, fixed token, dependencies, sale deadlines and irreversible settings before sealing. An expired mint end cannot simply be reopened. Test the exact equality boundary. Four historical bucket slots, final exit and retirement are permanent. No automatic rescue after chain halt.
- **EV-SCOPE, L16, L17.** Preserve failures, skipped checks, unavailable raw data and synthetic assumptions. An opaque revert cannot establish its precise cause. Prior VRF recovery, old keeper packages, browser incidents and compact V11 results retain their original scope.

### Historical sources

The following read-only snapshots preserve the full pre-consolidation evidence. Use the task ID to retrieve original detailed criteria. Keep applicable subchecks when qualifying a task. Superseded profiles and duplicate rows do not create new launch requirements.

- [Qualification review and original receipts](https://github.com/ABEF/AAA/blob/ed636580b72875d9f69d8d3cf1ec5d71b553fc2e/reports/CURRENT_REVIEW.md) · [Detailed feature references](https://github.com/ABEF/AAA/blob/ed636580b72875d9f69d8d3cf1ec5d71b553fc2e/docs/IMPLEMENTATION_STATUS.md) · [Original integration brief](https://github.com/ABEF/AAA/blob/ed636580b72875d9f69d8d3cf1ec5d71b553fc2e/docs/INTEGRATION_CAMPAIGN.md)
- [Finding dispositions and historical ID crosswalks](https://github.com/ABEF/AAA/blob/ed636580b72875d9f69d8d3cf1ec5d71b553fc2e/docs/AUDIT_FINDINGS.md) · [Earlier archive](evidence/documentation-consolidation-20261127/RETIRED_DOCUMENTS.json). The 64, 310 and 57 record sets and 40 ledgers overlap. Their counts cannot be added or used as an open-defect count.
- [Original tasks and 454 acceptance entries](https://github.com/ABEF/AAA/blob/ed636580b72875d9f69d8d3cf1ec5d71b553fc2e/TODO.md) · [Full package criteria](https://github.com/ABEF/AAA/blob/ed636580b72875d9f69d8d3cf1ec5d71b553fc2e/docs/ROADMAP.md) · [Baseline package mapping](evidence/v12-audit-20261213/CHECKS.json). The 454 entries had 441 distinct texts. The current tasks consolidate the work by outcome.
- Historical source pins, including WG01–WG04 in the [workload plan](docs/WORKLOAD_PLAN.json), refer to the files at their recorded revisions. Check the [prior tree](https://github.com/ABEF/AAA/tree/ed636580b72875d9f69d8d3cf1ec5d71b553fc2e) for former paths. Keep original releases, proofs and private state separate.

[How to update this Todo](docs/TODO_WORKFLOW.md) · [Back to priorities](#what-to-do-next)
