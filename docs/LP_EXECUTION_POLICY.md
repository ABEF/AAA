# LP execution and operator-selected maintenance

[Actual-market follow-up](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/market-route-qualification-20261120/REVIEW.md)
qualifies no complete route. Low fees, raw active L or positive v3 quotes do not
admit an unsupported venue or replace complete native-v4 operation proof.

The [1, 5 and 40 ETH rebalance screen](POOL_SELECTION.md#rebalance-depth-at-1-5-and-40-eth)
found no qualifying alternate among 46 static hookless candidates below the
modeled 200 bps venue fee ceiling. At the pinned block only one active
alternative aligned with the research mark, and its capacity was insufficient
even for the 1 ETH case. Keep venue admission and production selection open.

## Reference and venue overlap

The fresh explicit execution-price1/LP-routing3 graph permits a reviewed external
reference as a swap venue, using captured valuation and exact quoted full-state
proof before settlement. It does not change the85% trigger,600-second sampled
window, strict300-second gap,240-second service checks,60–300-second jitter,
12-hour cooldown, main/residual rules or financial limits. Reference and same-
core principal destination remain distinct. [Design](REFERENCE_SWAP_EXECUTION.md).
The [current manual fix](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/manual-reference-swap-fix-20261115/REVIEW.md)
also covers paused forced C/D when bit2 or bit4 is retained. Budget captures
through fixed Pricing before any manual fingerprint/harvest/unwind; Manager
quotes and proves the exact supplied pool/direction/amount, then validates live
sources and callbacks through settlement and final LP checks. It never chooses
another trade or lowers a caller floor. The earlier `da24f65` manual rejection
and gas measurements retain their [historical scope](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/manual-recovery-rehearsal-20261115/REVIEW.md).

The selected [accounting7 / portfolio2](POSITION_V7.md) candidate uses mint3,
canonical V12, ProtocolPolicy2, execution-price1 and LP-routing3. Earlier
accounting6 and mint2 / canonical V10 checks retain their original scope.
**Undeployed; production NOT APPROVED.** Normal size/runtime gates, scoped offline
checks and local actual-v4-core integration pass within their
[recorded scope](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/residual-operations-20261031/VERIFICATION.md).
Live dependency, target-chain operations and independent review remain open.
[Implementation plan](OPERATOR_MANUAL.md#portfolio-management-controls)
and [sole Todo](../TODO.md#task-passive-inventory) own scope/status. Historical
[LP1 routing evidence](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/atomic-routing-20261028/VERIFICATION.md) and
[policy2 timing evidence](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/maintenance-policy-20261027/VERIFICATION.md)
retain their original source scope; they do not independently verify later
portfolio/accounting/reference-execution changes.

## Current behavior and requested direction

| Topic | Fresh source behavior |
| --- | --- |
| Contribution pool | One admitted native ETH/fixed-ZZZ destination at a time. Many PoPL NFTs own independent shares of the same bucket. |
| Physical positions | Default one main. Optional main plus at most one residual, both Vault-owned and in the same pool. No third leg or unbounded position accumulation. |
| Range | Governance selects the width, normally ±25%/±50% in ZZZ price in ETH. Leave automatic width selection disabled. |
| Ordinary trigger |85% of actual centre-to-main-boundary price distance on the same physical/reference side, with sampled confirmation and hard cooldown. |
| Operator changes | Deliberate width, mode or active residual-geometry changes apply at a guarded replacement after cooldown, including while the old main remains active. |
| Contributions | Balance/deploy only entrant funds into existing main ticks; preserve incumbent main/residual NAV, fee rights, centre and rebalance clock. |
| Harvest | Independent hourly service schedule; actual receipts allocate 80/10/5/5 without swaps. |
| Same-main consolidation | Paused governance closes only residual/reinvests attributed idle into unchanged main; guarded auto route or explicit force; no keeper timer. Atomically OFF; independent range change remains pending. |
| Compound | Separate interval; reinvest attributed idle/designated reserve in the existing main. Service waits at the adjustment threshold or a pending configuration change. |
| Limits | Default contribution 3%, conversion 1%, maintenance 3%; each governed maximum 10%, separate gas and stronger caller/venue floors. |

Guarded manual same-main consolidation now uses active-aware route candidates
for the preserved bounds, including the quote's projected target tick. Normal
full replacement already used this solver; ordinary growth/compound and explicit
force keep their existing paths. See the [input/control audit](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/moving-market-flows-20261106/INPUT_MATRIX.md).

## Requested rebalance confirmation buffer

Fresh `REBALANCE_CONFIRMATION_VERSION()==3` distinguishes the market condition,
elapsed execution cooldown and sampled readiness. The selected configuration is
**600 seconds confirmation, 240 second source checks, strict 300 second maximum
confirmed-observation gap, then durable 60–300 second service jitter**.
The initial pool cooldown remains 43,200 seconds (12 hours), a hard execution minimum.
Raw checks continue during cooldown. To avoid paying for samples throughout a
long wait, the fresh service enrolls ordinary on-chain observations only from
`earliestCooldown - duration - maximumGap` (initially the last 15 minutes).
An already-due candidate starts immediately. Pending recovery, foreign-record
clears and fault resets retain priority before that boundary. It does not erase
an existing record: the next observation naturally restarts a stale window.
Early readings are not credited as continuous confirmation. Construction still
starts with gap0: the sampled market-triggered path is stopped until reviewed
governance configuration. Deliberate mode/range geometry changes retain their
separate raw/cooldown-gated exception; use actual pause/permission/operation
controls to stop all ordinary execution.

The trigger is 85% of the actual price distance from the recorded centre to the
corresponding main boundary. It is not an 85% price change or a tick/square-root
fraction. Ideal unrounded ±50% bounds trigger at ±42.5%; ±25% at ±21.25%.
Actual outward-rounded physical bounds and conservative integer interpolation
are authoritative. The main can still be active at this threshold. A 1% movement
or imperfect centring is insufficient; legacy `triggerBps` is not this new setting.

`Strategy.rebalanceCondition(bucket)` and helper `condition(bucket)` can expose a
candidate during cooldown. `needsRebalance(bucket)` additionally requires the
hard interval; `rebalanceReady`/helper `ready` require both elapsed cooldown and
fresh mature samples. Manual width/mode/active residual-geometry changes have an
explicit exception to the sample window, never the ordinary hard cooldown or
price/execution guards. Manual repair does not require interpolating an old
centre that lies outside its physical bounds; its threshold-side diagnostics are
unavailable, not an invented ordinary candidate.

The keeper records authorized `observe(bucket)` transactions. Same-side identity,
physical main/residual IDs and bounds, price-policy identities and monotonic
control revisions must remain valid. Return inside the threshold, side reversal,
changed geometry/LP, stale gaps and observed relevant faults cancel evidence and
queued jitter. Off-chain faults require a durable clear-only reset and confirmed
`resetObservation` receipt; a failed transaction cannot persist a deletion.
Startup, observed pause and interrupted recovery keep their explicit reset rules.
Healthy feed rounds, harvesting and normal main contributions do not reset the
centre, hard clock or stable sample identity.

Checks normally occur at most 240 seconds apart in source. A known 600 second
maturity or cooldown boundary may schedule an earlier read. Pending recovery
comes first; known renewal/reset deadlines then precede optional nonce users.
Strict 300 seconds still depends on actual RPC, host and inclusion latency. Missing
that maximum restarts the window; there is no grace or promised execution time.

After readiness, the service draws and saves one OS-random delay of 60–300 seconds,
excluding the preceding chosen delay for that bucket. It does not promise every
delay will be unique forever. Routine checks/top-ups/harvest do not redraw it;
restart preserves it, while required recovery resets demand fresh evidence.
Continue samples through the wait and recheck at submission. Jitter is service
policy, not a contract restriction on a key running different code.

Saved maturity/cooldown/jitter deadlines now cap the daemon's actual sleep.
A recent validated head plus monotonic elapsed time estimates the wake-up only;
fresh chain reads and on-chain guards remain authoritative. A15-minute initial
enrollment lead is600+300seconds, not a15-minute confirmation window. See the
[scoped timing audit](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/confirmation-audit-20261104/REVIEW.md) and
[matching worker rollout](OPERATOR_MANUAL.md#configure-rebalance-confirmation).

This is sampled evidence, not proof of every intervening price or MEV immunity.
Public observations reveal candidate activity. Independent prices, post-close
quotes, exact settlement and loss floors remain necessary. [Operator inputs](OPERATOR_MANUAL.md#configure-rebalance-confirmation).

<a id="independent-reference-in-confirmation2"></a>

### Independent reference in confirmation3

Ordinary samples normally require both the actual LP pool and
`Oracle.referenceX96` to cross the 85% threshold on the same side. Target-only,
reference-only and opposite-side conditions do not authorize replacement.
The reference uses the reviewed dual-source USD policies; this source change
neither installs a deeper-market feed nor qualifies source independence or a TWAP.

Side1/2 describe the raw native-first pool ratio. Side1 is a lower square-root
ratio and therefore a higher ZZZ-in-ETH price; side2 is the inverse. Do not label
side1 as a ZZZ-price fall in an operator display.

Governance can call `setRequireReferenceExit(required,reviewHash)` on the fixed
helper. Default true; every change invalidates samples through a monotonic
revision. Automatic keeper-width policies cannot coexist with enabled reference
protection; deliberate governance changes retain their manual exception.
[Emergency recovery](EMERGENCY_REBALANCE.md) remains separate, paused and
manually governed; optional financial bypass can lose almost all principal.

### Ordinary adjustment at the threshold

The [RC1 replay](../evidence/popl-offline-20261231/VAULT_RC_SAFETY.json)
tested rising and falling ZZZ prices separately after the 43,200-second
cooldown, with no pending mode or range change. External fixture trades
moved the still-active main from 84.99% to 85.01% of the actual rounded
centre-to-boundary price distance. Movement of either price alone failed
to establish the required same-side evidence.

Each direction kept a 300-second sample gap and restarted at 301. It refused
execution at 599 seconds and reached readiness at 600. Reference disagreement
113 seconds into the wait stopped execution. The next confirmed observation
cleared the record. A fresh sequence at 0, 240, 480 and 600 seconds followed
by a controlled 300-second wait replaced both positions. Repeating the call
failed. Both runs reconciled NFT ownership, shares and funded fee liabilities.

These were [ordinary calls](OPERATOR_MANUAL.md#diagnose-an-interrupted-ordinary-rebalance)
with controlled timestamps and prices. Verify service retries, actual sample
inclusion, random delay persistence, gas and sustained execution separately.

## Optional main and residual portfolio

Governance calls Policy `setMode(pool,bool enabled,reviewHash)`; default false.
Desired mode is independent of `secondaryId(main)`: enabled mode can have no useful
residual, and a disable request can coexist with an old live residual until the
next safe merge. `configurationPending(bucket)` and geometry/applied revisions
make that transition explicit. Changing a setting does not immediately trade.
Mode and active residual-geometry revisions are monotonic: switching mode and
then restoring its previous value still requires guarded replacement. Changing
the threshold resets observations without creating a manual replacement
exception. Configuring an unused residual width while mode is off likewise
does not force a single-mode replacement.

Ordinary `Vault.rebalance` closes the existing one/two legs and atomically rebuilds
the selected bounded portfolio. Governance same-pair movement and parked resume
also enter this replacement execution context: destination mode ON can create
a residual. They are live governance custody actions, without ordinary keeper
cooldown/samples/service jitter; financial and deployment guards still apply. Hybrid sizing seeks the smallest qualifying swap
among bounded reviewed samples that meets minimumMainBps(pool), default60%, of retained principal in
the main. It does not maximize turnover or force a 40% residual. Actual final main
must meet the configured main floor6000–9999bps, with complementary residual ceiling, using Budget's captured starting price
vector; retained principal includes both legs and attributed idle. The separate
captured maintenance idle ceiling(default5%, governed0–40%) and maintenance-loss floor still apply. These are post-adjustment
requirements, not continuous portfolio ratios or new entrant allocation rules.
In both single and hybrid ordinary replacement, the actual stored pool tick
must place the new main in range before and after mint/refund callbacks. An
inactive main rejects and rolls back the whole replacement even if its USD value
passes. Initial activation/growth and explicit emergency have separate policies.
Ordinary `planReplacement` checks the actual stored post-swap core tick before
ranking, for single and hybrid mode. Exact downward crossings cannot be inferred
from sqrt alone. A no-swap baseline must be active; another venue cannot fix an
already-inactive destination. Target-pool quotes bracket range entry/overshoot
as well as existing price/output/main-floor checks. Final mint guards remain.
Bounded search, residual gap/rounding feasibility and actual venue/depth/gas still
require qualification; no global optimum or unsafe fallback is claimed.
[Current audit](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/lp-lifecycle-audit-20261102/REVIEW.md).

One excess asset may fund one residual range on the corresponding side of the
new main, leaving at least one tick-spacing beyond spot. Policy
`configureResidualSide(pool,bps,reviewHash)` chooses a fraction of that side's
ZZZ-in-ETH price distance; default 5000 uses half the corresponding side, while
10000 remains the governed full-side option. For main bounds50–150 around100,
the ideal residual spans75–100 or100–125 before spot-gap and tick rounding.
Actual rounded ticks, available inventory and deployment guards decide
whether a useful residual can exist. Tiny leftovers stay attributed idle; there
is no third position to absorb them. A filled/mixed residual remains accounted
until the next whole adjustment, including on reversals. activeSecondaryCount
counts registered residuals, not currently fee-active positions. A tiny/zero-L
skip can leave one main; infeasible positive geometry rejects atomically.

The residual range is contained within the main range. An active residual with
an inactive main is not a normal reachable state; price outside the main leaves
both legs outside on the same asset side. Fill/reversal changes token composition,
not registered L or the two-ID bound. Entry and compound increase main only;
NFT shares retain proportional economic rights in aggregate attributed NAV,
not isolated main inventory or a normal principal-withdrawal right.
[Multi-day and ordering cases](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/portfolio-long-horizon-20261102/CASE_MATRIX.md).

Disable with `setMode(pool,false,reviewHash)`. Continue valuing, harvesting and
closing both actual IDs until successful atomic merge into a single main. A
failed merge leaves the old portfolio and rights intact; never remove a live
residual from a reader/config to make single-mode status look applied.
[Exact procedure](OPERATOR_MANUAL.md#optional-main-and-residual-mode).

### Rehearsed mode change

In [the isolated RC1 exercise](../evidence/popl-offline-20261231/VAULT_RC_CONTINUITY.json)
governance disabled the residual and later enabled it again. Each request
left the existing LP intact until a normal guarded adjustment. The keeper
merged two positions into one after the cooldown. The reverse change
failed one second early. After eligibility a trade moved spot, and the
keeper refreshed the quote before restoring two positions. The old IDs
were retired and the Vault owned each new position. All 1,000 holder
records and both funded reward books reconciled.

A [cold simulation](../rehearsal/popl-offline/rc_cold_adjust.py) also
reconciled all 4,094 LP allocation nodes and the rights of 999 active
NFTs and one dormant NFT across both replacements. The second adjustment
harvested 37,634,226,850,419,451,659 raw ZZZ after an intervening trade.
The [four gas estimates](ROBINHOOD_GAS.md#rc1-allowance-mode-and-claim-recovery)
separate each governance request from its keeper execution. Fixed waits
of 87 and 173 seconds are fixture inputs.

These were deliberate geometry changes. They exercise neither the ordinary
85% market trigger nor the randomness of the keeper delay. The delays
were simulated. Use [the changeover checks](OPERATOR_MANUAL.md#confirm-a-change-from-two-positions-to-one-and-back)
and requalify execution with the selected pool.

### Repeated adjustments while trades continue

A mode change is a request to change the next deployment. Each replacement
creates fresh position IDs. Read the actual ticks for each new ID. A trade
moves the current price tick while the open position's bounds stay fixed.
Do not infer the deployed split from the mode flag.

In the [RC1 moving-market rehearsal](../evidence/popl-offline-20261231/VAULT_RC_STRESS.json),
ten synthetic fills over 304,640 seconds accompanied three cycles from
two positions to one and back. All six pre-trade quotes changed. Four old
main-liquidity targets exceeded what the refreshed quotes could deploy.
The other two would have allowed less LP than the new quote. Requote the
entire replacement and recheck the floor before signing either way.

The seventh replacement used the ordinary trigger with the main still
active, at 86% of the distance toward the lower ZZZ-in-ETH price boundary.
A 301-second observation gap restarted the window. An attempt 480 seconds
into the new window was refused. Samples at 0, 240, 480 and 600 seconds
plus a simulated 120-second delay permitted a guarded two-position rebuild.
The feeds followed the synthetic market. This tests the timing rule and
accounting without testing price independence or the keeper's random draw.

For the four paired outcomes, the main held 60.0990% to 89.7593% of the
**deployed** value at each pre-execution price. Reconcile attributed idle
separately. Every carryover matched the next opening balance. Both idle
balances ended at zero in this path. The largest single decline in marked
capital was 0.2633% rounded up, including the newly credited compound share.
Each step uses its own starting price for both valuations. Do not treat
their sum as a holding return or assume every future adjustment clears idle.

### Contributions during a pending adjustment

The [joined RC1 rehearsal](../evidence/popl-offline-20261231/VAULT_RC_INTERLEAVED.json)
kept one continuous history across nine trades and three replacements
over 130,621 simulated seconds. The 1,000th NFT activated with $125 in
ZZZ while both positions were open. Its initial LP claims were zero.
Five increases added $120 more at the fixture prices.

| State at the time of the increase | Input value | Next check |
| --- | --- | --- |
| Merge requested, old residual still open | $20 ETH | Replacement quote changed. Two positions became one. |
| Main only | $35 ETH | Main grew in its existing range. |
| Residual requested, main still alone | $21 ZZZ | Replacement quote changed. A new pair opened. |
| Both positions open | $29 ZZZ | Only the main gained liquidity. |
| Ordinary observation at 240 seconds | $15 ETH | Matching samples reached 600 seconds. The pair was replaced after a simulated 120-second delay. |

All nine attempts with a minimum one liquidity unit too high reverted.
The six contributions preserved the prior 999 NFT records, current rights,
mode and adjustment clock. The verified royalty weight increased from
1,499 to 1,500 on activation and stayed there through growth. The ordinary
window survived because the sampled identity and side remained valid.
A changed identity, lost agreement or overdue sample still requires the
normal recovery procedure.

Padded peaks were 28,073,830 for activation, 12,571,096 for growth
and 14,637,790 for replacement. These figures retain 20% within 32M
and 25% within 24M respectively. The two synthetic owners, controlled
trades and feeds following spot do not establish live ordering, fees,
price independence or delivery times.

## Execution venue selection

The LP destination and balancing swap venue are separate. The bounded catalog
contains up to four admitted static hookless native ETH/fixed-ZZZ v4 pools. Quotes
run after withdrawing both old legs, so our removed liquidity cannot supply the
replacement swap. Direction/size, directional LP/protocol fees, traversed depth,
post-swap ratio and actual useful deployment are evaluated on-chain. Single-mode
comparison maximizes sampled useful deployment; hybrid comparison seeks a
qualifying main allocation with limited swap size. Neither is a global optimum.

Explicit execution-price1 requires Manager/Balancer `LP_ROUTING_VERSION()==3`, their fixed arithmetic/physical
executor children, reciprocal parents and exact core/state/PosM/Permit2/runtime
pins identify the fresh capability. The Balancer and Strategy helpers are
standalone fixed-controller companions: their parent resolves the sealed Access
module, without a mutable parent setter. `ZZZLPPositionExecutor` is a fixed typed
contract, not a new human operator, generic executor or external custodian.
Omitted/zero execution-price profiles retain historical LP-routing2; reciprocal
parents or a shared capability name do not upgrade their runtime identity.

Governance admits a compatible future pool through
`PoolRegistry.configureNative(fullConfig)`, normally with deposits disabled.
Then it supplies the complete catalog to Balancer
`configureExecutionPools(ids,reviewHash)`. Admission alone does not select a
swap route; changing the swap catalog does not move the LP destination.
An empty list disables swaps with no implicit target fallback and can be set
without healthy venue calls. Entry and reward converters keep separate routes.

Zero or one real balancing swap executes; quote effects revert. Exact input,
output, post-swap state, approved recipient, captured policy/price controls and
final value checks must pass. Governance can set bounded solver iterations4–12
and quote gas100,000–300,000; defaults8/200,000 are not gas qualification.
More venues/iterations can cost more; unavailable quotes cannot waive a floor.

Paused forced C/D preserve the operator's exact explicit venue/amount rather
than running ordinary best-venue selection. The Manager-only `quoteSwap` proves
that selected input and full post-state without settling assets. Its quote-only
pool read retains structural admission and does not independently require the
operations flag; actual execution still enforces retained bit8, while ordinary
price validation always requires operations enabled. A disabled venue is not
automatically authorized by being quotable.

## Deterministic execution and adjustable economics

Defaults remain 3% contribution,1% conversion and 3% maintenance, each governed up to
10%, separate gas. Venue slippage is governed1–1000bps; spot/reference deviation
is separate from the selected 3% two-source agreement. Stronger target/venue,
captured operation and caller floors all remain. Strategy's default 1% additional
oracle-relative loss excludes known directional trading fees, but those fees
still count under all-in limits. Source spread, rounding and price uncertainty
consume budget too. [Exact policies](EXECUTION_LOSS_POLICY.md), [fee-aware floor](EXECUTION_QUALITY.md).
No failure automatically widens a parameter or permits an arbitrary recovery swap.

### Compare repeated adjustments

1. At each confirmed operation capture the pre- and post-call main, residual,
   idle and compound amounts by asset. Include only value attributed to this
   bucket. Price both inventories at the **same pre-call reference**. Reconcile
   fee collection, reserve movements, swaps and integer mint costs before
   attributing any remainder to execution. Check gas separately.
2. For a period comparison, fix one initial price per asset and use it for all
   balances and flows. Add funded individual and collective LP liabilities once.
   Deduct net external contributions, add back withdrawals and claims, and
   reconcile any conversions or transfers across the reporting boundary.
   Keep royalties, buyback reserves and undistributed dust separate. Compare
   keeper and trader wallets separately whenever the identities allow it.
3. Investigate sustained value erosion even if every call passes. Compare
   execution after withdrawing our positions, total and fee-adjusted shortfall,
   funded earnings and time active. Check depth through initialized ticks,
   including loss of other providers' liquidity. Review policy before changing
   any limit. A different price vector at the next call changes the comparison.

In the [four-adjustment trial](../evidence/v12-market-risk-20261214/ECONOMICS.json)
each replacement used one swap and reduced principal by 24.20–29.52 basis points
at that call's prices. The intermediate contributions and harvests had already
credited the fees. Across the period the initial-price basket fell by $13,264.00
after external additions, including a $2,464.59 increase in funded LP rewards.
This measures changing token quantities at fixed prices. It includes inventory
repositioning and cannot establish how much a trader extracted. The synthetic
keeper and trader shared an address. Gas payments were outside the simulation.

[Doubling external depth](../evidence/v12-turnover-depth-20261214/INDEX.json)
held the first starting price and swap input constant and retained $5.65 more.
The thinner-depth estimates use the same trade sizes in a single liquidity
interval. They cannot establish actual quote acceptance, tick-crossing cost or
the strategy's chosen size at a different depth.

### Separate gas from holder value

The [paid synthetic replay](../evidence/popl-integrity-20261230/MARKET_COST.json)
gave keeper and trader distinct addresses before measurement. Four ordinary
cycles matched the prior books at 24 cuts. At 1 gwei the keeper spent
0.059314575 ETH on observation, replacement and harvest. Trading and allowance
costs were 0.001189553 ETH. Separate fixture feed writes used 0.004467744 ETH
from the trader wallet. Record entrants and setup separately. The trader also
held NFTs, so a wallet delta cannot establish combined strategy profit.

The holder basket changed by −$13,264.00305848 at the fixed initial marks,
including +$2,606.59724930 between adjustments. This includes changes in asset
mix during market moves. It cannot be attributed entirely to slippage or
interpreted as a live return. Recheck real depth and ordering, actual posting
and gas fees, reference independence and holder exposure before selecting
operating parameters. A separate [timing control](OPERATOR_MANUAL.md#check-observation-gas-across-a-timing-boundary)
failed at maturity despite the full 25% gas margin. The
[automatic observation guard](../evidence/v12-keeper-maturity-20261231/RESULT.json)
now waits across reachable gas changes. It retained the same margin and
passed the adjacent-head test on a fresh isolated graph. The subsequent
[keeper loop check](../evidence/v12-keeper-wakeup-20261231/RESULT.json)
also covers a deadline crossed during a harvest review. The strict
300-second gap still applies if inclusion is late.

### Count the trader's own NFT exposure

At the same opening prices, the [offline attribution](../evidence/popl-offline-20261231/HOLDER_EXPOSURE.json)
reconciled both owners at the start and after each of four adjustments.
The trader's 999 NFTs changed by −$13,240.60716384 in marked principal and
funded LP rewards. The other NFT changed by −$23.39589464 after subtracting
its two contributions. Together they reconcile to −$13,264.00305848. The trader's wallet and NFT holdings together changed
by −$329,548.04 after trading and approval gas. Including the synthetic
feed costs gave −$329,556.98. The keeper paid its own gas.

For each cut, use current shares to value both legs, idle and compound.
Read actual assigned personal and collective units separately. Do not
apply today's ownership percentage to the entire fee history. The
[offline calculator](../rehearsal/popl-offline/holder_exposure.py) combines
the original five holder snapshots with gas from the separate paid replay.
It assumes unchanged holder accounting across the matched runs. This
measures changes in inventory at fixed marks. It excludes royalties,
NFT resale value and setup costs. It cannot establish how much loss a
trader caused, or predict results for a different market or holder mix.

### Matched V12 strategy comparison

Keep **85% of the actual centre-to-boundary distance and a 12-hour minimum**
as the working baseline. A 90% trigger is worth checking on the selected
market. The result changes with the path. No setting was adopted.

The [paired trials](../evidence/v12-strategies-20261214/INDEX.json) start
from the same 1,000 active NFTs, two positions and nominal ±25% main range.
Within each row the target prices, reference marks, contribution amounts,
harvest opportunities and delay draws match. The synthetic trader moves to
the same absolute prices. Its required inputs and each LP's own subsequent
price impact can differ. The timer starts only when eligible, so the 48-hour
case sometimes acts later at the same price.

Each amount is the **difference in total holder value versus 85% / 12h**
at that path's closing ETH and ZZZ marks. Positive means holders had more
at that point. Principal includes idle and compound. Funded LP rewards count
once. Royalties, gas, buyback reserves and dust are excluded. Compare across
each row. These scenarios have no market probability assigned.

| Synthetic path after the common first rise | 90% / 12h | 85% / 48h | Replacements by day 14, baseline / 90% / 48h |
| --- | ---: | ---: | ---: |
| Original reversals | +$14,971.87 | +$6,103.37 | 4 / 0 / 2 |
| Rise through $1.95, $2.24, $2.62 | −$3,524.05 | $0.00 | 2 / 2 / 2 |
| Fall through $1.21, $1.01, $0.87 | +$7,618.05 | −$705.15 | 3 / 1 / 2 |
| Reversal through $1.73, $1.30, $1.69 | −$993.48 | +$275.46 pending | 3 / 3 / 2 |

The original prices deliberately targeted **85.8% of the baseline's
changing range**. The unchanged initial range never reached 90% on those
samples. The 90% arm therefore avoided all four trades. On the separate
$1.73 reversal it traded three times and finished behind. The original
$13,264.00 decline values inventory at **opening** prices net of inputs.
It includes changes in asset quantities and is distinct from the table's
closing-price differences and the cost of each swap.

At the last $1.69 observation, the 48-hour arm was outside the main range.
The [flat-price extension](../evidence/v12-strategies-20261214/CATCHUP.json)
held trading, contributions and other jobs still. After another 86,581 seconds,
fresh observations and a 180-second delay, replacement cost $275.46.
Both strategies then held identical assets and liabilities. Their clocks
differed. Future price changes, fees or delayed inclusion could change this result.

Use the [per-path results](../evidence/v12-strategies-20261214/RESULTS.json)
to inspect raw ending balances, additions, funded rewards, costs and inactive
checkpoints. The comparison samples activity at discrete times. Its projected
contract gas excludes real network charges and cannot predict an hourly service
bill. Rehearse on independent market data with matched order flow and depth,
actual wallet and keeper fees, failed operations and recovery before tuning.

### Historical ETH and ZZZ replay

**Keep 85% / 12h as the comparison baseline. Qualify usable swap depth first.**
On this test market, changing the trigger did little for larger positions.
The result for smaller positions depended on the opening size, market path
and delay draw. No live policy or venue changed.

#### Market history

The [public log archive](../evidence/v12-history-20261214/HISTORY.json)
covers Robinhood blocks 65,181,311 through 137,000,000. Two endpoints
agreed on all 9,500 normalized primary events apart from timestamp availability.
The Robinhood log responses returned zero timestamps. Pinax supplied times
checked against 16 Robinhood block headers and both endpoint anchors.
The full pool history includes 9,374 swaps, 124 liquidity changes, one
initialization and one protocol fee update. Active liquidity reached zero
on November 9 at block 110,428,709 and remained zero through the end block.

Compare **September 18, 2026 00:00 UTC through November 8, 02:39 UTC**,
the first full UTC day through the last trade. This excludes the launch
partial day and the frozen tail. The same 8,684 swaps drive all three arms.

| Observed or reconstructed measure | Value |
| --- | --- |
| ETH per ZZZ, open → close | 0.0000100712 → 0.0000035118, down 65.13% |
| Funded swap endpoint range | 0.0000029676–0.0000109726 ETH per ZZZ |
| Gross inputs by direction | 128.6417 ETH and 20,556,799.10 ZZZ |
| External LP fees before adding any trial liquidity | 1.288081 ETH and 205,819.48 ZZZ |
| Protocol fees, excluded from LP income | 0.090923 ETH and 15,964.64 ZZZ |
| Median external input for a 1% move where continuously quoted | 0.03113 ETH upward or 5,550.44 ZZZ downward |
| Unavailable depth to those targets | 83.68 h upward and 156.98 h downward |
| No active external liquidity | 20.61 h |

The price is ETH per ZZZ. Six swaps ended with zero active liquidity.
Their extreme end prices cannot support a valuation or an adjustment.
Their elapsed time **is** included when measuring the recorded main tick
outside its range. The evidence also gives out-of-range time restricted to
periods with external liquidity. Depth medians weight each observed state by
elapsed seconds. Unavailable depth includes gaps before reaching the target.
Input volumes count each trade once. The combined swap fee changed from
10,020 to 11,010 ppm. Fee reconstruction subtracts each step's protocol
charge before estimating a trial LP's share.

#### Comparison at a common 0.1 ETH opening value

Each strategy starts with the same ETH and ZZZ amounts already in a ±25%
main. These are aggregate positions. The following [first paired run](../evidence/v12-history-20261214/COMPARISON.json)
values all terminal amounts in ETH at the same closing pool spot, before gas.
The fee column includes only modeled individual and collective LP rewards.
Ending value includes those rewards once, together with principal, residual,
idle and compounding. Buyback, dust and royalties are excluded.

| Threshold / cooldown | Replacements / refused attempts | Main out | Holder fees | Swap cost at each pre-trade spot | Ending value |
| --- | ---: | ---: | ---: | ---: | ---: |
| 85% / 12h | 11 / 2 | 53.0 h | 0.050398 | 0.002014 | **0.075818** |
| 90% / 12h | 11 / 3 | 62.0 h | 0.047002 | 0.002056 | 0.068407 |
| 85% / 48h | 11 / 0 | 181.8 h | 0.041744 | 0.002054 | 0.063952 |

Simply holding the initial tokens ended at 0.071379 ETH. Leaving the original
LP unchanged with estimated fees ended at 0.054891 ETH. The first strategy
outperformed both in this run while losing 24.18% of its opening ETH value.
Swap costs are already reflected in inventory. These marks do not establish
a liquidation price or a realizable return.

- **Timing.** At 0.1 ETH, 85% / 12h led in four of five paired delay sequences.
  At 1 ETH, 14 of 15 full-window arms completed zero replacements. One
  85% / 48h arm completed one. The first sequence left all three 1 ETH
  arms outside for 983.0 h, ending at 0.511600 ETH each. The 154 baseline
  refusals ended on insufficient main allocation (74), output floor (56),
  post-swap spot (22) or missing depth (2). These are the last solver checks,
  not a unique diagnosis of every rejected quote.
- **Size and market path.** The 90% trigger led at 0.05 and 0.5 ETH under
  the first draw. At 5 and 40 ETH no arm adjusted in that draw. Starting
  afresh in three consecutive 17-day periods, the 0.1 ETH baseline led in
  the first and the 48-hour cooldown led in the other two. These windows
  overlap the full study and exclude its final 2 h 39 min.
- **Range.** With a ±50% opening at 0.1 ETH, the baseline needed three
  replacements and spent 7.2 h outside. At 1 ETH all three wide arms still
  failed to adjust. Changing width changes the opening asset mix, so compare
  each width against its own held tokens.

#### What the study can establish

The [offline model](../rehearsal/v12-history/compare.py) uses the historical
external tick book after excluding both trial legs. It tests one swap venue,
eight quote attempts, 200 bps each for the assumed spot and gross swap
screens, the 1% additional loss floor, 3% maintenance cap, 5% idle ceiling
and 60% minimum main on replacement. The 600s window, maximum 300s gap,
240s checks, 900s lead and paired 60–300s delay draws apply. A refused
screen keeps both positions and requires fresh confirmation with a modeled
one-hour retry floor. This is a research convention for failed screens.

The separate hooked market `0x6538…391f` supplies 52,204 comparison marks.
Both latest swap marks must be at most 300s old, with positive observed
liquidity and matching trigger direction. This age filter is a study
assumption. The observer has no approved feed status. Its liquidity is
known at the recorded swap only. Without a qualifying reference the
control permits zero adjustments. No actual USD feed, execution budget,
transaction inclusion or gas cost has been established here.

The study fixes historical trades and prices. Each position receives an
estimated diluted share of observed LP fees along its active segments,
rounded down per leg and segment. No fees are invented for gaps or our own
hypothetical trades. The model books the trial swap and mint at its impacted
price, then resumes the external price path immediately. It omits arbitrage
volume and future routing changes caused by our liquidity. This matters most
at large sizes. Hourly, replacement and closing fee checkpoints preserve
80/10/5/5 with raw-unit carry. Only the next replacement deploys accumulated
compound. There are no standalone compound jobs, entries, exits or NFT
transfers in this study. Compare against independent live sources and real
post-withdrawal routes before considering any policy change.

### Smaller and zero swaps at 1, 5 and 40 ETH

**Keep the V12 centered strategy and venue gate unchanged.** The
[offline comparison](../evidence/v12-low-swap-20261214/INDEX.json)
found no reliable low-turnover replacement at 40 ETH. A range shaped around
the available tokens is worth studying at smaller sizes. It requires a new
strategy design and has no ordinary V12 operator switch.

**Common starting point.** Each size opens with the same ±25% LP and raw token
amounts across strategies. Reuse the [51-day market path](#historical-eth-and-zzz-replay)
and its 85% trigger, separate same-side market comparison, observation clock,
jitter and hourly fee split. Remove both modeled legs from available swap
depth. At replacement count both legs, attributed idle and eligible compound.
The first comparison uses the original delay seed. Each strategy carries its
own fills, liquidity, fees, balances and next eligible time forward.

- **Centered.** Recalculate around the reference at ±25% or ±50%. Even
  without the extra trade cap, the original ±25% hybrid control refused
  154 attempts per size. The old main was already outside at 134 of those.
  The most capital that could fund a new centered main without a swap was
  below 15.49% across the two widths and all sizes. The minimum is 60%. With a separate
  venue and fixed target price, even a [generous lower bound](../rehearsal/v12-low-swap/floor_bound.py)
  on the required input exceeded 23% of then-current inventory at every
  attempt. That bound allows favorable execution, zero fees and the full 3%
  loss budget. It does not apply when the swap moves the LP pool itself.
- **Inventory-shaped main, research only.** Start from the same reference
  and keep the far edge. Bring the opposite edge closer to reduce the
  amount of the scarce token needed. Retain one or two full tick spacings
  beyond both prices at planning. Choose the widest tested range that
  works without a swap, otherwise maximize natural main coverage. For
  entirely one-sided funds minimize missing-asset weight. A fully one-sided
  balance still needs a trade to fund an interior main. The residual stays
  on the excess side under its existing half-side and gap rules.
- **Two trade policies.** Either require zero input, or allow the bounded
  solver's full trade only up to 5% of the current inventory at the reference.
  This research cap is on gross input per adjustment. It is separate from
  execution loss and the idle ceiling. Keep the 60% minimum main, 40% maximum
  residual, 5% idle ceiling, 3% maximum maintenance loss,
  1% additional loss after fees and 200 bps modeled spot and gross swap limits.
  Reject an immediate retrigger. No partial settlement or staged execution.

#### Closing results on the same recorded market

The [36 paths](../evidence/v12-low-swap-20261214/PATHS.json) include both
widths, centered and two shortened geometries, both trade policies and all
three opening values. The table shows the original hybrid control and the
50% far-side variant with one spacing at planning. The two centered widths
under both research caps matched the control. Active time measures main
range coverage. Closing value in ETH includes principal and funded holder
LP rewards at the last mark. Gas and royalty income are excluded.

| Opening ETH | Strategy | Replacements / swaps | Main active | Gross swapped in ETH equivalent | Closing ETH |
| ---: | --- | ---: | ---: | ---: | ---: |
| 1 | Original control | 0 / 0 | 19.9% | 0 | 0.5116 |
| 1 | Shaped, zero swap | 1 / 0 | 19.9% | 0 | 0.5276 |
| 1 | Shaped, capped | 13 / 10 | 83.7% | 0.1923 | 0.6917 |
| 5 | Original control | 0 / 0 | 19.9% | 0 | 2.2661 |
| 5 | Shaped, zero swap | 1 / 0 | 19.9% | 0 | 2.2907 |
| 5 | Shaped, capped | 14 / 11 | 82.1% | 0.5413 | 2.5074 |
| 40 | Original control | 0 / 0 | 19.9% | 0 | 15.8435 |
| 40 | Shaped, zero swap | 1 / 0 | 19.9% | 0 | 15.8493 |
| 40 | Shaped, capped | 1 / 0 | 19.9% | 0 | 15.8493 |

The same starting tokens held outside LP ended at **0.7138, 3.5690 and
28.5518 ETH** respectively. All nine displayed cases trailed that benchmark.
Turnover sums gross inputs at each adjustment's reference. For example, the
1 ETH capped case traded 0.1923 ETH equivalent in total and spent about
0.00274 ETH in modeled execution loss at contemporaneous pool marks.
The first replacement left its new main out of range again after 94 minutes
in this variant. The 12-hour minimum still applied.

**Sensitivity.** Across [five delay seeds](../evidence/v12-low-swap-20261214/SENSITIVITY.json)
including the first path, the capped variant above finished 31.8–35.2%
ahead of passive LP at 1 ETH and 5.0–12.5% ahead at 5 ETH. At 40 ETH it
ranged from 9.79% behind to 0.37% ahead. Requiring a full spacing of
clearance again after the swap put 5 ETH behind passive LP in three of
five runs. At 5 ETH the narrower 25% one-spacing capped variant also earned
higher gross fees than the control while closing 0.5811 ETH below it on
the first seed. No single setting won across sizes and paths.

#### Single adjustments on a thin external venue

The [matched snapshot](../evidence/v12-low-swap-20261214/SNAPSHOT.json)
uses the earlier [block 137,590,000 screen](POOL_SELECTION.md#rebalance-depth-at-1-5-and-40-eth).
Here 1, 5 and 40 ETH denote value **at replacement**. The LP destination is
synthetic at the comparison price. The external swap uses the recorded
price-aligned venue. The other active alternatives failed initial alignment.
Test both directions near the threshold and fully one-sided, starting with
[one main or a main plus either initial residual asset](../evidence/v12-low-swap-20261214/LEGS.json).
The old two-leg portfolios start near 60.01/39.99 and drift with price.
Normalize both old positions together at the later mark.

Of 216 geometry and inventory cases, an optimistic credit of both maximum
outputs for free still excluded 193. Fifteen shaped cases could redeploy
without trading. In the remaining eight the standard search found no
eligible trade. A [separate eight-quote study](../evidence/v12-low-swap-20261214/NEAR.json)
tried smaller increments near the fee-adjusted estimate. Two shaped 1 ETH
cases passed modeled floors, with 0.000673 ETH or 545.38 ZZZ input. Six
remained unresolved. Each search has its own eight probes. Never combine
them into sixteen or interpret the flat-book estimates as minimum trades.

**Boundaries.** These are conditional estimates. The market path ignores
feedback into later order flow. The comparison market lacks independent
price approval. The dates and controls share one historical market, and
the narrower edge may increase rapid exits. The 50% variants wait for
ordinary eligibility in this study. A real operator width change has its
own pending-change rules. V12 recomputes symmetric ticks at the stored
center. Unrecognized asymmetric ticks could look like a pending range
change and skip ordinary confirmation. Before considering adoption, bind
the intended geometry separately from configuration changes and requalify
the full lifecycle, keeper, timing, price sources, route liquidity, quote
gas and 24M maintenance budget with 25% padding. No policy change is approved.

<a id="implemented-outside-only-upkeep-policy2"></a>

## Historical outside-only policy2

Profile 4/policy2 used actual physical range exit,900 second confirmation after
cooldown and 60–600 second service jitter. Those deployments/readers/journals keep
their old behavior. Fresh profile6 uses the 85% threshold and 600/300/240 policy
above. Never change an old version field or journal namespace to acquire it.
[Historical profile](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/docs/POSITION_V4.md).

## Direct manual execution

An actually keeper-authorized wallet may call
`Vault.rebalance(bucket,minimumLiquidity,deadline)` without Python jitter or its
poll schedule. Governance alone is not a keeper grant. All ordinary on-chain
cooldown, confirmation/explicit configuration exception, price, custody and
financial checks still apply. Coordinate the service and recover pending hashes;
a same-key transaction outside its journal requires nonce/receipt/spend
reconciliation before restart. [Manual procedure](OPERATOR_MANUAL.md#manual-rebalance-at-a-chosen-time).

Paused governance manual C/D remain a separate deliberate emergency path.
Retaining bit2 or4 opens one transaction-bound price scope; bit4 still enforces
USD loss/quality/idle floors without bit2. Masks0/8 do not add Oracle-health
evaluation. Bits1/16 retain their separate Active-main eligibility/confirmation
requirements. Captured fingerprints do not excuse a changed ETH publication,
unplanned source/control revision, failed live agreement, settlement callback or
caller floor. Same-core principal/reference overlap remains rejected.

Current source requires newly reviewed exact runtime/consumer pins; unchanged
capability numbers do not relabel old profiles, journals or evidence. Use the
[current manual guide](MANUAL_LP_PREPARATION.md#local-manual-recovery-rehearsal)
for source-specific reproduction and the new report for measured gas. A valid
operation can still fail real source-agreement, spot, loss, idle or liquidity
floors; this is not an always-success or front-running guarantee.

## Harvest, compound and contributions

Hourly harvest collects actual fees from both live legs and applies80/10/5/5.
The reserve allocations are accounting domains, not payments to new addresses.
Claims trigger neither compounding nor buybacks. Receipt-backed internal harvests
may coalesce the worker's local harvest clock; submission or a NAV change cannot.

Budget capability4 uses its separate compound interval after
`max(lastCompound,lastRebalance)` and yields to raw rebalance need. Source keeper
policy additionally waits when the main crosses the 85% physical threshold, is
outside its physical range, or width/mode/geometry is pending, including during
cooldown. Compound reinvests into the existing main; it cannot independently
mint a new residual. Positive raw-unit thresholds are required per actual currency;
idle scheduling remains explicit opt-in. [Coordination](KEEPER_COORDINATION.md).

Contributions swap/deploy entrant budgets into actual main ticks. Existing
main/residual amounts, attributed idle and eligible compound remain incumbent
NAV; they cannot mask an underdeployed entrant. Final marginal LP/caller/price
checks remain atomic. Wait for confirmed actual LP increase before updating
artwork/value. Approval alone does not activate or grow an NFT.

## Price authority and dependency upgrades

Pool state and configured oracle answers are read on-chain. Pool spot describes
actual execution; independently reviewed references constrain manipulation.
Higher TVL, two addresses or code hashes do not prove independent markets or
freeze upstream proxy/admin behavior. Review and monitor those dependencies;
no same-pool, single-source or presumed-peg fallback is selected.

## Timed 10% replacement versus a price TWAP

No staged 10% replacement or timed trade slicing is added. A TWAP averages prices;
several same-transaction slices do not average time or remove AMM impact.
The optional residual is a bounded portfolio, not permission to accumulate old
ranges or execute an unbounded passive strategy. Actual MEV/economic comparison
and a qualified independent reference remain release work.

## Operator configuration and verification

Use [range instructions](RANGE_POLICY_UPDATES.md), [mode instructions](OPERATOR_MANUAL.md#optional-main-and-residual-mode)
and [schema10 preflight](PRODUCTION_PREFLIGHT.md). On-chain setters normally need
no host restart; local JSON/source/runtime/endpoint changes require a controlled
matching rollout. Preserve submitted intents and original journals. Publication
performs no deployment, live restart, website rollout or public transaction.
