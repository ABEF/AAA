# Post-seal configuration and public-chain rehearsals

Sealing fixes core implementations, bindings and the one ZZZ identity. Immediate
governance can change supported policy within guards, not rewrite NFT rights.
The [guarded release](DEPLOYMENT_PREPARATION.md#fixed-artwork-release-candidate) uses accounting 7, custody 5, portfolio 2, mint 3 and canonical V12. It is undeployed
and **NOT APPROVED**. The [sole Todo](../TODO.md#task-post-seal-configuration)
owns qualification; the [operator manual](OPERATOR_MANUAL.md) owns exact procedures.

Fresh execution-quality1 additionally permits governance to set the Strategy-owned
additional oracle-relative loss limit after known core fees, initial 1% and bounded
0-10%. Gross venue, captured operation and caller floors remain independent;
the separate LP reward converter retains its all-in policy. [Exact controls](EXECUTION_QUALITY.md).

Fresh confirmation3/emergency2 retains two post-seal controls: reviewed
`setRequireReferenceExit` (sample-invalidating policy change) and a separate
paused-governance manual rebalance with explicitly optional financial guards.
This is a governance trust expansion, never a keeper fallback or a way to reopen
terminal LP exit. [Complete procedure and risk](EMERGENCY_REBALANCE.md).

See [restoring settings](OPERATOR_MANUAL.md#restore-settings-and-check-pending-work).
Restoring the same values creates new revisions on versioned policies. The
[isolated control results](../evidence/popl-readiness-20261218/CONTROLS.json) identify the
successful calls and the remaining dependencies individually. Activation-asset
and price policies have distinct IDs. LP geometry can remain pending after
restoration. Minting, currency admission and capacity increases have independent
lifecycle limits.

## Configuration boundary

| Category | What remains configurable | Limit |
| --- | --- | --- |
| Governance | Direct governance wallet and proposal/acceptance handover, without delay. | No generic executor/timelock; grants, current proceeds recipient and pending nomination persist. [Check each separately](OPERATOR_MANUAL.md#transfer-authority-without-leaving-old-grants). Lost governance has no hidden administrator rescue. |
| Routine LP operation | Roles, pause, supported manual range/orientation, hard rebalance interval and operating ceilings. Policy3 uses the 85% physical/reference price-distance threshold or deliberate width/mode/active geometry change; the legacy movement field does not trigger replacement. | Applies only before `lpExitStarted`. Initial intended interval12 hours remains governable. Ordinary unpause cannot undo collective exit. |
| Compound cadence | Budget4 `setCompoundInterval(poolId,seconds)`, default 3600 and governed600 seconds-7 days. | Independent interval; no clock/backing rewrite or compound postponement of due rebalance. |
| Sampled confirmation | Fixed Strategy helper `configure(seconds,gap,reviewHash)`; selected600/300, duration60 seconds-7 days, gap 0(stopped) or at most half duration. | Source checks240 seconds; on-chain maximum gap 300 stays strict. Longer delays restart. Manual width/mode/active geometry exception keeps cooldown. No continuous-history proof. [Procedure](OPERATOR_MANUAL.md#configure-rebalance-confirmation). |
| Portfolio policy | `PortfolioPolicy.setMode`, `setTriggerBps` and `configureResidualSide` with review hashes; default one main, optional at most one residual in the same pool. Residual side defaults5000 (half); reviewed10000 selects full-side width. | Mode/active geometry changes apply after hard cooldown; flip-and-restore remains pending. Trigger-only/unused residual changes invalidate reviews without forcing replacement. Pool-specific main floor6000–9999bps (default6000), complementary residual maximum, configured positive tick-spacing gap and separate captured maintenance idle cap0–4000bps (default500). Active main and stronger financial checks remain. |
| Inputs | Enable/disable/re-enable native ETH and the fixed ZZZ with reviewed append-only source policies. | No third input or post-seal replacement ZZZ. Source, Buyback and settlement identities must match before seal. |
| LP pools | Admit initialized pinned static hookless native ETH/fixedZZZ fee tiers; one contribution pool at a time. | No generic ERC20/WETH LP admission or arbitrary different-pair movement. Movement and deposit/route cutover are separate actions. |
| LP swap selection | LP routing 3 uses a complete reviewed list of 0-4 admitted ETH/ZZZ pools, solver4-12 iterations/100000-300000quote gas (defaults8/200000), and Registry venue slippage1-1000bps. | Empty list disables swaps with no target fallback. Tighter target/venue, caller and captured loss/price guards remain. Configuration is not LP movement or an automatic operating-limit increase. |
| Conversion venues | Reviewed typed single-hop v3/v4 routes for already-earned LP balances; royalties remain in their original currencies and Entry3 inputs go directly to Vault balancing. | Conversion admission does not add an LP currency or input. Explicit wrapper-dependent routes still need wrapper qualification. |
| Pricing | Reviewed two-source USD policies, source runtimes/independence, ages and 0-500bps agreement setting; selected tolerance300bps. Governed sequencer-source replacement. | Both feeds must pass. A reviewed independent spot source may be configured. Never substitute the LP spot for a missing independent price. Captured operation prices/policy cannot be replaced mid-call. |
| Loss policy | Contribution 3%, conversion 1%, maintenance 3% defaults, each governance ceiling 10%; separate converter settings. | Stronger caller/venue minima and separate gas remain. Raw collective principal return uses raw minima, not a 3% USD guarantee. |
| Artwork and sale | Review future price, recipient, final sale end while still editable, and the supported SeaDrop stages. Reconcile checkout and contract terms after every change. | The order and artwork root are fixed. No VRF, redraw or post-seal helper binding. Preserve minted phase counts and the one-hour royalty opening. [Procedure](OPERATOR_MANUAL.md#fixed-artwork-at-mint). |
| Buyback | `setOperatingTradeUSD` from zero through reviewed `maxTradeUSD`, whose positive uint128 USD18 bound governance can change separately; zero stops buys before price/reserve reads. | Fixed ZZZ target; no administrator withdrawal of reserves or automatic keeper salary. |
| Royalties | Admit reviewed marketplace currencies and allocate only reviewed unallocated original units; no royalty conversion. | Actual received receipts and original per-NFT rights remain; no external royalty-custody exit/drain. |
| Services | Qualified RPC/hosting/API/keeper settings with preserved deployment and pending records. | A config edit does not change deployed code, safely migrate a journal or qualify a new source profile. |

Adding/changing a route or feed is security-sensitive despite immediate governance.
Review actual caller, bounds, events, dependency powers, pending transactions and
stop/restart behavior. Source-code configuration does not qualify live feeds,
routes, checkout, authorities or services. Historical
[post-seal-control evidence](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/post-seal-controls/VERIFICATION.md) retains
its own source scope.

The existing integration target's dated approximately1.101% swap fee cannot qualify a
full-balance ZZZ conversion at the default 1% ceiling at reference prices. Require
a cheaper reviewed route or leave balances backed and report unavailable. Do not
silently widen policy or use spot to manufacture independent valuation.

## When an entry review expires

Read `ProtocolPolicy.entryPolicy()`, `entryFingerprint()` and the current
pool terms together. The minimum for each future action is the higher of
the policy minimum for that action and the pool minimum. Compare integers
in USD18 before display rounding. Check cumulative capacity separately.

After `setEntryPolicy`, prepare a new `expectedContributionPolicy` from the
current verified inputs. Restoring the same numbers advances the revision
again. Recover any pending receipt first. If a ZZZ approval confirmed but
the contribution failed, read the current allowance to the exact Entry
spender. Reuse an exact remaining allowance when the refreshed action
still needs that amount. [Check a changed amount](ACTIVATION_PREPARATION.md#recheck-zzz-spending-between-reviews)
before approving or submitting anything.

The [RC1 rehearsal](../evidence/popl-offline-20261231/VAULT_RC_SALE_LIFECYCLE.json)
used two open positions, a ZZZ activation and native ETH growth. Matching
the new minimum passed in simulation. Raising the minimum by one USD18
unit blocked each otherwise current call. A separate maintenance idle
change from 500 to 499 bps and back preserved both existing entry reviews
at that snapshot. Recheck all dependencies and deadlines during live use.

## Irreversible exit boundary

Governance can pause and start [collective holder return](HOLDER_COLLECTIVE_EXIT.md).
The permanent lock prevents new mint/principal work even after unpause. Actual
ETH/ZZZ close proceeds, attributed idle and pending compound become holder
principal by frozen shares. Existing LP rewards, royalties and buyback reserves
remain classified separately; future NFT royalties continue.

There is no chosen custody recipient, all-ZZZ exit, full-balance royalty drain,
external return/completion ingress, bridge or generic sweep. Failed recipient
payouts remain backed and can use current-owner fallback. Same-chain canonical
replacement is available only before LP exit starts; the V12 importer
cannot carry terminal holder-principal accounting or reopen an exited deployment.

## Native implementation and profile qualification

Native ETH remains the actual zero currency through LP, fees, principal and
payouts. Only explicit conversion routes may use WETH. Current services/inventory
must select accounting7, custody5, portfolio2, maintenance3, confirmation3,
compound4, LP routing3, fee1, governance2, pricing2, Entry routing3/review-policy2
and the exact principal V6-format wire. [V12](FRONTEND_API.md#fixed-artwork-v12) requires explicit `mint_integration_version:3` and ProtocolPolicy2. Earlier V10 runtime/parent pins are
accounting7/LP1/mint2/canonicalV10; inventory17 includes20callable helpers plus2
inert Factory children. The historical V10 backend opts into those mint bindings with
`mint_integration_version:2`; source9/default1 keeps its V9 identity. Position length alone
does not identify a profile. Historical accounting1/2/3 deployments and journals
keep their own meanings. The served accounting3 poplint artifact is not a
qualified accounting7 integration; public deployment stays null and browser
signing remains Anvil-only.

[Dual-source prices and actual LP](PRICE_SECURITY.md) are implemented, but actual
independent ETH/ZZZ feed pairs and routes remain unqualified. Feed failure stops
affected price-dependent work. Funded claims and raw collective closes retain
their own dependency/minimum rules; neither promises recovery through a broken
token or venue. [Native boundary](NATIVE_ETH_ARCHITECTURE.md).

## Testing with real funds on Robinhood

A future authorized rehearsal needs a separate clearly named deployment,
disposable funds, exact reviewed code/configuration and per-operation/campaign
limits. Preserve production economics when qualifying production behavior;
a local$1-minimum build does not verify the$100 production floor. Direct mint
evidence does not qualify the required OpenSea primary-mint path.

Record exact chain, contracts/runtimes, assets/venues, feed/provider policies,
authorities and signer scope before public execution. Simulate exact calldata;
retain receipts, balance changes and liability assertions. Genuine venue fees,
funded distribution tests and actual marketplace royalty receipt tests are
different evidence. No public deployment/signing/transaction is authorized here.

At the end of an authorized disposable campaign:

1. Stop new mints/contributions; reconcile pending transactions and preserve journals.
2. If appropriate, govern the irreversible collective exit, close buckets,
   apportion actual ETH/ZZZ and distribute to current test NFT owners. There is
   no custody-wallet shortcut, withdrawal reset or 3% promise on raw return.
3. Claim earned rewards as current owners; account separately for pending
   principal, royalties, buyback reserve, rounding dust, mint proceeds and gas.
   Compounding belongs in returned principal, not an administrator sweep.
4. Archive manifests, receipts, remaining liabilities and final state. Removing
   rehearsal addresses from services does not erase chain or marketplace history.
5. Use a fresh reviewed deployment for the final collection. Test NFTs do not
   become final NFTs automatically, and spent gas/fees/losses are not refundable.

Do not include unrelated public holders in a disposable rehearsal. Existing NFT
and unpaid rights survive stopping services. Actual target-chain operating,
receiver-failure/recovery and gas rehearsals plus independent audit/remediation
remain [release requirements](RELEASE_CHECKLIST.md).

## Unallocated royalty recovery after sealing

Recovery2 governance may allocate admitted orphaned royalty units in their ORIGINAL
currency at active rarity weights at execution. Earned and deferred balances and LP principal are excluded. No recipient, converter, swap or oracle is involved.
Unsupported currencies require review/admission within operating capacity, initially16 and governance-expandable to64ERC20 plus ETH after gas/service review. See the [exact
procedure and inputs](ROYALTY_SETTLEMENT.md#unexpected-currencies-and-unallocated-recovery).
