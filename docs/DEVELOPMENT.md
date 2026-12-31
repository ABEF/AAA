# Development setup and verification

The [whole-project workload map](WORKLOAD_COVERAGE.md) indexes every current
callable/internal source family and distinguishes scenario obligations from actual
execution. Its source-pinned inventory checks existing compiler AST without a
build. The [current market-model repair](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/whole-workload-review-20261119/REVIEW.md)
replaces obsolete fractional LP expectations with an independent eager whole-unit
oracle; seven affected journeys and two new compositions pass. Do not reuse the
old fractional campaign as current exact-unit proof or call aggregate test-body
gas a cold transaction budget. New wallet pages have13 distinct new methods.
No unchanged full suite is rerun for the documentation/evidence map. The normal verifier
also checks the source/function inventory so future changes cannot silently leave
the workload map stale. Source-current bitmap uses the separate
`activation-bitmap-20261202` normal build and explicit factory payload7; frozen
F6 runtime/checkpoint evidence is not relabelled. Regenerate references from the
new admitted compiler bundle; preserve the pinned compiler/settings and all gas
budgets. Run only new or dependency-affected checks.

Use Linux/Unix with Python3.11+ for full keeper/state-lock operation and tests:
`fcntl` and Unix0600 semantics are required. Windows editing/publication and
portable checks do not establish Unix operating acceptance. Solidity is pinned
to 0.8.26/Cancun with the committed via-IR/optimizer profile. Use the actual
[Foundry settings](../foundry.toml), [packages](../package.json), lockfile and
[dependency installer](../scripts/install-deps.sh), not an old report's sizes.

## Check the selected Solidity packages offline

