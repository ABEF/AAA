# Keeper rehearsal procedure

See the [V12 keeper package](../TODO.md#p20) and [host recovery package](../TODO.md#p21)
for progress. Only run checks with the matching reviewed keeper, writer,
policy and journal release. The diagnostic V12 reader cannot activate a
writer or approve a host. Keep signing keys separate. Do not start a
second signer or resume the desktop monitor.

The [earlier Ubuntu setup and receipts](https://github.com/ABEF/AAA/blob/ed636580b72875d9f69d8d3cf1ec5d71b553fc2e/docs/KEEPER_REHEARSALS.md)
describe specific older releases. Use their original code to reproduce
them. For a fresh rehearsal follow [operations](OPERATIONS.md) and
[the recovery runbook](KEEPER_RECOVERY.md).


## V12 offline keeper checks

Verify a fresh, **inactive** candidate checkout using a SHA-256 pin obtained
from the reviewed release on an independent channel. The [example inventory](../evidence/v12-ops-review-20261213/INDEX.json)
uses the 13 December guarded test graph. For that exact checkout use

~~~sh
python3 -I -B rehearsal/v12-ops-review/inventory.py --check 31968f3a8268a75854af273dfbd752bb6490f076a638d37f152709eb15ff945f
~~~

Compare the candidate using a trusted verifier. A digest reported by an
untrusted host cannot attest its own software. The comparison reads project
sources without importing the candidate, including conditional imports, the
five service/timer templates and private-rehearsal evidence hashes. The 37
Python sources cover 18 files outside the existing 19-file scheduler list,
including receipt fee derivation, watchdog, physical portfolio validation and
sidecar restore. Keep the 13-file heartbeat and 19-file scheduler policies
unchanged. This inventory is **never** a scheduler policy, writer admission,
journal migration or backup manifest.

On refusal retain the old authenticated release with its journals. Compare
the exact changed files, including byte and line-ending changes. Never repin
a failed comparison in place. To prepare a new candidate inventory for
independent review, use `--output /private/new-inventory.json` instead of
`--check`, with a new filename and the matching graph inputs. Do not copy
credentials or running state. A passing inventory does not verify operating
system packages, paths, binaries, actual loaded code, running units or
independent signer fencing.

### Rehearse guarded keeper decisions and receipt recovery

Use only the private [populated graph](ROBINHOOD_GAS.md#reproduce-the-populated-graph)
inputs. On the isolated Windows review host supply the existing private Q03
fixture directory, its matching new V12 population, the authenticated original
compound capture directory, the pinned Anvil binary and a fresh scratch
directory. No RPC endpoint, journal, signer, service or test receiver is an
input. These are separate checks. Skip whichever proof is unchanged.

~~~powershell
$review = "rehearsal/v12-ops-review"
python -I -B "$review/graph.py" --cache $q03 --anvil $anvil --population $pop --output "$scratch/decision"
if ($LASTEXITCODE -ne 0) { throw "V12 decision review refused" }
python -I -B "$review/receipts.py" --cache $q03 --capture $cap --output "$scratch/receipt"
if ($LASTEXITCODE -ne 0) { throw "V12 receipt review refused" }
~~~

Compare the new summaries against [decision.json](../evidence/v12-ops-review-20261213/decision.json)
and [recovery.json](../evidence/v12-ops-review-20261213/recovery.json). Retain
any failure in its original private directory. The decision check reloads
the synthetic account trie and advances one empty block in an owned process.
At the fixture clock the main is below threshold, the operator has no pending
geometry change and both legs belong to the Vault. The on-chain compound
gates pass. The missing journal still makes compound and harvest timing
unavailable. The fixture sender holds both roles. Production keeps the limited
keeper separate. Never substitute fixture time, authority or custody for
live evidence.

The receipt check uses real simulated compound calldata and both Vault fee
logs from the guarded capture. Hash, headers, inclusion, gas pricing, nonce
and interruption are synthetic. It checks pending bytes and spend in memory.
A missing hash, shallow receipt, changed header, invalid fee or interrupted
save must leave the previous checkpoint intact. A paid revert books cost and
sets retry cooldown. Unverified fee logs cannot advance the harvest clock.
Discovery of the original transaction hash must preserve observed alert age.
The legacy writer and health tools still refuse V12. No writer, live journal,
actual disk failure, second host, external alert delivery or service restart
is covered here. The following legacy procedures require their own matching
approved profiles.

## Read-only checks and snapshots

Run these from the repository with the reviewed deployment configuration:

```sh
python3 -m keeper.ops --config /etc/zzz/keeper.json preflight
python3 -m keeper.ops --config /etc/zzz/keeper.json health --max-age 1800
python3 -m keeper.ops --config /etc/zzz/keeper.json snapshot --output /backup/keeper-UNIQUE-TIMESTAMP.json
python3 -m keeper.ops --config /etc/zzz/keeper.json verify-snapshot --input /backup/keeper-UNIQUE-TIMESTAMP.json --max-age 3600
```

All commands emit a sanitized JSON result and return nonzero on failure. They
never sign or modify recovery state. `preflight` checks runtime pins, the explicit Vault accounting version, seal, role,
pause, head/receipt checkpoint, both nonces, pending intent, reviewed fee policy
and funding. A pass is a point-in-time observation, **not permission to start a
second host or proof of production qualification**. Existing ambiguous intent
must be reconciled through the keeper's exact-transaction recovery path.

`health` requires a fresh successful live cycle with no pending intent, paused
strategy, blocked action or skipped bucket. Use `--allow-dry-run` explicitly for
staging. A missing/corrupt/stale heartbeat fails. Run from an independent monitor
using an authenticated read-only transport; do not publish recovery files over HTTP.
Configure and test real alert delivery, including missing-host and stale-backup alerts.

Snapshots contain the recovery state, creation time, config hash and integrity
hash; they exclude config contents and signer material. Publication is atomic
and exclusive: existing snapshots/state files are never overwritten. It is safe
to capture one atomic state version while the keeper is running, but that version
can immediately become stale. A hash detects corruption, **not forged backups**.
Use a trusted, access-controlled off-host destination with retention and separate
encrypted key custody. A changed config (including host paths) requires review.
Verification checks integrity/age/identity, not on-chain freshness or authentication.

Stop/fence the old signer before restoration. Restore the state only after review,
then run `preflight` on the new host and reconcile every transaction after the
snapshot. Never clear a pending record or reset spend/nonce to make a check pass.
There is no automatic backup deletion, state restore, transaction replacement or
total-state-loss reconstruction tool.

<a id="gates-requiring-the-actual-staging-environment"></a>

## Staging qualification scenarios

Current progress belongs to [keeper recovery](../TODO.md#task-keeper-recovery), [operating guardrails](../TODO.md#task-keeper-guardrails) and [Robinhood Testnet](../TODO.md#task-testnet-rehearsal). The scenarios below describe required operating evidence; completed isolated Anvil checks do not qualify production dependencies.

- Record reviewed release/configuration/binary hashes and single-host fencing.
- Qualify at least two independent RPCs, head/receipt/archive behavior,
  confirmations and actual Robinhood fee accounting under real service limits.
- Run the selected service through systemd start/stop/restart and signer-child
  termination on the intended Ubuntu image with restrictive users/directories.
- Run a multi-day soak with current prices and strategy settings, then an outage
  and recovery. Record unavailable/mocked dependencies explicitly.
- Deliver off-host alarms for dead service/host, RPC outage, stale head,
  pending/ambiguous transactions, low funds, reverts, failed backups and stale backups.
- Restore a trusted off-host backup on another server, prove the previous signer
  is fenced, reconcile nonces/costs and test governance key revocation/replacement.
- Exercise disk exhaustion, full host loss and an undiscoverable transaction
  hash. Demonstrate the stop/escalation path; no blind resubmission is permitted.
- Complete Robinhood Testnet wallet/API/keeper/deployment rehearsal and an
  independent review of contracts, operations and configuration before real funds.

The [recovery runbook](KEEPER_RECOVERY.md) supplies recovery procedures. The [release approval record](RELEASE_CHECKLIST.md) records the final decision after the applicable central tasks are qualified.

For exact backup, scheduling and restart steps see [backup](KEEPER_BACKUP.md),
[sidecar recovery](KEEPER_SIDECAR_RECOVERY.md) and [alerts](KEEPER_ALERTS.md).


## Repeating the read-only RPC probe

```sh
python3 -m keeper.probe --config PRIVATE_RPC_CONFIG.json --address REVIEWED_TOKEN_ADDRESS --calldata 0x18160ddd --output var/rpc-observation.json
```

The private config contains `chain_id` and `rpc_urls`. The example calldata reads
ERC20 total supply; select a reviewed contract that actually implements it. The
probe records fresh heads, common block hashes, canonical-hash call/code/storage
support, rejection of an unknown block hash, safe/finalized tags and a bounded
ordinary-receipt sample. It cannot broadcast and does not write RPC URLs or secrets
to its report. Each endpoint has a call/time budget. A failed required check leaves
the compatibility result false. Even a complete pass is not uptime, Byzantine
quorum, service-level, full fee-accounting or finality qualification.
