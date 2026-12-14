# Selected Robinhood ETH / ZZZ pool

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
