# Selected Robinhood ETH / ZZZ pool

## Rebalance depth at 1, 5 and 40 ETH

**No alternate venue qualified at Robinhood block 137,590,000** (14 December
2026, 04:39:49 UTC). Keep the launch choice open. The
[market screen](../evidence/v12-venues-20261214/INDEX.json) checks an
external swap for a ±25% main with optional residual. The 1, 5 and 40 ETH
values describe the entire bucket, including both assets. A rebalance swaps
only enough of the excess asset to restore the required main allocation.

### Current snapshot

Both public RPCs agreed on the [102 pool keys and current states](../evidence/v12-venues-20261214/POOLS.json)
from genesis through the pinned block on the [official v4 manager](https://developers.uniswap.org/docs/protocols/v4/deployments).
Seven use hooks. Another 48 have static LP fees at or above the study's
200 bps venue ceiling. Exclude the supplied LP destination, which still
had no active liquidity. Of the 46 external candidates, 42 had no open
liquidity anywhere in their reconstructed tick books. Four remained.

| Native ETH/ZZZ pool ID prefix | All-in fee | ETH per ZZZ relative to comparison price | ETH input to first gap or 2% own-spot limit | ZZZ input to first gap or 2% own-spot limit |
| --- | ---: | ---: | ---: | ---: |
| `0x012aa49a` | 1.0999% | 7.3517× | 0.101250 | 0.000164 |
| `0x19820dbe` | 1.1013% | 2.2592× | 0.006826 | 0.003686 |
| `0x9fa18577` | 1.1008% | 0.9976× | 0.002617 | 925.990 |
| `0x07ee2b09` | 1.1005% | 1.3340× | 0.000000036 | 0.009540 |

The comparison mark was 0.000002776285 ETH per ZZZ from the separate hooked
market `0x6538…391f`. It supplied research units only. It is ineligible as
a V12 execution venue and has no independent reference approval. The two
providers observed the same chain, so they cannot establish independent
prices. These capacities use each pool's own starting price and the contract's
raw spot-ratio check before output floors. Only `0x9fa18577` was within the
initial comparison band. Repeating the economic screen at each venue's own
mark also produced no passing case.

For the closest pool, these are [actual read-only quotes](../evidence/v12-venues-20261214/QUOTES.json)
for the first fee-aware swap estimate. Tick rounding put the modeled trigger
cases at 92.53% of the upper side and 86.20% of the lower side. Both clear
the 85% threshold while the old main is still active.

| Bucket value | ETH offered | ZZZ quoted | Shortfall at comparison mark, fees included | Reverse ZZZ offered | Reverse result |
| --- | ---: | ---: | ---: | ---: | --- |
| 1 ETH | 0.238868 | 44,269.62 | 48.55% | 87,530.76 | Incomplete input |
| 5 ETH | 1.194338 | 75,730.18 | 82.40% | 437,653.80 | Incomplete input |
| 40 ETH | 9.554704 | 89,654.49 | 97.40% | 3,501,230.43 | Incomplete input |

Loss percentages round upward to a basis point. The second direction is a
separate inventory scenario. Neither direction was submitted. Across the four
pools both providers agreed on 80 probes including whole-size and small
controls. The tick model matched all 31 positive outputs exactly. The other
49 returned the [Quoter's incomplete-input error](https://github.com/Uniswap/v4-periphery/blob/main/src/base/BaseV4Quoter.sol)
bound to the requested key. A generic RPC error would be inconclusive.

**Could a smaller trade succeed?** The [independent capacity check](../evidence/v12-venues-20261214/BOUNDS.json)
gave the aligned venue every advantage. Keep all original inventory and
credit both maximum outputs within the reference band for free. Even then,
the most favorable 1 ETH case could place less than 0.174 ETH in the main.
Retaining 97% of the inventory and deploying 60% of that requires about
0.582 ETH. All twelve cases failed this upper bound. Changing the timer or
increasing the quote search count cannot repair this snapshot.

### Earlier rebalance attempts

We recovered the [previous 85% / 12h path](LP_EXECUTION_POLICY.md#historical-eth-and-zzz-replay)
without changing prior positions, clock or accumulated compound. All 154
refused points for each starting size needed ZZZ → ETH. We paired each with
the last observed primary block at or before the check. The single archive
provider returned [540 canonical historical slots](../evidence/v12-venues-20261214/ARCHIVE.json)
for alternatives with open positions. Calculated active liquidity matched
all 154 rotating direct samples. No alternate passed at any of the 462
inventory snapshots. Each substitution is independent. A successful trade
would change later inventory. The current two-way scenarios cover directions
absent from that historical sample.

| Starting LP value | Estimated ZZZ input at historical marks, in ETH equivalent |
| --- | ---: |
| 1 ETH | 0.1250–0.2861 |
| 5 ETH | 0.6309–1.4311 |
| 40 ETH | 5.0927–11.4571 |

These size estimates assume an aligned zero-impact route charging 10,999 ppm.
The actual history screen uses each alternative's own fees and liquidity.
The service decision time may follow its anchored observation by up to 300s.
The single archive source, reference quality, gas and actual inclusion still
need independent qualification.

### What to look for next

A [synthetic depth control](../evidence/v12-venues-20261214/RESULTS.json)
kept both prices aligned initially, used the closest venue's 11,008 ppm fee
and held active liquidity constant across the execution band. We varied
virtual ETH reserves in whole multiples of bucket value. The first passing
multiple in this grid was 38 for all four inventory cases at each size.

| Bucket | ETH needed when all ETH | ZZZ needed when all ZZZ | Virtual ETH side of passing control |
| --- | ---: | ---: | ---: |
| 1 ETH | 0.27161 | 123,915 | 38 ETH |
| 5 ETH | 1.35804 | 619,573 | 190 ETH |
| 40 ETH | 10.86435 | 4,956,581 | 1,520 ETH |

Use these as order sizes for further screening. Virtual ETH is active liquidity
times 2⁹⁶ divided by the square-root price in Q96, expressed in ETH units.
It does **not** specify a deposit, a universal minimum or a TVL requirement.
Tick boundaries, initial price differences, other LP withdrawals and fees
can change the result. A new market needs real independent prices, live
bidirectional quotes and complete guarded post-withdrawal simulation including
gas. See the [operator procedure](OPERATOR_MANUAL.md#screen-a-deeper-rebalance-venue).

## Earlier integration scope

The [new current-F6 physical LP run](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/pool-lifecycle-20261120/REVIEW.md)
passed against the supplied initialized pool, originally activeL0, with explicitly local
funding. The initial fork-only main LP can be created/increased, earn/collect actual
fees and close. This is not proof that single-asset user Entry activation works without
an independent executable swap route, or that public depth/prices/fees are qualified.

The [new current-F6 fork
attempt](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/recommendations-execution-20261120/REVIEW.md) preserves original
pool state at119107223 and completes12 local setup receipts before recurring provider429
interrupts it. No token funding or LP operation follows. ActiveL0 is not what blocked
this attempt; sustainable provider access and complete LP verification still need
qualification.

**Historical execution check.** The [ETH/ZZZ replay](LP_EXECUTION_POLICY.md#historical-eth-and-zzz-replay)
reconstructs the test pool from initialization through block 137,000,000.
The last swap preceded the loss of active liquidity. Assess both directions
at expected aggregate LP sizes after removing our own legs. Even earlier
active periods left most 1 ETH adjustments without a usable quote in the
single-venue study. No production pool or reference was selected.

**Testing target clarified, 20 November 2026:** the supplied pool
`0x501122bfd256e408a63bddad901cc19a2512d74b2006f0474a3cf480e94afe1b` remains authorized
for isolated fork testing even when active liquidity is zero. Production-pool selection
alone is deferred. Local fork funding may exercise LP flows; it is never public funding
or evidence of independent market depth. Preserve the original empty-state observation
and label synthetic depth and mock prices explicitly. See [test
scope](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/test-pool-scope-20261120/REVIEW.md). The historical accounting3 fork
is not current F6 acceptance; no unchanged tests are rerun for this clarification.

[20November expanded qualification](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/market-route-qualification-20261120/REVIEW.md)
records selected activeL0 and a nominal-$50 ETH quote losing14.263178% against
its own starting spot. Tested1/100ZZZ reverse quotes cannot consume full input.
Additional native low-fee and WETH/v3 discovery qualifies no complete alternative.
Destination, source requirements and safeguards remain unchanged.

**Final production selection: deferred.** On20November2026 the operator chose to
select the launch pool later. The0x501122...afe1b pool below remains the existing
integration target and historical reference, not an approved production choice.
No address/configuration, route, safeguard or liquidity funding changes. Requalify
the actual chosen pool and related references/routes when the operator selects it.

## Historical13November qualification

[Fresh13November qualification](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/predeployment-qualification-20261113/markets/REVIEW.md)
binds block113296579/10:48:31UTC. Selected activeL is now0, independently
cross-checked in core/StateView; distant ticks remain and an ETH quote crosses
the gap. Conditional nominal$50 ETH diagnostics lose14.211291% against selected
initial spot and84.654786% against the only geometrically compatible active
candidate. Selected1000ZZZ reverse cannot fill; the other reverse is unavailable.
These are not whole-operation/USD qualification. Deeper known venues disagree
too much for the shared500bps reference bands. Destination/settings remain
unchanged; the9November observations below are historical, not current depth.

## Selected integration target

The selected integration target is the existing pool
`0x501122bfd256e408a63bddad901cc19a2512d74b2006f0474a3cf480e94afe1b`.
This supersedes the Pons and proposed 0.30% targets. Pool selection is not release
approval; the recorded observation below is not a live price or depth claim.

| Property | Verified selection |
| --- | --- |
| Chain / venue | Robinhood 4663 / Uniswap v4 |
| Physical currencies | Native ETH / ZZZ `0x7dbf38976f6d3b9c529e7d9484a71898b409ee6a` |
| PoolKey | `(address(0), ZZZ, 10020, 200, address(0))` |
| Hook | Zero; no Pons or custom hook |
| LP fee | Static 1.002% |
| Observed protocol fee | 0.1% per direction; separately controlled by Uniswap |
| Combined observed fee | Approximately 1.101%; gas/interface fees separate |

[Pinned observation](../reports/hookless-pool/observed-pool.json) includes the
initialization transaction, recomputed pool identity, dependency runtimes and wiring.
Reproduce with `scripts/verify-hookless-pool.py`. Active liquidity units are not USD
TVL or a volume forecast. Protocol and LP fees compose sequentially with rounding.
The creator cannot change this static fee or add a hook, but may remove their own
LP; token permissions, market depth and external governance remain separate risks.

## Historical9November execution qualification

[Read-only follow-up](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/market-followup-20261109/REVIEW.md) keeps this
destination unchanged. Selected reverse capacity at its shared anchor is only
388557rawZZZ for1weiETH; the next raw unit rejects a full-input quote. ActiveL
alone is not depth. Both-direction probes and exact current fee events are retained.

Ordinary principal target and swap venue must both fit the same reference. At
this snapshot alternative10018 is1.358280448times selected in raw ZZZ-per-ETH
price; no shared reference can put both inside the current maximum500bps bands.
They may be registered for future use, but cannot jointly pass those ordinary
pre-swap checks now. This does not apply to the separate earned converter.
No independent USD vector, whole contribution or practical conversion route is
approved; no pool, price source, operating parameter or guard was changed.

## Admission and revenue

`SELECTED_NATIVE_POOL` records the existing integration/reference identity, not
the deferred final production selection. Governance can use
`configureNative` after sealing for future initialized static, hookless native
ETH/ZZZ fee tiers on the same pinned Robinhood core. It checks the real slot fee,
code/wiring, admitted native/token assets and feeds, and existing strategy bounds.
Native admission and accounting no longer consult WETH or its proxy policy.
No dynamic fees, custom hooks, other native tokens or ERC20-only LP pairs are
admitted. `configure` is removed; separate ERC20 conversion venues do not become
principal pools. Exactly one pool accepts contributions at a time. This keeps
every funded bucket returnable to NFT holders as native ETH+fixedZZZ.

The current accounting7 candidate uses native ETH at the venue and throughout
principal/fee/reward custody; it does not normalize ETH to WETH. It preserves
prefunds, requires exact declared payable budgets and clears exact ERC20 allowances. Vault harvests before increasing LP so old
native fees cannot silently pay new principal. Unexpected offsets fail atomically.
Ordinary venue fees earned by PoPL's own LP receive the unchanged 80/10/5/5 split.
Creator-payment inboxes and hook-revenue intake are removed, not optional launch
services. Actual venue fees from PoPL's own liquidity fund the allocation.
Royalties stay separate; ZZZ-side holder fees still require reviewed ETH conversion.
The default reward-conversion loss cap is 1%, gas separate; governance can
change future conversion policy within its 10% ceiling. At the 1% default, the
recorded approximately 1.101% selected-pool fee does not qualify a full ZZZ reward
conversion at reference prices. A cheaper approved route is required; do not
silently widen a review or relabel backed ZZZ as converted ETH.

## Native admission and settlement safeguards

`configureNative` verifies Robinhood chain 4663 and the pinned Core,
PositionManager, StateView, Permit2 and fixed ZZZ runtimes/wiring. Initialized
slot state must match the static PoolKey fee. Dynamic fees, custom hooks, other
native pairs and mismatched source ZZZ fail closed. `accounting` and
`isNativePool` recheck native venue bindings; `get` returns stored configuration.
All preserve the real `address(0)` currency identity. There is no wrapper-valued
native-asset alias to use as an alternative identity.

LiquidityManager uses exact declared native budgets, actual LP ownership/key/
ticks/liquidity and measured balance deltas. It preserves its own and the
PositionManager's prefunds, clears exact token/Permit2 approvals and refunds only
the unused authenticated budget. Vault harvests before increasing LP, preventing
older native fees from paying new principal. Unexpected offsets, partial fills,
malformed callbacks and unrelated ETH cannot create principal or earned fees.
Collection/close sends authenticated core credits to Vault; actual fees are
classified separately from principal and reserves. Changed Uniswap protocol
fees do not by themselves freeze collection/close; swaps still require actual
net outputs and all configured minima.

Native principal custody, collective close and exact holder payouts do not call WETH.
An operation explicitly using a reviewed WETH/v3 conversion route retains that
wrapper/proxy dependency; native admission does not prove its safety. A broken
pool, token or recipient can still prevent settlement. No universal sweep or
withdrawal is provided. [Native architecture](NATIVE_ETH_ARCHITECTURE.md) covers
the full custody and ledger boundary.

## Move funds, park or end LP

| Intent | Current operation | Boundary |
| --- | --- | --- |
| Another native ETH/ZZZ fee tier | `Migration.moveFunds(bucket,pool,minimumLiquidity,deadline)` | Atomic actual destination LP, unchanged shares and one captured maintenance cap; default 3%, governance maximum 10%, gas separate. Deliberate contribution/route cutover. |
| Wait through an outage | Exact approved paused `Migration.park`; guarded `resume` later | Principal stays attributed in Vault. Parking uses raw close-only minima and no source USD prices; resume needs healthy guarded deployment. |
| Permanently return principal to NFT holders | Paused governance `beginCollectiveExit`, then `closeBucket`, bounded allocation and direct payout batches | Actual ETH/ZZZ and pending compound by shares; no swaps, historical USD guarantee or arbitrary recipient. NFTs keep transfers, royalties and earned rewards. |

The holder-exit lock permanently stops mint/contribution/LP work and canonical
replacement, including after unpause. Failed recipients retain backed rights and
current-owner fallback; venue/token failures can still delay close or payment.
Raw minima/exact settlement remain; no aggregate 3% USD guarantee or automatic
swap fallback applies. [Full procedure](HOLDER_COLLECTIVE_EXIT.md).

ETH/WETH are distinct, and this release does not admit a WETH/ZZZ LP destination.
Different-pair movement, operator custody address exit, all-ZZZ consolidation,
external return/completion ingress and integrated bridges are removed. A new
ZZZ token or chain requires fresh review; old rights do not move automatically.

## Remaining qualification

The selected pool fee applies only to the swapped portion of a contribution.
The default contribution budget is 3%, requiring at least 97% of conservative upper
input value as actual new LP; caller-bound policy and full execution checks still
apply. The separate 1% reward-conversion cap requires a cheaper qualified route. Independent ZZZ/USD pricing,
ETH/ZZZ contribution and LP-reward-conversion routes, full execution/gas
economics, production inventory,
VRF, authorities, marketplace support, operating rehearsals and independent audit
remain open. Bounded post-seal request/buyback controls and typed v4 conversion are implemented;
actual provider/market qualification remains open. Current-accounting7 holder
payouts need their own target-chain/receiver/gas qualification. Historical fork
observations retain their exact source scope; local fixtures do not qualify live
services. Fresh accounting7/LP1/custody5/portfolio2/fee1/governance2/mint2/canonicalV10 runtime pins and
actual native wallet/service acceptance are required. Historical native2 and
served accounting3 website artifacts do not qualify current accounting7 integration. Existing fixtures/journals keep their original
profiles and public deployment is null.

[Native candidate evidence](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/native-eth-port/VERIFICATION.md) |
[Earlier selected-pool evidence](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/hookless-pool/VERIFICATION.md) |
[Sole Todo](../TODO.md#task-pons-qualification). Public signing stays disabled;
contracts are undeployed and production remains NOT APPROVED.
