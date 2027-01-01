# Economic rights and allocation rules

Fresh accounting7 supports [governance-triggered collective holder return](HOLDER_COLLECTIVE_EXIT.md).
After LP closes, each NFT retains unpaid proportional ETH+ZZZ principal, old
rewards and future royalty eligibility. Direct payouts are separate from income;
no holder principal withdrawal exists during normal operation. LP cannot reopen
after exit starts. Historical deployments keep their original rules.


**Undeployed candidate; production NOT APPROVED.** Accounting7, custody5, portfolio2,
direct governance2 and `ZZZ_CANONICAL_SAME_CHAIN_EXACT_LP_SEADROP_FIXED_ART_V12` retain
the economic rights below. Historical profiles retain their own layouts and
evidence; no existing local deployment is upgraded. See [current profile boundaries](POSITION_V7.md)
and [pruning review](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/architecture-pruning-20261025/REVIEW.md).

Governance configures contribution/conversion/maintenance loss limits within
hard 10% ceilings; defaults are 3%/1%/3%, gas separate. Captured operations,
stronger caller/venue minima and exact classified backing remain. The separate
paused-governance [manual emergency](EMERGENCY_REBALANCE.md) can explicitly bypass
financial checks, accepting potentially near-total principal loss; these ordinary
ceilings are not an unconditional bound against governance.
[Exact controls](EXECUTION_LOSS_POLICY.md), [typed routes](TYPED_V4_ROUTES.md).

The existing [integration target](POOL_SELECTION.md) is Robinhood v4 native ETH/ZZZ
`0x501122bfd256e408a63bddad901cc19a2512d74b2006f0474a3cf480e94afe1b`,
static 1.002% LP fee, no hook; recorded combined fee about 1.101%. Final production
pool selection is deferred; these are dated target observations, not launch fees. Only actual
earned LP fees fund PoPL, not Uniswap's separate protocol fee.

## One fixed ZZZ token

Contributions, buyback burns and collective principal return use the same ZZZ contract.
Before sealing, configure the reviewed source ZZZ once, deploy and bind Buyback
with that immutable token, then configure Migration once to the matching source
and Buyback identity. The source and exit pins are separate records for one ZZZ,
not two economic assets. Sealing requires matching nonzero source/exit identities;
native pool admission also checks the pinned Robinhood ZZZ. LP admission accepts
native ETH/fixed ZZZ only; a reviewed fee tier of that same pair remains possible.
WETH or another accounting pair is not an admitted LP destination. Separate
reward-conversion routes do not expand principal-pool admission.
No post-seal token
replacement or buyback-retargeting setter exists. An issuer migration is not
executed by this deployment. Governance may close the collection LP and return
actual ETH/ZZZ to NFT owners; any subsequent holder token exchange or new project
deployment is separate and must not claim automatic NFT/accounting continuity.

Collective exit performs no swap into ZZZ and has no external custody recipient.
Actual returned principal is bounded by reviewed raw ETH/ZZZ output minima;
there is no USD-loss promise when closing without price feeds.

## Permanent capital

The [V12 fixed-artwork sale](OPENSEA_MINT.md) uses the mint3 profile. It implements free TEAM mints and paid AL/public mints at the reviewed governed gross price(default0.05 ETH), with network gas separate. SeaDrop deducts the actual platform fee and pays the accepted creator recipient the net; no platform percentage or actual OpenSea onboarding is qualified yet. Neither mint proceeds nor fees become LP or holder rewards. The NFT/Vault callback receives0ETH, so `Vault.DormantMinted.mintPrice` is not the buyer's gross price on this path. Historical unbound direct mint forwards its reviewed price to the payee and remains an explicit test profile. See [qualification](OPENSEA_MINT.md#v12-checkout-decision). Contributions accept native ETH or fixed ZZZ only. Activation defaults to **$100 conservative original-source value** and growth to **$5**, governed for future contributions through ProtocolPolicy, subject to a higher pool minimum. The **captured marginal-LP floor is 97% at the default 3% limit**, with gas separate. Vault balancing and deployment share that budget; direct Entry3/review-policy2 also binds the caller maximum and exact entry-policy fingerprint. Incumbent LP, idle and compound cannot subsidize a newcomer. Stricter venue bounds remain. The immutable [Entry](ACTIVATION_ENTRY.md) authenticates exact source ingress, owner intent and measured USD through the actual Vault call. Its context preserves the original budget across the Vault balancing/deployment steps. Actual feeds/routes and selected-pool execution remain unqualified.

