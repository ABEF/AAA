# Price security and factual LP verification

[20 November source/market evidence](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/market-route-qualification-20261120/REVIEW.md)
still establishes no qualified independent pair. A recent canonical block or
fresh ETH feed does not establish a recent ZZZ trade: native-v4 slot0 is the
stored pool price and contains no last-trade timestamp. Current rawL, price
alignment and a favorable directional quote are separate screens, not proof of
source truth, external depth or manipulation resistance. No price policy changes.

## Reference execution and captured valuation

Fresh execution-price1/LP-routing3 supports a reviewed external reference as a
swap venue without adopting its post-trade valuation. Original two-source bounds
price every contribution/share/maintenance check. Exact output and full quoted
market state are proven before settlement, then live freshness, agreement and
mutable-boundary checks remain. Public Oracle views stay live. The reference is
still separate from the same-core owned LP destination. This is an explicit
fresh capability, not a semantic change to old pricing2/LP2 deployments.
See [design, authority, admission and limits](REFERENCE_SWAP_EXECUTION.md).

The user-approved [spot composite source](POOL_SPOT_PRICE_SOURCE.md) separates
current-price placement from external-pool spot valuation times ETH/USD. It adds
no TWAP and does not replace the two-independent-source requirement. Temporary
reference manipulation remains possible; largest TVL is a screening preference,
not source admission. Current core guards and operating limits remain.


The selected V12 source uses accounting7/LP-allocation1, mint3, ProtocolPolicy2, maintenance3,
confirmation3 and optional portfolio2. Historical pricing-V2 evidence retains
its original source scope; unchanged pricing semantics do not upgrade old runtimes.
Ordinary samples require the physical pool and independent reference on the same
85%-of-centre-to-boundary threshold side in ZZZ-in-ETH price, using actual rounded
main bounds. This threshold can be reached while the main remains active. The
600-second sampled window may accumulate during the hard twelve-hour cooldown;
execution needs both, then one persisted 60–300-second keeper delay. Source checks
are 240 seconds; the configured maximum confirmed gap is 300 seconds. A gap-0 helper
is unconfigured and cannot authorize ordinary sampled execution. Earlier
maintenance2/confirmation2 deployments retain their outside-only policy and selected 900/300 settings; other historical profiles stay explicit.

