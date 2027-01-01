# Activation and top-up preparation

The selected contribution preparation ceiling is now32M/full20%, in the
[non-live candidate](../config/activation-gas-32m.candidate.json). The
[historical F6 evidence](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/activation-final-six-20261118/REVIEW.md) passes
all13 controlled cold cases at the earlier20M/full20% setting. Older launch16
refusals keep their original source scope. Actual32M provider/execution/fee and
expanded-workload acceptance remains open; no default or live setting changes.

## Trades during a feed outage

[Two RC1 contribution reviews](../evidence/popl-offline-20261231/VAULT_RC_STRESS.json)
used overlapping ETH and ZZZ feed failures. Each operation refused when
the first feed was stale and again after only that feed recovered. An intervening trade
can change what the same contribution buys, even if the policy is unchanged.

| Operation | Once both feeds recovered | Fresh padded gas |
| --- | --- | ---: |
| Activate with about $120 of ZZZ | Original minimum LP too high | 27,971,375 |
| Grow with 0.006 ETH (about $12) | Original call still executable | 11,926,619 |

The separate exact approval used 55,182 padded gas. Both contributions
used 20% padding within 32M. Growth with a minimum one raw liquidity unit
above the new output reverted. All six refusals preserved balances and
rights. The successful path moved membership from 999 to 1,000 active NFTs.
Growth issued only the net new shares. No existing NFT lost its entitlement.
The residual position and rebalance clock stayed unchanged.