The default shared bucket has one physical main; optional mode adds at most one
Vault-owned residual in the same pool. NAV and harvest include both legs, not
summed raw liquidity. Entry increases only the current main. Ordinary adjustment
requires an active new main with at least 60% of retained principal and residual at
most 40%, using captured starting prices including idle; those are post-adjustment
guards, not continuous allocation promises.

Shares are nonredeemable during normal operation. They are priced against the pool's current principal NAV, including attributed idle and designated compounding reserves. Earlier owner fees are checkpointed before new shares. Swaps can reprice incumbent LP; this gain/loss belongs to incumbents, and execution losses are charged to the net new contribution. Compounding and market changes do not create collective memberships. Transfers preserve shares and unclaimed rights for the current holder.

[Governed paused parking](CUSTODY_PARKING.md) closes LP into bucket-attributed Vault balances without holder redemption or a USD price read. Independently reviewed raw-token minimums bound only actual LP-close proceeds. NFT shares, equal membership, royalty eligibility and funded claims persist; no ongoing LP revenue is fabricated while closed. Resume restores ordinary valuation/deployment guards, and parked migration retains authenticated funding and classified-liability barriers.

An NFT's principal shares cover main, residual and attributed idle/compound,
even though incoming liquidity increases only the main. Entry swaps can reprice
both incumbent legs; the share issue uses repriced aggregate NAV.60/40 is a
replacement constraint, not an individual NFT's fixed allocation or maintained
yield target. Mixed/filled residual inventory stays valued and fee-eligible where
physically in range. [Composed multi-day evidence](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/portfolio-long-horizon-20261102/VERIFICATION.md)
is scoped contract execution, not a profit forecast or live-service rehearsal.

### Reprice both positions before issuing shares

For an existing bucket let `S` be the prior share supply, `I` the incumbent
value at the final pool price and `F` the final attributed value. Measure
both values in the same 18-decimal USD units. Include each position's
actual inventory, idle assets and attributed compound amounts exactly
once. Keep the incumbent share of compound fees earned during the entrant's
swap in `I`. Do not credit unattributed Vault surplus.

For positive `S` and `I`, issue `floor(S × (F − I) / I)`. Check the
NFT and total supply deltas against that same integer. The remainder
`F × S − I × (S + issued)` must lie in `[0, I)`. The initial deposit
uses its own rule. The separate marginal LP floor still applies.

In the [two-position RC1 fixture](../evidence/popl-offline-20261231/VAULT_RC_REPRODUCTION.json)
a 0.055 ETH activation added $109.576545913567048394 of attributed value.
After transfer, growth by 7.571628495292943854 ZZZ added
$10.931792876006948640. Using pre-swap quantities changed the calculated
issuance in both cases. Adding 1 ETH and 100 ZZZ of unrelated surplus
left the correct results unchanged. These are synthetic prices.

## Collected local LP fees

| Purpose | Share | Weight or destination |
| --- | --- | --- |
| NFT owner | 80% | Pool-specific nonredeemable shares |
| Collective | 10% | One equal share per activated canonical NFT, across pools |
| Permanent compounding | 5% | Isolated attributed reinvestment reserve |
| ZZZ buyback/burn | 5% | Isolated approved execution reserve |

### Check both positions after an interruption

Reconcile ETH and ZZZ independently. For a standalone collection with
no other intervening operations, take both positions' actual gross fees
in the asset's smallest units. Add the previous bucket remainder and
divide by 20 using integer division. Each complete group funds 16 units
for bucket shares, two for equal membership, one for compound and one
for burn. The remainder of 0–19 units stays separately attributed in
that bucket for a later collection. If membership, shares or the pool
changes first, the separate incumbent-share rule below applies. A
repeated collection with no new fees cannot pay a group twice.

