# Robinhood gas and RPC qualification

## RC1 moving market and outage checks

[Extended measurements](../evidence/popl-offline-20261231/VAULT_RC_STRESS.json)
use the same isolated starting graph in two separate simulations. Estimates
are per call. Padding is rounded up before comparison with the ceiling.
A simulation trace alone cannot replace a fresh estimate.

| Call | Cold estimate | Padded gas | Ceiling |
| --- | ---: | ---: | ---: |
| Exact ZZZ approval | 45,985 | 55,182 | 32M |
| ZZZ activation after trade and feed recovery | 23,309,479 | 27,971,375 | 32M |
| ETH growth after reverse trade and recovery | 9,938,849 | 11,926,619 | 32M |
| Largest paired to main-only replacement in three cycles | 10,517,199 | 13,146,499 | 24M |
| Largest main-only to paired replacement in three cycles | 9,104,681 | 11,380,852 | 24M |
| Ordinary paired replacement after missed sample | 12,292,738 | 15,365,923 | 24M |

The entry calls used 20% padding. The maintenance calls used 25%.
Each of the six deliberate changes had a separate governance request
(97,844 padded to disable or 197,903 to enable). The seventh adjustment
used the ordinary market trigger. See [quote recovery](ACTIVATION_PREPARATION.md#trades-during-a-feed-outage)
and [replacement accounting](LP_EXECUTION_POLICY.md#repeated-adjustments-while-trades-continue).
These are finite local measurements. Real inclusion, posting cost,
contract wallets and target provider capacity need separate checks.

## RC1 allowance, mode and claim recovery

The [additional local measurements](../evidence/popl-offline-20261231/VAULT_RC_RECOVERY_GAS.json)
use the RC1 runtime set and independent synthetic states. No service,
wallet or provider was adopted. Estimates are cold. Each row has its own
budget, padded upward by 20% for user actions and 25% for maintenance.

| Direct call in the rehearsal | Estimate | Padded gas | Lab ceiling |
| --- | ---: | ---: | ---: |
| Replace a nonzero ZZZ approval | 28,885 | 34,662 | 32M |
| Activate with ZZZ after ownership returns | 23,285,092 | 27,942,111 | 32M |
| Grow with ZZZ after ownership returns | 10,722,144 | 12,866,573 | 32M |
| Revoke the leftover ZZZ allowance | 28,777 | 34,533 | 32M |
| Governance requests one position | 78,275 | 97,844 | 24M |
| Keeper replaces two positions with one | 10,065,087 | 12,581,359 | 24M |
| Governance permits the residual again | 158,322 | 197,903 | 24M |
| Keeper replaces one position with two | 9,080,763 | 11,350,954 | 24M |
| Mixed rewards after principal payout, 32 entries | 5,046,242 | 6,055,491 | 12M |
| Previous owner retains 28 entries | 4,552,505 | 5,463,006 | 12M |
| New owner receives 4 entries | 740,602 | 888,723 | 12M |
| Healthy subset during a token fault, 31 entries | 4,835,347 | 5,802,417 | 12M |
| Recovered token, 1 entry | 271,711 | 326,054 | 12M |

[Nonzero approvals](ACTIVATION_PREPARATION.md#when-an-old-allowance-remains)
and [mode changes](LP_EXECUTION_POLICY.md#rehearsed-mode-change) require
separate reviews. The above ceilings belong to these direct simulations.
The [mixed claims](HOLDER_COLLECTIVE_EXIT.md#rewards-while-principal-distribution-continues)
start after nine direct principal payouts. Distribution itself used its
explicit 24M budget. Its 63,690 estimate and 79,613 padded estimate do
not determine that budget. Other recipients were still awaiting principal.

Use fresh estimates, fee checks and the actual wallet envelope for each
new selection. These cases do not bound all possible 32-entry claims,
market conditions or wallet behavior.

## RC1 contribution and maintenance budgets

[Workload evidence](../evidence/popl-offline-20261231/VAULT_RC_WORKLOAD.json)
extends the [previous cold entry checks](#cold-rc1-entry-and-payout-checks)
on the same synthetic RC1 graph. Each row is a separate estimate. The
contribution and claim limits include 20% padding. Maintenance and the
synchronization rehearsal include 25%. Round up before comparing to the cap.

| Operation | Estimate | Padded gas | Ceiling |
| --- | ---: | ---: | ---: |
| Exact ZZZ approval from zero | 45,973 | 55,168 | 32M |
| Activate with 75.716284952929438535 ZZZ after a trade | 23,284,675 | 27,941,610 | 32M |
| Grow with 0.0075 ETH after transfer and trade | 9,955,074 | 11,946,089 | 32M |
| Website review, $100 ETH activation | 22,474,559 | 26,969,471 | 32M |
| Website review, $5 ZZZ growth after exact approval | 10,248,159 | 12,297,791 | 32M |
| Harvest at a price that blocks compounding | 796,760 | 995,950 | 24M |
| Compound after price recovery | 9,195,083 | 11,493,854 | 24M |
| Harvest new fees inside compound cooldown | 776,860 | 971,075 | 24M |
| Convert funded LP credits for 3 IDs | 2,526,551 | 3,158,189 | 24M |
| Convert funded LP credits for 32 IDs | 7,587,917 | 9,484,897 | 24M |
| Direct LP claim in ZZZ | 753,539 | 904,247 | 12M |
| Direct LP claim in ETH after conversion | 588,193 | 705,832 | 12M |
| Activate with ETH, one royalty reader failing | 22,613,009 | 27,135,611 | 32M |
| Activate with ETH, all 64 token readers failing | 15,779,022 | 18,934,827 | 32M |
| Synchronize all after one reader recovers | 1,881,731 | 2,352,164 | 24M |
| Synchronize all after 64 readers recover | 7,905,222 | 9,881,528 | 24M |
| Synchronize the next single-token receipt | 113,988 | 142,485 | 24M |
| Direct incumbent royalty claim | 241,030 | 289,236 | 12M |
| Direct newcomer royalty claim on later funds | 240,991 | 289,190 | 12M |

[Reverse entry](../rehearsal/popl-offline/rc_reverse_entry.py) measures
activation of NFT 1,000 and growth with an intervening owner change.
[Website review](ACTIVATION_PREPARATION.md#review-a-minimum-contribution-under-rc1)
uses a separate price path. Estimate the exact approval independently.
Both tested zero-to-exact approvals returned the same gas estimate.

[Compounding](../rehearsal/popl-offline/rc_cold_compound.py) increased main
liquidity by 211,505,155,746,524,280 raw units. Both ranges and residual
liquidity stayed fixed. The balancing swap produced a new reserve of
650,786,302,260 raw ZZZ units. Raising the minimum by one liquidity unit
and immediately repeating the compound both failed. Collection succeeded
after another trade at the same timestamp. The hourly service schedule
requires separate verification.

[Conversion](../rehearsal/popl-offline/rc_cold_conversion.py) compares
two independent selections after a direct ZZZ claim invalidates a four-ID
minimum. A successful 32-ID simulation here does not supersede the
[earlier maximum-state refusal or the keeper's cost check](LP_ETH_SETTLEMENT.md#when-a-conversion-fits-the-gas-limit-but-costs-too-much).
[Royalty recovery](ROYALTY_SETTLEMENT.md#rc1-opening-recovery) measures the
work deferred during token faults. Estimates do not include live market
effects, wallet overhead, posting fees or provider acceptance.

### Recheck the recorded conversion costs offline

Use the verified RC1 assembly and a new private scratch directory. From
the repository root, extract the recorded conversion receipt with Python.
This step checks the receipt digest before creating the file.

```python
from hashlib import sha256
import json
from pathlib import Path

path = Path("evidence/popl-offline-20261231/VAULT_RC_WORKLOAD.json")
proof = json.loads(path.read_bytes())
body = (json.dumps(proof["records"]["conversion"], sort_keys=True, indent=2) + "\n").encode()
if sha256(body).hexdigest() != proof["receipt_sha256"]["conversion"]:
    raise ValueError("Receipt mismatch")
with Path("NEW_PRIVATE_DIR/conversion.json").open("xb") as target:
    target.write(body)
```

Run `python -I -B rehearsal/popl-offline/rc_conversion_cost.py --capsule RC1_ASSEMBLY --receipt NEW_PRIVATE_DIR/conversion.json --output NEW_PRIVATE_DIR/cost.json`.
Replace both path placeholders. Compare the output with `records.keeper_cost`.
This command checks only the recorded dry decisions. The chain rehearsals
require the separate synthetic predecessor and their original fixture pins.
Do not use a running keeper or its journal for either exercise.

## Safe principal payments

The [RC1 Safe comparison](../evidence/popl-offline-20261231/VAULT_RC_PRINCIPAL_REVIEW.json)
used the same 32 principal allocations with two sets of recipients.
The wallet wrappers ran in a local call simulation with two of three
owners' hash approvals. The unchanged outer budget is 24M with 25%
estimate padding. The recipient allowance was 180,000 gas.

| Proxy with 1.4.1 singleton | Safe `safeTxGas` | Outer estimate | Padded | Outcome at padded gas |
| --- | ---: | ---: | ---: | --- |
| Safe | 0 | 111,911 | 139,889 | Success, no payments attempted |
| SafeL2 | 0 | 129,498 | 161,873 | Success, no payments attempted |
| Safe | 7,000,000 | 7,293,017 | 9,116,272 | All 32 attempted |
| SafeL2 | 7,000,000 | 7,310,631 | 9,138,289 | All 32 attempted |

With `gasPrice=0` inside the Safe call, a positive `safeTxGas` affects
the minimum gas check. It does not impose an exact forwarding cap.
[Safe 1.4.1 implementation](https://github.com/safe-global/safe-smart-account/blob/v1.4.1/contracts/Safe.sol).
At 1.1M outer gas with a zero field, seven ordinary recipients were paid
or four mixed receivers deferred before stopping. The 7M comparison
reverted at that outer allowance with `GS010`. At sufficient gas the
ordinary group received 32 payments and the mixed group received two,
with 30 still owed. The largest observed trace used 5,908,153 gas.

Treat the 7M value only as a control. Review the exact authority, relayer,
gas and fee fields and simulate the complete wrapper for each selection.
Use the [per-ID check](OPERATOR_MANUAL.md#reconcile-a-safe-principal-payment)
after inclusion. The comparison used simulated approvals and projected
receipts. No production gas setting or complete fee was qualified.

## Cold RC1 entry and payout checks

[Recorded local estimates and diagnostics](../evidence/popl-offline-20261231/VAULT_RC_COLD.json)
use the published RC1 identity and request-local state overrides on isolated
Anvil. Each simulation starts cold. No transaction was submitted.

| Entry after a trade | RPC estimate | With 20% padding | Margin to 32M | Trace gas |
| --- | ---: | ---: | ---: | ---: |
| 0.055 ETH, activation 999 → 1,000 active NFTs | 22,721,557 | 27,265,869 | 4,734,131 | 21,419,700 |
| 7.571628495292943854 ZZZ, growth after transfer | 10,721,603 | 12,865,924 | 19,134,076 | 9,996,003 |

The [entry rehearsal](../rehearsal/popl-offline/rc_cold_entry.py) matched
the original 39 contract runtimes and five dependency runtimes to the
fixture. It used the prior independently computed LP and share results,
a main and residual position, an intervening transfer, a separate exact
approval and synthetic gas funding for the new owner. Both exact LP floors
passed at padded gas. Increasing either floor by one liquidity unit returned
`Slippage()` with no contract changes. The growth estimate excludes approval.
These cases do not bound every currency, trade, market or wallet.

| Direct distribution | RPC estimate | With 25% padding | Paid at padded gas | Paid / deferred at 24M | Trace gas at 24M |
| --- | ---: | ---: | ---: | ---: | ---: |
| 32 ordinary IDs | 75,454 | 94,318 | 0 | 32 / 0 | 3,609,231 |
| Same IDs after transfers to contracts | 75,454 | 94,318 | 0 | 2 / 30 | 5,855,349 |
| Remaining 30 incompatible contracts | 74,430 | 93,038 | 0 | 0 / 30 | 5,646,532 |

At the raw and padded estimates each call returned success without a
single attempt. At the explicit budget, each ID had a paid or deferred
event. The [payout rehearsal](../rehearsal/popl-offline/rc_cold_payout.py)
checked both amounts, recipient balance changes and remaining backing.
The original 180,000 per payment remained unchanged. The
[management replay](../rehearsal/popl-offline/rc_cold_payout_review.py)
reused those estimates and counts in a synthetic fee envelope. It flagged
partial results and refused zero progress. The [wallet draft comparison](OPERATOR_MANUAL.md#compare-the-final-payout-draft)
checks the final exported fields separately.

These are isolated estimates and simulated outcomes. Qualify actual
wallet overhead, receiver behavior, provider rules, posting and execution
fees at the intended deployment. Keep the existing guardrails. Earlier
measurements below retain their original ordering and state.

## Populated guarded V12 graph

[Local evidence](../evidence/v12-guard-graph-20261213/INDEX.json) for CF-DEP-01.
The 39-instance graph includes both guarded LP runtimes and 37 unchanged
fixed-artwork returns. [Archive verification](../evidence/v12-guard-graph-20261213/ARCHIVE.json)
checks the projection alone. Separate [operating reads](../evidence/v12-guard-graph-20261213/BINDINGS.json)
and [population](../evidence/v12-guard-graph-20261213/POPULATION.json) bind that
projection to the simulated market. This uses a preconfigured private genesis
with the prior operating seal bit. No constructor, deployment or seal ran.

Each [cold estimate](../evidence/v12-guard-graph-20261213/GAS.json) was rounded
up after padding, then checked by an exact padded call. Traces verify execution
and state changes. They do not supply the estimate.

| Direct call | Estimate | Padded gas | Space left |
| --- | ---: | ---: | ---: |
| Activate with ZZZ | 23,028,392 | 27,634,071 | 4,365,929 |
| Activate with ETH | 22,493,762 | 26,992,515 | 5,007,485 |
| Grow with ETH | 9,676,162 | 11,611,395 | 20,388,605 |
| Grow with ZZZ | 10,252,246 | 12,302,696 | 19,697,304 |
| Compound | 8,766,481 | 10,958,102 | 13,041,898 |
| Consolidate residual into same main | 8,991,421 | 11,239,277 | 12,760,723 |

Entry retains 32M with 20% padding. Maintenance retains 24M with 25%.
Both activations and the two maintenance branches start with 999 active.
Each growth follows the **same simulated ETH activation**, leaving the
entrant's exact ZZZ allowance intact until a ZZZ spend. Consolidation follows
a separate simulated pause (30,121 gas, padded 37,652). It uses checks 14,
forced mode off and stays paused. Compound keeps both positions.

[Accounting](../evidence/v12-guard-graph-20261213/ACCOUNTING.json) covers the
existing main increase, both actual debts, second leg, net shares, fee books,
4,094 LP allocation nodes and backing. Each view checks 1,000 NFTs against
ETH and 64 royalty currencies by storage and ticket arithmetic, plus ten
sampled EVM claimable reads. The earlier cohort has 1,499 weight units.
All 2,996 opening units per currency remain assigned to those NFTs even
though the final activation brings total weight to 1,500.
[Fault cases](../evidence/v12-guard-graph-20261213/FAULTS.json) defer one
currency on ZZZ activation or all 64 on ETH activation followed by ETH
growth. Restoring reads and simulating `syncAll()` recovered identical
allocations. The larger sync cost 9,881,528 padded gas under the lab's
24M/25% screen. [Eleven refusals](../evidence/v12-guard-graph-20261213/REFUSALS.json)
include four late minimum-liquidity failures with rollback.

The private rehearsal used two owners, one fixture sender in both operator
roles, a one-unit minimum for added liquidity, synthetic feeds, balances and
depth, no protocol fee and five previously matched external runtime bodies.
It does not establish support for arbitrary tokens, live checkout, production
permissions, or the costs of actual signer wrappers and Robinhood posting.
Re-estimate the exact outer call on the selected market with current fees,
authority, subscribers, price paths and both position modes. Never use these
fixtures as transaction templates.

### Reproduce the populated graph

Use Windows Python 3.11+, pinned Anvil 1.4.4 and solc 0.8.26, and a fresh
private scratch directory. Supply the original V12 constructor archive
(`$attempt`), its matching planner preview (`$plan`), the guarded compiler
streams (`$comparison`), private Q03 reconstruction and intents (`$q03`),
and the prior isolated [currency fixture](#reproduce-the-isolated-comparison)
(`$state`). Reuse admitted inputs. The scripts reject mismatched sources.
Never point them at a running service or a deployment.

~~~powershell
$g = "rehearsal/v12-guard-graph"
$e = "evidence/v12-guard-graph-20261213"
python -I -B "$g/compiler.py" --plan $plan --comparison $comparison --solc $solc --output "$scratch/graph.json"
if ($LASTEXITCODE -ne 0 -or (Get-FileHash "$scratch/graph.json").Hash -ne (Get-FileHash "$g/graph.json").Hash) { throw "Compiler graph refused" }
$archive = python -B "$g/archive.py" --attempt $attempt --comparison $comparison
if ($LASTEXITCODE -ne 0 -or ($archive -join "`n") -cne (Get-Content -Raw "$e/ARCHIVE.json").TrimEnd()) { throw "Archive refused" }
$pop = "$scratch/population"
$cap = "$scratch/cold"
$common = @("--anvil",$anvil,"--cache",$q03,"--population",$pop)
python -I -B "$g/population.py" --anvil $anvil --attempt $attempt --comparison $comparison --cache $q03 --currency-source $state --output $pop
if ($LASTEXITCODE -ne 0) { throw "Population refused" }
python -I -B "$g/controls.py" @common --comparison $comparison --output "$scratch/bindings"
if ($LASTEXITCODE -ne 0) { throw "Binding refused" }
python -I -B "$g/screen.py" @common --output $cap
if ($LASTEXITCODE -ne 0) { throw "Measurement refused" }
$hash = (Get-FileHash "$cap/gas.json" -Algorithm SHA256).Hash.ToLowerInvariant()
python -I -B "$g/audit.py" @common --capture $cap --sha256 $hash --output "$scratch/audit"
if ($LASTEXITCODE -ne 0) { throw "Accounting refused" }
$proof = "$scratch/audit/accounting.json"
$hash = (Get-FileHash $proof -Algorithm SHA256).Hash.ToLowerInvariant()
python -I -B "$g/refusals.py" @common --capture $cap --proof $proof --sha256 $hash --output "$scratch/refusals"
if ($LASTEXITCODE -ne 0) { throw "Refusal checks failed" }
python -I -B "$g/faults.py" @common --proof "$e/ACCOUNTING.json" --sha256 476b43700ff3a543d7102adf3eb96902d1b2de7ed8a7fecfcc51867e6ee12cf9 --output "$scratch/faults"
if ($LASTEXITCODE -ne 0) { throw "Fault comparison refused" }
~~~

Only private fixture setup executes local inputs. A new measurement obtains
both activations afresh. The recorded run reused two pinned captures from the
same graph after correcting a numeric nonce comparison. Compare the new
case results, state root, anchor and rights with the recorded values. The
reuse flag changes the gas file digest and therefore downstream proof hashes.
The fault comparator deliberately uses the original reviewed healthy proof.
Retain failed attempts privately and start a fresh output directory. Never
reuse a partial population or turn an account-only dump into a history backup.

## Guarded V12 increases

[Recorded calls and limits](../evidence/v12-guard-gas-20261213/INDEX.json)
cover CF-DEP-01. One fresh local estimate per call, rounded **up** after
padding, was followed by an exact padded call and trace. Remaining gas is
the cap less the padded estimate. The deltas compare only the four matching
archived entry estimates. No limits changed.

| Operation | Estimate | Increase | Padded gas | Remaining |
| --- | ---: | ---: | ---: | ---: |
| Activate, ZZZ | 23,040,017 | 21,351 | 27,648,021 | 4,351,979 |
| Activate, ETH | 22,505,052 | 21,351 | 27,006,063 | 4,993,937 |
| Grow, ETH | 9,685,178 | 21,017 | 11,622,214 | 20,377,786 |
| Grow, ZZZ | 10,261,592 | 21,018 | 12,313,911 | 19,686,089 |
| Compound | 8,772,359 | — | 10,965,449 | 13,034,551 |
| Consolidate residual | 8,997,363 | — | 11,246,704 | 12,753,296 |

The first four have 20% padding within 32M. Both maintenance calls have 25%
within 24M. These are Anvil estimates using the five external runtime bodies
matched at [Robinhood block 137304670](../evidence/v12-guard-dependencies-20261213/PINAX.json).
Balances, prices, pool depth and zero protocol fee are fixture conditions.
Only the executor and manager use the separately compiled guarded V12 code,
bound through seven compiler-defined immutable addresses each for each call.
The other contracts retain the earlier Q03 bitmap identities and mint logic.

Entry compared exact archived inputs at 999 and 1,000 active NFTs, 64 ERC-20
royalty currencies plus ETH, main and residual present. Growth uses the
original ETH activation as its predecessor. Across four calls the comparison
matched 443 ordered events and the selected dependency and ledger call results.
See the [populated graph](#populated-guarded-v12-graph) for a separate
per-NFT check with fresh V12 mints and the new allocation order.

Maintenance branches independently from 999 active. Compound retains both
positions. Consolidation follows a simulated governance pause and fresh custody
hash, closes and unlinks the residual and leaves the same main and pause.
Both reconciled holder liabilities, reserves, dust, idle, approvals and total
backing. The two roles share a fixture account. Minimum liquidity of one raw
unit and consolidation checks 14 with forced mode off are fixture inputs only.
[Two complementary tests](../evidence/v12-guard-maintenance-20261213/INDEX.json)
measured internal calls with packaged Permit2 and a test token. Their 18,819,198
padded hybrid opening excludes outer transaction overhead.

### Reproduce the isolated comparison

Use an isolated Windows workspace with Python 3.11+, pinned Anvil 1.4.4,
solc 0.8.26, the [comparison build](../rehearsal/v12-fee-accounting/check_candidate.py)
and the private original Q03 reconstruction, plan, intents, receipts and traces.
Supply the paths below from that offline review. Use a fresh private scratch
parent with several GB free. Never supply an existing node or operational state.
On a mismatch stop and retain the evidence. Never repin a failed fixture.

~~~powershell
$tools = "rehearsal/v12-guard-gas"
python -I -B "$tools/bindings.py" --comparison $comparison --solc $solc --output "$scratch/bindings.json"
if ($LASTEXITCODE -ne 0 -or (Get-FileHash "$scratch/bindings.json").Hash -ne (Get-FileHash "$tools/bindings.json").Hash) { throw "Bindings refused" }
python -I -B "$tools/fixture.py" --anvil $anvil --cache $q03 --scratch "$scratch/base"
if ($LASTEXITCODE -ne 0) { throw "Reconstruction refused" }
python -I -B "$tools/measure.py" --anvil $anvil --cache $q03 --comparison $comparison --reconstruction "$scratch/base" --output "$scratch/entry"
if ($LASTEXITCODE -ne 0) { throw "Entry refused" }
$state = "$scratch/entry/private-current.json"
$hash = (Get-FileHash $state -Algorithm SHA256).Hash.ToLowerInvariant()
python -I -B "$tools/maintenance.py" --anvil $anvil --cache $q03 --comparison $comparison --predecessor $state --sha256 $hash --output "$scratch/maintenance"
if ($LASTEXITCODE -ne 0) { throw "Maintenance refused" }
~~~

The reconstruction uses 986 archived prerequisite receipts and two empty
blocks on a disposable process. The projection omits the mined-transaction
lookup. Both consumers independently require the reviewed account and block
digest. Never use the projection for history, recovery or a live service.
Only fixture setup submits local inputs. Measured calls use transient overrides.
Keep raw files private and use new output directories after a failure.

Recheck [dependency and position controls](OPERATOR_MANUAL.md#qualify-guarded-v12-lp-increases)
on the exact intended graph. Obtain new cold estimates with the actual sender
or wallet wrapper, custody, currencies, price paths and fees. Include faults,
recovery, changed fee policy and both position modes. The operator still needs
the target block and transaction limits, posting and execution costs and the
separate funding ceiling before any release decision.

## V12 provider screen

At block 136674072, the [network RPC](../evidence/v12-operations-20261213/RPC.json)
and [Pinax](../evidence/v12-operations-20261213/PINAX.json) agreed on a 27,820
gas estimate for the specified StateView liquidity getter. Pinax traced 27,475
gas and returned [older state](../evidence/v12-operations-20261213/DEPENDENCIES.json)
94,614 seconds earlier. The network endpoint returned -32601 for tracing and
-32000 for the earlier state request. Treat these as individual observations.
Before admission, verify complete log coverage and failover at the same hash,
run exact PoPL calls on the selected graph and reconcile execution and posting
fees, outer wallet costs, padding and fee ceilings. A StateView getter gives
no PoPL gas budget or fee quote.

The source-current bitmap/payload7 Q03 real-Access/Registry graph now passes four
NEW cold ETH/ZZZ opening/growth profiles at1,000 minted NFTs/64 ERC20 royalty
currencies plus ETH/two LPs. Worst estimate23,018,666 pads to27,622,400 with the
full20%, leaving4,377,600 below32M. Exact padded calls, traces and included local
receipts pass; actual receipt gas does not replace estimates. The earlier
simplified-control bitmap25,588,224/30,705,869 and frozen F6 failures retain their
different source/fixture scopes. Legacy12M defaults, padding and fee gates are
unchanged. This is isolated local execution, not Robinhood complete-fee/provider
approval. [All four measurements and limits](https://github.com/ABEF/AAA/blob/ed636580b72875d9f69d8d3cf1ec5d71b553fc2e/reports/CURRENT_REVIEW.md#q03-real-contract-composition-follow-through).

Five NEW real-control faulty-currency/aged-accounting Entry profiles also pass;
their worst full20% padded gas is26,850,183. The earlier healthy27,622,400 remains
the larger known requirement, with4,377,600 below32M. Selected actual royalty
claims retain12M/full20%; synchronization24M/full25%. Different states are not
an optimization gain or approval of every future workload. [Fault/recovery and
aged-state scope](https://github.com/ABEF/AAA/blob/ed636580b72875d9f69d8d3cf1ec5d71b553fc2e/reports/CURRENT_REVIEW.md#q03-faulty-currency-recovery-and-aged-accounting).

[Current manual reference-venue measurements](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/manual-reference-swap-fix-20261115/REVIEW.md) use the fixed
source and actual local CLI/receipts. Worst exact25% padded manual gas16,315,867/24M;
this supersedes the earlier non-reference manual row only for these controlled
new-source cases. Keep12M defaults, full padding and fee/caller limits. These
Anvil31337 execution measurements do not quote complete Robinhood4663 fees or
approve provider, maximum workload, configuration adoption or deployment.

The [isolated manual C/D rehearsal](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/manual-recovery-rehearsal-20261115/REVIEW.md) adds actual local
governance receipts with full25% padding. These are execution-gas measurements
on Anvil31337, not Robinhood4663 complete-fee quotes or provider admission.

| Controlled manual action | Estimate | Exact25% padded transaction | Receipt gas used |
| --- | ---: | ---: | ---: |
| Active C14, existing-main consolidation | 10,233,104 | 12,791,380 | 9,388,004 |
| Active D14, whole replacement | 10,408,641 | 13,010,802 | 9,520,341 |
| Parked D14, retained financial guards | 8,822,193 | 11,027,742 | 8,181,893 |
| Parked D0, explicit oracle-outage scenario | 3,007,714 | 3,759,643 | 2,626,114 |

24M is the reviewed ceiling, not charged gas. The actual transaction uses its
exact padded estimate; worst remaining ceiling margin10,989,198. D0 has a
different selected safeguard mask and is not a cheaper substitute for14. The
unchanged12M default would not admit the full padded Active C/D calls. This
rehearsal neither raises defaults nor approves any production fee ceiling.


The [broader external RPC campaign](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/predeployment-qualification-20261113/REVIEW.md)
now proves independently derived genesis and all13 existing RPC checks through
a paced helper call. Specific historical state/logs and tiny code-only override
simulation work. Full-work provider caps/plan, real financial inputs, exact current
launch-state operations and complete Nitro fees remain unqualified. No old gas
operation/test was repeated and no budget or provider is adopted.

This is an operator review procedure, not a deployment or provider-adoption instruction. Keep the activation/unsigned-review default of 12 million gas, the keeper's separate configured limits and the public signing restriction. Contract sealing does not change backend gas settings.

## Current evidence

The [current RPC/fee review](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/rpc-fees-20261113/REVIEW.md) finds a positive
tracing witness at the documented public Pinax endpoint
`https://robinhood.rpc.pinax.network`, chain4663. A discarded `approve(0)` call
returns the actual expected Approval log through unchanged `callTracer/withLog`
validation at a rechecked canonical hash. Cheap calls/estimates accept20M/24M
gas fields, and unknown hashes reject. This qualifies the observed interfaces,
not effective full-work gas capacity, archive reliability, a service plan or
production adoption. The later full-profile milestone is linked above.

The same campaign reads actual NodeInterface posting components for the ten
previously captured payloads, a complete harmless approval estimate and genuine
ordinary receipts. Posting fees are nonzero; earlier zero snapshots were not a
permanent waiver. PoPL itself is undeployed: these component observations do
not supply complete mainnet PoPL quotes or approve operator spending limits.

The [earlier read evidence](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/gas-feasibility-20261111/network/REVIEW.md)
establishes32M execution parameters despite the synthetic `1 << 50` header.
BlockVectra's public tier has a900-block history limit and rejects hash-state/
tracing; Daybreak accepts cheap hash calls but lacks tracing. Their failures
remain preserved, without weaker fallback or automatic provider adoption.

## Compact V11 read-only fee qualification

V10 remains the baseline. The compact V11 three-NFT native-v4 rehearsal supplied
109 captured coordinator envelopes (94 shared, nine commit and six funded-abort
tail). All 49 distinct unsigned call inputs received Robinhood posting quotes
through Pinax `NodeInterface.gasEstimateL1Component` at canonical block
136,036,658 on 12 December 2026 at 03:31:23 UTC. The prospective base fee was
20,078,000 wei/gas. Posting gas and estimated L1 price were both zero. Four of
the same inputs returned positive posting prices at historical block
113,263,446 (7,601,580,000–33,563,590,000 wei per call). Refresh the quote
for every operation. [Captured observations](../evidence/canonical-v11-robinhood-20261212/INDEX.json).

Both chain execution parameters were 32M. The highest local direct V11
estimate was 4,631,007, or 5,788,759 gas with full 25% padding. The public
observations do not establish that the RPC can execute the largest real page.
The 1,000-NFT fixtures measured call-frame gas. They did not supply exact
Robinhood transaction envelopes for either path.

Before any V11 freeze, rehearse both paths with two matched V11 peers and
review the runtime bindings, authority/relay envelope, row counts, backing and
starting state. Model each dependent operation at its actual predecessor state,
including funding and return legs. During a separately approved handoff, refresh
each exact estimate and simulation after the preceding step reaches the
reviewed finality. Keep the 24M ceiling and full 25% padding:
`paddedGas = ceil(estimateGas * 125 / 100)`. A 24M ceiling therefore admits at
most 19.2M inclusive estimated gas before any tighter chain or provider bound.
Keep the operator's separate fee and liquidity limits. Budget preparation and
parking separately and include the shared import prefix once in each possible
outcome. Reconcile the next cursor and roots before preparing dependent calls.

For a posting-only quote, at the same canonical hash use the exact unsigned
envelope and call `gasEstimateL1Component(to,false,data)` at virtual
`0x00000000000000000000000000000000000000c8`. Multiply its posting gas by
its own prospective L2 base fee. A complete inclusive estimate already contains
the posting gas. Verify the provider's execution result, runtime and request
capacity before using its complete estimate for the fee budget.

### Estimate both V11 terminal paths from exact state

Pinax's direct `eth_estimateGas` accepted combined storage and timestamp
overrides for a harmless 23,476-gas call. Changing the clock or omitting the
storage word correctly reverted. A separate trace returned the expected
timestamp, and a two-call unsigned simulation preserved its intermediate write.
These controls establish method behavior for small requests. The earlier
`gasEstimateComponents` control ignored the outer state override on official
Robinhood and dRPC. The documented Nitro node's estimator forwards neither
override through `gasEstimateComponents`. [Exact-state follow-through](https://github.com/ABEF/AAA/blob/ed636580b72875d9f69d8d3cf1ec5d71b553fc2e/reports/CURRENT_REVIEW.md#compact-v11-exact-state-fee-follow-through) ·
[NodeInterface implementation](https://github.com/OffchainLabs/nitro/blob/v3.11.2/execution/nodeinterface/node_interface.go#L467-L486).

1. Use confirmed deployed state or an owned, isolated Robinhood-compatible
   Nitro node with verified chain ID, ArbOS version, fork rules, execution
   parameters and precompiles. Keep private state and signer recovery separate.
   Record the exact source and destination bindings, accounts, clocks and
   configuration. Verify a positive-posting Nitro fee witness before relying on
   a new private environment's fee calculation. [Robinhood node requirements](https://docs.robinhood.com/chain/run-a-full-node/).
2. Authenticate the parked snapshot before loading it. For the retained
   matched fixture, verify block 188, then the retained settled and imported
   roots at blocks 195 and 282. Derive and check intermediate states from the
   ordered envelopes. Keep the two branch tails independent at completed import.
   A receipt proves inclusion in its recorded block. Reconstructed states need
   their own provenance when the original predecessor header is absent. If the
   replay cannot prove inclusion, preserve that attempt and stop advancing the
   cursor until the original transaction state is reconciled.
3. Before each transition, estimate its exact outer call, including any
   governance wallet wrapper, value and sender. For a synthetic state, use
   direct `eth_estimateGas` with the exact canonical hash, reviewed state and
   execution clock. Record the predecessor hash and the simulated inclusion
   clock separately. Stop if the provider ignores a required override or
   falls back to an estimator that omits it. Independently trace the expected
   path and reconcile each phase, cursor, root, holder right and backing leg.
   Receipt-like simulation gas helps validate the replay. Use the inclusive
   direct estimate to apply the gas ceiling.
4. Require the exact estimate to fit 19.2M before full 25% padding, the padded
   limit to fit 24M, and the reviewed fee ceiling to fit the operator's funding
   limits. Record posting as a component of the inclusive estimate once. Use
   `paddedGas × maxFeePerGas` for the network-fee reserve and fund any outer
   transaction value separately. Recheck live estimates and the fee basis before any
   separately approved operation.

The private rehearsal would qualify the reproduced fixture under reviewed
target rules. Provider capacity, live addresses and full operating dimensions
still need separate proof. Keep V10 as the baseline.

### Admit an isolated Nitro runtime and fee model

The isolated Ubuntu host ran the publisher's Linux amd64 Nitro
`v3.11.3-beb2108` with ArbOS 61 and 32M transaction and block parameters.
The portable binary and consensus files were verified against the publisher
image manifest. For an ArbOS 61 lab use 3.11.3 or a separately validated newer
runtime. Robinhood's published startup example still names 3.11.2.
[Elara version requirements](https://docs.arbitrum.io/run-a-node/arbos-releases/arbos61).

Use a fresh private data directory, an unprivileged user and a network
namespace containing only loopback. Keep the driver in that same namespace
with a read-only RPC method list. Disable both sequencers, forwarding, feeds,
batch posting, validation and the L1 reader. Use a sanitized chain profile and
the genesis file's `serializedChainConfig` field. Keep the signer separate
and stop the unit when the evidence is captured.

Read both pricing components back before qualifying fees. The standalone
node returned 100,000,000 wei/gas as its base floor and 50,000,000,000 wei per
posting data unit despite the supplied historical initialization value.
Its identity-call estimate was 1,330,152 inclusive gas, including 1,297,450
posting gas. The runtime refused a direct override of the protected ArbOS
state address. Keep that refusal and use a supported, independently verified
historical pricing environment before interpreting the lab fees as Robinhood
pricing. Never use the standalone bootstrap rate as the launch fee budget.

For restored Anvil 1.4.4 files, verify the original source-model state root
including the recorded zero cache leaves. Then independently reconstruct the
canonical EVM application projection for Nitro. Check all account balance,
nonce, code-hash and storage-root fingerprints after import. A whole-block
Nitro root includes ArbOS state. Compare the application projection
separately. Keep snapshot data and derived overlays private.

### Review the measured V11 branch fees

The three-NFT matched fixture passed both paths on isolated Nitro. The
largest inclusive estimate, 9,704,507 gas, pads to 12,130,634 under the 24M
ceiling. Commit totals 0.0554737238 ETH and funded abort totals 0.0546666435 ETH
at the private bootstrap rates. These totals count the shared import once per
outcome. Use the actual workload and approval envelope in a subsequent
review. [Measured paths](https://github.com/ABEF/AAA/blob/ed636580b72875d9f69d8d3cf1ec5d71b553fc2e/reports/CURRENT_REVIEW.md#verified-v11-nitro-commit-and-funded-abort).

For a Robinhood-rate projection, estimate execution directly in the isolated
replay with `skipL1Charging:true` and validate that flag with a positive
posting control. Run the separate padded execution validation with normal
fee charging. Use a rechecked Robinhood hash for the prospective L2 gas
price and L1 posting parameters. At a proven zero posting rate, multiply the
separate execution-only estimates by that prospective price. If posting is
positive or unavailable, obtain exact posting and inclusive quotes for the
reviewed outer envelope. A subtractive posting preview can use a different
estimator path. [Nitro estimation guide](https://docs.arbitrum.io/arbitrum-essentials/how-to-estimate-gas).

At the observed 20,002,000 wei/gas prospective price and zero posting,
the fixture cost projects to 0.006321943571144 ETH for commit and
0.006284873404498 ETH for funded abort. Reserve estimates using full 25%
padding are separate. Refresh the actual provider, complete fees and
execution evidence before approving a real handoff.
[Branch fee formulas and anchor](../evidence/canonical-v11-nitro-replay-20261212/BRANCH_FEE_SUMMARY.json).

### Recovered 1,000-NFT V11 calldata and fee screen

The retained archive reconstructs all 7,303 rows for each tested sparse and
dense V11 fixture and reproduces their source and destination commitments.
Largest coordinator calldata is 3,684 bytes for sparse and 16,164 for dense.
The dense call exceeds the earlier posting probe's 4,000-byte harness limit.
Review the actual body and response allowance for the intended endpoint.

| Fixture | Commit calls | Funded abort calls | Peak padded planning gas | Commit fee screen | Abort fee screen |
| --- | ---: | ---: | ---: | ---: | ---: |
| Sparse | 1,849 | 1,846 | 5,565,449 | 0.03536529 ETH | 0.03532947 ETH |
| Dense | 2,791 | 2,788 | 5,633,909 | 0.05636619 ETH | 0.05633037 ETH |

These are planning figures using measured call-frame gas, recovered standard
intrinsic calldata gas and the historical 20,002,000 wei/gas zero-posting
anchor. The aggregate fee screens precede padding and exclude preparation,
parking, separate claims and cutover. The archive has no full predecessor
world states, exact outer authority envelopes or top-level receipts for these
fixtures. A direct estimate still needs a source-matched predecessor, complete
transaction and verified provider fee inputs. [Measurement scope](../evidence/canonical-v11-maximum-screen-20261212/MAXIMUM_ENVELOPE_SCREEN.json).

## Read the limits before choosing a budget

Use one recent numbered block, record its hash, read the precompiles at that block, and recheck the same header afterward. Complete the sequence within the provider's history window. Respect its request-rate limit; do not repeatedly retry access denials or a non-retryable history error.

These PowerShell examples use the public, uncredentialed candidate only. They do not change a service configuration and do not sign or send transactions:

```powershell
$publicRpc = 'https://robinhood.rpc.pinax.network'
cast chain-id --rpc-url $publicRpc
$anchor = cast block-number --rpc-url $publicRpc
cast block $anchor --json --rpc-url $publicRpc
```

Proceed only if the chain is 4663. Keep the returned anchor number and hash. Read the exact interfaces at `0x000000000000000000000000000000000000006c`:

```powershell
$gasInfo = '0x000000000000000000000000000000000000006c'
cast call $gasInfo 'getMaxTxGasLimit()(uint256)' --block $anchor --rpc-url $publicRpc
cast call $gasInfo 'getMaxBlockGasLimit()(uint64)' --block $anchor --rpc-url $publicRpc
cast call $gasInfo 'getGasAccountingParams()(uint256,uint256,uint256)' --block $anchor --rpc-url $publicRpc
cast call $gasInfo 'getPricesInWei()(uint256,uint256,uint256,uint256,uint256,uint256)' --block $anchor --rpc-url $publicRpc
cast block $anchor --json --rpc-url $publicRpc
```

These are command templates matching the published interfaces; they were not executed as a new test. The evidence campaign used equivalent bounded JSON-RPC calls. Compare both returned headers; reject an anchor mismatch or unavailable data. Do not substitute a later block silently.

| Item | What to check |
| --- | --- |
| Transaction execution parameter | Use the explicit getter, not header `gasLimit`. |
| Block execution parameter | Treat it separately from transaction allowance and pricing throughput. |
| Legacy accounting tuple | Exact reference implementation returns speed / block / block. The middle word is not a second transaction cap. |
| ArbSys version | Reference Nitro adds 55 to its internal version: observed 116 implies 61, not initial-config 51. |
| Pricing constraints | Targets/windows/backlogs influence pricing, not maximum transaction execution. |
| Provider gas ceiling | Obtain documented/reviewed call and estimate caps; a small getter succeeding proves neither. |
| Native fee quote | Separate pinned base fee, later gas-price read and complete-operation estimate. |

The [reference source and observed values](../reports/gas-feasibility-20261111/network/LIMITS.json) distinguish initial configuration, software documentation and live reads. A precompile/runtime code read alone does not prove all methods or versions: NodeInterface `0xc8` is virtual and may have no EVM code.

## Qualify the actual PoPL operation

1. Use the exact fresh runtime profile, source/configuration pins, entry calldata, representative state, assets, routes and feeds. A successful empty transfer or getter does not qualify activation, growth, claim, rebalance or exit.
2. Estimate/simulate the complete operation on the approved local fork and validate target execution/data-fee semantics. Do not deploy or submit a public transaction as part of this read-only procedure.
3. Keep the reviewed gas budget below the applicable live transaction/block execution parameters and provider caps; use a conservative gas-field ceiling no greater than the observed 32 million unless separately reviewed target semantics justify a different envelope. A synthetic header bound alone is insufficient.
4. Preserve full **20% headroom** for explicit activation/transaction policy2 and **25% padding** for keeper/manual LP maintenance reviews, reviewed network-fee ceilings, all financial guards and explicit matching consumers. Legacy policy1 keeps its original advisory-padding behavior. Do not raise a budget automatically when simulation fails.
5. Account for throughput: an expensive operation can consume a significant portion of block execution capacity. Multiple concurrent website users do not imply simultaneous chain inclusion. Qualify queueing, timeout, retry and recovery behavior separately.

Optional activation `schema:2` uses decimal-string `fee_policy.max_gas_limit` and `fee_policy.max_network_fee_wei`, with a matching website `activation_policy_schema:2` and reviewed configuration hash. The engineering maximum is not chain/provider approval. See [activation preparation](ACTIVATION_PREPARATION.md) and [operator settings](OPERATOR_MANUAL.md#unsigned-activation-gas-settings). Defaults stay unchanged; this guide does not install or adopt a new configuration. Preserve existing journals and pending operation identities through any later authorized rollout.

The explicit [20M/24M candidate package](../reports/gas-profiles-20261113/backend/profiles.template.json)
and [operator procedure](OPERATOR_MANUAL.md#gas-profiles-20m-24m) keep activation
and maintenance policies separate. Website `limits.gas` must equal the configured
activation ceiling exactly, even when the confirmed block imposes a smaller
effective cap. Null fee approvals and unsigned profiles are not deployable policy.

The [earlier provider review](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/gas-profiles-20261113/network/REVIEW.md)
retains the Daybreak/BlockVectra scope. The later
[Pinax witness and fee observations](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/rpc-fees-20261113/REVIEW.md) add
actual trace logs and fee-component evidence, without turning the earlier local
20M/24M estimates into complete target-chain quotes. Never estimate an empty
mainnet account at a recorded local Entry address and call that a PoPL result.
Verify deployed runtime/bindings and exact current operation state first.

## Calculate fees without double counting

Robinhood's [fee guide](https://docs.robinhood.com/chain/gas-and-fees/) and [Arbitrum estimation guide](https://docs.arbitrum.io/arbitrum-essentials/how-to-estimate-gas) describe a total estimate containing execution plus the L1 posting component expressed in L2 gas. For a provider confirmed to follow those semantics:

`estimated total ETH = complete estimated gas × reviewed wei-per-gas / 10^18`

Do not add the posting fee again to an already-inclusive estimate. NodeInterface
`gasEstimateComponents` returns total gas, posting gas, prospective L2 base fee
and estimated L1 price; total already contains posting. Its prospective price
can differ from the inclusion header or a later `eth_gasPrice`. The L1-only
method can inspect calldata without executing PoPL; it cannot provide the
missing full-operation execution estimate. Apply refreshed fee ceilings and
full20%/25% padding to a complete estimate. Neither the gas ceiling nor a local
benchmark multiplied by a live price guarantees final fees or inclusion.

Nitro may ignore priority fees. The observed nonzero-tip receipt pays only its
canonical base fee; using generic Ethereum base+tip would overstate daily spend.
The explicit future-only [zero-tip keeper profile](OPERATOR_MANUAL.md#robinhood-rpc-fees)
avoids that mismatch by requiring type2 with signed priority0. It does not
reinterpret existing pending fee reviews, approve a gas-price/day budget or
adopt a live provider. See the archived review for exact source and receipt scope.

Provider rotation, budget changes and source publication require separate reviewed configuration/consumer adoption. They do not authorize public signing, deployment, service restart, existing Anvil changes or website rollout.

## RPC qualification procedure

Use the [V12 provider task](../TODO.md#p05) for status and
[the archive](https://github.com/ABEF/AAA/blob/ed636580b72875d9f69d8d3cf1ec5d71b553fc2e/docs/RPC_PREPARATION_QUALIFICATION.md) for older tracing and constructor samples.

For wallet reads use the separate [V12 provider screen](OPERATOR_MANUAL.md#screen-a-robinhood-wallet-provider).
Start with the offline `capacity.py` check against both [current workloads](../TODO.md#wallet-qualification).
Count all methods inside each POST. Verify that every fresh connection
can carry a chain check and its following request on the same socket.
A provider that closes after every check cannot qualify.
For a provisioned regional endpoint use `--wallet --transport` to check
direct TLS reuse, summary, earnings and royalty programs, historical token
state, code and a log. The older `--proofs` covers only summary and earnings.
The fourth helper requires separate validation against all 105 direct getters
on the reviewed V12 contracts. [Ubuntu regional samples](https://github.com/ABEF/AAA/blob/ed636580b72875d9f69d8d3cf1ec5d71b553fc2e/reports/CURRENT_REVIEW.md#v12-regional-archive-checks)
exclude the public Frankfurt plan on quota. Neither that route nor the
Pinax compatibility sample establishes capacity for full V12 views.
Verify plan limits and compute billing before any authorized complete trial.
Tracing, live fees and keeper readiness require their own checks.

For [request-scoped connections](FRONTEND_API.md#connection-reuse-and-paired-v12-reads),
confirm direct verified TLS, HTTP/1.1 persistence, supported framing,
two simultaneous groups per worker and peak bursts across workers.
Verify fresh header pairs, mixed-width LP getters and six helper calls
per POST with the real provider. Fewer HTTP exchanges do not reduce
billing based on individual RPC methods.
Allow for retries and connection churn across requests. A quota refusal
stops the view. Do not retry around it. Artificial delay on loopback
does not measure remote compute cost, TLS setup time or provider queues.

The existing `keeper.probe` has two explicit read-only profiles. Neither approves
a provider, deployment, signer or release. It can run before PoPL contracts exist.
The [production observer](PRODUCTION_PREFLIGHT.md) remains the separate check for
the actual deployed PoPL bindings and inventory.

| Profile | Observations |
| --- | --- |
| `keeper_v1` (existing default) | Fresh heads, common confirmed block, canonical-hash call/code/storage reads, explicit missing-block rejection, gas-price observation, safe/finalized tags and bounded ordinary receipts. |
| `activation_api_v1` | All of the above, plus the independently reviewed genesis and probe-token runtime, and an actual `callTracer`/`withLog` event witness at the same canonical block hash. |

## Observed tracing candidate and scope

These are historical identity pins for the read-only probe. The supplied
token exercises RPC behavior only. Revalidate the chain and expected
runtime against independent sources before relying on them.

| Reviewed public identity | Exact value |
| --- | --- |
| Mainnet genesis | `0xaad15f3d702aaea00caf3e9bb56395efe9127bc3b31b24921abf1eee3409305c` |
| Probe token (not a contribution asset) | `0x0bd7d308f8e1639fab988df18a8011f41eacad73` |
| Probe runtime Keccak256 | `0x5706be52f64875fee65a2cec0d80e47a23d8793cbe85d214b48445e2d05f5353` |

Review the [proof and limitations](../reports/predeployment-qualification-20261113/rpc/IDENTITY_PROOF.json),
including the null L1 deployment receipt and separate-provider trust; this is not
a locally verified consensus/genesis rebuild. Never derive the expected pin
from the candidate endpoint merely to make the check pass.

## Prepare public identity and private endpoint configuration

Use one to eight reviewed URLs in a private JSON file containing `chain_id` and
`rpc_urls`. External endpoints require HTTPS; HTTP is allowed only on loopback.
Keep credentials outside Git and reports. Do not place wallet keys in this file.
The CLI rejects duplicate JSON keys, nonfinite numbers, files over 64 KiB,
ambiguous arguments and an output path equal to the input configuration.

For the preparation profile, independently establish:

- The expected genesis hash of the intended network, not a value copied from
  the endpoint under test merely to obtain a pass.
- An already deployed, reviewed ERC20 probe address and its exact runtime
  Keccak-256 hash. Choose a token that implements ordinary `approve` and emits
  the standard `Approval` event. A proxy runtime alone does not review its
  implementation, administrators, token safety or future upgrades.
- A bounded getter on that token for the existing canonical-state read probe.
  `0x18160ddd` is `totalSupply()`; do not assume every target implements it.

Robinhood mainnet is chain 4663 and its testnet is 46630. The
[official connection guide](https://docs.robinhood.com/chain/connecting/) recommends
archive access for historical reads and warns that public endpoints are
rate-limited and unsuitable as a production-service plan.

## Run the opt-in read-only probe

Replace the uppercase values below with reviewed public identifiers:

```sh
python3 -m keeper.probe --config PRIVATE_RPC_CONFIG.json --profile activation_api_v1 --address REVIEWED_ERC20_ADDRESS --calldata 0x18160ddd --genesis-hash REVIEWED_GENESIS_HASH --runtime-hash REVIEWED_RUNTIME_HASH --output var/rpc-preparation-observation.json
```

Optional `--request-interval-ms 1500` sets a reviewed minimum start-to-start
interval for each actual HTTP request, including internal chain checks. Exact
integers0–5000are accepted; omission/default0 preserves no pacing and the old
report shape. Pacing consumes the original90-second endpoint budget; a large
interval may prevent the profile finishing. It never increases a deadline or
retries an access refusal. HTTP401/403/429 and sanitized RPC rate-limit errors
stop further requests to that endpoint; other explicitly configured endpoints
remain independent. The timeout is clamped to remaining time, but DNS/headers
still need operating-system/process supervision. No public run of this new
source or provider acceptance is claimed.

Optional `--confirmations` and `--receipt-blocks` retain the existing defaults of
12 and bounds of 1-1000 and 1-32. The tool never discovers a key, submits a
transaction, signs, starts a service or modifies a journal. Running the command
does make read RPC requests and may consume the provider's API quota.

The extra witness simulates `approve(probeAddress, 0)` with zero ETH from a fixed
public probe address, using `eth_call` and `debug_traceCall`. Both simulations
discard state. No allowance is actually created or revoked. No state override,
user balance, user approval or PoPL runtime is needed. The reviewed token runtime
must match before tracing proceeds.

The trace must describe the exact caller, target, calldata, zero value, successful
return and bounded gas, and contain exactly the expected `Approval(0)` log with
the correct emitter/topics/data. A standard proxy may emit it in a child frame.
Accepting `withLog: true` on a getter that emits nothing is insufficient evidence
that the provider supplies the logs required by activation preparation. See
[Geth's tracer specification](https://geth.ethereum.org/docs/developers/evm-tracing/built-in-tracers).

## Interpret failures and retain evidence

A failed required check keeps `compatibility_checks_passed` false. A missing
reference header on one endpoint is recorded without hiding subsequent endpoint
results. Outputs contain endpoint indices, public probe identities, fixed
diagnostics and sanitized remote error codes/reasons; they omit endpoint URLs,
credentials and raw provider error messages. Redirects are refused even on the
same host. Each endpoint permits at most 100 logical RPC calls, refuses new
calls or late results beyond its90-second deadline, at most200actual posts,
and remaining-time-clamped transport timeouts. This is not a hard wall-clock process watchdog: an in-flight transport
can take longer to return before its result is rejected. Receipt sampling remains
limited to three ordinary receipts.

The unknown-hash test passes only after an explicit recognized unavailable-block
JSON-RPC error. A timeout, rate limit, unsupported parameter or ambiguous error
is a failed/unavailable observation. Unknown provider wording requires review;
do not relabel an outage as successful rejection. This follows the
[EIP-1898 missing-block requirement](https://eips.ethereum.org/EIPS/eip-1898).

The CLI returns zero only when all scoped endpoint checks pass. Preserve the
report, exact probe-source hash, reviewed pins, chosen confirmation policy and
observation time. Configuration/argument rejection does not replace an older
report. A completed failed capability observation is intentionally saved with
its result false. Publication uses an atomic replacement; if a filesystem error
is reported during publication, inspect the artifact rather than assuming that
the old or new version is durable. Do not present older evidence as fresh.

Even a pass is not independent provider approval, consensus/finality proof,
uptime, full archive/log completeness, fee-accounting qualification or a
successful PoPL financial operation. A malicious provider can fabricate
self-consistent replies. Rehearse actual current-version activation/growth,
claims, gas, outages and recovery against the reviewed deployment, and obtain
independent operational approval before real funds. Track those remaining gates
in the [central Todo](../TODO.md#task-host-services).