Use [the recovery sequence](OPERATOR_MANUAL.md#recover-after-a-price-source-outage).
This is a fixed-block simulation with synthetic trades, prices and actors.
It does not establish a safe submission order, real token behavior or fees.

## Review a minimum contribution under RC1

The [unsigned paired review](../rehearsal/popl-offline/rc_entry_preview.py)
starts with 999 active NFTs and two physical positions. The synthetic $100
entry used 0.05 ETH. After a transfer, the new owner's $5 growth used
3.441649316042247207 ZZZ. Both inputs use 18 decimals in this fixture.
Rounding down by one raw unit failed each value check.

The [review evidence](../evidence/popl-offline-20261231/VAULT_RC_WORKLOAD.json)
checks the website's decimal parsing, reviewed fields, API estimates and
projected balances. The separate approval granted exactly the growth amount.
The fresh review used a new block. Growth consumed the allowance and left
the artwork at Activated. Only the main gained liquidity. The UI rejected
a one-wei change to transaction value and an altered calldata digit on
each draft. This covers the actual JS functions and Python API logic with
synthetic snapshots. Browser permissions, wallet submission, public fees
and end-to-end HTTP performance still require separate evidence.

## V12 entry review

Follow the [contribution recheck](OPERATOR_MANUAL.md#recheck-a-contribution-after-a-change)
after an approval or intervening state change. The [unsigned integration check](../evidence/popl-readiness-20261218/ENTRY.json)
used the website's decimal parser and calldata review, packaged API and the
guarded graph. The largest of six projected Entry calls used a padded estimate
of 27,648,878 gas. These branches used synthetic feeds and gas prices. Live
fee estimates, finality, wallet submission and marketplace refresh remain open.

After a price outage, [resolve submitted transactions](OPERATOR_MANUAL.md#recover-after-a-price-source-outage)
before preparing another activation or increase. `entryFingerprint()` binds
policy terms. It does not expire a request on every feed update. An unexpired
request may execute after recovery if all current checks pass.

The [two cold RC1 estimates](ROBINHOOD_GAS.md#cold-rc1-entry-and-payout-checks)
fit the unchanged 32M candidate with full 20% padding. Re-estimate after
trades, transfers, approvals and other changes to the execution state.
Check the [original LP minimum](OPERATOR_MANUAL.md#check-a-cold-rc1-contribution-estimate)
and allowance before a retry. The local measurements exclude the
separate ZZZ approval transaction.

### When an old allowance remains

[The nonzero allowance check](../rehearsal/popl-offline/rc_allowance.py)
required 82.599583585013932948 ZZZ in its synthetic activation. An existing
approval one raw unit short failed. Replacing it with the exact total
allowed Entry to spend the reviewed input. A separate growth request for
6.883298632084494413 ZZZ used a finite prior approval one raw unit larger.
The owner retained and separately revoked that single raw unit. A failed
liquidity minimum left the earlier approvals intact.

In both branches the sender lost permission after transferring the NFT.
The funded buyer could not spend the original owner's allowance. Returning
the NFT to the seller before expiry made the same Entry calldata executable
again at unchanged terms and market state. A transfer does not cancel a
pending operation. Check the original hash, nonce, deadline, balances and
current owner before resuming. These [gas checks](ROBINHOOD_GAS.md#rc1-allowance-mode-and-claim-recovery)
do not simulate wallet signing or transaction ordering.

### Recheck ZZZ spending between reviews

An allowance belongs to the wallet and Entry address. It covers the wallet's
NFTs collectively. A prepared contribution reserves none of it. Two open
tabs can both see enough ZZZ and allowance. Before reviewing another action,
resolve any submitted transaction, then reread the confirmed balance and
`ZZZ.allowance(wallet, Entry)` and prepare a fresh contribution.

| Change since review | What to do |
| --- | --- |
| Allowance falls below the requested ZZZ | Review one replacement `approve(Entry, amountRaw)` for the full input in smallest units (18 decimals in this fixture). A top-up of the difference would overwrite the allowance with that smaller amount. Confirm, then request a new Entry preview. |
| A smaller contribution spends part of an approval | Check the remaining allowance. Reuse it only if sufficient. Discard the larger draft and refresh the NFT, pool, terms and fees. |
| NFT transferred after approval | Stop the former owner's flow. The approval stays with that wallet. The new owner must prepare under their own address. |
| Governance changes entry terms, including restoring previous values | Obtain the fresh `ProtocolPolicy.entryFingerprint()` and independently review the terms and website pin. Restoring the old minimum still changes its revision. Replace the stale review. |
| User abandons a confirmed approval | Check for pending contributions first. The owner can separately revoke remaining allowance with `ZZZ.approve(Entry, 0)` and verify the receipt and allowance. |

A failed contribution rolls back its own token and LP changes. An earlier
successful approval is a separate transaction and survives. These checks do
not remove network gas or guarantee that a pending transaction will succeed.

The [isolated race checks](../evidence/popl-offline-20261231/ENTRY.json) use
the candidate unsigned review modules with synthetic state and two open LP
positions. One branch compares a partial approval, NFT transfers and revised
minimums. The other spends the smaller of two overlapping growth drafts
first. Keep these cases separate from hosted latency and wallet signing.

### Listener configuration

For the [paired reader](OPERATOR_MANUAL.md#pair-the-reader-and-unsigned-previews),
the activation listener uses the dedicated preview projection. Bind its exact
projection digest. Keep GETs on the reader's separately verified digest.

The optional [grouped entry policy](OPERATOR_MANUAL.md#group-activation-and-growth-reads)
takes integer `entry_rpc_batch: 1` in the schema 2 activation policy only.
This changes its configuration identity. Omission retains scalar transport.
Group up to 16 independent rows at one canonical block. Verify the NFT
ordinal and current owner first. Then group fixed-artwork traits, weight,
status and pool configuration. Runtime, admission, price and execution
checks precede the contribution terms. Read every repeated policy value
independently. Resolve custody before choosing the initial-range or
existing-portfolio checks. Only for ZZZ, group current LP value, balance
and allowance before deciding whether to simulate approval. Retain the
per-row chain checks, direct probe, final simulation, gas estimate, native
balance and closing canonical checks. See [the six measured paths](../TODO.md#grouped-entry-checks).
Refuse invalid groups or missing rows without a fallback draft. Preserve
the 25-second budget, exact caller floors and gas headroom. Consult the
[measured scope](../TODO.md#grouped-contribution-previews) before adoption.

With both grouping and TLS reuse, [`entry_binding_batch: 1`](OPERATOR_MANUAL.md#verify-the-reduced-entry-request-count)
optionally submits the fixed sealed links, configuration and existing
portfolio bindings as separate constructor-only `eth_call` proofs.
Each getter still executes via `STATICCALL` and consumes its logical
read budget. The helpers check exact word lengths. The worker verifies
the sealed plan, targets, chain, count and every decoded result before
using them. Keep one preflight per physical RPC row, including each helper.
No mutable state is shared between stages. The original authority, price,
physical-leg, contribution, simulation, gas and finality checks remain.
Only full original V12 previews can opt in. Never substitute this policy
for a reviewed deployment or submit a constructor as a transaction.
See [the request counts](../TODO.md#entry-binding-reads) and [Ubuntu qualification limits](../TODO.md#ubuntu-entry-binding-checks).

The additional integer `entry_http_reuse: 1` requires that grouped policy
and the original V12 projection. It uses direct verified HTTPS and keeps
a private connection only through one preview. It changes the activation
policy identity. Omission retains the original transport. See
[setup, provider checks and rollback](OPERATOR_MANUAL.md#reuse-one-connection-per-entry-preview).
HTTP is restricted to loopback tests. Neither option changes claim or
wallet transport. The [Robinhood screen](OPERATOR_MANUAL.md#check-entry-tls-against-robinhood)
uses live dependency reads and discarded simulations. Its timing replay
uses synthetic PoPL state. Neither authorizes production preparation.

Use the [mint3 read configuration](FRONTEND_API.md#fixed-artwork-v12) and include
`projection_sha256` in the activation configuration as described in the
[operator procedure](OPERATOR_MANUAL.md#prepare-a-v12-backend). Inherit
ProtocolPolicy2 and require execution-price1 / LP-routing3. Check ID, original
mint namespace, assigned traits and owner at the same block. Activation requires
dormant status and zero enrolled weight. Growth requires active status and the
assigned rarity weight. Both keep the current LP range.

The typed contribution plan must bind pool, ticks, entrant amounts, execution
revision, allowed route and exact settled balances. For swaps require a positive
minimum, valid signed deltas and exact quoted output. A no-trade plan must have
no swap payload. Both simulations must agree on the plan even after tightening
the caller floor. On drift discard the review, refresh the anchor and recheck
all limits. A confirmed allowance alone never changes LP or artwork.

For an increase to an existing main, independently compute both gross token
debts from the change in liquidity, the pinned main ticks and the planned
post-balancing destination square-root price (Q96). Clamp the price to the
range and round each positive debt up to whole raw units. Require exact ETH
and ZZZ equality even if both wrappers agree. A different swap venue's price,
fees or residual liquidity cannot substitute for the main's inputs.

Check that physical ticks, desired mode, pending revision, placement bounds,
gap, side width, threshold, policy fingerprint and cooldown agree across the
same block. Refresh on mismatch. The warning uses the governed threshold.
Show `LP_OUT_OF_RANGE` before accepting an increase that may currently earn
no swap fees. The existing range and its clock survive contributions.

Parse native balances and call values as canonical hexadecimal uint256 wei.
A balance above 9.22 ETH can exceed a signed 64-bit counter. Keep gas and
block-number limits separate. Before adopting these sources, verify a fresh
matching backend inventory and checkpoint. Keep prior receipts tied to their
original sources. See the [isolated scenarios](../evidence/v12-continuity-20261214/INDEX.json).

Follow the [interrupted review procedure](OPERATOR_MANUAL.md#recover-an-interrupted-rc1-contribution-review).
Pausing can leave an outstanding contribution executable after resumption.
A policy revision can invalidate a review even when the displayed dollar
amounts return to their old values. Recheck allowance independently.

For ETH, [refresh the quote after a market move](OPERATOR_MANUAL.md#retry-a-native-eth-contribution-after-a-trade-or-transfer)
and invalidate the wallet review on owner change. Position identity and
a matching policy fingerprint cannot guarantee the original marginal LP.

## Optional execution-price1 / LP-routing3

Explicit `execution_price_version:1` requires the matching LP3 runtime graph and
fixed Math binding in read/activation configuration. Its full trace must contain
the captured scope,14-word Plan and authenticated final closure. Omitted/0 keeps
historical LP2 trace requirements; a source version alone never upgrades them.
The fresh cold fixture exceeds the unchanged12M default. Use the already-existing
optional activation policy2 only after separate block/headroom/fee/configuration
review; rejection does not trigger an automatic higher-budget retry. Source
revision/context controls affect financial preparation, not healthy funded claims.
[Design, exact source admission and qualification limits](REFERENCE_SWAP_EXECUTION.md).

**Mint-profile boundary:** reader/service versions named in this guide retain
their explicit profiles. In particular, source9/schema16/V9 is not V10. The new [SeaDrop mint2/schema17/V10 source](OPENSEA_MINT.md)
adds original-recipient mint books and needs matching reviewed consumers
before adoption. Existing services, checkpoints, journals, served sites and
Anvil signing are not upgraded or relabeled by the new source.


The backend prepares an **unsigned, fully simulated Entry transaction** for a
reviewed deployment. It does not sign, broadcast, approve a deployment or connect
the public website. The associated current-NAV guard and rebalance budget are described in [dynamic liquidity](DYNAMIC_LIQUIDITY.md). Qualification of
actual Robinhood routes, feeds, trace providers and network fees remains in
[the central task](../TODO.md#task-activation-quotes).

Fresh fee-quality source uses explicit `execution_quality_version:1` with actual
Strategy/Manager/helper capability/runtime/binding checks and observed policy
owner/revision at one canonical block. Historical absent/0 is not silently
upgraded. Quality RPC failure prevents a new guarded balance review; saved
receipt recovery and independent harvest retain their existing paths. An on-chain
cap setter needs no service restart, but a config/runtime/source rollout requires
the reviewed stop/reconcile/dry-run/restart procedure with journals preserved.
[Fee-adjusted scope and limits](EXECUTION_QUALITY.md).

## Actual dependency qualification

The [current read-only campaign](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/market-followup-20261109/REVIEW.md)
adds source/control/ABI and direction/size/spot/depth evidence, not a ready live
configuration. Keep unavailable prices unavailable. Quote output or retained
idle cannot substitute for actual marginal LP or independent USD valuation.
That read-only market campaign performed no new complete activation/growth
operation; previous2% fork rejections retain their original scope. The later
[20M controlled qualification](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/gas-profiles-20261113/REVIEW.md) executes
current $100/$5 ETH/ZZZ operations with controlled feeds and synthetic depth; it
does not qualify those real market dependencies. Current3% total does not alter swap/spot/idle/caller
guards, and a source spread can consume the available marginal-LP budget.

## Current deployment and review profile

For V12, use [the paired listener settings](#listener-configuration) and
the reviewed [Entry profile](ACTIVATION_ENTRY.md#profiles-and-wallet-review).
The source9 and mint2 examples below are historical compatibility records.

Entry3 has a seven-field direct ETH/ZZZ request. Use `routing_version:3`,
no `contracts.v4_executor`, and source rows containing only
`pool_id,source_asset,asset_policy_id`. Removed route fields fail closed, rather
than being ignored. Verify `ENTRY_ROUTING_VERSION()==3`, `REVIEW_POLICY_VERSION()==2`
and Pricing `ENTRY_REVIEW_VERSION()==2` at the same pinned block. The unchanged
read schema2/accounting7 and explicit activation policy1/2 carry this capability;
the original source9 inventory is schema16 with19 callable helpers plus2 inert
Factory data children. The historical mint2 release inventory is schema17 with20
callable helpers plus2 data children; its parent read configuration explicitly
selects `mint_integration_version:2` and the required SeaDrop/helper pins. Historical routing2
configs retain their exact routed ABI and cannot prepare against fresh Entry3.
The separate old website profiles are not upgraded by this backend change.

Original source9 read configuration selects accounting7/LP-allocation1/fee-intake1
and canonicalV9; explicit mint2 selects V10. Both authenticate the complete [portfolio graph](POSITION_V7.md), including Rewards'
fixed canonical companion. Unsigned activation selects Entry
routing3/pricing2/review2, maintenance3/range1/LP-routing2/portfolio2/
confirmation3/execution-quality1. Pin Policy, Confirmation, Budget, Balancer,
math, typed LP child and actual core/periphery, including reciprocal module/parent
bindings. Fresh pins must match their corresponding parent read configuration.
No version field upgrades old contracts or grants signing permission.
Historical LP-routing2 verification passes the configured `lp_position_executor`
binding into the actual execution observer; a present address alone is not
verification. Missing helpers, wrong parent/core/runtime and historical profile
substitution fail closed. [Actual verifier tests](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/day-audit-20261031/VERIFICATION.md)
exercise the full graph, not just configuration construction.

At one pinned canonical hash, authenticate both physical LP IDs, keys, owners,
ticks, liquidity and aggregate raw amounts. Value both legs at the captured
prices. Trace entrant funds through exact Manager→typed LP child→PosM calls;
initial activation creates main only, while growth increases only the existing
main. Existing residual/idle/compound remain in incumbent NAV but cannot pay an
entrant's marginal deployed-LP execution floor. Confirmed receipt/actual deployment
comes before shares, artwork or LP amount updates.

Preparation binds reviewed controls and portfolio geometry, distinguishes raw85%
need from600/300sampled readiness and hard cooldown, and does not promise keeper
inclusion time without real telemetry. A desired-disabled live residual is still
authenticated. Source checks240seconds and60–300jitter are service policy, not an
on-chain commitment that a user action will rebalance; contributions never recenter.

Historical accounting4 retains its separately selected maintenance1/2,
LP-routing0/1 and confirmation0/1/2 paths; historical3 and earlier retain their
own codecs. Historical6/V8 remains separately pinned. Fresh7 never falls back
to those ABIs after an error. Legacy900-second
confirmation and old child creation rules are not the fresh profile.

Only native ETH and fixed ZZZ are original inputs; the two-source agreement
tolerance is3%, independently of loss budgets. Actual routes/feeds/trace providers
and website consumption remain unqualified. See [preflight](PRODUCTION_PREFLIGHT.md).

The parent read configuration requires the additional `principal_exit` runtime
pin. It must exactly equal the nested activation `migration` address/code hash;
this is an intentional alias, not another contract. Once `lpExitStarted` is true,
activation/growth drafts stop before approval, pricing or route work, including
after ordinary unpause. Existing profile3 deployments retain their old schema;
the served poplint artifact is not automatically upgraded or enabled for signing.

`executeReviewed(Request,maximumLossBps,expectedContributionPolicy)` encodes the review's captured current
contribution cap. Responses expose `reviewed_maximum_loss_bps`, actual
`execution_limit_bps` and `provenance.review_policy_version`. A later cap above
the signed maximum rejects; a tighter policy remains binding. Default
contribution loss is 3%, conversion 1%, maintenance 3%, each with a 10% hard
maximum and network gas separate. No fallback to an old Entry selector occurs.

Preparation uses profile-specific dormant status 3 for the current code and 5
for explicit historical profiles; growth requires Active 1. Native zero is a
typed currency argument, never a contract target or owner. Existing deployments,
journals and historical ABI readers keep their original profile.

Historical non-current compound is included only in incumbent share pricing.
The trace parser authenticates the exact current bucket-bearing Budget result
frame, with separate explicit historical decoding. Same-block token/dual-price
review is required for nonzero historical backing; it never satisfies a new
contribution's marginal deployed-LP floor. See [price security](PRICE_SECURITY.md).

## Actual fresh7 trace and gas policy

Fresh7 Pricing.finish always records a composition epoch: exactly one epoch0
witness for a new zero-supply bucket, and two matching epochs delimiting mark /
value phases when shares exist. Exact bucket/type, bounds, phase and historical
asset marks remain checked. Historical profiles keep their original decoder.
[The actual trace regression](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/source9-actual-entry-20261109/REVIEW.md)
replaces an unsupported synthetic assumption; it does not relax financial guards.

Activation configuration `schema:1` retains the12M legacy cap and response shape.
Opt-in `schema:2` additionally requires decimal-string
`fee_policy.max_gas_limit` (21,000–64,000,000) and `max_network_fee_wei`, plus the
existing exact fee-review and gas-price fields. It binds the same confirmed block
gas limit, applies the smaller cap to both full traces/final estimate, and rejects
unless ceil(estimate×1.20) fits in full. Network gas remains separate. Matching
website `activation_policy_schema:2` is mandatory; its configured `limits.gas`
must equal the backend's configured `fee_policy.max_gas_limit` exactly. A smaller
effective block limit remains binding, but does not permit different configured
ceilings. Pin the complete activation-configuration hash and fee-review identity
in the matching consumer. This is a backend/build setting after sealing, not an
on-chain governance call or permission to sign.

The [Robinhood gas procedure](ROBINHOOD_GAS.md) records actual32M transaction
and block execution parameters at its dated anchor, distinct from the synthetic
header `gasLimit`. Earlier public history observations do not qualify this
preparation path. The [latest bounded provider checks](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/gas-profiles-20261113/REVIEW.md#public-provider-outcome)
still find no complete canonical-hash call/estimate/trace provider. Missing
`callTracer` logs or unsupported canonical-hash calls stop preparation; numbered
blocks are not a fallback.

The operator-selected [32M activation/growth candidate](../config/activation-gas-32m.candidate.json)
uses existing schema2 software; the [review](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/contribution-gas32-20261119/REVIEW.md)
keeps older20M controlled results separate. Set `schema:2` and decimal string
`fee_policy.max_gas_limit:"32000000"`; the matching website uses integer
`limits.gas:32000000`. Full20% padding allows estimates at most26,666,666; the next
estimated unit refuses without clipping the margin. The12M default remains.
The separate 24M keeper/manual profiles retain 25% padding and do not raise claim
policy1, activation defaults or internal source/solver/payout gas budgets.

These controlled results do not approve a production provider, complete network
fees, full hosted preparation or maximum-state workload. Candidate fee approvals
and ceilings remain explicitly unqualified; never infer them from a calculated
local gas cost. Follow the [exact configuration/restart procedure](OPERATOR_MANUAL.md#contribution-gas32)
before any separately authorized adoption. All financial guards remain.

## Values returned to the wallet

| Value | Source and meaning |
| --- | --- |
| Current attached LP value | `NFT.currentLPValue(tokenId)` at the confirmed block: the NFT's share of marked deployed LP, attributed idle and compound reserves. It is not lifetime deposits, a withdrawal entitlement or claimable fees. Unavailable valuation is `null`, never an invented zero. |
| Original contribution value | Actual input amount and reviewed Oracle price/decimals, checked against `ActivationAssets.value`. Current accounting7 prices actual ETH directly at currency zero; historical profiles retain their original mapping. No assumed USD peg. |
| New deployed LP | The successful Entry/Vault execution's **marginal** deployment, taken from the fixed budget helper's accounting inputs. Incumbent liquidity, idle and compound cannot subsidize the new contribution. |
| New share issuance and LP units | Budget output and `SharesAdded`, cross-checked with the one LiquidityManager mint/increase and its PositionManager liquidity readings. Physical LP units belong to the shared pool; NFT shares are reported separately. |
| Network gas | A separate RPC estimate and observed gas price, with native-currency costs, suggested gas limit and a mandatory fee-policy review identity. It is outside the captured contribution execution limit (3% by default). |

Activation/growth minima default100/5USD and are governed for future contributions
through ProtocolPolicy; each is at least1USD and growth cannot exceed activation. The backend rejects below-floor requests before preparing approvals/traces.
The effective minimum also respects any higher pool `minDepositUSD`. Entry and
the fixed Vault helper enforce the same floors, including direct Vault calls.
See [contribution minimums](CONTRIBUTION_MINIMUMS.md) for configuration and evidence.

At the current 3% default, a $5 top-up requires at least $4.85 of new LP;
a $100 original contribution requires at least $97 of marginal deployed
LP. The floor rounds up in raw USD units, as in the contract. Idle input is not
counted as deployed LP. The NFT's existing marked value can change with prices;
do not calculate its new total by adding the contribution to lifetime deposits.
LP/royalty claim balances remain separate. The website still shows examples.

## Preparation sequence

1. Accept only a typed current-owner request. Pin one recent confirmed block hash
   with `requireCanonical`; verify the deployment anchor, sealed module/helper
   bindings, canonical lifecycle, NFT identity/reveal, custody and pool state.
2. Verify reviewed runtime hashes, fixed ETH/ZZZ admission and direct source policy,
   reviewed Vault swap venues, feed/decimal/age configuration, current Oracle prices,
   sequencer policy and configured dependency getters/storage slots.
3. Check actual balance and Entry allowance. An insufficient ERC20 allowance
   returns one exact replacement approval draft even for a smaller nonzero
   allowance. Tokens requiring a separate zero reset fail simulation and are
   unsupported by this two-transaction flow. Simulate and estimate that approval; **no activation quote is
   declared ready**. After confirmation, prepare again. No unlimited approval,
   fabricated allowance, permit, arbitrary recipient or arbitrary calldata.
4. Simulate the complete direct Entry contribution, Vault balancing and LP addition
   using the built-in `callTracer` with logs. Check original input, helper result,
   share event and actual liquidity delta. The internal probe is never returned
   for signing and still executes the contract's captured deployed-LP floor.
5. Derive liquidity minima using the requested0..1000bps tolerance. Direct Entry3
   has no separate input-conversion minimum or route. Historical routed profiles
   keep their original conversion-output minimum. These caller minima cannot relax the
   captured contribution floor or stronger venue guards. Resimulate **exactly the calldata returned to the wallet**. Economic
   outputs must agree at the same snapshot; gas may differ with calldata.
6. Estimate gas at that same hash; verify native balance, price/gas ceilings and
   final canonical hash, chain, confirmation depth, deployment anchor and age.
   Return a short-lived draft only while its deadline remains valid.

Both approval previews and complete Entry reviews validate the contribution
pool's existing slot0 response. Historical typed v4 input routes apply the same
validation to their own pool. Checks include canonical integer ABI fields, initialized TickMath bounds,
`sqrtAtTick(tick) <= sqrtPriceX96 <= sqrtAtTick(tick + 1)`, each packed 12-bit
directional protocol fee at most 1,000 pips, and a stored LP fee matching the
reviewed static PoolKey fee. Contradictory state fails closed. The inclusive
upper endpoint preserves v4's real downward-crossing boundary state; active-range
membership uses the stored tick, never a substituted floor tick. This reuses
already-required pinned reads and adds no request/response fields or RPC calls.

The outer Entry deadline is on-chain for activation/top-ups; an ERC20 approval
has no on-chain expiry. Snapshots must be at most 120 seconds old and cannot be
more than 30 seconds in the future; draft lifetime is at most 60 seconds and never
extends past the snapshot age limit. Requests and traces are bounded. Providers
without hash-pinned tracing/logs/estimation fail closed; there is no `latest`,
state-override or conversion-only fallback.

## Running the local service

Both commands require the existing schema-2 [read-service configuration](FRONTEND_API.md)
and a **separate reviewed activation configuration**. Paths are relative to the
checkout or may be absolute; no production manifest is supplied by this example.
The complete `ActivationConfig` JSON supplied with `--activation-config` is
distinct from mint/claim `TransactionConfig` supplied with `--transaction-config`.
Use separate activation and mint/claim listeners; production workers reject
combining both policies. Changing activation to schema2 must not change the claim
policy or overwrite the separate deployment/read inventory.

The CLI loads the deployment, activation and request files as strict UTF-8 JSON
objects before constructing the projection/preparer or doing RPC work. Duplicate
fields (including escaped/nested keys), nonfinite numbers and nonobject roots
reject with the existing fixed failure message. A bad request cannot first start
pricing or preparation. Correct the private input explicitly; the tool does not
rewrite files, change approvals or retry a transaction. HTTP request validation
and all typed financial checks remain separate and unchanged.

```text
python -m frontend_api.activation --config deployment.json --activation-config activation.json --request request.json
python -m frontend_api.activation_server --config deployment.json --activation-config activation.json --port 8788
```

The opt-in HTTP process binds only to `127.0.0.1`. `POST /v1/activation/prepare`
accepts the same flat request as the CLI. The normal read service stays GET-only.
The separate saved mint/claim POST candidate is not required by this service.
Bodies are limited to 16 KiB; duplicate JSON/header fields, alternate framing and
unknown fields are rejected. Errors omit upstream exception text and credentials.
No signer or broadcast method is exposed.

```json
{
  "action": "activate",
  "wallet": "<current owner address>",
  "token_id": "<canonical decimal token ID, not mint ordinal>",
  "pool_id": "<reviewed 32-byte pool ID>",
  "source_asset": "<reviewed token address; zero address for native ETH>",
  "amount_in": "<positive raw integer amount as a string>",
  "slippage_bps": 50
}
```

Use `increase` for top-ups to the NFT's current pool. Configuration and request
examples deliberately contain placeholders, not purported live addresses.

## Activation configuration schema 1

The default activation profile uses a separate schema1 configuration with the
exact fields below. Explicit schema2 adds the gas-policy fields described above;
it is not selected by changing the parent read schema or mint profile.
The parent read configuration is schema2 and explicitly selects
`accounting_version:7`, `custody_version:5`, `fee_intake_version:1`, `protocol_policy_version:1` and the
complete source9 contract graph. LP-allocation1 is authenticated on Rewards;
it is not an extra read-config key. Its required base fields are `schema`, `chain_id`,
`rpc_urls`, `deployment_block`, `deployment_block_hash`, `confirmations`,
`max_block_age_seconds`, `contracts`, `assets`; optional history/predecessor/royalty/
earnings sections retain their own exact schemas. See [read configuration](FRONTEND_API.md#deployment-configuration).

**Do not add `protocol_policy_version` to the activation configuration.** It
inherits authenticated Policy1 from Projection; an extra key is rejected. Both
configurations pin the same `protocol_policy` address/code hash and every other
shared role. `activation.contracts.migration` must equal the parent's
`contracts.principal_exit`. The parent has8 base roles, `principal_exit`,
`rewards_canonical` and14 portfolio/policy/dependency roles; its24 bindings belong
to the original source9 scope, separate from the later mint2 inventory's
17 modules/20 callable helpers plus2 inert data children. Mint2 adds its own
reviewed parent-read roles; do not relabel the original24-binding example. Authenticate Rewards.canonicalModule(),
the child's access()/rewards() and coordinator moduleAt(3) at the same block.

Native ETH has address zero, code hash null,18 decimals and its own two-source
policy; on-chain admission uses `NATIVE_ASSET_CODE_HASH()`. Exact native value is
verified at Entry-to-Vault and Vault-to-manager boundaries, not only outside.

| Field | Historical source9 / direct Entry3 contents |
| --- | --- |
| `schema` | Integer1. Missing/unknown/boolean versions and extra fields fail closed. |
| `routing_version`, `pricing_version`, `review_policy_version` | Explicit integers3,2,2. Direct Entry3/review-policy2 calldata includes `expectedContributionPolicy`. |
| `lp_routing_version` | Explicit2: authenticate Manager/Balancer, arithmetic and typed physical execution helpers and entrant-capped trace. |
| `portfolio_version` | Explicit2: authenticate PortfolioPolicy2 and configured main floor/gap with both physical legs. |
| `execution_quality_version` | Explicit1: authenticate Strategy ownership, additional-loss cap/MAX and monotonic revision. |
| `maintenance_policy_version` | Explicit3: configured85%-of-centre-to-boundary physical/reference condition or deliberate operator geometry update, with Strategy3/Budget4. |
| `rebalance_confirmation_version` | Explicit3: pinned matching confirmation child, range1/maintenance3/quality1, sampled600-second window/strict300-second maximum gap as selected policy; actual values are observed, not invented defaults. |
| `range_policy_version`, `range_policies` | Explicit1 plus a required list of `{pool_id,orientation,keeper}` covering every source pool. Manual ZZZ-in-ETH orientation and exact optional keeper policy are reviewed separately. |
| `contracts` | Exactly17 roles, each `{address,code_hash}`: `pools`, `oracle`, `liquidity`, `strategy`, `fees`, `membership`, `migration`, `entry`, `activation_assets`, `budget`, `contribution_pricing`, `balancing_router`, `portfolio_policy`, `lp_balance_math`, `lp_position_executor`, `protocol_policy`, `rebalance_confirmation`. Shared pins must equal the parent read configuration. |
| `tokens` |Exactly2 reviewed currency descriptors for native ETH and the fixed ZZZ. Fields: `address`, `code_hash`, `decimals`, `price_policy`. This inventory does not admit new contribution inputs or royalty currencies. `price_policy` has `policy_id`, `ordinal`, `policy`; policy fields are `token`, `primary`, `secondary`, `maxDeviationBps`, `assetDecimals`, `reviewHash`. Each source has `source`, `expectedCodeHash`, `independenceId`, `maxAge`, `feedDecimals`; decimals0..18 and age1..86400seconds. Native code hash is null/decimals18; no single-feed fallback. |
| `dependencies` |1..64 `{address,code_hash}` entries covering PositionManager, PoolManager, StateView, Permit2 and every applicable conversion router/factory/pool, sequencer, implementation or other reviewed dependency. The four venue pins must equal the parent's exact dependencies. |
| `sources` |1..64 `{pool_id,source_asset,asset_policy_id}` entries, unique per input/pool. Only native ETH and the fixed reviewed ZZZ are sources and already pair currencies. No route_id/route_kind fields or Entry executor pin are accepted; Vault balancing is separate. |
| `sequencer` | `{address,policy_id}` exactly matching Oracle. Explicit zero/zero only when that absence was reviewed; no implicit omission. Nonzero sequencer needs its dependency code pin. |
| `call_pins` | Up to128 `{target,data,expected}` exact getter checks on reviewed contracts, tokens, feeds or dependencies. Include applicable implementation/admin policy. |
| `storage_pins` | Up to64 `{target,slot,expected}` exact32-byte storage checks. Include applicable proxy implementation/admin/beacon slots and implementation code pins. |
| `fee_policy` | Schema1: `{estimate_includes_all_fees:true,review_hash,max_gas_price_wei}`. Positive bounded decimal-string gas-price ceiling; independent review must establish complete network-fee estimation. Schema2 additionally requires `max_gas_limit` and `max_network_fee_wei`. No missing-component zero fallback. |

Historical accounting4 keeps its explicit maintenance1/2, LP-routing0/1 and
confirmation0/1/2 shapes; accounting5 keeps Portfolio1/Entry-review1 with its own
pins. Historical6/source8 retains its23-role parent and original reward accounting.
Those configurations are not source9 templates and are never promoted
by omitting fields, changing version labels or falling back after an error.

Configuration hashes are returned in provenance. Runtime hashes alone cannot
establish a usable swap. LP2 `provenance.lp_execution` reports the bounded
catalog/revisions/work settings; `swaps_enabled` means its list is nonempty,
not that a listed venue is currently executable. Full simulation and on-chain
output/LP guards decide that. The catalog is not frozen by a wallet review.
Runtime hashes alone cannot
prove an upgradeable dependency's implementation/admin policy: review and specify
its relevant getter/storage pins, including feed proxies. Changing a source
policy, route, implementation, feed or fee model requires fresh review and config.
Unsupported fee models need another reviewed estimator, not a fabricated zero
for L1/data fees. The backend does not infer Robinhood support from generic EVM
compatibility. Suggested gas cost is an estimate, not a maximum final receipt fee.

## Confirmed range and timing context

Fresh source9 keeps maintenance3/confirmation3/Portfolio2. The main may still be
active when its configured centre-to-boundary threshold is crossed. Physical
pool and independent reference must confirm the same threshold side; the
600-second sampled window, strict300-second maximum gap and hard cooldown are
distinct. The service checks every240seconds; execution additionally awaits its
persisted60–300-second random delay and financial/custody checks.

`rebalance.eligibility_rule` is `confirmed_threshold_or_operator_geometry_update`;
`eligibility_reason` is `threshold_distance`, `operator_geometry_update` or null.
`raw_eligible_at_snapshot` and confirmed `eligible_at_snapshot` remain separate.
The report includes actual main/residual geometry, current policy fingerprint,
physical/reference threshold sides, sampled status and the cooldown boundary.
`next_keeper_check_at`/`expected_execution_at` remain null without qualified
telemetry: no sampled countdown promises transaction inclusion. Deliberate
operator geometry updates retain their explicit cooldown-gated exception.

The following compatibility labels belong to explicitly historical profiles;
they are not the fresh confirmation3 decision rule.

### Historical timing labels

`liquidity_context` accompanies both approval and full Entry drafts. It contains
current/proposed ticks, current physical LP ID, active-range status and the
strategy's observed rebalance state. `earliest_eligible_at` is the cooldown
end, not a promised execution. The warning includes this timestamp or "eligible
now"/"waiting for actual range exit or operator range update" in policy2;
historical policy1 retains its original movement label. `next_keeper_check_at` and
`expected_execution_at` remain null without qualified operating telemetry.
No fabricated 10-minute countdown is emitted. See [timing rules](DYNAMIC_LIQUIDITY.md#admission-and-rebalance-timing).

With confirmation1/2, `rebalance.raw_eligible_at_snapshot` reports the raw candidate
and `rebalance.eligible_at_snapshot` reports confirmed readiness. The separate
`rebalance_confirmation` object exposes policy, first/last samples, side/identity,
remaining seconds and readiness at that block. The status distinguishes
unconfigured, not started, stale, confirming and ready; a late observation or
changed side/identity must restart. A deliberate governed range change bypasses
the sampled window after the existing raw cooldown/price checks. A countdown is
not a service schedule or proof of continuous price history. Historical confirmation2
also reports the reference policy and physical/reference sides; a coherent
disagreement is `reference_disagreement`, not ready. Independent-source/provider
qualification remains separate from internally consistent observations.

`rebalance.range_update_pending` also reports a governed range mismatch. Policy2
`eligibility_reason` is `range_update`, `out_of_range`,
`out_of_range_and_range_update` or null; historical policy1 retains
`price_trigger`/`price_and_range`. The reason describes the candidate even during
cooldown and does not itself authorize execution. Reads use one canonical hash. The pinned
Strategy must expose the matching `rangeUpdatePending(uint256)` getter; invalid
or missing responses fail closed. See [range updates](RANGE_POLICY_UPDATES.md).

Outside-range and rebalance-due contributions remain allowed under the existing
price/cost/custody guards. Before signing, reprepare after a physical position,
range or relevant policy change; the transaction has economic minima/deadline,
not an on-chain physical-LP version lock. The schema-2 read response additionally
returns `position.local_custody` (current pool/LP ID and share denominator) and
`cumulative_gross_contribution_usd_18`; neither historical input nor pending fees
may replace `current_lp_value`. Unavailable marks stay null.

## Wallet and operating boundary

Wallet code must independently verify chain/account, deployment and exact typed
calldata; discard drafts after owner/network/configuration changes or expiry;
repeat live simulation and gas estimation immediately before user signing.
Approval confirmation requires a new activation request. Handle rejected/replaced
transactions and canonical receipts/reorgs, and refresh the NFT's on-chain value
after confirmation. Smart-account execution/fee sponsorship is not qualified by
an EOA-style call simulation. The loopback server now uses [bounded parallel workers](CONCURRENT_SERVICES.md)
and ingress/work deadlines; overload returns 503 `service_busy` with Retry-After.
Hosting still needs reviewed ingress/origin/rate policy, health/error monitoring
and actual provider/operating qualification.

RPC traces are observations from the configured provider, **not cryptographic
execution proofs**. Reviewed code and the on-chain checks enforce the limit when
the eventual transaction executes; state changes can make it revert and consume
gas. The backend cannot guarantee execution or remove oracle/governance/venue risk.

Geth documents the [built-in call tracer and logs](https://geth.ethereum.org/docs/developers/evm-tracing/built-in-tracers)
and [hash-selected debug calls](https://geth.ethereum.org/docs/interacting-with-geth/rpc/ns-debug).
Local compatibility evidence is in the [scoped verification](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/activation-preparation/VERIFICATION.md);
it does not qualify a hosted production RPC or an actual ETH/ZZZ route. Current
evidence and remaining gates are maintained in the [entry task](../TODO.md#task-activation-quotes).
The older confirmation/schema6 additions have
[historical scoped verification](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/practical-improvements-20261028/VERIFICATION.md).
Use [Entry3 evidence](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/direct-entry-v3-20261103/VERIFICATION.md) for the
direct-Entry behavior; that record predates the current accounting7 integration.
Use [fresh7 integration evidence](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/exact-lp-integration-20261106/VERIFICATION.md)
for current LP hooks and consumers. Neither record qualifies actual providers or upgrades poplint.

## Accounting7 policy and exact-LP boundary

Projection requires protocol_policy_version 2 for V12 (1 for V9/V10) and its reviewed helper/runtime.
The activation subsection pins the same helper but does not accept a duplicate
protocol_policy_version key. Direct Entry3/review-policy2 calldata includes the exact captured
entryFingerprint after the maximum loss field; source minima and entrant idle cap
are dynamic at the pinned block. Stale policy or mid-call changes revert; no
legacy Entry selector is substituted. Activation/growth writes actual Vault shares,
then Rewards settles old-weight rights before installing the authenticated new
weight. Membership adds one collective weight only at activation. Fresh7 does
not query legacy LP indices/fractions; original royalty4 remains separate.
Raw earnings replay and explicit reviewed checkpoint2 are supported; historical6
checkpoint1 is not a7 seed. This does not change contribution/preparation reads
to checkpoints. [Checkpoint scope](EARNINGS_CHECKPOINTS.md), [policy semantics](ADAPTABLE_POLICY.md).
