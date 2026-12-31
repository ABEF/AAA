# ZZZ Collection — Proof of Permanent Liquidity

PoPL connects transferable ERC-721 NFTs to shared, Vault-managed ETH/ZZZ liquidity.
Activating an NFT attaches independently accounted LP shares. Active NFTs receive
funded LP rewards and rarity-weighted NFT-sale royalties. Principal is not
holder-redeemable during normal operation; governance can permanently end LP
activity and return the actual ETH+ZZZ to NFT owners.

**Undeployed production candidate. Production is NOT APPROVED.**

**One PoPL source release.** Use the [verified assembly](docs/DEPLOYMENT_PREPARATION.md#fixed-artwork-release-candidate)
and its [source manifest](release/popl.json) for the contracts, backend, keeper,
operator tools and unsigned website. Compiling the repository root directly
can select older code. [Claim all](docs/CLAIM_PLANNING.md#review-a-v12-wallet)
groups small balances by currency and preserves individual claims.

The [optimized Vault candidate](docs/DEPLOYMENT_PREPARATION.md#assemble-the-optimized-vault-candidate)
is available for isolated review. It has its own compiler, runtime and operator
fingerprints. [Verify RC1 from both repositories](docs/OPERATOR_MANUAL.md#reproduce-rc1-from-both-repositories).
The reference manifest and running environments remain unchanged.

Start with the **[project Todo](TODO.md)**. It combines the current findings,
release order, qualification results and acceptance checks for all 83 tasks.

The [V12 package review](TODO.md#acceptance-packages)
covers all 23 launch packages and their remaining evidence. Start with the
[OpenSea decision](docs/OPENSEA_MINT.md#v12-checkout-decision)
and the [operator checks](docs/OPERATOR_MANUAL.md#extend-the-sale-check-to-policy2-and-lp-bindings).
Public sale review alone cannot qualify the two presales.

For V12 use the [complete call sheet](docs/V12_CALLS.md), [operator procedures](docs/OPERATOR_MANUAL.md#choose-the-v12-operation)
and [current qualification results](TODO.md#evidence-by-release).
The [guarded V12 review](docs/OPERATOR_MANUAL.md#match-guarded-v12-consumers)
checks the LP accounting fix against 39 expected runtimes and both service
configurations offline. It has separate build and keeper identities.
The [V12 keeper](docs/OPERATOR_MANUAL.md#run-the-unsigned-v12-keeper) can
simulate maintenance and recover a pending journal in isolation. It cannot sign
or send transactions. Management records and diagnostics remain unsigned.
The [multi-week rehearsal](evidence/v12-continuity-20261214/INDEX.json) tracks repeat contributions
through one and two LP positions and measures the timing cost of restarts
with simulated receipts.

The [V12 backend](TODO.md#evidence-by-release) now
checks fixed artwork and original NFT identity across portfolio reads,
earnings and unsigned reviews. See the [operator setup](docs/OPERATOR_MANUAL.md#prepare-a-v12-backend).
The public site and signing restrictions are unchanged.

The [V12 portfolio](docs/FRONTEND_API.md#v12-browser-profile) checks holdings,
rewards and unsigned previews separately from the demo. The [local artwork
root](docs/ARTWORK_PUBLICATION.md#reproduce-the-offline-v12-content-root)
covers all 4,000 scheduled image lookups. Public configuration remains null.
Gateway delivery, marketplace refresh and live integration are pending.

The [paired V12 reader](TODO.md#https-wallet-qualification) completed
one 1,000-NFT wallet in 65.37 seconds and four concurrent 250-NFT wallets
in 69.02 seconds over isolated Ubuntu HTTPS. They used 4,572 and 12,241
upstream POSTs respectively against synthetic RPC. The
[unsigned previews](docs/OPERATOR_MANUAL.md#pair-the-reader-and-unsigned-previews)
use separate services with pinned configurations. End-to-end browser,
production provider and public hosting checks
remain open.

## Architecture

| Layer | Responsibility | Main components |
| --- | --- | --- |
| Ownership, mint and metadata | ERC-721 ownership, dormant minting, fixed artwork at mint in the fresh candidate, and confirmed LP evolution. Custom OpenSea checkout still needs qualification. | [Fresh NFT source](profiles/fixed-artwork/src/ZZZNFT.sol), [SeaDrop mint](src/ZZZSeaDropMint.sol), [metadata](src/ZZZNFTMetadata.sol), [mint guide](docs/OPENSEA_MINT.md) |
| Principal and LP execution | Authenticate ETH/fixed-ZZZ contributions, checkpoint incumbents, deploy actual marginal LP and issue shares. Manage one main and optionally one residual in the same pool. | [Entry](src/ZZZActivationEntry.sol), [Vault](src/ZZZVault.sol), [LiquidityManager](src/ZZZLiquidityManager.sol), [Balancer](src/ZZZLPBalancer.sol), [portfolio profile](docs/POSITION_V7.md) |
| Funded income | Allocate collected LP receipts, maintain exact-unit NFT claims, reinvest designated compound and buy/burn ZZZ. Keep royalty receipts and entitlements separate. | [FeeController](src/ZZZFeeController.sol), [Rewards](src/ZZZRewards.sol), [Membership](src/ZZZMembership.sol), [Compounder](src/ZZZCompounder.sol), [Buyback](src/ZZZBuyback.sol), [RoyaltyRewards](src/ZZZRoyaltyRewards.sol) |
| Policy and safeguards | Direct governance permissions, bounded pool/route/source configuration, independent valuation, strategy, confirmation and execution controls. | [Access](profiles/fixed-artwork/src/ZZZAccessController.sol), [Registry](src/ZZZPoolRegistry.sol), [ProtocolPolicy](profiles/fixed-artwork/src/ZZZProtocolPolicy.sol), [PortfolioPolicy](src/ZZZPortfolioPolicy.sol), [Oracle](src/ZZZOracle.sol), [Strategy](src/ZZZStrategy.sol) |
| Recovery and replacement | Governed same-pair LP movement, parking, residual consolidation, irreversible holder return and compatible pre-exit same-chain replacement. | [Migration](src/ZZZMigration.sol), [budget](src/ZZZMigrationBudget.sol), [canonical coordinator](profiles/fixed-artwork/src/ZZZCanonicalHandoff.sol), [recovery matrix](docs/CHANGE_AND_RECOVERY.md) |
| Backend and operations | Read confirmed state, index history, prepare exact unsigned transactions, and run authorized maintenance with durable recovery. | [Keeper](keeper/monitor.py), [indexer](indexer/monitor.py), [read API](docs/FRONTEND_API.md), [history](docs/EARNINGS_HISTORY.md), [operations](docs/OPERATIONS.md) |
| Website consumer | Present confirmed holdings, value, rewards and unsigned reviews. Demo and versioned integration environments remain separate; public signing is disabled. | [Website repository](https://github.com/ABEF/AAA-website), [environment map](docs/SITE_ENVIRONMENTS.md), [source10 consumer](docs/SOURCE10_WEBSITE_PROFILE.md) |

The [architecture guide](docs/ARCHITECTURE.md) explains module boundaries and data
flows. The [task register](TODO.md#tasks-by-area) distinguishes what works locally
from what still needs proof. The [function reference](docs/CONTRACT_FUNCTIONS.md) and
[operator manual](docs/OPERATOR_MANUAL.md#operator-call-tables) cover callable
inputs, outputs, permissions and management procedures.

## Liquidity and economic rights

- Contributions use **native ETH or one fixed ZZZ**, with default activation/growth
  minima of $100/$5. Placement follows the existing range's current ratio; independent
  prices verify value and actual marginal deployed LP. New funds do not recenter
  the shared LP or reset its rebalance clock.
- Actual harvested LP revenue is **80% individual / 10% equal activated collective /
  5% permanent compounding / 5% ZZZ buyback-burn**. Claims do not execute compound
  or buyback. Funded reserves, principal, royalties and mint proceeds stay separate.
- Royalties distribute actual received admitted currencies with Commun×1, Rare×2
  and Legendary×3 weights. They remain original-currency rights. The initial
  royalty cohort opens one hour after the configured mint end; LP rewards are separate.
- One contribution pool is active at a time. A logical bucket can hold one main
  and optionally one residual, both Vault-owned. The default60%/40% bounds apply
  when replacing a portfolio; they are not a continuously maintained allocation.
- Governance-triggered collective exit returns actual ETH+ZZZ by NFT shares in
  bounded owner payouts. NFTs remain transferable with old rewards and future
  royalties; LP cannot reopen after terminal exit begins.

See [economics](docs/ECONOMICS.md), [exact LP allocation](docs/EXACT_LP_ALLOCATION.md),
[royalties](docs/ROYALTY_SETTLEMENT.md) and [holder return](docs/HOLDER_COLLECTIVE_EXIT.md).

## Governance and maintenance

One human operator controls the selected governance wallet. Governance acts
directly without a timelock; the keeper and pause-only guardian have separate,
revocable permissions. Sealing fixes implementations and token/parent identities;
supported configuration remains adaptable within its controls. An explicitly
paused governance emergency may waive selected financial checks and accept severe
loss. It is separate from normal keeper automation.

Ordinary upkeep uses the configured85%-of-centre-to-boundary trigger,
independent same-side confirmation, a10-minute sampled window with a strict
five-minute maximum gap, four-minute source checks and a fresh1–5-minute jitter
after the hard12-hour minimum. Hourly harvesting remains independent. Compounding
has its own interval and the selected software waiting policy.

The keeper defaults to dry run, recovers saved transactions before new work and
never automatically resends an uncertain transaction. Use the
[operator manual](docs/OPERATOR_MANUAL.md), [keeper safeguards](docs/KEEPER_SAFEGUARDS.md),
[recovery guide](docs/KEEPER_RECOVERY.md) and [backup procedure](docs/KEEPER_BACKUP.md).

## Release and operating boundaries

The selected [fixed-artwork V12 build](docs/DEPLOYMENT_PREPARATION.md#fixed-artwork-release-candidate)
combines the pinned sources and guarded LP executor in one tree. Minting assigns the next
public artwork immediately, with no VRF. Buyers can see upcoming rarities.
The same Merkle eligibility, exact payments and activation-based royalty
weights apply. [Local construction and recovery](TODO.md#evidence-by-release)
are separate from [OpenSea checkout qualification](docs/OPERATOR_MANUAL.md#resume-unsigned-opensea-checkout-qualification).
V10, compact V11 and existing operating profiles keep their original identities.

Use the [V12 audit and improvement prompt](docs/WHOLE_PROJECT_AUDIT_PROMPT.md)
with the [changed V12 functions](profiles/fixed-artwork/FUNCTIONS.md).
The [standard Studio review](docs/OPENSEA_MINT.md#standard-studio-compatibility-review)
explains where existing OpenSea components can be reused and what still requires confirmation.

Final production-pool selection is deferred. The supplied native ETH/ZZZ pool
remains an isolated test target, including explicitly synthetic liquidity;
it is not a production selection or independent-depth proof.

An optional [complete-wallet read profile2](docs/OPERATOR_MANUAL.md#optional-profile2-separate-complete-wallet-earnings)
separates ownership/LP pages from whole-wallet earnings slices:80 core reads
instead of1,071 for1,000 NFTs and65–66 descriptors. Exact per-NFT rights, the full
24-hour history and existing limits remain; actual provider/F6/site adoption is
still unqualified. No public signing or running-site change is implied.

The selected non-live contribution profile is32M gas/full20% padding;
maintenance is24M/full25%, and claims12M/full20%. Qualification is workload-specific.
Real prices/routes, complete provider fees/capacity, maximum states, authorities,
custom OpenSea checkout and content delivery, current consumers, operating recovery and independent
audit/remediation remain open. See [current findings](TODO.md#open-findings) and
the [release checklist](docs/RELEASE_CHECKLIST.md).

Source publication does not deploy, seal, update services/sites or reset chains.
Recorded popldemo simulation, poplint integration and local Anvil environments are
distinct. Browser signing remains Anvil-only; the desktop monitor stays paused.

## Development and records

Use the [supported development environment](docs/DEVELOPMENT.md):

```bash
bash scripts/install-deps.sh
bash scripts/verify.sh
python3 scripts/sync-project-todo.py --check
```

Solidity is pinned to0.8.26/Cancun and the reviewed normal optimizer profile.
Run meaningful affected checks; do not relax size, gas, resource or financial
guards to obtain a pass. Historical test counts do not qualify later source.

[Documentation map](docs/README.md) · [Todo maintenance](docs/TODO_WORKFLOW.md) ·
[Current evidence](TODO.md#verification-and-history) · [Historical sources](TODO.md#historical-sources)
