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


## Verify the integrated reset guard on Ubuntu

First [verify the complete candidate](OPERATOR_MANUAL.md#verify-the-integrated-keeper-candidate).
Use Python 3.12 and an unmodified AAA checkout at
`8df90375f0e494550dc2783ab384d3c590815655` as `FIXTURES`. This supplies
14 pinned input files for synthetic fixtures only. Set `NEW_PACK` to a
fresh directory name outside both inputs, under a private existing parent.

~~~sh
python -I -S -B rehearsal/popl-offline/rc_keeper_guard_pack.py --candidate "$GUARDED_RC1" --fixture-root "$FIXTURES" --output "$NEW_PACK"
~~~

Verify `result.json` locally against the [reviewed source and tool hashes](../evidence/popl-offline-20261231/VAULT_RC_GUARDED_KEEPER_UBUNTU.json).
Compare the tool names to `records.repack.pins`. The original Ubuntu
sender used a different local probe name. The rebuilt bundle matched every
byte except its fresh nonce, including the worker and probe.
The packer rechecks the full tree. It only includes the 38 keeper sources,
reduced fixtures, probes and worker. Each pack gets a new run nonce, so
the input digest changes. Use the freshly verified `source_sha256` for
`REVIEWED_INPUT_SHA256` and the independently reviewed
`pins.rc_keeper_guard_ubuntu.py` value for `REVIEWED_WORKER_SHA256`.
Replace both placeholders in the command before use. Never derive trusted
hashes from the incoming stream.

Only on a separately authorized Ubuntu lab host, stream the exact
`source.json` bytes to the following transient command on standard input.
Use Python 3.12 with assertions enabled. Keep the systemd restrictions.
If unavailable, stop. Do not copy operating configuration, journals,
credentials or installed units into the lab.

~~~sh
systemd-run --quiet --collect --wait --pipe \
  --property=DynamicUser=yes \
  --property=PrivateTmp=yes \
  --property=PrivateNetwork=yes \
  --property=ProtectSystem=strict \
  --property=ProtectHome=yes \
  --property=PrivateDevices=yes \
  --property=NoNewPrivileges=yes \
  --property=RuntimeMaxSec=180 \
  --property=MemoryMax=256M \
  --property=TasksMax=8 \
  --property=UMask=0077 \
  --property=LimitCORE=0 \
  --property=WorkingDirectory=/tmp \
  /usr/bin/python3 -I -S -B -c 'import base64,hashlib,json,sys;raw=sys.stdin.buffer.read(2097153);assert len(raw)<=2097152;raw=raw.rstrip(b"\r\n");assert hashlib.sha256(raw).hexdigest()=="REVIEWED_INPUT_SHA256";bundle=json.loads(raw);worker=base64.b64decode(bundle["worker"],validate=True);assert hashlib.sha256(worker).hexdigest()=="REVIEWED_WORKER_SHA256";exec(compile(worker,"rc_keeper_guard_ubuntu.py","exec"))'
~~~

Require exit zero, one JSON result, the fresh `run_nonce`, the same
`tree` and keeper `source_sha256` (compare to `release.keeper_sha256`),
matching fixture, probe and worker hashes, private networking, temporary
cleanup, no signing and zero submissions. Inspect all 12 cases. Three
healthy reviews proceed, nine conflicting reads hold the affected action
and each rejected branch reopens its scratch journal. Only the two
verified intervening observations require another reset review.

The separate interruption exercise expects child exits 73 after saving
pending work and 74 after settlement. Check lock continuity, unchanged
pending bytes at depth 11, settlement at 12, refusal at block 112,
acknowledgment at 131, final nonce 2 and 1,120,000 simulated wei charged
once across two receipts. No additional reset is paid. Any mismatch stops
acceptance. Retain the sanitized failure and use a new pack after correction.
The first worker setup failure remains recorded. This run measures no
live provider, signer, installed scheduler or off-host recovery.

## Unsigned V12 recovery rehearsal

Use [the current 38-file release](../evidence/v12-keeper-wakeup-20261231/INDEX.json)
and the [operator steps](OPERATOR_MANUAL.md#run-the-unsigned-v12-keeper).
From a trusted checkout obtain the reviewed digest independently of the
candidate being inspected. Set `inactive` to the clean release root.
Use `56a71ced9f97ad821db0c7d67f72ccc42aeb05ee8950c0c141d964fd0eaefc71`
for the deadline-aware scheduler. The preceding gas guard used
`5214f1719e1cb9a5a566f8d1ecdc2de3cb4401ac3a0adb32ce5834f4fad3fc08`.
The earlier known-hash recovery check used
`e56d75b5fe036492986aaf85025b90c5828d2f454ea04bf08590b7ba8eebe437`.
For the previous cadence and its Ubuntu capture use
`5ba6e332f54d8b8a6abb2f4e730a81e67fbd4f3955cacd9151d036c7b2fc929c`.
The [13 December recovery rehearsal](../evidence/v12-keeper-20261213/INDEX.json)
used the [earlier source](https://github.com/ABEF/AAA/tree/69634911016fe2b786276bdb35a6b30cb6dbe8c6) with digest
`268eb761bc9e924a57fe1250b9709118b32aa4d84db3cccf07ef40e816f155f7`.

~~~sh
python3 -I -S -B rehearsal/v12-keeper/verify.py --root "$inactive" --source-set-sha256 "$reviewed_digest"
~~~

The verifier imports no candidate modules. It checks the named files against
the pinned map. It cannot certify extra files, the interpreter, runtime
configuration or the host. Refuse mismatches and preserve the original.
Keep the lab captures, backups, logs, synthetic responses and all private
configuration outside Git.

### Check a deadline during other keeper work

The [eight focused checks](../tests_python/test_keeper_deadline_recovery.py)
use temporary state, simulated canonical headers, a controlled monotonic
clock and the real unsigned V12 cycle. From the current checkout run
`python -B -m unittest -v tests_python.test_keeper_deadline_recovery`
when changing the scheduler or heartbeat. No RPC, wallet or host is required.

Compare the [timing control](../evidence/v12-keeper-wakeup-20261231/RESULT.json).
With a sample expiring at second 610, a harvest review spanning 599–601
must leave a one-second wait and a new review at 602. A frozen head
must not repeatedly request the short retry. Also check a crossed jitter
deadline, restart with an untrusted sample, pending receipt priority and
a stale or unavailable quote followed by a successful harvest. A dry run
never records the simulated harvest as paid. Measure real latency separately.

### Check an observation at confirmation maturity

Use a fresh private directory and the original source-pinned, synthetic Q03
and guarded population fixtures. The cohort checkpoint is the original
two-position day-ten cut. The [receipt](../evidence/v12-keeper-maturity-20261231/RESULT.json)
records input digests, affected methods and the exact source identity.
This is a Windows loopback rehearsal using the PID-checked Anvil binary.

~~~powershell
python -I -B rehearsal/popl-integrity/maturity.py --cache $q03 --population $guarded --checkpoint $dayTen --anvil $anvil --output $newLab
~~~

Require 1,000 active NFTs, no estimate at +599, one fresh pinned estimate at
+600, full 25% padding within 24M, then a successful isolated receipt and
`lastSeen` at +601 with the same first sample and identity. The unsigned
keeper only reviews. The local fixture drives inclusion. No nonce import,
signer, service adoption or existing chain is required. On failure retain
the private output and use a new directory. Do not copy fixture credentials
or journals into an operating environment.

### Verify receipt recovery after an outage

Run the [offline exercise](../rehearsal/v12-keeper-faults/outages.py)
in a clean tree with the matching 38-file digest, its test fixture and a
private temporary directory. It uses synthetic responses and disposable
journals. No node, real intent, signing secret or service is required.

~~~sh
python3 -I -S -B rehearsal/v12-keeper-faults/outages.py
~~~

For the earlier source compare the [recorded result](../evidence/v12-keeper-faults-20261214/INDEX.json).
The 9,120 seconds are simulated. Six provider failures retain backoff, then
two healthy pending checks use 240 seconds each. Confirm three receipts,
one paid revert, cold reload, a rejected conflicting block and no repeated
charges. At the synthetic price of 30 wei per gas, the three receipts use
28 million gas **in aggregate**. The unchanged maintenance cap applies per
transaction with 25% padding. The synthetic daily limit is a fixture input.

The [Ubuntu 24.04 repeat](../evidence/v12-keeper-faults-20261214/UBUNTU.json) matched
the entire Windows result with Python 3.12.3, including the 38-file identity,
interrupted writes, unknown-hash refusal and daily spending boundaries.
The injected failures do not measure real inclusion times or crash durability.

For another authorized run, use the reviewed PoPL operations SSH identity
explicitly (`-i "$approved_identity"`) with `IdentitiesOnly=yes`, public-key
authentication, batch mode and strict host-key verification. Keep the key
location in the private operations inventory. If the default identity fails,
check the approved key selection before considering any credential change.
Never send the SSH identity or a wallet signer to the worker.

1. Match the exact 38 sources and the two additional files
   `rehearsal/v12-keeper-faults/outages.py` and
   `tests_python/test_keeper_v12_writer.py` against the Windows index.
   Use base64 file contents in compact sorted path-keyed JSON compressed
   with zlib level 9. Verify the independent transfer and loader hashes.
2. Run the [isolated loader](../rehearsal/v12-keeper-faults/isolated.py)
   as the separate entrypoint. Pass the transfer SHA-256 as its argument
   and the compressed bytes on stdin. Require all recorded transient-unit
   restrictions including a dynamic unprivileged user, private network,
   private temporary files, read-only system, 384 MiB and 160 seconds.
3. Require exit zero and compare the complete result with `local.result`
   in the original index. Preserve both records on any mismatch. Leave live
   services, signer, journals and heartbeat unchanged.

### Repeat adjustments and staggered activations

For the previous cadence source, compare dry-run decisions against the
[original capture](../evidence/v12-continuity-20261214/CAPTURE.json). Verify its source digest,
fixture digest, simulated actions and zero submissions separately. Keep the
two original recovery results below scoped to their earlier writer.

Use a separate fresh output directory for each of `journey.py`,
`interruptions.py`, `outside.py` and `staggered.py`. Run from the repository
root with the reviewed graph cache, original population, pinned local Anvil
and private reconstruction plan. The first three also require the original
verified merged overlay. The fourth can start from the original genesis.
A missing input blocks replay. Never reconstruct from a service journal.

~~~powershell
python -I -B rehearsal/v12-continuity/journey.py --population $population --cache $graphCache --anvil $anvil --output $fresh
~~~

Compare the [individual results](../evidence/v12-continuity-20261214/INDEX.json) by scenario.
Check all holder totals, fee allocations, IDs, prior position retirement and
padded gas. Retain refusals. The original sparse receipt used the reviewed
genesis and day-eight prefix despite an incorrect inherited `initial_merged`
field. Its four external trades remain a separate historical result.

**Reproduce only the [day-ten recovery](../evidence/v12-market-move-20261214/INDEX.json).**
Use the pinned private day-eight file as `$day8` and two new private output
directories. The pinned Q03 cache must also contain the reviewed test trader
source and compiled artifact. No service endpoint or signing material is used.

~~~powershell
python -I -B rehearsal/v12-continuity/staggered.py --cache $graphCache --population $population --anvil $anvil --day8 $day8 --recovery-only --output $fresh
python -I -B rehearsal/v12-continuity/market_comparison.py --cache $graphCache --population $population --anvil $anvil --day8 $day8 --output $comparison
~~~

Compare the new result to the [recovery receipt](../evidence/v12-market-move-20261214/RECOVERY.json).
The second command independently reconciles the two published paths using
the saved opening book. It does not accept an arbitrary new result as trusted.
The 45 inherited cost rows belong to the prefix. Request counts cover only
the resumed instance.

Require the exact trader runtime, a single price step with no intervening
initialized tick, the pinned fee and the same liquidity. A missing proof
stops the check. The first refusal must show successful pool settlement,
then the trader rejecting the final price. Only the sender nonce may appear
in the projected post-state. The test reuses the surviving approval for
the reachable target and separately approves only the measured remainder.
Check both final IDs, shares, harvested fees and the next activation. The
mode change was already pending. This branch cannot certify the ordinary
ten-minute sampling rule.

For the independent 28-day timing model run the following in a fresh lab.

~~~sh
python3 -I -S -B rehearsal/v12-continuity/cadence.py --restart
~~~

Compare the projection with the [Ubuntu receipt](../evidence/v12-continuity-20261214/UBUNTU.json).
The isolated worker accepts only the 38 sources, the cadence script and
`tests_python/test_keeper_v12_writer.py`. Encode each file as base64 in a
compact, key-sorted JSON object by repository path, then zlib-compress once.
Verify both compressed and [entry point](../rehearsal/v12-continuity/isolated.py)
digests independently. Pass the approved compressed digest as the sole
argument and the bundle on stdin under the private worker limits below.
Keep network and signing disabled. A fresh pending reload is a simulated
interruption. It cannot certify process termination or real inclusion times.

### Reproduce the two stages separately

1. **Guarded graph.** Use fresh private outputs and the authenticated
   [prior graph inputs](../evidence/v12-guard-graph-20261213/INDEX.json).
   In the controlled Windows lab run the command below with the original
   population, graph cache, measured capture and matching Anvil executable.
   The script owns a disposable loopback process. Never point it at an
   operating service. Compare the resulting `capture.json` with
   [the original capture](../evidence/v12-keeper-20261213/CAPTURE.json) for the earlier writer before
   approving any transfer. The prior fixture uses real guarded bytecode with
   simulated market, sender, depth and clock. It does not qualify production roles.

~~~powershell
python -I -B rehearsal/v12-keeper/capture.py --population $population --cache $graphCache --capture $measured --anvil $anvil --output $fresh
python -I -B rehearsal/v12-keeper/bundle.py $fresh $reviewedFixtureDigest $reviewedSourceDigest
~~~

2. **Ubuntu recovery.** The second command prints only the compressed digest.
   For a separately authorized private run, use the reviewed
   [bundle builder](../rehearsal/v12-keeper/bundle.py) to stream the exact
   `build(Path(fresh), fixture_digest, source_digest)` bytes to an isolated
   transient worker. Inspect the 38 sources, two lab scripts and one synthetic
   response fixture before transmission. Approve both the payload digest
   and [entry point](../rehearsal/v12-keeper/unpack.py) independently.
   No keys, service files, private runtime inventory, real journal or host
   backups travel with the fixture. The worker runs Python 3.12 with
   `-I -S -B` and the entry point followed by the expected payload SHA-256.
   Use `--recovery-only` for the separate unknown-hash branch.
   Require a dynamic non-root user, private network with only loopback,
   private temporary storage and devices, strict system protection, home
   isolation, no new privileges or core dumps, 384 MiB memory, 24 tasks,
   one CPU and 160 seconds. Dispose of the entire private unit after exit.

### What to check

- A real keeper process starts on fresh state, simulates compound and harvest
  and passes only explicit dry-run health. Ubuntu uses controlled getter
  replies and substitute code bytes. It does not rerun Anvil or access a real RPC.
- Interrupt **only the disposable process** during lookup. Require unchanged
  pending, journal and alert state through restore, fresh locks and the same
  outstanding incident ID. Fail wrong pins, stale nonce floors and collisions.
- With a missing hash, require exact discovery and reject altered calldata.
  For both paths retain the original on an orphan, account once at confirmation
  and stop that cycle. Check the subsequent healthy read, harvest timestamp,
  cost delta, nonce and alert acknowledgement. A later nonce mismatch must
  refuse new work and invalidate stale timing without rewriting accounting.
- The [full restart](../evidence/v12-keeper-20261213/RESTART.json) used a fresh
  copy of the release and retained both backup generations. The
  [discovery branch](../evidence/v12-keeper-20261213/DISCOVERY.json) used an
  earlier harness with the same release and fixture. The two earlier failed
  checks are retained. The observer correctly alarmed on unknown canonical
  health and the writer correctly reset timing after nonce disagreement.
  Same-host restart leaves independent fencing, physical loss, external
  delivery, live provider, signer and sustained operation open.

## V12 offline keeper checks

The commands in this section describe the earlier [37-file checkout](https://github.com/ABEF/AAA/tree/37465f336dfa137c1dbb99b2ad3cb4263fc54037).
Use that exact revision for the historical inventory. Its digest does not pin the unsigned 38-file release.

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
