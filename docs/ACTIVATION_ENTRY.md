# Direct ETH/ZZZ activation Entry

The [selected fixed-artwork V12 release](DEPLOYMENT_PREPARATION.md#fixed-artwork-release-candidate)
uses Entry-routing3, pricing2, review-policy2, ProtocolPolicy2, accounting7,
Portfolio2, execution-price1 and LP-routing3. Historical Entry2 deployments,
API profiles and pending records keep their original ABI and identities.

`ZZZActivationEntry` accepts native ETH or the one fixed ZZZ, already one of the
selected pool's currencies. It forwards that exact input to the fixed Vault.
**There is no pre-Vault conversion, route catalogue, route toggle or Entry-owned
v4 executor.** The Vault still performs reviewed ratio balancing and actual LP
placement. Earned ZZZ LP fees have a separate reviewed conversion path.
[Royalties](ROYALTY_SETTLEMENT.md) stay in their admitted original currencies.

## Exact owner transaction

Call `executeReviewed(Request,uint16 maximumLossBps,bytes32 expectedContributionPolicy)`
from the NFT's current owner, with this seven-field static tuple:

| Field | Type and meaning |
| --- | --- |
| `nftId` | `uint256`: canonical hashed NFT ID, not its ordinal. |
| `poolId` | `bytes32`: exact selected contribution pool; growth uses the NFT's existing pool. |
| `sourceAsset` | `address`: zero for native ETH, otherwise the fixed ZZZ. Must already be a pool currency. |
| `amountIn` | `uint256`: exact positive raw source units/wei. Preparation bounds it below2**128. |
| `minimumLiquidity` | `uint128`: positive marginal LP-unit minimum, not USD or NFT shares. |
| `deadline` | `uint256`: Unix seconds, now through now+600. Reviews expire sooner. |
| `increase` | `bool`: false activation, true growth of an activated NFT. |

There is no `routeId` or `minimumOut`. The selector differs from the old
nine-field tuple. `ENTRY_ROUTING_VERSION()` returns3; `REVIEW_POLICY_VERSION()`
and Pricing's `ENTRY_REVIEW_VERSION()` remain2 because captured review semantics
are unchanged. Old selectors/getters do not have a compatibility fallback.

`maximumLossBps` captures the caller's allowed contribution budget,0..1000.
The governed policy may tighten before execution but cannot widen beyond that
review. `expectedContributionPolicy` is the nonzero exact
`ProtocolPolicy.entryFingerprint()` at the reviewed snapshot; revisions before
or during callbacks reject. It is not an arbitrary operator reviewHash.

Native ETH requires exactly `msg.value=amountIn`, with no approval. ZZZ requires
`msg.value=0` and only the chosen amount approved to Entry. Entry approves the
fixed Vault for exactly that amount, clears approval afterward and preserves
pre-existing balances. Unsolicited plain ETH transfers are rejected; forced ETH
is not caller input or spendable surplus. No sweep, rescue or arbitrary recipient.

For native ETH, send exactly the reviewed wei amount. A price movement
before inclusion can invalidate the added-liquidity floor while every
policy binding remains unchanged. Recheck the holder separately after
a transfer. Follow the [native retry checks](OPERATOR_MANUAL.md#retry-a-native-eth-contribution-after-a-trade-or-transfer)
after resolving the previous receipt. Never substitute a weaker floor.

## Preserved economic and callback checks

Default source-value minima remain100USD activation/5USD growth, future-governed
within policy bounds and subject to stronger pool minima. Dual-source agreement
defaults3%. Source/pair USD bounds and operation limits freeze before token pulls
or approvals can call external code. Original source value is never supplied by
the caller or inferred from an intermediate conversion.

Vault checkpoints incumbents, balances only entrant funds, harvests fees generated
by that swap, increases MAIN only, verifies marginal physical deployed LP/net
NAV and issues shares. It neither changes residual liquidity nor recentres or
resets the rebalance clock. Default contribution loss3%, ceiling10%, gas separate;
idle, known fees, additional loss and stronger caller/venue minima remain distinct.
Direct input can still require a guarded balancing swap and can still fail.

Entry's temporary context binds owner/NFT/pool, exact pair amounts, original USD
and exact Vault calldata. It is inactive during initial approval and cleared
before reset callbacks. Current-owner, captured policy/price and exact baseline
checks survive the complete operation. Failure reverts the input transfer,
balancing and LP changes together; network gas is still spent. A prior separately
confirmed wallet approval remains an approval, not activation.

`SourceContributed` retains its event wire for history: output equals sourceAsset
and outputAmount equals amountIn in routing3. These fields no longer imply an
Entry conversion. [Preparation](ACTIVATION_PREPARATION.md), [routing boundaries](ACTIVATION_ENTRY.md#routing-controls),
[current change/evidence](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/direct-entry-v3-20261103/REVIEW.md).

New runtimes/configuration require review and an authorized deployment/rollout;
no existing contract, journal, service, site or public signer is upgraded here.


## Routing controls

`ActivationAssets.configureZZZ` fixes the one ZZZ before sealing.
`setAsset(token,false,codeHash,reviewHash)` stops future contributions in that
currency without querying a failed token/feed. Re-enable with validated code,
decimals and dual pricing; pool configuration cannot silently reopen it.
There is no `Entry.addRoute`, `addV4Route`, `setRouteEnabled`, or `v4Executor`.
Do not call these old interfaces against a fresh Entry3.

Governance can still update the bounded reviewed swap-venue list through
`LPBalancer.configureExecutionPools(ids,reviewHash)` after qualification. This
changes Vault balancing choices, not the one contribution destination, token
identity, existing liquidity or earned-conversion routes. An empty list stops
swaps with no fallback; an already suitable inventory may need no swap.

Contributions default100USD activation/5USD growth and a3% total execution budget,
with policy bounds/caller maxima/stronger venue limits and gas separate. Dual
source agreement3%, additional execution-loss1%, idle ceilings and known trading
fees remain different controls. At default, marginal deployed LP must cover97%
of conservative source value. Incumbent LP/idle/compound cannot subsidize it.


## Profiles and wallet review

Use the V12 projection with `routing_version:3`, `pricing_version:2`,
`review_policy_version:2` and `lp_routing_version:3` in the matching
activation policy. The parent pins ProtocolPolicy2 and accounting7.
Use the [listener settings](ACTIVATION_PREPARATION.md#listener-configuration)
for the exact configuration. Source rows contain only `pool_id`,
`source_asset` and `asset_policy_id`. Old route fields and
`contracts.v4_executor` are rejected.

Reprepare after a separately confirmed exact ZZZ approval. ETH needs one
Entry transaction. Update values and artwork only after confirmed LP execution.
If a source fails, [resolve the original submission first](OPERATOR_MANUAL.md#recover-after-a-price-source-outage).
The original policy fingerprint can still match once a later round restores
the quoted prices.

Historical profiles retain their own tuples/runtime pins and journals. See [preparation](ACTIVATION_PREPARATION.md) and the [current operator tables](OPERATOR_MANUAL.md#operator-call-tables). No source publication rolls out a website/service or public signer.
