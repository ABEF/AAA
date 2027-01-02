# Keeper outage and server recovery

For the **unsigned V12 release** use [the dedicated recovery steps](OPERATOR_MANUAL.md#run-the-unsigned-v12-keeper)
and [Ubuntu evidence](KEEPER_REHEARSALS.md#unsigned-v12-recovery-rehearsal).
Earlier live and signing procedures do not apply to this release.

The [output and storage review](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/keeper-efficiency-20261127/REVIEW.md) adds bounded diagnostic previews and exact publication/archive bounds without changing original journals, accounting or recovery rules. Use the [output/adoption procedure](OPERATOR_MANUAL.md#keeper-output-storage-and-source-adoption); old packages require their matching original release and policy. The earlier [desktop-kit stock restart](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/keeper-clean-restart-20261127/REVIEW.md) keeps its once-only unsigned local-chain proof; host/signer recovery and live adoption remain open.

Use the [full-day audit](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/keeper-day-audit-20261126/REVIEW.md) and
[updated alert procedure](KEEPER_ALERTS.md) for pending-clock continuity, source
adoption and observer temporary-file/lost-state handling. Unknown input does not
clear an existing intent clock; an interrupt does not establish that no send
occurred. Exact journals, original fee reviews and current safeguards remain.
Later rollout must use matching writer/checker and separately reviewed backup
pins. The desktop monitor stays paused.

The separate [unsigned scheduling procedure](KEEPER_SCHEDULING.md) covers
backup/observer timers, their persistent shared lock and explicit selected
backup. Stop/fence those reviewed scheduled units before manual scheduler
state repair; this does not authorize stopping or changing the keeper.
Preserve committed selection, generations, outbox, pending clock and any
temporary residue. Timers never run `init` or restore a keeper journal.

Missing observer state blocks scheduled observation rather than silently
starting a new history; independent backup capture can continue. A full
capture directory refuses new generations without blocking observation of
the selected backup. Review partial attempts and archive approved copies
outside the capture directory; never delete/reset state to make a job pass.
A post-rename synchronization error leaves selection publication uncertain,
requiring inspection rather than rollback or another `init`.

Use [exact sidecar recovery](KEEPER_SIDECAR_RECOVERY.md) for a separately pinned
package of committed selection, observer outbox/pending history and the selected
generation. It prepares only fresh private output and a false-readiness mapping
plan, with new empty coordination locks; it cannot restore old lock ownership.
Verification/restoration still requires the protected original policy, referenced
configuration, release and reviewed original working/parent layout, rather than
live source selection or alert records. New-host mapping/fencing and actual
adoption remain explicit operator reviews, not automatic path rewriting.

Operational policy changes use explicit old/new-policy `rebind` with the
same source, original configuration and paths, preserving every observer
state byte and selected backup identity. Source/configuration migration,
canonical reconciliation, signer fencing and live adoption remain separate.
Local scheduling and manifest handoff do not establish off-host possession,
host-down notification or sustained production operation.

The [one-shot alert observer](KEEPER_ALERTS.md) checks fresh health and a
selected verified backup, retaining incident/recovery events outside the keeper
journal. Its [21-method Ubuntu proof](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/keeper-alerts-20261126/REVIEW.md)
does not qualify a real notification channel, off-host recovery or scheduling.
`keeper/ops.py` changes one health-source identity; adopt matching writer/checker
and newly reviewed backup pins separately. The desktop monitor remains paused.

The [26 November keeper audit](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/keeper-full-audit-20261126/REVIEW.md) records current late cost-anchor checks,
bounded utility capture and isolated operating verification. Historical failures,
new source checks, reused runtime proofs and existing-server observations retain
separate scopes. Production/adoption remains unapproved; journals and limits stay.


The [bounded capture procedure](OPERATOR_MANUAL.md#bounded-cast-output-and-uncertain-transactions)
retains uncertain sends exactly.64KiB combined output or30/90work-time failure
never authorizes a resend, journal reset or discarded intent. Active Cast is
in its own session; stop/fence the complete reviewed service group and reconcile
any saved nonce/hash. Matching helper-aware keeper/checker source is required.
No health/journal/checkpoint schema or existing operating state changes.

[Focused recovery/lock correction](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/ubuntu-keeper-20261121/REVIEW.md):
invalid/zero signer output preserves reloadable hashless intent; it is not proof
that no transaction was sent. Follow exact-chain/nonce/hash reconciliation and
never resend/delete the intent. Keeper/indexer locks now reject unsafe paths,
symlinks and nonregular files while preserving safe legacy0644 inodes. See the
[adoption procedure](OPERATOR_MANUAL.md#keeper-lock-and-recovery-source-adoption).
No journal schema or existing operating service is changed. That 21 November
normal-daemon attempt did not complete. The later
[24 November follow-through](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/ubuntu-complete-20261124/REVIEW.md)
records finite stock Ubuntu daemon/Cast harvesting and same-journal recovery;
full-feature operation, actual providers, off-host recovery and sustained
operation remain unqualified. The historical failed attempt stays distinct.

Durable/config JSON now rejects duplicate keys and nonfinite/overflowing numbers.
On rejection preserve the original file and inspect its retained evidence/backups;
do not delete pending work, edit spending truth or weaken the parser. Review
schema2 bundles contain current holder-return instructions; original schema1
archives remain historical and verifiable. This source change is not a service
rollout or permission to modify existing journals.

Operating runbook for an **undeployed candidate; production NOT APPROVED**.

The [current consolidation](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/consolidation-20261103/REVIEW.md) makes
maintenance validation always strict, keeping constructor-only pending-intent
deferral explicit. Oversized override IDs fail before work. RPC clients preserve
their reviewed endpoint snapshot; changing providers needs controlled restart
and the same receipt/nonce journal, not deletion or guessed adoption.

Unknown maintenance names now fail before new work, including defaults and
per-bucket overrides. A valid saved pending intent still recovers first despite
invalid new maintenance values; strict validation then halts before another job.
Preserve that confirmed receipt/nonce/spend trail, correct config and restart with
the same journal. No new signer/adoption or journal migration is implied.
[Exact accepted fields and recovery order](OPERATIONS.md#maintenance-configuration-errors-and-paid-recovery).
The shared RPC body progress guard closes reads that exceed attempt/request work
between fragments; DNS/headers/in-progress reads still need socket/process/host
containment. API isolated-worker termination is separate from keeper watchdog
qualification. [Scoped fault evidence](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/action-resilience-audit-20261102/VERIFICATION.md).
Use the [rehearsal guide](KEEPER_REHEARSALS.md) for commands and evidence, the
[keeper internal review](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/keeper-recovery/REVIEW.md) for its original
scope, and the [central Todo](../TODO.md#task-keeper-recovery) for remaining work.

Fresh confirmation3 requires explicit matching policy/helper/Strategy/Budget
capabilities and runtime pins; historical confirmation1/2 journals remain historical. An observed
physical/reference disagreement requires a confirmed clear before renewing an
existing window, even if price recovers before inclusion. Never relabel/reset a
journal to fit new code. [Manual paused-governance emergency](EMERGENCY_REBALANCE.md)
is separate from keeper recovery and has no automatic fallback or resend. Same-
key out-of-band manual transactions require nonce/receipt/spend reconciliation
before restart; a host restart alone cannot adopt them.

Fresh fee-quality source uses explicit `execution_quality_version:1` with actual
Strategy/Manager/helper capability/runtime/binding checks and observed policy
owner/revision at one canonical block. Historical absent/0 is not silently
upgraded. Quality RPC failure prevents a new guarded balance review; saved
receipt recovery and independent harvest retain their existing paths. An on-chain
cap setter needs no service restart, but a config/runtime/source rollout requires
the reviewed stop/reconcile/dry-run/restart procedure with journals preserved.
[Fee-adjusted scope and limits](EXECUTION_QUALITY.md).

## Deployment and journal identity

Current source selects `accounting_version:7`, `protocol_policy_version:1`,
`fee_intake_version:1`, `custody_version:5`, portfolio2, maintenance3,
confirmation3, compound4 and execution-quality1, with the exact reviewed
chain/deployment and runtime graph. Explicit `execution_price_version:1`
requires `lp_routing_version:3` and additional Oracle/Pricing pins; omitted/0
retains historical LP2. Check the actual accepted JSON names and configuration
requirements in [operations](OPERATIONS.md) and the [current profile](POSITION_V7.md).
Accounting7 also requires the actual Rewards address/runtime and authenticated
LP-allocation1 capability. Do not invent an `lp_allocation_version` configuration
key where a consumer verifies that getter directly.

Current mint2/read/inventory peers use reporting5/canonicalV10/schema17; those
inventory labels do not rewrite the keeper journal. Historical accounting6/V8,
source6, schema13/18-helper examples and older LP2 deployments keep their exact
original runtimes, source versions and pending records. The generic local example
is not an approved fresh7 configuration. Verify every required module/helper/
external runtime and reciprocal fixed parent/core/state binding before new work;
helper counts are not admission proof. The [optional execution capability](REFERENCE_SWAP_EXECUTION.md)
adds no new deployed helper.

Original-currency `royalty_settlement_version:4` disables royalty-conversion jobs;
LP earned conversion remains separate. Historical2/3 pending jobs recover only
under their original matching profile. A saved pending transaction is recovered
before new router work; failed metadata never permits another balance operation.
Independently due harvesting does not need swap routing. Never delete an intent,
edit its version/nonce/cost, or initialize a new journal to bypass an outage.

Current Positions have eight local words and terminal Exited5 in addition to
Dormant3/Parked4; only Active1 before collective exit runs ordinary LP upkeep.
Accounting1/2 retain their
original fifteen-word rows/status meanings (historical Remote3 is not Dormant3).
A missing version in an old journal means legacy1, not current support. A mismatch
stops without rewriting pending hashes, nonces, costs or receipts. Restore the
original matching release/profile; never upgrade a journal by editing its version.
Accounting3 retains its original local codec and journal, without terminal
holder-exit interpretation. The new blocked
[historical holder-exit example](../keeper/config.holder-exit.example.json) uses distinct
`keeper-holder-exit-v4-lp-only` paths. It requires `contracts.principal_exit` and
independently reviewed `code_hashes.access` / `code_hashes.principal_exit`, in
addition to Vault/Fees pins. No example upgrades an installed service.

For current accounting7, explicitly configure `custody_version:5` and verify
`CUSTODY_VERSION()==5`. Historical accounting6 may use its actual4 or5;
accounting5 uses4 and accounting4 uses3. Never select a permission profile from
a service-family label rather than the actual pinned runtime.
Missing custody_version retains the historical default and cannot adopt runtime5.
Check the fixed Migration/module/access
binding, and consistent `Access.lpExitStarted()` / `Migration.exitPhase()`.
Recovery of an already-saved transaction remains first. Once exit starts, the
keeper schedules no range change, rebalance, compound or standalone harvest,
even after ordinary unpause. It may still process earned LP conversion
and separately configured buyback reserves while ordinary controls permit.
Current royalties stay in each admitted original currency. No royalty swap
worker is required. Governance alone starts exit and closes every funded bucket. On historical custody4 or earlier only, the optional
`principal_distribution` worker allocates and directly delivers principal
in bounded batches, including while paused; it never initiates or closes LP.
It is disabled by default and is not enabled on any installed service here.
Never restart LP as a recovery shortcut: retirement is irreversible. Metadata
profiles4/5/6/7 accept terminal stage4; old metadata journals cannot be relabeled.

### Optional automatic principal delivery

**Historical custody4-or-earlier only.** Fresh custody5 requires governance for
`allocatePrincipal` and `distributePrincipal`; the keeper rejects enabling this job.
Use the [governance batching procedure](HOLDER_COLLECTIVE_EXIT.md#operator-procedure),
retain disabled configuration, and never place governance credentials on the keeper.
Holder LP/royalty reward claims remain current-owner actions. Recover any old
pending operation with its original profile before changing service configuration.

For a reviewed historical accounting4/5 or accounting6 with actual custody4
deployment only, replace the disabled object in the keeper
configuration with the following complete object, using the actual NFT runtime:

```json
{
  "principal_distribution": {
    "enabled": true,
    "batch_size": 32,
    "retry_interval_seconds": 3600,
    "nft": {"address": "0x<reviewed NFT address>", "code_hash": "0x<runtime keccak256>"}
  }
}
```

The worker checks NFT runtime, Access owner/module binding, frozen minted count
(at most 1000), allocation cursor and ordinal identity. Phase2 submits only
`allocatePrincipal(batch_size)`; Ready3 scans at most 32 ordinals and submits
`distributePrincipal(ids)` for unpaid nonzero allocations. Recipients and amounts
are fixed on-chain by current NFT ownership, not supplied by keeper configuration.
The ordinary signer, simulation, nonce/receipt journal and transaction/day/gas
budgets apply; no new key or signing path exists. Normal holders need no action
or payout gas. A rejecting receiver is retried on a later rotation and retains
exceptional owner fallback; payment cannot be forced into every contract.

Ready-phase batch retries use `retry_interval_seconds` (default 3600; allowed
60-86400). The clock is the existing confirmed canonical receipt timestamp for
`principal_distribute:<first ordinal>`; success can mean every receiver deferred,
so it never marks a holder paid. An absent receipt does not delay the first
attempt. Paid reverts retain their independent existing cooldown. Fresh
allocation batches remain prompt.

Durable `principal_distribution_first` alternates the worker before/after the
other jobs, preventing rejecting owners from monopolizing the serial nonce lane.
Missing optional state uses the safe initial default; malformed state fails closed
after pending recovery. Configuration changes require controlled restart with the
same journal, refreshed config-bound health and reviewed gas/backlog limits; do
not clear retry records to force payment. Other jobs still need their own healthy
dependencies and ordinary permissions.

The saved `principal_distribution_cursor` is scan progress, never a paid marker.
It is persisted before submission; every rotation rereads actual ledger paid
flags, including deferred recipients. Recovery of pending hashes precedes job
configuration/scheduling. A bad newly added job cannot bypass or erase an old
pending transaction. Do not delete a journal or reset its cursor to manufacture
completion. Actual source/unit rollout, gas economics, backlog/deferral alerts,
outage/restart and full1000-NFT delivery remain production qualification tasks.

The ordinary configured poll interval and confirmation depth apply: allocation
and payout use multiple transactions, with only one saved pending action at a
time. At32NFTs per batch,1000NFTs need many cycles; do not promise immediate or
same-block distribution. Review `interval_seconds`, confirmations and gas/tx/day
budgets for a deliberate service rollout/restart without silently changing an
existing schedule. Once the pinned module reports both `remainingETH()` and
`remainingZZZ()` zero, the worker stops rescanning the paid inventory. NFT pins,
a funded limited keeper wallet and actual service/operating qualification are
required before enabling this source-only job.

Native compound/buyback jobs use currency zero and zero user call value: Fees
funds its classified reserve. Native venue fees need no conversion; a separate
explicit non-native conversion worker retains its own binding/routes/cap.

The desktop chat monitor is **paused by the user's 2026-10-17 instruction**.
Historical observations provide no coverage after that pause and no proof of
continuous server uptime. Pausing it did not itself stop the staging services.
Do not resume monitoring or administer those services without authorization.

Future use of the fixed read-only SSH monitor bounds stdout and stderr together
to 1 MiB while reading, with the existing 30-second work deadline and at most
2 seconds of failure cleanup. Overflow returns no partial export or backup;
strict host-key checking, forced account/command and backup validation remain.
Windows cleanup reaps the direct SSH process; descendant containment, process
creation and kernel stalls still require host supervision. This single-threaded
utility change neither enables monitoring nor changes a keeper signer/journal.

For the [RC1 identity check](OPERATOR_MANUAL.md#check-the-rc1-keeper-before-recovery),
verify the Vault runtime even when every keeper source and contract address
matches. Keep old packages with their own release. The offline reorg
exercise used synthetic local state and cannot certify a second host.

[Windows and isolated Ubuntu reconstruction](OPERATOR_MANUAL.md#reconstruct-an-unsigned-keeper-on-a-separate-host)
covers a synthetic unsigned transfer and interrupted settlement. Its stop
witness is a test input. Require independent proof that the old signer
cannot act before any real takeover.

## Restart and custody

LP stays on chain. The keeper discovers the Vault's shared buckets and reads current state. A restart reconciles a pending transaction before evaluating current maintenance with fresh prices, deadlines, simulations and budgets. It does not replay missed rebalances or restore missed earnings; LP may remain out of range while offline.

The state file preserves deployment identity, next nonce, pending intent/hash, daily costs, maintenance times, discovery cursor and metadata checkpoints. Live startup refuses missing/corrupt state, an absent nonce checkpoint or an unqualified network fee policy. Used signers require a canonical confirmed receipt anchor; a later deep reorganization blocks further signing until reviewed reconciliation. Submission refuses nonce drift, unknown pending transactions and insufficient native balance. Ambiguous broadcasts never trigger blind resubmission.

The previously booked receipt anchor is rechecked after potentially slow review
or receipt/metadata reads, before a new intent or replacement checkpoint. A
`Confirmed receipt checkpoint changed` refusal preserves the original journal
and sends no new transaction. Stop/fence the writer, retain original receipt,
spending, configuration and provider evidence, and compare the exact block with
a reviewed independent provider. Resolve a genuine reorganization through manual
accounting review; do not reset the nonce/spending, replace the anchor with the
latest head or delete pending work to make startup pass. A provider outage or
contradiction is not permission to forget an already booked cost.

## Journal storage failures: preserve, repair and reconcile

A journal write failure stops stock live execution. Stop the actual service as a
whole group and preserve its exact configuration, state, logs and lock path.
Do not delete a pending record, reset its nonce/spending, recreate a used sender
with --initialize-state, or resend because the last command failed.

| Evidence | Meaning and action |
| --- | --- |
| os_errno ENOSPC or EDQUOT | Storage or quota exhausted. Restore capacity only on the actual affected filesystem after preserving evidence. |
| os_errno EACCES, EPERM or EROFS | Review the service identity, directory permissions and mount policy. Atomic replacement needs directory write permission; changing only the state file mode does not prove recovery. |
| os_errno EIO | Treat as a storage fault; inspect the host/filesystem before trusting further writes. |
| cycle_failed followed by another health-write failure | The first sanitized diagnostic identifies the original cycle error. The health file may remain stale/running; it is not a success signal. Logging itself is not guaranteed when its own destination fails. |
| reported_transaction on submission_requires_reconciliation | A strictly formatted hash was reported by the signer before persistence failed. It is a candidate, not proof of acceptance/finality; stock recovery must verify sender, nonce, destination, calldata, value, fees and canonical receipt. |
| Hashless pending intent | Broadcasting may already have happened. Identify the original transaction and use the existing --resolve-pending procedure without --live; never guess a replacement. |
| Failed paid-receipt save | Preserve the surviving journal, repair storage and restart with that original identity. Recheck the canonical transaction; book its cost/nonce once. |

The writer flushes and fsyncs a private temporary file, replaces the state and
fsyncs its directory. A failure before replacement normally leaves the old
complete file; a directory-fsync failure after replacement can leave the new
complete file despite the exception. Inspect the actual surviving file rather
than assuming that every raised error means nothing was published. Do not
manually roll back a newer complete checkpoint to an older backup.

Adopt matching keeper and health-checker source after a separate reviewed rollout:
the new diagnostics change keeper source identity, not the journal codec or
frontend history/checkpoint semantics. Retain original source and journal bytes;
do not edit health-source hashes to make an old observation pass.

### Actual daemon follow-through and earlier deadlines

The [26 November c811 record](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/ubuntu-daemon-storage-20261126/REVIEW.md)
independently reconciles real accepted-hash EACCES, natural exit, same-journal
hashless restart, fenced no-live resolution and once-only canonical receipt
accounting. The unchanged240s outer interval can wake earlier for a saved
confirmation deadline. A confirmed receipt may first leave health degraded
until the next metadata review; preserve that schedule rather than resetting
state, forcing a new delay or resending. Actual healthy recovery is retained
in a read-only post-stop snapshot. The original overall campaign remains
NONPASS from a mistaken minimum-wait assertion; its final physical after-state
reads were not captured. The scoped reconciliation does not invent them.

## Stalled RPC and progress watchdog

The [25 November stock-daemon record](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/ubuntu-supervisor-20261125/REVIEW.md)
adds an actual unfinished chunk-framing watchdog restart and a separate active
Cast/manual-main-kill check. Exact pending bytes and the lock inode survive;
old groups are observed empty before replacement. Saved-hash recovery is
automatic; a hashless intent correctly requires explicit identity reconciliation.
Both resume a fresh healthy cycle. These finite proofs do not close the broader
DNS/storage/off-host/alert/soak requirements below.

### Stop and recover without another submission

| Observed state | Operator action | Required evidence |
| --- | --- | --- |
| Stalled managed keeper | Stop the actual reviewed service as a whole group; inspect its effective unit, main PID and recursive cgroup before another writer starts. Preserve config, journals and logs. | Old main/signer generations dead; lock released; pending bytes intact. |
| Original hash saved | Resume only the same reviewed service/configuration/journal. Let stock recovery inspect that hash. | Canonical receipt, signed identity, confirmation depth, nonce, anchor and cost booked once. |
| Intent exists but no hash | Keep live signing stopped. Independently identify the accepted transaction; use the exact original configuration and stock resolver below. | Identity/nonce/calldata/value/fee review match; an absent hash is not proof that broadcast failed. |
| Exact pending transaction identified | Run the resolver without live signing, inspect its exit and updated journal, then resume one reviewed service. | Pending reconciled; nonce/spend/anchor consistent; no resend or guessed replacement. |
| No trustworthy transaction identity | Keep blocked and investigate; retain original evidence and spending commitments. | Do not clear intent, reset nonce/budgets or initialize the used sender again. |

The explicit resolver command is:

```sh
python3 -m keeper.monitor --config ORIGINAL_CONFIG_PATH --resolve-pending EXACT_ACCEPTED_TRANSACTION_HASH
```

Do not add `--live`. The resolver still validates the original configuration and
transaction, may wait/refuse when evidence is incomplete, and writes legitimate
pending/receipt/nonce/spend recovery. It sends no replacement transaction.
Stopping a signer cannot cancel a transaction the node already accepted.

Temporary systemd units may be garbage-collected after a clean stop. The new lab
captures successful resolver completion synchronously before that collection and
recreates only its exact reviewed temporary keeper definition with the same
journal/configuration and append log paths. This is lab tooling, not approval to
recreate an unknown production unit or discard its overrides. Persistent installed
services must use their actual reviewed definitions.

A peer can trickle HTTP headers/body, or DNS can stall, beyond urllib's socket
inactivity timeout. Without an outer supervisor, retries cannot begin until
that call returns. API workers have a separate killable30 second deadline; a
standalone keeper command does not. A stale health alert alone cannot interrupt
blocked I/O.

The reviewed source [unit](../keeper/zzz-keeper.service) sets
`WatchdogSec=120s`, `NotifyAccess=main`, `WatchdogSignal=SIGKILL`,
`KillMode=control-group`, `SendSIGKILL=yes`, `FinalKillSignal=SIGKILL` and
`LimitCORE=0`. Main progress notifications bracket startup/cycles, follow
completed RPC and cover intentional polling sleep; there is no timer thread.
The matching worker also reports progress after a completed HTTP transport
attempt, including a bounded failure, so a progressing retry sequence is not
mistaken for blocked I/O. It reports nothing while that attempt remains blocked;
only the separately reviewed supervisor can terminate the process group.
A stuck read/signer cannot keep reporting progress. Default notification cadence
is at most 10 seconds, leaving margin for the existing90 second signer timeout.
A progressing cycle may legitimately exceed120 seconds.

Before a separately authorized rollout:

1. Stop/fence the old service/signer and preserve exact source/configuration,
   pending journal, backups and loaded unit/drop-ins. Never edit a saved nonce,
   pending hash, fee review or cost record to make restart pass.
2. Review matching source/unit, systemd>=240 and all effective overrides. The
   following are read-only inspection commands for the target host:

   ```sh
   systemd --version
   systemd-analyze verify /etc/systemd/system/zzz-keeper.service
   systemctl show zzz-keeper.service -p WatchdogUSec -p WatchdogSignal -p NotifyAccess -p KillMode -p SendSIGKILL -p FinalKillSignal -p LimitCORE -p WatchdogTimestampMonotonic
   ```

   Require the reviewed120 second timeout, main-process notification, group
   termination, SIGKILL (signal9), no core dumps and advancing accepted timestamps.
   Older managers can ignore unsupported options; warnings or ignored settings
   block qualification. Review manual timeout changes against maximum legitimate
   uninterrupted work plus notification gap; do not blindly shorten the value.
3. Rehearse with isolated inert operations on that exact Linux host: stalled DNS,
   continuously trickled headers/body and interrupted signer. Verify systemd
   terminates every service/signer descendant before restart, releases the old
   lock and never overlaps another keeper. Local Python mocks/unit text do not
   prove actual cgroup cleanup or manager behavior.
4. Verify restart reads the intact journal. A saved hash is checked at that hash;
   a hashless intent remains ambiguous and blocks new submissions. The old signer
   may have broadcast just before termination: use exact reviewed transaction
   identity/nonce evidence and `--resolve-pending` as appropriate. Never resend,
   replace, delete pending state or reset budgets automatically. Repeated failure
   may hit the existing service start limit and require operator review.
5. Keep independent off-host stale/degraded/pending alerts. The desktop staging
   monitor remains paused; source watchdog support neither resumes it nor proves
   uninterrupted uptime. For rollback, stop/fence, restore the reviewed matching
   source/unit pair and inspect effective settings with the same journal intact.

### Service start-limit recovery

The source unit permits at most 5 starts in 600 seconds. Inspect the actual unit's
effective limit, `Result`, `NRestarts`, main PID, manager journal and recursive
cgroup; unit text alone proves neither installation nor cleanup. On systemd255,
the service can retain `Result=exit-code` while its manager reports
`Start request repeated too quickly.` Inspect the actual rate-limit refusal and
start/exit history; do not rely on the service result string alone. If the limit is hit,
stop the reviewed unit, preserve logs/configuration/journal and repair the
underlying fault first. Confirm the old writer/signer group is gone and review
the original pending transaction before another writer starts.

Only then, under separately authorized service administration, clear that exact
unit's failed/start-limit state with `systemctl reset-failed ACTUAL_UNIT` and
start the same reviewed definition deliberately once. This manager counter is
separate from keeper nonces, fees and retry records: reset-failed must never edit
the journal or become an automatic retry loop. Verify same-journal recovery and
a fresh healthy cycle; another failure requires investigation rather than repeated
counter resets. Written instructions alone are not qualification. The isolated
[c810 record](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/keeper-full-audit-20261126/REVIEW.md) verifies this one
startup-limit/interval-repair/healthy-idle flow; broader restart-storm and
operating acceptance remain open. It authorizes no existing-service change.

A stop observed after durable intent publication retains the original hashless
intent and prevents launching a new signer after that observation. It does not
authorize clearing the intent: a process killed around signing may still have
broadcast. Fence the prior signer and reconcile exact transaction identity,
nonce, fee review and receipts before another submission. The
[Q06 process record](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/q06-keeper-recovery-20261117/REVIEW.md) now records
finite actual Linux/systemd evidence, not installed-service or production approval.
Its header-stall watchdog restarts once; a separate manual main-process kill
verifies signer/descendant cleanup before recovery-only restart. A completed
127.445s HTTP failover does not falsely expire the120s watchdog. The raw RPC
cgroup warning remains disclosed. All15 owned transient units are stopped; real
Cast/normal scheduling/off-host restore/alerts and sustained operation stay open.
Keep a real stalled-header watchdog result separate from deliberately killing
the main process to inspect signer-descendant cleanup. A recovery-only restart
does not establish a complete healthy maintenance cycle. Before/after snapshots
also cannot prove no intervening timer/service activity: retain any observed
invocation change and investigate it rather than reporting identical host state.

Notifications carry only fixed bytes; systemd environment fields are consumed
before signer children start. This adds no financial capability or journal
migration. With no configured watchdog, existing one-shot/init/resolve/standalone
behavior remains. Live code/unit deployment and real kill/recovery qualification
are separate approvals. [Internal evidence](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/system-adversarial-20261026/WATCHDOG.md).

## Fee-review upgrades and legacy pending intents

Omitted/explicit submission profile1 writes `pending.fee_review` schema1 before
invoking its signer. It captures exact gas limit, maximum fee per gas, L1
allowance, maximum total cost and `included`/`separate_l1_fee` semantics. Signed
transaction gas/cap/chain must match. Its type2 calculation retains generic
Ethereum signed caps plus canonical inclusion-block base, with priority selected
by the signer. An observed nonzero-tip Nitro receipt exposes overstatement under
that historical model; it is not automatically reinterpreted or relabeled.

The new explicit future `submission_fee_profile:2` requires4663/included/zero
separate L1 allowance. It writes exact schema2 with
`execution_fee_model:"eip1559_zero_tip"`, binds type2/priority0 throughout review
and Cast, and requires that actual signed shape plus canonical base/receipt-price
equality in recovery. The saved schema governs recovery even if current future
settings differ or are invalid. The generic Ethereum helper stays unchanged;
no mutable `collectTips` assumption or arbitrary reported fee is accepted.
Failed transactions consume gas; reverted native value is not spent. See the
[fee evidence](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/rpc-fees-20261113/fees/REVIEW.md) and
[operator procedure](OPERATOR_MANUAL.md#robinhood-rpc-fees).

Before upgrading a keeper that may have pending work:

1. Stop and fence the old signer. Preserve release/configuration, state, private
   backups and sanitized logs. Do not alter existing chain/NFT/LP state.
2. Inspect the exact pending hash/nonce and canonical receipt using reviewed
   nodes. An old journal without `fee_review` is loaded unchanged, but automatic
   reconciliation cannot invent the missing review from current configuration.
   Once receipt/candidate verification reaches that check it emits the sanitized
   `pending_fee_review_required` event; absent hashes/receipts can first report
   ordinary ambiguous/pending status. All pending states block new submissions.
3. Recover original transaction-review evidence, signed gas/cap fields and the
   chain's complete fee semantics. Reconcile inclusion-day spend and reverted
   transactions. A larger actual L1 charge is already paid: refusal prevents
   further automated work, not that historical fee. Archive the discrepancy.
4. If the original review cannot be established, use independently reviewed
   manual reconciliation or signer rotation. There is no automatic legacy-budget
   migration. Never guess a review, delete a journal, reset budgets, drop/replace
   a transaction or resend to make readiness pass.
5. Verify the matching accounting-version getter, runtime/role/chain pins and
   both nonces, then dry-run before resuming a separately authorized live service.
   A preflight result is supplied-evidence consistency, not release approval.

Current configuration changes apply to new work. They do not reinterpret pending
review limits. A source rollback must retain schema2 readers until every schema2
pending is recovered; an older source cannot safely read that new review. A
compatible upgrade can recover original schema1 unchanged. Preserve
historical schema1 costs and discrepancies for explicit operator reconciliation,
never edit past spending to make a new budget pass. The [internal audit and scoped checks](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/preproduction-audit-20261025/services/REVIEW.md)
do not upgrade any running service or journal. Stage this procedure on Linux and
the actual chain fee model before production.

## Internal harvest proof and source update

Current accounting6 recovery (and explicit historical4/5 support) can acknowledge an internal compound/rebalance
harvest only from the saved action and a matching authenticated Vault event in
its canonical successful receipt. The harvest clock is saved atomically with
paid nonce/spend truth. Missing optional proof leaves that clock unchanged but
must not undo or resend the paid transaction. Manual transactions are not
adopted from a NAV change. The new compound-policy helper is included in local
source identity; install worker/checker together and preserve the original
journal. File hashes remain local evidence, not runtime attestation. See
[coordination and review](KEEPER_COORDINATION.md).

## Contradictory checkpoint or malformed management inputs

The worker rejects a latest head older in time than its confirmed checkpoint,
and a successor receipt older in height/time than the prior nonce anchor.
At the same height, its hash and timestamp must exactly match the saved anchor;
valid same-block receipts remain accepted. On rejection preserve the pending
intent, signed transaction hash, nonce/spend review and original files. Compare
reviewed providers and canonical headers/receipts, wait for catch-up or follow
manual reconciliation; do not reset a journal/anchor to force health green.
Normal source publication does not deploy a running worker/checker.

Health/config/snapshot inputs now use the same strict JSON reader as journals
and require top-level objects. Duplicate keys, nonfinite values and arrays/scalars
are rejected with safe diagnostics. Missing inputs remain missing; no fallback
healthy snapshot is invented and no file is rewritten. Snapshot checksum
consistency does not authenticate an attacker who can replace protected files.
[Review/evidence](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/operational-reliability-20261029/KEEPER.md).

## Unsigned journal backup and restore preparation

The [keeper backup guide](KEEPER_BACKUP.md) documents the implemented
`scripts/keeper-recovery.py backup|verify|restore` commands, all inputs and
fixed refusal codes. The tool captures stable point-in-time journal bytes
without touching locks, retains original fee reviews/cursors/timers, binds
separately secured configuration and local source identities, and writes
only a new unsigned restore folder. It does not install state or start a
keeper. Backups may become older than later chain activity; the new-host
procedure below still requires fencing and canonical reconciliation.

### Actual unsigned fresh-runtime composition

[c814 evidence](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/ubuntu-backup-recovery-20261126/REVIEW.md) binds the
original pending journal to an exact restore, separate unchanged original
configuration and a three-runtime-path target mapping. Stock unsigned recovery
books one canonical receipt, then a fresh dry cycle confirms current metadata.
Six independent private checks and final financial vectors pass in2,353RPC.
The original c813 final-capture failure is retained; save diagnostics before
stopping a whole cgroup. Client reconnection used saved status/stop/export only,
with no source restart or resend. This is same-host isolation, not actual
second-host fencing, production adoption or release approval.

## Move to a new host

1. Stop the old signer and prevent simultaneous operation. File locking only protects one host. If key confidentiality is uncertain, revoke the old keeper and authorize a fresh signer through the reviewed immediate governance process.
2. Preserve the exact release/configuration, durable state and journal logs. Back up state off-host after changes with hashes and timestamps, and monitor backup age/failures. Secure encrypted signer material separately. Never store secrets or runtime state in Git.
3. Restore on supported Linux with restrictive permissions and reviewed RPCs. Reconcile transactions since the backup, failed-transaction gas, actual L1/L2 costs, current UTC-day budgets and both confirmed/pending nonces. A stale backup is not automatically safe.
4. Run a dry cycle. Inspect recovery/health, discovered buckets, authorized signer and deployment pins. Then resume the reviewed live service and verify canonical receipts and state progression.
5. With total state loss, stop signing. Independently reconstruct recovery records or rotate to a fresh authorized signer after reconciling the old one. Automated full reconstruction from an arbitrary lost snapshot is not provided.

An unused signer can explicitly bootstrap using `python -m keeper.monitor --config REVIEWED_CONFIG --initialize-state`. This never signs; it requires reviewed deployment pins, a fresh head and zero latest/pending nonces, and refuses existing state. Legacy state without a nonce checkpoint requires reviewed migration, never deletion or a blind nonce insertion.

### Empty reads after a reset

Follow [the reset block procedure](OPERATOR_MANUAL.md#verify-the-reset-block-before-resuming)
even if the bucket reads empty. The old loop could acknowledge a read from
before the reset at the same timestamp. Check number, hash, time, depth and
the latest tip independently. Preserve pending transactions and never carry
a journal across the separate source change by editing its identity.

With the [integrated guard](OPERATOR_MANUAL.md#verify-the-integrated-keeper-candidate),
also check the newest confirmed receipt at the quote and after estimation.
A provider can prove the reset yet lag a later payment. Preserve the journal
and wait for a fresh canonical read on missing or conflicting evidence.
A verified observation appearing after the empty check requires writer
reconciliation and a new reset review. Check pending work first. The
[Ubuntu restart evidence](KEEPER_REHEARSALS.md#verify-the-integrated-reset-guard-on-ubuntu)
uses synthetic receipts only and grants no operating migration approval.

### Multiple interruptions on one journal

1. Fence the other writer. Match sender, release, state, last canonical anchor
   and independent time and nonce floors. Refuse an expired or earlier-nonce
   backup, even if its manifest verifies. Never edit it in place.
2. Reconcile the original intent and transaction first. A missing receipt,
   changed block, insufficient depth or inconsistent fee observation keeps
   the operation unresolved. Keep its original age and retry history.
3. Count included fees once on the correct UTC day, including paid reverts.
   Only authenticated successful harvest events advance collection time.
   A reset has no harvest effect. Check the post-receipt journal and a fresh
   backup independently before continuing.
4. For a required reset, [confirm a healthy empty observation](OPERATOR_MANUAL.md#resume-after-an-interrupted-observation)
   before starting a new window. Verify each alert recovery with the receiver.
   An absent pending transaction alone cannot resolve an incident.

The [six interrupted cycles](../rehearsal/popl-offline/rc_keeper_cycle.py)
and [last-backup continuation](../rehearsal/popl-offline/rc_keeper_cycle_resume.py)
used sampled Windows runs over 35 simulated days. A 3,644-second pending age
survived restore. The final three modeled incidents cleared after the healthy
read and receiver reconciliation. Live host fencing, receiver durability and
Ubuntu scheduling remain separate checks.

### Compare retained backups

Use the [RC1 continuity check](OPERATOR_MANUAL.md#compare-keeper-backups-before-restoration)
on consecutive, independently pinned captures from the same configuration.
For example, at next nonce 8, check empty to recorded intent and then recorded
intent to that same intent with its hash. Skipping the middle capture requires
review. A later empty state at nonce 9 requires the original transaction and
canonical expense evidence. A reorg can reverse apparent inclusion. Keep the
known hash and verify the final charge exactly once. Require a healthy read
before ordinary work. An older valid pair cannot establish that it is the
latest pair. Check independent retention and host fencing before adoption.

### Different keeper key: recovery boundary

Use the operator's [key-replacement procedure](OPERATOR_MANUAL.md#revoke-and-replace-a-keeper-key).
Preserve original old release/configuration, encrypted signer evidence, state
and log bytes before recovery. Only the matching recovery process may commit
its authenticated receipt/nonce/spend updates; never hand-edit the journal.
Stop/fence the old full service group and its restart paths; a local file lock
is not cross-host or compromised-key fencing.

Read canonical transaction ordering. A successful old-key call included before
revocation remains successful even when receipt recovery happens later. A
keeper-only call executed while that key is revoked fails authorization, but its
reverted gas still belongs in the old journal. Permissionless `Vault.collectFees`
can succeed after revocation if its own guards permit. Recover the original hash
and original fee policy; no new transaction is needed to read its result.
Unknown/hashless submissions remain unresolved work, not permission to delete,
reset nonce, reinitialize the old journal or repeat the action from a new wallet.

For RC1, [compare independently retained rotation records](OPERATOR_MANUAL.md#compare-rc1-keeper-rotation-records)
before resuming ordinary work. The original sender pays for its included
operation even if it reverted. Receipt settlement ends the RC1 cycle.
Read the saved outcome before interpreting a later role error. Preserve
both journals, reconcile any later old-key inclusion manually and require
independent fencing evidence. Agreement between records alone cannot
authorize restart.

Before restarting, check [the observation window at key replacement](OPERATOR_MANUAL.md#pending-transactions-during-keeper-key-replacement).
The bucket can retain ready evidence across a role change. A new worker must
clear nonempty prior evidence and confirm the reset before resampling. A
recovered price or a new signer alone cannot acknowledge a pending clear.
The [V12 rotation check](../evidence/v12-rotation-20261214/INDEX.json) tested
writer recovery with simulated receipt order. The [separate role check](../evidence/v12-market-risk-20261214/DISAGREEMENT.json)
exercised projected contract permissions. Neither proves host isolation.

Prepare the new sender's separate reviewed configuration and state identity.
An unused wallet may use the explicit dry-run `--initialize-state` procedure;
confirmed and pending nonces must both be zero, with no existing state file.
Never copy the old sender's nonce, pending record or receipt anchor to it.
Review both signers' same-day actual spending and unresolved fee commitments
before approving new work: per-journal limits do not automatically combine
wallets' budgets. Retain the old history and independently reviewed recovery
record. Dry-run and verify current keeper authority and matching pins before
starting the separately authorized replacement service.

The [isolated Ubuntu record](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/ubuntu-key-rotation-20261124/REVIEW.md)
verifies the revocation-first reverted-receipt branch, exact old-state recovery,
identity refusal and a separate fresh-key protected success. A later authorization
error in the old cycle is expected after its receipt has been correctly recovered;
check pending/nonce/anchor/spend and logs before deciding recovery failed. The
original hashless failures remain preserved; they are not automatic resend cases.
Full supervisor/off-host fencing, recovery without old encrypted signing files,
other transaction orderings and actual-provider qualification remain separate.

## Manually submitted keeper operations

Follow [manual rebalance](OPERATOR_MANUAL.md#manual-rebalance-at-a-chosen-time)
when choosing to execute yourself. Coordinate pending automation without globally
pausing a function that requires live operation. A separate already-authorized
operator wallet avoids consuming the service key's nonce; no new human role is
required. If the service's own address signs outside this journal, subsequent
nonce checks fail closed until the external receipt/nonce/spend is independently
reconciled. Restart, new LP discovery or deleting a jitter timer cannot adopt that
transaction. Preserve evidence and never edit next_nonce to force signing.

## Versioned maintenance schedule recovery

Current accounting7 selects maintenance3/confirmation3/portfolio2 and Budget4;
historical accounting6 retains its matching versioned profile,
with exact runtime/parent pins. Both physical NFTs and desired/applied policy
must be authenticated; missing auxiliary data is unavailable, never a zero leg.
Main increases preserve stable confirmation identity; parking/emergency manifests
also bind both liquidities. Do not relabel an old journal or copy its timers.

The fresh `observed_adjustment_v3` journal evaluates raw 85% physical/reference
price-distance conditions every 240 seconds during the initial 12-hour cooldown.
Paid ordinary samples begin at cooldown minus duration minus max-gap, initially
the last15 minutes. This saves early observation gas without claiming earlier
persistence. Foreign records, reset acknowledgements, faults and pending recovery
remain first. A successful on-chain window needs600 seconds with no confirmed gap
above300 seconds, then durable 60–300 second jitter excluding the preceding delay.
Known maturity/cooldown boundaries may wake earlier. Clock/configuration changes
recompute enrollment, never erase submitted truth. Manual geometry updates keep
their after-cooldown exception. Recover canonical receipts before new work.

The deadline-aware worker does not persist its local head/monotonic wake-up
anchor. After restart it reads fresh state; saved jitter and pending/nonce/spend
records remain. Pending/global-error polling stays unchanged, and a queued clear
does not depend on unrelated router metadata. Use the maintained
[matching-source rollout procedure](OPERATOR_MANUAL.md#configure-rebalance-confirmation),
not a journal reset or on-chain configuration change. No existing service was updated.
[Scoped audit](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/confirmation-audit-20261104/REVIEW.md).

Installed historical releases retain the following profile-specific schedules:

Historical accounting4 service configuration explicitly selects maintenance_policy_version2
and authenticates Strategy2. Enabled standalone compound also authenticates Budget3.
Accounting4 configs without this new field retain historical mode1; do not change
the field/runtime pin to relabel a running deployment. API preparation separately
requires explicit1or2 for accounting4.

Historical policy2 without confirmation1 retains its `outside_rebalance_v2` namespace. It stores bounded scheduling
records: stable deployment/pool/LP/clock identity, hourly ordinary check time or
one persisted60-600 second jitter. Top-ups, harvesting and balances cannot redraw
it. Only obsolete scheduling records are pruned; existing pending, nonce, receipt,
spend and history fields remain. Save failure prevents signing. Restore the same
record after restart; never delete it to redraw a convenient delay. Downtime checks
current state once, not missed rebalance cycles. A deliberate width change bypasses
the local hourly wait but preserves on-chain cooldown and the jitter. Fresh eligibility
is checked before simulation and after gas review. Jitter is not an on-chain guarantee.

The historical source example polls60 seconds while keeping hourly harvest separate.
A local JSON change needs controlled restart and fresh matching health; changing
on-chain range/rebalance/compound intervals normally does not. No existing service
is upgraded by publishing this guide. [Exact policy/evidence](LP_EXECUTION_POLICY.md).

<a id="sampled-confirmation1-recovery"></a>

### Historical sampled confirmation1/2 recovery

The explicit `rebalance_confirmation_version:1` profile additionally pins
`contracts.rebalance_confirmation`/runtime, the actual Vault's
`idle_compounding_budget`/runtime and their parent/Access/version bindings. Budget
confirmation1 is required even with standalone compounding disabled. Never relabel
an older Strategy/Budget or journal to imply the new gate exists.
Read-only keeper preflight validates actual policy/runtime/capability/bindings
even while every LP is in cooldown. Its policy-only read needs no price or bucket
condition; a matching runtime pin alone cannot approve an unsupported Budget.
`interval_seconds` must be explicitly configured as an integer60–240; the old
600 second default is refused for confirmation1. Work and receipt delays still
add latency, so an admitted interval does not promise an exact sample schedule.

New `observed_rebalance_v1` schedules ordinary checks every 240 seconds after the
hard cooldown, including inside-range checks. The selected policy is a900 second
observed window with strict 300 second maximum sample gap. Initial source gap 0
stops ordinary readiness until governance configures900/300 with its review hash.
The explicitly reviewed240-second source schedule leaves roughly 60 seconds for
delays without adding on-chain grace. A gap above300 seconds
makes old evidence unusable; the next successful observation restarts the window.
Receipt delays can cause repeated restarts. A nonzero gap below the fixed240 second worker
cadence is reported unsupported rather than triggering perpetual paid restarts.

Once sampled readiness passes, the worker saves its60–600 second jitter and keeps
refreshing samples on due four-minute checks. It rereads readiness before any
rebalance submission. A deliberate operator width change retains its source
exception to the window, including gap 0, while respecting cooldown/jitter/value
guards. This is recorded sampling, not uninterrupted price-history proof.

For a reviewed source rollout, first reconcile pending work using its original
release/configuration. A prior300-second outer poll must be deliberately reduced
to 60-240 before the updated worker starts. Preserve the journal: old300-second
schedule rows remain validated historical rows, with the next effective check
no later than `last_checked_at+240`; successful normal evaluation writes the new
schedule. No receipt, nonce, spend checkpoint, clear acknowledgement or stored
jitter is deleted or adopted merely by changing cadence. Roll out the matching
health writer/checker together; a source change is not a running-service update.

Startup with an existing chain candidate, a confirmation/raw-eligibility read or
clock fault, an observed pause, or an interrupted/failed related observation/rebalance
requires an explicit `resetObservation(bucket)` transaction before extending that
candidate. `confirmation_reset_v1` stores bounded reset-needed markers. Only the
exact successful canonical reset receipt clears its marker; a failed/ambiguous
reset retains pending/nonce/fee/retry recovery. Reset-only runtime/binding checks
avoid condition/price reads and the source allows reset during ordinary pause.
An off-chain failure alone never clears on-chain state.
An existing signer receipt checkpoint is checked before ordinary work even
when no transaction is pending. A failed canonical checkpoint/head read now
invalidates known fresh confirmation windows before retry; recovery must
clear/reobserve rather than reuse their old jitter/readiness. An original
saved intent retains pending-first recovery and adds no global reset work.

Relevant raw group/pool failures mark that bucket for reset. Initial global
lifecycle/authority/head failures mark only known fresh windows, not unrelated
historical buckets. Fresh compound reads that prove inside/opposite-side
evidence against a nonempty ordinary window use the same reset/ack path between
official samples. Authenticated nonempty evidence contrary to a retained clear
forces one reset; empty/manual cases do not create paid-clear loops. Actual
interrupted compound physical/confirmation reads are related evidence faults.
Missing local physical-reader configuration alone is not one and must not
invalidate a healthy window. See [coordination](KEEPER_COORDINATION.md).

Unrelated router metadata, compound reserve, quote-gas, health and harvest
failures do not invalidate a healthy sampled window. Only an exception while
actually reconciling an exactly identified observation/reset/rebalance is a
related pending interruption; a later unrelated health-read failure is not.
No pending fault rewrites its journal. Recover the same saved hash first;
related reset work is deferred until recovery permits it. A failed related
canonical receipt queues reset/jitter invalidation in the same fee/nonce journal
commit. Unrelated paid failures retain their normal accounting/cooldown only.

The bounded `confirmation_clear_v1` ledger records a verified successful reset
receipt and whether a healthy reread is still required. Persistent read faults
after that known clear do not pay for another reset repeatedly. An empty recovered
read restores ordinary observation work but retains the acknowledgement. Any
nonempty/foreign candidate while it remains forces another reset, including after
an earlier healthy empty read. A new observation intent
invalidates the acknowledgement atomically before signing. Failed persistence
rolls back that invalidation and sends nothing; an ambiguous broadcast preserves
the saved pending operation with the old acknowledgement invalidated. Never edit
these markers to manufacture readiness or assume another keeper cannot write.

Only that bucket's new scheduling record is discarded for a required reset.
Jitter binds condition identity and firstSeen; lastSeen renewals preserve it,
while a restarted window must receive a fresh post-readiness delay. Restart
also rechecks existing candidates, so lost in-memory continuity cannot silently
extend an old healthy record. Independent hourly harvesting remains available
under its own guards. Neither this mechanism nor gap expiry detects every hidden
movement or pause/unpause between samples. No installed service was changed.
[Scoped implementation/evidence](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/practical-improvements-20261028/VERIFICATION.md).

## Logs, health and fallback

The heartbeat now includes `configuration_sha256`, a hash of the exact loaded
configuration. `keeper.ops health` requires the same hash, not merely chain and
sender. Old/missing/malformed or mismatched artifacts return `configuration_mismatch`.
Deploy matching writer/checker together only through an authorized rollout and
require a fresh matching cycle after a reviewed config change. Never patch the
hash, edit/reset a journal or assume this digest authenticates the host/provider.
There is no in-process config reload: finalize config before constructing Keeper.

Accounting5/6/7 health admission requires its complete matching profile, including
quality1, confirmation3, maintenance3 and the correct portfolio/policy versions.
Accounting7 requires policy1/portfolio2 and actual Rewards LP-allocation1 binding;
routing2 is historical omission/0, while explicit execution-price1 requires
routing3 and its Oracle/Pricing runtime/binding checks. Missing or downgraded required tags return
`execution_health_profile_invalid` (`confirmation_health_profile_invalid` for the
confirmation-only check); they cannot select a legacy healthy status. Diagnose the
reviewed deployment/configuration identity rather than deleting fields or setting
versions to zero. Do not relabel an old service or journal. If a real config change
is needed, use the controlled stop/reconcile/dry-run/restart procedure with matching
writer/checker and a fresh health record. This source change itself restarts
nothing and never signs, repairs a nonce or changes the saved transaction.

Health schema2 adds `lp_execution_health`: the last confirmed block/hash/time,
observed head, policy owner/revision/limit, reviewed runtime hashes, configuration
digest and local source-file hashes. The current cycle state is separate from
`last_confirmed`; an unavailable read cannot relabel retained evidence fresh.
Hashes identify local files at keeper start, not an attested running binary or
an authenticated market/provider. `rebalance_confirmation_health` separately
reports bucket observations/reset backlog and `policy`: a fresh latest canonical
policy-only block/hash/time, actual helper/Budget capabilities/bindings and
runtime/config/source identity. Confirmation1/2/3 require this record independently
of quality1, including during cooldown with compounding disabled. It reads no
condition or prices and proves neither sampled readiness nor continuous history.

Policy state `stopped` means gap 0; `incompatible_cadence` means a nonzero gap
below 240 seconds in the current source. This is the source cadence-compatibility
threshold, not a change to the selected300-second on-chain maximum. Both degrade active-principal health and refuse preflight
without blocking independently guarded hourly harvest. `unavailable` retains any
prior observation explicitly as stale. After explicit terminal
`lp_exit_started:true`, health treats stop/cadence as informational; freshness,
actual bindings and all policy-shape checks still apply. A metadata failure preserves the prior
`last_success_at`, increments failures and returns an unsuccessful cycle.

For quality1 or confirmation1/2/3, success is `healthy_v2`/`dry_run_v2`, making older
checkers fail closed. The matching new checker requires schema2 for these profiles;
historical profiles keep their original success strings. Deploy writer/checker
together through reviewed stop/reconcile/dry-run/restart, preserve journals and
require new matching health. Missing or stale anchor/source/config/policy data
does not pass. A cycle starting with or retaining saved pending work marks the
policy `pending_recovery` and adds no new quality or confirmation-policy reads.
Recover the original intent before acquiring those dependencies; retained
observations cannot authorize a new call.

`gas_review.last_review` contains estimated gas,125%-padded required gas,
configured gas/gas-price/transaction/day limits and a sanitized refusal reason.
It is an estimate, not an inclusion guarantee or permission to widen limits.
The shipped2.5Mgas ceiling remains unqualified and unchanged. Discovery may reuse
successful metadata only within one exact canonical block/configuration/cycle;
failures invalidate that cache. Pre-simulation and pre-signing reads remain fresh.
[Verification](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/practical-improvements-20261028/VERIFICATION.md).


The current keeper requires both `preparationActive()` and `canonicalState()` on
the exact controller. Missing, malformed or unknown states fail closed. State0
can operate under ordinary preparation/pause rules; Frozen1, Importing2, Retired3
and Cancelled4 stop **all new** keeper submissions, including drains and metadata.
Receipt recovery runs first and remains available. State is checked before
simulation, after gas estimation and before recording a new intent. Health reports
`canonical_locked` for an intentional lifecycle stop. Do not interpret it as
successful maintenance or delete pending state to bypass it. The existing staging
deployment has not been upgraded; qualify controller, fixture and keeper together.

`maintenance_deferred` means a price-dependent upkeep dependency failed. The
keeper may still independently simulate a due fee-only harvest after authenticating
the active bucket; no principal movement or maintenance price check is bypassed.
Malformed configuration/ABI remains fail-closed. Do not treat a successful harvest
as repaired prices or healthy maintenance. Caught conversion/maintenance/harvest
errors with a saved pending intent now stop all further scheduling; use the
original hash/review and normal reconciliation, never reset the journal to resume.

- JSON logs identify action, bucket and transaction where available. Errors include type and source location; raw error bodies, signer output, credentials and full tracebacks are excluded.
- Separate `health_path` defaults to the state filename with `.health.json`. It reports heartbeat time, last success, pending flag, skipped buckets and failure count. `running`, `awaiting_receipt`, `recovery_required`, `revert_cooldown`, `degraded`, `error` and `halted` are not successful maintenance. Dry-run success is explicitly labelled.
- Configure `receipt_fee_policy` only after qualifying the actual chain: `included` requires all network costs in the chain's qualified gas accounting; `separate_l1_fee` requires an explicit L1 fee field on every receipt and a positive reviewed allowance. The example is `unverified`, which blocks live startup. An allowance is a conservative estimate, not an enforceable cap on external L1 charges.
- Reverted actions retain their gas costs and receive a durable cooldown (default one hour). Other eligible work can proceed, while repeated failures remain visible. Gas/budget rejections mark the cycle degraded.
- Current health writer/checker additionally require `confirmed_reverts`,
  `active_revert_cooldowns` and `next_revert_retry_after`. A durably reconciled
  paid revert cannot immediately assert health; `revert_cooldown` reports active
  existing per-action restrictions, including after restart/unrelated success.
  Counts use fresh chain time. Expiry means retry eligibility, not a successful
  transaction or repaired market. No journal schema, fee/nonce accounting,
  retry limit, independent job or loop backoff is changed. Unknown/malformed
  markers or unavailable clock fail health. Roll out the matching writer/checker
  together only under separate authorization; never patch health/journal data.
- RPC reads have bounded retries and chain-checked endpoint fallback. Failed cycles back off. A failing bucket is logged and marked degraded while independent buckets remain checkable. Never execute with stale prices or an unreviewed chain/route as a fallback.
- Storage failures and unexpected program errors stop the loop. A failed initial health write prevents signing. The systemd unit limits restart storms and stops the keeper plus signer child processes together. Shutdown detected before intent persistence prevents a new submission; a submission already underway must finish or be reconciled from durable state. Invalid state/configuration still needs intervention.
- Monitor stale/missing heartbeats, sustained errors, long-pending/ambiguous transactions, stale heads, low balance, backup age and role/code changes from a separate host. A dead server cannot alert about itself. Configure journal retention/rotation and alert routing before launch.

<a id="rehearsals-still-required"></a>

## Recovery rehearsal scenarios

Track qualification in the [keeper recovery task](../TODO.md#task-keeper-recovery) and [guardrail task](../TODO.md#task-keeper-guardrails). These scenarios define evidence to collect; they do not reset the scoped tests and isolated rehearsals already recorded.

- Several days offline, current-state restart and claims/metadata behavior.
- Crashes around intent persistence, broadcast, receipt confirmation and final state write, with no duplicate submission.
- RPC failover, wrong chain, stale heads, malformed receipts, reorgs and incomplete fee reporting.
- Disk full, permission errors, corrupt state, stale backup and total state loss.
- New-host restoration, old-host isolation, nonce/budget reconciliation and key rotation.
- Actual Linux systemd, locking, off-host backups, monitoring and operator alert delivery.

Local tests do not establish universal recovery or production readiness.
