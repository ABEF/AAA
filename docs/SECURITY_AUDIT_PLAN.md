# Security audit plan

Use [current findings](../TODO.md#open-findings) and the [workload map](WORKLOAD_COVERAGE.md)
for present scope. The [11 November project review](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/whole-project-review-20261111/REVIEW.md)
retains its source/ABI/storage/static findings; the [26 November keeper audit](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/keeper-full-audit-20261126/REVIEW.md)
adds separately scoped source and operating evidence. None is independent production approval.


For the [guarded build](DEPLOYMENT_PREPARATION.md#prepare-the-guarded-v12-candidate)
review the [598 detector records](../evidence/v12-guard-static-20261214/INDEX.json)
with their original scope. Reassess the 202 internal risk dispositions and
the dependency and transitive paths outside direct matches. Verify the exact
optimizer and compiler advisories, asset liveness, externally controlled
callbacks, actual deployment immutables, authority history and runtime limits.
The monitor's unsigned outage rehearsal cannot establish live signer safety.

Use the [V12 audit prompt](WHOLE_PROJECT_AUDIT_PROMPT.md) for the selected
[fixed-artwork candidate](DEPLOYMENT_PREPARATION.md#fixed-artwork-release-candidate)
with accounting7, custody5, portfolio2, mint3, ProtocolPolicy2 and canonical V12.
Rebuild its V10 base plus overlay. Scope mint2 randomness checks to legacy builds.
[Collective holder return](HOLDER_COLLECTIVE_EXIT.md) replaces external principal
and royalty custody exits. Governance permanently ends LP and pays actual
ETH+ZZZ by shares; NFTs retain transfers, future royalties and earned rewards.
No external recipient/bridge/return ingress remains. Whole-collection handoff
is available only before exit. Earlier source-scoped evidence and accounting3
service/inventory/website qualification remain historical to their original pins.
See [profile7](POSITION_V7.md); new release qualification remains open.


Current threat model: native ETH/fixedZZZ, accounting7/directgovernance2/fee1/
custody5/portfolio2/holder-exitV5; fixed80/10/5/5 and separate eligible rarity royalties.
Governance may irreversibly end LP and pay current holders proportionally. It
cannot choose an external recipient through the removed custody APIs. Immediate
configuration and reviewed replacement-code approval remain governance trust
boundaries; removing direct custody exits does not prove arbitrary successor
code honest. Whole-collection replacement is blocked after LP exit starts.
Historical internal reports retain their original source scope and do not
provide independent release approval. The seven workstreams below map to
[the security Todo](../TODO.md#security--audit).

[Current contract/LP audit](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/smart-contract-lp-audit-20261103/REVIEW.md)
uses a researched, twice-challenged [prompt](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/smart-contract-lp-audit-20261103/AUDIT_PROMPT.md),
current function/operation coverage and six-disclosure compiler applicability
review. Two scoped actual-core recovery/rollback journeys complement exact
unchanged-source normal/static evidence; no production defect or absence proof
is established by counting source bodies. Actual qualification and independent
audit remain open.

The earlier [whole-project audit execution](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/whole-project-execution-20261029/REVIEW.md) includes
two prompt challenges, exact handwritten/dependency body coverage, keeper/backend/
tooling/artwork repairs and completed callable outputs. Its scoped verification
and unresolved live/independent gates supersede no historical report bytes.

## Priorities and evidence

Fresh confirmation3/emergency2 expands this threat model: test physical/reference
same-side sampled persistence and governed relaxation; prevent automatic width
policies bypassing the reference guard; preserve mandatory reset after an observed
disagreement even if price recovers before inclusion. Manual paused governance
may select per-call financial bypass and can therefore lose almost all principal.
This is accepted governance trust, not keeper authority or immutable economic
protection. Review temporary context cleanup/rollback, retained-policy pinning,
call-boundary isolation, raw minima, exact budget/reserve separation, parked
recovery and terminal/canonical rejection. Qualify cold/maximal gas and actual
market/feed/ordering; local fixture passes are not an independent audit.

| Gate | Required decision or evidence |
| --- | --- |
| Before sealing | Approve immutable economics, authorities, dependency/recovery design and canonical-chain-loss policy. Resolve any requirement needing code changes before fixing bindings. |
| Before launch or real funds | Independent review and remediation of frozen source/configuration; all three testing layers; qualified tokens, routes, feeds, OpenSea checkout, fixed artwork and operating rehearsals. Creator-payment intake is removed; selected hookless LP fees come from actual venue collections. Token-issuer powers still require review. |
| Before collective holder return | Review irreversible governance initiation, actual ETH/ZZZ backing/minima, per-NFT shares and bounded current-owner payouts. Rehearse failed receivers, transfer/claim ordering and owner fallback while preserving earned rewards and future royalties. No external custody recipient or bridge is available. |
| Only if future protocol-managed remote operation is proposed | A separately reviewed implementation would need destination obligations, authenticated finality/channel closure, backing and transport qualification. No integrated proof intake or remote ledger remains. This is outside the current holder-return release. |

For each gate retain source/configuration hashes, exact commands and results,
failure reproductions, reviewer and unresolved risks. Use local adversarial tests,
the pinned actual Robinhood market fork, and Robinhood Testnet rehearsals;
document unavailable or substituted services. No source-only review or historical
green run qualifies a different release. Do not relax gas, size or security gates.

## 1. Governance, permissions and sealing

**Current controls:** sealing fixes module addresses. The local Strategy and
LiquidityManager implementations and venue bindings cannot be replaced.
Immediate governance controls supported feeds, assets, routes, destinations
and bounded strategy settings. Guardians can pause; keepers have no redemption
function. There is no timelock/scheduler machinery or advance notice window; governance acts directly.

- Audit the absence of a notice window: compromised governance can act immediately; no guardian veto or delay is promised. Verify direct governance authentication, two-step wallet replacement and the absence of timelock scheduling/executor selectors. Current movement/parking requests use their own deadlines; the retired external-custody approval is not a current control.
- Build and test a complete role/call matrix, including bootstrap, callbacks,
  compromised keepers/guardians, governance operations and forbidden module rebinding.
- Verify all post-seal changes preserve custody and historical liabilities. Audit
  same-native-pair pool admission: an unsafe approved destination or malicious feed
  can lose funds despite the absence of a wallet-sweep function.
- Rehearse multisig/key rotation, lost signer quorum and emergency pause/parking.
  Verify that global pause stops ordinary work but still permits separately
  authorized paused collective holder return and separately guarded earned
  claims; it is not a guardian veto of governance or an external-custodian fallback.
  Record what is impossible after key loss; do not imply an administrator override.
- Approve the [change and recovery boundaries](CHANGE_AND_RECOVERY.md) before seal.

## 2. Shared LP accounting and economic manipulation

**Current controls:** each logical bucket accounts for one main LP and at most
one optional same-pool residual, with independent nonredeemable NFT shares.
Entry checkpoints incumbents, increases only MAIN and prices shares at aggregate
NAV. Compounding does not issue shares. One contribution pool is selected at a
time; four permanent historical bucket slots remain. Fresh exact-unit LP books
are native ETH and fixed ZZZ only. Royalties have a separate default capacity of
16 ERC20 currencies plus ETH, expandable by reviewed governance up to64 ERC20.
Capacity is not automatic admission, guaranteed token transferability or a new
contribution asset. Historical fractional/multi-asset codecs remain historical.

- Independently reconcile each asset across 1,000 varied NFTs: principal, idle,
  new shares, compound reserves, liabilities, paid fees and unallocated donations.
- Exercise entry/top-up front-running, pending receipts, tiny amounts, exact-unit
  allocation phase/cursors, manipulated prices, dilution, repeated rebalances and custody migrations.
  Prove incumbent assets cannot subsidize the captured marginal-LP entry floor
  (97% at the new default contribution cap), including conservative upper-input /
  lower-LP prices and callback changes to policy.
- Recheck worst-case combined settlement gas with real admitted assets/venues.
  Local fixtures and one-pool population tests do not bound every dependency cost.
- Separate accounting conservation from market-value losses and impermanent loss.
- Treat attributed idle as share-backed principal, not free dust. Verify its
  reinvestment cannot alter shares, draw from another bucket or subsidize a new
  contributor. Distinguish compound/buyback reserves, raw fee-split remainders, exact NFT
  pending units/phases and unsupported/unallocated receipts. No generic clear-to-address
  function may bypass those owners or purpose restrictions.
- For the idle-compounding candidate, verify the existing LP is increased,
  whole-bucket starting prices/cap and exact released compound are captured,
  venue guards and the 5% idle ceiling remain, and failures roll back the
  coordinated compound cadence. Check the current bounded actual-core sizing
  and zero/one balancing swap, reviewed venue selection after withdrawal, thin
  pools, callback receipts and empty-catalog refusal; the retired two-pass path
  is not a current execution requirement. Reduced dust must not become an
  unbounded swap loop or waive the marginal
  deployed-LP contribution floor.

Future external collateral/integration consumers must separately review
callback-time NAV reads during an in-flight contribution or LP mutation. The
current API reads a confirmed block; that does not establish that every internal
transaction-time view is a safe external price oracle. No presently reachable
user-controlled callback exploit or current collateral consumer was established
by the third pass; do not relabel this integration caveat a proved fund-drain path.

## 3. NFT ownership and reward distribution

**Current controls:** current owners claim NFT-indexed entitlements; approvals to
transfer do not authorize claims. Fresh unclaimed exact-unit balances and pending allocations follow
the NFT; historical fractional ledgers retain their original codecs. Activation is permanent despite artwork downgrades or custody movement.
The fixed 80/10/5/5 split uses 20-raw-unit batches (16/2/1/1); up to 19 raw units
per boundary settlement go to incumbent owners. This exception is not a lifetime
cap. Separate actual royalties use activated rarity weights 1/2/3; ERC-2981's
fixed 5% request cannot force marketplace payment.

- Verify both claim/transfer orderings, operators, contract recipients, callbacks,
  batch rollback, multiple NFTs per wallet and pending receipt synchronization.
- Verify equal collective membership, no retrospective entry claims, and the
  collection-time membership policy for previously unharvested venue fees.
  Current-pool entry fees and funded dust must settle under incumbent weights;
  allocated or converted balances must not receive another 80/10/5/5 split.
  Historical creator/remote event decoders must not enable new current intake.
- Qualify each asset's dust value and entry-frequency incentives; test actual
  royalty receipt, transfer and payout on the selected marketplace.
- Evaluate configurable splits **as a design proposal only**: possible incentive
  flexibility versus governance extraction risk, complexity and holder promises.
  Any proposal needs explicit approval, bounded totals, notice and checkpointed
  effective epochs that cannot rewrite accrued rights. No setter exists or is
  authorized here; changing sealed local fee code is not supported.

## 4. Oracle, keeper and strategy vulnerabilities

**Current controls:** reference-price freshness/deviation, swap output limits,
deadlines and rebalance thresholds/cooldowns constrain execution. Strategy code
is fixed; governance adjusts only supported parameters. Keeper transaction
journals and budgets supplement on-chain controls, not replace them.

- Test stale/manipulated feeds, sequencer outages, compromised keepers, repeated
  rebalances, unfavorable swaps and sandwich/MEV costs on qualified venues.
- Quantify actual execution/gas losses, range behavior and parameter tradeoffs;
  slippage guards do not guarantee best execution or prevent impermanent loss.
- Rehearse RPC disagreement, unavailable prices, keeper downtime, ambiguous
  broadcasts, restart and signer rotation without duplicate execution or budget reset.
- Qualify monitoring and failure alerts using the [recovery runbook](KEEPER_RECOVERY.md)
  and [operating rehearsals](KEEPER_REHEARSALS.md), including off-host recovery.

The [operator-selected execution record](LP_EXECUTION_POLICY.md) separates the
implemented policy3/Budget4/confirmation3 timing and explicit execution-price1/LP-routing3 bounded execution
from actual market qualification. Audit both physical legs, main-only entrant
increases, stable versus liquidity-sensitive fingerprints, full-side versus
half-side geometry and post-cost active-main 60%/residual 40% floors. Test fill,
reversal, disable/merge and all-leg park/move/exit/canonical drains. See the [new scoped review](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/atomic-routing-20261028/REVIEW.md). Timing exceptions are settled: hard initial
12 hours, operator width-change exception after cooldown, separate compound interval. Review route selection
at full post-close size, on-chain versus service-only restrictions, jitter
restart/reroll behavior, public entrant-only contribution swaps, bounded quote/single-swap costs and proxy
upstream changes. The [current scoped verification](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/optional-portfolio-20261030/VERIFICATION.md)
records local actual-v4-core and offline behavior, not all economic cases; actual economic qualification remains open. Timed 10% replacement is a separate optional state-machine design, not
a small TWAP setting or a selected release feature.

### Keeper-originated manipulation

The [dedicated task](../TODO.md#task-security-keeper-manipulation) owns status.
Model a compromised keeper trading through separate wallets, timing valid
maintenance and coordinating other traders. Fixed sizing/ranges/recipients,
fresh prices and loss bounds reduce discretion but do not prove no profitable
attack. Compound cadence V3 is implemented mitigation: its independent interval waits after
LP creation/replacement; all standalone compound yields to eligible rebalance or
adaptive selection. Rebalance retains priority and does not read lastCompound.
No 24-hour production default or cumulative-loss restriction is selected.

Evaluate every relevant swap surface separately: rebalance, compound, buyback
and reward conversion. Include repeated permissible losses, current fee/depth,
the liquidity remaining after our old LP closes, and input/output bounds that
could leave extraction profitable. Focused fork evidence must record attacker
profit after costs and protocol loss, rather than treating a passing guard as
economic safety. Retain pause/revocation, bounded retries and turnover/loss
alerts; update the operator procedure for each justified change.

The [current scoped hardening](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/manipulation-hardening-20261027/REVIEW.md)
adds post-callback keeper/pause checks to rebalance, compound and buyback and
keeps paid-revert cooldowns visible in matching health/checkers. Controlled
privileged/dependency callback and inert receipt fixtures do not establish
unprofitable manipulation. The delegated economic-attack simulation was blocked
by a platform security screen; actual profit, post-close depth and fee/ordering
qualification remain open in the task ledger.

### Outside-actor manipulation

The [dedicated task](../TODO.md#task-security-external-manipulation) owns status.
Use Robinhood's actual [sequencer-arrival ordering](https://docs.robinhood.com/chain/differences-from-ethereum/)
and [absence of a public mempool](https://github.com/chainstacklabs/robinhood-chain-sequencer-feed).
Do not assume Ethereum-style pending transaction visibility. Evaluate predictive
price manipulation, flash-funded/multi-block activity, RPC/provider information
leakage, sequencer trust, backrunning, liquidity removal/addition/JIT and failed
maintenance gas grief. Distinguish legitimate external LP fee/arbitrage revenue
from an exploitable protocol loss.

Review actual independent sources, stale/correlated data and bounded divergence.
The 3% feed agreement band, spot tolerance, swap minimum and total maintenance
loss limit are different controls. Qualify depth-aware/fee-aware bounds against
raw asset and gas/trading-cost witnesses. Protected submission is optional and
unqualified: provider auction hints can reveal pool/direction before ordering.
Assess confidentiality, fees, fallback/recovery and sequencing assumptions;
do not enable a private-labelled method or an unsupported Flashbots endpoint
as an assumed security upgrade. Actual hostile-ordering and independent review
remain open; the timing fix alone is not a no-MEV guarantee.

## 5. External dependencies and revenue accounting

Recovery2 allocates only reviewed admitted unallocated royalty units in their
original currency at current active weights. Audit prior earned/deferred/exact-pending
exclusion, governance pre/post lifecycle checks, same-currency backing and one-time
event replay. No swap, unwrap, price feed or converter remains for royalties.
Review the16default/64hard ERC20 admission capacity, governance expansion evidence and cold/faulted gas budgets, pathological-token liveness, current-owner
claims and fixed-successor forwarding. [Current scope](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/royalties-in-kind-20261105/REVIEW.md).

**Current controls:** exact balance deltas, admitted assets and selected runtime/
configuration pins constrain transfers. Actual local LP fees, royalties,
principal and mint proceeds have separate accounting paths. The selected
hookless pool earns conventional LP fees for its position; protocol fees are not
PoPL revenue. Pons creator inboxes and remote fee intake are removed from current
contracts; historical readers/evidence do not re-enable them.

- Review selected static hookless v4 dependencies, token-issuer and optional conversion-wrapper upgrade/admin powers, transfer taxes, rebases,
  blacklist/freeze behavior, oracles, content availability and provider outages.
  Code hashes alone do not describe mutable proxy/storage behavior.
- Reconcile actual receipts per asset; test prefund quarantine, duplicate/delayed
  funding, partial/no-op burns, failed swaps and rollback with healthy claims intact.
- Verify current fee intake cannot classify an unsolicited raw Vault prefund,
  principal transfer or historical creator message as newly received LP fees.
  Actual PoolManager donations create funded fee growth; distinguish them from
  organic trading volume, and exclude past harvested income from newcomers. Separately review ZZZ
  issuer upgrade, freeze, blacklist and migration powers; removing creator-payment
  integration does not remove those dependency risks.
- Verify ordinal order, partial-sale rarity mix, receiver callbacks, predictable
  next slots, batch rollback and original-recipient limits after transfer.
  Compare [standard Studio](OPENSEA_MINT.md#standard-studio-compatibility-review)
  with the authorized Merkle flow. Verify exact gross prices and reserved slots.
- An admitted broken
  optional royalty asset defers only new eligibility for that currency; verify old-cohort receipts, successful activation and recovery. Exact unreadable backing can still block canonical handoff.

## 6. Protocol availability and long-term recoverability

**Current controls:** parking retains attributed principal in Vault; governed
resumption/migration has explicit guards. Local pool moves require the same
ordered native ETH/fixed-ZZZ currencies. Current production admission permits
static hookless native ETH/ZZZ keys on pinned Robinhood dependencies, not generic
ERC20/WETH pairs or arbitrary new DEXs/hooks. Historical manager branches do not
expand that admission. A future compatible destination needs dependency review.

- Preserve and qualify the [same-chain handoff](CANONICAL_HANDOFF.md) for complete
  collection replacement: it carries NFT ownership, membership, shares, both
  ledgers and classified backing. It is supported only before collective LP exit;
  the current importer does not carry the terminal principal-payout ledger.
  Ordinary same-pair pool moves and collective holder return leave NFT/reward
  rights on their canonical chain. There is no operator custody address for
  bridging or issuer exchange. [Future whole-protocol cross-chain design](CANONICAL_HANDOFF.md)
  and post-halt recovery are explicitly deferred, not conditions for this release.
  Unsupported cross-chain canonical activation must continue to fail closed;
  do not imply sealed code can acquire that design from a configuration change.
- Audit successor admissibility, authentic owners,
  immutable traits, eligibility/shares, per-asset liabilities/exact raw phases, fixed
  artwork order, closed sale, royalty opening and in-flight/late receipts. Prove single active ownership/claim rights,
  a terminal source commit and no timeout resurrection. No principal execution
  budget, including a governance-raised cap, may haircut funded reward
  liabilities. Separately assess lost governance
  quorum and unusable immutable contracts; this plan does not solve every outage.
- For collective holder exit, audit exact principal plus pending compound,
  per-NFT allocation, current-owner binding and bounded push/fallback payments.
  Preserve earned LP/royalty liabilities and buyback reserves separately; no
  external custody transfer, conversion/sweep or return-to-pool ingress remains.
  Local permanent pool reservations prevent alias reassignment; they do not
  authenticate remote LP value or rewards. Timeouts cannot authorize write-offs or fabricated
  backing. Any future protocol-managed remote feature requires a separately
  implemented and reviewed transport/proof/accounting design; no integrated
  proof framework or remote ledger remains in this release.
- Document unrecoverable external failure cases; backups cannot restart a stopped
  chain, thaw a token or upgrade sealed code. Do not promise universal recovery.

## 7. Cross-contract and infrastructure vulnerabilities

**Current controls:** typed Entry calls bind original-source value and current
ownership; a bounded claim router pays current owners. Confirmed read/unsigned
intent tools and isolated keeper rehearsals exist; the website still simulates.

- Audit complete ingress-to-LP and receipt-to-claim paths for reentry, stale
  authorization, approval leakage, wrong destinations and atomic failure rollback.
- Test reorg/replay handling, stale or compromised API/indexer data, wrong-chain
  signing, account changes, failed receipts and incomplete historical backfills.
- Review frontend/deployment integrity, secrets/signers, RPC trust, dependency
  supply chain, monitoring, exclusive keeper operation and off-host restore.
- Require independent audit/remediation and exact-release operating/configuration
  sign-off. Open gates remain open even when every local regression passes.

## Function-level adversarial review procedure

Use the [652-row callable inventory](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/system-adversarial-20261026/COVERAGE.md)
for constructors, functions and receive hooks; review private/base/library paths
with their concrete callers. Each callable needs multiple appropriate cases,
covering caller/input/lifecycle/order/callback/dependency/market/recovery axes
where relevant. Getter/default/ABI cases differ from fund-moving attacks.
Label static reasoning, existing exact-pin execution, fresh tests and unresolved
qualification separately. A matrix row or test-source link is not a passed test.

Retain complete-path semantics when hardening: owner callbacks can legitimately
change later batch claim payouts; a numerical source-agreement pass need not make
an execution budget feasible; optional currency outages must not invent backing.
Use the actual adapters with inert transports for malformed RPC/JSON/envelope,
canonical chain identity, bounded retry/failover and terminal-budget cases.
Verify stalled DNS/header/body containment separately from socket inactivity
timeouts. The source main-progress watchdog must stop notifying during blocked
work, and actual systemd must kill/reap every signer descendant before restart
with the journal intact; API worker deadlines are a different boundary.
Limit file reads before allocation, reject duplicate/nonfinite values and avoid
raw argument/provider diagnostics. Verify existing reports/journals are preserved
on failure; matching local checksums do not authenticate observations.

## Current composition and historical-code boundary

Audit Migration.moveFunds/movePool/resume only for admitted native ETH/fixedZZZ
fee tiers before collective exit. External custody, conversion exit, issuer
exchange and bridge executors are removed. Verify irreversible start authorization
and Vault callback barrier; final fee/dust/compound classification; every bucket's
shares and exact output conservation; 1,000-ordinal bounded allocation; current
owner, paid markers and callback/gas isolation in direct payouts; and owner-only
fallback. No principal payment may enter fee history or consume reward/buyback
backing. A failed bucket close can block Ready; a failed recipient cannot block
other Ready payouts. Test missing/duplicate inventory, zero output under explicit
minima, partial closure/transfers and no reopening after unpause. Raw close has
no oracle-dependent aggregate USD guarantee.

Review the current Vault/Budget/canonical interfaces, exact transient native/
token balances and allowances, other-bucket/donation isolation, current and
historical compound, entry marginal NAV, local fee dust/late venue receipts, composition
epochs and successor import. Authenticate complete records and exact classified
backing; native receiver protection must not be counted twice. Whole-collection
capture rejects lpExitStarted permanently; canonical V12 does not import the
terminal principal payout ledger. Repeated successor and
funded-abort paths need version-compatible source/destination code and actual
dependency qualification.

The [former typed pair converter](GOVERNED_CUSTODY_HANDOFF.md) and V3 bridge/transport
implementations are removed. Their [historical evidence](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/pair-composition/VERIFICATION.md)
does not verify a current execution path. Check that retired module bindings and
selectors fail closed; do not prescribe an operator bridge switch or use old
transport fixtures as finality evidence. Real routes, tokens/proxies, optional
wrappers, MEV, destination custody and worst-case gas remain separate operating
and independent-audit gates.