Use the [published release pair](DEPLOYMENT_PREPARATION.md#check-a-published-release-pair)
and a reviewed copy of [the supply checker](../rehearsal/popl-offline/supply.py).
Point `--npm-cache` to an existing npm cache directory containing `_cacache`.
No registry access, installation, archive extraction to disk or lifecycle
scripts are needed.

```text
python -I -B rehearsal/popl-offline/supply.py --npm-cache CACHE_ROOT
python -I -B rehearsal/popl-offline/supply_checks.py
```

The [recorded comparison](../evidence/popl-offline-20261231/SUPPLY.json)
covers 22 OpenZeppelin Contracts, 16 Uniswap v4-core and one v4-periphery
source files. Require exit zero and 39 matches. Each locked archive must
match its SHA-512 before reading any member. The exact package names,
versions, selected archive paths and installed file bytes must agree with
the release. A valid lockfile alone cannot detect an edited installed file.

A missing cache object leaves provenance unverified. Use a reviewed offline
copy of the locked archive and repeat. On a mismatch, preserve the inputs,
stop the release review and investigate the difference. Never repin to an
unverified local package. This does not authenticate the upstream publisher,
review advisories, or qualify deployed contracts and operating dependencies.

## Setup and change verification

Before publication, check the exact staged Python source closure with
`python3 scripts/check-python-publication.py --index`. After committing, use the
same command without `--index` to check HEAD. It parses Git blobs rather than
importing local packages, so untracked reader files cannot hide a missing
published dependency. The full verifier checks HEAD first. This is a static
repository-import check; dynamic imports, dependencies and runtime behavior still
need their own checks. An unstaged working file does not repair a failing commit.

For optional exact7/read1 wallet optimisation, package the matching
`frontend_api/runtime_catalogue.py` and `scripts/build-runtime-catalogue.py`
with the cache, service and checkpoint sources. The offline producer/checker
must recompute actual Ethereum Keccak against reviewed configuration pins;
a caller-selected file checksum or a successful generation is not source
admission. The catalogue index and binary sidecars travel together. Its
configuration/source identity requires a NEW independently reviewed checkpoint.
Do not relabel old artifacts, journals or runtime packages. See the
[operator procedure](OPERATOR_MANUAL.md#optional-reviewed-exact-runtime-catalogue)
and [grouped checkpoint construction](EARNINGS_CHECKPOINTS.md#opt-in-bounded-canonical-reads-during-construction).
Omitted configuration keeps ordinary hashing and keeper behaviour. No new
financial cache, dependency or larger request/retention limit is introduced.
Current maximum/provider/eight-card acceptance still needs its own complete
source-scoped evidence; focused component tests do not establish that result.

Package-local function/class/comprehension bindings do not count as initializer
exports in that check. It remains syntactic, with dynamic exports/control flow
outside runtime assurance. The narrow source consistency check now requires all
current source classes, including standalone policies; its source helper count
differs from deployed helper instances. Neither check replaces compilation.

From the repository root in the supported environment:

```bash
bash scripts/install-deps.sh
# Full verification when the change/release requires it:
bash scripts/verify.sh
# Documentation/reference consistency without repeating contract suites:
python3 scripts/generate-function-reference.py --check
python3 scripts/generate-operator-reference.py --check
python3 scripts/sync-project-todo.py --check
```

The full verifier first inspects the actual local Forge/default compiler profile,
normal size/optimizer settings, remappings, filesystem permissions and unfiltered
test/fuzz/invariant selection. It then runs Python/source checks, normal build/
size gates and offline Solidity tests. Source/tool settings are rechecked at
phase boundaries; this does not authenticate a compromised tool or host.

The current default grants read-only access to
`./test/fixtures/seal-critical-003c8d8` for the irreversible-configuration
regressions. That narrow fixture read is the only new filesystem permission;
the existing `./deployments` write scope and disabled FFI remain. The final
normal build records and verifies this exact configuration delta separately
from compiler settings and production source changes.

After repairing a shared fixture, trace import/inheritance consumers and
the intended production branches before carrying any old evidence forward.
Check current percentage/unit expectations and callback timing; a generic
revert or a passing setup does not establish the advertised failure. Use
focused cross-action/physical checks for genuinely affected paths and keep
inventory, source review and execution distinct. See the
[impact follow-up](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/test-impact-followup-20261117/REVIEW.md).

For bounded historical-record integrity, run
`python3 scripts/check-focused-evidence.py`. Its code-pinned manifest admits
seven selected groups at their original source stages; the claim-only group
does not acquire a missing raw log. This executes no historical tests and does
not prove current behavior, original execution or release approval. New reviewed
baselines need explicit source/manifest review, not a caller-supplied hash.

For current native financial fixtures, keep their execution interfaces current
and forward actual accounting/guard math rather than returning unconditional
success. Fund synthetic exchange/fee cash during explicit setup; do not change
native balances with cheatcodes inside the operation whose rollback is tested.
Require nonzero funded state and the intended error, recipient and backing
changes. The [test/irreversibility review](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/test-seal-deep-review-20261117/REVIEW.md)
separates individually inspected methods, selected executions, historical
compatibility fixtures and static inventories. None is a whole-suite or live
market acceptance claim.

Each invocation creates an exclusive `reports/verification.XXXXXXXX` directory
and prints its path on completion. Optional `POPL_VERIFICATION_OUTPUT_DIR` must name a new
directory with an existing parent. Old reports are preserved; retry into a fresh
directory rather than overwriting a failed campaign. Raw Forge configuration may
contain credentials: the checker exports only reviewed fields and safe diagnostic
messages. Do not publish a raw `forge config --json` dump.

The full Python runner now uses canonical `tests_python.*` identities and locally
defined cases once; imported aliases do not rerun, while locally defined subclasses
retain inherited tests. Empty/duplicate/wrong-identity/custom-loader selections
fail closed. A custom loader requires an explicit reviewed selector, not silent
exclusion. Both source drift and executed-ID mismatches invalidate a result.
No-argument Python execution also creates unique evidence files. To inspect only:

```bash
python3 scripts/run_python_tests.py --list --output NEW_INVENTORY.json
python3 scripts/run_python_tests.py --output NEW_RESULTS.json
python3 scripts/verify-normal-profile.py
```

`--list` imports selected modules but executes no test bodies; its success and
counts are inventory metadata, not test passes. Existing JSON/log output paths
are refused. The default full verifier is intentionally the normal profile;
run separately scoped stronger audit/fuzz campaigns with explicit evidence.
[Verification-tooling scope](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/operational-reliability-20261029/VERIFICATION.md) and
[recent affected keeper/preflight evidence](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/keeper-coordination-20261029/VERIFICATION.md)
retain separate source and execution scopes; neither is a fresh full-suite run.

Python/keeper/source-check producers reserve fresh JSON (and execution logs)
exclusively before importing tests or scanning sources. An in-progress/failed
marker is nonpass evidence, not proof that no side effect occurred. Partial
diagnostics remain; a storage/fsync failure can leave partial unreadable evidence.
Do not replay real actions to recreate a report. Source checks now default to a
unique `reports/source-checks-<time>-<nonce>.json`; explicit existing outputs are
refused. Full Python `--list` retains no execution log; inventory is not testing.
Source hashes bracket selection/imports as well as execution; they are not
runtime attestation against a compromised host or preloaded altered module.

During development run the useful affected suites; preserve
source/command/results/failure evidence. Reuse unchanged-source evidence only
with exact production/dependency/build pins. Source-text checks are not compilation
or security analysis; models are not Solidity execution. Never add overlapping
test counts as new coverage or waive a test by changing the production safeguard.

Dependencies use the committed lockfile and no npm lifecycle scripts. Review
resolved versions and integrity; custom code does not inherit upstream audits.
At release and after source/dependency/compiler/settings changes, consult the
current official compiler-bug list as well as version-tagged documentation.
The [November3 assessment](../reports/smart-contract-lp-audit-20261103/compiler-assessment.json)
pins six disclosures for0.8.26 and the exact AST/settings applicability; it does
not prove future source or compiler lowering safe. Preserve the pinned build
unless a reviewed, verified toolchain change is separately made.
For the separate Python3.12 static-analysis environment:

```bash
python3.12 -m venv .venv-slither
source .venv-slither/bin/activate
python -m pip install --require-hashes --only-binary=:all: -r requirements-slither.lock
bash scripts/verify-slither.sh
```

Each static run reserves a new `reports/slither.XXXXXXXX/` directory before
invoking the analyzer. Optional `POPL_SLITHER_OUTPUT_DIR` must name a new
directory; an existing path is refused. Version/report/diagnostic/review files
remain there on failure, and the path prints on exit. Analyzer exit255 means
findings, not approval; analyzer/log-capture/checker failures still fail. The
checker strictly loads JSON objects and preserves source/finding coverage gates.
CI uploads only these new static directories. Older canonical analysis/review
files are not deleted or refreshed automatically.

The source-current default is
`evidence/bitmap-static-20261203/static-review.json`, bound to the exact bitmap
build. Actual Slither reuses its accepted100-source normal compiler AST through
`--foundry-ignore-compile`; this refresh requests no rebuild. All604 detector
records are preserved:40 current individual reviews plus564 unique exact
description/referenced-source reuses. This is review coverage, not604 bugs/fixes
or independent audit. The old F6 review and actual scan keep their original pins.
See the [current static scope](https://github.com/ABEF/AAA/blob/ed636580b72875d9f69d8d3cf1ec5d71b553fc2e/reports/CURRENT_REVIEW.md#refreshed-bitmap-static-analysis).

Only the selected default path changes in the checker. Source drift, missing/new
records, classifications, duplicates and narrow per-entry write-bundle comparison
rules still fail closed. Three NEW admission methods use the actual complete
projection/current sources and CLI; unchanged checker-model or contract suites
were not rerun. Two affected existing admission methods also pass using the
actual ignore-compile facts and an independently calculated source delta. The
published detector projection omits repeated supporting
metadata while preserving every original record/description/classification;
raw analyzer hashes/private provenance stay recorded.

After relevant source/dependency/compiler/settings changes, run the analyzer and
review affected findings. Reuse only source-valid records with explicit limits;
never update old pins or weaken matching to hide drift. Default/source-integrity
checks alone are not analyzer execution or green CI. Preserve normal runtime,
initcode, constructor, financial and gas/padding gates. Public rollout remains
separate; no services, journals or checkpoints are adopted by this review.

## Focused keeper verification

The focused selection includes current portfolio, ProtocolPolicy1 and integrity
regressions alongside historical cases. `--list` proves selection only and runs
zero test bodies; count actual scoped executions separately.
It now includes16 action-resilience regressions: streaming RPC, immutable endpoint
configuration, metered contract reads, strict fields/uint256 overrides, paid
recovery and source6 transient conditions. The cited858-method historical inventory
ran zero bodies; it is not the current selection count. [Source-scoped stages](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/consolidation-20261103/VERIFICATION.md)
and [earlier evidence](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/action-resilience-audit-20261102/VERIFICATION.md)
retain negative controls, source scopes and the Unix-only skip.

```bash
python3 scripts/run-keeper-tests.py --list --output path/to/new-selection.json
python3 scripts/run-keeper-tests.py --output path/to/new-keeper-results.json
```

`--list` validates and writes the selected modules/classes/methods without running
test bodies; `execution_performed:false` and `tests_run:0` are not test passes.
The dedicated CI list now includes the newer confirmation/checkpoint, cadence,
principal-delivery, telemetry/watchdog/revert and conversion-header regressions.
Imported fixture classes are not executed twice; duplicate/empty/wrong-identity
selection fails. Full `verify.sh` separately discovers the wider Python suite.
Use the [whole-project verification](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/whole-project-audit-20261029/VERIFICATION.md)
for narrow selection checks; it does not claim all selected methods ran again.
Unix-only assertions remain explicit on other hosts; Windows success does not
qualify Linux operation.

## Fork and operating qualification

The separate [current native-pool harness](../test/CurrentNativePoolFork.t.sol)
and [bounded read-only runner](../scripts/run-current-pool-fork.py) replace the
archived wrapped fixture for this campaign. [Verification](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/current-pool-fork-20261026/VERIFICATION.md)
records 11distinct successful methods across source-bound affected runs, not a
fresh whole final11-case pass. Pinax served the fixed chain4663 block; mock
governance/VRF/correlated USD feeds and fork-funded balances are explicit.
ETH100 activation, ETH5 growth and ZZZ100 activation pass in the stated fixture;
an unfillable larger growth quote correctly reverts with atomic backing intact.

From the repository root, replace the executable/output placeholders:

```sh
python scripts/run-current-pool-fork.py --solc REVIEWED_SOLC_0_8_26_PATH --output NEW_EVIDENCE_DIRECTORY
```

Forge must be on PATH or supplied with `--forge`. The runner checks the pinned
Forge/solc versions, strips inherited compiler overrides, verifies the effective
normal Forge configuration and actual source inputs, creates an exclusive output, uses
the keyless Pinax endpoint by default, and permits only read RPC methods through
its bounded serialized relay. Optional `ROBINHOOD_FORK_RPC_URL` comes from outside
Git; do not paste credentials into commands or logs. It never broadcasts. A
future whole run must contain all 11expected methods with no skips; the legacy
dirty runner and old fixture evidence were not repurposed.

The committed fork CI job now invokes this current runner, with a checksum-pinned
official Linux solc0.8.26 download verified before execution. It retains the same
reviewed normal profile and read-only relay; the historical dirty runner is not
used or overwritten by that job. This wiring was checked statically, not run on
GitHub or against live RPC during the audit. Require actual exact-revision CI
artifacts before saying it passed. [Compiler/dependency scope](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/whole-project-audit-20261029/COMPILER_DEPENDENCIES.md).

Actual feeds/routes, real keeper/rebalance and target-gas qualification remain
open. Provider batching hit a documented429; serialized archive success is not
production SLA/provider approval. Do not copy old Pons/WETH fixtures as current
evidence or add overlapping attempts to the 11-method count. Three layers remain: local adversarial tests,
selected Robinhood mainnet fork and Robinhood Testnet wallet/operator rehearsals.
The concrete production Registry deliberately pins chain4663 and mainnet native
runtimes. A byte-identical full venue flow cannot simply be redeployed on a
different testnet. A testnet rehearsal needs an explicit reviewed test-only
binding/profile with mocks/limits declared; it qualifies only that scope. Keep
actual mainnet-venue qualification in the selected fork/approved rehearsal, never
weaken production pins or label test dependencies real.
See [release preflight](PRODUCTION_PREFLIGHT.md) and [sole Todo](../TODO.md).

Fresh contract source: accounting7/custody5/governance2/fee1/canonicalV10/mint2 with
portfolio2/maintenance3/compound4/LP2/quality1/confirmation3 and separate manual
emergency2. Inventory uses schema17/reinvest1/20 callable helpers plus2 inert Factory data children, royalty4/reporting5; schema6/accounting4 and
schema5/accounting3 remain explicitly historical. Local actual-v4-core portfolio
checks are source-scoped with mock external dependencies, not live qualification. Preserve actual historical
Anvil profiles and immutable runtimes. The following local scaffolds remain
historical accounting3/governance2/fee1/localV4, ETH/fixedZZZ inputs,
$100activation/$5growth,3/1/3% defaults with 10% ceilings, gas separate. Parked status
is 4, not a historical code6. Local scaffold is unsealed/local-only; it does not
approve real addresses. The historical local-stack launcher rejects incompatible
current pricing/native artifacts before creating state/processes. Preserve
existing Anvil/journals; use their actual historical configuration.

## Fixed deployment artifact family

Current schema17 pins the SeaDrop closed normal compiler output and exact source
bytes. Schema16 remains an explicit historical artifact family; earlier
schema15/14 artifacts remain frozen and separately scoped.
An independently rebuilt Forge artifact can normalize CRLF source content or
add unused auto-detected remappings in metadata, changing creation hashes.
Equivalent settings or Solidity source bodies
do not make exact bytecode pins interchangeable. Preserve compiler input/output,
source bytes, runtime/creation/part hashes and constructor arguments together.
Use those reviewed exact deployment artifacts or review and re-pin the complete
new family; do not silently copy observations into approved configuration. See
[Factory storage2](FACTORY_CODE_STORAGE.md) and [preflight](PRODUCTION_PREFLIGHT.md).
No deployment is authorized by this procedure.

## Metadata2 source and focused verification

The [lifecycle implementation](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/metadata-lifecycle-fixes-20261116/VERIFICATION.md)
adds a read-only lens/context to the existing NFTCanonical helper; the canonical
writer, record format, constructors and module count remain. Four new read ABI
methods plus the existing expanded internal event hook are documented in the
generated reference. Fresh exact compiler/source/runtime pins are mandatory;
schema17/V10 labels alone do not approve new bytes or update an old deployment.

New lifecycle/notification/differential-renderer test hosts and keeper/browser
methods target changed compositions. The old NFTMetadata fixture now binds its
real NFTCanonical lens; only its explicitly adapted outage method is selected.
Historical renderer bytes in the test helper are a pinned differential oracle,
never a production artifact or current runtime. Compiler/harness failures and
corrected attempts remain in the source-scoped record. Do not rerun unchanged
suites simply to refresh dates; preserve exact selection and failed stages.

## Current tests versus historical compatibility

Age alone is not a reason to delete a test. After a behavior/profile change,
classify the assertion and its actual imports before adapting or retiring it.

| Test group | Maintained purpose |
| --- | --- |
| Activation final-six source-scoped components | Fresh Oracle codecs, transaction-only Pricing, feed identity, LP sentinel and Royalty status/Book checks are preserved with exact sources in [the engineering archive](../reports/activation-final-six-20261118/engineering/MANIFEST.json). Two affected actual Rewards canonical methods and one affected existing1,000-NFT producer re-execute for six changed source files;13 cold cases all fit20M/full20%. Frozen controls stay unchanged. New F6 Python controls are discovered by the maintained Python runner; historical loader controls use explicit archives. No unchanged full suite is claimed. |
| HistoricalExactRoyaltyAllocationV4 / RoyaltyAudit20261105 | Raw-tree allocator methods explicitly import frozen V4 and are historical, not round2 regression coverage. Changed cooling helpers use recorded slots/account cooling; old slot8/node guesses are removed. Keep old V9 producer evidence source-scoped. |
| RoyaltyRoundPrototype20261118 / RoyaltyRoundsIntegration20261118 / RoyaltyRoundsCapacity20261118 | Current allocation2: independent integer oracle and wrap/cohort cases; actual ledger/canonical/fault regressions; separate1,000-NFT full Entry/gas exports. Historical methods remain unrun unless affected source/fixture work justifies selection. |
| RoyaltyBalancePolicy20261118 / test_factory_payload6; historical test_factory_payload5 | Current F6 activation-read cap, original gas tuple/revision, exact payload/runtime identity and unsigned preparation. The explicit F5 archive retains its own source scope; capacity/settings alone do not qualify the selected operating gas budget. |
| RoyaltyActivationFunding20261118 / ManagerPlacementProofReuse20261118 | Actual partial-frame funding/read-fault isolation; retained placement/callback proofs, source/ownership mutation rollback and exact input admission. These focused component checks are not maximum-state Entry qualification. |
| RoyaltySyncedPrefundImport20261118 / affected Q03 funded-abort control | Synced ETH/ERC20 target prefunds are classified once at import; imported owner rights/future receipts/orphan allocation drain and total-overflow atomic retry. The separate affected abort control proves restored source rights; historical canonical formats remain separate. |
| NFTRoyalties / NFTMetadata / NativeCustody | Current economic rights, outage behavior, metadata and runtime identity. Remove old rounding-loss expectations from current imports; explicitly reject incompatible old identities. |
| CombinedCapacityGas | Current default gas and atomic failure/isolation. A former12M success assumption is not valid evidence after changing the optional sync default to1M; target qualification stays separate. |
| CollectionScale / NFTRightsInvariants | Explicit initial holding/cutoff/zero-cohort cases, exact whole-unit royalty conservation and real post-opening claim activity. Keep LP fractional bounds separate; a handler that only reverts is not claim coverage. |
| Preparation / holder return / portfolio / canonical fixtures | Mint every required NFT before closing the sale; place activations deliberately before or after cutoff. Preserve earlier earned rights through transfers, pause, both LP legs, exit and import rather than relying on zero claimables. |
| Exact royalty backend/source-wire/profile tests | Reporting5 retains original-currency rights. Historical schema16/V9 source-wire and checkpoint evidence keeps its original scope; new opt-in mint2/V10 read/owned-claim checks are explicit and do not relabel those fixtures. Synthetic RPC models do not establish actual source/runtime compatibility. |
| SeaDrop integration/quota/canonical/handoff and consumer tests | Current Mint2/helper1/V10: original issuance, lifetime/phase counts, atomic payout rollback, guarded callbacks and canonical books. The NFT uses a predeployed renderer/three constructor arguments. New Python consumer tests cover explicit mint2 reads/claims, UseOpenSea rejection and preserved default1, not marketplace/hosting acceptance. |
| Original-currency2/window3, historical conversion and versioned production readers | Keep separately pinned historical fixtures/imports and negative compatibility checks. Do not relabel them current4 or remove coverage needed for old runtimes/journals. |
| Current CLI/template tests | Exercise actual schema17 with production_v15/production_observer_v15 and the deliberately blocked current template. Schema16/older fixtures require explicit historical mode; source consistency cannot approve deployment or operating readiness. |

Run focused changed assertions and affected behavior. Preserve genuine regression
failures; change an expectation only when the approved rule or explicit profile
changed. Do not raise a gas budget, weaken an invariant or replace a failed read
with zero merely to keep a test green. The [current audit](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/last24h-audit-20261105/VERIFICATION.md)
separates these maintenance corrections from production source verification.

Use [operations](OPERATIONS.md), [operator manual](OPERATOR_MANUAL.md),
[current context](../TODO.md#verification-and-history) and [feature evidence](../TODO.md#tasks-by-area).
Keep keys outside Git. No command here authorizes public deployment or transactions.
No integrated bridge/creator-inbox services are required for this release.

The backend now supports explicit `mint_integration_version:2` on accounting7,
with V10/fixed helper/SeaDrop read bindings and owned-claim preparation. It rejects
direct mint drafts before RPC. Omitted/default1 remains V9. This source support
does not adopt or deploy a website, signer, running service/configuration, old
checkpoint or journal. Actual OpenSea stages/proofs and operation remain separate.

Earlier source9 accounting7/LP-allocation1 uses the explicit schema16 graph and
constructor-fixed RewardsCanonical. Exact raw-tree replay replaces LP indices;
checkpoint1 remains historical6-only. See [integration evidence](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/exact-lp-integration-20261106/VERIFICATION.md)
for test maintenance, final normal/static/ABI pins and measured limits. Earlier
source-scoped test descriptions/counts do not establish current qualification.
