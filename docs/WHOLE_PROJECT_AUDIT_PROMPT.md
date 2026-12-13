# PoPL full audit and improvement prompt · fixed-artwork V12

Execute this assignment for ABEF/AAA and the matching ABEF/AAA-website source.
Make the undeployed candidate safer, simpler to operate and measurably closer
to production. Start with launch blockers. Find, fix and verify confirmed
issues. Finish independent work even when a provider, decision or artifact is
missing. A checklist, a passing test count or a report alone cannot finish this
assignment. Production remains **NOT APPROVED**.

## First priority · standard OpenSea integration

**I recommend pursuing the standard OpenSea integration first**, verifying
the remaining constraints before replacing our Merkle implementation. It could
simplify both development and long-term operation considerably.

After identifying the exact build, evaluate Creator Studio signed presales
for free TEAM and paid ALLOWLIST followed by standard public FCFS. Start with
the official product, SDK and pinned SeaDrop capabilities. Produce a small
compatibility table with one row per requirement, its enforcement point,
evidence, gaps and smallest safe change. Distinguish rules enforced on-chain
from guarantees that depend on the platform, a signer or a buyer's checkout.
Compare code to maintain, configuration, operator effort, onboarding,
availability, trust, fees, support and recovery against the current Merkle path.

Give the operator a clear decision for each stage. Can OpenSea manage the
allowlist, issue checkout data, and settle the transaction under the exact
agreed terms? What happens if a signer goes offline or issues a valid ticket
with the wrong terms? Which checks remain independently enforceable? Include
the least complex supported design, evidence required for a switch and the
last point where the operator can safely revert to the existing approach.

Use the P14–P16 checks below. If every requirement is supported, recommend
the smallest standard integration and specify what can be retired after
approval. If only some stages fit, assess safe reuse of those stages. If
evidence is missing, name the exact document, unsigned payload or decision
needed and keep the affected gate open. Do not silently adopt new signer
powers, weaken sale terms, remove the Merkle implementation or build a bespoke
replacement. Continue all independent V12 work while the decision is open.

## 1. Establish the exact release and boundaries

Read the user's current decisions and both repositories' instructions. Record
branch, HEAD, upstream, status, exclusions and available evidence before edits.
Work on main only. Preserve unrelated work, including the four protected paths
and hashes in AGENTS.md. Keep secrets, operational files, raw captures and
private lists out of Git and logs.

- Limit execution to authorized source work, offline checks, isolated disposable
  environments and allowed read-only research. Use new paths, ports, fake keys
  and bounded resources. Preserve Anvil8902, real users, databases, snapshots,
  journals, pending intents, locks, nonces, services, websites, dist overlay and
  the paused desktop heartbeat. Clean up only owned temporary resources.
- No live signatures, public transactions, deployments, sealing, configuration
  changes, platform publication, external messages, service adoption, account
  changes or remote uploads under this brief. Leave public DEPLOYMENT null and
  browser signing Anvil-only. Distinguish source publication from rollout.
