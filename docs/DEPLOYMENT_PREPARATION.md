# Offline deployment preparation

The earlier **fixed-artwork V12** local rehearsal reconciled 44 receipts,
39 instances and 124 binding/state checks on isolated Anvil. The construction-only graph stayed
unsealed. [Rehearsal and evidence checks](#isolated-local-construction-rehearsal).

The [historical F6 construction rehearsal](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/f6-construction-20261120/REVIEW.md)
verifies all25CREATE/19binding transactions,39instances,112binding/state assertions
and172additional defaults with real normal Access/Registry. Its separate unsealed
control fixture verifies35permission calls. Full target release arguments, real
dependencies, fees and seal/public-opening approval remain unqualified.

Use [prepare-deployment.py](../scripts/prepare-deployment.py) to review the **fresh schema17 / mint3 /
canonical V12 / execution-price1 / LP-routing3** construction graph. It reads the
accepted normal compiler objects and local source files; it does not compile,
contact an RPC, read a key, sign, deploy, configure a contract or seal anything.
Historical deployments, browser signing and running configurations are unchanged.
This plan covers a fresh initial home-chain release, not successor funding,
canonical import, a historical profile upgrade or a deployment resume.

This is a construction and size review, not production approval. The separate
[release bundle](FROZEN_REVIEW_BUNDLE.md) packages audit inputs; the separate
[production preflight](PRODUCTION_PREFLIGHT.md) describes the narrower V12 mint
readback and the outstanding full-graph admission work.
Use a complete checkout with the exact dependency sources installed, as described
in [Development](DEVELOPMENT.md). Missing or changed local source/artifact bytes
are refused; the planner does not install packages or fetch replacement evidence.

## Select the exact reviewed build

### Fixed artwork release candidate

Use **one PoPL release** for every fresh review. Its compiler identity is
`guarded-fixed-artwork-20261214` with mint3, Policy2, accounting7, payload7 and
canonical V12. Those identify different interfaces in a single release.
Use the [source manifest](../release/popl.json) with SHA-256
`31cc730dd4d064af5f12a7eb2b5512e9fa5f6d3a2939e69e4c21abc840b605a1`.
This release adds [deadline recovery](OPERATOR_MANUAL.md#check-observation-gas-across-a-timing-boundary)
and keeps observation failures visible during an independent harvest review.
Verify the [38-file keeper](../evidence/v12-keeper-wakeup-20261231/INDEX.json)
and all 175 support files. The guarded compiler inputs, website and gas
limits are unchanged. The payout interval and refresh recovery companions
run from the trusted checkout. They are separate from the service bundle.

The previous `bc1a9b27…` added automatic observation timing relative to
`f4d577c2…`. Keep its [original identity](../evidence/v12-keeper-maturity-20261231/INDEX.json)
with its receipts and tools.

The preceding `f4d577c2…` changed only `scripts/reconcile-principal.py` and
`zzz_ops/management_base.py` relative to `6f571e6d…`.
Use the [schema 2 receipt review](OPERATOR_MANUAL.md#reconcile-a-ready-exit-before-another-payment)
and refresh the management source identity. Retain all earlier reports
with their original releases.

In `6f571e6d…` compared with `0d640103…`, three Entry modules changed and
`frontend_api/entry_binding_batch.py` plus the `WalletEntryBatch.sol`
and `WalletEntryBatch.json` read-only files were added. The
[optional binding reads](OPERATOR_MANUAL.md#verify-the-reduced-entry-request-count)
need a new activation policy identity. No deployable contract was added.
The previous `0d640103…` build grouped more getters under the same policy.
The earlier `abf01080…` build introduced
[optional Entry TLS reuse](OPERATOR_MANUAL.md#reuse-one-connection-per-entry-preview).
Relative to `e7095a92…`,
the `abf01080…` release changed only `frontend_api/activation.py`, `activation_config.py` and the new
`entry_rpc_batch.py` in the support set. Review the [Entry policy](OPERATOR_MANUAL.md#group-activation-and-growth-reads)
and bind its exact identity before using grouped previews. The current local
website requires every module in that manifest. Relative to reader `525216f9…`,
`v12/prepare.js` and `v12/claims.js` bind unsigned preparation to the
[reviewed configuration pair](OPERATOR_MANUAL.md#pair-the-reader-and-unsigned-previews).
The [earlier website](https://github.com/ABEF/AAA-website/tree/35974597c6acbc519caf82dc26c65621f907690f) predates
the queue and retry changes. It cannot satisfy this check by itself. Compared
with `d835f0b0…`, app.js, transport.js, reader.js and the service, server and
worker pins changed for [paired cards](FRONTEND_API.md#fixed-block-nft-detail-and-earnings).
Compiler inputs and keeper pins are unchanged. Review both ingress templates
separately. They are outside the packaged service files.
Build a fresh source-bound checkpoint before reviewing this listener. The
older clean-index proof and payout fork belong to their original source. Use the matched
`scripts/observe-fixed-artwork-mint.py` and `zzz_ops/v12_preseal.py` together
for [permission and currency verification](OPERATOR_MANUAL.md#verify-v12-pre-seal-permissions).
Relative to `80c566ea…` the reconciler now accepts optional batched
reads. The four added support files are the [unsigned payout planner](../scripts/plan-principal.py),
the page decoder and the helper source and artifact. The helper is exclusively
for read simulation. It adds no contract to the deployment sequence. Check
its exact bytes from the matching source checkout with
`python -I -B scripts/build-principal-page.py --solc PATH_TO_REVIEWED_SOLC`.
Use [the updated operator procedure](OPERATOR_MANUAL.md#reconcile-a-ready-exit-before-another-payment).
Preserve prior receipts under their original manifest. Start with the matching
sibling website checkout (`../../aaa-website`)
and the exact installed dependencies. In PowerShell set `$website` to that
checkout's root. The following check writes nothing.

~~~powershell
python -I -B scripts/popl-release.py --website "$website"
if ($LASTEXITCODE) { throw "Release check refused" }
~~~

The assembler resolves each of 101 compiler sources once, including 12
different from the ordinary root view. It checks the complete compiler input,
build controls, service and keeper membership, claim selector and limits,
website modules, stage mapping and image bytes. The browser has its own
Keccak helper. Demo assets used by the running site, old consumers, signer
configuration and financial data stay in their original locations.
This manifest includes the [handoff replay correction](EARNINGS_CHECKPOINTS.md#validate-each-replacement-attempt).
Rebuild and independently review checkpoints against the new service sources.
The contract output and website bytes are unchanged. Retain earlier evidence
and runtime packages under their original identities.

The current 175 supporting files include the indexer writer, `indexer/monitor.py`,
alongside the event decoder. Use a fresh directory and check the
[history restore and claim procedure](CLAIM_PLANNING.md#rehearse-claims-and-recovery-together).
The earlier assembly receipt covers only its original files.
Versioned storage descriptors in the output are required by the observer.
They authorize no alternate deployment.

For an offline copy follow [the assembly procedure](#prepare-the-guarded-v12-candidate).
Do not compile the root tree, mix files from different builds or change
a pin to force acceptance. A fresh source release still requires new reviewed
configuration, code pins, checkpoint and consumer checks. Keep every older
journal, checkpoint, review and result on its original revision.

### Reproduce the staged release

Run these offline from the AAA root with a reviewed copy of
[clean.py](../rehearsal/popl-complete/clean.py). Use a private, immutable
`REVIEWED_ASSEMBLY` outside both source trees, including the original receipts.
Do not start any service there. Supply the matching guarded compiler directory
containing `output.json.gz`. Each build needs a new, empty location whose parent
exists. The final directory itself must not exist.

```text
python -I -B rehearsal/popl-complete/clean.py --inspect --reference REVIEWED_ASSEMBLY
python -I -B rehearsal/popl-complete/clean.py --check-index --reference REVIEWED_ASSEMBLY --website ../../aaa-website
python -I -B rehearsal/popl-complete/clean.py --reference REVIEWED_ASSEMBLY --website ../../aaa-website --build GUARDED_BUILD_DIR --output NEW_DIRECTORY
```

1. Inspect the reference. The gate checks the pinned manifest, catalogue and
   every expected byte, rejecting extra paths including cache directories.
   This step reads no Git index and executes no code from the assembly.
2. Check both indexes without writing a build. Exit 2 lists missing and
   differing required paths per repository. Exit 1 means verification failed.
   Stop on any nonzero exit. Review each path with `git diff` and
   `git diff --cached` in the owning checkout. Preserve existing staged
   choices. A changed release requires separate pin review.
3. On a match, rebuild from the two indexes. The gate reads 243 AAA inputs
   including the pinned assembler, 2,179 website inputs and 39 verified local
   Solidity dependencies. It checks the full output and the selected indexes
   again. Require exit 0, `checkout.json`, `index_matches=true`, `equal=true`
   and the [reviewed output digest](../evidence/popl-offline-20261231/RELEASE.json).
   Preserve any failed output and select a fresh path before retrying.

[The real index receipt](../evidence/popl-offline-20261231/STAGED.json)
records both input digests and the exact changes since the earlier refusal.
For a new mismatch, review each named path in the owning checkout. Compare
`git check-attr text eol -- PATH` with `git check-attr --cached text eol -- PATH`.
Preserve partial staging before any authorized update. Stage only independently
verified bytes. Inspect both indexes again after either one changes.

### Check a published release pair

The [website revision](https://github.com/ABEF/AAA-website/commit/2a2c672c01c304c2a4302edf031c43863b210584)
is paired with the `31cc730d…` release manifest. Check the exact full IDs
against the reviewed pair. In each clean checkout verify `git rev-parse HEAD`
and an empty `git status --porcelain --untracked-files=all`. Verify all 39
locally supplied compiler dependencies against `compiler.compiler_content_sha256`
in the manifest. Copy only those paths into the isolated, ignored dependency
directory. Supply the previously reviewed compiler output separately.
Never reuse the application's working directory for the clean build.

Seven AAA inputs initially had different working and staged attribute rules.
Use the committed attributes and command-scoped `-c core.autocrlf=false -c core.eol=lf`
for deterministic checkouts. Preserve CRLF in `frontend_api/activation_config.py`
and the two original `PENDING.json` and `RECOVERY.json` receipts in
`evidence/popl-follow-20261219`. Verify the receipts against their original
`INDEX.json`. Do not normalize the tree or change global Git settings.

Run `python scripts/check-python-publication.py --revision AAA_COMMIT` on
the selected AAA revision. Repeat the [two-index procedure](#reproduce-the-staged-release)
using the verifier from that revision and a separate, reviewed reference
directory. Check both worktrees are still clean. Keep the two commit IDs,
manifest digest, both input digests and complete output digest together.
If either branch advances, compare the affected paths and rerun the gates
whose inputs changed. A documentation change alone cannot alter the recorded
identity of an earlier build.

To diagnose unpublished work separately, add `--worktree` to the last command
with a different destination. Only `worktree.json` is produced as the comparison
receipt. It cannot satisfy the index check. The earlier [2,460-file proof](../evidence/popl-complete-20261230/INDEX.json)
belongs to its original release. The current build has 175 support files and
2,464 total output files. This comparison reuses compiler output. Verify the
compiler independently and reproduce both approved revisions in clean checkouts
before adoption. No check authorizes publication or service changes.

### Review the guarded V12 build offline

Use `guarded-fixed-artwork-review-20261213` for the
[separate gross-debt guard](ECONOMICS.md#fees-during-an-lp-increase).
This is the original **reproduction identity**. For new unsigned plans use
[guarded-fixed-artwork-20261214](#prepare-the-guarded-v12-candidate) with
a separate source directory. Retain the frozen V12 inputs and results for
comparison. Never reuse their runtime pins, approvals or history.

The [reproduction](../evidence/v12-guard-release-20261213/INDEX.json)
starts from pinned Git blobs, installed dependency bytes and the fixed-artwork
overlay. It verifies the original compiler input, replaces only the LP executor
source and checks both guarded compiler streams byte for byte. The manager
also changes because it embeds executor creation code. The projected manager
leaves 546 bytes of initcode and 117 bytes of runtime headroom. The first
inert royalty data carrier returns exactly 24,576 bytes including its three-byte
prefix. Check actual returned data, not the carrier compiler template.

Use the reviewed Windows solc 0.8.26 executable, installed dependencies and a
new private output directory. The optional second command requires the
original isolated V12 attempt and adjacent independent reconciliation.

~~~powershell
$g = "rehearsal/v12-guard-release"
python -I -B "$g/rebuild.py" --solc $solc --output $newBuild
if ($LASTEXITCODE -ne 0) { throw "Guarded build refused" }
python -I -B "$g/controls.py" --build $newBuild --attempt $attempt --output $newControls
if ($LASTEXITCODE -ne 0) { throw "Structural checks refused" }
~~~

For a separate private review, give `review.py` exactly these five JSON fields.
Use a trusted SHA-256 of the entire reviewed JSON file, 64 hex digits without
a prefix. The 64 KiB input bound and the V12 constructor units below apply.

| Field | Required input |
| --- | --- |
| `review_profile` | `guarded-fixed-artwork-review-20261213` |
| `bootstrap` | Actual intended direct EOA sender, independently of governance |
| `starting_nonce` | Canonical decimal string for the reviewed first nonce |
| `constructor_input` | Complete [V12 input](#inputs-and-outputs) with all 25 top-level addresses matching the direct sequence, including the 19 intervening bindings |
| `children` | Exact role-to-address map for the 12 internal helpers and two carriers in the constructor inventory, from a separately checked rehearsal or independent getter observations |

~~~powershell
python -I -B "$g/review.py" --build $newBuild --input $review --input-sha256 $reviewedSha --output $newResult
if ($LASTEXITCODE -ne 0) { throw "Guarded review refused" }
~~~

Require 39 exact constructor lengths, 1,166 immutable offsets, 124 expected
reads, the expected graph digest and the correct sender. Changing only
governance in the isolated control changed the Access constructor and expected
read digest while **every projected runtime hash stayed identical**. Verify
`bootstrap()` against the CREATE sender and `governance()` against the chosen
wallet. Verify keeper separation and all grants and revocations separately.

Missing children block the full projection. Never predict a factory nonce
or reuse lab addresses for launch. Even a complete offline review cannot
verify the supplied discoveries, constructor execution, grants, contract
control or fees. On drift stop, keep the original files and start a fresh review
with independently reconciled inputs. No service restart is required. Keep
the [actual pre-seal checks](OPERATOR_MANUAL.md#verify-v12-pre-seal-permissions),
independent code review and separate release approval mandatory.

### Prepare the guarded V12 candidate

For the offline review use the [guard reproduction](#review-the-guarded-v12-build-offline)
or the byte-identical verified build directory containing `output.json.gz`.
Set `$newBuild` to that directory, `$website` as above and `$capsule` to an
unused private directory in an existing parent. Use the same folder for
all source flags. `--build-profile` may confirm only the selected build.
The source check alone does not verify output bytecode. Full assembly
checks compiler output, 49 size records and written files before creating
`POPL.json`. A partial directory or mismatched digest must be set aside.
Use a fresh destination after correcting the inputs. No node is required.

~~~powershell
$build = "guarded-fixed-artwork-20261214"
python -I -B scripts/popl-release.py --website "$website" --build "$newBuild" --output "$capsule"
if ($LASTEXITCODE -ne 0) { throw "Stop on capsule mismatch" }
python -I -B scripts/prepare-deployment.py --build-profile $build --source-capsule $capsule --input $constructors --output $newPlan
if ($LASTEXITCODE -ne 0) { throw "Stop on constructor refusal" }
python -I -B scripts/prepare-deployment-sequence.py --build-profile $build --source-capsule $capsule --input $constructors --deployer $sender --starting-nonce $nonce --output $newOrder
if ($LASTEXITCODE -ne 0) { throw "Stop on sequence refusal" }
python -I -B scripts/prepare-preseal.py --build-profile $build --source-capsule $capsule --input $setup --output $newSetup
if ($LASTEXITCODE -ne 0) { throw "Stop on setup refusal" }
~~~

Use the fixed-artwork constructor and pre-seal [input formats](#inputs-and-outputs).
`$sender` is the proposed public CREATE sender and `$nonce` its independently
reviewed decimal starting nonce. Each output must be new. Keep unknown fields
null. A command can successfully write a **blocked preview**. Inspect missing
fields and compare 25 proposed creations, 19 bindings and all 39 instances.
The keeper must differ from the sender, guardian and governance. Resolve
Activation Entry's assets from `Registry.activationAssets()` and Claim Router's
ledger from `NFT.royaltyRewards()` only against independently verified parent
records. The constructor planner deliberately keeps those getters unresolved.

Generate fresh SeaDrop source pins and a new reviewed manifest using the same
capsule. Follow [the operator cross-check](OPERATOR_MANUAL.md#match-guarded-v12-consumers).
Keep the previous local deployment runner and its evidence checker on their own
profiles. Neither qualifies this candidate. This procedure grants no authority
to create contracts, configure them, seal, switch services or open the sale.

[Offline evidence](../evidence/v12-guard-admission-20261214/INDEX.json)
records source and fixture hashes, including two distinct scenarios for
constructor inputs and populated runtime comparisons. Inspect the
[internal static review](../evidence/v12-guard-static-20261214/INDEX.json)
with `python -I -B rehearsal/v12-guard-static/review.py --check`. Add
`--export $newPrivateFile` for the individual dispositions. Prior matches
cover directly referenced bytes only. Recheck transitive dependencies and
get independent review of the final code and configuration.

### Compare all construction records with the reviewed inputs

Use [check-v12-construction.py](../scripts/check-v12-construction.py) from a trusted checkout
with the clean private assembly built above. This offline companion pins release
`31cc730dd4d064af5f12a7eb2b5512e9fa5f6d3a2939e69e4c21abc840b605a1`.
Keep the original constructor input, starting nonce and the independently
reviewed schema 4 [pre-seal observation](OPERATOR_MANUAL.md#verify-v12-pre-seal-permissions).
A later governance transfer cannot establish who controlled the original setup.

~~~powershell
python -I -B scripts/check-v12-construction.py --source-capsule $capsule --input $constructors --starting-nonce $nonce --preseal-plan $historyPlan --preseal-result $historyResult --captures $captureDir --output $newComparison
if ($LASTEXITCODE -ne 0) { throw "Stop on construction mismatch or unavailable evidence" }
~~~

Use only with separately authorized historical records. `$historyPlan` is
the original `--preseal` input and `$historyResult` its successful, separately
authenticated observation for the same closed, unsealed graph. `$constructors`
is the **input** to prepare-deployment-sequence, with all original constructor
values supplied. Keep the original decimal nonce even if other transactions
have since landed. Choose a new private output file outside the capture directory.

Store exactly `01.json` through `44.json` in reviewed sequence order. Each file
is a UTF-8 JSON object with the following keys, containing RPC **results**.
Keep unmodified originals privately. Allow at most 2 MiB per file, 16 MiB total.

| Key | Required record |
| --- | --- |
| `transaction` | Full transaction by hash, including type, network, nonce, input and inclusion slot. Only ordinary types 0, 1 or 2 from the same direct bootstrap EOA, with zero native value. |
| `receipt` | Matching successful typed receipt with logs, slot and exact contractAddress or null. |
| `block` | Canonical block by number with the transaction hash array. |
| `sender_code` | Independently observed bootstrap code at that block. Must be `0x`. Check delegation and prior account history separately. |
| `trace` | Full successful callTracer root and descendants, with value on root and CREATE frames, exact inputs and returned code. CALL, STATICCALL and CREATE only, at most 512 frames and depth 32. |

The checker compares 25 direct creations, 19 exact binding calls, all 14 child
creations and the initial Access grant and binding logs against the reviewed
history. Activation Entry and Claim Router use the two observed factory-child
addresses. It compares every returned runtime to the guarded immutable projection.
Read the 44 digests in sequence order. A match only establishes consistency
of supplied records. Independently confirm provider integrity, finality, chain
ancestry, transaction authenticity, control of the sender and all subsequent
configuration. Never manufacture missing traces, infer children from factory
nonces or edit a receipt to fit a provider format. Preserve refusals, obtain
independent evidence and repeat to a fresh output. No automatic retry or seal.

### Frozen mint2 preparation profiles

For historical evidence and recovery use the
[original instructions and tools](https://github.com/ABEF/AAA/blob/1ea9cff0c03407b56df678453625e1b88b1c3615/docs/DEPLOYMENT_PREPARATION.md#frozen-mint2-preparation-profiles)
at their recorded revisions. Current preparation commands refuse those builds.

### V12 reproduction and address checks

The historical baseline reproducer `scripts/build-fixed-artwork.py` requires exact pinned compiler input and
output bytes, build controls, source membership and all 49 recorded object
rows. Use absolute reviewed capsule and compiler paths and a fresh output
directory. Equal sizes alone cannot establish identity. Preserve failure
streams and investigate differences before preparing a new directory.
Never substitute a locally generated hash for an approved pin.

In V12 the unsigned planners reject governance, guardian, keeper or mint
recipient collisions with predicted contract addresses and fixed dependencies,
including a configured nonzero sequencer. Check bootstrap, discovered children
and paid recipient bindings again in the sequence and pre-seal reviews.
Keep unused TEAM supply reserved. A successful plan cannot prove control,
receiver acceptance, future implementation or trust independence. After setup
use the [extended readback](OPERATOR_MANUAL.md#extend-the-sale-check-to-policy2-and-lp-bindings)
and retain a separate full-graph launch gate.

### Check the compiled interface

After [offline assembly](#fixed-artwork-release-candidate), run the read-only
comparison from the repository root with the new complete directory. Use
the exact dependency tree and source checkout for the reviewed manifest.

~~~powershell
python -I -B rehearsal/popl-audit/review.py /review/NEW-PoPL
if ($LASTEXITCODE) { throw "Compiled interface review refused" }
~~~

Compare the [recorded result](../evidence/popl-audit-20261219/CALLS.json).
The screen matches 39 instance templates and 40 documented types including
two external price adapters and the shared type for two royalty code parts.
It checks constructor, receive and function rows, argument and output names
and types, selectors and mutability. Check examples, authority and semantics
separately. A mismatch stops adoption. Regenerate from independently verified
inputs and preserve the failed attempt. Never edit a stored result to match.

The pinned Solidity 0.8.26 output contains 25 warnings. The transient-storage
warning concerns transaction-wide lifetime. Review the clearing in
`ZZZContributionPricing._clear`, `ZZZOracle.endExecution` and
`endManagerExecution`, including a borrowed scope returning to its owner.
The tightest runtime margins are 32 bytes for Vault, 69 for MigrationBudget
and 94 for RoyaltyRewards. Check actual deployment arguments and constructor
output for every instance, especially dynamic strings and royalty data parts.

Recheck the [compiler advisory list](https://docs.soliditylang.org/en/latest/bugs.html)
at every freeze. The 19 December screen used via-IR and disabled the Yul
optimizer. SOL-2026-10 and -7 list a Yul optimizer condition, -9 and -5
require the legacy pipeline, and -3 and -1 were introduced after this version.
The AST contained no recursive struct declarations or named arguments in
`require` error calls for -8 and -6. No cycles appeared in direct declaration
references for -4 and -2. This does not resolve indirect calls, virtual
dispatch or generated Yul. Independently review spill behavior and the
storage-boundary conditions for SOL-2025-1. Retain the independent compiler
and bytecode review gate before release.

## Inputs and outputs

Start with the deliberately incomplete
[V12 input example](../config/deployment-preparation.fixed-artwork.example.json). Keep private material out of it.
The tool accepts only its explicit schema; no RPC URL, private key, signer or
broadcast option is supported. Copy the example to a new local review input;
do not fill production templates with invented values to obtain a pass.

| Input group | Required review |
| --- | --- |
| `schema`, `profile`, `chain_id` | Integer `1`, exact `schema17/mint3/V12/execution1/LP3` and decimal string `"4663"`. The canonical home-chain argument uses that chain. |
| `planned_addresses` | Public, unique intended addresses for the 25 externally constructed instances. Each is null or a full `0x` address. These are operator assignments in this component, **not calculated CREATE addresses or observed contracts**. The separate [sequence wrapper](DEPLOYMENT_SEQUENCE.md) can fill conditional top-level predictions from a public direct-EOA sender/explicit nonce. |
| `inputs` | Governance, keeper, guardian, future mint payee, sequencer, metadata URI, fixed ZZZ, native venue dependencies, SeaDrop/code hash and buyback ceiling. The example names every key. Native venue/ZZZ and reviewed SeaDrop identities must match this fixed source profile when supplied. |
| `qualification_evidence` | Null or 64 hexadecimal SHA-256 characters, without `0x`, for each named external-review category. A supplied digest remains unverified; the tool does not open it or approve that review. |

Amounts are exact decimal strings, not JSON numbers or human units.
For example, `buyback_maximum_trade_usd:"1000000000000000000000"` encodes
1,000 USD with 18 decimals; it is an encoding example, not an adopted spending
limit. That constructor ceiling must be positive and fit uint128. Roles may
share an address where the contracts allow it; production key separation and
recovery still require review. Known prohibited mint-payee collisions are
rejected. Governance cannot equal a planned protocol instance or a fixed
venue/token/SeaDrop dependency: these implementations cannot operate governance.
The existing controller-specific diagnostic remains. Unknown EOAs/contract
wallets and getter-discovered children still require live authority/callback
review; this offline check does not authenticate wallet control.

`sequencer:null` means unresolved; an explicit zero address is constructor-valid
but does not qualify sequencer/liveness policy. The fresh LP converter uses its
native-v4 zero-wrapper constructor; this does not restrict separate royalty
currencies or silently admit a WETH principal route.

From the repository root, after making a reviewed input copy:

```powershell
python scripts/prepare-deployment.py --source-capsule /review/NEW-PoPL --input /review/fixed-artwork-input.json --output /review/NEW-constructor-plan.json
```

The output directory must already exist and the output file must be new.
Exit 0 means a complete offline input/payload plan, **not permission to submit**;
exit 2 writes an incomplete blocked preview; exit 1 reports invalid/unavailable
preparation or publication uncertainty. Inspect both the exit status and the
result's missing inputs and per-constructor unresolved bindings.

`input_sha256` fingerprints normalized canonical input JSON, not the original
file's whitespace. `manifest_sha256` fingerprints the canonical result with that
field excluded. Neither is an on-chain `reviewHash`, `custodyHash` or address
attestation; do not substitute these tool fingerprints into contract calls.

Nulls are unresolved inputs, not zero addresses or default authorities. A partial
preview remains blocked where it cannot encode exact arguments. A full static
payload still depends on proving that its assigned addresses are the actual
addresses created in the reviewed sequence. The tool deliberately does not
select or reserve deployment nonces, predict addresses, reconcile receipts or
execute a resumable deployment. The separate [offline sequence wrapper](DEPLOYMENT_SEQUENCE.md) now derives conditional top-level addresses for25 creations/19 bindings and supplies them to this unchanged reviewer. It reserves no nonce, observes no account and does not predict factory children. Live reconciliation and all approval boundaries remain.

Outputs distinguish exact encoded constructor arguments/full initcode from
unresolved symbolic getter references. Fixed-width unresolved addresses can
still have an exact argument **length**; that does not make their **bytes**
known. Dynamic URI length includes ABI padding.

For V12 use the reviewed `inputs.base_uri` directory, e.g.
`ipfs://<CID>/art/` or `ar://<transaction-id>/`. The renderer concatenates
filenames directly, so the final slash matters. Both planners accept up to
4,096 ASCII bytes, IPFS identifiers matching the Qm or lowercase b forms,
or 43-character base64url Arweave IDs. Optional subdirectories use only
letters, digits and `._~-`. Empty, `.` and `..` path components, escapes,
queries and fragments fail. Verify the actual identifier, files, persistence
and retrieval separately before committing a nonempty root.
Only an explicit empty string reserves a one-time bootstrap
[`NFT.setBaseURI` step](PRESEAL_CONFIGURATION.md) before seal. Null means unknown.

The result always retains `ready_for_submission:false` and
`production_approved:false`. Do not paste a preview into a wallet or treat a
complete payload as a simulated transaction. Constructor external calls,
deployed runtime immutables, role authority, target gas and live dependencies
are not executed or verified offline.

## What is checked

- The accepted compressed compiler input/output and size record are pinned to
  their original bytes and source closure. Local source or build drift fails;
  historical artifacts are not relabelled. No new compiler or static-analysis
  run is needed for this Python-only tool.
- Constructor signatures and ordered arguments come from the accepted ABI.
  Constructor arguments follow creation code without a function selector.
  Inputs are typed; missing values cannot silently become valid configuration.
- Runtime size remains at most 24,576 bytes. **Full initcode, including ABI
  constructor arguments, remains at most 49,152 bytes**, including internal
  creations. No compiler/EVM limit or financial safeguard is raised.
  These are the [EIP-170](https://eips.ethereum.org/EIPS/eip-170) and
  [EIP-3860](https://eips.ethereum.org/EIPS/eip-3860) limits; encoding follows
  [Solidity0.8.26 ABI rules](https://docs.soliditylang.org/en/v0.8.26/abi-spec.html).
- The two RoyaltyFactory code-data carriers use their actual returned
  `0x5f5ffd || payload slice` runtime and exact dynamic bytes constructor data.
  The generic compiled `ZZZRoyaltyCodeData` runtime is not their deployed code.
- Source-defined construction and binding order is explicit. Internally created
  helpers are not offered as independent deployment transactions. All runtime
  template hashes remain templates, never observed immutable-specific pins.

Historical F6 runtime bytes/headroom: Royalty24,562/14, Oracle23,406/1,170,
Rewards23,983/593, Manager24,459/117 and Vault24,544/32. Access full initcode is48,580/49,152. Tight Royalty/Vault/Manager margins remain material; no size limit is relaxed. These figures belong to the exact accepted source; any constructor, dependency or compiler change needs a fresh reviewed build. All13 controlled cold activation/growth calls fit20M with full20%, worst16,460,899 raw/19,753,079 padded, but this is not constructor/provider/fee or release approval. The12M default and all operating safeguards remain unchanged.

## Binding and setup order

The output is an ordered review checklist, not an executable transaction queue.
Its graph contains 25 explicit constructions, 12 internally created contracts and
2 inert data carriers: 17 core contracts, 20 callable helpers and 2 inert children.

| Stage | Ordering constraint and verification |
| --- | --- |
| Controller | Review three nonzero role addresses. Its constructor creates RoyaltyFactory, both inert carriers and ActivationAssetsFactory. Record actual constructor receipts/getters. `Access.bootstrap()` is the actual CREATE sender, not automatically any of those three roles. |
| Policy | Construct ProtocolPolicy with the controller and valid mint recipient; bind it once through Access before policy consumers. Before sealing, configuration authority is bootstrap, not automatically the future governance wallet. |
| Standalone companions | Construct the fixed-controller Budget, renderer, Balancer, PortfolioPolicy and Confirmation before their respective Vault, NFT, Manager and Strategy consumers. Check reciprocal parent/core/venue getters. |
| Core and companions | Bind Vault in Access **before constructing VaultCanonical**, whose constructor reads that binding. NFTCanonical and FeesCanonical must refer to the same bound NFT/Fees modules. Bind each of the16 supported module IDs exactly once; never substitute a helper for a module. |
| Constructor children | Discover NFT royalty ledger/ClaimRouter, Registry assets/Entry, Manager executor, Balancer Math, Oracle Pricing, RewardsCanonical, Migration's CustodyValidation and Converter executor through their actual getters and receipts. Do not deploy duplicates. |
| Fixed ZZZ | Configure reviewed dual USD policies, then ActivationAssets' fixed ZZZ, Rewards' ZZZ asset and Migration's ZZZ identity with the same immutable Buyback token. Admit execution sources only after the fixed ZZZ is established. Native ETH remains the other principal asset. |
| Mint3 and rewards | Bind the SeaDrop mint helper. Match NFT-keyed drop, Merkle root, payout, fee recipient and payers. Require empty signed and token-gated paths and an official mint end matching the final public stage. Bind the LP converter to Rewards before sealing. Royalties retain their original currencies. |
| Operating configuration | Review actual pools, swap routes, prices, thresholds, fees, fixed order and content, mint phases/payers, confirmation settings, host and gas budgets separately. |
| Pre-seal review | Reconcile actual creation addresses/code/getters/permissions and all live prerequisites using the production inventory and release approval record. **This tool generates no seal call and does not authorize sealing.** |

RoyaltyFactory and ActivationAssetsFactory expose permissionless `create()`.
Unrelated callers can advance their creation nonces between transactions.
Accordingly, the ledger and assets addresses are getter-discovered references,
not promises based on fresh factory nonces. The two code-data children are
created atomically inside the factory constructor; that distinction matters.

## Configured V12 sale rehearsal

For a separate offline lab on Windows, use the exact constructor capture
directory and unchanged pinned Anvil binary from the next section. Use a
fresh directory with a private parent. The fixture accepts only the recorded
zero-value setup and matched instance identities. It cannot attach to a
running service. No sale key, public RPC or actual list is required.

~~~text
python rehearsal/fixed-artwork-v12/sale.py --anvil /tools/anvil.exe --source-capsule /review/NEW-PoPL --evidence /review/ORIGINAL-construction --output /review/NEW-sale-lab
~~~

This [fixture](../rehearsal/fixed-artwork-v12/sale.py) starts its own node,
uses disposable accounts and the archived SeaDrop runtime, configures a
synthetic Merkle sale and compares the observer at two confirmed anchors.
Review `SALE.json` and `node/cleanup.json`. Keep the underlying capture private.
A mismatched input digest, pending receipt, simulation or getter refusal
invalidates that run. Preserve it and inspect the cause. Never resume against
another node. [Recorded scope](../TODO.md#evidence-by-release).

## Isolated local construction rehearsal

The separate [local rehearsal runner](../scripts/rehearse-local-deployment.py)
creates its own disposable loopback Anvil process, port and genesis. It never
connects to a caller-supplied RPC or the existing Anvil instance. The offline
planner above stays unsigned and uses its explicitly selected trusted build;
this runner performs **local test
transactions only**, using disposable impersonation without reading wallet keys.
It never prepares or calls `seal()`.

The rehearsal constructs the exact selected trusted normal PoPL objects, binds Policy,
all 16 Access modules, the LP converter and SeaDrop helper, then discovers and
checks all 39 instances. Constructor simulations and actual receipts distinguish
expected runtime templates from the actual immutable-patched code. Internal
children are part of their parent creation transaction, not extra deployments
or extra gas to add again. The intended run has 25 creation transactions and
19 binding transactions,44 in total, all with zero native value.

The [offline checker](../scripts/check-local-deployment-evidence.py) accepts
the retained V12 evidence directory directly. It reconciles the full-cap call,
estimate and padded call with each submission, CREATE traces, receipt gas and
124 distinct checks after the final binding, including the fixed order, first
and last ordinals, Policy2 and V12 canonical schema. It starts no node.
Use the retained capture before considering a new local run.

```powershell
python scripts/check-local-deployment-evidence.py --evidence /review/v12-rehearsal --output /review/NEW-v12-reconciliation.json
```

### Historical F6 evidence and supplementary checks

The [20November F6 record](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/f6-construction-20261120/REVIEW.md) runs the
maintained graph against the original F6 objects, with no compiler run.
The worst padded NFT creation is14,214,479/32M;44transactions use144,113,280 raw
gas in total. These are controlled local measurements, not target ETH/USD fees.

The report-owned campaign adds172defaults and a second small Access/Policy fixture
with DISTINCT bootstrap/governance. Its35permission probes use only `eth_call`,
with separate exact-error recording; they do not alter roles or weaken the original
success-only wire admission. Bootstrap alone configures before sealing; a keeper
mapping grant is not `keeperAuthorized` until sealing. Both nodes are stopped.

For a separately authorized repetition from the exact reviewed checkout:

```powershell
python reports/f6-construction-20261120/run_campaign.py --anvil "C:/reviewed-tools/anvil.exe" --output "C:/local-reviews/new-f6-campaign"
```

The helper requires the exact reviewed binary hash, a new exclusive output path
and its frozen case manifests. It accepts no RPC/key/seal/public-signing input.
Do not repeat it merely to refresh evidence dates. Never adopt its addresses,
constructor doubles or controlled URI: that nonempty root consumes the one-time
choice and is not production content.

Extract the [campaign archive](../reports/f6-construction-20261120/evidence.zip)
into a NEW directory. The archive's `attempt1/full-graph` is the verifier input:

```powershell
python reports/f6-construction-20261120/verify_execution.py --evidence "C:/local-reviews/extracted/attempt1/full-graph" --output "C:/local-reviews/new-f6-check.json"
```

This offline supplement authenticates all132preflight calls/260nonce reads and
44local receipt headers, preserving the historical checker's weaker original
scope. It starts no node and submits nothing. The whole campaign ZIP is not the
old standalone checker's direct-ZIP layout; use the extracted full-graph directory.
Keep existing states/journals/services and all false approval flags intact.

### Controlled dependencies and gas scope

The node uses Cancun, a 32M block gas ceiling and normal runtime/initcode limits,
without code-size exemptions. External periphery dependencies are explicit
constructor doubles; the archived exact SeaDrop runtime is seeded locally.
Those are not public deployments or approved live dependencies. Registry's
native runtime pins and market configuration are not qualified by these doubles.
No live pool, price, mint phase, activation, LP, royalty or sealing campaign
is performed by this rehearsal.

Each transaction records estimated gas, a full 25% padded local limit, exact
padded-call simulation and actual receipt gas. This is a **local construction
and binding measurement**, not a Robinhood fee quote or spending-policy change.
The Manager's constructor reads controlled getter doubles; real dependency
execution costs can differ. Public deployment gas, L2 posting fees and approved
fee ceilings remain separate. Legacy12M defaults, the selected32M/full20% contribution candidate and24M/full25% maintenance remain unchanged; local construction is a distinct25% measurement.

### Running, stopping and interpreting a rehearsal

Run only from the reviewed checkout with exact accepted artifacts/dependencies
and the reviewed local Anvil binary. Unknown build/source refusal happens before
creating a new output directory or starting a node. Use a new directory for each run;
never select an old chain state, website dist, journal or existing rehearsal
directory. The runner must verify its child process owns the loopback listener
before mutation and retain its fresh chain/genesis identity. An occupied or
unverified listener fails closed; it is never reset or taken over.

The current launcher supports Windows and requires its exact socket/PID check;
it does not silently skip that check on another operating system. Example from
the repository root, with your reviewed binary and a new evidence directory:

```powershell
python scripts/rehearse-local-deployment.py --source-capsule /review/NEW-PoPL --anvil "C:/reviewed-tools/anvil.exe" --output /review/NEW-v12-rehearsal
```

The example selects V12 for a separately authorized fresh rehearsal.
The F6 and earlier captures below retain their original source scopes.
There is no RPC, key, existing-state, public-deployment or sealing option. The
controlled role addresses, metadata URI and buyback ceiling are test inputs,
not production choices. Output includes the process/genesis identity, dependencies,
source pins, 44 transaction records, 25 CREATE traces, 39 instance proofs, binding
reads, a plan reconciled to actual local addresses and shutdown evidence.

The [first source-bound rehearsal](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/local-deployment-rehearsal-20261115/REVIEW.md)
completed all 44 transactions. The largest was NFT construction: 11,337,831 gas
used, with a 14,172,289 padded limit. Total receipt gas was 141,382,621 across many
blocks, not one transaction or block. These are controlled local measurements,
not reusable production transaction limits or ETH cost estimates. That run used
the historical manual-reference family. Five later metadata objects changed;
the [historical selective metadata2 rehearsal](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/metadata2-rehearsal-20261116/REVIEW.md) verified those five changed constructors and required children locally.
AccessController changed again in the17November family; the earlier receipts
do not measure that new constructor or qualify its deployment gas.
Final public release construction/dependencies and actual target fees remain
unqualified.
Do not replay44transactions merely to refresh a report date; qualify changed
constructors and real release inputs through an authorized targeted campaign.

Independent review found a request-recording alias in that original run. Its
transactions, receipts, CREATE traces and getter results reconcile, but earlier
preflight gas/nonce/gasPrice descriptions cannot be treated as exact wire input.
The current recorder fixes this with immutable request/response snapshots; a
new focused regression verifies the fix without repeating the 44 transactions.
Original captures retain their source and limitation, not a corrected label.

To inspect the historical capture without starting a node, use its original archive.

```powershell
python scripts/check-local-deployment-evidence.py --evidence reports/local-deployment-rehearsal-20261115/evidence.zip --output path/to/new-offline-result.json
```

Use a new output file in an existing directory. The checker authenticates the
trusted build pins before reading build files, then reconciles receipts,
constructors, runtimes, exact submitted transaction fields and all112distinct
required binding/state observations. It independently derives constructor roles,
arguments/parents and getter expectations from the closed graph, permits only
the recorded read methods and intended sends/impersonation, and verifies exact
inert carrier payloads. Deleting or duplicating observations cannot satisfy
coverage. Captures with an explicit build ID must match its trusted files and
plan/result identity; missing IDs are accepted only for exact historical pins.
It reports the original
capture limitation explicitly and never supplies deployment/sealing approval.

The final evidence must show `Access.isSealed()==false`, the original bootstrap
still present, canonical state0, all module/helper links correct and no NFT/LP
positions created. Converter and mint-helper bindings do not enable them or
configure markets. Success never means production approved or ready to seal.

On failure, preserve the output and receipts and start a new owned chain/output
after correcting the specific cause. Do not resend into an unknown process or
try to resume a partial rehearsal. Shutdown terminates only the child this run
created; it never kills Anvil by name or administers the existing node. The
[source-scoped report](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/local-deployment-rehearsal-20261115/REVIEW.md)
records actual receipts, gas, verification and remaining qualifications.
## Selective metadata2 local evidence

The [historical metadata2 selective rehearsal](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/metadata2-rehearsal-20261116/REVIEW.md)
executed only its five changed top-level normal constructors: AccessController,
NFTMetadata, Migration, NFT and NFTCanonical. Seven necessary constructor-created
children yield 12 real instances; three Access module bindings and 63 expected
getter/state observations are reconciled. Full initcode/runtime limits remain
49,152/24,576bytes. Worst full 25%padded constructor14,208,779 fits 32M; eight actual
receipts use41,327,001 gas total. These are local costs, not Nitro complete fees.

Nineteen valid cold `tokenURI` snapshots plus a nonexistent-token rejection use
actual normal code, ten distinct controlled read counterparts and temporary
storage overlays. Full-width IDs and a 41-byte test URI yield worst 826,831 gas,
992,198 with 20% padding. All estimate/padded responses match the exact reference;
the cold trace records SLOAD 2100. No preset 470,966 warmed observation, fixture
estimate or successful-but-degraded response qualifies a production read budget.
Actual Oracle/source cost, final URI, provider/timeouts and OpenSea need their
own read-only qualification with expected semantic fields.

The source-frozen one-campaign scripts and captures are archival report evidence,
not a new public deployment CLI. The older full-graph checker still requires its
original 39-instance/112-observation capture; never weaken it to accept this
different 12-instance/63-observation scope. Both families retain exact pins.
The new node is stopped and the partial graph stays unsealed/bootstrap-owned/
unminted. Local addresses/fixture runtime pins must never populate release
inventories or existing journals. No service/watcher/server restart is needed
for the report or documentation update; no running profile is adopted.

## Remaining deployment requirements

The native Registry's chain, fixed ZZZ and venue address constants must match
the intended release. Matching public address text does not verify live code
hashes, proxy controls, venue wiring, market depth or usable execution. Optional
price-reader deployment and admission remain separate, qualified decisions;
they are not silently added to the principal deployment graph.

V12 Access sealing checks Policy2, distinct modules, canonical parents,
matching nonzero contribution/exit ZZZ, mint recipient, nonempty artwork base,
mint profile 3 and a nonzero order hash. Verify the exact reviewed hash and
directory independently. A seal permanently removes bootstrap authority and
does not qualify OpenSea, live content, markets, deployment fees or services.
Use the [operator manual](OPERATOR_MANUAL.md#offline-deployment-preparation),
[address inventory](DEPLOYMENT_ADDRESSES.md),
[OpenSea procedure](OPENSEA_MINT.md) and
[release approval record](RELEASE_CHECKLIST.md) for those separate requirements.

On a rejected input, fix the specific input and create a new output; do not
overwrite historical reviews. If an output already exists, preserve it. If the
process reports uncertain publication, inspect that exact output before retrying
under a new name. An offline rerun changes no chain state and recovers no
deployment; any later deployment/resume requires separately authorized tooling,
actual receipts and fresh address/nonce/binding reconciliation.

The separate [unsigned pre-seal configuration planner](PRESEAL_CONFIGURATION.md) now
validates/orders the twelve configuration families using the trusted current
ABI, while leaving unknown inputs blocked and live-state/authority/readiness
unverified. It includes human-price orientation and fixed NFT-forwarded
SeaDrop setup. No configuration is installed, seal call prepared or release approved.
