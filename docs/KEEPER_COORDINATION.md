# Keeper coordination and operation review

This describes the fresh [accounting7 / maintenance3 / portfolio2](POSITION_V7.md)
source candidate. Normal gates, scoped offline checks and local actual-v4-core
integration pass within their [recorded scope](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/residual-operations-20261031/VERIFICATION.md);
actual operating/dependency qualification remains open. It does not upgrade installed services,
old deployments or journals. Read the
[operator manual](OPERATOR_MANUAL.md) before changing an operating service.

## Distinguish a skipped operation from a blocked keeper

The [RC1 cold checks](ROBINHOOD_GAS.md#rc1-contribution-and-maintenance-budgets)
show two independent reasons to wait. Compound readiness can fail at a
moved price while fee collection succeeds. Conversion can fit the gas
ceiling while exceeding the [cost fraction](OPERATOR_MANUAL.md#check-whether-an-lp-conversion-pays-for-gas).
Verify the specific reason, funded amounts and pending intent before
changing a schedule. Neither case warrants a journal reset or a forced swap.

## Compounding and rebalancing have different jobs

Compounding adds the bucket's attributed idle and designated 5% compound reserve
to its existing main LP range. It does not replace the range, alter a residual or
reset the rebalance clock. It may need an ETH/ZZZ swap. Rebalancing closes the
old main and any residual, then atomically rebuilds the selected one/two-leg
portfolio. Both physical positions and attributed idle back the same NFT shares.
Compound swaps spend only the
idle/reserve budget, but a swap in the same pool can also reprice the incumbent
LP and change its NAV. Keeping its LP token does not eliminate market risk.

The ordinary keeper waits to compound whenever the main crosses the 85% physical
price-distance threshold, is outside its physical tick range, or an operator
width/mode/active residual-geometry change is pending. This applies during
the 12-hour rebalance cooldown too. It reads actual main/residual identity,
Vault custody, ticks, token amounts, desired/applied revisions, helper graph,
pool state and pending flag at one canonical block; an unknown or
contradictory result is unavailable, not an assumed in-range position.

This is a keeper scheduling policy. The contract's `compoundReady` decision,
separate compound interval, financial limits and full transaction simulation
still apply. The keeper cannot override the contract when it blocks compounding
after a raw rebalance need, including reference disagreement. An authorized key
running different code can ignore the additional Python wait rule; it cannot
ignore the existing contract checks. Price can move after the final service
check and before transaction inclusion. No new on-chain in-range guarantee is claimed.
On17November the user explicitly retained this extra wait in keeper software;
adding an on-chain restriction is not a pending requirement.

Waiting, or an unavailable compound observation, must not stop an independently
due fee harvest. It also does not enable idle-only scheduling automatically.

When a live worker sees a return inside the trigger threshold, opposite-side or
required independent-reference disagreement, it checks any
tracked ordinary confirmation window at that same block hash. A proved nonempty
old window goes through the existing reset/acknowledgement path; it cannot be
reused if price returns before the next official sample. Empty/manual windows
do not cause repeated paid clears. Missing compound-reader configuration alone
must not invalidate a healthy rebalance window. The report only reads this state.

A deliberate configuration repair skips threshold interpolation, so an old
centre outside physical bounds cannot prevent that manual repair path. Its
threshold-side diagnostics are unavailable rather than guessed zero; healthy
on-chain price/tick and execution guards remain.

## Confirmation, cooldown and durable delay

The source evaluates the 85% actual centre-to-main-boundary ZZZ-in-ETH price
condition during cooldown too. Ordinary samples require physical/reference
thresholds on the same side. Initial policy is 600 seconds of sampled evidence,
240 second checks and a strict 300 second maximum confirmed gap. A known maturity
or cooldown boundary may schedule an earlier read. Eligibility still requires
the full initial 43,200 second hard execution interval.

**Observation gas.** A sample is usable through `lastSeen + maximumGap`.
Before maturity the keeper waits if the current sample reaches that deadline.
After maturity it also waits if the current sample reaches a future cooldown
unlock. Otherwise it keeps the ordinary renewal cadence. With unchanged state
a late inclusion past expiry restarts the sample instead of using the mature
branch. Waiting is never a guarantee of inclusion. An estimate must survive
the [pinned review](OPERATOR_MANUAL.md#check-observation-gas-across-a-timing-boundary).
No extra gas, headroom exception, intent or nonce reservation is created by a wait.

**If a deadline passes during the cycle**, the unsigned V12 scheduler can
wake in one second for a missed check. It compares each bucket's last
scheduling decision with the earliest check or jitter deadline. The hint is
in memory only, limited to once per bucket and deadline. It creates no sample
and never overrides pending recovery, a failed cycle or an attempted job's
retry. [Scheduler controls](KEEPER_REHEARSALS.md#check-a-deadline-during-other-keeper-work).

The service keeps raw checks during cooldown but opens paid ordinary observations
only at `earliestCooldown - duration - maximumGap`: initially the final 15 minutes.
Already-due candidates enroll immediately. Foreign records, acknowledgements,
fault resets and pending intents retain their original priority. The service does
not silently delete an earlier record; its next confirmed observation naturally
restarts stale evidence. It does not keep waking on an intentionally dormant
early maturity deadline. Clock/configuration changes recompute enrollment.

Readiness starts one durable OS-random60–300 second delay, different from that
bucket's preceding chosen delay; routine renewal does not redraw it. Returns,
side/policy/physical identity changes and relevant faults clear the candidate and
its delay through canonical reset/recovery. Samples continue through the wait.
Known renewal/reset deadlines follow pending recovery and precede optional jobs.
One serial nonce lane and actual inclusion latency can still miss300 seconds;
there is no uninterrupted-price or timing guarantee.

The fresh journal namespace is `observed_adjustment_v3`; historical namespaces
retain their own profiles. No automatic journal migration or pending deletion is
provided. A fresh source/capability deployment requires separately reviewed
configuration and recovery identity, not relabeling an old Anvil or live service.

The outer loop honors the earliest saved maturity/cooldown/jitter deadline,
subtracting elapsed work from a recent head using a local monotonic estimate.
That estimate never grants readiness. Pending/global-error polling stays intact;
known clear-only resets no longer wait for unrelated router metadata. See the
[audit](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/confirmation-audit-20261104/REVIEW.md) and the maintained
[configuration/rollout procedure](OPERATOR_MANUAL.md#configure-rebalance-confirmation).
No running service or journal was updated.

## Current due-clock decisions

The worker refreshes the chain head after reserve reads and before checking
the local compound interval. It also refreshes the head before deciding whether
an enabled standalone harvest is due, after successful or failed price-dependent
maintenance. A one-hour boundary crossed during those reads can therefore be
handled in the same cycle, rather than deferred by its earlier timestamp.
The prepared deadline uses that current chain time; an unavailable or retreated
clock never falls back to the earlier timestamp.

This adds a small head read for an enabled not-yet-due harvest and enabled
compound decision. Disabled harvesting adds no harvest-clock read. Existing
intervals, `compoundReady`, range/threshold policy, budgets and the final submit
checks stay; pending recovery still precedes new work. The change does not
advance a successful-harvest clock, reserve a nonce or guarantee hourly inclusion.
See the [behavior/evidence](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/operator-behavior-followup-20261117/KEEPER_REVIEW.md).

## What idle means

`Position.idle0/idle1` is ETH/ZZZ attributed to the shared bucket and its NFT
shares, but outside the Uniswap LP. It can include placement leftovers and
designated compound released during an activation/top-up checkpoint. For example,
a bucket with $9,900 of LP and $100 of attributed idle has $10,000 of attributed
value; the $100 outside the LP earns no swap fees. This is an illustration, not
a live price or balance.

Idle is not claimable fees, buyback money, royalty balances or accidental tokens.
It stays in NAV and is reinvested by guarded compounding/rebalancing, or included
in a terminal holder return. No operator sweep is authorized.

Waiting to compound can let idle accumulate. The separate 5% whole-bucket idle
ceiling may then block a contribution even if that entrant could add enough LP.
The remedy is to inspect/reinvest through an eligible operation or follow the
documented governance incident procedure; never use entrant funds to deploy old
idle or silently bypass the rebalance cooldown. See
[ownership, thresholds and recovery](IDLE_AND_DUST.md).

## Distinguish a new reserve from a failed compound

A successful compound can collect twice. Fees earned during the balancing
swap can fund the next cycle. [Match both collections in order](OPERATOR_MANUAL.md#explain-a-nonzero-reserve-after-compounding)
and recover the original receipt before deciding the next action. Multiple
events in one transaction do not authorize a second compound.

## Harvest clocks follow proved collection

Standalone harvesting remains hourly by default for accounting7. Harvesting
collects actual LP fees from both live legs and applies the allocation/dust rules; it does
not itself convert rewards, compound, buy back, burn or pay a holder claim.

The worker can also collect fees inside a successful compound/rebalance. For
accounting4/5/6/7, standalone and internal collection share the same clock proof.
When recovering its own saved transaction, it advances that bucket's harvest clock
only after the canonical successful receipt proves a matching `FeesCollected`
event from the actual Vault. The saved action, calldata bucket and event's
inclusion identity must agree. A valid zero-fee collection also counts as a
completed check. Use the receipt block time, never submission time or NAV changes.

This clock update shares the existing atomic nonce/spend/receipt journal save.
Reverts, pending or ambiguous transactions cannot advance it. Missing or malformed
optional event evidence leaves the harvest clock unchanged and produces a safe
diagnostic; it must not strand an otherwise verified paid transaction or cause
a resend. Manual transactions made outside the worker journal are not silently
adopted. A redundant later harvest is safer than guessing that one occurred.

A restored standalone key must identify the same bucket as the exact
`collectFees(uint256,uint256)` calldata and Vault event; the correct paid receipt
alone does not authenticate a different bucket label. Unproved standalone
metadata cannot advance that clock, while canonical gas/nonce/receipt recovery
still completes. Historical accounting1/2/3 behavior stays explicit.

The due standalone operation reads a fresh head AFTER other maintenance work to
prepare its180-second deadline, including when those earlier reads succeeded
slowly. Failure of that read defers collection instead of sending an old deadline.
Skipped/not-due harvests add no such head read. A further delay before inclusion
can still expire the call; recover pending work, never automatically resend it.
See the [harvesting audit](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/harvesting-audit-20261106/REVIEW.md).

## RC1 interruption and clock checks

The [recovery matrix](../evidence/popl-offline-20261231/VAULT_RC_STRESS.json)
interrupted each save immediately before and immediately after replacing
the synthetic journal. Reopening kept the outstanding intent or the
settled record, respectively. All four stale writers refused a second
settlement. Each case charged gas once and advanced the nonce once.
A later change to the recorded block hash stopped the keeper.

| Interruption | After canonical recovery |
| --- | --- |
| Prior block changed during a pending rebalance | A paid revert required reset and retry delay. Neither success clock advanced. |
| Confirmations dropped from 12 to 11 | Waited. A verified successful rebalance and matching collection advanced both clocks. |
| Conflicting fee information during compounding | Waited. Corrected receipt data proved the compound, but duplicate collection evidence could not advance harvest. |
| Transaction read unavailable during harvest | Waited. A removed event could not advance harvest. |

A deferred reset request held in memory can disappear on restart. The
first confirmed observation read independently protects the old window.
[The separate restart check](../rehearsal/popl-offline/rc_observation_restart.py)
rejected a mature record, discarded the old timer, recovered a pending
reset and waited through an unavailable read until the empty state was
confirmed. Retained jitter history does not authorize execution.
The earlier reset receipt and a later zero read are separate checks.
Use [the operator sequence](OPERATOR_MANUAL.md#resume-after-an-interrupted-observation)
before returning to ordinary maintenance.

## V12 read-only exception

For mint3 and Policy2 follow [the separate V12 instructions](OPERATOR_MANUAL.md#inspect-v12-keeper-decisions).
This path requires a new unused state path and refuses simulation. A missing
journal prevents a local timing decision. The journal and simulation examples
below apply only to matching earlier operating releases.

## Read-only operation review

Use the actual reviewed keeper configuration and one to four explicit bucket IDs:

```bash
python3 -m keeper.ops --config /path/to/reviewed-keeper.json review --bucket 123
python3 -m keeper.ops --config /path/to/reviewed-keeper.json review --bucket 123 --simulate
```

Replace `123` with an observed bucket ID, not an NFT ID. The example configurations
remain unconfigured; filling a field or obtaining a report is not release approval.

The report covers profile4/policy2 and fresh profile6/policy3 rebalance, compound
and standalone harvest. Fresh output shows actual physical legs, aggregate
amounts and desired/applied mode; secondary ID0 does not imply disabled mode. It separates
not-needed work, timing waits, known blockers, unavailable evidence and missing
configuration. Other operation families are explicitly unsupported. Read the
individual checks: `ok: true` and exit code zero mean the report was produced,
not that an operation is ready or authorized. A timing lower bound is not a
promised execution time, and a
missing local scheduling record is not a fabricated future jitter deadline.

Each rebalance, compound and harvest row includes `checks.local_retry`: the
exact action key, available journal status, normalized Unix `retry_after`,
remaining seconds and `waiting`/`elapsed`/`not_recorded`/`unavailable` state.
A future matching local retry record for enabled, active work yields `not_due` with
`confirmed_revert_retry` before simulation. Pending recovery, lifecycle and
worker-authority blockers retain priority; disabled/inactive work keeps its
earlier `unconfigured`/`not_needed` classification. Missing journal data is null and
unavailable, never a guessed zero or approval to resend. This is validated local
scheduling evidence, not a newly proved historical receipt or execution promise.
Wait/review again, restore/reconcile missing original state through the recovery
procedure, and never delete retry/pending records to force a green result. The
report adds no RPC call, journal write or transaction authority.

Harvest custody diagnostics read `LiquidityManager.ticks(lpId)`
for the main and any residual. Each stored range must have canonical signed tick
bounds/order/spacing and match the PositionManager's packed identity. Manager
forwards these ticks through its child to that same PosM record: the getters
are consistency checks, not independent stored ledgers. The report explicitly
returns `geometry_sources_independent:false`. Returned
`main_ticks` and per-leg ticks describe stored geometry, not whether it is active.
No spot/USD/quote read is needed by this proof: out-of-range or filled legs remain
harvestable and price outages can leave harvesting available. Missing or
contradictory geometry yields `harvest_custody_unavailable`, never a guessed valid
position. Check the exact pinned Manager/PosM association/provider response;
do not rewrite records or disable checks. Report profile metadata includes
`protocol_policy_version` (1 for source6; historical0 remains explicit).

Rows use `not_needed`, `not_due`, `blocked`, `unavailable`, `unconfigured`,
`observed_eligible`, `simulated` or `unsupported`. `observed_eligible` and `simulated`
cover evaluated views or a discarded simulation, not complete worker readiness.
Times are Unix seconds; loss settings are basis points. Reserve thresholds keep
each currency's raw units, and network costs use wei. Never add ETH and ZZZ raw
units or treat an unavailable margin as zero.

Optional simulation uses only the fixed typed calls for those operations at the
reported snapshot. It does not sign, submit, recover a transaction, create a
journal, draw jitter, reset a confirmation window or change a worker schedule.
Simulation success is not inclusion, paid gas, complete service readiness or
production approval. An opaque RPC revert remains unclassified; a report must
not invent an exact slippage inequality from a generic error.

## Understand the financial checks

- **Swap:** did ETH-to-ZZZ or ZZZ-to-ETH return enough output under the reviewed
  route, known fee, additional-loss and caller limits?
- **Before adding LP:** did the ETH+ZZZ amount retain enough value after balancing?
  This can overlap a swap check at unchanged prices, but not under every rounding,
  price-timing or emergency case.
- **Contribution:** did this entrant actually add enough new LP? At the default
  3% ceiling, a conservatively valued $100 input needs at least $97 of new LP.
  Existing LP/idle cannot satisfy that floor.
- **Maintenance:** did LP plus attributed idle retain enough starting value,
  including released compound? Its default ceiling is 3%; it is separate from
  the contribution check and the 5% idle ceiling.

- **Hybrid utilization:** after an ordinary hybrid replacement, does main value
  reach the configured main floor(default60%) and residual stay within its
  complementary ceiling(default40%) of retained principal at the same starting
  price vector? These are separate from the idle and loss ceilings and are not
  continuous market-allocation requirements.

These limits are ceilings, not targeted losses. Actual settings and stronger
caller/venue limits apply; network gas is separate. No financial check was removed
or widened by this keeper work. Missing actual prices or post-execution deltas
leave a margin unavailable, rather than calculated from a guessed price.

## Identity faults and confirmed telemetry

Fresh source6 confirmation health requires the exact stored maintenance Policy1
record: domain/version, configured policy address, idle bound0–4000bps, nonzero
uint64 revision and its recomputed scoped fingerprint. Missing or contradictory
evidence reports `confirmation_observation_maintenance_policy_invalid`; it does
not become healthy because the outer observation otherwise matches. Enabled
confirmation/quality checks also reject malformed nested configuration objects.
This checks stored consistency, not current chain truth or keeper attestation.

The operation report requires an available governed idle ceiling before marking
a principal operation eligible or simulating it. A transient read failure reports
`maintenance_idle_policy_unavailable`; independent harvest remains separate.
Collect fresh valid evidence under the matching reviewed configuration/source;
never fill unknown values, rewrite a journal or bypass the policy to make a
diagnostic green. The diagnostic cannot pause/repair or submit transactions.

Missing/mismatched pool occupancy or contradictory active/parked LP identity now
requires a durable reset for that bucket's confirmation/jitter. Unrelated share
inventory faults do not become evidence of price-condition failure. Pending
recovery stays first; saved clear acknowledgements prevent repeated paid clears.
Do not delete schedules/journals to recover. Terminal stop creates no new
ordinary confirmation work for these identity faults.

Fresh snapshots bind the separately deployed Budget/Balancer/Policy/Confirmation
to the sealed controller's fixed parent modules, and the typed physical executor
and arithmetic child to exact parents/dependencies. `portfolioFingerprint`
excludes changing liquidity; `executionPortfolioFingerprint` includes it for
custody manifests. Fresh7 shared observations now independently recompute
each leg's principal and both exact hashes from already captured sqrt/ticks/
PosM L, while requiring residual containment. One extra same-block structural
getter per bucket verifies the execution hash; contribution review reuses it.
No market/feed request is added and fee-only harvest remains separate. Source
hashes are not remote attestation. See the [lifecycle audit](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/residual-lifecycle-20261106/REVIEW.md).

Execution telemetry additionally rechecks the final latest head, depth,
chronology, canonical anchor and freshness before publishing `last_confirmed`.
Failure retains old evidence as unavailable and cannot advance healthy time.
The successful observation adds one logical latest-header read; adapter chain
checks/retries and actual provider latency still need qualification. These
diagnostic changes do not add transaction authority or guarantee strict cadence.

## Late ordinary-LP review

The [moving-market audit](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/moving-market-flows-20261106/REVIEW.md)
adds one late full rebalance/compound simulation with the captured gas/gasPrice
envelope and exact void return. Original calldata, minL and deadline are retained.
Final service/lifecycle readiness, nonce/funding and stop checks remain; the
final head/deadline/current-day/retry proof follows the slow reads, before durable
intent. Nothing new can bypass pending recovery or automatically force execution.
Earlier and final tests are separately scoped; no running worker was updated.
The [manual](OPERATOR_MANUAL.md#both-moving-market-flows-and-overlapping-controls)
lists diagnostic reasons and distinguishes guarded same-main from full replacement.

## Rollout and recovery

Install matching reviewed source through the controlled service procedure, then
restart while preserving the existing journal, pending transaction and fee/nonce
history. A local source publication does not perform that rollout. Do not clear
state to make a report or health check pass. Verify real timing, logs and paid
receipts on the qualified deployment. Use the existing
[recovery runbook](KEEPER_RECOVERY.md) for contradictions and pending recovery.