When reconstructing the exchange side, compute the change in fee growth
inside each position's own ticks, multiply by that leg's liquidity and
round down separately before adding the amounts. Reconcile with actual
receipts. Never pool fee growth across different ranges. A pause can
separate two harvests without stopping a transfer or a funded claim.
Check both currencies and the owner at each payment. Follow the
[restart procedure](OPERATOR_MANUAL.md#resume-harvesting-after-a-pause-or-owner-change).

### Fees during an LP increase

An external trade can change the price before a transaction. It cannot run
between two instructions of that same transaction. The separate CF-DEP-01
case concerns a dependency calling back **inside** the transaction after the
last fee collection. During an increase, v4 can offset principal owed by fees
earned since that collection. Counting a net discount as unused principal
misclassifies earned fees and can increase the entrant's shares.

An isolated callback-capable token reproduced this with the frozen LP code.
The same liquidity was added, but 20,194,645,391,400,572 raw ZZZ units became
idle. The next harvest did not restore the missing credit. This establishes
a conditional accounting defect. Reachability with the actual ZZZ, Permit2,
pool and periphery remains unqualified.

The [two-bucket check](../evidence/popl-integrity-20261230/BUCKETS.json)
separates gross fees from principal. For each leg and currency, subtract the
position's last inside fee growth from current inside growth modulo 2^256,
multiply by the liquidity for that interval and floor after dividing by
2^128. Sum only the resulting token units. Repeat at each collection or
liquidity change. A swap during entry can create a second fee interval
before shares change. For a populated bucket, check shares against
`floor(existing shares × net added USD / incumbent USD)` at the same
valuation point. An empty bucket starts with the net USD amount in 18-decimal
units. The test takes the synthetic oracle and swap outputs as inputs.

The [separate executor candidate](../profiles/v12-principal-debt/src/ZZZLPPositionExecutor.sol)
requires measured spending in **both** assets to equal each rounded-up
principal debt at the pre-pull price and existing ticks for an increase.
A mismatch reverts the entire operation before returning leftovers to the
Vault. Legitimate earlier fees still follow the old weights, split and dust
rules. The check neither mints compensating shares nor distributes an inferred
fee. It does not change initial minting, residual creation, allocation rules
or permissions.

The [dependency review](../evidence/v12-guard-dependencies-20261213/CONTROL_REVIEW.json)
found no external call in the pinned ZZZ transfer path. A PositionManager
subscriber is a separate callback surface. Check both LP IDs. Core includes
earned fees in the net settlement even when periphery checks gross principal.
The [six local increases](ROBINHOOD_GAS.md#guarded-v12-increases) matched
both debts. Fees earned during balancing were collected separately before
the increase. Under the existing split, newly credited compound amounts
remain in reserve after the earlier compound withdrawal.

The [populated guarded graph](ROBINHOOD_GAS.md#populated-guarded-v12-graph)
reconciled both raw debts and each incumbent's rights on six direct calls.
A liquidity minimum one raw unit above the actual increase reverted both
activation and growth with either asset. The late entrant received no opening
royalties, including after currency recovery. Keep deployment blocked pending
independent admission of both runtime pins and checks with the selected
market, fee controller and actual authority wallet.
Follow [operator recovery](OPERATOR_MANUAL.md#handle-a-rejected-lp-increase).

For a changed source, use the [pinned checks](../evidence/v12-preseal-20261213/INDEX.json)
in fresh scratch directories. The comparison uses a matching Windows solc
0.8.26 and the authenticated capsule. It writes compiler streams and a size,
ABI and storage comparison. It cannot admit a deployment.

~~~sh
python -B rehearsal/v12-fee-accounting/check_candidate.py --source-capsule /review/NEW-fixed-artwork-source --solc /tools/solc.exe --output /scratch/NEW-comparison
python -I -B rehearsal/v12-fee-accounting/prepare.py guarded --output /scratch/NEW-guarded
~~~

`prepare.py` stages the isolated fixture only. In that new directory use
the printed environment and Forge arguments with the pinned compiler,
offline and without keys. Use `historical` for the original characterization
or `math` for the independent rounding comparisons, each in its own directory.
The harness uses an earlier mint and substituted dependencies. Test method
gas includes fixture setup and cannot price an activation.

### Check liquid reserves and new burn funding

The [LP reconciler](OPERATOR_MANUAL.md#check-liquid-lp-balances-by-contract)
checks both currencies independently. Each individual allocation tree's
weight must match that bucket's shares. Collective weight must match
eligible NFT count. Outstanding amounts from all individual trees, the
collective tree and direct credits must add up to funded liabilities.
Compare the actual reward balance with those liabilities plus unallocated
LP units. A surplus in Fees cannot repair a shortage in Rewards.

In the [RC1 exercise](../evidence/popl-offline-20261231/VAULT_RC_SETTLEMENT.json),
both burn branches exhausted their designated amounts. The ETH swap
itself generated 354,170,684,216 wei in new LP fees. With 19 wei of prior
dust, the **next harvest** credited another 17,708,534,211 wei to buyback
and carried 15 wei of dust. Thus a positive balance after a later harvest
does not by itself indicate a missed burn. Confirm supply, token transfers,
reserve debits and event order for the actual transaction.

### Check the reserve across both collections

In the [RC1 compound exercise](../evidence/popl-offline-20261231/VAULT_RC_REWARDS.json),
the balancing swap earned 13,015,726,045,206 raw ZZZ units after the
initial collection. The second collection left 650,786,302,260 units in
the compound reserve for the next cycle. Check the [event sequence](OPERATOR_MANUAL.md#explain-a-nonzero-reserve-after-compounding)
before treating a remaining balance as missing reinvestment.

### Direct prefunds and final dust

Direct ETH or ZZZ transfers to an LP contract can leave more cash than
the ledger owes. They create no new shares or LP revenue. A PoolManager
donation affecting fee growth and a payment into the royalty ledger have
different accounting. Never classify them from a token symbol alone.

At final close, apply the last actual fees plus prior carry in packets
of 20 raw units. Each packet credits 16 individual, two collective,
one compound and one buyback unit. Any final remainder goes to the
individual LP allocation before principal is released. The [RC1 holder
return](HOLDER_COLLECTIVE_EXIT.md#principal-when-contracts-already-hold-extra-funds)
credited 19 wei and 17 raw ZZZ units this way. The buyback reserve
and unpaid rewards remained backed separately.

### Allocation, reinvestment and claim timing

Pool swaps earn fees while the LP is eligible/in range; they do not run a PoPL
distribution transaction every minute. `Vault.collectFees` collects actual fees,
then FeeController funds the four allocations in that same transaction. Joining,
growing, rebalancing and standalone compounding also harvest fees along their
guarded paths. Uncollected venue fees are not yet a holder's funded claim balance.
The current accounting7 keeper defaults to a standalone harvest every hour,
independent of rebalance eligibility. This is a nominal off-chain schedule, not
a wall-clock contract timer. Governance can also call the same collectFees
function manually; all actual allocation arithmetic stays on-chain.

| Event | What changes | What does not happen |
| --- | --- | --- |
| Harvest | 80% funds the bucket's whole-unit share tree; 10% funds the equal activated-membership tree. The other 5%/5% become separately backed reserves. | No loop pays every NFT, and no burn is inferred merely from reserving funds. |
| NFT claim | Materialize that NFT's whole individual/collective units, pay its current owner and reduce liabilities by the exact payout. Nonmonetary fairness phase remains; no allocated fractional reserve. | No second allocation, membership change, compounding or buyback. Other NFTs' earned balances and both reserves are unchanged. |
| Reinvestment | Keeper `Compounder.compound` or guarded rebalance reinvests the bucket's compound funds for existing shares. A contribution may release old compound into incumbent idle/NAV, but swaps/deploys only the entrant's budget. | It does not consume holder claim balances or mint another collective membership. Retained attributed idle remains backing, not completed LP deployment. |
| Buyback | A separate keeper `Buyback.execute` spends only the designated reserve, swaps ETH to ZZZ when required, then verifies the actual ZZZ burn and supply reduction. | It does not depend on a holder claiming. Failed execution reverts reserve release; an allocated 5% is not an executed burn. |

**Reconciling a burn.** Check the confirmed `BoughtAndBurned` event from
the bound Buyback. The input amount is the debit to the selected currency's
`Fees.buybackBalance` and `Fees.accounted`. For ETH, the burned amount is
the ZZZ received from the swap. For direct ZZZ, it equals the input. Verify the
transaction's own supply reduction and unchanged ending Buyback balances.
Other transactions in the same block can change block-wide totals. A pending
transaction still needs receipt recovery. For a confirmed revert, check the
current reserve, operating limit, token and route before a fresh simulation.

The [offline two-position check](../evidence/popl-offline-20261231/BURN.json)
verified both burns and 16 rejected operations, including requests exceeding
the reserve by one unit and failing or incomplete burns after swapping.
Both LP positions and holder ledgers remained intact. The exercise used
synthetic balances and depth. Live token behavior and the launch venue still
need separate verification.

Optional portfolio mode does not change NFT activation or reward weights. Enabling
permits one residual; disabling requests a later guarded merge. Harvest both
actual legs until replacement succeeds, combine their actual asset receipts and
apply the fixed split once. No per-leg membership, split duplication or reward
reset occurs. The [composed lifecycle verification](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/lp-lifecycle-audit-20261102/VERIFICATION.md)
checks both currencies, carried split dust, partial claims and reserve conservation
through entry, disable and merge. This is scoped execution evidence, not a
universal proof or production approval.

The collective denominator is the eligible count **when receipts are allocated**,
not the number who have claimed and not a reconstructed count at each swap.
Dormant NFTs do not participate; activation grants one membership regardless of
LP size/rarity, and a top-up grants none. Published indices are checkpointed before
entry, excluding past allocated fees. Unharvested fees in another historical
bucket retain receipt-time policy; the current bucket is harvested before joining.

For an exact arithmetic example, 6,000 raw fee units with three activated NFTs
holding 10%/20%/70% of LP shares allocate owner amounts 480/960/3,360, collective
200 each, compound 300 and buyback 300. The claim totals are 680/1,160/3,560.
After any subset claims, each remaining NFT retains its amount and the two
300-unit reserves remain. A fourth dormant NFT receives zero. Currency units and
rounding matter; this example is not a USD valuation or a return forecast.

Keep harvesting, reinvestment, buybacks and claims separate. Use reviewed keeper
intervals, per-currency minimum economic batches, gas budgets and backlog alerts;
see [operating schedule](OPERATIONS.md#reward-timing-and-maintenance-schedule).
An off/failed keeper leaves funded rights and purpose reserves on-chain, but does
not promise timely reinvestment, conversion or burn.

Twenty raw units split16/2/1/1; smaller receipts carry forward. Before membership/share changes or pool movement, the remaining<=19raw units go to incumbent individual shares. This existing dust exception is distinct from allocation rounding and needs asset-specific economic review. Fresh7 exact-unit LP trees assign every ALLOCATED unit, including the finite final unit; high/low phase is not money and is never swept. Historical6 indices could retain backed fractions and remain separately interpreted. No administrator can sweep principal, reward, orphan or reserve backing. Attribute principal by summing each asset across both LP legs/idle/designated compound before USD rounding; independently rounded subtotals can differ. [Exact-unit rule](EXACT_LP_ALLOCATION.md), [integration verification](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/exact-lp-integration-20261106/VERIFICATION.md).

Already-funded dust across local buckets is settled once before entry. Fees earned by the current contribution swap are harvested under incumbent weights before issuing new shares. Only the bound Vault allocates actual local LP proceeds; an arbitrary callback or unsolicited raw Vault prefund cannot fabricate such proceeds. Actual PoolManager donations do change fee growth and fund the normal allocation at harvest; they do not prove organic trading volume. Creator inboxes and remote intake are removed.

The existing hookless native ETH/ZZZ integration target has a static 1.002% LP fee; the final launch pool is not selected. Fees actually earned by PoPL's position fund the allocation above when harvested; the separate Uniswap protocol fee is not PoPL revenue. The current candidate has no Pons creator-payment intake. No creator percentage or TVL-derived entitlement is assumed.

Current [native accounting](NATIVE_ETH_ARCHITECTURE.md) keeps venue ETH as ETH throughout Vault, fee reserves and Rewards. Native holder fees accrue directly through whole-unit individual/equal-collective books; no wrapper or keeper conversion is needed for those receipts. Already-converted ETH remains an attributed balance and never becomes new fee income. ZZZ rewards still need a cheaper qualified route under the **default 1% loss cap, governed up to 10%, gas separate**; the integration target's dated approximately 1.101% combined fee does not qualify that full conversion at reference prices. An explicitly configured v3/WETH conversion retains its wrapper dependency. Typed hookless static-fee v4 conversion is implemented; actual route/feed qualification remains open. Earlier [native-port evidence](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/native-eth-port/VERIFICATION.md) retains its source scope and does not verify later accounting V3 changes.

The old bridge/pair execution stack, external-custodian exits and remote-fee
intake are removed. Historical profiles retain their original ledgers and
decoding. Before retirement, same-pair pool moves and compatible fixed-artwork canonical V12
handoff remain separate operations. Once collective exit starts, minting and all
new principal work stop permanently; canonical replacement cannot bypass it.

## Claimable, earned and paid amounts

These are separate measurements, never interchangeable:

| Measurement | Included | Excluded |
| --- | --- | --- |
| NFT rewards to claim | Its exact funded LP balance (individual plus collective) and separately recorded royalty balance | Compounding, buyback, other NFTs' shares and unswapped source balances presented as ETH |
| NFT fees generated, 24 hours / all time | Processed individual LP, equal collective rewards and royalties attributed to that NFT | Gross pool/collection revenue, repeated claims, conversion output and returned principal |
| Previously claimed | Verified lifetime LP and royalty payouts, including earlier owners | Unclaimed balances and a second recognition of earned income |

Pending admitted royalty receipts may appear in contract claimable views before
synchronization enters processed earnings history. Collection gross LP intake
is displayed separately from the NFT's net rewards. Missing history or prices
remain unavailable. These reporting distinctions do not change on-chain rights;
see [history semantics](FRONTEND_HISTORY.md).

## Equal collective membership

`ZZZMembership.activate` is Vault-only and one-time. It writes eligibility/count then invokes the typed exact-unit sync; stored old weights settle earlier funds before the new weight exists. A dormant NFT has zero collective membership; activation adds one, independent of rarity/LP size/top-ups. Vault share synchronization similarly settles old money using stored old weights after its atomic new-share writes. Transfers, pauses, market losses and compatible migration preserve membership and unpaid NFT rights. Contribution USD is history, not a reward weight or current valuation.

## NFT-sale royalties

ERC-2981 requests **5% of a marketplace sale** payable to the immutable NFT-owned royalty receiver. Payment cannot be forced by this interface. **100% of distributable receipts** is reserved for eligible activated NFTs in weights Commun x1 / Rare x2 / Legendary x3, independently of LP revenue allocations. LP size and evolution do not change royalty weight. Current owners claim all their NFT's accrued balances.

Native ETH and up to 16 initially admitted exact-transfer, non-rebasing ERC-20s
have separate rarity-weighted original-currency claims. Governance can raise
reviewed capacity to 64 ERC-20s.
WETH remains WETH; no royalty swaps, unwraps, oracle quotes or converter binding
remain. New activation checkpoints incumbents; currency faults defer only that
currency and protect its earlier cohort. Current owners inherit unpaid rights.
Fresh royalty4 assigns every allocated raw unit to whole NFT tickets, with
GCD-normalized weights and rotating indivisible units; it has no royalty index
or monetary fraction reserve. Reviewed unallocated units require admission and
governance `allocateUnallocated(asset,amount,reviewHash)` or
`allocateAllUnallocated(asset,reviewHash)`. They are assigned at current active
weights without consuming earned, deferred or opening-pool backing.
See [exact allocation](EXACT_ROYALTY_ALLOCATION.md),
[opening and capacity](ROYALTY_LAUNCH_WINDOW.md) and
[settlement limits](ROYALTY_SETTLEMENT.md). LP fee conversion/whole-unit books are separate.

The minted artwork displays the fixed Commun ×1, Rare ×2 or Legendary ×3
trait even while Dormant. Economic weight starts at activation.
`royalty_activated` reports registration. Check each currency separately.
NFTs activated before the sale end plus one hour share the opening pool.
With zero eligible NFTs at the cutoff, opening funds remain unallocated
until an explicit governance allocation. Later activation alone earns future
receipts and cannot capture that pool.

## NFT supply and evolution

The 1,000 fixed artwork slots contain 600 Commun, 300 Rare and 100 Legendary.
The NFT assigns traits at mint using a public ordinal order. Check
`artworkOrderHash()` and `artworkAtOrdinal(ordinal)`. Mint order is predictable.
With an incomplete sale, only the minted prefix counts toward actual supply.

Evolution follows current marked LP share NAV, including attributed idle and compounding reserves, excluding claimable rewards and donations. Enhanced defaults to$1,000 and Singularity$10,000; governance may change these display-only increasing thresholds through ProtocolPolicy without changing economic rights. A decline can lower evolution while activation, collective membership and rarity royalties remain. Stale/oracle or parked-custody valuation is unavailable, not a zero-price observation. After confirmed collective closure, Exited5 has verified zero remaining LP and the terminal `LP exited` label using existing Activated artwork. This does not remove royalties or earned rewards.

## Strategy and migrations

Rebalancing uses configured range/deviation/cooldown, fresh valuation and bounded swaps. It does not eliminate impermanent loss or guarantee capital/returns. Buyback supports approved direct routes or direct ZZZ burn, not arbitrary multi-hop conversion. Atomic moves between admitted native ETH/fixed ZZZ pools preserve NFT shares and apply one captured aggregate maintenance floor (default 3% loss, governance maximum 10%). WETH is not native ETH and is not an admitted principal destination.

Governance may irreversibly start [collective holder return](HOLDER_COLLECTIVE_EXIT.md) while paused. Final harvested fees keep the fixed allocation; pending 5% compound joins that bucket's principal. Each NFT receives its frozen share of actual ETH/ZZZ, including idle and reinvested compound, by deterministic raw-unit apportionment. Earned LP/royalty liabilities, buyback reserves, donations and quarantines are excluded. The operator closes and allocates bounded batches, then sends direct payouts to current owners; normal recipients take no action. A rejecting or unusually expensive receiver is deferred without blocking others, with retry or owner-selected fallback as exceptional recovery. Receipt cannot be forced for every address. Unpaid rights follow NFT transfer; a paid NFT cannot be paid twice. LP earnings end after all LP closes, while NFTs and future royalty shares remain.

Whole-collection handoff is separate and requires compatible accounting7 and fixed-artwork canonical V12 peers while LP is still operating; it is blocked permanently once collective exit starts. No issuer exchange, bridge or post-exit canonical import is implemented. Failed venues/tokens, gas and recipient behavior can prevent or delay settlement. Actual operating rehearsals and independent review remain release gates.

Governance is immediate: the selected wallet/Safe calls modules directly, with
its own signature/nonce policy. There is no protocol timelock, queued executor
or role-grant API. Proposal/acceptance protects governance handover; it does not
change ownership, economic allocation, keeper/guardian roles or automatically rotate the separately governed
future mint recipient. Sealing does not remove governance or reviewed-replacement trust.
