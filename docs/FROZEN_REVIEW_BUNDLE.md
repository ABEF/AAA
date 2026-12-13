# Frozen review package for auditors and rehearsal operators

`scripts/prepare-release-review.py` exports an explicit committed candidate for
independent review and reproduction. It is offline and read-only: it does not
start services, access a wallet, install dependencies, run tests, or approve a
release. It preserves the existing Anvil, browser journals and paused monitoring.

## Create and independently verify

Choose the **exact 40-character lowercase commit**, not a moving branch name.
Use an existing output directory outside this repository:

```sh
python3 scripts/prepare-release-review.py create --commit EXACT_COMMIT --output /review/popl-EXACT_COMMIT.zip
python3 scripts/prepare-release-review.py verify --bundle /review/popl-EXACT_COMMIT.zip --expected-sha256 TRUSTED_SHA256
```

The creator prints the archive hash and exact source commit/tree. Give the
auditor that hash through an independently authenticated channel. A hash detects
changes; it is not an identity signature or approval. Keep the original output
and hash immutable. An existing output is never replaced. Repeating an export of
the same commit with the same exporter produces identical ZIP bytes; the export
does not include timestamps, installed binaries or working-tree changes.

The verifier reads the archive without extracting or executing it. It requires
the expected SHA-256 and checks every file's SHA-256, Git blob identity, mode,
size and canonical path. It rejects extra/missing/duplicate members, case clashes,
symlinks, compression, unsafe portable paths, modified dependency records,
forged approval flags, appended data and oversized input. Maximums are 2,048
members, 8 MiB per member and 64 MiB expanded. The source tree ID records the
original Git tree; the archive deliberately excludes other tracked files and
is not a replacement for authenticating the commit against the trusted remote.

## Contents and limitations

`source/` contains allowlisted committed contract, test, backend, keeper,
indexer, tooling and workflow files, operator Markdown, the central Todo and
dependency/compiler inputs. `manifest.json` binds each file. `HANDOFF.md` gives
the exact existing verification/rehearsal entry points and external release gaps.
The original Todo is a frozen task snapshot; this creates no second task ledger.
The manifest separately inventories each excluded committed path and its reason;
it includes no excluded file contents. Untracked paths are not inventoried.
The exact artwork catalogue/generator inputs, static analyzer configuration and
fixed Keccak test vectors are included. The fixed vector JSON under `reports/`
is a required test fixture, not a copied historical qualification report.
Use the root [Todo](../TODO.md) for the current review and decisions.
Schema4 still admits the historical `reports/CURRENT_REVIEW.md` where it
exists. The historical JSON ledger name remains allowed for earlier bundles.
Never add either file to a new release to recreate an old manifest. Keep
the original schema1–3 admission and archive semantics.

The two exact callable-reference JSON inputs and generated Markdown are also
included. If their generator is present, omitting any of those frozen inputs
blocks export; unrelated/private documentation JSON remains outside the allowlist.
Fresh schema4 also includes `docs/operator-call-examples.json`. An operator
generator, implementation or test consumer requires that file, both callable
reference JSON files, `CONTRACT_FUNCTIONS.md` and `OPERATOR_MANUAL.md`. A missing
input blocks export and verification; arbitrary documentation JSON is excluded.

Schema4 additionally admits exactly
`frontend_api/read_batch/WalletReadBatch.sol` and
`frontend_api/read_batch/WalletReadBatch.json`. If `frontend_api/read_batch.py`
is included, both helper inputs are mandatory; their omission blocks creation
and verification. This does not admit arbitrary frontend JSON/Solidity files.
Preserve their byte-exact contents: the loader binds raw source/artifact and
creation-bytecode hashes, and earnings checkpoints bind their semantic sources.
The helper is a read-tool constructor used only by zero-value `eth_call` and
fixed STATICCALL getters. It is outside the normal F6 contract graph, changes no
production constructor/binding/authority and requires no persistent deployment.
Archive verification does not execute or qualify it or enable wallet profile2.
Schemas1–3 retain their original admission rules; schema4 is an archive format,
separate from wallet_read_batch1, wallet_view_profile2 and checkpoint2/3.