A separate paused governance emergency capability2 may explicitly bypass chosen
financial/timing checks; exact custody/accounting remain, but near-total economic
loss is possible. It is not an automatic keeper fallback or API signing feature.
Live independent sources/routes remain unqualified. [Execution policy](LP_EXECUTION_POLICY.md),
[optional portfolio](OPERATOR_MANUAL.md#portfolio-management-controls), [emergency procedure](EMERGENCY_REBALANCE.md).

## Contribution recovery after a feed failure

[RC1 contribution checks](../evidence/popl-offline-20261231/VAULT_RC_SAFETY.json)
started with two LP positions and 999 active NFTs. Separate ETH and ZZZ
branches activated the last NFT and grew its shares. Both branches exercised
all four synthetic sources on both actions.

- At the fixture limits the oracle accepted exactly 300 bps over the lower
  price and exactly the configured maximum age. One more normalized unit
  beyond the spread or one extra second failed. The 86,400-second fixture
  age is a test boundary. Set live ages from reviewed source behavior.
- Excess spread, excessive age, zero and a reverting read caused 64 refusals.
  Both input feeds agreeing on a 1% lower price brought a minimum contribution
  below the USD floor in four more cases. Four expired requests also failed.
  Agreement alone cannot establish deployable value.
- New valid rounds with restored prices allowed the original unexpired
  requests in discarded simulations. The successful fresh reviews consumed
  exactly the submitted amounts and increased only main LP. Confirmed ZZZ
  approval survived refusal and was fully consumed on success.

Use [interrupted contribution recovery](OPERATOR_MANUAL.md#recover-after-a-price-source-outage).
These tests used controlled sources. Actual independence, liveness, source
ages, token prices, external depth and fees still require live qualification.

## Status and security boundary

The physical-plus-configured-reference confirmation below is implemented.
Qualification of a genuinely independent higher-liquidity external spot market remains
separate [reference-market work](../TODO.md#task-rebalance-confirmation-buffer);
no target-pool spot fallback is implemented or approved.

## Physical pool and independent reference

Actual physical ticks determine whether each LP is active; a different pool's
tick cannot substitute for custody or mint geometry. Maintenance3 instead starts
its ordinary adjustment condition at 85% of the actual centre-to-boundary PRICE
distance. For centre C and physical ZZZ-in-ETH price bounds D/U, thresholds are
`C-0.85*(C-D)` and `C+0.85*(U-C)`. This is not 85% of ticks/sqrt-price or an 85% token
price move. Main ±50% therefore triggers near ±42.5%, before full exit; actual
rounding changes the exact values.

With the default reference requirement, physical and independent prices must
cross the same threshold side. Target-only, reference-only or opposite-side
moves cannot confirm ordinary adjustment. `rebalanceCondition` is observable
during cooldown; `needsRebalance` adds the hard interval; `rebalanceReady` also
adds recorded maturity. Return inside/side changes, policy or portfolio identity
changes, stale observations and relevant faults invalidate evidence and jitter.
Changing main liquidity through an entrant does not reset stable confirmation.
The selected 600-second window/300-second maximum gap is sampled, not uninterrupted
history. A separate persisted 60–300-second service delay follows actual readiness.

Manual width/mode changes are explicit geometry exceptions after cooldown, with
normal prices and financial checks retained; they can repair deliberately changed
geometry without interpreting an invalid old centre as a market signal. Ordinary
threshold interpolation fails closed on an invalid centre. Governance may
explicitly relax independent-reference confirmation with a review hash and sample
invalidation; automatic keeper widths cannot coexist with required protection.

The reference remains the configured two-source USD ratio. A genuinely reviewed
higher-liquidity independent market, source independence, external depth and
outage behavior are still unqualified. The optional composite reader implements
the selected spot valuation; no TWAP is added or required by this decision.
No same-destination spot fallback is inferred. A deeper instantaneous spot or high reported
TVL alone is not manipulation proof. Price disagreement can intentionally leave
LP inactive until evidence agrees or governance uses a separately reviewed control.

Every ordinary new main, in single or hybrid replacement, verifies the actual
physical stored tick is active before mint and after mint/refund callbacks.
Value retention alone is insufficient: an inactive main can retain100% of marked
principal. Hybrid additionally proves its60% allocation floor. Initial activation,
growth and explicit emergency retain their separately documented policies.
This matters for narrow inverse-price bands: a raw spot-deviation cap does not
by itself prove the new ZZZ-price band contains that spot. Exact downward-crossing
slot0 semantics are retained. A residual starts one-sided with a full-spacing gap,
using the corresponding half main side by default (`5000`; full 10000 is governed).
After replacement, actual main/residual/idle are checked at the same captured USD
vector; market movement can later change allocation and activity.

## Implemented valuation boundary

The undeployed pricing-V2 candidate combines two-source USD checks with factual
Uniswap position and asset-movement checks. This is implemented protection, not
qualification of live price services. The user-selected disagreement tolerance is **3% (300 bps)**. No production
ETH or ZZZ source pair, heartbeat, proxy policy or conversion route is
selected or qualified by this document. Production remains unapproved.

Two different questions must be answered:

| Question | Evidence |
| --- | --- |
| Did the stated assets enter the authorized operation and actually increase the Vault's LP? | Exact transfers, native settlement, pool/range/owner binding and PositionManager liquidity changes. |
| What is that input and LP inventory worth in USD? | Two independently qualified USD price sources per economic asset, with freshness and disagreement checks. |

The first is an on-chain accounting fact. The second remains a market valuation
with provider, market, governance and common-mode risks. Correct token amounts
cannot prove that an oracle's dollar price is true. Conversely, matching oracle
prices cannot prove that liquidity was deployed.

## Current market and provider qualification

[Current20November evidence](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/market-route-qualification-20261120/REVIEW.md)
retains same-aggregator ETH proxies, stale Pyth outside300bps agreement and a
reverting API3 read. Current API3 binding/subscription cause was not refreshed
and is not inferred from that error. No independently qualified fixedZZZ pair
exists. The [9November evidence](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/market-followup-20261109/REVIEW.md)
retains its dated546.2675655bps spread and then-observed binding/round failures;
those values are not the latest market observation.

Keep market-source, runtime/control, ABI, freshness, funding and price agreement
as separate acceptance gates. Literal nonoverlapping admin-owner sets do not
prove different people, publishers or underlying markets. Public catalog absence
does not prove no custom service exists. Actual exact-token XT/LBank books are
USDT upstream leads, not USD oracles; shallow displayed books also need review.

Source disagreement consumes the separate execution allowance. For illustration,
upper input at1.03times lower input makes the97% marginal-LP floor require99.91%
of lower-marked input, leaving9bps before other costs. This does not change either
3% setting or approve that hypothetical source pair. Quotes at selected-pool spot
cannot prove which independent USD sources should be admitted.

The alternative10018 and selected destination cannot share ordinary principal
spot/reference bands at this anchor, even at the current500bps hard ceiling.
This is an execution condition, not a ban on registering future pools or a
converter rule. [Exact deductions](../reports/market-followup-20261109/routes/common-reference-bands-v2.json).

## Feed fees and recorded reference prices

The Oracle adds no separate percentage or LINK payment for price reads. Ordinary
public Chainlink push-feed getters have no per-read LINK charge. On-chain reads
consume transaction gas; off-chain eth_call has no transaction gas fee but RPC,
custom data/provider and hosting bills may apply. The default500,000-gas source-call
limit is a governed ceiling (100,000–1,000,000 via ProtocolPolicy.sourceCallGas), not a flat charge. Actual provider terms and full-operation
gas are release work; VRF/data-reporting products are separate services.

[The dated 25 October observation](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/price-reference-20261025/OBSERVATION.md)
is candidate research, not configured PoPL output. Its ETH round was last updated
the previous evening; ZZZ was calculated from instantaneous pool spot. The
catalog's second Shared-SVR proxy does not supply independent coverage. Record
current quote block/time, source update time and provenance separately; never
copy these values into a live policy or presume future freshness/free service.

## Two sources for every priced asset

[ZZZOracle](../src/ZZZOracle.sol) exposes `PRICING_VERSION() == 2` and
`priceBounds(asset)`. ETH and fixed ZZZ each need their own approved source pair;
one ETH/USD feed plus one ZZZ/USD feed is not redundant pricing for either asset.
Native ETH is address zero with 18 decimals, without a token runtime or wrapper.

Governance calls `setDualFeed` with two source addresses, their runtime hashes,
distinct nonzero independence IDs, each source's decimals and maximum age,
maximum disagreement and a review hash. Each replacement is a new immutable
policy record; `activePolicy`, `policy`, `policyCount` and `policyAt` expose its
current selection and append-only history. Configuration uses existing immediate
governance authority. This introduces no new timelock.

Every price read requires both sources to:

- Match their approved source runtime and declared precision.
- Return bounded, correctly encoded round data with a positive answer, complete
  round identity and correctly ordered, nonzero timestamps.
- Be fresh at the current block, with no future update timestamp.
- Normalize to a positive USD18 value no greater than `1e36`.
- Agree within the asset's configured tolerance, measured against the lower
  answer. Rounding cannot admit a spread just outside that tolerance.

Price-source, asset-decimals and configured sequencer calls have a governed100,000–1,000,000-gas
ceiling (default500,000) and exact 32-byte decimals / 160-byte round responses. Oversized replies,
noncanonical round widths and revert data cannot bypass those boundaries. These
are implementation limits to qualify against actual providers,
not measured live-service requirements. Maximum source age is bounded to one day;
the approved operational age must reflect the asset and feed heartbeat.

The intended configuration uses **300 basis points (3%)**. An observation at
exactly 3% is within that band; anything above it fails. This does not relax the
separate default 3% contribution execution-loss test described below. Governance can configure
maximum disagreement from 0 to 500 basis points. Zero requires
exact agreement. The 500-basis-point hard ceiling is consistent with the existing
maximum pool/reference-price guard; it is not a recommended production setting or
a claim that 5% uncertainty is safe for an operation with a 1% loss budget.

`priceBounds` returns the minimum, maximum and an observation fingerprint. The
fingerprint binds the chain, Oracle, active asset and sequencer policies and both
complete source rounds. `price` and ordinary `value` use the lower bound.
`quote(input, output, amount)` uses the upper input price and lower output price
to form a strict minimum-output reference. An optional admitted royalty or
conversion currency needs its own reviewed source pair whenever an operation
values it; no stablecoin is assumed to remain at $1. Those currencies are not
activation inputs.

There is no automatic single-source, stale-price, last-good-price, target-pool
spot or presumed-peg fallback. The obsolete `setFeed` setter and single-feed shadow getters are absent from
the current contract. Historical reader profiles retain their original semantics
and do not establish pricing-V2 readiness.

Chainlink's documentation distinguishes source quality, liquidity, stablecoin
and market-integrity risks and places source assessment on the consuming
application. Its API documents round timestamps and precision, which must be
interpreted for the selected feed rather than treated as proof of independence.
[Source selection](https://docs.chain.link/data-feeds/selecting-data-feeds),
[feed API](https://docs.chain.link/data-feeds/api-reference).

## Compatible source readers

The optional [Pyth Core reader](PYTH_PRICE_SOURCE.md) supplies the compatible
round interface with precision, confidence, publish-time and runtime checks.
It does not update feeds, select a source or prove independence. Confidence
screens a midpoint rather than widening the Oracle bounds. Source proxy and
updater qualification remain separate. ZZZ still requires two independent
qualified observations even when ETH is the activation input.

## Independence and governance still require review

Different addresses, runtime hashes or independence IDs do not prove independent
prices. Two adapters can share one underlying reporter, exchange, pool, bridge,
USD reference or administrator. A source derived from the contribution pool's
own instantaneous spot price is not independent confirmation of that pool.
Two providers covering the same sole thin market can also share its manipulation
risk. A website API quote is not an on-chain feed without a separately reviewed
authenticated adapter and its explicit trust model.

The review must identify underlying markets and reporters, shared dependencies,
market depth, manipulation cost, depeg behavior, heartbeat and deviation
settings, and source upgrade/administration authority. Runtime pins detect
runtime changes; a proxy may keep the same runtime while its implementation,
configuration or upstream data changes. Review those mechanisms and retain the
required additional getter/storage pins and operating monitoring.

Both sources must agree, so either source's outage can stop a contribution. If
both sources fail together or agree on the same wrong value, two-of-two pricing
cannot identify that error. Governance can also admit unsafe sources despite
their labels. Independent qualification, restricted operating procedures and
reviewed deployment pins remain necessary.

Current principal admission permits only hookless pools. Uniswap v4 separates optional oracle functionality
from its core concentrated-liquidity mechanism; reading its current `slot0` is
not an independent historical TWAP. A TWAP needs an actual reviewed history
mechanism and manipulation assessment.
[Uniswap v4 whitepaper](https://app.uniswap.org/whitepaper-v4.pdf).

## One contribution, one frozen price basis

[Activation Entry](../src/ZZZActivationEntry.sol) calls
`ZZZContributionPricing.beginEntryReviewed` before pulling tokens or approving
the fixed Vault; no Entry conversion remains. The caller supplies `maximumLossBps` through
`Entry.executeReviewed(Request,maximumLossBps,expectedContributionPolicy)`. The captured governed cap must
not exceed that signed maximum before funds move. The expectedContributionPolicy
argument must equal the reviewed helper.entryFingerprint, including future
action minima and idle ceiling; stale or callback-mutated terms fail atomically. Release/preparation profiles
require `review_policy_version: 2`; old execute is not a current alternative.
The fixed [pricing companion](../src/ZZZContributionPricing.sol) is created by the Oracle and authenticated to the actual Entry and Vault Budget.
It holds no user funds, approves no assets and supplies no arbitrary executor or
sweep path.

The original source and both LP currencies receive cached lower/upper prices,
decimal scales and fingerprints. Contribution and venue limits are captured before
the original source transfer and all Entry/Vault approval callbacks as well. Budget adoption must match those
exact limits; a callback cannot substitute a later wider or tighter setting. Source admission remains governed through
[Activation Assets](../src/ZZZActivationAssets.sol). A direct Vault contribution
captures the corresponding basis before receiving assets. The Budget authenticates
the exact NFT, pool, original value and packed raw pair amounts; it cannot adopt
another caller's pending contribution.

[Vault](../src/ZZZVault.sol) and [Budget](../src/ZZZMigrationBudget.sol) value
incumbent LP, attributed idle, fresh compounding and final LP using that same
lower-price vector. The intentional balancing swap can reprice incumbent LP;
the incumbent mark is recomputed after that swap before measuring new deployment.
It is not counted as newly contributed value. The final check requires unchanged
source policies and full observation fingerprints, not merely matching final
numeric answers.

The contribution's lower input valuation must meet the on-chain activation or
growth threshold, currently $100 or $5 respectively. Its **upper** input value is
used for the captured execution floor, while incremental LP is valued with the
frozen **lower** pair prices. Both net new backing and marginal deployed LP must
meet the floor; incumbent idle, old LP and historical compound cannot subsidize
it. The default contribution loss limit is 3%; existing governance can configure
future limits up to the 10% hard maximum. Stronger venue/caller minima remain.
See [execution-loss policy](EXECUTION_LOSS_POLICY.md).

Price disagreement consumes some of the available execution margin. The3%
agreement ceiling is a source-admission bound, not an extra execution allowance.
For illustration, a source input worth100 at its lower price and103 at its upper
price needs at least99.91 of new lower-valued LP under the3% contribution
floor alone. Returning100 leaves only0.09 for execution in that illustration;
a stronger venue/caller floor can require more and still reject it. Favorable actual execution can alter
the result; never infer a universal route verdict from that illustration.
A quote can therefore fail despite a cheap swap if approved bounds are too wide.
The safe response is to reject or obtain a new qualified quote, not silently
widen the loss cap or substitute one source. Network gas is separate.

### Incumbent compound during settlement

Fresh accounting7 marks ETH and the fixed ZZZ before contribution callbacks.
Fee synchronization may increase their designated incumbent compound; the share
denominator includes it at that same captured vector. It never counts as the
entrant's marginal LP, pays their execution loss or transfers old rewards to
them. No foreign-currency principal scan or late currency marking remains.
Compatibility historical-value reads return zero; old codecs/evidence retain
their original profiles. Royalty currencies are a separate ledger. Unavailable
required pair pricing still rejects the complete contribution atomically.

## Verify the actual LP, not a quoted dollar figure

[Liquidity Manager](../src/ZZZLiquidityManager.sol) verifies the actual
PositionManager pool key, tick range and Vault ownership and requires the exact
expected increase in on-chain liquidity units. It checks raw asset spending,
unused refunds, native settlement and previous balances, excluding unrelated
prefunds and donations.

A static hookless mint/increase does not itself change the pool price. The
manager requires the same exact spot before and after token pulls, approvals,
settlement and refunds. The pricing companion also captures spot before Vault's
deployment approvals and verifies it after deployment and at final accounting,
covering callbacks outside the manager. Entry keeps the basis until approval
resets and final owner/balance checks finish. A changed spot, round, policy,
unexpected debit or insufficient LP reverts the entire contribution.

The contribution's LP USD value is calculated from actual liquidity units, ticks
and current pool inventory using the frozen price basis. Ordinary current-value
reporting obtains fresh bounds; the contribution snapshot does not fix an NFT's
USD value forever. A pool's instantaneous spot remains
subject to the independent-reference deviation guard. These checks bound
execution; they do not eliminate market risk, impermanent loss or every possible
MEV cost within an explicitly allowed execution budget.

Fresh LP routing2 additionally binds source fingerprints, full Registry policy
and monotonic revision, reviewed execution revision and derived target ticks
across Vault approvals/balancing/resets. Actual-core quotes revert simulated
state; the selected exact-input swap must match quoted output/post-price.
Only the entrant budget can be swapped and deployed. Old idle/compound remains
in incumbent NAV, but only repriced incumbent aggregate physical LP is subtracted from final
aggregate LP to measure new deployment. Both legs remain incumbent backing;
entrant funds increase only the existing main and do not repair the residual. Exact raw deltas exclude prefund subsidy.
See [routing review](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/atomic-routing-20261028/REVIEW.md). These are
execution protections, not new Oracle providers or independence qualification.

## Availability, recovery and release qualification

An unhealthy price dependency stops new activation/growth, price-dependent
conversion, maintenance or USD reporting rather than presenting a guessed value.
Already funded raw-unit claims do not require an Oracle price. Governed paused parking and terminal collective holder close instead use their
own reviewed raw minima without a USD-loss promise or external custody address.
A separate [manual emergency manifest](EMERGENCY_REBALANCE.md) may explicitly
bypass selected price/financial checks, accepting potentially near-total loss;
it is never an automatic fallback. Venue/token/receiver failure can still prevent
closure or delivery.

The [backend policy codec](../zzz_ops/price_policy.py),
[activation configuration](../frontend_api/activation_config.py),
[trace verifier](../frontend_api/activation_trace.py) and
[earnings pricing](../frontend_api/earnings_prices.py) use explicit pricing
profiles, confirmed-block timestamps, reviewed policy identities and exact source
observations. Historical single-feed profiles retain their original meanings;
they are not silently promoted to V2. Unknown values remain unavailable.

The [production preflight](PRODUCTION_PREFLIGHT.md) separates approved policy,
actual observation and independent qualification. Release still needs actual
source addresses and adapters for every required asset, source/proxy review,
the selected 3% tolerance and qualified heartbeats, funded conversion routes, target-chain
gas and outage rehearsals, and independent audit/remediation. In particular, do
not enable ZZZ contributions if two defensible independent sources cannot be
qualified. No real provider or public deployment is established by mock tests.

## Execution cost without stale-price caching

One Strategy swap/compound plan reads each asset's complete dual-source bounds
once into memory. It computes the same lower-price inventory, reference ratio,
directional venue fees and upper-input/lower-output quote with the original
rounding order. The snapshot ends when that read-only call returns; there is no
persistent, cross-transaction or last-good-price cache. Actual execution and the
final contribution checkpoints still independently validate prices, fingerprints,
spot and physical LP. Shared reference arithmetic lives in an internal library;
it is not another deployed authority or configurable dependency.

Contribution marks pack the two bounds into one slot, with an explicit range
check before narrowing. The Oracle's `1e36` maximum fits in each `uint128` field.
Event/basis encoding keeps the same padded values and field order. Reward
checkpoint loops read eligibility or bucket/shares once before their local
arithmetic; no mutable dependency call occurs inside those loops.

Admission no longer repeats source validation that is already performed by its
round read. A same-currency quote validates its source pair once before returning
the unchanged amount; an unhealthy source still fails. The [security and cost
review](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/onchain-safety/REVIEW.md) and [scoped measurements](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/onchain-safety/VERIFICATION.md)
describe failure reproductions, accounting parity and local gas limits. No loss
floor, approval, owner check, runtime pin or source-independence requirement is
relaxed to save gas.

### Bounded inventory capacity

The current pricing basis only marks native ETH and the fixed ZZZ. Existing
pair compound remains incumbent backing; foreign-principal scans were removed
after proving ordinary and authenticated current canonical admission permit
only these assets. `historicalValue`/`historicalCompoundValue` remain ABI-compatible
zero reads. The defensive34-slot engineering ceiling is retained storage/code
shape, not admission for32extra LP currencies. Historical33/34-currency workloads
retain their original profiles; royalty-currency capacity is separate. Qualify
actual pair-source/callback gas without reviving foreign principal.
