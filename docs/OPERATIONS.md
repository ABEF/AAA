# Keeper, indexer and service operations

For fixed-artwork V12, choose either [read-only diagnostics](OPERATOR_MANUAL.md#inspect-v12-keeper-decisions)
or the [isolated unsigned journal writer](OPERATOR_MANUAL.md#run-the-unsigned-v12-keeper).
Live operation remains blocked. Never mix their configuration files, change
an old journal or use an earlier approval for new source bytes. Keep existing
services and the paused desktop monitor unchanged.

The [26 November keeper audit](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/keeper-full-audit-20261126/REVIEW.md) records current late cost-anchor checks,
bounded utility capture and isolated operating verification. Historical failures,
new source checks, reused runtime proofs and existing-server observations retain
separate scopes. Production/adoption remains unapproved; journals and limits stay.


[Bounded Cast output](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/bounded-cast-20261121/REVIEW.md) applies automatically to startup
address checking and sending, with64KiB aggregate raw output, existing30/90work
deadlines and bounded failure cleanup. See [operator recovery](OPERATOR_MANUAL.md#bounded-cast-output-and-uncertain-transactions).
16NEW methods pass; no operating adoption or full normal-daemon qualification follows.

The [21 November focused fixes](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/ubuntu-keeper-20261121/REVIEW.md)
preserve guards/defaults/journal schemas. Adopt matching keeper/checker Python
sources only through the [lock and recovery procedure](OPERATOR_MANUAL.md#keeper-lock-and-recovery-source-adoption).
That earlier stock-daemon attempt remains failed. The [current follow-through](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/ubuntu-complete-20261124/REVIEW.md)
now verifies a real stock Ubuntu daemon/Cast harvest, interruption/same-journal
recovery and fresh healthy cycle under unchanged240s/12-confirmation/hourly/24M
policy. Preflight now checks reciprocal LP routing; refresh-only paid recovery
preserves normal cadence and earlier sample/jitter deadlines. Match writer/checker
source on adoption; original journals remain. Future staging tar extraction also
preserves root tool ownership before chmod/execution. No existing installation
is repaired or rolled out automatically. Actual providers, authority keys,
complete Robinhood fees, full-feature operation and sustained acceptance stay open.

**Production NOT APPROVED.** This is an operating guide, not permission to deploy,
sign publicly or change running services. Start with the [operator manual](OPERATOR_MANUAL.md)
for authority/exact calls and [recovery runbook](KEEPER_RECOVERY.md) for journals.

Fresh fee-quality source uses explicit `execution_quality_version:1` with actual
Strategy/Manager/helper capability/runtime/binding checks and observed policy
owner/revision at one canonical block. Historical absent/0 is not silently
upgraded. Quality RPC failure prevents a new guarded balance review; saved
receipt recovery and independent harvest retain their existing paths. An on-chain
cap setter needs no service restart, but a config/runtime/source rollout requires
the reviewed stop/reconcile/dry-run/restart procedure with journals preserved.
[Fee-adjusted scope and limits](EXECUTION_QUALITY.md).

The current holder-exit example remains deliberately blocked; its2.5Mgas cap is
not adequate evidence for current routing. Earlier balance-only cold fixtures
already exceeded it; complete current operation+25% padding and network-fee budgets
need qualification. Refusal above the cap is correct, not permission to widen it
automatically. Health schema2 now exports confirmed-block quality metadata and
gas review diagnostics; local source hashes identify file bytes, not the running
binary. The matching writer/checker must be rolled out together. See the
[operator procedure](OPERATOR_MANUAL.md#qualify-current-routing-gas-and-telemetry).


Indexer startup/restart uses the [single operator procedure](OPERATOR_MANUAL.md#indexer-startup-failure-and-durable-storage):
atomic identity/schema admission, cleanup on failure, SQLite integer bounds and
verified durable WAL. A successful local regression does not qualify production
storage or authorize a service restart. Known global/refusal/work-limit faults
now stop adaptive log-range shrinking, while genuine range-size/HTTP413fallback
remains bounded. Shared transport retries and normal polling are separate.
No new ingestion/cursor advance follows a refused fetch; a prior legitimate
reorg rollback remains possible. [Failure procedure](OPERATOR_MANUAL.md#indexer-fetch-failures-and-retry-limits).

## Initial simulation gas envelope

`max_gas_limit` now bounds the gas requested in the initial `eth_call` and
`eth_estimateGas`, before any new intent/signing. The original unsigned intent
shape stays unchanged; signing uses the rounded125% estimate, not the larger
simulation ceiling, and still enforces gas-price/transaction/daily bounds.
Provider rejection never triggers a wider retry. Fresh7 conversion prefix
planning may retry a smaller reviewed selection under the same cap; opaque
rejection is not proof of a bad token or zero rewards. Saved pending receipt
recovery retains priority even if the cap for new work is invalid.

Changing this operator file setting is not an on-chain setter. Review actual
provider/chain limits and fees, stop/reconcile pending work, then dry-run and
restart the matching service with the same journal. The placeholder2.5M example
is not a production approval. A gas field does not enforce a hard network/OS
wall timeout; keep worker/watchdog/RPC containment and fee policy separate.
[Focused change and evidence](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/remaining-271-20261111/VERIFICATION.md).

## Future-only Robinhood zero-tip submissions

Explicit `submission_fee_profile:2` is a source-only opt-in for chain4663 with
`receipt_fee_policy:"included"` and `l1_fee_allowance_wei:0`. It fixes type2 and
priority0 in initial/final simulations, estimation and Cast arguments, while
keeping the existing maximum fee, gas, transaction/day and native-funding checks.
Initial simulation may require funding for the full configured ceiling. The
matching saved `fee_review` is schema2 with
`execution_fee_model:"eip1559_zero_tip"`; recovery independently requires the
actual signed type2/zero-tip shape and receipt price equal to canonical base.

Omission/profile1 retains the original flow and schema1. Future settings do not
reinterpret pending reviews: recover the exact saved hash/review first even if
the new submission setting is invalid. Do not edit a journal, resend, drop its
captured limits or roll old source onto a schema2 pending. Generic Ethereum fee
arithmetic remains unchanged. This avoids an actual Nitro nonzero-tip spend
overstatement without adding a mutable consensus-price rule or new oracle.

The [RPC/fee report](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/rpc-fees-20261113/REVIEW.md) separates actual
provider/receipt observations, new source checks, harmless unsigned construction
and still-open actual signer/host/full-operation fee acceptance. No running
configuration or service is changed. Use the
[operator adoption procedure](OPERATOR_MANUAL.md#robinhood-rpc-fees) and original
journals for any later separately approved restart.

## Current deployment and configuration

Current [keeper coordination](KEEPER_COORDINATION.md) adds service-only compound
waiting at the 85% main threshold/outside range or a pending operator width/mode/active geometry
change. Budget4 readiness and every contract guard remain; hourly harvesting is
independent. Physical reader bindings/pins must be qualified for an older
policy2/LP-routing0 worker too, rather than guessed. Related observed-negative/
interrupted physical evidence uses the existing reset path; missing local
reader configuration alone does not invalidate a healthy window. Source updates
need matching worker/checker rollout and a controlled journal-preserving restart.

Current fresh release inventory is schema17/mint2/helper1/canonicalV10 with
accounting7, portfolio2, maintenance3, confirmation3 and Budget4. Explicit
execution-price1 requires LP-routing3; omitted/0 retains LP2. The other profiles are
fee intake1, governance2, custody5, pricing2 and Entry routing3. It pins17modules,
20callable helpers and2inert Factory data children through the current v15
observer/validator. Review actual bindings, assets/routes/feeds/authorities and
gas policy under [preflight](PRODUCTION_PREFLIGHT.md).

Prior source9/schema16/V9 worker, checker and website configurations retain their
explicit identities; do not silently relabel them as V10 or raise journal/profile
versions. Backend source now offers opt-in mint_integration_version2 on
accounting7 for V10 reads/owned claims, not an automatic keeper/health/site rollout.
Qualify the complete matching worker/checker/source/configuration before operating
a fresh release. This frontend flag is not a new keeper setting. The historical
accounting4 [holder-exit keeper example](../keeper/config.holder-exit.example.json)
is dry-run with placeholders, not a working deployment. Historical schema5/accounting3 records
and schema6/accounting4 cannot be relabelled profile7; placeholder inventory remains blocked. LP routing2 additionally needs
exact Manager/balancer/core/state runtime/parent pins and a reviewed execution
catalog; source settings do not qualify a live service.

`rebalance_confirmation_version:3` additionally pins the separately deployed Strategy helper
in `contracts.rebalance_confirmation` and its runtime. The existing
`idle_compounding_budget` address/runtime is also mandatory, even when standalone
compounding is disabled: the actual Vault Budget must advertise confirmation3/compound4
and bind the same Vault/Access. An old raw-eligibility-only Budget is rejected.
This profile also requires explicit integer `interval_seconds` from 60through240.
It cannot inherit the historical600 second default. The outer loop includes work
and receipt latency; even a permitted interval is not an exact sample guarantee.
Known confirmation renewals/resets now precede optional conversion/buyback/metadata
work after pending recovery and shared gates. Optional degradation does not stretch
their cadence; true global failures still back off. Four custody windows share one
serial pending lane, so real inclusion/load timing must still be qualified.
Read-only keeper preflight validates the actual helper/Budget runtime, capability,
bindings and policy before cooldown expires and with compounding disabled.

Pin `contracts.principal_exit` and its runtime plus the Access runtime. The
keeper checks fixed module/access ownership and its explicitly selected custody
version. Fresh accounting7 requires custody5 and ordinary keeper principal
distribution disabled; the historical custody4 example retains its own checks.
Existing accounting1/2/3 configurations, journals and the old example remain historical
profiles; do not edit their version to use new code. The served poplint artifact
is still an unconfigured accounting3 build, not a deployed profile4 frontend.

Current contributions are native ETH/fixedZZZ; future-governed minima default
to100USD activation/5USD growth, with stronger admitted pool minima retained.
Actual marginal newLP is measured; default 3% contribution/1% conversion/3% maintenance
limits are distinct and may be governed up to 10%, gas separate. Read live/captured
policy and caller minima; never assume a default or count incumbent funds/idle as
newly deployed LP. Source disagreement 3% is a different guard and does not guarantee
an executable quote. Failed final Entry reverts input/LP changes, not earlier
approval or network gas. [Entry flow](ACTIVATION_ENTRY.md), [prices](PRICE_SECURITY.md).

## RPC failure handling

The shared read-only RPC adapter requires a canonical hex chain-ID quantity,
unique JSON object fields, finite numbers and exactly one result/error envelope.
Malformed/oversized/parser-limited replies fail through bounded configured
endpoint retries; WorkLimit still stops request work immediately. Valid finite
fee-history floats and the adapter's checked integer chain-ID return are retained.
A response containing both a result and a missing-block error is malformed,
not evidence of correct unavailable-block handling. Response bodies now use
bounded available fragments with monotonic attempt-time and request-budget
checks between reads; bytes arriving do not restart the attempt clock. The8MiB
payload limit and sanitized bounded endpoint failover remain. WorkLimit never
starts another endpoint attempt.

This progress guard cannot preempt DNS, slow headers/chunk metadata or an
in-progress blocked read. Use the reviewed systemd progress watchdog below for
keeper stall containment; actual provider/OS behavior still needs qualification.
API request workers retain their separate hard30 second supervisor. Affected
worker termination/reaping and HTTP checks are in the
[action resilience evidence](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/action-resilience-audit-20261102/VERIFICATION.md).

On persistent failure, keep pending intents/index state, inspect fixed error
site/type diagnostics and compare the same canonical block with a reviewed
independent endpoint. Do not echo raw provider responses/credentials, reset a
journal, resend a saved transaction or bypass strict decoding. Actual provider
qualification remains open. [Review and evidence](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/system-adversarial-20261026/VERIFICATION.md).

For indexer anchor changes, database preservation, streaming replay and controlled
restart, use the [exact operator procedure](OPERATOR_MANUAL.md#indexer-anchor-and-ownership-history-recovery).
No indexer schema or running service is changed by source publication.

## Maintenance configuration errors and paid recovery

Each RPC client retains an immutable snapshot of its validated endpoint list.
Review the new configuration and perform the documented controlled restart to
change endpoints; mutating an existing config list does not rotate a running
client. The shared budget wrapper's `call` and `eth_call` enforce the same call
count and discard expired results. This is not preemption of blocking I/O.
[Consolidation evidence](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/consolidation-20261103/VERIFICATION.md).

`maintenance` and each `bucket_overrides` object accept only `compound`,
`compound_idle`, `harvest`, `sync_external_rewards`, `minimum_liquidity`,
`minimum_compound_units`, `harvest_interval_seconds`, `compound_interval_seconds`,
`compound_thresholds` and the compatibility-only `reward_routes`. Retired nonempty
routes and current fee-intake1 creator synchronization still cannot schedule work.
Unknown names are errors: a typo is never silently ignored. `rebalance:false` is
not a supported local stop control; use the reviewed Access/pool/pause controls
in the [operator manual](OPERATOR_MANUAL.md#common-stop-and-restart-sequences).

Override keys must be canonical positive decimal uint256 bucket IDs. Validation
has no permissive mode: only constructor scheduling-value validation is deferred
for a validated saved intent; new-job checks always use the strict validator.

A validated saved intent is recovered before new maintenance-value validation.
Its exact sender/chain/contracts/receipt/nonce/fees remain checked. Once recovered,
invalid maintenance values halt before any new job. Correct the configuration,
review the matching source release and restart with the **same journal**; do not
erase the confirmed receipt or resend it. Structural/deployment/signer and other
job configuration still must be valid, or restore the original reviewed config
to perform recovery. [Implemented boundary](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/action-resilience-audit-20261102/REVIEW.md).

## Versioned health and execution diagnostics

Matching schema2 writer/checker reports the last confirmed quality observation:
canonical block/hash/time, observed head, configuration digest, reviewed runtime
hashes, local source-file hashes and Strategy policy owner/revision/limit. The
current cycle state is separate from `last_confirmed`; an outage preserves old
evidence but labels it unavailable rather than fresh. Source identity is explicitly
`local_files_at_keeper_start_not_runtime_attestation`. A health file is neither
cryptographic proof of running code nor an independent RPC/market attestation.

Quality1 or enabled confirmation1/2/3 successful statuses are `healthy_v2` or `dry_run_v2`, so
an older checker fails closed. Historical profiles retain their old success
statuses and journal meanings. New checks require schema2 for the new profiles;
missing/mismatched/stale source, configuration, block or policy evidence cannot
report healthy. Deploy writer/checker together only through an authorized
stop/reconcile/dry-run/restart; never patch existing health or journal fields.
Cycles that start with or retain a saved transaction perform no new quality or
confirmation-policy reads; the policy state is `pending_recovery`. Recovery of
the original intent remains first.

`rebalance_confirmation_health.policy` independently requires a fresh latest
canonical policy-only anchor for enabled confirmation1/2/3, even with quality0, LP cooldown
or compounding off. It records helper/Budget capabilities and bindings, runtime
pins and config/source identity; it reads no bucket condition or price and proves
neither readiness nor continuous history. `stopped` means gap 0 and
`incompatible_cadence` a nonzero gap below 240 seconds in the current source;
the selected on-chain maximum remains 300 seconds. Active-principal health/preflight
refuse both. `unavailable` labels retained prior evidence stale. Independent
hourly harvest continues under its own guards. After explicit terminal
`lp_exit_started:true`, health treats stop/cadence as informational, while actual
bindings and freshness remain required. Metadata failure preserves the prior `last_success_at`,
increments failures and cannot report a successful cycle.

`gas_review.last_review` exposes the actual estimate,125%-padded gas requirement,
configured gas/gas-price/transaction/day caps and refusal reason. It remains a
simulation estimate, not an inclusion-cost guarantee, and does not raise caps.
`lp_execution_health` distinguishes confirmed quality evidence from the separate
latest confirmation policy, bucket observation and reset backlog; none gives a
guaranteed next execution time.

Only successful discovery metadata at the exact same canonical hash and loaded
configuration may be memoized within one cycle. No failure fallback or cross-cycle
cache is used. Pre-simulation and pre-signing checks always reread a fresh header,
runtime and policy. Confirmed telemetry adds bounded read work; the memoization
removes repeated same-block discovery reads, not a claim of universally lower
RPC usage. [Scoped evidence](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/practical-improvements-20261028/VERIFICATION.md).

## Keeper progress watchdog

The shipped [source unit](../keeper/zzz-keeper.service) opts into120 second
systemd supervision, with main-PID notification, control-group SIGKILL and no
core dumps. The keeper sends fixed progress datagrams from its main execution
path after RPC returns and during intentional idle sleep; no background timer
can conceal stalled I/O. Notifications are at most 10 seconds apart while making
progress, leaving room for the existing90 second signer step. A locally overdue
pulse rejects instead of reviving a missed deadline.

Install/review matching source and unit together only through an authorized
rollout. Validate systemd>=240, effective settings and real group cleanup first;
a file containing a setting does not prove the manager applied it. No environment
means the original standalone path, with no hard supervisor. This is a
no-progress watchdog, not a120 second whole-cycle SLA, and it does not replace
off-host health checks. [Exact operator/recovery procedure](KEEPER_RECOVERY.md#stalled-rpc-and-progress-watchdog).
No current service or paused monitor was changed.

## Running reviewed services

On a supported Linux/Unix host with Python3.11+, verified configuration and private
runtime paths, these commands perform one default dry-run/observation cycle:

```bash
python3 -m keeper.monitor --config keeper/config.example.json --once
python3 -m indexer.monitor --config indexer/config.example.json --once
```

Placeholder addresses are unusable. Live keeper signing needs independently
reviewed deployment, encrypted external cast keystore/private password file,
sender authority, fee/gas/daily budgets and intact original intent journal.
It is distinct from the user wallet signer. No config flag alone qualifies it.
Read [keeper recovery](KEEPER_RECOVERY.md), [service rehearsals](KEEPER_REHEARSALS.md),
[API ingress](API_INGRESS.md), [concurrency](CONCURRENT_SERVICES.md) and
[indexer recovery](INDEXER_RECOVERY.md) before hosting/changing service units.

<a id="reward-timing-and-maintenance-schedule"></a>

## Operator-selected LP policy

[Maintenance policy3](LP_EXECUTION_POLICY.md) uses 85% of actual centre-to-main-boundary
ZZZ-in-ETH price distance, same-side physical/reference confirmation or deliberate
operator width/mode/active geometry change, then the hard configured interval.
Initial values:12 hours,600/300sampled window,240 second raw checks and one durable
60–300 second service jitter after readiness. Ordinary paid samples enroll only
at cooldown minus duration minus maximum gap, initially the final15 minutes.
Re-entry/side change/configuration/identity/fault resets require fresh evidence.

LP routing2 compares up to four reviewed ETH/ZZZ swap venues after closing all
old legs. Single mode maximizes sampled deployment; hybrid mode seeks a smallest
qualifying sampled swap supporting the active main>=60%/residual<=40% guards at
captured starting prices, including idle. No more than one real swap and one
residual exist. Contributions deploy only their own amounts into current main
ticks; old residual/idle/compound remain incumbent NAV. Separate Budget4 compound
cadence and independent hourly harvest remain. [Safeguards](KEEPER_SAFEGUARDS.md).
[Operator calls/restart](OPERATOR_MANUAL.md#operator-selected-lp-policy).

## Reward timing and maintenance schedule

Harvest funds the fixed80/10/5/5 allocation once. The 10% is indexed equally across
activated NFTs at that receipt; claiming does not change the denominator or
another NFT's entitlement. Individual and collective LP rewards are claimed
together for the NFT. Compound/buyback reserves stay outside that claim ledger.
[Timing and worked example](ECONOMICS.md#allocation-reinvestment-and-claim-timing).

| Job | Reviewed operating policy | Confirmed evidence |
| --- | --- | --- |
| Harvest | `maintenance.harvest=true`, `harvest_interval_seconds`; permissionless manual `Vault.collectFees` is also available. Contribution/rebalance/compound paths harvest as well. | Canonical `FeesCollected`; funded allocation/reserve evidence when fees are nonzero. A valid 0/0 collection needs no allocation event. Uncollected pool fees are not claimable yet. |
| Compound | `maintenance.compound=true`, reviewed local interval/thresholds and actual minimum LP. Fresh accounting7 also requires the exact Budget pin, capability4 and `compoundReady` under policy3; all standalone compounds yield to range maintenance. Rebalance/guarded compound can reinvest the bucket's reserve; contributions only synchronize/release it into incumbent idle/NAV and deploy entrant funds. | `Compounded` or the confirmed contribution/rebalance, actual LP/backing, unchanged NFT shares for reinvested incumbent capital. New swap fees/dust may remain for a later pass. |
| Buyback/burn | Reviewed `buybacks` tasks with `token`, raw `amount` and `pool_id`; at most 32 unique input currencies. A direct fixed-ZZZ burn may use zero pool ID because no swap occurs; other inputs need an admitted route. Budget/prices/simulation/actual burn must pass. | `BoughtAndBurned`, actual reserve debit and verified ZZZ supply reduction; a reserve balance alone is not a burn. |
| Claim | Current NFT owner selects funded balances; use bounded ClaimRouter for multiple LP/royalty claims. | Actual `Claimed` payouts, reduced liabilities, preserved other NFT balances/fractions and purpose reserves. No harvest, compound or buyback is triggered by an LP claim. |
| Collective principal delivery | Historical custody4-or-earlier accounting4/5/6 only: opt-in `principal_distribution` after governance has started exit and closed all buckets. Bounded allocation and direct current-owner payouts, also while paused. No keeper initiation/closure authority. Fresh custody5 allocation/delivery is governance-only and the keeper job must remain disabled; holder reward claims are unchanged. Confirmed Ready batches have a separate default-hourly retry interval and durable first/last priority rotation so receiver deferrals cannot monopolize the transaction lane. | `PrincipalAllocated`/`PrincipalPaid`, exact ledger paid flags and pending recovery. Principal is not income or a holder reward claim. See [configuration/recovery](KEEPER_RECOVERY.md#optional-automatic-principal-delivery). |

The historical policy2 accounting4 sample polls60 seconds and schedules independent standalone
harvests every 3600 seconds (one hour). It disables standalone compounding and has
an empty buyback list. Historical profiles/example3 retain the original omitted-
field14400 second/four-hour schedule; explicit per-bucket/global intervals win. These are inactive/placeholder
choices, not qualified production settings. Choose intervals/batches from actual
revenue, decimals, gas and market depth; a common raw threshold across ETH/ZZZ is
not a common economic value. Network gas is paid by the keeper separately; it is
not taken from a holder's 80% or the collective 10% by claim logic.

For the exact JSON field, per-bucket override precedence and controlled
config/restart/health procedure, use [change the harvesting interval](OPERATOR_MANUAL.md#change-the-standalone-harvesting-interval).
Editing the sample file does not reconfigure an installed keeper. Its standalone
timer tracks successful standalone harvest receipts plus its own compound/
rebalance receipts, both with exact saved bucket/calldata and canonical Vault
collection proof on current4/5/6/7. It does not infer
harvesting from contributions, unjournaled/manual activity, submissions, NAV or
reverts. Missing optional proof preserves paid recovery and leaves this clock
unchanged. Valid zero-fee collection needs no allocation event. See
[coordination and review](KEEPER_COORDINATION.md).

An enabled harvest refreshes the chain head before its due comparison and
prepares its180-second deadline from that same clock. An hourly boundary crossed
during successful or failed maintenance reads can therefore be handled in the
same cycle; an unavailable/retreated clock cannot reuse the earlier timestamp.
Enabled compounding similarly refreshes after reserve reads before its local
interval decision, retaining `compoundReady` and all other guards. Disabled
harvest adds no harvest-clock read. [Current behavior/evidence](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/operator-behavior-followup-20261117/KEEPER_REVIEW.md).
Missing/mismatched standalone
clock proof preserves paid recovery and leaves the clock unchanged; repair
receipt metadata rather than editing a journal. [Scoped audit](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/harvesting-audit-20261106/VERIFICATION.md)
does not qualify a running service or exact hourly execution.

One submitted transaction uses the serial nonce/receipt path per cycle. LP and
royalty conversions retain their existing three-way turn with maintenance.
Within cycles reaching maintenance, buyback priority alternates with LP/metadata
work, and buyback currencies rotate, so persistent rebalances or a funded first
currency cannot monopolize every opportunity. Optional validated journal fields
`buyback_priority`/`buyback_cursor` are retained on restart; old journals without
them default safely. Do not add, reset or edit them manually. This gives eligible
work opportunities, not a wall-clock execution SLA: pending receipts, pause,
preparation, insufficient reserves, simulation/price/fee/gas guards still defer it.

Monitor successful harvest/compound/burn receipts, outstanding reserve amounts,
deferred/error logs and receipt age. A persistent backlog needs reviewed task
sizing/route/prices/gas repair, not a reserve sweep or automatic loss-cap increase.
Stop/review/restart through the recovery procedure with journals intact; changing
source/config here does not roll out to an installed service. Before production,
qualify actual batch economics, schedule latency and recovery with these jobs on.

Price-dependent range/rebalance/compound RPC failures log `maintenance_deferred`
and degrade health. After bucket identity/status are authenticated, a due,
enabled fee-only harvest may still use its own unchanged simulation, gas, code,
nonce and lifecycle checks, with a fresh deadline after a slow failure. It does
not move principal or waive a price guard for maintenance. Malformed configuration
or ABI values still skip the bucket; invalid identity, pause/canonical locks and
disabled/not-due harvesting never enter this path. A saved pending intent stops
further work immediately, including conversion-error handlers; recover that exact
intent before another action. See [review/evidence](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/reward-resilience-20261026/REVIEW.md).

## Maintenance and range policy

The keeper discovers shared custody buckets, not one job per NFT. Fresh3 raw
checks target240 seconds, including cooldown; clock, same-side 85% price-distance
condition, sampled readiness, fresh prices, custody, financial and gas checks
remain separate. The operator deliberately chooses main width/mode; leave
automatic width selection disabled for this policy. [Range procedure](RANGE_POLICY_UPDATES.md).

### Recorded rebalance confirmation

Fresh confirmation3 uses 600 seconds of sampled confirmation and a strict 300 second
maximum confirmed gap, configured with an actual review hash; constructor gap 0
stops ordinary readiness. Raw checks continue every 240 seconds during cooldown,
while paid ordinary enrollment begins only near its final duration+gap. Known
recovery/foreign resets retain priority. A gap below the source cadence is
reported incompatible; exceeding the on-chain gap restarts evidence.

Readiness creates one durable 60–300 second jitter, excluding that bucket’s prior
chosen delay. Samples continue during that wait and readiness is rechecked before
submission. Deliberate width/mode/active geometry changes bypass sampled threshold
confirmation but retain hard cooldown, healthy price/tick and financial guards.
The fresh `observed_adjustment_v3` namespace does not adopt historical
`observed_rebalance_v1` or `outside_rebalance_v2` schedules. This is sampled
evidence, not uninterrupted history or a private-ordering guarantee.

Startup with an existing candidate, a confirmation/
raw-eligibility read or clock fault, an observed pause, or an interrupted/failed
related observation/rebalance requires a receipt-backed `resetObservation(bucket)`
before extending old evidence. Durable `confirmation_reset_v1` markers survive
restart and clear only after the exact successful canonical reset receipt;
failed/ambiguous resets retain normal retry/nonce recovery. Reset-only binding
checks avoid price reads and the source permits reset during ordinary pause.
An existing signer receipt checkpoint is checked before ordinary work even
when no transaction is pending. A failed canonical checkpoint/head read now
invalidates known fresh confirmation windows before retry; recovery must
clear/reobserve rather than reuse their old jitter/readiness. An original
saved intent retains pending-first recovery and adds no global reset work.

Relevant raw group/pool faults mark that bucket; an initial global
lifecycle/authority/head fault marks only known fresh windows.
Unrelated router metadata, compound reserve, gas-estimate, health or harvest
errors degrade their work but do not erase a healthy confirmation window.

`confirmation_clear_v1` retains the successful canonical clear receipt. Repeated
read failure in that same cleared episode waits for a healthy reread without
paying for repeated resets. Any foreign/nonempty candidate while the clear
acknowledgement remains forces another clear, including after a healthy empty
read. A new observation intent atomically
invalidates the acknowledgement with pending persistence. No cached empty-state
receipt authorizes readiness. Failed related on-chain receipts atomically queue
their reset with fee/nonce recovery; unrelated failed receipts do not.
Incident resets discard only that bucket's fresh jitter. The jitter identity
includes the condition and window's firstSeen, while normal lastSeen renewals do
not redraw it; a newly completed window cannot reuse an old expired delay.
Unknown hidden movements or pause/unpause between observations are not proven.
Hourly harvest and saved-receipt recovery remain independent. [Verification](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/practical-improvements-20261028/VERIFICATION.md).

Fresh policy3 accounting7 standalone compounding requires Budget capability4:
`now >= max(lastCompound,lastRebalance) + compoundInterval(poolId)`, plus
no eligible rebalance and no available preapproved adaptive-range selection.
The rule includes no-swap compounds and the first compound after LP creation.
Rebalance eligibility ignores `lastCompound`, preserving range priority. The
independent hourly harvest schedule, funded claims and guarded user contributions
are unaffected; contributions release designated reserves into incumbent idle/NAV
but never use them to satisfy the entrant's LP floor. Configure reviewed idle
compounding thresholds to pick up useful residuals without new fees.

Every due accounting7 compound job, even reserve-only, authenticates
`idle_compounding_budget`, `code_hashes.idle_compounding_budget`, its Vault binding,
capability4 and `compoundReady`. Current source also waits at the 85% main threshold,
outside its physical range or pending width/mode/active geometry change, including before
the rebalance cooldown expires. An upgrade of a policy2/LP-routing0 worker needs
the reviewed physical reader/module runtime pins too; no inferred fallback.
Due harvest remains independent. See [coordination and report](KEEPER_COORDINATION.md).
Explicit historical accounting4 policy1 uses
helper2; historical accounting1/2/3/helper1 settings retain
their explicit old meaning. Helper readiness is not a substitute for keeper
authorization, pause/lifecycle, simulation, fee or execution guards. If a
preapproved adaptive action is available but local range scheduling is disabled,
compound can wait indefinitely: review/enable that job or deliberately adjust
the approved policy, rather than bypassing it. No running config/service changes
follow from these source instructions.

Enable LP/royalty conversion, idle-only compounding, buyback and metadata watching
only under their reviewed configs/bindings/budgets. They are separate jobs;
harvesting, conversion and payout are different accounting actions. Native ETH
fees need no conversion. ZZZ conversion at default 1% requires a cheaper qualified
route than the existing integration target's dated effective fee. Unconverted balances stay
backed; failure is not permission to widen a caller floor. Noncanonical converter
or route Boolean flags are errors/deferred work, not legitimate disabled controls;
valid0remains off. Preserve degraded telemetry while independent upkeep continues. Do not schedule creator
inbox, remote reward/ACK or bridge jobs: those current modules are removed.

## Optional metadata notifications

The watcher defaults disabled. Historical omission or
`metadata_refresh.lifecycle_version:0` retains the original confirmed reveal,
valuation-availability and evolution record. Explicit lifecycle2 additionally
records the price-free renderer `metadataLifecycleFingerprint(id)`, so unchanged
artwork can still notify a changed preparation/exit/allocation/payment state.
Neither profile streams numeric NAV. Fingerprints exclude read block/time and
price values; the metadata snapshot timestamp is not source-price freshness.

For lifecycle2, review these nested `metadata_refresh` inputs before constructing
the keeper; there is no in-process configuration reload:

| Field | Required value / verification |
| --- | --- |
| `enabled` | Explicit `true` only after source/configuration/operating review. Default remains `false`. |
| `lifecycle_version` | Exact integer `2`, with keeper `accounting_version:7`; omission/zero does not probe or infer it. |
| `nft` | Exact reviewed NFT. At the confirmed scan block verify controller/module/Vault/chain/seal and ordinal limits as before. |
| `renderer` | Exact `NFT.metadataRenderer()` address. Its `access()` must match the controller and `METADATA_LIFECYCLE_VERSION()` must return exactly2. |
| `renderer_code_hash` | Actual independently reviewed nonzero runtime Keccak, checked at the same confirmed scan/receipt block. Do not substitute an old renderer or a source hash. |
| Existing scan/age limits | Keep reviewed `maximum_count`, `max_per_cycle`, `max_refresh_batch` and `maximum_observation_age_blocks`; existing bounds and transaction budgets remain. |

The renderer delegates only read-only lifecycle work to its Access-bound
NFTCanonical lens. That lens's ETH/ZZZ values are original assigned principal,
not remaining payable funds. NFT JSON distinguishes pending allocation, pending
readiness, payable and already-paid principal. LP exited keeps Activated art;
never-activated Dormant NFTs remain Dormant but show permanent activation closure.
Neither image, tier nor notification authorizes economic work.

Lifecycle2 identity includes the renderer and exact runtime pin. Existing legacy
metadata identities cannot be relabelled as2, and an enabled version2 job cannot
silently downgrade to omission/zero. Preserve original journals and resolve
pending work under its original reviewed configuration; no automatic checkpoint
migration or adoption is provided. Disabling a version2 watcher may inherit its
original persisted identity solely to reconcile its pending notification; it
does not enable another scan. Restore/review configuration instead of deleting
state to evade an identity mismatch.

Both profiles use the existing simulated/budgeted serial transaction/receipt
path. Up to50 inclusive **mint ordinals** per range notification, not hashed token
IDs. The durable notified baseline advances only after matching canonical receipt
checks and a reread of execution state. Ordinary strategy pause does not block
metadata notifications; keeper canonical lifecycle locks still stop new jobs.
Permissionless manual NFT event-only refresh is a separate path and moves no LP.
At1,000 NFTs/50per scan at least20 passes plus receipt/priority/budget delays are
needed. ERC-4906 is a notification, not OpenSea acknowledgement or a refresh SLA.
No LP action is needed to repair metadata, and no service/endpoint is enabled here.
[Metadata/hosting](NFT_METADATA.md), [manual recovery](OPERATOR_MANUAL.md#metadata-lifecycle-and-marketplace-recovery),
[artwork publication](ARTWORK_PUBLICATION.md). Actual supported-chain ingestion,
asset retrieval, marketplace cache and host/restart qualification remain open.

## Stop, recovery and restart

The heartbeat now includes `configuration_sha256`, a hash of the exact loaded
configuration. `keeper.ops health` requires the same hash, not merely chain and
sender. Old/missing/malformed or mismatched artifacts return `configuration_mismatch`.
Deploy matching writer/checker together only through an authorized rollout and
require a fresh matching cycle after a reviewed config change. Never patch the
hash, edit/reset a journal or assume this digest authenticates the host/provider.
There is no in-process config reload: finalize config before constructing Keeper.


Stop new signing and preserve journal/lock/health/config/receipt evidence before
repair or host migration. Resolve saved transaction hashes and nonce/fee reviews;
do not delete pending intents, repeat approvals, auto-resend ambiguous broadcasts
or reset budgets. Reconcile chain state and original receipts before restart.
Keeper downtime does not erase LP or accrued rights; it can leave out-of-range
inventory unproductive until safe upkeep succeeds. Gas/market loss remains possible.

Guardian pause/mint-only pause/pool disable affect different paths. Paused local
parking retains principal inside the Vault. Governance can instead start an
irreversible collective exit: close all fixed ETH/ZZZ buckets without swaps,
allocate actual returned principal by frozen NFT shares, then distribute it in
bounded batches to current owners. Rejecting recipients retain an owner-only
fallback claim. No external-custody address exit, bridge or generic sweep exists.
Pending compound joins principal; earned LP/royalty claims and designated buyback
reserves remain separate. NFTs transfer and retain future royalty eligibility.
`lp_exit_started` prevents all new LP/mint work even after unpause. Confirmed
pending transaction recovery still runs; previously earned conversions and
configured buybacks may continue. Fresh custody5 allocation/direct delivery
is governance-only; keeper principal_distribution must remain disabled. Its
historical custody4 implementation remains separate. The keeper never initiates
exit or closes buckets. No service was enabled here. See
[delivery configuration](KEEPER_RECOVERY.md#optional-automatic-principal-delivery).
[Containment and exact management procedures](OPERATOR_MANUAL.md).

The old staging heartbeat is paused, not continuous monitoring evidence. Existing
Anvil/services/journals and historical profiles must remain unchanged unless a
specific operating change is authorized. Rehearse off-host restore, alerts and
current target-chain runtime/provider/gas before production approval.

Current paid-revert reporting uses `confirmed_reverts`,
`active_revert_cooldowns` and `next_revert_retry_after`; matching writer/checker
deployment is required. An active existing action cooldown reports
`revert_cooldown` even after restart or an unrelated successful harvest. Other
eligible work and existing loop backoff continue unchanged. Its expiry permits
a retry, not a claim that execution/market conditions recovered. Unknown markers
or chain time cannot report healthy. See the
[recovery procedure](KEEPER_RECOVERY.md#logs-health-and-fallback) and
[scoped evidence](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/manipulation-hardening-20261027/VERIFICATION.md).