- Read both READMEs, [architecture](ARCHITECTURE.md), the [complete Todo](../TODO.md)
  including findings, acceptance packages, evidence and decisions,
  the [operator manual](OPERATOR_MANUAL.md),
  [workloads](WORKLOAD_COVERAGE.md#fixed-artwork-v12), [security plan](SECURITY_AUDIT_PLAN.md),
  [environment map](SITE_ENVIRONMENTS.md) and [release gates](RELEASE_CHECKLIST.md).
  Read specialist procedures, machine evidence, failures and relevant original
  historical revisions. Compare actual implementations, manifests, consumers
  and dependency sources. Separate observed facts, approved requirements,
  proposals, unresolved choices, assumptions and contradictory evidence.
- Assemble [fixed-artwork-20261212](DEPLOYMENT_PREPARATION.md#fixed-artwork-release-candidate)
  from its pinned V10 ancestor and reviewed overlay. Verify manifest, dependency
  commits, compiler input/output, build switches, optimizer, EVM, libraries,
  generated sources, factory children, creation/runtime sizes, immutables, storage,
  ABI and exact code identities. Preserve legacy V9, mint2 V10, compact V11,
  F6, reader generations and serving profiles. Never relabel a historical proof.
  Root Solidity alone does not reproduce this release.
- Check schema17, mint3, ProtocolPolicy2, fixed-artwork canonical V12, SeaDrop
  helper1, payload7, accounting7, LP allocation1, execution-price1 and LP routing3.
  Follow [V12 function changes](../profiles/fixed-artwork/FUNCTIONS.md) and the
  assembled ABI over earlier generated tables. Inventory the actual versions
  in every producer, checker and consumer. Stop incompatible inputs explicitly.
- Review version-matched Solidity compiler advisories, OpenZeppelin, ERC-721,
  ERC-2981, ERC-4906, Uniswap v4 core and periphery, Permit2, SeaDrop, OpenSea,
  Robinhood/Nitro, feeds, EVM execution, provider and browser-wallet specifications,
  Python, SQLite and Ubuntu service guidance where decisions depend on them.
  Record dated primary links, affected versions, observable facts and applicability.
  If documentation conflicts with deployed behavior, preserve both and require
  reconciliation. Avoid inferring product support from a contract ABI.

## 2. Build the coverage map and choose work

Reconcile all current Todo IDs, P01–P23, Q01–Q07, MW01, CWR, E18, CF-DEP-01
and remaining finding subclaims with current source. Trace aliases to one owning
item. Preserve rejected features, user decisions, superseded designs, accepted
risks and historical failures. Reopen a closed item only on current evidence.

Check the [V12 inventory](../evidence/v12-preseal-20261213/INVENTORY.json)
against the capsule. Its starting scope is 62 project sources, 49 concrete
objects, 40 callable contracts, 948 functions, 40 constructors, 13 receive
hooks, 1,047 implemented Solidity definitions, 29 modifiers and 214 Python files
with 2,449 named definitions. These counts overlap. Add internal helpers,
inherited paths, fallbacks, external dependencies, scripts, workers, database
migrations, manifests, web modules, configuration and operator procedures.
Regenerate a separate source-bound inventory if inputs changed. Explain deltas.

For every operation, map the intended user outcome down to each implementation
and trace each reachable entry back to an authorized outcome. Record or reference
the following evidence in a compact coverage matrix.

| Field | Required information |
| --- | --- |
| Identity | Source, profile, function/signature, role, module and reachable callers |
| Inputs | Exact types, decimals, units, array order, provenance, read method, block hash, stale conditions and realistic example |
| Execution | Preconditions, state transitions, writes, external calls, callbacks, outputs, events, gas and finality |
| Rights | Ownership, shares, attribution, before/after raw balances, allowances, reserves and who can receive value |
| Failure | Expected refusal, atomic rollback, partial off-chain work, retry safety, operator recovery, deadlines and irreversible effects |
| Verification | Reviewed lines, direct evidence, reused scope, assumptions, gaps and next acceptance check |

Rank by risk to funds, rights, irreversible setup, availability, frequency,
blast radius, detectability and recoverability. Start with V12 admission,
checkout feasibility, dependencies and irreversible bindings. Work on
independent code and recovery gaps while external evidence is missing.
For each finding establish reachability, expected and observed behavior, cause,
severity, minimal correction and a discriminating check. Challenge excessive
controls as well as missing ones. Distinguish a justified refusal from a deadlock.

## 3. Launch blockers and irreversible decisions

### Build, authority and every operator call · P01, P02, P11, P22

1. Trace constructor CREATE order and addresses, controller/child bindings,
   one-time setters, code hashes, pool and token identities, roles, approvals,
   royalty recipient, metadata directory, sale helper, content commitments,
   conversion bindings and dependency mutability. Compare expected values
   with independently observed values. A planner output is an expectation.
2. Build a before/after-seal matrix. Identify every irreversible permission,
   missing initialization, typo that could strand funds, future-change limit,
   dependency that can fail or change, required replacement and recovery route.
   Check absent, duplicate, reordered, transferred and partially configured
   modules. Test dry-run refusal with unknowns. Keep real sealing disabled.
3. Review the single governance operator, bootstrap retirement, guardian pause,
   keeper revocation/replacement, holder actions, public reads, authorized
   callbacks and module-only writes. Check role overlap, pending ownership
   transfer, revocation between review and execution, stale approvals and
   the actual authority wallet's transaction envelope.
4. For every manual action document read → prepare → review → simulate →
   verify confirmed state → recover. Identify the source of each input, e.g.
   position IDs, fixed bounds, moving spot, minimum outputs, deadlines, hashes,
   nonces and revisions. Distinguish operator review fingerprints from state
   commitments and authorization. Explain which inputs must be refreshed,
   which remain valid across trades and which require explicit approval.
5. Exercise concurrent contributions, claims, transfers, swaps, governance
   edits and resets between preparation and inclusion. Check overlapping
   pauses, resumption order and every emergency path. Enumerate each optional
   economic bypass and its worst consequence. Never bypass custody, authority,
   exact balances, callback validation, lifecycle or terminal restrictions.

### OpenSea, mint and content · P14–P16

1. Check [standard Studio compatibility](OPENSEA_MINT.md#standard-studio-compatibility-review)
   first. Prefer supported existing components with equivalent guarantees.
   Distinguish the SeaDrop singleton, Studio publishing, buyer checkout and
   actual settlement. Revalidate the chain, bytecode, owner and Access model,
   stage types, payout, proofs, fee recipients, payers and signed-stage powers.
   Verify presale list validation, stage identifiers, signer revocation,
   replay protection, cancellation and payer/minter separation. Test a free
   ticket priced above zero and a paid ticket one wei over the approved
   price in an isolated model. Identify which layer would reject each.
   Exact ticket payment and a signer minimum do not guarantee the governed price.
   No Merkle removal, new signer, delegated pricing or owner transfer without
   explicit approval. Avoid building a new integration on an undocumented API.
2. For selected V12 require affirmative custom support and original unsigned
   request/response pairs for TEAM, ALLOWLIST and PUBLIC. Verify slug, chain,
   collection, sender, minter, quantity, stage IDs, currency, UTC seconds,
   calldata, proof, total wei, fee rounding and expiry. Reject incomplete or
   altered captures. Validate the single-hash leaf and sorted pairing against
   the pinned implementation. Keep planning, simulation, actual payment and
   marketplace indexing as separate evidence levels.
3. Preserve 1,000 maximum, initially 20 free team, 500 paid allowlist with
   one per listed address, and 480 paid public FCFS. Check revised counts,
   lifetime original-recipient limits after transfer, cross-stage overlap,
   delegated payment, disjoint inclusive intervals,
   changes to the governed price or sale end, early/partial close,
   sellout, batch rollback and failed receiver/payment. Unused allowlist
   rolls into public. Unused team stays reserved. With 13 team and 400
   allowlist minted, verify 7 reserved and 580 public. At the initial
   governed paid price, buyer gross is 0.05 ETH per NFT plus gas. Prove gross
   equals fee plus recipient net. No sale funds should enter LP accounting.
4. Validate every ordinal, unique slot assignment, immutable order/root and
   600 Commun, 300 Rare, 100 Legendary at full supply. Partial sales can have
   a different mix. Assess visible next-slot incentives, order sensitivity,
   cancellations, failed mints, callbacks before trait completion and transfers
   during issuance. V12 has no VRF, reveal queue or reroll.
5. Check every artwork mapping, palette, sequence, URI, renderer, hosting
   availability, permanent retrieval, cold gas, ERC-4906 events and cache
   behavior. Distinguish Dormant, Active, Enhanced, Singularity, unavailable,
   parked and LP exited. Verify upgrades and downgrades at exact boundaries.
   A metadata outage must leave financial rights intact.

### Prices, markets, RPC and resource budgets · P03–P06

- Production pool selection is deferred to the operator. Keep the recorded
  ETH/ZZZ target and synthetic depth in their original test scope. Check actual
  chain, currencies, orientation, decimals, static fees, hookless keys,
  managers, approval paths and active executable depth after our own removal.
  Compare reviewed routes in both directions for the actual trade size.
- Preserve spot placement and independent spot valuation. Verify two-source
  bounds, freshness, timestamps, common exposures, 3% agreement, scaling,
  rounding, outliers, stale reads and recovery. Two ETH feeds using one ZZZ
  price share the same ZZZ risk. Check approved reference/swap overlap against
  captured prices and the verified post-swap state. Preserve principal/reference
  exclusions. Distinguish an unavailable quote from zero.
- Compare default contribution, conversion and maintenance caps of 3%, 1%
  and 3%, governed up to 10%, with the 1% default additional loss after known
  fees, caller limits, pool slippage, idle ceiling, oracle and deployment floors.
  Evaluate their intersection before and after each external call. Report gross
  input, known fees, price impact, deployed and idle value, measured loss,
  remaining margins and first proven blocker. Keep network gas separate.
- Check provider identity, head agreement, RPC capabilities, complete block
  limits, execution and data-posting fees, trace support, archive, finality,
  reorgs, failover, throttling and timeouts. Distinguish an estimate at the
  correct predecessor state, receipt usage, trace, projection and padded
  ceiling. Preserve 32M with 20% padding for the contribution candidate,
  24M with 25% for maintenance and 12M with 20% for claims. Preserve legacy
  defaults and fee ceilings. Never increase budgets to turn a refusal green.

## 4. Prove the economic lifecycle · P07–P10

### Principal and position transitions

- Trace activation and growth from reviewed intent through Entry, Vault,
  actual Uniswap settlement, callback, custody, shares and readback. Only
  native ETH and the one fixed ZZZ are principal. Verify exact allowance,
  native value, refunds, minimums initially $100/$5, maximums, deadlines,
  contract bindings, user floors and approvals surviving a later failed call.
- Checkpoint incumbents before changing ownership weights. Balance only entrant
  assets at the current main ratio. Verify actual marginal main LP and net
  NAV-priced shares independently, including prior idle, compound, fees and
  residual exposure. Preserve existing clocks, centre, residual and weights.
  Refuse nonpositive gains, rounding dilution, double credit or subsidy.
- Trace each bucket, reservation and alias. One contribution pool at a time,
  up to four logical buckets, one Vault-owned main and at most one same-pool
  residual. Reconstruct token amounts from each position's actual price,
  ticks and liquidity. Never add raw liquidity across ranges. Check native
  settlement, transient balances, approvals and observed final ownership.
- Cover one → one, one → two, two → two, two → one and repeated cycles.
  Check enable, disable, existing residual after disable, residual-only close
  to attributed idle, reinvestment into the existing main, full replacement,
  same-pair move, pause, parking, guarded resume and explicit emergency recovery.
  Distinguish the existing position's fixed ticks from the pool's moving tick.
  Verify main ID/bounds remain unchanged where promised. A failed operation
  must leave funds classified and recoverable through a documented route.
- Check the configured main minimum and complementary residual maximum at
  replacement, initially 60% and 40%. Market drift changes the ratio
  afterward. Verify half-side residual width, spacing
  gap, tick rounding and either asset orientation. Consider one leg entering
  range, both mixed, both outside, same/opposite inventory, partial conversion,
  no valid second range, deeper alternate routes and exhausted post-close depth.
  Include both legs in value, fees, close, recovery and terminal accounting.

### Strategy, incentives and execution

- Evaluate the real rounded centre-to-edge distance in ZZZ priced in ETH,
  including ±25% and ±50% examples. Check the 85% trigger with both sources
  beyond the same side, local-only motion, independent-only motion, opposite
  sides, just-inside and just-outside values. Separate operator geometry
  changes from ordinary readiness. An active LP can reach this threshold.
- Trace the 600-second sampled window, 300-second maximum confirmed gap,
  240-second source checks, sampling during the initial 12-hour cooldown and
  persistent fresh 60–300 second delay. Check block timestamps, inclusion
  delay, restart, duplicate observation, side or identity change, stale data
  and reset at delay expiry. Recheck all execution conditions. Document
  which constraints live on-chain and which depend on keeper software.
- Compare flat, choppy, bull, bear, V-shaped, gap, boundary oscillation,
  low-depth and outage/recovery paths over multiple cycles. Include competing
  transactions before inclusion, predictable timing, repeated permitted
  losses, keeper discretion and public order flow. Measure turnover, gas,
  inventory drift, idle duration, time earning fees, execution loss and
  value versus holding the starting assets. Label modeled results. Avoid
  promises about profits or immunity to manipulation.
- Keep hourly harvesting independent. Check the separate compound interval
  and keeper-only waiting policy around the threshold, out of range and
  pending range/mode edits. Never silently move that rule on-chain. Ensure
  rebalance priority, harvest coalescing from authenticated successful receipts,
  recovery-first scheduling and no starvation from unrelated retry delays.

### Revenue, royalties, claims and conservation

- Build an independent integer ledger per asset, bucket, NFT and cohort.
  Reconcile opening balances plus actual inflows and swap receipts against
  outflows, final custody, attributed principal and separate liabilities.
  Count internal transfers once. Reconcile ETH gas separately from protocol
  assets. Never reconcile solely in USD, emitted events or mirrored contract math.
- Collect both positions' actual LP fees. Prove the 80% individual share,
  10% equal active share, 5% compound and 5% fixed-ZZZ buyback/burn split
  across tiny receipts, 19/20/21 base units, repeated collections, membership
  changes and long idle periods. Verify exact whole-unit LP allocation,
  pending/carry/direct phases, residual dust, orphan funds and final claims.
  Check the distinction between an allocated unit and upstream split dust.
- Trace raw ETH and ZZZ earnings, approved conversion, newly credited ETH,
  aggregate and per-currency claims, reserve release, actual burn evidence
  and final receiver balances. Conversion, claim and transfer create no new
  income. Verify the website describes the actual payout and any unresolved
  balances. Compare the [CF-DEP-01 reproduction](ECONOMICS.md#fees-during-an-lp-increase)
  and its separately built correction with actual admitted dependencies.
  Verify both gross debts, idle, shares, prior weights and rollback. Distinguish external transactions between blocks from callbacks
  inside one atomic operation.
- Marketplace royalties are distinct from LP fees. Verify the 5% ERC-2981
  request and the funds actually received. Use activated weights ×1/×2/×3.
  Preserve original admitted currencies, no royalty swap, ETH plus 16 initial
  and up to 64 reviewed ERC-20s. Check pre-registration receipts, admissions,
  deposits before/during/after sale, governed end changes, underfilled sale,
  the one-hour opening boundary, zero eligible NFTs and late synchronization.
- Distinguish earlier earned or deferred rights from genuine unallocated
  recovery using current active weights. Test a single indivisible unit,
  repeated sequences, faulty/unreadable currencies and recovery, failed or
  partial transfers, cross-currency independence and no retrospective dilution.
  Confirm LP claims remain independent of royalty opening.
- Include one wallet owning mixed dormant/active NFTs, 1,000 distinct owners,
  transfers before and after each accounting boundary, operator approvals,
  contract receivers, overlapping batches and claims before/after conversion.
  Check current-owner authorization, failed payout rollback, deduplication,
  exact payment and safe replanning. Identify any backed but inaccessible
  amount, owner, reason and valid recovery route.

## 5. Separate the two irreversible lifecycles · P12–P13

1. **Collective LP exit.** Verify governance-only initiation, closure, allocation
   and direct distribution batches, even with partial supply. Reconcile final
   fees, each main/residual, released compound and idle, then ETH and ZZZ to
   current owners by shares. Check transfers between batches, repeated calls,
   zero amounts, one leg refused, rejecting contract wallets, insufficient gas,
   deferred claims, genuine owner fallback and retry. A bad recipient must
   not consume another NFT's backing. Verify no reopening, no arbitrary exit
   recipient, no future LP earnings, continued transfers, old rewards, future
   royalties and LP-exited metadata.
2. **Pre-exit same-chain replacement.** Verify matched V12 peers, closed sale,
   synchronized royalty opening, parked positions, content identities,
   ownership, ordinal mapping, unused slots, original recipients, eligibility,
   phase books, liabilities and classified funding. Trace every import row,
   partial funding, duplicate or interrupted batches, funded abort, late
   receipts and atomic retirement. Verify the next valid holder actions on
   each surviving branch. The sale stays closed on both. Never mix peers.
3. Size sparse and dense recovery at actual dimensions. For a populated V12
   book account for 2,023 LP node rows and all lifetime pool aliases. Four
   buckets do not bound the alias count. Include royalty expansion, escrow
   compatibility, required transactions, outer wallet gas, total costs, outage
   duration, recoverable checkpoints and abort funding. Keep the compact V11
   and three-NFT V12 rehearsals scoped to what they actually proved.

## 6. Trace the end-to-end system · P17–P21

### Profile compatibility, API and history

- Trace build → deployment planner → inventory → observer → keeper, health
  and recovery → indexer → API, database and checkpoints → website. Start
  with `zzz_ops/protocol_policy.py`, `keeper/monitor.py`, `keeper/health.py`,
  `keeper/recovery_bundle.py`, `frontend_api/service.py` and
  `frontend_api/mint_readiness.py`. Check `zzz_ops/production_observer_v15.py`
  and every other reader of mint2, Policy1 or removed VRF fields. Verify both positive
  V12 behavior and mixed-profile refusals. A relaxed version comparison cannot
  establish compatibility. Preserve legacy readers for their own releases.
- Verify canonical block number and hash through pages, pinned code, owners,
  shares, LP value, balances, receipts, totals and lineage. Check reorgs,
  pagination overlap, missing logs, moving heads, provider disagreement,
  stale snapshots, cancellation and unavailable values. No fallback to a
  different block or demo values. Show per-NFT holder earnings, collective
  share and royalties at today's reviewed prices without double counting.
- Check the full rolling 86,400 seconds and lifetime totals from independent
  raw events, including transfer, replacement and exit. Exercise SQLite WAL,
  transactional cursors, disk failure, checkpoints, backup/restore and
  independent suffix replay. Reject wrong source, predecessor or chain.
- Retain 120 seconds for the complete wallet with 1,000 NFTs, 66 descriptors
  and eight cards. Check actual helper allowances, queue, cache, time and
  memory limits. Include distinct owners, residuals, different cohorts and
  concurrent clients. Separate four mixed reads from four complete journeys,
  local timings from genuine provider acceptance and fresh checkpoints from
  older compatible evidence.

### Website and wallet

- Keep popldemo simulation, served poplint, local Anvil and fresh sources
  distinct. Check OpenSea mint boundaries, account/network changes, injected
  provider selection, exact approvals, unsigned reviews, simulation, user
  rejection, interrupted confirmations, replaced/reverted transactions,
  stale tabs and recovery without resubmission. Identify the remaining
  public wallet decision without enabling it.
- Reconcile active versus dormant presentation, exact LP, current claimable
  versus 24-hour/lifetime income, royalty weight, exited rights and unavailable
  data. Confirm only the affected NFT changes after proven LP settlement.
  Claims refresh balances without evolving artwork. Check mobile, keyboard,
  reduced motion and error recovery. Verify application wiring as well as helpers.

### Keeper and Ubuntu operations

- Trace actual entrypoints and packaging through configuration, Linux users,
  permissions, locks, scheduler, pending-first recovery, operation selection,
  simulation, review, fee budgets, intent persistence, transaction status,
  canonical receipts, spend accounting, metrics and alerts. Keep nonce,
  confirmation and replacement ownership clear. Never guess a nonce,
  resend automatically or discard unresolved work.
- Check all workers, including metadata, harvesting, observations, rebalance,
  compound, buyback and LP reward conversion. Preserve caps on subprocess
  output, retries, queues and logs. Verify timeouts, sender/child cleanup,
  concurrency and deterministic restart. An old journal stays with its
  original writer, checker, source and configuration.
- Review disk full, short write, lock contention, stale backup, clock drift,
  lost RPC, power loss around persistence and receipt boundaries, key
  revocation, fencing, restart and restore into a fresh environment. Keep
  signer material separate from unsigned recovery artifacts. Distinguish
  same-host recovery from off-host reconstruction. Verify alerts reach an
  isolated receiver when authorized. Preserve the paused desktop monitor.

### Service safety and maintainability

- Review API input bounds, authentication where required, cross-origin policy,
  provider timeouts, cache isolation, rate limits and overload responses.
  Check log redaction, retention, disk growth, metrics cardinality, alert
  deduplication and exposure of user or operational data. Use controlled local
  fixtures. Restrict live external checks to authorized read-only interfaces.
- Trace each configuration default from its source to the service that consumes
  it. Check documented precedence, startup refusal, schema compatibility,
  service restarts and safe rollback. Flag ambiguous units, duplicate sources
  of truth, hidden manual steps and single-person recovery dependencies.

## 7. Implement improvements and close the evidence loop · P23

1. **Challenge scope twice.** Before editing, walk every lifecycle forward
   from the user's intent through terminal or recovery state. Then work
   backward from every payout, authority, event, database record and public
   claim to its source and proof. Re-read both READMEs and the relevant
   website source. Identify omitted operations, obsolete checks, conflicts,
   unknowns and dependencies on human intervention. Update the coverage map.
2. **Choose high-value cases.** For each critical transition combine happy
   path, denied caller, invalid input, exact boundary and ±1 unit, changed
   state before inclusion, dependency failure, rollback and supported recovery.
   Cross market regimes with user actions, topology and failure timing.
   Include at least these multi-step journeys where the state permits them.

   | Journey | Independent proof |
   | --- | --- |
   | Partial sale → activation → transfer at opening → late currency recovery | Supply, slot, cohort, owner and each paid unit |
   | Two active owners → new entrant → harvest → one claim → growth → next claim | Prior fees protected, actual LP increase, shares and remaining backing |
   | Bull move → two positions → reversal → disable residual → consolidate → re-enable | Both ranges, principal, fees, policy, preserved main when requested |
   | Delayed observation → restart → stale price → recovered rebalance → compound | Reset rules, fresh evidence, exact swaps, receipts and spend |
   | Park → interruption → resume or same-pair move → terminal payout | Every classified unit, no reopening and surviving rights |
   | Separate pre-exit freeze → partial funding → commit or funded abort | Exactly one active collection, matching rights and next valid claim |
   | Moving heads → concurrent reads → reorg → restored history | One coherent snapshot or explicit refusal, no duplicated earnings |

3. **Implement and review.** For confirmed defects make the smallest complete
   correction across the owning implementation, callers, tooling, data
   contracts, recovery and documentation. Separate fixes, refactors, performance
   work, removals and changed behavior. Remove code only after checking all
   current and historical consumers. For missing operational capabilities,
   compare simpler existing alternatives, cost, failure behavior and reversibility.
   Seek a decision before changing economic rights, authority, chain, risk
   tolerance, signer trust or immutable commitments. Continue unrelated fixes.
4. **Verify efficiently.** Review the changed code and the test's actual
   assertions first. Use existing failures and exact reusable artifacts before
   running anything. Improve stale fixtures without losing their original
   coverage. Run only new or materially affected checks. Where practical show
   the check distinguishes the old fault from the correction. Use independent
   integer calculations, balance deltas, event traces, state comparisons,
   targeted invariant or sequence tests, and scoped build/size/static checks.
   Include before/after request counts, memory, gas or latency for claimed
   optimizations. Never weaken a guard, reduce padding, edit old evidence,
   count overlapping cases twice or classify missing data as a pass.
5. **Verify longevity.** Evaluate years of repeated cycles, growing aliases
   and history, persistent dust, stalled positions, provider withdrawal,
   token behavior changes, governance loss, key rotation, backups, operator
   absence and operating cost. State which failure can be resolved by
   configuration, waiting, operator action, replacement or no supported path.
   Give actionable alerts and runbook steps for material failures.
6. **Keep one source of truth.** Update [TODO.md](../TODO.md) directly,
   including existing IDs, findings, task checks, package dependencies
   and verified results. Refresh counts with `python scripts/sync-project-todo.py`
   and verify with `--check`. Update affected procedures and generated
   function references for ABI changes. Link evidence to exact revisions.
   Never include private data.
   Follow [publication checks](TODO_WORKFLOW.md) within current authority.
   Verify exact staged files, committed and remote heads before claiming publication.
7. **Finish with a decision.** Report material fixes first. For each give
   affected source, evidence, remaining limits and operator consequence.
   Distinguish newly verified, exactly reused, inspected only, failed, blocked,
   accepted and superseded scope. List actual commands, costs and outcomes,
   unreviewed areas, residual risks, open decisions with a recommendation,
   responsible party and smallest concrete next step. Identify what must
   happen before independent audit, closed deployment, sealing and public
   opening. Treat each as a separate authorization gate. Never infer launch
   approval from local success.