Local/untracked drafts, historical reports, `.git`, environment files, memories,
private/live configuration, runtime state and dependency directories are excluded.
Test fixtures may contain **public disposable test identities**. A filename
allowlist and private-key-marker check cannot prove all committed prose is free
of accidentally embedded secrets: review the proposed contents before sharing.
The tool never scans or exports untracked files to find additional inputs.

Dependencies are **not bundled**. The manifest includes the exact Foundry
profile, npm direct versions and integrity pins, forge-std commit and any Git
submodule commit records. Follow the committed `scripts/install-deps.sh`, whose
`npm ci --ignore-scripts` and exact forge-std checks remain mandatory. Independently
qualify tool binaries and fetched transitive packages. This is not an offline
self-contained build or supply-chain attestation. A future repository dependency
layout needs corresponding exporter review, not silent omission.

## Rehearsal and independent audit

On an isolated unprivileged Ubuntu host, inspect `HANDOFF.md` and the scripts
before running them. The extracted archive deliberately has no Git metadata;
`scripts/verify.sh` starts with an exact Git-blob publication check. Obtain an
independently authenticated Git checkout at the manifest's exact source commit,
verify its HEAD identity, and byte-compare every included source file against the
verified archive. Stop on any mismatch. Run Git-dependent checks from that matching
checkout, rather than the extracted archive alone. Do not use `git init` to invent
history, claim a different source commit, or weaken the publication check. Excluded
files and downloaded dependencies still require independent trusted inputs.
Failures and obsolete fixtures remain findings, never automatic passes.
`scripts/rehearse-keeper.py` uses its own disposable loopback Anvil and encrypted
signer. That test-only venue exercises recovery mechanics; it does not qualify
the current native production deployment or real markets and services.

For real operating evidence use the [native inventory procedure](PRODUCTION_PREFLIGHT.md)
and [staging/service scenarios](KEEPER_REHEARSALS.md). Record exact tools, source,
network, configuration, dependency pins, original logs, failures, substitutes,
single-signer fencing, alert delivery and off-host restore. A blocked example
inventory is an expected result; do not fill unknown addresses or mark a service
qualified to force a passing gate.

New exports use **review-bundle schema4** for complete operator-reference inputs
and explicit Git-checkout instructions. Schema1, schema2 and schema3 retain their
original admission, dependency, exclusion and handoff/archive meaning and remain
verifiable with their historical advice. The archive version is separate from the contract,
inventory, backend and journal profiles; exporting an old commit never upgrades it.

For a frozen commit using current schema17/accounting7/mint2/helper1/canonicalV10,
use its `config/production.example.json` and explicit `mint_integration_version: 2`.
Current validators deliberately keep `production_qualification_supported` and
`deployment_authorized` false; do not forge a qualification pass. Source supports
fixed SeaDrop primary minting, but actual OpenSea onboarding, fee/payer terms,
funded VRF, feeds/routes, wallets and operations remain unqualified. The unbound
`vault_direct_v1` mint is a historical/local fixture, not the fresh launch path.

Schema4 reference instructions describe the selected600/300-second confirmation
window/gap,240-second service checks and3% total contribution default (97%
marginal LP), with conversion1%/maintenance3% and stronger guards unchanged.
These are reference settings, not observed deployed values. The exact frozen
source and reviewed configuration take precedence. No stored cap, client ceiling,
saved transaction, service or historical evidence is relabeled by this export.

The independent reviewer receives this package, the exact deployment/configuration
inventory when available, original source-scoped evidence and the [audit workstreams](SECURITY_AUDIT_PLAN.md).
Record findings and remediation against the frozen commit. Changed source needs
affected review and a new export; historical tests retain their real scope.
Approval still requires a named independent reviewer and the separate
[release record](RELEASE_CHECKLIST.md). The export cannot appoint authorities,
qualify feeds/routes/VRF/OpenSea, authorize public signing or replace an external audit.
