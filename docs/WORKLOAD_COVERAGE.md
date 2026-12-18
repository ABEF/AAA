# Whole-project workload coverage

The [workload plan](WORKLOAD_PLAN.json) and source-bound inventories define
the checks. Use the [project Todo](../TODO.md) for all results, gaps and
acceptance decisions. Historical WG01–WG04 references in the pinned plan
resolve at the [prior revision](../TODO.md#historical-sources).

A finite campaign cannot prove every numeric state or malicious contract.
Presence, source identity and scenario counts establish scope, not dynamic
coverage or release approval. Reuse exact applicable evidence and verify only
changed behavior or genuinely missing partitions.

The shared workload admission remains pinned to the reviewed bitmap V10
baseline. Compact V11 has its own compiler, canonical and constructor evidence.
Use the matching archived sources for the original workload inventory and its
checker. The V11 candidate requires a separate project-wide source admission.
[Compact V11 scope](https://github.com/ABEF/AAA/blob/ed636580b72875d9f69d8d3cf1ec5d71b553fc2e/reports/CURRENT_REVIEW.md#e18-compact-v11-handoff).

## Fixed artwork V12

Use the [PoPL directory](DEPLOYMENT_PREPARATION.md#fixed-artwork-release-candidate)
for new reviews. The workload and call-sheet commands below reproduce the
earlier baseline only. Use its [historical source procedure](https://github.com/ABEF/AAA/blob/1ea9cff0c03407b56df678453625e1b88b1c3615/docs/DEPLOYMENT_PREPARATION.md#fixed-artwork-release-candidate)
and matching Git revision for those commands. Preserve that evidence separately.

~~~bash
python scripts/check-fixed-artwork-workload.py --source-capsule /review/NEW-fixed-artwork-source --check evidence/v12-preseal-20261213/INVENTORY.json
~~~

The [V12 inventory](../evidence/v12-preseal-20261213/INVENTORY.json)
uses the pinned family map and original V10 catalogue from its exact Git parent.
The fixed order library belongs to the mint family. Its new obligations include
order and root verification, receiver rollback, confirmed assignment, proof and
payment checks, and closed-sale replacement. VRF scenarios remain historical.
The checker validates the compiler input against the capsule, compares all callable
interfaces, walks the Solidity AST and records digests of the Python inventory.
Use a fresh output path with `--output` for a changed candidate. Review source
changes before accepting a new digest. Never replace historical inventory files.
A matching inventory gives no runtime, static-analysis or deployment approval.

The [previous inventory](../evidence/v12-todo-20261213/INVENTORY.json) had
211 Python files and 2,405 named definitions. The pre-seal review adds three
production modules and 44 definitions across modules and scripts. Its
[fee correction](ECONOMICS.md#fees-during-an-lp-increase) has separate
[compiler evidence](../evidence/v12-preseal-20261213/INDEX.json). This workload
inventory still uses the frozen V12 Solidity sources.
The [guarded LP comparison](ROBINHOOD_GAS.md#guarded-v12-increases) adds
cold two-position entry and maintenance measurements against pinned external
code on earlier bitmap state. Preserve these as a separate delta. They cannot
qualify the complete fixed-artwork build, faulty-currency recovery or the
eventual operator wallet.

The [separate populated graph](ROBINHOOD_GAS.md#populated-guarded-v12-graph)
covers all 39 V12 instances with the guarded pair, 999 to 1,000 active NFTs,
two owners, both LP legs, 65 royalty currencies, six direct calls and recovery
from one or 64 failed currency reads. The 65,000 NFT/currency comparisons
per view check allocation arithmetic. Only ten claimable calls per view were
sampled. Retain the release gates for actual wallets, aged state, other
market and fault combinations, selected dependencies and full fees.

The [aging extension](../evidence/v12-aging-20261214/INDEX.json) samples
five fee cycles over 730 synthetic days with the two physical positions
retained. It compares all 1,000 balances for one recovered currency and
reconciles 2,000 LP components in aggregate. It does not rederive every LP
phase, replay every intervening block or qualify provider throughput.

The [ten-day extension](../evidence/v12-cohorts-20261214/INDEX.json)
uses one pool, two wallets and a 999-active starting checkpoint. The
[independent LP replay](../evidence/v12-lp-oracle-20261214/INDEX.json)
distributes whole units eagerly from the observed harvests and share issues.
It checks each effective phase and leaf at eight checkpoints, then compares
2,000 component reads (4,000 amounts) at day ten. Three injected one-unit
misallocations preserve total liabilities and fail the per-NFT check.
The overlapping royalty check compares 3,000 day-seven getters and all
65,000 day-ten amounts using receiver storage. These are overlapping checks.
The fixture uses governed geometry changes after cooldown, two instances
of the same faulty token model and synthetic depth. Earlier history,
independent verification of share issuance and sustained operation remain open.

The [new pending-receipt model](../evidence/v12-keeper-faults-20261214/INDEX.json)
uses simulated time and three charged receipts. [Ubuntu 24.04](../evidence/v12-keeper-faults-20261214/UBUNTU.json)
matched the Windows result exactly. Real provider behavior, sustained inclusion
timing and physical crash recovery remain open.

The V12 baseline covers 62 project sources, 49 concrete objects and 40 callable
contracts with 948 functions, 40 constructors and 13 receive hooks. It records
1,047 implemented Solidity definitions, 29 modifiers and 214 Python files
with 2,449 named definitions. These counts overlap. Use them to reconcile
the [audit scope](WHOLE_PROJECT_AUDIT_PROMPT.md).

Check the [call sheet](V12_CALLS.md) with
`python scripts/generate-v12-calls.py --source-capsule /review/NEW-fixed-artwork-source --check docs/V12_CALLS.md`.
The [V12 royalty reader](https://github.com/ABEF/AAA/blob/ed636580b72875d9f69d8d3cf1ec5d71b553fc2e/reports/CURRENT_REVIEW.md#v12-royalty-ledger-reads)
adds one production Python file and five named definitions to the
[grouped inventory](../evidence/v12-proof-groups-20261213/INVENTORY.json).
Its separate constructor is a read tool outside the launch graph. Verify
its two compiler outputs and [local EVM checks](OPERATOR_MANUAL.md#qualify-v12-wallet-reads-on-ubuntu).
[Proof grouping](https://github.com/ABEF/AAA/blob/ed636580b72875d9f69d8d3cf1ec5d71b553fc2e/reports/CURRENT_REVIEW.md#v12-grouped-deployment-and-account-reads)
changed only the Python digest and definition count from the
[earlier Ubuntu inventory](../evidence/v12-ubuntu-20261213/INVENTORY.json)
(2,348 to 2,353). The previous scopes retain their original files.
Compared with the [earlier package inventory](../evidence/v12-audit-20261213/INVENTORY.json),
only the Python digest and counts changed, from 204 files and 2,301 definitions.
See the [new evidence](../evidence/v12-operations-20261213/INDEX.json).
For the earlier package review against the
[12 December baseline](../evidence/fixed-artwork-launch-20261212/INVENTORY.json)
only the Python digest and named count changed (2,297 to 2,301). The new
offline arithmetic screen and focused checks have [separate scope](../evidence/v12-audit-20261213/INDEX.json).
Do not repin old workers or checkpoints based on a matching Solidity inventory.

### P10 paired strategy workloads

The [strategy evidence](../evidence/v12-strategies-20261214/INDEX.json)
compares the same synthetic prices under three combinations of permitted settings.
It reuses the ordinary reversal control and changes one governance field at a time.
The 90% and 48-hour reversal branches include actual top-ups and independent
final reads for all 1,000 NFTs. The nine continuations reuse the appropriate
day-eleven prefixes. They check aggregate cash, LP custody, credited fee books
and unchanged share rights. The separate delayed settlement completes only
the outstanding adjustment at a flat price.

The [historical study](LP_EXECUTION_POLICY.md#historical-eth-and-zzz-replay)
covers seven sizes, three 17-day restarts at two sizes, four extra timing
sequences at two sizes and two wider-range comparisons. These 23 paired
cases reuse one historical series. Seven missing-reference controls cannot
adjust. The 261 modeled replacements cover no new on-chain calls, gas or
per-NFT rights proofs. See the [source and input pins](../evidence/v12-history-20261214/INDEX.json).

Do not count prefixes as new workload coverage or equate the recorded sample
transactions to normal daemon volume. For actual markets measure order flow,
time active, gas and paid failures, refresh delays and peak transaction size
through the next eligible replacement. See the [operator comparison](OPERATOR_MANUAL.md#review-a-proposed-trigger-or-cooldown-change).

## Function and implementation scope

The counts below refer to the earlier bitmap V10 inventory. Keep its callable
surface and test evidence scoped to that release.

- 40 callable objects:968 functions,40 constructors and13 receive hooks.
- 1,056 implemented project Solidity definitions and29 modifiers from the
  authenticated compiler AST;511 bodyless declarations remain separately labelled.
- Eight internal-only objects are included, beyond the public ABI catalogue.
- 199 production Python files and2,251 named lexical definitions, including nested
  helpers, are in the [reviewed bitmap V10 inventory](../evidence/bitmap-static-20261203/FUNCTION_INVENTORY_STATIC.json).
  The separate [anonymous-code inventory](../evidence/bitmap-static-20261203/ANONYMOUS_CODE_INVENTORY_STATIC.json)
  records284 Python lambdas. Earlier anonymous inventories remain historical.
  Inventory does not establish execution coverage.

The [historical published website scope](../reports/whole-workload-review-20261119/WEBSITE_SOURCE_SCOPE.json)
records its original29 production modules/1,178 function nodes and39 test/helper
modules/2,139 nodes with HTML/17classes. The wallet profile2 reader and new test
modules extend that historical scope; do not treat those old counts as current. Parser/source
coverage is not browser/renderer/wallet execution; public configurations and
Anvil-only signer remain unchanged.

The optional constructor-only [read helper](../frontend_api/read_batch/WalletReadBatch.sol)
is separately source/compiler/artifact pinned outside the frozen F6 protocol
graph; the newer bitmap release keeps a separately admitted graph. Its fixed STATICCALL selectors and bounded responses are part of the
read-service obligation map, not another deployed protocol module.

The inventory rejects unreviewed build/source/ABI drift and incomplete family
assignments. It reads trusted existing compiler output without compiling or
running application modules, tests, RPC or signing. Preserve the unrelated dirty
fork runner: its published HEAD blob is inventoried instead of adopting it.

```text
python scripts/build-workload-inventory.py --check evidence/bitmap-static-20261203/FUNCTION_INVENTORY_STATIC.json
```

Future source/reference changes require reviewed trusted-pin/plan updates and
new source-scoped evidence. Regenerate to a NEW output path, review the diff and
retain the old evidence. No automatic approval or deployment follows.

## Operation families

| Family | Principal scenario obligations |
| --- | --- |
| deployment | 8 scenario classes; exact contract/source membership and cases in the plan. |
| governed policy | 8 scenario classes; exact contract/source membership and cases in the plan. |
| mint draw | 9 scenario classes; exact contract/source membership and cases in the plan. |
| metadata | 7 scenario classes; exact contract/source membership and cases in the plan. |
| prices | 9 scenario classes; exact contract/source membership and cases in the plan. |
| contributions | 10 scenario classes; exact contract/source membership and cases in the plan. |
| physical lp | 10 scenario classes; exact contract/source membership and cases in the plan. |
| strategy | 9 scenario classes; exact contract/source membership and cases in the plan. |
| fees membership | 8 scenario classes; exact contract/source membership and cases in the plan. |
| lp claims | 9 scenario classes; exact contract/source membership and cases in the plan. |
| royalties | 10 scenario classes; exact contract/source membership and cases in the plan. |
| compound | 7 scenario classes; exact contract/source membership and cases in the plan. |
| conversion burn | 8 scenario classes; exact contract/source membership and cases in the plan. |
| manual exit | 10 scenario classes; exact contract/source membership and cases in the plan. |
| canonical | 10 scenario classes; exact contract/source membership and cases in the plan. |
| internal math | 6 scenario classes; exact contract/source membership and cases in the plan. |
| shared types interfaces | 4 scenario classes; exact contract/source membership and cases in the plan. |
| read wallet portfolio | 9 scenario classes; exact contract/source membership and cases in the plan. |
| unsigned preparation | 6 scenario classes; exact contract/source membership and cases in the plan. |
| history indexer | 6 scenario classes; exact contract/source membership and cases in the plan. |
| keeper scheduler | 24 scenario classes; exact contract/source membership and cases in the plan. |
| http workers | 6 scenario classes; exact contract/source membership and cases in the plan. |
| website wallet | 8 scenario classes; exact contract/source membership and cases in the plan. |
| release operations | 6 scenario classes; exact contract/source membership and cases in the plan. |

These207 top-level classes are expanded by21 service subfamilies with105 finer
partitions. These are obligations, not312 executed tests. Cross relevant operations with:

- All caller roles, unauthorized callers and changing authority/ownership.
- Bootstrap, sealed/paused, pool flags, active/parked, terminal and canonical phases.
- Zero, typical and boundary populations;1,000NFTs,16/64currencies, four buckets,
  both LPs, and every batch boundary supported by that operation.
- Flat/bull/bear/reversal/gap markets, tick equality, same/opposite reference sides,
  depleted post-withdrawal depth and incomplete execution.
- Just before/at/after every minimum, expiry, cutoff, observation/cooldown/jitter.
- Interleaved holder/keeper/governance actions, callbacks, restarts and partial failures.
- Malformed inputs, wrong decimals, replayed reviews, bad tokens/receivers,
  missing/stale sources, RPC/worker/storage failure and old profile identities.

Reachability matters. An honestly contained residual cannot be active while its
main is outside the enclosing range. That is a corrupt-state rejection scenario,
not a positive market case. Unsupported bridges, new tokens or public signing
are explicit negatives, not features to revive silently.

Operational shell/PowerShell/workflow entry files are also pinned in the
[operational source map](../reports/whole-workload-review-20261119/OPERATIONS_SOURCE_SCOPE.json).
That is file-level scope; no installation, deployment or live service action
is inferred or executed by the inventory.

## Controlled maximum-state results

Use the [current assessment](https://github.com/ABEF/AAA/blob/ed636580b72875d9f69d8d3cf1ec5d71b553fc2e/reports/CURRENT_REVIEW.md#limits-build-and-workload-qualification)
and [open findings](../TODO.md#open-findings) for results and unqualified rectangles.
The source-scoped structured scenario and measurement records retain their
original proofs. The following inventory and obligations are not test passes.

## Evidence and completion rules

Use [the scenario register](../reports/whole-workload-review-20261119/SCENARIO_REGISTER.json)
for obligations and scoped evidence. A test must bind actual inputs, assertions,
source/runtime identity and outcome. A mentioned function or successful transaction
alone does not prove correct outputs, accounting, permissions or recovery.

Keep new execution, exact-source reuse, historical evidence, source inspection,
unexecuted cases, external blockers and user-deferred capacity work distinct.

For every successful financial action reconcile principal, individual/equal LP
rights, royalties, compound, buyback, claimed and returned amounts. For every
refusal check full state/value/allowance rollback where atomicity applies.
Approval is its own transaction; a later reverted contribution does not undo
that earlier approval or reimburse gas.

Dedicated10/25/100-user capacity benchmarking remains user-deferred. Basic
concurrent isolation, correctness and recovery remain in scope. No test/matrix
provides production approval, a provider SLA or permission to alter live state.
