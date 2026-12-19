# PoPL operator manual

Use the [project Todo](../TODO.md) for open findings, evidence and priorities.
Start with the [release order](../TODO.md#release-order) before irreversible
work. This manual covers exact inputs, guards and recovery. No example
authorizes a live action.

**One selected PoPL release.** Start with [offline assembly](DEPLOYMENT_PREPARATION.md#fixed-artwork-release-candidate).
Use the same completed directory for all `--source-capsule` and
`--fixed-artwork-source` arguments. Examples call it `/review/NEW-PoPL`.
Check `POPL.json` against the reviewed manifest and match the
[guarded consumers](#match-guarded-v12-consumers) before any adoption.
Use the [mint3 procedure](#fixed-artwork-at-mint) and [function changes](../profiles/fixed-artwork/FUNCTIONS.md).
V12 identifies the canonical accounting interface. No randomness service is
required. Earlier examples and evidence apply only to their original builds.
Stop on disagreement. Preserve the existing service and journal, prepare a
fresh directory and repeat the affected review. No installation or restart
is required for offline checks.

## Review the V12 portfolio

Use the [separate V12 source](https://github.com/ABEF/AAA-website/tree/35974597c6acbc519caf82dc26c65621f907690f/v12)
and [browser procedure](FRONTEND_API.md#v12-browser-profile). Leave the public
release null and the shared signer Anvil-only. The existing demo and hosted
integration have no dependency on this directory. No keeper job or contract
call is needed for this review.

| Operator action | Inputs and checks | When to stop or retry |
| --- | --- | --- |
| Verify images | Match the [offline root and checksums](ARTWORK_PUBLICATION.md#reproduce-the-offline-v12-content-root), fixed order and selected website tree. | With the reviewed backup enabled, a failed primary can use the same verified file under the pinned CID. If neither verifies, restore the original bytes and select **Retry image** on that NFT. Never change the ordinal or use a different picture. |
| Inspect holdings | In the isolated review copy, enter a nonzero 20-byte wallet address. Check the chain, confirmed block and owner. Each page checks the entire summary and up to eight cards. | Refresh after the 120-second limit or a changed account, checkpoint, asset set or invalidated block. Clear removes the in-memory view. No wallet access is required. |
| Review rewards | Compare ETH, ZZZ and each royalty token by exact address and decimals. ETH totals exclude tokens. Inspect 24-hour and all-time earnings separately from earlier payouts. | Missing prices leave raw amounts intact. Treat unverified balances as unknown. Do not count a conversion, payout or principal return as income. |
| Check the two block labels | Compare **Portfolio block** with **Preview block**. A later confirmed preview rereads every distinct NFT included for payment at both exact hashes. Contributions check the selected NFT. Ordinary price movement may change the new estimate. The page retains the earlier balances, earnings and artwork. | Stop if either block is unavailable, the owner, shares, LP identities, ranges or lifecycle change, or the selected claim no longer matches. Refresh the portfolio and review again. Never resend automatically. |
| Review activation or growth | Choose native ETH or fixed ZZZ and enter the token quantity in decimal units. Check the Entry recipient, amount, limits, marginal LP and gas. Exact approval, if needed, is a separate preview. | Approval creates no LP. After any separate approval confirms, refresh and reprepare. An expired or mismatched preview cannot authorize a retry or a send. |
| Review a reward claim | Select a funded LP or royalty balance for that NFT. Match ledger, asset, units, router, owner and simulation. Royalties retain their original currency and the one-hour opening rule. | No direct mint, signing or submission is available. If the balance changed, refresh. ZZZ already converted to ETH must not be claimed again as ZZZ. |
| Preview claim all | Enter the owner address and select **Preview claim all**. Start at the displayed page. Check each amount by NFT, LP or royalty ledger, token address and decimals. A group selects up to 32 funded entries. One NFT may have many entries. | Only **Next batch** passed final simulation. Compare the router, gas budget and exclusions. Unavailable balances stay unknown. A failed transfer reverts the entire submitted batch. Review the healthy entries separately. |
| Filter small balances | Default on. Combine open LP and royalty claims by token address across the wallet. $0.35 and $0.65 of ETH qualify together. Different currencies never add up toward $1. | The exact threshold is inclusive. Continue discovery for partial subtotals. Compare the actual batch with the fee ceiling even if the combined currency reached $1. |
| Include excluded amounts | Select **Include balances under $1** or **Include tokens without a USD price** independently. Either change restarts discovery. | No contract change or keeper action. Unreadable balances stay unknown. Use an individual claim for a skipped item. No entitlement expires. |
| Isolate a refusal | Review the [simulated subset](CLAIM_PLANNING.md#review-a-v12-wallet). Check each NFT, asset and ledger. | Oversized batches shrink. If execution fails, the planner can test one currency separately. Ambiguous failures remain unresolved. Never send an earlier batch after the owner or balance changes. |
| Review next group | Check the next currencies or NFTs at the same portfolio block. Each press reads at most eight additional off-page cards for discovery. The scan wraps once. | Each review replaces the previous one. No payout is queued. Refresh after any confirmed payout or a change of owner. If earlier entries were excluded, start a fresh review or select them individually when healthy. |
| Check a lifecycle change | Inspect confirmed state after activation, growth, price changes, parking, recovery and collective exit. LP exited uses Activated art and retains royalty rights. Check pending, paid and zero principal separately. | A preview cannot change artwork. Public metadata retrieval and ERC-4906 refresh need separate marketplace observation. Never reopen exited principal. |

A missing LP valuation blocks a contribution preview. A missing USD quote
alone does not block review of a verified claim in raw units. Both the
60-second draft and original 120-second portfolio limits apply, with any
shorter configured limit. A new preview never extends the original view.
[Reproduce the moving-block check](FRONTEND_API.md#verify-unsigned-previews-across-blocks).

If the reviewed setup is unavailable, stop the isolated viewer, discard its
in-memory session and keep the last reviewed sources and evidence. No service
restart, signer change, journal edit, site replacement or new transaction is
part of this procedure.

## Recheck a contribution after a change

Use the [entry procedure](ACTIVATION_PREPARATION.md#v12-entry-review) with the
[reviewed preview results](../evidence/popl-readiness-20261218/ENTRY.json).
The website is unsigned. Keep the public configuration null and signing Anvil-only.

1. Read the owner, active status, current LP, both physical IDs when present,
   pool, admitted token, decimals, policy fingerprint and effective limits at
   one confirmed block. Use the holder's amount in raw units. Both current
   inputs use 18 decimals. For example, 0.05 ETH is 50000000000000000 wei.
   Its USD value varies. Check the current minimum and the separate gas budget.
2. With native ETH, send no approval. The reviewed native value must equal the
   input. With ZZZ, verify the token contract and Entry spender. If approval is
   needed, review only the exact amount, with zero native value. Confirm the
   allowance and prepare again. Approval alone creates no LP or artwork change.
3. After another deposit, a transfer, policy change, stale quote, moved market
   or failed preview, refresh the exact NFT and re-simulate. An unrelated
   deposit can change the number of shares. An old minimum that still passes
   does not establish the old preview. A seller can still have an allowance
   after a refused transaction. Check it before approving again or revoking it.
4. Match the successful execution receipt with the current owner, Entry inputs,
   marginal deployed LP, net added value, shares and actual on-chain position.
   Only then use the confirmed stage for that NFT's image. Check residual
   custody separately. A reverted contribution leaves a confirmed prior
   approval intact and can cost gas. Resolve unknown transaction status by the
   original hash before preparing another action.

## Restore settings and check pending work

Use the [operator calls](V12_CALLS.md) and [control coverage](../evidence/popl-readiness-20261218/CONTROLS.json).
The examples below are isolated readbacks. Obtain fresh values and review hashes for the actual deployment.

| Operator goal | What to write and verify | Follow-up |
| --- | --- | --- |
| Restore a minimum | Governance reads `ProtocolPolicy.entryPolicy()` and `entryFingerprint()`. Example previous settings for `setEntryPolicy` are 100000000000000000000 USD18, 5000000000000000000 USD18, 500 bps and a new reviewed bytes32 hash. | Read the new revision and fingerprint. Discard old contribution reviews even if the numeric values match. Never reuse an earlier signature. |
| Restore a currency or feed | Revalidate token, decimals, runtime and both sources. Read `activePolicy(asset)` separately on ActivationAssets and Oracle after each write. Verify new IDs, bounds, enabled state and revision against the reviewed configuration. | Preserve old policy history. Refresh affected review pins and verify the service configuration before resuming. Do not edit an old checkpoint or pending intent. |
| Restore LP controls | Read `PortfolioPolicy.configurationPending(bucket)`, `Strategy.rebalanceCondition(bucket)`, `RebalanceConfirmation.ready(bucket)`, the active geometry and both position IDs. | A mode or geometry change followed by restoration can still require an adjustment. A pending manual adjustment follows the guarded path after cooldown. Wait on compounding. Harvesting remains independent. After the adjustment verify old liquidity is zero, new IDs are Vault-owned, pending is clear and the cooldown restarted. |
| Restore confirmation | Verify duration, maximum gap, reference requirement and active keeper range policies. With the selected policy use 600 seconds, 300 seconds maximum gap and the independent reference. | The reference requirement and automatic keeper range choice cannot both be enabled. Clear an incompatible automatic range choice before restoring the reference. Rebuild invalidated samples. Never relax the reference to force a normal trade. |
| Cancel preparation before freeze | Governance reads `preparationActive()`, `preparationHash()` and canonical state. Call `Access.cancelPreparation(currentHash)` only for the matching active notice in operating state. | A later notice has a new hash. Recheck pause and role grants. A pause survives cancellation. Preparation locks keeper changes, so pause first if a key is compromised. After freeze follow the funded abort procedure. |
| Check a closed sale | Compare accepted payment recipient, reviewed price, helper, stage counts, NFT-keyed SeaDrop settings, mint end and opening time. | A successful setting write cannot reopen a finished sale. A price change requires matching reviewed stage terms. Check the new root if paid leaf terms change. Verify the marketplace separately. |
| Recover earlier royalties | Read `openingPool(asset)`, `liabilities(asset)`, `orphaned(asset)` and the actual balance. Synchronize and re-read at a confirmed anchor. Only reviewed orphaned units can be allocated by governance. | With a positive opening weight, synchronization can credit the entire opening balance and leave zero to allocate. With zero opening weight, later activation alone earns none of that earlier receipt. Review the current active cohort before any explicit partial or full allocation. |

These on-chain changes need no contract restart. A changed policy identity can
invalidate a service review. Check the current release and operational pins
before any separately approved service adoption. The control file distinguishes
successful projections, refusal cases, setup-only calls and missing dependencies.

### Repeat the isolated release checks

Use a fresh private output path for each case. The [harness](../rehearsal/popl-readiness/entry.py)
requires the admitted PoPL assembly, a matching Node runtime and the
pinned synthetic Anvil inputs on the Windows lab host. Run from the repository
root. Keep the existing guarded gas and population inputs read-only. Never use
a service journal, production configuration or a running node here.

~~~powershell
$dir = "rehearsal/popl-readiness"
$lab = @("--cache", "cache-q03-fullgraph-20261203", "--population", "cache-guard-graph-population-004", "--anvil", $verifiedAnvil)
python -I -B "$dir/entry.py" @lab --output "$newFolder/native" "$capsule" native
~~~

Set `$verifiedAnvil` to the approved executable, `$capsule` to the reviewed
assembly and `$newFolder` to an existing empty private folder. Use `token` or
`market` in both branch positions for the other scenarios. Keep each branch
within the original request limit. For settings, sale boundaries, cancelled
notices or the early royalty window, use `settings.py`, `boundaries.py`,
`notice.py` or `early.py` with the same arguments through `"$capsule"` and
its own unused output path. For synthetic multi-generation history, run
`python -I -B "$dir/lineage.py" "$capsule" "$newFolder/history"` separately.
A nonzero exit stops that review. Keep failed runs and private artifacts local.
Never treat these synthetic receipts, fees or overlays as public execution.

## Transfer authority without leaving old grants

Use the [current call sheet](V12_CALLS.md) and [authority record](GOVERNANCE.md).
At one confirmed block, verify the controller, network, canonical state and
preparation flags. Stop on a reorg or an unresolved transaction. Pause affected
automation, preserve pending work and reconcile receipts before replacing keys.
A pause alone does not clear nominations or grants.

1. Read `Access.governance()`, `pendingGovernance()` and `ProtocolPolicy.salePolicy()`.
   Record the price in wei, accepted recipient, pending recipient and revision.
   Reconstruct grants from constructor inputs and all grant and revocation events.
   Confirm `keepers(who)` and `guardians(who)` for every candidate including the
   outgoing wallet. Check the wallet's own signers, threshold and recovery path.
2. Resolve a pending **mint recipient** before transferring control. For an
   unwanted nomination, current governance calls
   `ProtocolPolicy.proposeMintRecipient(address(0),reviewHash)` with a fresh
   reviewed hash. Confirm zero pending recipient, unchanged accepted recipient
   and price, and the new revision. If acceptance landed first, cancellation
   cannot reverse it. Reconcile intervening sales, propose the intended recipient
   and have that exact wallet call `acceptMintRecipient()`. Recheck SeaDrop payout
   terms and prepare new reviews. A new governor inherits any unresolved nomination.
3. Revoke obsolete grants with `Access.setKeeper(old,false)` and
   `Access.setGuardian(old,false)`. Confirm each receipt and getter. A compromised
   key needs immediate revocation. A routine rotation also needs tested replacement
   coverage and one active worker. Never move a pending intent to a new sender.
4. Current governance calls `Access.proposeGovernance(next)`. Verify the nominee.
   The nominee calls `Access.acceptGovernance()` from the exact wallet. To cancel
   before acceptance, current governance proposes the zero address instead.
   Verify the event, cleared pending address, new authority, all grants and both
   recipient fields again at a fresh confirmed block. After acceptance only the
   new authority can initiate a return. There is no bootstrap rescue after sealing.

### Check the controls that can strand an operation

| Decision | Required evidence and response |
| --- | --- |
| Before sealing | Reconcile every bootstrap row in [V12 calls](V12_CALLS.md). Verify the 16 modules and policy, one ZZZ across entry, exit, buyback and Rewards, both reward assets, artwork root and order, exact NFT-bound SeaDrop helper and LP converter. A successful seal simulation alone does not prove the helper and converter were bound. A missing binding cannot be installed afterward. For an importing successor only, prepare the matching import before sealing. |
| Changing a setting | Check the [configuration boundary](POST_SEAL_POLICY.md#configuration-boundary). Simulate the intended operation **and** the stop or reversal with the actual authority. Changes to sale terms, prices, range, mode, assets, routes or fees require new reads and reviews. Clearing the approved swap list stops swaps. A zero confirmation gap stops ordinary sampled adjustments. Neither grants a bypass. |
| Emergency LP management | Prefer reversible stops and guarded recovery. For [full replacement](#full-emergency-replacement-and-exceptional-markets), mask 14 retains price, financial and venue checks. Record each omitted protection explicitly. Never reduce a mask automatically after a refusal. Recheck both physical positions, reserves and shares before a separate resume decision. |
| Choosing an exit | Parking, full replacement, canonical migration and irreversible holder return have different outcomes. A terminal exit prevents reopening principal and later canonical replacement. No new governor or unpause can reverse it. |

The [isolated permission review](../evidence/popl-continuity-20261218/ROLES.json)
covers 80 ordinary review entries, the separate SeaDrop configuration, two nominee
calls and seven keeper calls. SeaDrop uses its own commitment. The seal row was
read only. Rejections with minimal inputs do not prove successful execution for
each settings combination. Cancelled-import recovery first requires its specific
phase, then checks the target controller's authority.

## Resume an interrupted holder return

Only after a separately authorized [collective exit](HOLDER_COLLECTIVE_EXIT.md),
recover from chain state. Retain the original transaction records. Resolve each
outstanding hash before preparing another batch. Read `exitPhase()`,
`exitMintedCount()`, `remainingBuckets()` and `allocationCursor()` on Migration.

| Phase | Governance action |
| --- | --- |
| Closing | Stay paused. Confirm each `bucketSettlement(bucket)` and both LP legs. Close only outstanding buckets with fresh raw ETH and ZZZ minima and a deadline. Verify the final harvest separately from principal. |
| Allocating | Once every bucket closed, call `allocatePrincipal(32)` or use a smaller positive maximum. Follow the confirmed cursor, including zero-share ordinals, until Ready. |
| Ready | Read `NFT.tokenAtOrdinal(n)` for 1 through the frozen minted count. For each full ID check `Migration.principalOf(id)`, `claimablePrincipal(id)` and `NFT.ownerOf(id)`. Reconcile unpaid raw totals to `remainingETH()` and `remainingZZZ()` and check backing. Distribute positive unpaid rows with `distributePrincipal([id1,id2])`, at most 32 distinct IDs per review. |

A batch may stop for gas without emitting a deferral for every skipped ID.
Check actual paid flags, `PrincipalPaid`, `PrincipalDeferred`, recipient changes,
balances and counters after each receipt. A refused transfer leaves both amounts
backed. Isolate that ID, continue healthy payments and retry against its current
owner when payable. Never redirect a governance payout. The current owner has a
separate fallback for a receiver that cannot accept payment. An already paid
NFT stays paid across transfers. Old rewards and new royalty shares survive.

## Recover missing or inconsistent history

For a contract replacement, [match each frozen attempt](EARNINGS_CHECKPOINTS.md#validate-each-replacement-attempt) before accepting an abort or successor.

Compare the source retirement and successor activation in **one successful
receipt**. Match the exact block number, hash, timestamp, transaction hash,
handoff ID, state root, both controller addresses and each log index. The
successor activates **before** the source retires in that receipt. The history
reader processes the source stream first. If either database disagrees, stop
even when the displayed balances look plausible. A different transaction with
the same root cannot complete the pair.

1. Stop promotion of affected history and suppress unverified earnings. Preserve
   the database, side files, logs, release, checkpoint and original backup.
   Never substitute zero or update a cursor by hand.
2. A changed range-end hash invalidates even an empty log result. Recheck the
   canonical chain and let the writer reconcile within its approved depth.
   A depth refusal or missing predecessor requires independent review. An empty
   block table with an advanced cursor is a database failure.
3. Matching headers cannot prove every event was returned. If live ownership,
   LP totals or royalty accounting differ, verify logs independently. Rescan
   from the approved start into a new database with a verified provider. Use
   a checkpoint only after verifying its complete prefix and release identity.
4. Follow [checkpoint and restore](EARNINGS_CHECKPOINTS.md#v12-checkpoint-and-restore).
   Compare source and restored anchors, owners, per-currency raw amounts,
   lifetime earnings and the full 86,400-second window at one confirmed block.
   Bind the new host paths separately. Keep the prior environment intact until
   independent acceptance. A backup can preserve a missing event, too.

## Verify the assembled release before adoption

Work in a new private directory. Use [one assembly](DEPLOYMENT_PREPARATION.md#fixed-artwork-release-candidate)
for the indexer, API, website and keeper review. Check the exact manifest first.
Use the [compiled interface check](DEPLOYMENT_PREPARATION.md#check-the-compiled-interface)
to compare the operator table with this build. After a reader update, create
and review a new matching checkpoint before changing any service.
The earlier 165-file support set omitted `indexer/monitor.py`. The current
166-file set includes it. A missing import, changed file or unverified runtime
stops review. Never copy a missing component from a different release.

| Check | What to compare | Stop and recover |
| --- | --- | --- |
| Claim all | Sum raw units separately for each NFT, asset address and LP or royalty ledger. Compare the selected owner, router, amount, fee budget, block hash and calldata with the revalidated preview. | A failed mixed simulation pays nothing. Review only the verified smaller batch. A skipped row may be healthy. Recheck it after confirmation and refresh. |
| Small or unpriced amounts | Under $1 is a wallet-wide filter per currency. The separate unpriced switch includes verified raw units without an estimated USD total. Neither option changes entitlement. | Use a fresh view for late receipts, ownership changes or expired previews. Never treat missing amounts as zero or retry an unresolved send. |
| History restore | Verify the backup manifest and receipt. Supply the reviewed external catalogue and exact matching checkpoint. Independently validate the new file locations, configuration hashes and original chain anchors. Compare every owner summary and all earnings pages at the same tip. | Mismatched totals, windows, asset sets or identities block adoption. Keep the original databases and restore to another empty directory. Never change old pins. |
| Keeper | Read the main and residual IDs and verify their Vault ownership. Check the range decision separately from the harvest and compound clocks. | Absent or unverified clocks mean scheduling is unavailable. Recover the exact journal before resuming. Never infer a last run or reset an outbox. |

If an unrelated caller harvests first, read the fee event and the actual
balances of both legs. A second successful call may collect zero. Never book
the first receipts a second time or move the keeper clock by hand. Recheck
individual and collective credits separately from compound, buyback and
carried dust for **each** asset. A mixed claim that reverts pays nothing,
even if its trace shows earlier successful subcalls. Check the original
receipt, refresh ownership and plan only the healthy entries. Retry a failed
currency after its balance and payout checks recover. A sale transfers
remaining rights. The former owner must discard any stale preview.
[Isolated two-position case](../evidence/popl-audit-20261219/HARVEST.json)

The [isolated procedure](CLAIM_PLANNING.md#rehearse-claims-and-recovery-together)
uses a simulated three-year portfolio and a **separate** four-wallet history.
It needs no signer, running service, restart or live configuration. The simulated
duplicate-call check is a lab assertion only. For a real unresolved transaction
verify the existing hash before considering another action.

## Prepare a V12 backend

Use this procedure for the **fixed-artwork backend source**. No live V12 configuration
is approved. The [unsealed observer](#observe-the-unsealed-v12-sale) is a separate
check. The financial API requires authenticated sealed bindings. Never waive that
requirement to preview an unsealed deployment.

1. Work with a fresh private schema 2 read file and a new database directory.
   Obtain the reviewed deployment block number and hash, chain ID, confirmation
   depth, maximum age in seconds, all 26 contract addresses and runtime Keccak
   hashes from an independent deployment inventory. Check the [full role list](FRONTEND_API.md#current-deployment-profile)
   and asset addresses, code, decimals and symbols. Use the exact integer
   [V12 fields](FRONTEND_API.md#fixed-artwork-v12) together. The SeaDrop helper
   still returns version **1**. Mint integration **3** identifies our reader.
2. Authenticate one confirmed canonical hash. Check Policy2, the original chain
   and Vault namespace, V12 handoff schema, the order commitment, actual
   owner and token ID ↔ mint ordinal. Compare artwork, activation weight and
   both physical LPs on a known card. Check a dormant ID, a transferred ID and
   an exited ID where available. Never infer weights from owner or LP size.
   Mint readiness checks the last assignment and coarse stops only. No pending
   draw, website mint or OpenSea eligibility can be inferred.
3. For history, reconcile logs from deployment through the snapshot. Configure
   each predecessor explicitly. Build and independently verify a **new**
   [checkpoint](EARNINGS_CHECKPOINTS.md#v12-checkpoint-and-restore) and matching
   catalogue if used. Compare raw replay, checkpoint, current owner, wallet and
   individual cards for each currency over all time and the full 86,400 seconds.
   Include rewards before transfer, claims, conversion, LP growth and principal
   return. Paid principal and prior claims must never appear as new earnings.
   Missing prices mean USD is unavailable. A failed currency cannot become zero.
4. For unsigned reviews, obtain `projection_sha256` from `Projection.identity`
   of this exact private read file. Independently compare the confirmed API
   configuration digest. This is 64 lowercase hex characters without `0x`,
   SHA-256 of compact key-sorted Python JSON excluding only top-level `rpc_urls`.
   Check the provider separately. Pin this digest in activation, transaction
   and manual policies. Keep token quantities in raw integer units, ETH in wei,
   USD values in USD18, deadlines in Unix seconds and losses in basis points.
   Rebuild the review after any identity or selection change.
5. [ETH or fixed ZZZ](ACTIVATION_PREPARATION.md#v12-entry-review) must match
   the entrant, selected action and exact policy. Approve only the required
   ZZZ amount. Prepare again at confirmed allowance. Review new LP, idle,
   net shares and gas separately. For [claims](FRONTEND_TRANSACTIONS.md) choose
   owned IDs, ledger and currency. Check confirmed amounts and replan remaining
   entries after each batch. Royalties stay in the original currencies.
6. For [manual operations](MANUAL_LP_PREPARATION.md#fixed-artwork-v12), use
   a separate direct governance address review, source capsule and new output
   for every selection. Check both snapshots, authority, original expiration,
   balances, payout cursor and current owners. A draft grants no authority.

**Stop and restart.** Reject a wrong root, profile, grant, selected owner,
asset, block, history gap or stale simulation. Isolate mismatched outputs.
For reorgs reconcile the index to the canonical branch and obtain a fresh
snapshot for all pages. Preserve old databases and pins. Restore only into
a separate directory, recheck all matching sources and configuration digests,
and repeat the raw comparisons before separately approving service adoption.
Never reinterpret an old checkpoint, use latest as a substitute, resend a
pending action or restart a signer to repair an API failure. Existing environments
and the desktop heartbeat stay unchanged. [Evidence and remaining limits](../TODO.md#evidence-by-release).

## Screen a Robinhood wallet provider

**Read-only operator.** Neither a signing key nor a dedicated machine is
needed. A shared archive service can qualify. Choose a provider near
the Ubuntu backend and obtain its exact method quotas, batch limits,
history horizon and regional routing. [Robinhood lists providers](https://docs.robinhood.com/chain/connecting/)
and [QuickNode documents mainnet archive support](https://www.quicknode.com/docs/robinhood).
Neither listing certifies a particular plan. For example, [dRPC's usual
public three-item batch cap](https://drpc.org/docs/howitworks/ratelimiting)
is smaller than the required 16-item capability. Do not probe a service
beyond its published or agreed limits.

**Check capacity offline first.** From the repository root run the
[calculator](../rehearsal/v12-provider/capacity.py) with the pinned
[A2 and A1 workload receipt](../evidence/v12-integrity-20261213/RUNS.json).
Use `--windows` for W2/W1 or `--previous` for K2/K1. Count three opening
reads and three chain checks per wallet above W2/W1. These six methods
fit inside existing POSTs. Include every method in quota estimates.
The first command prints optimistic requirements. The second illustrates
[NodeFlare's keyless daily allowance](https://nodeflare.app/docs/rate-limits)
and should return exit 1 for both workloads.

~~~bash
python3 -I -B rehearsal/v12-provider/capacity.py
python3 -I -B rehearsal/v12-provider/capacity.py --daily-calls 20000
~~~

Supply comparable integers only. Use `--posts-s` for HTTP requests/s,
`--methods-s` for methods/s counting every batch item, `--batch-limit` for
items per request and `--daily-calls` for methods left today. Subtract
initial snapshot age with `--age-ms` and allow for other work with
`--reserve-ms`. Both default to zero. A missing limit stays unknown.
Exit 1 identifies an insufficient input and exit 2 rejects invalid inputs
or changed evidence. Exit 0 means no supplied limit failed this comparison.
No exit code grants provider approval.

Each row sizes one run. Both on the same day need at least 122,301
attempted methods including the recorded interruption. Check rolling
limits, spikes, billing units, startup, retries and all other traffic
separately. `equal_post_budget_us` assumes all requests take equal time and
all eligible pairs overlap perfectly. The [grouped wallet trials](../TODO.md#wallet-qualification)
use smaller HTTP request counts than the [prior regional model](https://github.com/ABEF/AAA/blob/ed636580b72875d9f69d8d3cf1ec5d71b553fc2e/reports/CURRENT_REVIEW.md#v12-regional-archive-checks).
Leave margin below 120 s. Real network and processing times vary by method.

1. Use a fresh isolated Ubuntu process, Python 3.11+ with RIPEMD-160
   and the [current screen manifest](../evidence/v12-integrity-20261213/PROVIDER.json).
   Verify all 20 file hashes, including the three helper artifacts and
   `wallet_http.py`. The earlier [18/19-file profiles](../evidence/v12-rpc-benchmark-20261213/MANIFEST.json)
   retain their own source pins. No fixture, signer, production data or
   wallet details are needed. Choose **one** compatible endpoint. Use new
   output files for every run.

   For a provisioned archive service, put its verified URL in a separate
   process-owned regular file, mode 0600 or 0400. Use one HTTPS URL on
   port 443, at most 4,096 bytes, no symlink, hard link, HTTP userinfo or
   fragment. Keep it outside Git, logs and evidence. Pass only its path.
   Private mode disables environment proxies. It makes no service changes.

   ~~~bash
   umask 077
   set -C
   timeout 135s python3 -I -B rehearsal/v12-provider/screen.py private --endpoint-file /private/robinhood.rpc --wallet --transport > NEW-private.json
   ~~~

   Keep region and contract evidence for the **same endpoint and plan**.
   A provider route or its advertised region cannot certify the location
   of every upstream. Confirm allowed logs, archive depth, compute limits,
   quotas and two simultaneous groups per worker before further testing.
   The 20-file screen tests only a subset. Previous public samples retain
   their [original pins](../evidence/v12-regional-20261213/MANIFEST.json).
   Before adoption, also verify paired numbered headers, multiword LP
   replies and concurrent six-call helper groups on the same approved
   endpoint with the full reader. Never infer those from the screen.

2. Require exit 0, `profile=wallet_transport`, `controls_passed=true`,
   16 successful checks, `persistent_sample_passed=true` and 31 retained
   reuses over 32 POSTs. This intentionally requires the connection to
   remain open after each reply, including the last. A clean final close
   can fail this strict sample. Investigate it separately from wrong data.
   Regional capacity, full wallet and production approval flags stay false.
   Inspect chain 4663, genesis, tip, confirmed anchor, two unknown-hash
   refusals, current and archived 16-address code groups, block heights
   and token decimals, and the historical pool event at block 65,181,311.
   Require all three royalty modes, five summary and six earnings calls,
   unchanged anchor and non-regressing final head. The sampled historical
   state at 135,824,072 and one log cannot establish complete archive coverage.

   For an authorized public comparison only, use `pinax --wallet --transport`
   without a credential file. The older `--wallet` alone selects
   `wallet_ledger` without the reuse check. It also supports `robinhood`.
   The older `--proofs` covers only two helper types and cannot be combined
   with `--wallet` or `--transport`.

   The ceiling is 32 POSTs spaced at least 1.5 s apart, 5 s transport
   attempts without retries, 25 s per stage, 120 s total and 120 s maximum
   anchor age. The 135 s process timeout bounds cleanup. The 12-block
   control depth does not establish production finality.

   **Optional latency comparison only.** For `publicnode`, `nodeflare`,
   `drpc`, `swiftnodes`, `blockmachine`, `blockreq` or `tatum` the
   screen allows only eight chain ID and header requests. Omit both flags.
   The separate single-connection sample accepts only `pinax`,
   `publicnode` or `nodeflare`. It stops on connection loss. Run only a
   permitted comparison and keep its receipt separate.

   ~~~bash
   umask 077
   set -C
   timeout 135s python3 -I -B rehearsal/v12-provider/screen.py publicnode > NEW-headers.json
   timeout 135s python3 -I -B rehearsal/v12-provider/connection_sample.py publicnode > NEW-session.json
   ~~~

   For a separate, permitted NodeFlare check, replace the header
   sample with the following command. It adds no requests to the eight
   POST ceiling. It uses 12 methods, including a historical three-call
   group in place of a header read. It sends no logs or wallet workload.

   ~~~bash
   timeout 135s python3 -I -B rehearsal/v12-provider/connection_sample.py nodeflare --route > NEW-route.json
   ~~~

   Require `sample_passed=true` and inspect `historical_route` and each
   post. Unknown, cache, fallback or mixed [regional labels](https://nodeflare.app/terms)
   cannot establish a single regional route. This sample uses a reread
   of the tip. It never grants confirmed-wallet, capacity or archive approval.
3. On timeout, missing output, HTTP refusal, unsupported group, wrong
   response or stale block, stop and retain the evidence. Resolve access,
   provider capability or clock drift before a new run with a fresh file.
   Do not rotate around a quota, retry at latest or treat a failed read as zero.
   Stop only the temporary process. No service restart or rollback is needed.
4. Compare the [current workload](../TODO.md#wallet-qualification)
   with the offline results. Budget at least 264 methods/s and 43 POSTs/s for
   one maximum wallet, or 756 methods/s and 119 POSTs/s for four distinct
   250-NFT wallets, rounded up from a zero-age start. Allow for bursts,
   billing, batch limits, logs, 24M per helper, royalty initcode up to
   4,088 bytes and 6,368-byte results. Subtract initial confirmed age and
   processing from 120 s. Check each request deadline too. The 16 checks
   above cover only summary, earnings and royalty programs. The fourth
   binding program needs its own real contract comparison. Stop if the
   plan cannot fit the workload. Never send full wallet traffic to a
   public endpoint.
5. On a separately authorized matching V12 deployment, follow steps 3–5
   of the [Ubuntu procedure](#qualify-v12-wallet-reads-on-ubuntu) with
   the real reader and fresh pins. Require the exact 86,400-second history,
   both LP legs, claims, royalty amounts and all eight cards. Include a
   moving head, stale and orphaned anchors, real consumer and four distinct
   owner journeys. Test a shared IP separately. Respect 429 and backoff.
   If a snapshot expires, discard the whole incomplete view and begin again
   with a new confirmed anchor. Never extend the deadline or mix balances.

   For the fourth program, use the reviewed sealed inventory. At one
   confirmed canonical hash check all 26 runtime pins, identity and seal.
   Compare all 105 binding words for the 23 targets to direct getters in
   [plan order](../frontend_api/binding_batch.py). Require unchanged
   answers under the constructor caller and success at 50,000 gas per
   getter. Expect 3,364 input bytes and 3,488 result bytes. Reject any
   discrepancy in chain, argument hash, length, order or decoded links.
   A missing graph or unsupported historical call leaves this gate open.

## Qualify V12 wallet reads on Ubuntu

**Read-only operator.** Use an isolated Ubuntu host or temporary unit with
a private loopback network. No signer, RPC credentials or existing database
are needed for the synthetic check. See the [package and measurements](../evidence/v12-integrity-20261213/INDEX.json)
and [transport rules](FRONTEND_API.md#grouped-v12-wallet-reads).

**Before enabling connection reuse**, qualify direct TLS access. Use
a reviewed HTTPS URL, a trusted issuer and a matching certificate name.
A proxy-only route, URL user information, redirects, compressed responses,
chunk extensions or trailers are incompatible. Keep private paths and
query parameters out of logs. Check HTTP/1.1 persistence, quota and burst
billing. One URL allows two simultaneous upstream groups per active
worker. Multiple URLs keep serial failover. No socket spans API requests.

For an isolated comparison of four independent 16-row groups, run
`python -I -B rehearsal/v12-backend/verify_transport.py`. This starts
only a loopback listener. At both 34 and 109 ms per POST expect the same
64 exact words and eight POSTs, with eight serial connections in the
control and two concurrent connections in the new mode. Timings depend on
the host. This procedure does not qualify TLS or the complete wallet.

**Before enabling the new binding reader**, check the pinned program
in a clean checkout with reviewed Windows solc 0.8.26 and Anvil binaries.
Use only a disposable local process for the synthetic getter comparison.

~~~powershell
python -B scripts/build-wallet-summary-batch.py --binding --solc C:\review\solc.exe --check frontend_api/read_batch/WalletBindingBatch.json
python -I -B rehearsal/v12-backend/verify_binding_helper.py --anvil C:\review\anvil.exe
~~~

Require an exact artifact match, 105 direct matches, refusal of the
altered plan, wrong chain, changed arguments and all five final-getter
faults. Confirm the child stopped. This checks encoding and failure
handling. Keep the provider comparison above as a separate gate.
Never deploy a read helper or submit its creation code as a transaction.

**Royalty prerequisite.** Reuse matching prior evidence for unchanged
inputs. If a fresh royalty check is needed, use these isolated commands.

~~~powershell
python -B scripts/build-wallet-summary-batch.py --royalty --solc C:\review\solc.exe --check frontend_api/read_batch/WalletRoyaltyBatch.json
python -B rehearsal/v12-backend/verify_royalty_helper.py --solc C:\review\solc.exe --anvil C:\review\anvil.exe
python -B rehearsal/v12-backend/verify_royalty_opening.py --anvil C:\review\anvil.exe
~~~

Require an exact artifact match, 455 direct getter comparisons, all
fault refusals and a stopped child. The randomized local chain ID changes
the result hashes. Compare the program hashes and assertions. Never send
the constructor as a transaction. The second local check uses the V12
compiler output, synthetic storage and a verified simulated clock. Require
63 more matching words. For the lagging currency expect recorded/effective
counts of 1/1 one second before opening, 1/4 at the cutoff and 1/4 after
a fifth activation. Never use these overrides against a live provider.

1. From the reviewed repository revision, run
   `python3 -B rehearsal/v12-backend/pack.py /private/NEW-v12-rehearsal`.
   Use an absent directory. Verify every runtime and fixture SHA-256 against
   the reviewed manifest and verify the actual archive and loader before
   transfer. Stop on any difference. Keep the fixture tree out of the API.
2. On the isolated host run `single` and `distinct` separately with a new
   `poplv12-` unit name plus ten random lowercase hex digits. Use the exact
   transient runner properties in the evidence index. Pass the reviewed
   `bootstrap.py` text to `/usr/bin/python3 -I -B -u -c` followed by the
   archive SHA-256, mode and unit name. Supply only `reader.zip` on stdin.
   Never attach a site, a real provider or a deployment to this lab. The
   harness uses checked-hash Python bytecode built from the fresh private
   reader tree. The API and all its children share 512 MiB within the
   isolated 1 GiB fixture unit. Swap is disabled.
   For an authorized rehearsal, the exact invocation from a private
   Ubuntu working directory containing the reviewed archive, loader and
   evidence index is shown below. Check `INDEX.json` against the trusted
   repository revision first. Set `mode` to `distinct` for the separate
   four-owner case.

   ~~~bash
   set -euo pipefail
   mode=single
   unit=poplv12-$(python3 -I -c 'import secrets; print(secrets.token_hex(5))')
   pin=$(python3 -I -c 'import json; print(json.load(open("INDEX.json"))["release"]["final_archive"])')
   loader=$(python3 -I -c 'import json; print(json.load(open("INDEX.json"))["sha256"]["rehearsal/v12-backend/bootstrap.py"])')
   printf '%s  %s\n' "$pin" reader.zip "$loader" bootstrap.py | sha256sum --check -
   settings=$(python3 -I -c 'import json; print(*json.load(open("INDEX.json"))["restrictions"]["unit_properties"],sep="\n")')
   mapfile -t props <<< "$settings"
   printf '%s\n' "$unit"
   /usr/bin/systemd-run --service-type=exec --quiet --wait --collect --pipe \
     --unit="$unit" "${props[@]/#/--property=}" /usr/bin/python3 -I -B -u -c \
     "$(cat bootstrap.py)" "$pin" "$mode" "$unit" < reader.zip
   ~~~

3. Require a new catalogue, a new prefix checkpoint and a fresh suffix.
   Verify the 1,000-NFT owner and four distinct 250-NFT owners separately.
   Each wallet needs the protocol reply, complete summary, 17 earnings
   pages covering 66 currencies, eight NFT and eight earnings reads, then
   602 plain-getter comparisons at the original hash. Require all 35 HTTP
   successes per wallet, exact amounts and ordering, 86,400 seconds of raw
   history, final canonical depth and age under 120 seconds. Check actual
   batch use, empty memory event counters, all four supervisors returned,
   no surviving API process, successful unit exit and removal.
   For this exact fixture each wallet must show 34 inventory calls,
   25 raw cohort calls, eight effective cohort calls and 35 binding
   calls. Require 694 single chain POSTs per wallet plus grouped checks,
   35 fresh opening and 35 closing header pairs. Use the existing seven
   flags below. Each full account group sends six helpers, at most three
   NFTs each. Two groups can overlap after both chain checks pass. Check
   both LP legs, tree totals and claims even when the UI shows one total.
   In `single` inject 5 ms on all 5,076 POSTs, with 31,660 methods.
   In `distinct` inject 2 ms normally, 12 ms on every 64th attempt and
   drop one initial one-row chain preflight. Require exactly 14,257
   attempted POSTs, 90,640 accepted methods and one additional interrupted
   chain check. Compare [receipts](../evidence/v12-integrity-20261213/RUNS.json).
   Verify each data POST follows a matching chain check on the same
   socket in this lab. A shared client key requires separate admission review.
4. For a separately approved provider trial use the real read configuration,
   **never the lab archive**. Set integer `wallet_read_batch`, `wallet_summary_batch`,
   `wallet_rpc_batch`, `wallet_proof_batch`, `wallet_royalty_batch`,
   `wallet_binding_batch` and `wallet_transport_batch` to `1`
   before building a new reviewed catalogue and checkpoint2. Start a fresh
   read-only listener with `--reuse-checkpoint-admission`. Verify batch
   IDs, provider size and rate limits, full raw amounts, historical logs,
   reorg handling, elapsed time, memory and ingress separately. Keep the
   original 1,024 calls, 2,048 POSTs, 25/30-second worker limits and 120-second
   snapshot limit. Test active, dormant, transferred and exited NFTs.
5. On rejection or expiry discard the incomplete view and reconcile from a
   fresh confirmed anchor. Preserve the refusal and the original evidence.
   Stop only the named test unit. To roll back, use the previously reviewed
   reader with its own matching configuration, catalogue and checkpoint.
   Never edit an old pin or restart the keeper to resolve a read error.

**Reconcile the read before resuming.**

- Set `max_block_age_seconds` to 120 or less for the transport profile.
  Include initial age, request cleanup and log flush time. A slow sink
  can exhaust the deadline. Compare the actual HTTP responses with 35
  readable worker outcomes per wallet. Check for merged, missing or
  duplicate lines and quarantine events. A worker log alone cannot prove
  the client received a fresh result.
- If an ID, cursor or snapshot is rejected, check the exact decimal input,
  fixed hash and page boundaries in the [API guide](FRONTEND_API.md).
  On a reorg or lost confirmation, discard **all** pages for that view.
- For a royalty mismatch, read `mintEnd()`, `royaltiesOpenAt()` and
  `royaltiesOpen()` at the same block as both native `claimable` getters.
  LP fees remain independent before opening. Never substitute zero for
  missing amounts. Check currency enrollment and weight separately.
  If ownership, an activation or a share increase disagrees, compare the
  original mint order and [receipt sequence](EARNINGS_CHECKPOINTS.md#v12-checkpoint-and-restore).
- During exit, compare each represented bucket with its actual state.
  Closing may mix exited and open positions. By allocation, every funded
  position must show exited. Preserve the NFT's royalty rights. Never
  replay a transaction to correct a read discrepancy.

**Interruption or refusal.** On a lost connection, the bounded retry
starts with chain checks on the replacement socket, including after a
clean HTTP close. If the provider closes every preflight, reject the
route. Never replay a view by hand against a different
head. A certificate failure, HTTP 429 or invalid framing stops the request.
Check endpoint health, TLS, supported response framing and quotas. Wait
for capacity before starting a fresh view. Never raise deadlines or
rotate around a refusal. Both threads share the original work budget.

**Switching modes.** All seven flags are integers 0 or 1. Connection
reuse defaults off and requires the other six. First omit
`wallet_transport_batch` to return to serial binding reads. Also omit
`wallet_binding_batch` to return to royalty groups. Then omit
`wallet_royalty_batch` for grouped deployment proofs. Omit
`wallet_proof_batch` too for the original RPC groups. The transport, binding
and royalty options require original V12 mint3 and
private reviewed checkpoint admission. A missing currency result, wrong
chain, conflicting reply or expired anchor stops the view. Never fill
in a zero or retry it against latest. Inspect the provider and all fixed
pins, then use a new confirmed view. Change modes only with a fresh
matching catalogue, configuration digest, checkpoint and separately
approved reader restart. Retain the old complete set for rollback.
No keeper restart, holder payment or signing change is required.

## Choose the V12 operation

Use the [V12 call sheet](V12_CALLS.md) for all 40 callable contracts. Find the
target, signature, ordered types, caller and implementing source. A selector
alone cannot identify a target. Use [the review procedure](#prepare-and-check-an-offline-reviewhash)
for an unsigned record and [the pre-sale checks](#check-v12-contract-links)
to compare deployed relationships after separate deployment approval.

| Purpose | Caller and operation | Key checks before proceeding |
| --- | --- | --- |
| Stop new residual positions | Bootstrap before seal or current governance after seal, `PortfolioPolicy.setMode(pool,false,reviewed)` | A mode change leaves any open residual in custody. To redeploy into the existing main, separately review `Migration.consolidateResidual`. |
| Harvest | Anyone may call `Vault.collectFees(bucketId,deadline)` when operational | Use the logical bucket and Unix deadline. Check both physical positions and actual receipts. Only authenticated success updates the automation clock. |
| Confirm or reset a signal | Authorized keeper, `RebalanceConfirmation.observe` or `resetObservation` | Recheck the same bucket, geometry, prices and side. Resetting evidence cannot rebalance. |
| Apply a range or replace LP | Authorized keeper, `Strategy.applyKeeperRange` or `Vault.rebalance` | Re-read the approved policy and range, timing gates, both position IDs and execution limits. A market trade changes spot, not existing boundary ticks. |
| Reinvest or burn | Authorized keeper, `Compounder.compound` or `Buyback.execute` | Check due time, priority, actual reserves and swap limits. Only fixed ZZZ is burned. |
| Convert funded LP earnings | Authorized keeper, `Rewards.convertBatch` | Select valid NFT IDs and the reviewed LP route. Royalty currencies stay as received. |
| Allocate and distribute principal | Governance after irreversible collective exit | Use [per-ordinal checks](HOLDER_COLLECTIVE_EXIT.md#verify-the-unsigned-preview). Preserve current-owner payouts and separate claims. |

Harvesting is public. All seven K entries require a current keeper
grant. Revoke a compromised key through governance, reconcile outstanding
transactions before any restart and never transfer a journal to a replacement
key. The extra in-range compounding wait remains a software policy. No ordinary
keeper action may invoke a governance emergency bypass.

### Match guarded V12 consumers

**Who and when.** The operator or an independent reviewer can check offline
before considering the guarded LP fix. Use [the guarded planner](DEPLOYMENT_PREPARATION.md#prepare-the-guarded-v12-candidate)
to create a fresh capsule. Keep the existing contracts, journals and services
unchanged. This check needs no wallet, network connection or gas.

| Private input | What to provide |
| --- | --- |
| `--source-capsule` | Fresh guarded directory, including `guarded-v12` and 101 sources. |
| `--bindings` | [Schema 3](#check-v12-contract-links) JSON. Set `policy_plan.build` to `guarded-fixed-artwork-20261214` explicitly. For schema 4 set the same value inside `bindings_plan.policy_plan`. Verify the guarded build supplied by the template. |
| `--manifest` | Fresh source-bound SeaDrop manifest for this capsule, NFT and sale. Use the reviewed Merkle stages and amounts in wei. Do not copy previous hashes. |
| `--backend` | Original-chain V12 projection draft, accounting 7, mint 3, royalty reporting schema 5, all 26 contract pins, ETH and fixed ZZZ descriptors. Omit history, predecessor, earnings and runtime catalogue attachments for this check only. |
| `--keeper` | [Unsigned V12 draft](#run-the-unsigned-v12-keeper). Use the enrolled sender, 22 required roles, idle budget and explicit integer confirmation depth. Never supply a key or signer configuration. |

For each JSON input supply its path followed by its independently reviewed
SHA-256 of the entire file, 64 lowercase hex characters without `0x`. This is
different from each contract's runtime Keccak hash. Use private files and keep
their contents out of logs. Each consumer's confirmation count must meet the
reviewed minimum. Reject a deployment block after the review block or a
different hash at the same height. Verify earlier anchors separately.

~~~sh
python3 -I -B scripts/check-guarded-v12-consumers.py --source-capsule "$capsule" \
  --bindings "$graph" "$graph_sha" --manifest "$manifest" "$manifest_sha" \
  --backend "$api" "$api_sha" --keeper "$keeper" "$keeper_sha"
~~~

Verify 39 projected contracts, 1,166 immutable substitutions, both royalty
code carriers, the external pins, the reviewed service identities and keeper
digest. On any difference stop and reconcile against independent build and
constructor evidence. Never take new trusted hashes from an unexpected RPC
reply. A valid JSON result checks offline consistency only. Authority history,
deployed identities, operating policy, provider capacity and the complete
source-bound history checkpoint remain separate. Use the [pre-seal checks](#verify-v12-pre-seal-permissions)
before any release decision. A new capsule never authorizes switching an
existing writer or changing an old journal.

### Check V12 contract links

Before TEAM, first complete [the schema 2 checks](#extend-the-sale-check-to-policy2-and-lp-bindings).
For the separate schema 3 pass use the *identical* schema 2 input as `policy_plan`.
Copy the actual `guardian` address, 26 additional contract address and
`runtime_keccak256` pairs, and the reviewed sequencer address and runtime from
independently verified deployment records. Only an intentionally absent
sequencer uses a zero address with JSON null runtime. Keep the keeper separate
from bootstrap, guardian and governance. Use a new output file for every run.

~~~sh
python scripts/observe-fixed-artwork-mint.py --template --bindings-only --output /review/NEW-bindings-template.json
python scripts/observe-fixed-artwork-mint.py --bindings-only --input /review/reviewed-bindings.json --manifest /review/mint-manifest.json --source-capsule /review/NEW-PoPL --rpc-env POPL_READ_RPC --output /review/NEW-bindings.json
~~~

Use the second command only against a separately authorized deployment. Require
the same anchor and `manifest_review_hash`, and match `policy_plan_sha256` to
the schema 2 `plan_sha256`. Require `binding_graph_matched:true`. Schema 3
deliberately leaves `prelaunch_snapshot_matched:false`. It checks dependencies,
payloads, grants and links separately from sale state. If either pass fails,
stop and review the mismatch. On drift repeat both with a new common anchor.
A match cannot authorize sealing. Complete the [history review](#verify-v12-pre-seal-permissions).

### Verify V12 pre-seal permissions

Use this **unsigned** procedure for the original unsealed V12 collection.
Anyone with approved read access can run it. No operator key, gas or service
restart is needed. For the [fee correction](ECONOMICS.md#fees-during-an-lp-increase)
use the [guarded build and matching inputs](#match-guarded-v12-consumers).
Require `guarded_runtime_projection_verified=true` on successful guarded schema
3 and 4 readbacks. Schema 1 and 2 cannot establish that match. Keep deployment
and sealing blocked pending independent acceptance.

**Use fresh sale files.** Recreate the offline manifest from the reviewed
source set and compare its root, stage terms and new review hash independently.
Keep the previous manifest and receipts. The collection cannot accept its
own safe mint or a platform ETH payment. Exclude its address from TEAM,
ALLOWLIST and PUBLIC recipients and from any positive-rate fee recipient.
Check every other contract recipient separately.

At the last local `MintConfigurationReviewed` event, verify the helper's
configuration hash against the approved settings **at the revision in that
event**. For example, if governance configures at revision 1 then performs
six upstream updates, the event commits revision 1 and the live helper
reports revision 7. Check both. Keep all intermediate events, including
superseded public drops and the full encoded allowlist and drop URIs.
A bad length, offset or nonzero padding blocks verification. This checks
encoding only. Verify content and availability separately. On any mismatch
stop, fetch the original receipts and logs from a second reviewed provider,
and rebuild the witness in a new directory. Never substitute a final getter
for missing history. This read-only check requires no restart.

1. Prepare the [schema 3 input](#check-v12-contract-links) and reviewed
   manifest. Use actual independently verified runtime pins, including the
   25 direct creations, 12 child contracts and two royalty code parts.
   Require both pauses, no minted NFTs, a configured final sale end, no
   reserved buckets or residual and a confirmed anchor before TEAM.
   This procedure does not cover an existing reservation, a successor
   collection or an earlier mint profile. Never erase state to make it fit.
2. Generate fresh templates offline. The filter command takes the **input**
   for schema 3. A receipt, output report or success flag cannot replace it.

~~~sh
python scripts/observe-fixed-artwork-mint.py --template --preseal --output /review/NEW-preseal-template.json
python scripts/observe-fixed-artwork-mint.py --history-filters --input /review/reviewed-bindings.json --manifest /review/mint-manifest.json --source-capsule /review/NEW-PoPL --output /review/NEW-filters.json
~~~

3. Use a separate reviewed archive and the deployment receipts. Start at
   the successful direct Access creation block. For each filter add inclusive
   `fromBlock` and `toBlock` in RPC hex, in consecutive pages of at most
   2,000 blocks through the exact anchor. Inspect **every** matching event,
   including grants later revoked, proposals cancelled and settings restored.
   Compare each change with its approved purpose and signer. Never copy a
   suspect observer's answer into the witness to force agreement.

| Schema 4 input | Obtain and check |
| --- | --- |
| `bindings_plan` | Exact schema 3 input with its nested schema 2 plan. Match the filter file's anchor and input digest. |
| `authority_history.events` | All Access events. Start with both constructor grants. Verify bootstrap, governance, guardian and keeper against the actual deployment and review all transfers of control. |
| `module_history.events` | Merge both module filters. They select ABI event topics at the remaining 38 addresses and SeaDrop events indexed by this NFT. Personal `ApprovalForAll` and unsolicited `RoyaltiesReceived` are outside the protocol permission scan. |
| `module_history.initial_mint_recipient` | Original Policy2 constructor recipient from verified creation arguments, even if replaced. |
| `buyback.initial_maximum_usd_18` | Original Buyback constructor ceiling. Use a decimal string, e.g. `"50000000000000000000"` for $50. |
| `buyback.maximum_usd_18`, `buyback.operating_usd_18` | Reviewed current maximum and operating limit in the same units. Zero operating size stops buybacks. The maximum must be positive. |

For each list use ascending numeric block, transaction and log order.
Each row has exactly `address`, `blockNumber`, `blockHash`, `transactionHash`,
`transactionIndex`, `logIndex`, `topics` and `data` as RPC values. Use 0x-prefixed
hex quantities and 32-byte hashes/topics. Optional `removed` must be false.
Reject gaps, duplicate indices and unknown changes. Each list must contain
1–256 events. Each log can have up to 8,192 data bytes. A receipt can contain
up to 1,024 logs. The plan stays within 512 KiB. Keep private records off Git.

4. Only after separately authorized construction, use the independent
   witness and reviewed read-only RPC. Keep the actual endpoint private.

~~~sh
python scripts/observe-fixed-artwork-mint.py --preseal --input /review/reviewed-preseal.json --manifest /review/mint-manifest.json --source-capsule /review/NEW-PoPL --rpc-env POPL_READ_RPC --output /review/NEW-preseal.json
~~~

5. Require all four passes to finish before TEAM at one confirmed anchor.
   Each retains 60 seconds, 256 calls and 512 HTTP attempts. Check 39
   instances, 16 modules, 45 runtimes (46 with sequencer), both state matches,
   both history digests, counts and all four history matches. Verify the
   Policy2 revision chain, sole final keeper and guardian, no pending
   governance, fixed ZZZ, fee recipient and payers. Confirm 600 seconds
   with a 300-second maximum gap, independent corroboration on and
   adaptive keeper range selection off. Reconcile all other events manually
   against the approved configuration, including routes, pool and price inputs.

**Stop on any refusal, drift or unreviewed change.** Keep both pauses.
Check the independently retained chain records, provider limits and original
inputs. Rebuild the entire review at one fresh anchor after remediation.
Never shorten history, split a pass into independent approvals, substitute
latest or fall back to schema 3 for missing proof. A successful result still
leaves full inventory, external control, market, OpenSea, production, signing
and sealing flags false. Review wallet signers, proxy powers and dependency
changes separately. Repeat after any intervening action before a seal decision.

### Handle a rejected LP increase

If principal spent differs from the gross ETH or ZZZ owed, the
[separate guarded candidate](ECONOMICS.md#fees-during-an-lp-increase)
reverts the increase. An `InvalidState` error alone does not identify the cause.
Verify the receipt, both position balances, shares, allowances, fee and idle
books at a confirmed block. A reverted transaction can consume gas. An earlier
approval can still exist. Do not retry automatically, sweep idle, weaken
floors or credit the current owner from a guessed amount. Stop contributions
and affected maintenance if the mismatch repeats. Preserve evidence and
review the token, approval path, pool and settlement dependencies. Resume
only after a clean independent simulation and fresh review. For a historical
successful mismatch, reconcile the original weights and receipts before any
separately reviewed remedy. Ordinary harvesting cannot undo misclassification.

### Qualify guarded V12 LP increases

Use read-only calls before approving activation, growth, ordinary compounding
or consolidation into the existing main. These checks cover the
[separate candidate](ECONOMICS.md#fees-during-an-lp-increase).
The [first comparison](ROBINHOOD_GAS.md#guarded-v12-increases) uses historical
state. The [full graph](ROBINHOOD_GAS.md#populated-guarded-v12-graph) uses a
fresh synthetic population. Neither authorizes a transaction.

1. Pin chain ID 4663 and one canonical block hash. Match each address **and**
   runtime against the [reviewed set](../evidence/v12-guard-dependencies-20261213/PINAX.json).
   Check PositionManager's `poolManager()` and `permit2()`, StateView's
   `poolManager()`, core `owner()` and `protocolFeeController()`, and ZZZ
   `decimals()` and `totalSupply()`. Reconcile supply changes against burns.
   Investigate any authority, code or proxy change. Empty standard slots alone
   cannot establish immutability. Recheck the pool key, zero hook, fees, live
   liquidity, reference prices and independently reviewed executor and manager pins.
2. Read `Vault.group(bucketId)` and `Manager.secondaryId(mainId)`. For every
   nonzero LP ID check `PositionManager.ownerOf(id)` equals Vault,
   `subscriber(id)` equals the zero address and the actual pool, approvals,
   ticks and liquidity match the records. These are LP position IDs, separate
   from the holder's PoPL token ID. Check both legs before a close and the
   surviving positions afterwards.
3. Simulate the precise call from the authorized account, including any wallet
   wrapper. Check both gross token debts against the executor's actual spend in
   raw units. Reconcile both collections, liabilities, buyback, dust, compound
   and idle balances. The balancing swap itself can earn new fees on the main.
   A compound takes the earlier reserve. Later compound credits stay for a
   future cycle. Consolidation leaves compound funds in the fee ledger.
   Check `ZZZ.allowance(executor, Permit2)` and the **amount** from
   `Permit2.allowance(executor, ZZZ, PositionManager)` are zero afterwards.
   Permit2 expiry may equal the block timestamp. Verify holder approval separately.
4. Require the exact padded estimate to fit 32M for entry (+20%) or 24M for
   maintenance (+25%), plus the independent fee and funding checks. Recheck the
   anchor before relying on the result. If the market, caller, fee policy or
   custody changed, capture fresh inputs and repeat the review. Stop on any
   discrepancy and follow [rejected increase recovery](#handle-a-rejected-lp-increase).
   No keeper restart or policy change is required for this offline check.

#### Verify aged books after a currency fault

At the same confirmed block check both physical positions by ID and range.
Reconcile ETH and ZZZ separately. Include principal, idle, each fee reserve,
compound, buyback, remainder and prior payouts. For a transfer, read the
current owner again before planning the claim. Check a failed mixed claim
left every book unchanged before preparing a healthy subset.

When a royalty token becomes readable, reconcile earlier receipts against the
previous cohort before enrolling deferred NFTs. Compare new receipts with
the expanded cohort. In the [730-day fixture](../evidence/v12-aging-20261214/INDEX.json),
NFT 1,000 received zero earlier units and two later units in that currency.
Those counts depend on the fixture. Stop on any missing backing, duplicate
payout or unexpected eligibility. Preserve the affected block and checkpoint.
Never split funds manually or grant historical units to a late activation.

#### Reconcile a second outage or LP change during recovery

1. At one confirmed block, record each currency address, raw balance,
   `accounted(asset)`, `liabilities(asset)`, `eligibleCount(asset)`,
   `eligibleWeight(asset)` and `allocationCursor(asset)`. Record the last
   trusted checkpoint and any deferred membership separately per currency.
   Treat unreadable values as unknown. Do not retry a successful activation.
2. Recover each currency independently. Anyone can call `sync(asset)` on
   RoyaltyRewards with zero value after the balance read works. Recheck the
   receipt, the previous cohort's credit and the next eligible cohort.
   In the [two-fault rehearsal](../evidence/v12-cohorts-20261214/INDEX.json),
   the second recovery was five days after the first. NFT 1,000 earned
   neither currency's prior receipts, even after it added more ZZZ.
3. At each change of LP ID, capture both old legs, the replacement IDs and
   the actual collected balances. Reconcile ETH and ZZZ in raw units. For
   each NFT compare `Rewards.claimableComponents(id,asset)` with individual
   and collective credits less payouts. Rarity only affects royalties.
   Track fee remainder, compound and buyback separately. A balanced total
   alone can hide a one-unit credit to the wrong NFT or wrong component.
4. After a transfer, confirm current ownership again. On a reverted mixed
   claim, verify the LP and royalty debits both rolled back before reviewing
   a healthy subset. A lost response requires receipt recovery first.
   Stop the affected operation on any mismatch and keep the original evidence.

**Keep LP conversion and marketplace royalties separate.** In V12, read
`NFT.royaltyRewards()` and `NFT.royaltyInfo(id, salePrice)` at the same
confirmed block. The receivers must match the admitted contract. For a sale
of 10,000 raw units the requested amount is 500 in that currency. Verify the
actual recipient and payment separately. The mint proceeds wallet is a different
setting. A personal wallet bypasses the royalty ledger. Forwarding ETH later
cannot reproduce who qualified for the original payment.

- For admitted currencies, confirm the opening time and each currency's
  enrollment separately. A restored balance first settles unseen receipts
  for the prior eligible group. Check enrollment before counting new revenue.
  Never allocate an outage as a new discretionary receipt. In the
  [180-day rehearsal](../evidence/v12-rights-20261216/OUTAGES.json), a
  second read failure after enrollment preserved the new NFT's rights.
- Holders can use `ClaimRouter.claimBatch` with 1–32 entries. Each specifies
  the NFT ID, asset address and royalty flag. ETH uses the zero address.
  Use true for original-currency royalties and false for funded LP rewards.
  Simulate under the 12M limit with 20% padding. Keep failed currencies
  separate and reselect from confirmed balances after each successful batch.
  The V12 page offers single claims and a [bounded batch preview](CLAIM_PLANNING.md#review-a-v12-wallet).
  If an admitted token freezes or restricts transfers, keep its balance
  backed in the original currency. A readable balance alone cannot prove
  transferability. Check the receipt before retrying, verify the current
  owner and simulate again after recovery. Never pay the former owner,
  allocate the receipt again or move it through an operator wallet.
- Convert only the LP ledger's ZZZ under the reviewed route and output floor.
  If a quote fails, leave ZZZ backed. Refresh the quote and check both
  individual and collective credits after any success. Recheck ownership
  before payout. The [32-NFT rehearsal](../evidence/v12-rights-20261216/SETTLEMENT.json)
  used a controlled price change and does not qualify a live venue.

#### Check the populated graph and respond to refusals

The [39-instance rehearsal](ROBINHOOD_GAS.md#populated-guarded-v12-graph)
checked 124 bindings against an initialized synthetic setup. Its 13 lifecycle
differences include the prior operating seal bit, sale, population and second
position. Never substitute that checklist for [pre-seal verification](#verify-v12-pre-seal-permissions).
Check both guarded runtime pins and every immutable binding against your own
admitted release. A matching address, ABI or total weight is insufficient.

| Observation | Operator response |
| --- | --- |
| Entry review expired or beyond its time horizon | Read the latest confirmed block timestamp in seconds. Rebuild the entire review within 600 seconds of that clock, allowing time for inclusion. Refresh the owner, policy fingerprint, amounts, quote, allowance and liquidity floor. Check for any pending transaction before another review. |
| Rebalance still in cooldown | Read `Vault.group(bucketId).lastRebalance` and the current pool's `minRebalanceInterval` in seconds. The first LP open starts this clock. A planned market step was 44 seconds early. Wait for on-chain eligibility and recheck all conditions. Never change the interval to replay the fixture. |
| Late `Slippage()` or mismatched principal | Stop and reconcile both assets, caller allowance, shares and LP IDs against confirmed pre-state. A reverted increase leaves protocol state unchanged. A separate earlier approval can remain, and a mined failure can spend gas. Never lower the minimum to force a retry. |
| `RoyaltyAssetDeferred(id,asset)` during activation | Verify active membership and the confirmed LP first. Do not activate twice. After the admitted currency reads correctly, anyone can simulate `RoyaltyRewards.sync(asset)` with its exact address. Use `syncAll()` only if all reads and the full estimate pass. After an authorized sync check the opening allocation, eligibility and claimable units. Never reassign the earlier cohort's rights. |
| Consolidation refused | Check governance, pause, secondary ID, existing ticks, current custody hash and approved checks. Rebuild the request and its review after drift. A successful guarded consolidation leaves the protocol paused. Follow [same-main consolidation](#same-main-residual-consolidation) before resuming. |

For lab recovery require the original final height, account digest, reloaded
state root and timestamp. Discard a partial capture from consideration even if
its account counts look close. Keep failed attempts private and never import a
synthetic snapshot into a live node, indexer or keeper.

### Review the V12 checks before choosing a market

Use the [branch index](../evidence/v12-lifecycle-20261213/INDEX.json)
to identify the inputs behind each result. The guarded executor and its
parent manager form a **separate review candidate**. Stop on any mismatch
in source, constructor input, immutable value or dependency. Nothing in
these checks enables a writer or requires a service restart.

| Decision | Check and action |
| --- | --- |
| Who controls this installation? | Compare the [build](DEPLOYMENT_PREPARATION.md#review-the-guarded-v12-build-offline), creation sender, Access constructor governance argument, bootstrap reads and complete role history independently. Changing governance alone produced identical runtime hashes at all 39 addresses. Verify revoked addresses lose power. Keep the signer separate from governance. |
| Can this sale open? | Check the [1,000 assignments](ARTWORK_PUBLICATION.md#verify-the-v12-assignment-and-content), final immutable CID, every served file and the actual [three checkout stages](OPENSEA_MINT.md#rehearse-guarded-v12-sale-accounting). Use the actual fee recipient and price. Local payment arithmetic cannot establish publication rights or platform support. |
| Can the pool change? | Read the four historical bucket slots, current pool, active aliases, both position IDs, deposit flags and custody at one confirmed anchor. The [full-slot example](../evidence/v12-lifecycle-20261213/MARKETS.json) reused the existing bucket for a same-pair move. Reject a fifth reservation, a second contribution pool or a move to a new token. Verify new routes, independent prices, live depth and actual Entry before opening deposits. |
| Can the keeper adjust? | Check both sides of the 85% threshold against the independent reference, even while the main earns fees. Reset observations on disagreement or a gap over 300 seconds. Confirm the whole 600-second window, the actual cooldown, current configuration and fresh quote. The [rise](../evidence/v12-lifecycle-20261213/RISE.json) and [fall](../evidence/v12-lifecycle-20261213/FALL.json) branches tested a 300-second wait. The service must still persist its own 60–300 second draw. A deliberate range or mode change has its own eligibility checks. |
| Can ZZZ earnings become ETH? | Compare known fees and impact with the independent quote and every output floor. In the [conversion example](../evidence/v12-lifecycle-20261213/CONVERSION.json) a 1.002% fee exhausted the 1% allowance at equal prices. Leave credits backed in ZZZ and qualify a cheaper route. Requote before a later attempt. Never move a price to force execution. Royalties stay in their original currencies. |
| Should the operator stop LP permanently? | Review [current-owner distribution](HOLDER_COLLECTIVE_EXIT.md#guarded-v12-holder-rehearsal) separately from a reversible pool change. Before any terminal decision, review the [replacement planner](CANONICAL_HANDOFF.md#plan-direct-v12-calls-and-interruptions) for both commit and funded abort. Starting collective exit rules out canonical replacement. |
| Can a service go live? | Match the [read-only portfolio](FRONTEND_API.md#isolated-v12-wallet-consumer) to its own release. Recheck the guarded graph's [105 bindings](../evidence/v12-lifecycle-20261213/WALLET.json) separately. Follow the [inactive keeper procedure](KEEPER_REHEARSALS.md#v12-offline-keeper-checks). Missing journal evidence blocks action. Preserve original pending bytes and reconcile before any new work. |

#### Reproduce only an affected branch

Use Python 3.11+ and the pinned Anvil executable in a private disposable
working copy. The harness owns its loopback child. Do not supply an RPC URL,
a live state directory or a signer. The reviewed private inputs must already
exist. Public summaries cannot reconstruct balances. Stop if a predecessor
hash differs or its output directory exists. Keep failures for diagnosis.

~~~powershell
# Set $anvil to the reviewed local executable path.
$inputs = @('--anvil',$anvil,'--population','cache-guard-graph-population-004',
            '--cache','cache-q03-fullgraph-20261203')
python -I -B rehearsal/v12-lifecycle/terminal.py @inputs --output cache-lifecycle-terminal-1
if ($LASTEXITCODE -ne 0) { throw 'Terminal review refused' }
~~~

Choose the appropriate script and fresh output in place of the example.

| Scripts in `rehearsal/v12-lifecycle/` | Required state or output |
| --- | --- |
| `terminal.py`, `closing_fees.py`, `wallet.py`, `authority.py`, `markets.py`, `conversion.py` | Independent branches from the same populated fixture. |
| `timing.py` then `swing.py` | Use `cache-lifecycle-timing-1` for the merged projection. Run the rising or `--falling` branch in its own output directory. |
| `fanout.py` then `maximum.py` | Supply the exact private opening and growth captures in `cache-guard-graph-measured-003`. Keep the outputs in `cache-lifecycle-fanout-1` and `cache-lifecycle-maximum-1` respectively. |
| `payouts.py`, `revenue.py`, `reserve.py` | Separate continuations of that same unpaid Ready projection. Never apply one branch's result to another branch. |

Compare the new `result.json` with its corresponding evidence and investigate
any change. Keep private projections out of Git. Reloading a projected state
for a bounded simulation does not establish historical chain recovery.

### Inspect V12 keeper decisions

After an authorized setup, use a separate read-only configuration. Omit
`keeper_release` from this diagnostic file. Keep all
normal profile requirements and reviewed address and runtime pins, including
`nft` and `canonical` in `contracts` and `code_hashes`. Require the following
explicit integer fields and a JSON boolean `reviewed_for_live_use:false`.

| Field | Value | Field | Value |
| --- | --- | --- | --- |
| `accounting_version` | 7 | `custody_version` | 5 |
| `royalty_settlement_version` | 4 | `protocol_policy_version` | 2 |
| `mint_artwork_profile` | 3 | `canonical_schema` | 12 |
| `execution_price_version` | 1 | `lp_routing_version` | 3 |

Point `state_path` at a new, nonexistent path in a private directory. Omit
signer material. Replace 7 with the actual nonzero decimal logical bucket ID,
repeating `--bucket` for up to four distinct IDs.

~~~sh
python -m keeper.ops --config /review/V12-read.json review --bucket 7
~~~

Require `scope=v12_read_only_no_journal` and `keeper_service_approved=false`.
`journal_unavailable` means that local timing or recovery evidence is
missing. Do not treat it as due, start a daemon, supply an old journal or add
`--simulate`. On a role, profile, hash or RPC failure, stop and inspect pins
and reciprocal links. There is no live V12 service to restart. Existing
releases keep their own writers, health and recovery tools. Older journal
reviews require a stable regular file of at most 16 MiB and unambiguous JSON.
Preserve the original bytes on refusal. Never truncate or repair in place.

### Run the unsigned V12 keeper

Use this release for **isolated recovery and maintenance simulation only**.
It writes a private journal and heartbeat. It refuses live mode and signer
configuration. Keep the desktop monitor paused and existing services stopped
or running exactly as found. Never point this candidate at their files.

For a new [outage rehearsal](../evidence/v12-keeper-faults-20261214/INDEX.json)
use the 38-file digest `e56d75b5fe036492986aaf85025b90c5828d2f454ea04bf08590b7ba8eebe437`.
Keep the [previous timing evidence](../evidence/v12-continuity-20261214/INDEX.json)
under `5ba6e332f54d8b8a6abb2f4e730a81e67fbd4f3955cacd9151d036c7b2fc929c`.
The 13 December journal and recovery proof belong to an earlier source.
Leave them intact. Never change identity fields to pass restore. Recover
outstanding work with its original writer before reviewing a separate cutover.

With a saved transaction hash and an active observation or reset, this
version checks the receipt again within 60 seconds of sleep under healthy
conditions. After recording a receipt, it can wake in one second to recheck
a due observation. It never resends. A missing hash still needs discovery.
RPC failures retain backoff. After a successful check of a known transaction
that still lacks confirmation, ordinary polling returns to the configured interval
(240 seconds in the rehearsal). The faster active-window checks still take
priority. Retain the failure counter until settlement. Sleep limits exclude
RPC work and block inclusion.

If the worker stops during a journal write, fence it before inspecting the
saved file. Check the original source identity, sender, nonce, hash, inclusion
block, canonical receipt and spend on the inclusion day. A paid revert still
uses gas and earns no maintenance credit. A conflicting final header, missing
hash or uncertain ledger requires reconciliation before any new work. Never
resubmit on timeout or clear pending state to restore service.
The [isolated Ubuntu check](../evidence/v12-keeper-faults-20261214/UBUNTU.json) matched
the Windows result, including one paid revert and the first estimate above
each spending limit. For a repeat, select the approved PoPL operations SSH
identity explicitly and verify the host key. Keep all existing journals
outside the test. See [outage and spending checks](KEEPER_REHEARSALS.md#verify-receipt-recovery-after-an-outage).
Alert on a missed sample or repeated resets and record receipt delays, RPC
latency, lost observation windows and paid reset costs separately. After a
gap above 300 seconds, start fresh evidence. Never backdate a sample.

1. In a clean, inactive checkout, [verify the 38 source files](KEEPER_REHEARSALS.md#unsigned-v12-recovery-rehearsal).
   Independently verify the deployment and authority record. Do not copy
   the diagnostic configuration or change an old journal's version.
2. Set `cfg` to an absolute, private JSON file in the isolated lab. Start with
   the [keeper settings](OPERATIONS.md) and check **every** integer below.
   Use native JSON boolean `reviewed_for_live_use: false`. Omit `keystore`
   and `password_file`. Use no signing environment.
3. Pin the numeric `chain_id`, checksum-verified `sender` and all 22 distinct
   [contract roles](../keeper/v12_profile.py) under `contracts`. Include
   `nft`, `canonical` and a separate top-level `idle_compounding_budget`
   address. For **each**, supply `code_hashes` by name from the reviewed
   runtime inventory (nonzero 0x-prefixed 32-byte hashes). Never learn new
   trusted hashes from an unexpected RPC response.
4. Use absolute, distinct private `state_path`, `health_path` and `lock_path`.
   Match chain, profiles, source hashes and sender before restore. The
   64-hex `v12_identity` binds these release and deployment inputs. Configuration
   and policy digests cover mutable settings separately. A source change
   requires new review. Policy rebind cannot migrate a release.

| Field | Value | Field | Value |
| --- | --- | --- | --- |
| `keeper_release` | 12 | `accounting_version` | 7 |
| `custody_version` | 5 | `fee_intake_version` | 1 |
| `royalty_settlement_version` | 4 | `protocol_policy_version` | 2 |
| `mint_artwork_profile` | 3 | `canonical_schema` | 12 |
| `maintenance_policy_version` | 3 | `portfolio_version` | 2 |
| `rebalance_confirmation_version` | 3 | `lp_routing_version` | 3 |
| `execution_quality_version` | 1 | `execution_price_version` | 1 |

**Choose one starting point.** Only a brand-new isolated sender with both
latest and pending nonces zero and a missing journal may initialize once.

~~~sh
python3 -S -B -m keeper.monitor --config "$cfg" --initialize-state
~~~

For recovery, first fence every previous writer, [restore the exact journal](KEEPER_BACKUP.md#v12-journal-identity)
and [restore scheduler and alert state](KEEPER_SIDECAR_RECOVERY.md#v12-release-checks)
into fresh destinations with new locks. Preserve original package, configuration
and journal bytes separately. Never initialize as a workaround for missing data.
Keep signer recovery separate. From the verified release root, run one cycle
and inspect its result before checking health.

~~~sh
python3 -S -B -m keeper.monitor --config "$cfg" --once
python3 -S -B -m keeper.ops --config "$cfg" health --allow-dry-run
~~~

| Observed state | Operator action |
| --- | --- |
| `recovery_required`, hash unknown | Independently locate the original transaction and verify chain, sender, nonce, destination, amount and input against the saved intent. Only then run `python3 -S -B -m keeper.monitor --config "$cfg" --resolve-pending "$hash"` with its exact 0x-prefixed 32-byte hash. If absent or mismatched, stop. |
| `awaiting_receipt` | Check the same saved hash on the next cycle. An orphan or insufficient confirmations cannot settle it. A known hash cannot be replaced. Missing canonical health can still raise an alarm. |
| `degraded` after a receipt | Read the journal first. A confirmed receipt can already have advanced the nonce and spend. If verified and pending is clear, use a fresh unsigned cycle to refresh metadata. Never resend. Investigate any continuing degradation. |
| `dry_run_v2` | Review results and the [scheduler](KEEPER_SCHEDULING.md). Dry-run health is explicit opt-in. It grants no live authority. |
| Nonce, file, source, chain or code mismatch | Stop. Preserve originals and reconcile independently. Nonce drift can invalidate rebalance timing. Never backdate a sample, edit fees or reset a nonce. |

Stop after each command on unexpected errors. A subsequent restart uses
the same reviewed bytes and state after the cause is resolved. Never remove
a held lock, run two writers or restore over a newer journal. Producing a
new backup does not prove off-host recovery.

## Keeper output, storage and source adoption

Keeper logs retain every event, field, order, duplicate and flush; only JSON
spacing changes. Health files use compact JSON. The two confirmation bucket-ID
lists contain the first32 IDs in numeric order; each `_summary` reports `count`,
`complete` and `all_ids_sha256` for the full numeric-sorted compact ASCII JSON
list, without a trailing newline. A preview is incomplete when `complete` is
false. Use the preserved full transaction
journal for all IDs; never infer that omitted work disappeared.

| Store | Publication or retention rule |
| --- | --- |
| Keeper journal and recovery packages | Default journal formatting, pending/accounting and durable write order remain. Original packages, policies, timestamps and signer separation are preserved. |
| Scheduler selection | Exact pretty JSON, ASCII escapes and final newline must fit64KiB before replacement. An oversized proposal refuses; preserve the committed selection and all generations. |
| Staging export | Exact pretty export must fit the existing1MiB reader bound before replacement. A refusal preserves the previous export and captured snapshots; check its actual freshness. |
| Desktop snapshot archive | One serial collector; at most10,000 entries and1MiB per new snapshot. Existing identical files are verified with bounded stable reads; linked, changed or oversized files refuse. No automatic deletion. |

At capacity, preserve originals and separately trusted pins, archive/verify
approved copies under review, then inspect the resulting inventory before
resuming. Review real journald retention, disk capacity and alert routing on the
actual host before live operation; this change selects no host logging policy.

Source13/19 file membership stays unchanged, but updated files change its pins.
Adopt matching keeper/checker/tools and a separately reviewed policy; a source
migration is not an operational `rebind`. Verify old packages using their exact
original release/configuration/policy. Never edit hashes or reset journals,
queues or clocks to make a refusal pass. Source publication starts no service,
installs no state and does not resume the paused desktop heartbeat. See the
[source-scoped review](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/keeper-efficiency-20261127/REVIEW.md).

## Unsigned keeper restart from a reconstructed kit

Verify the complete private kit against separately retained trust before starting
the stock keeper. Keep the exact matching release, original raw configuration and
native journal package; retain signer recovery separately. A missing journal must
refuse the rehearsal rather than fall back to an empty used-sender state.

| Stage | Required action and check |
| --- | --- |
| Reconstruct inputs | Use persisted, rehashed off-host files in a fresh protected root. Verify source/configuration/package identities, original pending intent/hash/fee review and exact restored bytes. Keep original folders unavailable and target signer/Cast files absent. |
| Review runtime | Record the external interpreter, stdlib and exact shared-library aliases. Check actual root, mount, namespace, UID and source-copy identities. For a layout under `/run`, account for `MountAPIVFS` masking; a read-only self-bind must use the **new reconstructed root's** `/run`, never the host's `/run`. |
| Reconcile once | Fence the original keeper and restart paths. Run native journal verify/restore, then `python3 -S -B -m keeper.monitor --config REVIEWED_CONFIG --once` from the matching release, without `--live`, initialization or a resend. Check receipt inclusion, nonce, original fee bounds, inclusion-day spending and receipt anchor. |
| Obtain fresh health | A settled receipt can produce exit1 and metadata `degraded`. Preserve that successful accounting transition; a separate fresh unsigned `--once` must obtain fresh metadata and reach `dry_run_v2`/exit0 without booking again. |

Keep exact original logical configuration paths or explicitly review a separate
target mapping. Do not rewrite the original config/package, initialize a used
sender, reset outboxes/nonces, replace a pending hash or retry a send to recover.
Use the [native command definitions](#off-host-backup-transfer-and-review) and
[keeper recovery guide](KEEPER_RECOVERY.md). The
[current finite record](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/keeper-clean-restart-20261127/REVIEW.md)
preserves the failed first target and the separately pinned fresh-root continuation.
Source scripts need their matching release on the import path; `-I -m` alone does
not load a copied release through the working directory.

Apply the actual capture-age policy and real clock. This new capture used900seconds;
the earlier86,400-second historical-review allowance is not a new operating policy.
The stock600-second head and30-second future-metadata guards remain. An original
harvest must be included before its exact180-second calldata deadline; finish
source capture/fencing/inclusion automatically before off-host transfer/review.
Never backdate a clock, modify captured timestamps or widen those limits silently.

This exercise reconstructs application inputs against a separately retained
running isolated node. It does not restore a lost chain archive, operating system,
physical second host or production signer. Current public-chain reconciliation,
old-host/signer fencing, providers, durability, sustained operation and independent
live approval remain separate. Stop new groups and preserve failed attempts.

## Unsigned recovery kit and clean-filesystem reconstruction

Retain a complete private recovery kit before the original host becomes unavailable.
The native package contains captured state; it does not contain its original
configuration, scheduling policy, reviewed release, interpreter or signer recovery.
Keep raw operational files outside Git and public evidence. Retain trusted hashes
through a separate channel before accepting incoming bytes.

| Step | Required inputs and action | Required check |
| --- | --- | --- |
| Retain trust | Original package and nested manifest pins; exact raw configuration/policy pins; matching reviewed release inventory | Incoming checksums alone do not establish trust |
| Assemble the private kit | Complete native package, original raw configuration/policy and every pinned release member | Exact closed inventory, lengths and hashes; no signer file, password or signed transaction |
| Inventory the OS runtime | Interpreter, standard library, loader and required shared libraries, including each SONAME filename/alias and its resolved target | Record versions, logical names, alias relationships and target hashes; target bytes alone do not prove loader resolution |
| Recreate the layout | Fresh protected root with the original logical release/configuration/policy/working paths and required directory parents | Old host folders unavailable to the worker; exact original bytes and paths; signer files absent; do not invent a current journal or lock ownership |
| Run native review | Journal verify, journal restore, sidecar verify, sidecar restore, each using trusted pins and fresh review destinations | Missing dependencies refuse; default16MiB/60-second native limits and stricter original policy budgets remain |
| Review and stop | Compare restored raw records, plan hashes, pending/accounting, generation, queued IDs/sequence/first_seen and new empty locks | All canonical/fencing/freshness/live/adoption flags remain false; stop the isolated worker and preserve failures |

Use the four existing commands and argument definitions in
[off-host backup transfer and review](#off-host-backup-transfer-and-review)
and the [sidecar recovery guide](KEEPER_SIDECAR_RECOVERY.md).
The nested journal bundle is the sidecar package's `selected` directory.
Do not run `init`, reset journals/outboxes/nonces, reserialize configuration or
policy, rewrite captured hashes/timestamps, or repair a failed output in place.
Preserve incomplete attempts and use a separately reviewed fresh destination.

Use the real clock and an explicit reviewed capture-age allowance. The earlier
49-file synthetic fixture's original capture is1795723324; its86,400-second historical review allowance changes
neither that timestamp nor the original900-second operating freshness policy.
Exceeding the review allowance requires a new explicit decision; it does not
authorize silently extending the limit, recapturing or calling old state fresh.

The report's preflight helper is fixed to this fixture, not a production recovery
tool. A clean-root review is separate from a complete OS image, physical second
host, old-host/signer/restart fencing, canonical transaction reconciliation and
separately approved live adoption. The [reconstruction record](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/keeper-reconstruction-20261127/REVIEW.md)
retains the c824 loader failure and c825 metadata-reader refusal separately.
The corrected composition passes one missing-config refusal and four successful
native operations. Its existing OS runtime remains an external dependency.


## Off-host backup transfer and review

The [bounded desktop round-trip](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/keeper-offhost-20261126/REVIEW.md)
proves exact package possession and review-only return. It does not move a live
keeper. No governance wallet or transaction is required for these file operations.

| Step | Required inputs / action | Verification / boundary |
| --- | --- | --- |
| Retain trust separately | Original manifest SHA-256, configuration, policy and matching reviewed release; keep signer material separately | A hash supplied only with the incoming package is not independent authentication |
| Copy off-host | Stop/fence the reviewed capture source or use its existing exact capture tool; transfer the trusted root manifest plus every declared package file | Preserve complete package, original generation and timestamps; never choose the newest folder by scan |
| Check the saved copy | Re-read actual saved files against independently retained lengths/hashes, complete inventory and outer/nested pins | A Windows hash check is not native Ubuntu configuration/source validation or live readiness |
| Return for review | Build transfer from those saved files; use a fresh protected Ubuntu package folder | No server-original fallback, overwrite or automatic repair of incomplete output |
| Verify journal | `python3 -B scripts/keeper-recovery.py verify --config ORIGINAL_CONFIG --bundle JOURNAL_PACKAGE --manifest-sha256 TRUSTED_JOURNAL_SHA --max-age-seconds REVIEWED_AGE --minimum-created-at TRUSTED_CAPTURE_FLOOR` | Same exact original configuration and matching release; all values independently reviewed |
| Prepare journal | Same command with `restore` and `--output NEW_JOURNAL_REVIEW` | Exact journal plus unsigned plan only |
| Verify sidecars | `python3 -B scripts/keeper-sidecar-recovery.py verify --policy ORIGINAL_POLICY --policy-sha256 REVIEWED_POLICY_SHA --bundle SIDECAR_PACKAGE --manifest-sha256 TRUSTED_SIDECAR_SHA --max-age-seconds REVIEWED_AGE --minimum-created-at TRUSTED_CAPTURE_FLOOR` | Original policy/configuration/release and protected original layout still needed |
| Prepare sidecars | Same command with `restore` and `--output NEW_SIDECAR_REVIEW` | Exact selection/outbox/pending clock plus new empty locks and unsigned plan |
| Review result | Compare raw restored bytes, pending nonce/cost/anchor, selected generation, event IDs/sequence/first_seen and every false adoption flag | New lock files do not restore old lock ownership; these tools install/start nothing |

Replace capitalized placeholders with absolute protected paths and reviewed
values. Digests are64lowercase hex characters without `0x`; capture floors are
UTC Unix seconds. `--max-age-seconds` is a deliberate historical recovery limit,
separate from the live observer's backup freshness policy. The rehearsal used
86400 for recovery, while operating freshness remained900 and was exceeded.
Never backdate a clock, regenerate a manifest, reset pending age or call an old
backup fresh. Default native16MiB/60s limits and stricter policy budgets remain.

The native CLIs require the exact separately retained configuration/release.
The complete private kit procedure above now reconstructs those application
inputs in a clean filesystem; OS/signer recovery and current chain truth remain
separate prerequisites for actual adoption.
Actual host-loss adoption additionally requires old-host/signer/restart fencing,
reviewed path/permission reconstruction, canonical nonce/receipt/fee reconciliation,
dry recovery and separately approved single-signer operation. Keep originals and
partial outputs; do not reinitialize or overwrite state to bypass a refusal.

## Scheduler and alert-state recovery

The [complete input and recovery guide](KEEPER_SIDECAR_RECOVERY.md) covers the
selected-backup record, exact queued alert IDs, sequence and pending `first_seen`
clock. This unsigned tool needs no wallet. It never installs files, starts a
service, signs or changes the keeper journal.

| Command | Required inputs | Example arguments | Purpose |
| --- | --- | --- | --- |
| `python3 -B scripts/keeper-sidecar-recovery.py backup` | Original policy, reviewed raw policy digest, fresh private output | `--policy /etc/zzz/schedule.json --policy-sha256 REVIEWED_POLICY_DIGEST --output /archive/sidecars-NEW` | Capture exact sidecar history |
| `python3 -B scripts/keeper-sidecar-recovery.py verify` | Same original policy/digest, package, independent manifest digest, maximum age in seconds | Same policy arguments plus `--bundle /archive/sidecars-NEW --manifest-sha256 TRUSTED_PACKAGE_DIGEST --max-age-seconds 86400` | Verify captured state |
| `python3 -B scripts/keeper-sidecar-recovery.py restore` | All verification inputs and a fresh private destination | Same verification arguments plus `--output /recovery/sidecars-REVIEW-NEW` | Prepare reviewed restore tree |

Replace digest placeholders with64lowercase hexadecimal characters without `0x`.
The example86400-second package age is an operator choice, not approval of its
selected journal's age. Optional `--minimum-created-at` uses UTC Unix seconds;
`--max-bytes` defaults16777216/ceiling67108864 and `--max-seconds` defaults60/
ceiling120. The original policy's stricter budgets still apply.

Capture requires both existing source locks, in schedule-then-alert order; a
missing/busy lock is a refusal. Never replace it to force capture. Restore only
writes a new private tree, four exact raw records, two new empty lock files and
an unsigned mapping plan. It cannot restore lock ownership, prove fencing or
make a historical selected backup fresh. Partial outputs remain for review.

Keep the exact original policy/configuration and matching release separately.
Verification/restoration still validates the original working and parent-path
layout, even if live selection/alert files are missing. A new host therefore
needs separately reviewed layout preparation. Before adoption, fence old jobs
and restart paths, review the mapping to original logical paths, retain original
records and reconcile the keeper independently. Do not use scheduler `init` or
hand-edit saved records to reset an incident. The tool performs none of these
adoption steps; second-host/host-loss recovery, fencing and release approval remain open.

## Unsigned Ubuntu backup and alert schedules

Use the [complete policy, inputs and recovery procedure](KEEPER_SCHEDULING.md).
These are Linux operations, requiring no governance wallet or transaction.
Existing keeper/signing services and the paused desktop monitor are separate.

| Operation | Required inputs / example | Purpose |
| --- | --- | --- |
| Initialize once | `python3 -B scripts/keeper-schedule.py init --policy /etc/zzz/schedule.json --policy-sha256 REVIEWED_DIGEST`; all three output directories absent | Create reviewed initial state |
| Capture next backup | Same policy/digest; action `backup` | Verify and select generation |
| Observe and deliver | Same policy/digest; action `observe` | Preserve durable alert history |
| Change operational policy | Action `rebind --policy /etc/zzz/schedule-next.json --policy-sha256 NEW_DIGEST --previous-policy /etc/zzz/schedule.json --previous-policy-sha256 OLD_DIGEST` | Preserve state during reconfiguration |
| Start reviewed installation | `systemctl start zzz-keeper-backup.timer zzz-keeper-observer.timer` after separately approved installation, initialization and effective-unit review | Start the two schedules |
| Stop both schedules | `systemctl stop zzz-keeper-backup.timer zzz-keeper-observer.timer zzz-keeper-backup.service zzz-keeper-observer.service` | Stop timers and active jobs |
| Resume | Start the same reviewed timers; keep selection, generations, outbox and lock inodes | Continue existing observation history |

Timer intervals are deliberately unset in source examples. Review the actual
account, paths, environment policy/digest, hard startup/stop bounds and the two
distinct root-owned empty mode000 signer-mask bind mounts before installation.
The existing signer-path alias guard stays enforced. Rebinding may change ages,
receiver, capacity and tool budgets, but never paths, source/configuration or
deployment identity. Preserve both old and new policy files and update the
reviewed environment pin before resuming; do not edit selection by hand.

Backups and observation share a nonblocking lock; a slow backup can defer an
observation. Capture/verification failure retains the old selection; a late
publication-sync failure has an uncertain old/new commit requiring review.
Missing committed state never authorizes reinitialization. No automatic pruning
or off-host authentication is added; capacity needs reviewed manual archival.
Failed scheduler units themselves require supervision: policy/config/source
refusal occurs before the observer can deliver a new HTTP incident.

### Concurrent keeper and unsigned jobs

The keeper and unsigned jobs use the same reviewed configuration. Their signer
access differs through the separately reviewed service masks, not by deleting
signer fields from the configuration. The keeper transaction lock is separate
from the shared backup/observer lock; this does not guarantee spare CPU or I/O.
Verify actual service deadlines and health freshness under concurrent load.

| Observed state | Operator response | Expected behavior |
| --- | --- | --- |
| Journal changes during capture | Preserve partial output and the previous selection; inspect the fixed refusal, then let the next reviewed backup invocation try | No inconsistent generation selected |
| Backup or observer reports lock contention | Preserve lock inode, selection and alert state; inspect recurring failures and both jobs' hard bounds | Unsigned job safely defers |
| Transaction pending or receipt just recovered | Inspect the saved hash and canonical receipt; retain the same journal and normal schedule | No resend or duplicate cost |
| Receipt recovered but metadata still degraded | Wait for the next normal keeper evaluation; diagnose its exact reason if degradation persists | Fresh metadata still required |
| Alert delivered or queue drained | Check current health proofs and the selected backup independently | Delivery acknowledgement is not readiness |

Do not reset pending age, clear outboxes, replace locks, reinitialize scheduling
or increase financial limits to conceal a capture/observation failure. Production
timer cadence, allowed alert delay and backup capacity must be reviewed together,
including failed/partial generations; the short timings of a lab are not launch
settings. Keep external host-down/off-host monitoring separate.

## Keeper alerts and stale-backup checks

Run the [one-shot command and exact input table](KEEPER_ALERTS.md) under the
reviewed POSIX monitoring account. It never signs, repairs, submits or schedules.
Its state directory must be private and outside the keeper journal's directory.

| Situation / required inputs | Operator action | Verify / next step |
| --- | --- | --- |
| First use: current configuration, absolute daemon working directory, selected backup, external manifest SHA-256, original backup configuration and three reviewed age limits in seconds | Call `scripts/keeper-alerts.py` with the [complete example](KEEPER_ALERTS.md#inputs-and-units); optional receiver is literal local `/alerts` only | Inspect fixed reason codes and separate `health_ok`/`backup_ok`; `readiness_approved` always stays false |
| `pending_grace` | Preserve the same journal/hash and observer directory | Clock survives unavailable inputs and rejected snapshots. Initial observations may be missing; present invalid/stale proofs alert. Readiness stays false |
| Observer directory contains `.state.json.*.tmp` | Fence this observer, preserve files/metadata and review committed state; archive only identified unpublished residue outside the directory | Never auto-delete, promote temporary data, replace the lock or discard queued IDs; see [recovery](KEEPER_ALERTS.md#state-delivery-and-recovery) |
| Observer `state.json` is missing | Preserve what remains and review separately secured observer-state recovery before invoking | Fresh initialization cannot reconstruct old event IDs or pending age; keeper backup covers the keeper journal only |
| `backup_stale`, `backup_invalid` or `backup_unavailable` | Preserve the old backup and investigate; create/select a separately reviewed replacement with its exact original configuration and external pin | Fresh capture age is not canonical freshness; no automatic restore or restart |
| Delivery failed or `outbox_full` | Repair the local receiver and rerun the same observer state | Existing IDs drain first, at most8 attempts; retain all64 queued events and deduplicate received IDs |
| Health/configuration/source changed | Review matching keeper/checker source and newly pinned backups separately | The current Cast fix changes one daemon source identity; earlier `ops.py`/`monitor.py` changes keep their scopes. Verify older backups with their matching original release; never edit hashes/journals |
| Stop / resume this observer | Stop its separately reviewed invocation or scheduler; keep `state.json` and `alert.lock` | Rerun with the same directory; saved events and observed pending age persist. This change installs no scheduler and leaves the desktop heartbeat paused |

The [day audit](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/keeper-day-audit-20261126/REVIEW.md) adds18 distinct
NEW Ubuntu passes across17+1 stages, retaining the original fixture failure and
all previous evidence. The two new units stop empty; existing states match. It is not real-channel/off-host or
sustained-operation approval. Original financial/gas/RPC/time limits and journals
are untouched. Explicitly supervise the observer for a hard overall timeout;
its work budget is cooperative, while HTTP has a true two-second total deadline.


### Capture interruption and source adoption

Unix Cast and read-only capture now protect wait/reaped bookkeeping in at most
50ms signal-masked slices. The original work deadlines,64KiB Cast/1MiB SSH
output limits and two-second failure cleanup remain. Child creation stays
unmasked; kernel stalls and escaped descendants still need host/cgroup
supervision. A stop or capture exception never proves that a send did not occur.
Preserve the exact pending intent/hash and use the existing no-resend procedure.

One daemon identity file, `keeper/cast_process.py`, changes relative to the prior
alert release; the backup producer and observer also change. For later adoption:
fence the original writer/restart paths, preserve exact journals and original
configuration, verify old bundles with their matching release, then separately
review the new source/configuration and compatible state. Create/review new
backup pins without rewriting old manifests. Publication performs none of those
live steps. The observer's own four source hashes notify changes; they do not
attest loaded code or grant adoption authority.

## Keeper audit and controlled recovery — 26 November 2026

| Situation / input | Required action | Verify before resuming |
| --- | --- | --- |
| `Confirmed receipt checkpoint changed`; exact existing journal/configuration/provider evidence | Stop/fence; preserve pending hash/nonce/costs and independently review canonical history. Do not reset spending, delete intent or adopt a guessed anchor | Matching source/checker, exact original transaction and reviewed reorg accounting |
| Read-only monitor overflow/timeout; existing pinned SSH/key/known-hosts options | Preserve the failure; no partial backup is accepted. It now has1MiB combined output and30s work plus2s cleanup. Monitoring stays paused | Complete validated export only; no key/output disclosure or automatic heartbeat restart |
| Manager refuses repeated starts; exact unit name and preserved original journal | Inspect manager start/exit history: systemd255 may retain `Result=exit-code`. Repair the cause and fence old processes before one deliberate reset/start. Follow [the procedure](KEEPER_RECOVERY.md#service-start-limit-recovery) | Effective5/600s policy, complete cgroup cleanup, compatible writer and fresh healthy recovery |
| Adopt reviewed new keeper source | Separately review/fence rollout; preserve original journals and install matching keeper/checker and root-owned reviewed tools | New local source digests are identity observations, not running-code attestation. Do not rewrite source hashes or relabel older journals |

The late checkpoint check adds two logical header reads for a previously used
signer and none when no anchor exists. Existing RPC/deadline/gas/fee budgets
remain. The current server's old60s/2-confirmation/4h/500k local staging profile
is not current candidate qualification and was not changed by this audit.


## Ubuntu keeper operating evidence — 25 November 2026

The keeper now logs the original sanitized cycle failure before trying a health
write that may also fail. Fixed os_errno names distinguish storage causes;
reported_transaction retains only a strictly formatted signer hash candidate,
which still needs full stock transaction validation. No raw signer output,
authority, accounting, persistence order or financial limit change.

Use the [storage-recovery procedure](KEEPER_RECOVERY.md#journal-storage-failures-preserve-repair-and-reconcile).
This source changes keeper/checker identity; preserve original journals and use a
separately reviewed matching rollout. The lab is not physical-filesystem/power-loss
or full-daemon storage qualification. Existing environments remain unchanged.
Earlier [supervisor recovery](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/ubuntu-supervisor-20261125/REVIEW.md),
[key replacement](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/ubuntu-key-rotation-20261124/REVIEW.md) and
[hybrid LP](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/ubuntu-hybrid-20261124/REVIEW.md) keep their original scopes.

### Daemon storage recovery: expected states

| State / input | Operator action | Expected result |
| --- | --- | --- |
| Storage repaired; original intent has no hash | Fence the entire original service; independently identify the original transaction and use the no-live resolver below | Recovery block prevents resend |
| Receipt confirmed; pending cleared; health degraded | Allow the next normal metadata review; inspect its exact reason if it remains degraded | Healthy only if checks pass |
| Earlier saved confirmation deadline | Preserve its state and normal scheduler; do not reset timers or impose a fresh240s sleep | Existing deadlines retain priority |

`interval_seconds=240` is the normal outer polling interval, **not a minimum
sleep after recovery**. In c811 the next metadata/reference check occurred242chain seconds
after the prior check, within the unchanged300s maximum, without a paid
on-chain observation; the healthy
cycle completed228.258wall seconds after the degraded recovery cycle.
Do not confuse these two clocks or delay required observations to match
an arbitrary elapsed-time assertion.

### Unsigned keeper backup and restore

Use the [keeper backup guide](KEEPER_BACKUP.md) for the full commands, all input
units, refusal codes and new-host adoption procedure. The tool preserves exact
journal bytes, pending fee reviews, nonce/spending and timers. Keep the original
configuration and encrypted signer material separately; the package contains
configuration digests, never raw config or signer files.

| Command | Required inputs | Example arguments | Purpose |
| --- | --- | --- | --- |
| `python3 scripts/keeper-recovery.py backup` | Config, keeper working directory, new output | `--config /secure/popl/keeper-original.json --working-directory /opt/popl/releases/release-001 --output /srv/popl-backups/snapshot-001` | Capture exact journal |
| `python3 scripts/keeper-recovery.py verify` | Bundle, trusted manifest digest, original config, maximum capture age | `--bundle /srv/popl-backups/snapshot-001 --manifest-sha256 "$MANIFEST_SHA256" --config /secure/popl/keeper-original.json --max-age-seconds 86400` | Verify selected backup |
| `python3 scripts/keeper-recovery.py restore` | Verification inputs and a new output directory | Same verification arguments plus `--output /srv/popl-recovery/review-001` | Prepare unsigned restore |

Use real protected paths and replace the digest with the separately retained
backup hash. The example86400-second age is an operator choice. Optional trusted
time/nonce floors refuse older selected evidence; they do not prove latest chain
state. Outputs never overwrite an existing directory. Restore writes only
`keeper-state.json` and `RESTORE_PLAN.json`; review new runtime paths, fence the
old signer and perform stock canonical recovery before adoption. It starts no
service, installs no configuration and authorizes no signing.

### Verified unsigned restore: operator checks

The [Ubuntu adoption record](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/ubuntu-backup-recovery-20261126/REVIEW.md)
verifies this finite same-host flow with a real pending local transaction.
It does not authorize moving a running production signer.

| Situation / input | Operator action | Required evidence |
| --- | --- | --- |
| Original bundle, trusted digest and exact original config | Run backup verification with the original config bytes | Same deployment/profile, journal and local source identities |
| New restore directory and separate target config | Review `state_path`, `health_path`, `lock_path`; retain original financial/identity settings | Target points to restored journal; source config/journal unchanged |
| Saved hash has 12 confirmations; first unsigned `--once` exits1/degraded | Verify receipt, nonce, day spending and anchor; inspect exact metadata-refresh reason | Pending cleared once; original cost booked once; no resend |
| Further unsigned `--once` | Require fresh metadata and `dry_run_v2` | Financial recovery fields unchanged; normal worker cursor may advance |
| Stop a whole service cgroup | Save final diagnostic/financial vectors before stopping dependencies | A `finally` block cannot read a node already killed by group shutdown |

The lab made its disposable signer directory unreadable only after backup and
restore, proving target recovery needs no signer access. Keep real signer
material separately secured; the unsigned tool never copies or installs it.
Same-host locking/fencing does not prove second-host failover. Preserve the
original failed run and partial evidence; do not delete/relabel it or resubmit
its transaction to obtain a different result.

### Storage failure quick actions

Stop the actual service and preserve its exact journal/configuration. Check the
first cycle_failed diagnostic and the surviving complete file; health may remain
stale when its own write fails. Repair capacity/permissions, then recover the
original hash or use the stock no-live resolver for an independently reviewed
reported_transaction candidate. Never clear intent, reset nonce/spending or resend
merely because a command failed. A failed post-replacement directory fsync may
leave a complete new journal; do not roll it back by assumption.
See the [full procedure](KEEPER_RECOVERY.md#journal-storage-failures-preserve-repair-and-reconcile).

## Ubuntu keeper follow-through — 24 November 2026

| Situation | Operator action / input | Meaning |
| --- | --- | --- |
| Ordinary rebalance | Existing reviewed keeper configuration; fresh trigger, samples, jitter and fee review |5,259RPC completes sampled window and replacement. Do not bypass timing or financial checks |
| Compound fee refusal | Inspect `gas_review` estimate, full25% allowance, captured gas quote and `max_transaction_cost_wei` | Existing0.01ETH ceiling still applies; an actual expensive quote remains a refusal |
| Local Anvil fee model | NEW isolated lab only; reviewed node flags and actual quote/base readback | Imported state can retain329/312wei despite genesis options. Local synthetic fee settings are never production RPC approval |
| Receipt fee discrepancy | Inspect signed transaction, canonical inclusion header and stock `last_fee_observation` | Fee-review1 derives canonical execution price; do not multiply an inconsistent reported receipt field. Fee-review2 adoption/strict provider checks remain separate |
| Burn classified ZZZ | Existing keeper `buybacks` task, exact fixedZZZ and funded reserve | Genuine token burn reduces supply; it does not send ETH to a dead address or spend holder rewards |
| Missing fork supply | NEW owned fixture only, reviewed historical block/hash/runtime/slot/getter proof | One proven missing global scalar may be restored for rehearsal. Never invent supply or modify an original/public chain |
| Native LP conversion | Admitted native-v4 route, exact source/runtime pins, funded NFT balances and worker configuration | Converts existing LP ZZZ to ETH for the SAME NFTs;1% loss and1% gas/output remain. No royalty conversion |
| Selected route too expensive | Keep original backed ZZZ rights and require a cheaper reviewed real route | New local fee3000/tick60 synthetic venue proves code execution only; production pool selection stays deferred |


## Complete wallet financial view

With configured exact-LP earnings, omitted/zero `wallet_read_batch` retains
`wallet_view_profile: 1`. The optional API configuration `"wallet_read_batch": 1`
explicitly selects **profile2** for accounting7. Source9/source10 can read either
advertised profile; unknown capabilities and failed advertised endpoints never
silently fall back. This is a read-only source capability, not installed-service
adoption or production signing permission.

### Optional profile2: separate complete-wallet earnings

| Operator action / input | Example or required check |
| --- | --- |
| Preserve baseline | Retain original configuration, DB/checkpoint/review and running release; change no old source pins |
| Prepare matching candidate | Configure `"wallet_read_batch": 1` only with accounting7 and complete earnings history; explicitly select matching source9/10 consumer |
| Qualify read transport | Provider must support EIP1898 canonical **creation eth_call** (destination omitted), the exact pinned helper and its fixed24M virtual-call allowance. This sends no transaction, deploys no persistent helper and pays no wallet gas |
| Bound each helper | At most3 NFTs and4 royalty currencies per invocation; fixed plain/LP/royalty getter gas50k/500k/1M. An expensive valid view may refuse; no uncapped retry |
| Ownership and LP | GET `/v1/wallets/{owner}/view/{block}/{offset}/0` for offsets0/16/32…; earnings:null with `aggregate_earnings_required` is intentional only in profile2 |
| Wallet earnings | GET `/v1/wallets/{owner}/aggregate/{block}/{asset_offset}` for offsets0/4/8…; example owner `0x000000000000000000000000000000000000001e`, block99, offset0 are illustrative |
| Complete assembly | Prove all ownership/summary pages first. Every aggregate slice must bind identical full current-owner IDs/count/digest, chain/NFT/configuration/block/lifecycle, full currency inventory and contiguous selected slices |
| Financial release | Require `complete:true`, `verified_count:count`, full exact24h/all-time earnings and final live canonical/freshness proofs. Do not add claims, conversions or principal to income |
| Honest failure | Isolated financial transport failure returns earnings:null/`earnings_unavailable`, verified_count0/complete:false; discard all aggregate earnings. Integrity contradictions, budget/expiry/history/canonical failures remain fatal |
| Checkpoint adoption | Source semantics changed. Rebuild a NEW reviewed compatible checkpoint and review/re-pin its exact bytes with matching code; preserve the full86400-second raw suffix and original artifacts |
| Rollback | Stop/adopt only under separately authorized rollout with matching old release/config/checkpoint; setting flag0 alone does not restore the old semantic source identity |

Profile2 separates63 ownership/LP pages plus17 earnings pages for1,000 NFTs and
65–66 descriptors: **80 core GETs**, versus profile1's1,071. Protocol, cards and
final provenance cost extra. These counts are not an actual120-second provider,
full F6/V10, maximum-lineage or concurrent-host acceptance proof. Multi-epoch
work can still hit unchanged request/cache limits and must refuse honestly.

The helper seeds exact raw getter results only inside one bounded request.
Ordinary per-NFT owner/ordinal/history/rights, both LP components and paid-state
checks still run. Selected-currency replay preserves all global ledger changes,
whole-unit per-NFT rounding and exact86400 seconds. The cache retains encoded
keys plus JSON64KiB/entry and8MiB total; no cross-request financial cache.
Existing25s/1024RPC/2048POST/1MiB, freshness, ingress and signing limits remain.
The template proxy route must be reviewed with the matched worker/consumer;
publication changes no server, site, config, journal or Anvil state.

The27November actual F6 view exposed the old250k LP-read refusal. The approved
500k/three-NFT revision redistributes the unchanged24M read budget; it does not
increase payable transaction gas or alter financial guards. Three NFTs with four
royalty currencies have19.05M maximum child allowances, before bounded constructor
and return work. More internal RPC calls may be needed; every request still has
the same25s/1024RPC/2048POST/1MiB limits. Do not infer120s maximum-wallet acceptance
from the unchanged80 core-GET count.

Adopt the matching helper source/artifact/Python together and rebuild/review/pin
a NEW checkpoint for that semantic source. Retain old source, checkpoint, review
and database bytes. Actual32-NFT/65-currency F6 build evidence fits the unchanged
offline defaults (3,098 logical reads/6,194 POSTs/5.400401s); do not adopt its
controlled local addresses, prices or checkpoint as release configuration.
Include the physical read dependency `keeper.compound_policy` when packaging
the API, even if no keeper daemon is installed. An incomplete isolated package
correctly failed503 before physical LP authentication completed.
A saved Anvil snapshot needs genuine creation-before/at state,
not merely old headers; do not invent historical replies, edit its old capture
clock or relabel a latest-only dump as archive-capable. The isolated reconstruction
is verification evidence, not a general production snapshot-repair procedure.
See the [current qualification and limits](https://github.com/ABEF/AAA/blob/ed636580b72875d9f69d8d3cf1ec5d71b553fc2e/reports/CURRENT_REVIEW.md#actual-f6-and-provider-follow-through).

The earlier33-request/117.628-second timeout retains its failed source scope.
The subsequent32-NFT/66-descriptor wallet plus eight-card case completed83.708s
with final checks. These finite local results do not qualify actual maximum
wallets/lineage, providers or service adoption. Keep the120-second limit; current
moving-head results and remaining scope belong to the archived qualification evidence.

The same explicit `wallet_read_batch:1` now also scopes NFT-detail and earnings
reads to the existing request-local canonical cache. This removes repeated raw
getters at one exact block; every runtime/ABI/entitlement/price comparison still
runs, and chain/head/header/final proofs remain live. These cache hooks require no additional flag and introduce no
cross-request financial cache, larger request budget or relaxed120-second age.
Omitted/zero keeps the prior path. These source changes require another NEW
matching checkpoint, independently reviewed and explicitly pinned; the earlier
F6 fixture checkpoint retains its original source and must not be relabelled.
Runtime fingerprints also reuse the Ethereum Keccak digest of identical actual
code within that same request. Each target must first have its own exact
canonical code reply, and each consumer still compares its own expected pin.
Without a catalogue, digest metadata counts against the existing64KiB-entry/8MiB-total
cache; if it cannot fit, hashing runs normally. Expiry and scope cleanup still apply. The
physical LP observer accepts this internal digest callback only from the
read-only consumer; ordinary keeper callers retain the original default path.
That helper's source hash changes without changing the source13/19 membership:
keep old journals and releases together; this is no service or signer adoption.

The affected32-NFT/66-descriptor Ubuntu wallet plus eight cards completes in
83.708s/36GETs with final accounting and freshness checks. This fixed-head local
pass is not full1000-NFT/lineage/provider/moving-chain acceptance. Separate latest
NFT/earnings reads are the historical CWR09 gap; the new advertised fixed-block
capability below binds both to the same captured anchor without loosening checks.
The [archive](../TODO.md#historical-sources) preserves the failed capture stages.

### Optional reviewed exact-runtime catalogue

This read-only compute option avoids repeatedly hashing the same reviewed
runtime bodies. It is not a cache of prices, balances or financial results.
Only accounting7 with integer `wallet_read_batch:1` accepts it; omission keeps
ordinary Ethereum-Keccak hashing. The keeper's default hashing is unchanged.

| Operator step | Inputs and example |
| --- | --- |
| Prepare | Review the exact read configuration, source release and each address/code hash. Preserve the running configuration, databases, checkpoint and original release. Use a fresh private output path |
| Create candidate | `python scripts/build-runtime-catalogue.py --config /secure/new-api.json --output /archive/runtime-release.json` |
| Optional observation block | Add `--block 12345`, replacing12345 with an actual confirmed decimal block at/after deployment. Omission selects the latest confirmation-safe block. This is a runtime observation, not the earnings checkpoint cutoff |
| Check independently | `python scripts/build-runtime-catalogue.py --config /secure/new-api.json --check /archive/runtime-release.json --sha256 REVIEWED_64_LOWERCASE_HEX_DIGEST_WITHOUT_0x` |
| Review and bind | Review the producer/checker evidence, original configuration pins and exact source identity. The digest is an off-chain SHA-256, not `reviewHash`. Generation or selecting a checksum does not approve the contents |
| Keep the complete bundle | Preserve the index and sibling `/archive/runtime-release.json.bodies/` directory, including every `<body-sha256>.bin` file. Copy both without editing or renaming individual body files |
| Prepare matching checkpoint | Add the reviewed object below to the NEW configuration, then build/review/pin a NEW checkpoint using matching source. Preserve the full86400-second raw suffix and old artifacts |
| Adopt separately | Source publication and candidate generation authorize no service restart, site rollout, signer/configuration change, deployment or sealing |

The producer uses read-only canonical code requests and confirms chain,
block/hash and confirmation depth. Both producer and checker recompute each
actual runtime's Ethereum Keccak against its reviewed configured pin. The
checker is offline. Independently review that linkage; a matching file checksum
alone is insufficient. Neither command approves or installs its output.

```json
"runtime_catalogue": {
  "schema": 1,
  "path": "/archive/runtime-release.json",
  "sha256": "REVIEWED_64_LOWERCASE_HEX_DIGEST_WITHOUT_0x"
}
```

Replace the placeholder with exactly64 lowercase hexadecimal characters,
without`0x`. The configuration field is optional; integer schema1 and the
exact7/read1 profile are required. The catalogue binds every other reviewed
configuration field except root`rpc_urls`, its own`runtime_catalogue` pointer
and`earnings_history.checkpoint`, avoiding circular artifact references. The
ordinary projection identity still binds the selected configuration; checkpoint
identity additionally binds the configured catalogue profile/SHA/configuration
digest. Changing source or catalogue requires a NEW reviewed matching checkpoint,
not an edited hash in an old checkpoint or runtime package.
Adding asset descriptors or another bound configuration change likewise needs
a newly reviewed catalogue/checkpoint; do not append rows to an existing bundle.

The index is at most1MiB; each binary body is at most24,576 bytes. Identical bodies
are stored once. Retained bodies, address rows, markers and ordinary raw replies
share the unchanged64KiB-entry/8MiB-total request cache and clear on scope exit.
Unscoped verification loads bounded temporary data without retaining results.
Every consumer still reads its own target's live canonical code, verifies exact
bytes and compares its own expected runtime pin. Chain/head/header, ownership,
entitlement, full history, final canonicality/depth and120-second freshness checks
remain. HTTP25s/1024RPC/2048POST/1MiB and all helper/financial limits stay.

Configured missing, changed, malformed, incompatible or over-budget data rejects
the operation; it does not silently use hashing or another catalogue instead.
Restore the reviewed complete bundle or prepare/review a fresh candidate. The
publisher exclusively creates body files, then publishes the index last; it
never overwrites an index or repairs an existing/failed sidecar directory. Retain
failed outputs and choose a new output name. After separately authorised adoption,
rollback requires the matching old release/configuration/checkpoint together.
See [checkpoint construction](EARNINGS_CHECKPOINTS.md#opt-in-bounded-canonical-reads-during-construction).


### Fixed-block card history

The read service now reports `fixed_block_nft_view_profile:1` only for accounting7
with both ownership and earnings history. This is a reported capability; do not
add it to the configuration file. Source9/source10 then keep one confirmed wallet
block/hash for every NFT card and its earnings, even when later blocks arrive.

1. Read `/v1/protocol`; capture its `provenance.block_number` and `block_hash`.
2. For each selected NFT, GET `/v1/nfts/{id}/at/{block}/{hash}`.
3. GET `/v1/nfts/{id}/earnings/at/{block}/{hash}` using the SAME pair. Follow the
   complete wallet/currency inventory procedure for wallet totals as before.
4. Verify matching block/hash/time/configuration, owner, full currency/history
   coverage, native/accounting proofs and final canonical/depth/120s checks.

The finite normal32-NFT/eight-card Ubuntu case passes84.262s with two real
head advances and Indexer lag/ahead. Its final snapshot age114.514s leaves
only5.486s under120: do not infer broad provider,1000-NFT, production
confirmation or sustained performance. Review the current evidence before adoption.

For example, if the reviewed protocol gives block460 and hashH, NFT123 uses
`/v1/nfts/123/at/460/H` and `/v1/nfts/123/earnings/at/460/H`.
ReplaceH with that exact nonzero lowercase `0x` plus64-digit hash; H is not a
literal callable input. NFT IDs and block numbers use decimal with no leading
zeros. Never manually select a newer hash between steps or guess a block hash.

A new head does not invalidate an otherwise fresh canonical snapshot. The
Indexer must cover the captured block but need not catch the newest head first.
Later transfers, contributions, claims or LP lifecycle events appear on a new
refresh; they do not alter an older block's view or grant transaction authority.
The unchanged full86400-second window is measured at that captured block.

On429/503, the consumer may show holdings with history unavailable after final
anchor checks; it sends no latest-state substitute. Wrong successful data,
unknown advertised capability, cancellation, reorg, depth loss and expiry fail
closed. A retry starts a fresh view, not an extension of the original120 seconds.
If archive/state/history is unavailable, restore/qualify the matching provider or
history; do not edit source hashes, relabel an old seed, extend age or invent zeros.

Before separately authorized adoption, install the matching reviewed API/server,
worker and exact Nginx GET allowlist with the website consumer. Rebuild, review
and pin a NEW source-matched checkpoint; keep the previous release/configuration/
checkpoint and database intact. This source change authorizes no service restart,
site rollout, signing, deployment or sealing. See [route inputs](FRONTEND_API.md#fixed-block-nft-detail-and-earnings).

For a NEW exact7/profile2 checkpoint, the offline builder uses independent
15-NFT canonical-cache groups. Each group covers every admitted currency in
at-most-four-currency slices with at most3 NFTs per helper; all per-NFT owner,
ordinal, share, ticket, LP-component and paid/claimable checks still run.
Completed groups release their replies, while all groups retain the same outer
build budget. An enclosing canonical cache is refused rather than reset. Keep
the unchanged60s/4096logical/8192POST defaults,64KiB-entry/8MiB retention and
complete86400-second raw suffix. Explicit reviewed offline job budgets retain
their existing bounds; no HTTP limit increases. Chain/head/header/final checks
stay live. Use matching builder/checkpoint/read-service source, preserve the old
release and never reinterpret old seed bytes. Legacy flag0 construction is unchanged.

### New maximum-wallet candidate: bounded account groups

With explicit exact7/read1, the new original-deployment aggregate completes each
15-NFT group's owner, ordinal, shares, bucket, royalty weight, LP components and
paid/claimable reconciliation before releasing only that group's temporary
captures. Global/code captures and the same request budget remain; neither RPC
counters nor the deadline restart. Historical lineage keeps its existing path.

For original exact7/read1 summaries with a configured, reviewed checkpoint, the
candidate uses its compact ownership/history prefix plus the verified raw suffix.
Creation-before/at checks, canonical prefix/index validation, every returned live
owner, custody/value/ETH entitlement and final freshness checks remain. Existing
three-NFT helpers may prefetch the sixteen-ID summary page under unchanged caps;
they do not authorize any transaction or replace the ordinary getter assertions.
Default, legacy, lineage and unseeded summary paths retain their raw history.

Before adoption, build and independently review NEW source-matched runtime and
checkpoint artifacts. Do not edit an old checkpoint's source pins, raise the8MiB
cache/25s request/120s complete-view limits, or use a failed partial probe as a
complete wallet result. Follow the [current qualification](https://github.com/ABEF/AAA/blob/ed636580b72875d9f69d8d3cf1ec5d71b553fc2e/reports/CURRENT_REVIEW.md#maximum-wallet-follow-through-cwr07)
for the actual scope and remaining provider/operating work. This source candidate
does not restart services, alter existing journals, enable public signing or
replace a live site.

### Candidate R9: immutable checkpoint admission in fresh workers

R9 names a new **reader source generation**, not the old website Source9 or
canonicalV9. It leaves the frozen F6 contracts and Source10 consumer unchanged.
The candidate is default-off. The archive
owns its actual performance and operating acceptance.

| Operator step | Inputs or example | Boundary |
| --- | --- | --- |
| Prepare matching release | New reviewed reader source, exact runtime catalogue, original schema2 checkpoint and raw history | Never relabel a V7/V8 checkpoint |
| Select read-only mode | Add `--reuse-checkpoint-admission` to `python3 -B -m frontend_api.server --config /secure/NEW_REVIEWED_READ_CONFIG.json` | Explicit exact7/read1, original deployment and configured reviewed checkpoint only |
| Keep preparation separate | Omit activation/transaction preparation configuration on that listener | An incompatible flag refuses startup |
| Verify before adoption | Review source/configuration pins, independent accounting, measured memory, real provider and complete120s journey | A successful build is not rollout approval |
| Recover a changed artifact | Preserve the previous release, bytes and raw archive; build/review a new matching candidate before separately authorized restart | No in-place repair or automatic fallback |
| Return to ordinary admission | Omit the flag with the same matching release/configuration/checkpoint | Full per-request admission may exceed120s; report incomplete data honestly |

The parent fully validates the checkpoint before accepting requests and keeps a
private immutable representation. Each operation still runs in a fresh killable
worker. The child rechecks the bounded original file/hash, current source pins,
parsed deployment identity, configuration, path and schema; raw suffixes, complete
86400-second history, live runtime/ownership/accounting proofs and final canonical
anchor/freshness checks remain. Each replay receives independent maps, with exact
selection binding. NFTs and currencies first introduced after the checkpoint are
proved from later history rather than treated as missing prefix funds.

The private parent-to-child channel admits no HTTP/configuration-supplied prepared
state, external pickle files or signing capability. It trusts the existing API
parent and reviewed immutable artifact; a checksum is not an independent proof of
economic state or protection against a compromised host. The original30s worker,
25s/1024/2048/1MiB request,8MiB cache and120s view limits remain. A stuck transfer,
failed child or uncertain cleanup must fail closed; an uncertain slot is
quarantined. No existing site, process, configuration or journal is adopted here.
One serial wallet journey does not qualify four simultaneous worst-case requests
or sustained service memory. Qualify those separately under the same resource caps.

The new reader R11 also retains an immutable, bounded tuple of the pool's
original supervisors. A quarantined supervisor stays strongly owned even after
it leaves the available queue, preserving uncertain child, sender and temporary
resource references. It cannot return to circulation automatically. This is a
worker-source change, so use a NEW matching reviewed checkpoint; preserve the
R10 source, checkpoint and qualification unchanged. A runtime catalogue can be
reused only when its own exact source/configuration/runtime identities still
match; this does not make the old semantic checkpoint compatible.

| Concurrent-read situation | Operator action / expected boundary |
| --- | --- |
| Four workers busy | Keep the configured four-slot pool. Further pool work refuses `service_busy`; it is not queued invisibly or retried automatically |
| Same client has two active reads | Preserve the separate default two-active-per-client admission. A third request may return429; four internal workers do not authorize bypassing client limits |
| Request times out | Keep the original25s financial work and30s supervisor envelope. Confirm the child is killed/reaped and sender cleanup finishes before the slot is reused |
| Browser disconnects | The bounded read may finish before the failed response write releases its HTTP lease. Do not promise immediate cancellation; check eventual worker/lease cleanup |
| Cleanup is uncertain | Preserve the quarantined supervisor/resources and diagnostic evidence. Do not clear private flags, force the slot back into the queue or delete its temporary directory |
| Recover a quarantined service | Drain or stop the exact service and its owned child control group; confirm old children/senders are gone. Only then perform a separately authorised restart with the same reviewed release/configuration/checkpoint and inspect logs/health. Source publication alone does not authorise this |
| Measure concurrency | Measure parent plus all children in the service's actual memory control group, retaining configured resource limits. Summed or occasional process RSS is a different observation; it is not proof of the group peak |

The finite R11 Ubuntu mixed four-worker and HTTP/disconnect/stock-timeout
rehearsals now pass under the existing limits. Use the [archived review](https://github.com/ABEF/AAA/blob/ed636580b72875d9f69d8d3cf1ec5d71b553fc2e/reports/CURRENT_REVIEW.md#four-worker-wallet-isolation-and-cleanup-r11) for exact workloads, charged group peaks and remaining scopes; this is not four complete wallet journeys or adoption approval.

These are read-service procedures, separate from keeper transaction-journal
recovery. There is no signing, transaction resend, journal repair or new authority.

### Candidate complete-wallet summary

This separate read-only candidate reduces repeated ownership requests; it does
not alter NFT rights, financial books, signing or the120-second view lifetime.
Use the [archived review](https://github.com/ABEF/AAA/blob/ed636580b72875d9f69d8d3cf1ec5d71b553fc2e/reports/CURRENT_REVIEW.md#maximum-wallet-follow-through-cwr07)
for the exact measured scope and remaining qualification. Do not select it in an
existing release/configuration without a NEW reviewed checkpoint.

The isolated normal-F6 maximum journey now passes; its exact measurements and
fixture limits live in the archived review. Before any separately authorised
adoption, pin the matching129-file R10 source, compiled helper, reviewed runtime
catalogue and NEW checkpoint together with the Source10 consumer and selected
ingress. Old source9/source10/canonical versions and old checkpoints are not
upgraded by the reader name. Qualify actual provider/load/lineage separately;
never assume the measured headroom is a service guarantee.

| Step or read | Required inputs / example | Purpose |
| --- | --- | --- |
| Prepare new reader | Exact new source/helper artifact; accounting7/read1; integer `wallet_summary_batch:1`; original indexed history, no predecessors | Select complete summary |
| Build and review | New runtime catalogue and checkpoint, with flag1 already bound; original raw history preserved | Authenticate matching release |
| Select consumer | Source10 manifest `wallet_summary_profile:1`; public deployment remains null | Select unsigned consumer |
| Match public path | Manifest `api_prefix:"/api"` selects `config/nginx/popl-api-prefixed-locations.conf`; separately qualify exact host/upstreams/common limits before authorised adoption | Match browser API prefix |
| Check capability | GET `/v1/protocol`; require `complete_wallet_summary_profile:1`, `wallet_view_profile:2` | Capture confirmed anchor |
| Read complete summary | GET `/v1/wallets/{owner}/summary-all/{block}`; owner is the full20-byte wallet address, block is the captured decimal number, no offset. Example `/v1/wallets/0x000000000000000000000000000000000000001e/summary-all/99` is illustrative only | Read all verified holdings |
| Complete earnings | Existing `/aggregate/{block}/{asset_offset}`, offsets0/4/.../64 for66 descriptors; same owner/inventory/hash/configuration | Read every currency |
| Read eight cards | Existing fixed block/hash NFT detail and earnings routes | Verify selected card history |
| Handle failure | Preserve failed evidence; return unavailable and capture a new snapshot when needed. Never retry by changing limits or mixing anchors | Refuse incomplete totals |
| Reproduce helper | `python scripts/build-wallet-summary-batch.py --solc /reviewed/solc.exe --check frontend_api/read_batch/WalletSummaryBatch.json`; exact reviewed Windows compiler SHA is required | Check fixed artifact |

All1,000NFTs still receive actual owner/ordinal/status/custody/share/value and
native-reward checks. The new helper processes at most3 at a time; completed15-ID
groups share one unchanged request budget. It uses1M for the outer actual NFT
valuation wrapper,500k for Rewards ETH and1M for Royalties ETH, within24M total;
this does not raise the existing500k inner LP-component allowance or any holder
transaction budget. LP and ETH totals can independently be unavailable. The
remaining66-currency earnings and full86400-second history are separate proofs.
Source9, old16-ID pages/helper, defaults and the shared browser signer remain.

A restored lab can have correct historical books and an expired latest header.
Freshness is checked during serving/review preparation as well as display.
Confirm a fresh canonical header and matching indexer progress before those
steps. Start only after bounded readiness proves the expected listening
ports belong to the exact launch/PID/uid/inode; an active process is insufficient.
Filter Linux socket metadata at the kernel query rather than reading a growing
global connection table or increasing output caps. Only a separately authorised
isolated lab may create a genuine forward-UTC empty head; production must wait
for actual chain progress. Never backdate a
capture, widen120s or bypass freshness to start the service. Checkpoint prefixes
remain historical evidence, while display and unsigned reviews use fresh anchors.

### Existing profile1: combined NFT/currency pages

Profile1 retains combined ownership, LP/funded ETH and currency-paged earnings.
Missing capability retains the explicit legacy reader. Its original table and
finite historical evidence below keep their original source scopes.

| Read / control | Operator procedure and boundary |
| --- | --- |
| Anchor | GET `/v1/protocol`; capture owner, chain, NFT, block/hash/time, configuration and lifecycle |
| Combined page | GET `/v1/wallets/{owner}/view/{block}/{offset}/{asset_offset}`; example `/v1/wallets/0x000000000000000000000000000000000000001e/view/99/0/0` is illustrative only |
| NFT pages | Offsets0/16/32...; at most16 IDs, strict numeric order, full count and recomputed ID digest. Last page alone does not prove completeness |
| Currency pages | Offsets0/4/8...; at most4 descriptors from the sorted complete union, including LP-only ZZZ. Match list/count/digest/selected list and both cursors. Complete EVERY currency slice for EVERY NFT page |
| LP / funded ETH | `summary` appears only at asset_offset0; add it once per NFT page. Other slices have summary:null. LP and ETH can independently be null |
|24h / all-time | Sum exact raw amounts per original currency/metric across all NFT pages, then calculate current-price USD once per currency. Preserve full86,400-second history |
| Reward scope | Claimable header is ETH LP plus ETH royalties only; pending ZZZ LP and token royalties stay separate per NFT. Principal/compound/buyback are excluded |
| Owner history | Current owner owns NFT lifetime history, including earlier owners. Claims/conversions/imports create no income; unpriced nonzero earnings stay unavailable in USD |
| Request pacing | Current-profile GETs share one per-origin/prefix gate: one active, starts at least1second apart, at most32 queued. This does not reserve server capacity; shared-IP traffic may still refuse |
| Timer behavior | Early timer wakeups wait again until the actual deadline. Invalid/backward/stalled clocks fail closed. No shortened spacing, automatic HTTP retry or new operator setting |
| Portfolio cleanup | Completion/failure aborts only that read controller and pending sibling cards. Another account/context/replacement operation retains its own controller; no automatic retry or resend |
| Currency outage | A later currency fetch returning429 or an explicitly classified503 service_busy discards ALL earnings while complete ownership/summary may finish. Generic503 remains terminal. Integrity, canonicality, expiry and work-limit failures remain terminal |
| Infeasible cross-product | If even ideal pacing cannot fit complete currency pages plus16 card reads in the remaining snapshot, collect only each NFT page's first slice for complete ownership/summary; earnings stays unavailable |
| Existing limits | Keep25s/1,024 RPC/2,048 POSTs/1MiB backend response,16NFTs,120s maximum age, ingress/admission limits and all gas/financial safeguards |
| Cancel / refresh | Account/page changes, cancellation, reorg or expiry discard results. Refresh starts a new confirmed read; no transaction, API retry or automatic resend |

[Wallet checkpoint follow-through](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/wallet-latency-20261123/REVIEW.md)
now verifies the controlled source9/V9 1,000-NFT/three-currency wallet over actual
Ubuntu workers/HTTP/proxy:80 successful GETs and37 assertions, including eight
cards, exact raw/component USD, full86,400-second history and final proofs.
Elapsed98.834s; snapshot age116.018s leaves3.982s before120s expiry. This is a
narrow finite synthetic pass, not provider/load or full F6/V10 qualification.
The original expiry refusal remains; no late-tip alternative was used.

28 NEW backend methods pass in explicit stages. Full artifact validation precedes
history-only decoding; financial replay and every guard remain. No operator
function, configuration switch, keeper job, resource or financial limit changes.

A separate standalone normal F6 fixture completes44 unsealed setup transactions,
39 instances and genuine NFT-contract parent/creation/latest code proof. Its
native dependencies are explicit constructor doubles, not qualified markets.
The original export's precise cause was not retained. The [initial targeted
diagnosis](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/history-export-20261124/REVIEW.md) proves a separate16MiB
response refusal. The [approved isolated follow-through](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/ubuntu-complete-20261124/REVIEW.md)
now exports/reloads the NEW constructor fixture completely:45 headers/44 receipts,
39 runtimes/112 bindings, nonce/balance and NFT-contract creation proof match.
This does not repair the separate old graph's missing historical state or approve
a production archive provider. Original failed attempts remain immutable.

For adoption, preserve raw DB/checkpoint/review/journal bytes. Rebuild a NEW
checkpoint1/2/3 candidate from complete retained history, independently review it,
and pin its SHA with matching code only under separately authorized rollout.
Never edit old source hashes, hot-reload files or infer live adoption from this
publication. Saved code proofs alone do not replace a required archive RPC.

Existing sites, services, Anvil8902, signer/null public configurations,
journals and the user-paused heartbeat are preserved. There is no public
transaction, new sealing or installed-service rollout. See the archived review's
owned-lab cleanup and host-preservation evidence.

The bounded selector cache changes only CPU work: calldata arguments and live
proofs remain fresh. Since abi.py contributes to checkpoint semantic identity,
preserve existing checkpoint/review/raw DB bytes and explicitly rebuild/review/
re-pin for separately authorized adoption. This ABI source also participates in
keeper health, OpenSea drop, conditional deployment-sequence and pre-seal-plan
source identities. Use matching keeper writer/checker releases and newly reviewed
future preparation artifacts; preserve the originals and never rewrite pending
journals or old source hashes. This is no automatic rollout or migration.
Copy a preserved SQLite snapshot into
a NEW writable service-owned directory before opening it; readonly WAL templates
may need bookkeeping beside the private copy. Verify source/copy hashes and close
all connections before recording a backup hash. Never loosen original evidence
permissions or hot-edit a checkpoint's source hashes. Releasing source restarts
no site, service, chain or heartbeat.

[Earlier compact evidence](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/compact-wallet-20261121/REVIEW.md) records finite
controlled workloads and original failures. Three currencies need63 combined
pages for1,000 NFTs, plus protocol and up to16 card/history reads:80 versus206
previously including cards. Sixteen NFTs and66 fully priced descriptors use17
currency slices. Their1,000-by66 cross-product still exceeds complete-history
freshness; explicit unavailable history is not release qualification.

No new contract function, key, keeper job, signing capability or gas setting is
needed. Both public configurations remain null; the shared signer is Anvil-only.
Cards retain independent confirmed latest reads; wallet totals/history keep the
captured fixed block and final proofs. Action preparation has its own fresh review.

**Adoption:** review matching backend, worker dispatch, Nginx allowlist and website
source under the [site procedure](SITE_ENVIRONMENTS.md). Changed service/earnings
code and new helpers change checkpoint semantic identity. Preserve original
checkpoint1/2/3, review, raw DB and journal bytes; explicitly rebuild/review/re-pin
checkpoints before separately authorized rollout. Never edit old hashes or
reinterpret artifacts. Publication changes no running site/service/chain or
user-paused heartbeat.

Legacy `/nfts/{block}/{offset}`, `/summary/{block}/{offset}` and
`/earnings/{block}/{offset}` wires retain their original bounds; the old16-NFT
all-currency earnings route may still refuse65 currencies. Do not automatically
fall back or raise its budget to hide the refusal.


## Isolated Anvil history export/reload diagnostics

This is a fixture-recovery procedure, not an earnings checkpoint or production
chain backup. A saved code proof cannot replace an archive provider. No new
contract function, role, signer or production configuration is added.

| Step | Inputs / action | Required result / refusal |
| --- | --- | --- |
| Preserve | Original source manifest, full genesis, capture, receipts, DB/checkpoint/journal bytes | Hash originals; use a NEW owned private-network lab and an authenticated bytecopy. Never overwrite originals |
| Recreate only if necessary | Reviewed captured setup envelopes, original nonce/value/gas/fee bounds | Recover pending first; no resend, new compiler run or repetition of the old constructor test matrix |
| Default export | `anvil_dumpState` with `[true]` on the owned node | Original16MiB response/compressed/expanded bounds remain the default; hex envelope counts before decoding |
| Specifically approved isolated profile | NEW reviewed lab, exact `anvil_dumpState([true])` and matching recorder |32MiB response/capture for that method/parameter form only;16MiB compressed/128MiB expanded. Other responses retain16MiB. Keep6,000 requests/30s response/900s node deadlines and original request/resource bounds |
| Diagnose refusal | Stage, known guard, request ID, HTTP status, observed/declared bytes and deadline state | Retain bounded typed facts before returning failure. Hash unknown error text; never log response bodies, credentials or key material |
| Reload only a complete export | Bounded gzip decoding to NEW plain JSON; new node `--load-state` | Do not combine with `--init`. Verify exact numeric0/head, expected runtimes/bindings, nonce/balance and genuine NFT parent/creation reads; no fabricated empty history |
| Stop / verify | Only the lab's owned process group | Confirm all owned processes stop and existing service/chain/journal states remain unchanged |

The approved lab-only profile completes recovery; it adds no production setting
or automatic adoption. Both transport and recorder must enforce the same exact
method-specific ceiling. Reject malformed/odd/whitespace hex before decoding,
oversized compressed data, oversized expansion and partial exports atomically.
Read the full bounded response; never prune history, substitute latest state,
invent parent code or reinterpret an older fixture as this new replay.

The privately fetched gzip is12,805,401 bytes and expands to47,369,005 bytes.
Its hash,45 retained headers/44 transactions and39 runtime matches are independently
checked. Full historical storage tries are not independently recomputed. A future
larger workload may still refuse; this explicit fixture budget is not approval to
raise API, keeper, gas, fee, freshness or financial limits.

## Current Ubuntu keeper admission and recovery

| Action | Inputs / short example | Required interpretation |
| --- | --- | --- |
| Check readiness | `python3 -m keeper.ops --config REVIEWED_CONFIG preflight` | No-pending LP1/2/3 requires `lp_routing.state=validated`; code hashes alone do not establish reciprocal bindings |
| Review maintenance | `python3 -m keeper.ops --config REVIEWED_CONFIG review --bucket DECIMAL_BUCKET --simulate` | Use the actual discovered bucket ID. Fresh report/simulation is not an inclusion guarantee or authority to bypass a guard |
| Recover pending | Restart matching writer under the existing fenced same-journal procedure | Recover the saved hash/nonce/calldata/value/fee review first. No new router dependency, automatic resend or journal deletion |
| Observe recovery | Existing health file / `keeper.ops health` | Paid recovery can remain degraded until fresh metadata reads pass. Refresh-only waiting uses normal240s cadence; earlier sample/jitter deadlines retain priority. Real failures/reverts retain backoff |
| Observe a pause | Existing pause and journal/receipt reads | The keeper may submit a guarded `resetObservation(bucket)` to invalidate old confirmation evidence. That moves no principal and is separate from paused LP maintenance; recover this saved transaction normally |
| Save recovery evidence | `python3 -m keeper.ops --config REVIEWED_CONFIG snapshot --output NEW_SNAPSHOT` | Exclusive new output; preserve original state/config/health bytes |
| Verify saved evidence | `python3 -m keeper.ops --config REVIEWED_CONFIG verify-snapshot --input NEW_SNAPSHOT` | Integrity/age/configuration observation; not multi-host fencing or provider approval |
| Adopt source fixes | Matching reviewed keeper AND checker files, original journal/config retained | `monitor.py`/`ops.py` change health source identity, not checkpoint semantic identity. No checkpoint rebuild is implied by these two changes alone |
| Install future staging tools | Explicitly authorized fresh staging install only | Reviewed tar bytes; `--no-same-owner`; regular/nonsymlink UID:GID:nlink0:0:1 before chmod/execution. Refuse foreign ownership; never silently repair an existing host |

## Website ownership paging

Current source9/schema4 and source10/schema5 use compact pages when advertised;
otherwise they select the verified ownership-page endpoint. No contract call, key, signature or new configuration
field is required. Historical schemas1-3 retain the complete ownership endpoint.

| Operator check | Required input / expected result |
| --- | --- |
| Match the consumer | Reviewed source9/V9 or source10/V10 manifest, existing projection configuration hash, actual runtime pins and matching API/history/checkpoint profile |
| Obtain the anchor | Existing GET `/v1/protocol`; use its confirmed block number/hash/time and lifecycle |
| Inspect a page | GET `/v1/wallets/{owner}/nfts/{block}/0`; example owner0x000000000000000000000000000000000000001e/block99 is illustrative only |
| Complete ownership | Offsets0/16/32...; at most16 IDs per page, all contiguous pages; current-profile GETs are one active with starts at least1second apart and matching recomputed full digest;1,000 NFTs require63 pages |
| Handle failed/stale reads | Leave the new inventory unavailable; Refresh starts a new complete read. Do not mix anchors, use the legacy endpoint as fallback, widen age/work limits or invent empty holdings |
| Preserve payout rights | Reads change no ownership, LP shares, royalty eligibility, claim inputs or pending transactions; no transaction is sent |

Per-page canonical provenance and immutable graph proofs remain, with final
anchor revalidation after assembly and the card reads. The inventory and wallet
summary/history use a fixed block; NFT cards retain independently confirmed
latest snapshots. A complete ownership list does not prove that all financial
summaries/history can finish within provider/freshness limits.

Source publication changes no installed API, checkpoint, website release or
service. Keep both public configurations null and the shared signer Anvil-only.
Before a separately authorized rollout, review the matching build/API/history,
actual provider latency and existing [site procedure](SITE_ENVIRONMENTS.md).
Preserve old checkpoint/review/DB bytes; that historical website-only change did not change
backend checkpoint semantic-source identity. Current compact backend adoption
requires the checkpoint rebuild/review/re-pin described above. See [focused evidence](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/ownership-paging-20261121/REVIEW.md).


## Bounded Cast output and uncertain transactions

The [reviewed helper](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/bounded-cast-20261121/REVIEW.md) is automatic in the existing keeper.
It adds no operator contract call or JSON setting.

| Boundary | Rule | Operator response |
| --- | --- | --- |
| Wallet-address startup | Complete decoded address;30-second work deadline | Fix local signer/tool admission; preserve any existing journal |
| Transaction send | Complete response;90-second work deadline | A failed response can still mean a broadcast occurred |
| Raw output |64KiB TOTAL stdout AND stderr, including warnings; exact boundary accepted | Do not trust a valid-looking hash prefix from refused output |
| Overflow/encoding failure | No partial result; owned group terminated, both pipes closed, bounded2-second cleanup | Stop and reconcile original pending intent |
| Timeout | Same original work deadline across reads/EOF/exit wait; sanitized timeout | Never automatically resend, reset nonce or erase pending |
| Successful output | Existing exact address/nonzero-hash and fee/nonce checks remain | Only canonical receipt recovery advances spend/harvest clocks |
| Source identity | Helper is included in both health source maps | Adopt matching keeper/checker code; never edit a saved hash map |

If a send is interrupted or capture fails, retain exact journal/config/nonce,
calldata/value, fee review and any known hash. Use the existing exact-chain/
nonce/hash reconciliation procedure. No output failure proves “transaction not
sent.” Do not repeat a confirmed transaction or replace pending state.

The final observed stop check still prevents a new signer launch, including
stop received during intent publication. Cast runs in a new process session:
terminal Ctrl-C stops future worker jobs, while an active Cast may finish within
its timeout. Use the reviewed systemd unit’s whole-cgroup stop/fencing when
terminating an active worker, then reconcile pending before restart. Neither
process termination nor Ctrl-C guarantees cancellation of an in-flight broadcast.

64KiB bounds captured raw output, not child-process RSS/CPU, kernel spawn/kill
latency or malicious escaped descendants. Existing watchdog/cgroup and trusted
host controls remain required. No output is dumped to disk or logged; failure
messages contain no command, environment or partial output. The work deadline
remains30/90seconds; failure cleanup has a separate at-most2-second userspace wait.

Keep the reviewed64KiB engineering limit. If a future approved Cast release
requires different output handling, review the helper and focused checks before
source adoption; do not raise gas/fee/loss limits or loosen transaction checks.
No installed service, source journal, public signing or website is updated by
this source publication. All NFT rights and contract permissions remain intact.

## Keeper lock and recovery source adoption

The [focused review](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/ubuntu-keeper-20261121/REVIEW.md) changes Python
code only. It does not install or restart a service. Before adopting it, stop
and fence the old writer, retain its exact journal/config/receipt evidence,
review the matching release, then use the existing dry-run/recovery procedure.
The journal schema, pending hash/nonce/spend and financial limits do not change.

For BOTH keeper and indexer `lock_path`:

| Check | Required setup | If rejected |
| --- | --- | --- |
| Direct parent | Real directory owned by the service user or root; no group/other write bits | Review ownership/permissions while writer stopped |
| Existing lock | Regular file owned by that service user; no group/other write bits | Correct the existing inode's permissions; do not delete it |
| Legacy0644 | Accepted unchanged when owner/parent are safe | No migration or chmod is required |
| New lock | Created0600; same persistent inode across restarts | Never replace/unlink to clear contention |
| Symlink/FIFO/device | Rejected before entering the worker | Select a reviewed real regular lock path |
| Host trust | Protect ancestor directories and the service UID; one fenced writer host | Local flock is not multi-host fencing |

These checks happen before keeper/indexer startup work. The open uses no-follow
and nonblocking flags; after flock the named inode must still match. An existing
lock can remain on disk after exit: process death releases the kernel lock.
Use the configured service identity (the supplied unit example uses `zzz`),
not a guessed user. Do not change a live lock path or repair it by removing it.

A zero or malformed signer hash now leaves the original durable **hashless**
intent intact and halts submission. The transaction may have been sent: inspect
its actual chain/nonce/receipt and follow the existing exact-hash reconciliation
procedure. Never erase pending state or resend merely because output was bad.

`keeper.ops review` remains read-only. Profile2 diagnostics capture one positive
quote before simulation and use the same type2/max-fee/zero-tip envelope for
`eth_call`, estimation and cost. Legacy profile1 semantics remain unchanged.
Tracked compound observations are authenticated at the review block; required
clears report blocked, missing proof reports unavailable. The report does not
write resets/acknowledgements, draw jitter, load a signer or authorize execution.

[Current LP fee-flow proof](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/pool-fees-20261121/REVIEW.md) verifies actual
harvested ETH/ZZZ,80/10/5/5+dust and exact current-owner claims on the saved normal
F6 test graph. `Vault.collectFees(bucket,deadline)` remains permissionless under
its existing lifecycle/custody checks; collection sends no money to its caller.
Harvest does not compound or burn. Those5%reserves and any <20raw-unit carry
remain classified. Direct `Rewards.claim(id,token)` pays the current NFT owner;
ETH and fixed ZZZ are existing source-currency capabilities, while the normal
consumer remains ETH-only. A controlled invalid feed does not block these
non-swapping actions; conversion/placement financial guards remain.24M/full25%
harvest and12M/full20% claims/defaults are unchanged. The new state-file restore
is disposable rehearsal tooling, not a production recovery instruction. Actual
routes, consumer/keeper operation, broader workloads and complete fees stay open.

[Historical F6 construction/readback](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/f6-construction-20261120/REVIEW.md)
passes39instances/112bindings plus172defaults and35separate unsealed permission
probes. Use the [exact local procedure](DEPLOYMENT_PREPARATION.md#historical-f6-evidence-and-supplementary-checks).
Before sealing, bootstrap configures; distinct governance has pause/nomination
powers but cannot perform those ordinary configuration writes yet. No sealing or
production approval follows; the controlled graph must not be adopted.

For the next launch decisions use the [Gate A evidence](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/readiness-gate-a-20261120/REVIEW.md).
Current compiler applicability has no confirmed reachable upgrade-requiring issue.
Actual markets and custom OpenSea configuration remain unqualified. Original-request
VRF applies only to mint2. Do not relax guards, admit a candidate or seal based
only on a deployment listing or forward quote. All existing call/role procedures remain.

For launch preparation, use the [acceptance packages](../TODO.md#acceptance-packages).
Record progress in the same Todo and exact approvals in the
[release record](RELEASE_CHECKLIST.md). Each deployment, seal and public
opening requires a separate decision.

**If startup encounters an unreadable, malformed or dangling state/configuration
file:** stop and inspect the original file, permissions and reviewed backups.
Do not delete the journal or create a fresh default to suppress the error.
The generic reader defaults only for a genuinely absent directory entry; it
propagates present-file read failures. Existing live keeper path/Unix lock and
nonce checks remain. Ancestor-directory trust and file replacement races still
require administrator-owned directories. Recover pending hashes before a
separately reviewed source adoption; saved journal schemas are unchanged.

**Website review boundary:** source9/schema4 and source10/schema5 remain unsigned
even on Anvil. Direct construction now enforces the same boundary as the UI;
only the existing schemas1–3 may construct the unchanged local signer. Do not
downgrade a profile to enable signing. Both public configurations remain null.
See the [fresh frozen-bundle procedure](FROZEN_REVIEW_BUNDLE.md) for complete
operator examples and the independently authenticated matching Git checkout.

The [daily reconciliation](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/daily-reconciliation-audit-20261111/REVIEW.md)
updates current task/profile guidance and claim-planning efficiency without
changing callable inputs, permissions or economic rules. Claim planning reuses
only pinned same-block immutable metadata within one request; mutable ownership,
balances and financial controls are not cached. Continue fresh exact simulation
and replan remaining claims after confirmation; no service restart or rollout
is authorized by this documentation.

**Bounded initial keeper simulations:** both initial `eth_call` and
`eth_estimateGas` now carry the loaded `max_gas_limit`; invalid new-work caps
reject before provider work. This limits the requested EVM work, not DNS/socket
stalls or an untrusted provider. Signed gas remains the rounded125% estimate and
must fit the same cap and independent price/transaction/day limits. No automatic
wider retry, signing, fee-policy or pending-journal change is added. Recover saved
pending work first. A source/config update still needs the reviewed stop/reconcile/
dry-run/restart process; no running service was changed. See the
[remaining-findings verification](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/remaining-271-20261111/VERIFICATION.md).

## Review a saved mint transaction offline

Use the existing preparation tool's new current-profile reviewer:

```text
python scripts/prepare-opensea-drop.py review-mint REVIEW_INPUT.json --source-capsule /review/NEW-PoPL --output NEW_REVIEW.json
```

Use the [same assembled source](DEPLOYMENT_PREPARATION.md#fixed-artwork-release-candidate)
for the source profile, embedded proof and checkout review.

`REVIEW_INPUT.json` is a strict normalized offline object, not an assumed OpenSea
API/SDK response. Retain the original platform response separately. Extract the
exact fields below without altering calldata, recipient, payer or payment to
make them match. Unknown/extra fields and unsupported mint/config calls refuse.

| Input | Expected value | Where it comes from |
| --- | --- | --- |
| `schema` | Integer1 | Reviewer format |
| `manifest` | Entire current checked prepared artifact, not a filename | `prepare` then `check` from the same reviewed source |
| `intent.caller`, `intent.minter` | Explicit actual sender and recipient addresses | Reviewed intended mint; they may differ only with an admitted payer |
| `intent.phase` | `team`, `allowlist` or `public` | Reviewed source-profile stage |
| `intent.quantity` | Positive canonical decimal string | Reviewed NFT quantity; batch/wallet/static supply limits still apply |
| `intent.review_timestamp` | Canonical decimal Unix-seconds string | Explicit review-time intent, NOT an authenticated chain time |
| `unsigned_transaction.chain_id` | Canonical decimal string, current chain`4663` | Saved transaction network |
| `unsigned_transaction.from`, `.to` | Exact sender and reviewed SeaDrop | Saved transaction |
| `unsigned_transaction.value` | Exact gross native wei as canonical decimal string | Saved payment; team is zero, paid quantity multiplies reviewed price |
| `unsigned_transaction.data` | Exact saved hexadecimal calldata | Saved transaction; never constructed or rewritten by this command |

The exact object keys are `schema`, `manifest`, `intent`, `unsigned_transaction`;
`intent` and `unsigned_transaction` have only their fields listed above. Decimal
strings are intentionally distinct from wallet JSON-RPC hexadecimal quantities.
Normalize representations explicitly and retain the original source response.
The command supports canonical `mintPublic` and Merkle `mintAllowList` only.
It rejects `mintSigned`, `multiConfigure`, wrong destinations, extra ABI tails,
proof/term changes and unreviewed payers. A future standard signed-drop profile
needs a separately reviewed implementation; this reviewer does not add one.

A match retains the supplied transaction and yields an audit hash, **not approval
to submit**. Live counters/configuration, current time, runtime, authority,
funding, simulation, gas/complete fees and OpenSea acceptance remain unverified.
Nonce/type/gas fields are outside this normalized intent check and require a
separate complete wallet review. There is no RPC, signer, automatic queue or
calldata generation. Public signing stays disabled.

Existing artifacts pin the preparation module's own bytes. Preserve old artifacts
and original requests; after source changes explicitly rebuild/review using the
new source profile. Never edit an old hash or relabel it to bypass `check`.
Output publication is exclusive; an existing output is never overwritten.
See [verified finite scope](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/readiness-advance-20261120/REVIEW.md).

## Qualify actual markets before configuring routes

Final production-pool selection is deferred by the operator (20November2026).
Keep the old integration target unchanged; do not treat it or a discovery lead
as an approved launch pool. Choose and qualify the real pool before configuration.

Use the [20November expanded review](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/market-route-qualification-20261120/REVIEW.md).
No tested destination/reference/conversion combination is approved. Selected
activeL0 and incompatible larger-market spot remain actual launch blockers.

| Operator decision | Required evidence | Do not substitute |
| --- | --- | --- |
| Keep selected pool or select a reviewed native replacement | Sustainable external two-way depth, market-consistent spot, complete PoolKey/runtime/control review | Highest raw L or a liquidity label |
| Approve a conversion route | Full input/output, independent valuation,1% gross cap, separate additional-loss and caller floors | Low fee alone or forward-only quotes |
| Select two valuation paths | Defensible ZZZ independence plus fresh ETH publication, controls/ages/funding/recovery | Two ETH proxies over one aggregator or ZZZ pool |
| Use WETH/v3 or a hook | Separate supported adapter/profile and upstream-control review | Entering an unsupported pool address |
| Declare complete operation ready | Current Entry/Vault/converter simulation,97% marginal LP, post-state/depth, padded gas and complete fees | Arbitrary-$50 quote or quoter gas |

The three newly discovered v3 pool addresses are recorded in the review; they
are not values to paste into the current native-v4 configuration. Core fee0 on
the discovered hooked pool is not proof that swaps cost0. Keep unknown ages,
minimum depths, review hashes and routes blocked. No pool selection, liquidity
funding, source admission, service restart or signing is performed by this review.

## Review capacity before admitting more royalty currencies

The [controlled maximum-state record](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/maximum-workload-20261119/REVIEW.md)
checks1,000 NFTs, a main/residual and64 ERC20 royalties PLUS ETH. That is65 assets,
not64 total. Governance capacity admission alone does not approve operating gas.
Read `Royalty.assetCapacity()` and `Royalty.assetCount()` and review the actual
currencies before using the existing NFT capacity-increase procedure.

Keep legacy12M defaults, selected contribution32M/full20%, keeper/manual24M/full25%,
50,000 activation balance reads and1M isolated sync unchanged. Original F6
measured11/12 within32M; its opening-ZZZ refusal27,142,801/32,571,362 remains
historical. NEW bitmap/payload7 fixes that exact cold case:25,588,224 estimate,
30,705,869 full20% padded, margin1,294,131. Both paddedcall and financialtrace
pass. This is one controlled source-specific case, not every currency/order or
provider approval. Use NEW matching pins; do not skip currencies, adopt old
packages or discard headroom. [Current Q03 scope](https://github.com/ABEF/AAA/blob/ed636580b72875d9f69d8d3cf1ec5d71b553fc2e/reports/CURRENT_REVIEW.md#q03-activation-bitmap-follow-through).

The separate real-Access/Registry four-case extension reaches worst27,622,400
fully padded/32M; it does not replace those original fixture results or qualify
every currency/order/failure combination. [Exact scope](https://github.com/ABEF/AAA/blob/ed636580b72875d9f69d8d3cf1ec5d71b553fc2e/reports/CURRENT_REVIEW.md#q03-real-contract-composition-follow-through).
Worst tested padded executable maintenance is18,911,824; three deliberate
rejections are protection checks, not executable gas passes.

A zero compound reserve after activation/growth can be legitimate: the existing
checkpoint moves designated compound to attributed Vault idle. Reconcile BOTH
physical LP legs plus idle and remaining compound; never count it twice or treat
an empty reserve alone as lost money. Normal reinvestment/guarded consolidation
and the keeper's in-range policy remain the documented controls.

These are source-pinned synthetic-market measurements, not production settings.
They do not adopt capacity64, an RPC, fee budget, route or running configuration.
No restart is required for this test/documentation publication. A later actual
consumer/configuration adoption still uses stop/reconcile saved pending work,
exact source/runtime review, fresh estimates/complete fees, dry run and the
existing controlled restart procedure. Preserve all original journals/checkpoints.

## Use a price-reference pool for swaps

Fresh execution-price1/LP-routing3 supports this explicitly. A reviewed external
ETH/ZZZ reference may also be an execution venue; it remains separate from the
same-core PoPL principal destination. Original two-source bounds price the whole
operation, while exact quoted output/full state and live source checks validate
the swap and later callbacks. Public Oracle reads stay live. No financial cap,
authority or default gas budget changes.

The [current manual reference-swap fix](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/manual-reference-swap-fix-20261115/REVIEW.md)
extends that proof to paused forced C/D retaining bit2 or4, before their first
fingerprint/harvest/unwind. Manager proves the exact supplied swap; it does not
select a replacement venue or change its amount/floors. Masks0/8 introduce no
Oracle-health read; eligibility/confirmation bits1/16 retain their own Active-LP
requirements. Same function/request schemas and capability numbers do not mean
the same runtime: use freshly reviewed matching source/runtime/consumer pins
before any separately authorized future adoption, never relabel old profiles.

After the fixed Manager/Math graph and both ZZZ feeds are reviewed/bound, governance
calls `Oracle.setExecutionSource(reader,true,expectedCodeHash,reviewHash)` for each
approved composite source. Read `executionSourcePolicies(reader)` and
`executionSourceRevision()` to verify it. Disabling uses the same function with
`false`; it does not query the failed reader or waive price validity. Do not call
`beginExecution`, `beforeSwap` or other module-only controls from your wallet.

Adopt matching exact runtimes and explicit `execution_price_version:1`,
`lp_routing_version:3` in the inventory, read/activation, keeper and unsigned
website configurations. The current production template is unconfigured; its
prior LP2 form is preserved separately. Stop affected scheduling, recover pending
hashes and preserve journals before controlled adoption. New keeper journal
identity must match; never relabel an old journal or restart a running service
from this documentation alone. Reprepare reviews after source/policy rotation.

Run complete confirmed-state simulations with the actual route, contribution
and callback graph. Current source agreement3%, total contributions3%, conversion1%,
maintenance3%, additional execution1% and gas separation remain. A correct
reference swap can still fail these limits, or the gas budget, at actual depth.
The12M default stays; optional policy2 requires a separately reviewed confirmed-
block gas bound, full20% headroom and fee ceiling. Claims and holdings do not
depend on a newly live execution context. Source publication changes no signer,
public configuration, website or operating service.
[Exact design, inputs and failure boundaries](REFERENCE_SWAP_EXECUTION.md).

The local [mint2/V10 website consumer](SOURCE10_WEBSITE_PROFILE.md) now implements explicit
website schema5/source10 over accounting7, with33 browser runtime pins and
unsigned holdings, contribution and claim/history reviews. Source9/schema4/V9
retains its original profile and evidence. Direct mint preparation is disabled
for mint2; OpenSea eligibility is unverified. Both public configurations stay
null, source10 never constructs the unchanged shared signer (even on Anvil),
and served current3 poplint/popldemo, services, journals and existing Anvil8902
are unchanged. [Verification](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/v10-website-20261109/REVIEW.md) is synthetic backend/browser compatibility,
not actual market/provider/VRF/OpenSea/wallet/hosting or independent acceptance.


Management procedures for the **undeployed candidate; production NOT APPROVED**.
The [sole Todo](../TODO.md) owns remaining work; the [release approval record](RELEASE_CHECKLIST.md)
records one frozen release. A procedure, local pass or GitHub publication does
not authorize public transactions, deployment, sealing or a service restart.

**Keep this manual current.** Changes to operator-facing functions, permissions,
defaults, parameters, lifecycles, services or failures must update the affected
procedure in the same change, or explain why there is no operator impact. Keep
[features/evidence](../TODO.md#tasks-by-area) and the [Todo procedure](TODO_WORKFLOW.md)
aligned. This is a review obligation, not automatic synchronization.

## One operator and governance wallet

You are the project's single human operator and control its governance wallet.
Governance actions in this manual are actions you authorize from that wallet;
they do not require a separate operator, committee or second project manager.
The contracts have no additional "operator" role. The keeper is your automated
service, using a limited keeper key rather than loading the governance key onto
the server. You can also control the guardian/deployment/treasury accounts;
their permissions and rotation procedures remain distinct.

The governance wallet can be a directly controlled account or a compatible
single-owner Safe. Production wallet addresses/type remain unselected. For a
Safe, use its own signing flow so the Safe is the target caller; for a direct
account, that account itself submits the call. See [governance](GOVERNANCE.md).

Keeper `Vault.rebalance`, `Compounder.compound` and `Buyback.execute` require
the original keeper to remain authorized and the protocol unpaused through
completion, including after external callbacks. A failed completion reverts
the operation and the callback's state changes together. This is not a way to
interrupt another transaction: send normal pause/revocation from the appropriate
guardian/governance wallet, preserve any pending hash, then reconcile its receipt
and gas. It adds no withdrawal power or economic-parameter change. See the
[scoped review](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/manipulation-hardening-20261027/REVIEW.md).

For the complete permission map, see [who can call each class of function](ACCESS_PERMISSIONS.md).
Holder reward claims stay owner-controlled. Fresh custody5 restricts terminal
principal allocation and direct distribution to your governance wallet, which
pays each batch's gas. Keep keeper principal_distribution disabled; do not put
the governance key on its server. Old custody4 jobs/journals remain historical.

## Pool, positions and pause: what each control means

The main LP and optional one-sided residual are **two positions in the same
ETH/ZZZ pool**, not two independently pausable Uniswap pools. A residual can
become mixed as price moves; its current actual tokens always remain accounted.

- **Change policy:** `PortfolioPolicy.setMode(pool,false,reviewHash)` stops future
  residual creation and requests a guarded merge. It does not immediately close
  either position. No global pause is needed for this setter or the later normal
  unpaused rebalance. Read `enabled(pool)` first; same-value calls revert.
- **Close only the residual:** governance uses the paused `Migration.closeResidual`
  workflow. The main stays deployed, with unchanged ticks/liquidity. Its actual
  in-range Uniswap trading fees continue; residual proceeds become attributed
  Vault idle. This operation neither puts those proceeds into the main nor pays
  them to a wallet. Later guarded deployment is a separate operation.
- **Reinvest residual without closing main:** paused governance calls
  `Migration.consolidateResidual(request,forced)`. It closes only the residual,
  reinvests attributed idle into the same main and atomically applies mode OFF.
  [Exact inputs and recovery](#same-main-residual-consolidation).
- **PoPL global pause:** `Access.setPaused(true)` temporarily blocks ordinary
  PoPL live mint/contribution/harvest/maintenance work. It does not pause the
  external Uniswap pool, remove either LP or erase fees. Funded claims and NFT
  transfers retain their separate lifecycle permissions.
- **Unpause:** current governance calls `Access.setPaused(false)`. It does not
  change residual mode, restore stopped pool/asset/route flags, resume a parked
  bucket, cancel preparation or reopen terminal holder exit. Restore only the
  particular controls actually intended after fresh validation.
- **Stop all our deployed LP:** parking closes both actual positions into the
  Vault, preserving share ownership. Unpause alone does not redeploy them;
  `Migration.resume` does that under fresh deployment guards. External traders
  may still use other liquidity in the permissionless pool.

Keep the existing main: **pause → reviewed consolidateResidual → inspect → unpause**.
To replace the main at the next ordinary adjustment: **set mode false → wait for
eligible successful rebalance → verify one active main**. Immediate full replacement is:
**set mode false → pause → reviewed full emergency replacement → inspect → unpause**.
There is no holder-facing principal withdrawal in either sequence.

Governance same-pair `Migration.moveFunds` and parked `Migration.resume` are
separate live custody operations. They can also mint a residual under destination
mode ON. They retain financial/route/deployment guards but do not use ordinary
keeper cooldown, sampled confirmation or service jitter. Do not automate them as
a keeper shortcut. Before resume, re-read the destination mode: parking/unpause
does not promise that only one position will be reopened.

## Reconcile principal and reward rounding

For each NFT, value its shares of the actual main+residual holdings plus
attributed idle/designated compound. Sum each token amount before applying
its USD price; independently rounded subtotals may differ by a raw USD unit.
Never add liquidity units from different ranges or use historical deposits
as current LP value. Both legs remain counted while mode-off awaits merge.

Fresh7 LP rewards use separate whole-unit individual and collective books. Every allocated raw unit is assigned; rounding phase is not money or a sweepable reserve. Historical6 LP fractions must keep their original reader/runtime identity. Royalties use their separate exact rarity tickets. Do not mix currencies or principal/compound/buyback backing into holder claims. See [exact LP rules](EXACT_LP_ALLOCATION.md).

## Find the right procedure

Use [current profile identities](POSITION_V7.md) and [consolidated findings](../TODO.md#open-findings)
when an older report conflicts with a procedure. Source publication does not
upgrade old services/sites or make an offline reviewHash a simulated transaction.

Production minting is intended for OpenSea; the website Mint page is a demo.
Qualify the exact mint product, chain, contract integration and collection URL
before sealing, following [mint integration qualification](OPENSEA_MINT.md#v12-checkout-decision).
The [V12 mint pause](#fixed-artwork-at-mint) applies to external mint callers.
Only historical mint2 has a separate reveal process.

For full-wallet earnings and collection holder allocations, use the existing
reviewed read API with [current-holdings totals](EARNINGS_HISTORY.md#current-holdings-totals).
Match API/frontend versions, verify a complete same-block inventory, and retain
unavailable states on missing chunks/prices. No authority or transaction is added;
stop/rollback these reports through the read-service profile, not a chain reset.

| I want to... | Procedure |
| --- | --- |
| View the confirmed collection, LP totals, and recover failed reads | [Confirmed collection data](COLLECTION_READS.md) |
| Change +/-50% LP range to +/-20%, trigger, cooldown or execution settings | [Range and strategy](#range-and-strategy) |
| Enable/disable ETH or fixed ZZZ, or change an approved route | [Activation assets and routes](#activation-assets-and-routes) |
| Stop minting independently | [Mint-only pause](#mint-and-metadata) |
| Stop new LP entering a pool, stop maintenance, or open another pool | [Pool admission and retirement](#pool-admission-and-retirement) |
| Enable/disable a residual, close only it, or force consolidation into one main | [Portfolio management controls and recovery procedure](#portfolio-management-controls) |
| Stop everything possible, recover and restart safely | [Stop controls](#stop-controls) and [incident recovery](#incident-recovery) |
| Move existing LP, close it temporarily, or change chains | [Custody and LP migration](#custody-and-lp-migration) |
| Change prices, sequencer checks or wrapper policy | [Dependencies and pricing](#dependencies-and-pricing) |
| Collect LP fees, compound, burn or process royalties | [Revenue operations](#revenue-operations) |
| Change the automatic fee-harvest interval | [Standalone harvesting schedule](#change-the-standalone-harvesting-interval) |
| Inspect LP job waits, known blockers and simulation without changing state | [Read-only operation review](KEEPER_COORDINATION.md#read-only-operation-review) |
| Resolve pending artwork reveals or replace all contracts; recover failed holder-file/CLI input | [Mint and metadata](#mint-and-metadata), [whole-collection replacement](#whole-collection-replacement) |
| Change managers/keys, replace a server, update software or contain stalled RPC | [Authorities](#authorities), [services](#services-and-server-recovery) |
| Use a browser wallet locally, recover pending transactions or inspect exact approvals | [Browser-wallet signing and recovery](BROWSER_WALLET.md) |
| Run the current selected-pool read-only fork harness | [Development and fork qualification](DEVELOPMENT.md#fork-and-operating-qualification) |
| Publish poplint without changing the demo | [Demo/integration environment map](SITE_ENVIRONMENTS.md) |
| Configure reviewed API holdings; rehearse wallet sends on local Anvil only | [Reviewed website API profile](DEPLOYMENT_WEBSITE.md) |
| Prepare park/resume/residual close or each holder-return step without signing | [Typed custody and terminal management](MANUAL_LP_PREPARATION.md#custody-and-terminal-management-selections) |
| Diagnose a refused manual LP review or uncertain output file | [Manual LP failure stages and causes](MANUAL_LP_PREPARATION.md#manual-lp-failure-diagnostics) |
| Prepare paused Parked emergency recovery with explicit safeguard bypasses | [Parked D selection and inputs](MANUAL_LP_PREPARATION.md#parked-emergency-recovery-explicit-schema2) |
| Prepare a reviewHash and exact ordered explorer inputs without signing | [Offline review preparation](#prepare-and-check-an-offline-reviewhash) |
| Find every read/write, caller and example input | [Complete short call tables](#operator-call-tables) |
| Know what cannot be changed after sealing | [Fixed boundaries](#fixed-boundaries) |

## Prepare custody and holder-return operations

Use the [seven-action preparer](MANUAL_LP_PREPARATION.md#custody-and-terminal-management-selections)
to fetch exact inputs/hashes and simulate one unsigned governance operation:
park, resume, close only the residual, start collective exit, close one exit
bucket, allocate or distribute principal. It supports current accounting7/
custody5 direct empty-code governance wallets only; contract/delegated-wallet
envelopes remain manual Explorer/Safe work. It changes no contract authority.

```text
python scripts/prepare-operator-management.py --fixed-artwork-source /review/NEW-PoPL --read-config READ_CONFIG.json --policy MANUAL_POLICY.json --selection SELECTED_ACTION.json --output NEW_REVIEW.json
```

The complete [input table and JSON example](MANUAL_LP_PREPARATION.md#prepare-one-management-action)
distinguish raw ETH/ZZZ floors, new-L minimum, exact NFT IDs and ordinal count.
You choose them; the tool never guesses floors, routes or force. Park and raw
residual close stay paused and leave attributed idle; only park permits draining
during preparation. Resume requires unpaused Parked state and retains normal
financial/deployment guards. Closing the residual is not consolidation into main.
Schema1 B/C/D remains Active-only. The separate [schema2 Parked D preparation](MANUAL_LP_PREPARATION.md#parked-emergency-recovery-explicit-schema2)
uses the same `scripts/prepare-manual-lp.py` command with `schema:2`, `action:"D"`
and `expected_position_status:"parked"`, plus all original explicit selection
fields. You select new ticks, exact optional swap, positive new-L/output floors,
deadline and retained checks. Bits1/16 require Active LP and are rejected for
Parked; bits2/4/8 remain independently selectable, with USD still required by4.
Nothing silently clears a safeguard. Review the artifact's bypass disclosure,
funding and both simulations before separate governance signing. Only attributed
idle/designated compound are redeployed in the current pool into one new main;
shares and earned rewards stay. Recovery remains paused; verify the actual
receipt/post-state, reconcile pending work, then separately unpause. No holder
or keeper permission is added, and no service restart or live setting is applied
by preparation. The earlier [source verification](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/parked-recovery-preparation-20261115/REVIEW.md)
retains its injected-RPC scope; the [actual local rehearsal](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/manual-recovery-rehearsal-20261115/REVIEW.md)
at `da24f65` adds CLI and receipt evidence for that baseline. The
[current manual reference-swap record](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/manual-reference-swap-fix-20261115/REVIEW.md)
separately owns the changed source's results. Target-provider, complete-fee and
contract-wallet acceptance remain open.

The seven management actions, manual B/C/D and Parked D preserve exact calldata
and **frozen transaction gas**, called at both review snapshots. Use the returned
`transaction.gas` / `network_gas.transaction_gas`; per-anchor `padded_gas` is the
required minimum, not permission to lower the frozen limit. A later requirement
above that limit rejects with `frozen_gas_insufficient`; a lower estimate cannot
understate the reviewed maximum fee or funding. Full25% headroom remains.
Their [failure diagnostics](MANUAL_LP_PREPARATION.md#manual-lp-failure-diagnostics)
now show the failing stage and known local cause, including authority/lifecycle,
geometry, stale custody, original gas/fee limits, funding and expiry. Unexplained
RPC/revert errors stay unavailable. No guard, budget or route changes on failure.
`existing_output_preserved` protects existing files/symlinks;
`artifact_publication_uncertain` means inspect any complete review before another
attempt. The preparer sends nothing and never repeats a wallet transaction. Distribution uses the reviewed block-bounded gas budget and may pay
only a subset: simulated counts do not identify a paid prefix. Inspect actual
receipts/ledgers, then prepare the next explicit batch. No tool submits, pauses,
unpauses, manages pending nonces or starts a future action automatically. The
artifact expiry is not a contract deadline on begin/allocation/distribution;
actual cursor/beneficiary are determined at inclusion. Readiness remains false.
See [verification](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/operator-management-20261109/REVIEW.md).

The earlier F6 build uses `factory_payload_version:6` and [payload6 pins](FACTORY_CODE_STORAGE.md). Fixed-artwork V12 requires the bitmap factory payload **7** and `ROYALTY_ALLOCATION_VERSION()==2`. Verify constructor bytes, runtime pins and separate source identity before setup. Allocation version alone cannot identify storage. Never reuse an earlier private storage image, config or journal.

## Whole-project workload review and large-wallet reads

Use the [workload map](WORKLOAD_COVERAGE.md) before treating a passing gas or
function inventory as full workflow qualification. It includes role/lifecycle,
market, size, time, input, failure and interleaving obligations across all current
contracts, internal code and services. A scenario class is not automatically a
passed test; use the linked exact source/assertion evidence.

| Operation | Inputs / example | Effect |
| --- | --- | --- |
| Check source/function map | `python scripts/build-workload-inventory.py --check reports/whole-workload-review-20261119/FUNCTION_INVENTORY.json` | Offline drift check only. |
| Read large-wallet ownership | `GET /v1/wallets/OWNER/nfts/BLOCK/0`, then16/32... at the same block | Up to16 verified IDs. |
| Complete an inventory | Match block/config/owner/digest/count; verify every contiguous page and full-precision IDs | No partial completeness claim. |
| Adopt changed API source | Preserve old checkpoint/review/raw DBs; explicitly rebuild/review/re-pin; authorize matching consumer rollout separately | No automatic migration. |

The legacy complete wallet endpoint remains complete-or-failed. The new paged
endpoint needs explicit consumer support. Neither a last page nor successful
source publication installs it into a running website/service. See the
[exact paging protocol](FRONTEND_API.md#verified-wallet-inventory-pages).

Fresh pre-seal reviews require the **reviewed configured contribution budget**
with full20% headroom; there is no separate hardcoded20M operating requirement.
This diagnostic wording changes no configured limit or unknown/false readiness.

Normal25-second/1024-call/2048-post work limits and1MiB worker output remain;
no gas/fee/safeguard/role or financial right is changed.

## Unsigned activation gas settings

Default activation policy1 remains12M. For a separately reviewed provider and
consumer, activation configuration `schema:2` adds
`fee_policy.max_gas_limit` (decimal string21k–64M) and
`fee_policy.max_network_fee_wei`; retain the reviewed complete-fee flag, review
hash and gas-price ceiling. The operator-selected contribution ceiling is
`"32000000"` gas; complete network fees and their separate ETH ceiling still need
review. No fee approval is supplied by this gas selection.

Pin the resulting activation configuration hash in a matching source9/V9 or source10/V10 manifest,
set `activation_policy_schema:2` and `limits.gas` EXACTLY equal to the backend's
configured `fee_policy.max_gas_limit`. A smaller effective confirmed-block cap
remains binding; it does not change that configuration equality. Both
simulations, the final estimate and independent consumer checks use the same
confirmed-block cap and require full20% headroom. Claim policy1 still caps12M.
Do not widen budgets automatically after failure. Reconcile saved operations,
review/pin the new immutable build/configuration, dry-run, then separately
authorize any service/site release; preserve journals. Contract sealing and
financial caps are unchanged. Revert by restoring the earlier reviewed config /
consumer artifact, never by rewriting pending operations. Source9 stays unsigned.
See [configuration](ACTIVATION_PREPARATION.md) and
[actual rehearsal/market limits](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/source9-actual-entry-20261109/REVIEW.md).

<a id="gas-profiles-20m-24m"></a>
<a id="contribution-gas32"></a>

### Selected32M contribution and24M maintenance profiles

The [latest reconciliation](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/seven-report-consolidation-20261119/REVIEW.md)
separates current settings from historical gas measurements and retains every
original finding ID. It introduces no new contract call, permission or restart.

The operator selected32M for activation/growth on19November. Use the
[new non-live overlay](../config/activation-gas-32m.candidate.json), not a patched
historical report template. Full20% padding remains: estimate26,666,666 fits;
26,666,667 refuses. The [review](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/contribution-gas32-20261119/REVIEW.md)
records new software checks and retains the earlier20M EVM measurements below.

Freshly verify Robinhood transaction/block execution limits and provider capacity
before adoption. The last observed execution limit was32M on13November; a fresh
read is unavailable. Nitro header gasLimit2^50 is synthetic. The API header clamp
does not check the separate transaction execution parameter, so that review is a
required operating prerequisite. Complete data-posting fees remain separate;
32M is a padded ceiling, not permission for32M raw work plus20%. Unknown
limits/fees keep adoption blocked; do not infer capacity from the header.

The historical [launch16 review](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/launch-workload-20261117/REVIEW.md) demonstrates why a passing20M body call is insufficient: its fresh estimate plus full20% can still exceed20M. Its pending/initial-allocation refusals retain that source scope. The current controlled13-case workload fits20M with full20%; it does not qualify every currency or state. Capacity16 means16 ERC20s plus ETH **if admitted**, not an automatic launch list or gas approval. Growth normally does not repeat royalty activation. Keep the exact preparation/estimate and margins; never widen a cap or mislabel an opaque refusal as a bad token.

Before admitting currencies, read `RoyaltyRewards.assetCount()`, every `assets(index)`, `assetCapacity()`, `ROYALTY_ALLOCATION_VERSION()` and `ProtocolPolicy.royaltyBalanceGas()`/`royaltySyncGas()`/`gasPolicy()`/`gasFingerprint()`. Qualify cold empty, pending/first-opening, rotated-allocation and failed-read workloads. Some rare royalty states are materially more expensive; component gas cannot be added to or substituted for a complete operation estimate. The new unsigned pre-seal rows record these reads only and remain unverified.

The historical [Q03 near-capacity review](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/q03-activation-gas-20261117/REVIEW.md) measures the complete Entry flow after999 real activations, fixed600/300/100 mint quotas and16 admitted ERC20 currencies plus ETH. It separates unsynchronized opening/rotated receipts, one full-budget currency fault, already-synchronized states and ETH/ZZZ growth. A passed component check is not20M approval: require the exact estimate plus full20% and successful padded call. The1M per-currency allowance and12M default remain unchanged; its20M measurement policy stays historical.

Historical payload4 cold Q03 estimates plus full20%: healthy pre-synced activation19,484,950/20M; one faulty currency19,877,529/20M; ETH growth14,963,820/20M; ZZZ growth15,864,753/20M. Four unsynchronised near-capacity cases refuse20M. These controlled results are not actual target-fee approval. Fresh tiny receipts can restore costly allocation work between sync and inclusion; the narrowest measured margin is122,471gas. Keep the fresh exact simulation and full margin.

#### Bounded royalty reads and exact rounds

Current [Factory6/allocation2 review](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/activation-final-six-20261118/REVIEW.md) preserves constant-size complete rounds and cursor updates. Enrollment stays append-only and bounded to1,000 boundaries per currency. The newer source-current bitmap/payload7 searches at most four direct words and keeps each exact uint256 birth coefficient; the former ten-step array search belongs to frozen payload6. Private round coefficients use223 compact bits with a full256-bit spill; count, weight and cursor use16-bit fields, proven within1,000 NFTs/3,000 tickets. These are storage encodings, not smaller monetary domains. No receipt queue or mandatory pre-sync worker is added. Failed reads protect the earlier cohort before waiting activations join. Original currencies, one-hour opening and recovery permissions remain.

Historical C08 qualification produced13 scenarios from one1,000-NFT method. At that source all actual20M calls/financial checks passed, but only5 fit full20% and8 activations were refused. Its estimates and outcomes remain in the [original scenario record](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/royalty-rounds-20261118/FINAL_FULL_FLOW_REVIEW.md); they are not the later Factory6 or bitmap/payload7 results. Prepare every exact transaction; capacity16 and a configured50k read ceiling are not universal activation gas approval.

| Action | Exact inputs / reads | Verify |
| --- | --- | --- |
| Inspect read allowance | `ProtocolPolicy.royaltyBalanceGas()` | Fresh default50,000gas; activation-only ERC20 read |
| Inspect complete allowance | `royaltySyncGas()`, `gasPolicy()`, `gasFingerprint()` | Original1M default/four-word tuple/revision |
| Change read allowance | Governance `setRoyaltyBalanceGas(50000, REVIEW_HASH)` | Nonzero32-byte review;10,000-1,000,000gas; increments existing gas revision |
| Review fresh consumer | Explicit payload7 and `royalty_read_policy` observation | New exact source/runtime/data pins; same block, actual cap/revision; no implicit adoption |

Only the activation token `balanceOf` STATICCALL is capped. It copies one word and accepts ABI-compatible trailing data. A fully funded broken/expensive read defers its own new enrollment; it does not discard backing or grant newcomers earlier receipts. The complete-sync maximum stays1M. Funding is proved for the complete frame or independently for the configured read plus120k; other failed partial frames revert activation. Token revert bytes cannot forge the ledger's exact unavailable signal. Ordinary sync/claims/canonical balance reads keep their existing paths. A high maximum need not be entirely forwarded inside the complete frame; cheap reads still work. Raising limits/currency capacity requires cold healthy/faulted requalification, fresh exact estimate plus20% within the selected32M ceiling and separate fee review. Do not auto-change defaults or saved reviews.

Optional unsigned pre-seal input: `royalty_balance_policy:{"balanceGas":"50000","reviewHash":"REVIEW_HASH"}`. Use a real nonzero bytes32 review hash. Unknown inputs remain blocked/null calldata; omission requests no write. It supplies no signature, configuration, seal or live approval.

#### Activation gas reduction and fresh runtime pins

The historical [activation-final-six source review](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/activation-final-six-20261118/REVIEW.md) keeps public selectors, input types, monetary domains, permissions and economic checks. Pricing Basis, captured marks and asset list now share Oracle's transaction-only scope; each completed operation explicitly clears them. No manual clearing, pre-sync or extra holder transaction is required. LP carry uses MAX128 as the compact-low sentinel: values below it stay packed; MAX128 and larger values use the exact full-width spill. Operators never clamp, reset or choose this encoding. CanonicalV10 rows/checkpoints retain logical uint128 high/uint256 low, pending balances and exact LP-allocation1 semantics. For that frozen profile use its exact Factory6/source/runtime pins; the newer bitmap profile needs payload7. Never hot-copy older private slots or relabel deployments, journals or evidence.

| Operator concern | Required action | Unchanged rule |
| --- | --- | --- |
| Activate or grow | Prepare exact current Entry calldata and fresh padded simulation |Selected32M with full20%; qualify provider/fees before adoption |
| Existing LP/royalty rights | Continue normal current-owner claim/maintenance procedures | No earnings reset, currency change or reduced entitlement |
| Canonical replacement | Use authenticated logical rows, exact backing and complete reviewed handoff | Never copy raw packed carry slots between builds |
| Upgrade local consumers | Review matching runtime/source identities and preserved history before adoption | No automatic DB/journal or live-site rewrite |
| Failed gas review | Retain the explicit refusal and investigate that exact workload | No cap/headroom/default increase |

The Oracle retains its canonical49-word transient format and every live source/control/mutable-boundary proof. Quote and hash codecs preserve exact bytes; the optional v4 feed keeps prices, ticks, fees, liquidity, source age and pins. All13 original F6 cold calls and financial checks pass20M with full20% headroom, closing the6 earlier tested refusals. Worst estimate16,460,899 pads to19,753,079. This is one affected1,000-NFT method with16 controlled ERC20 currencies plus ETH and one physical main LP, not13 new methods or universal maximum-state qualification. Real markets, providers/complete fees,64-currency/LP2 workloads, operations and independent approval remain open. These measurements retain their20M/full20% scope; the selected profile is now32M/full20%. The12M default,50k balance reads,1M sync and120k fallback funding proof remain unchanged. See the [current source and complete qualification](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/activation-final-six-20261118/REVIEW.md); the [earlier Factory5 report](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/activation-gas-20261118/REVIEW.md) retains its original scope.

#### Source-current bitmap enrollment and unsigned preparation

Use the reviewed build ID `activation-bitmap-20261202` with explicit INTEGER
`factory_payload_version:7` in a separately reviewed NEW consumer configuration.
`CODE_STORAGE_VERSION()` stays2; allocation stays2, settlement4 and reporting5.
These are not interchangeable byte identities. Never change an existing
payload6 configuration, journal, checkpoint or evidence label to7 in place.

For this earlier bitmap build, retain the mint2 planner profile. For V12 use
the [assembled source](#fixed-artwork-at-mint). The plans remain unsigned.
Unknown authorities, feeds, venues, artwork, OpenSea terms, mint2-only VRF,
fees and other required inputs stay blocked. A null template is not calldata or
an approval. The existing gas candidate file still records its original F6
scope; the numerical choice remains32M/full20%, not a changed12M default.

No operator call, token amount/decimal, review hash or holder action changes.
The bitmap removes the enrollment-array length write and reduces word-boundary
writes; presence bits distinguish a real zero-round birth from no enrollment.
Full uint256 coefficients, old-cohort-first receipts, currency-fault isolation,
one-hour opening and each original-currency payout remain. Raw F6 array storage
cannot be hot-copied; use the authenticated logical canonical procedure when
applicable. New source pins require a NEW reviewed runtime/catalogue/checkpoint
and separate service adoption, never reuse of an old R11 package.

Keep each fresh estimate, full20% padding, successful padded simulation and fee
review. This optimisation is not universal gas qualification; sparse outage
cohorts can cross bitmap-word boundaries differently. Check the
[gas evidence](../TODO.md#evidence-by-release) and [pending workloads](../TODO.md#p06).

#### Real Access/Registry contribution admission

Keep the simplified-control gas fixture separate from the
[real-contract composition](https://github.com/ABEF/AAA/blob/ed636580b72875d9f69d8d3cf1ec5d71b553fc2e/reports/CURRENT_REVIEW.md#q03-real-contract-composition-follow-through).

Four cold ETH/ZZZ activation/growth cases now pass on the real39-instance graph,
with1,000 minted NFTs,64 slow ERC20 royalty currencies plus ETH and two LP legs.
Worst estimate23,018,666 becomes27,622,400 after the complete20% padding. This is
finite fixture evidence; request a fresh exact estimate and fee review for each
actual operation. Legacy defaults and authority do not change. Growth in ZZZ
requires12,288,689 padded gas here, above the historical12M default.
Review only its final admitted case rows, with their exact source, currency,
LP and pricing scope. A39-instance construction or a configured capacity64 is
not itself a passed maximum activation/growth transaction.

For each real contribution, obtain fresh source bounds/decimals and the exact
Entry policy fingerprint, then estimate and simulate the exact calldata/value
with full20% padding within the selected32M ceiling. ZZZ approval covers only
that exact source amount and is checked separately; ETH needs no token approval.
If the exact approval is already confirmed, verify and reuse it; do not clear
or repeat it because a diagnostic read failed. Resolve the saved transaction
and actual allowance before preparing another transaction.
Recalculate the token amount after a market or feed change instead of assuming
ZZZ equals a fixed dollar value. A stale input or failed floor requires a fresh
review, never fewer guards or a smaller padding percentage.

When a swap uses the LP's own pool, residual token amounts can reprice while
its position ID, range, liquidity and Vault custody stay unchanged. Reconcile
both physical legs using the actual final price and include their value in NAV;
do not treat unchanged token quantities as the custody invariant. Preserve the
incumbents' compound/idle and entry-swap fees before issuing net-NAV shares.

These are verification instructions, not site/service/profile adoption. No
operator call, permission, default, signing capability or restart changes here.

#### Royalty-currency outage and recovery

The [source-specific fault and aged-state qualification](https://github.com/ABEF/AAA/blob/ed636580b72875d9f69d8d3cf1ec5d71b553fc2e/reports/CURRENT_REVIEW.md#q03-faulty-currency-recovery-and-aged-accounting)
records actual recovery, selected payouts and the limits of that evidence.

A deferred royalty currency is separate from the ETH/fixed-ZZZ principal pair.
Its failed read can leave its enrollment behind while a fully guarded activation
still succeeds. Failure of a required principal asset, price or LP operation is
not covered by this isolation. Growth of an already active NFT adds no royalty
tickets and does not synchronize its currencies.

| Step | Exact call / inputs | Verify |
| --- | --- | --- |
| Inspect deferred rights | `RoyaltyRewards.eligibleCount(ASSET)`, `eligibleWeight(ASSET)`, `activationCount()` and `RoyaltyAssetDeferred(NFT_ID,ASSET)` | Earlier cohort retained; NFT activation receipt confirmed |
| Inspect money | `accounted(ASSET)`, `liabilities(ASSET)`, `openingPool(ASSET)`, `orphaned(ASSET)`, plus actual native/ERC20 balance | Currency and raw-unit backing remain separate |
| Inspect readable entitlement | `claimable(NFT_ID,ASSET)`, `pending(ASSET)` | Read failures mean unavailable, never zero |
| Recover a readable currency | `RoyaltyRewards.sync(ASSET)`, zero ETH | Old receipts allocated before waiting NFTs enroll |
| Claim after recovery | Current owner `RoyaltyRewards.claim(NFT_ID,ASSET)`, zero ETH | Exact same-currency payout to current owner |

Native ETH uses the zero address and wei; ERC20 values use that exact token's
decimals. For a six-decimal currency,2,996 raw units means0.002996 tokens.
Token symbols and USD prices do not determine royalty entitlement.

Ordinary `sync(asset)` is permissionless within the current economic/canonical
guards, and a holder claim also synchronizes its selected currency. A broken
currency can revert `syncAll()` or a batch selecting it; review healthy selections
separately. Do not silently drop a selected failed claim. Once the currency is
readable, synchronization settles its unseen receipts for the protected earlier
cohort, then admits waiting NFTs for future receipts. Initial opening uses its
fixed cutoff cohort. This does not reconstruct each receipt's arrival time.

Do not allocate `orphaned` funds merely to repair deferred enrollment; explicit
unallocated recovery is a different reviewed governance action. Restoring a
balance read does not repair missing backing or make an unconventional token
supported. Investigate such faults before retrying. Do not repeat a confirmed
activation or approval to recover royalty status. Claims remain12M/full20%,
maintenance synchronization24M/full25%, contributions32M/full20%; each still needs
its own fresh exact review and fee admission. No restart, permission or default
change is introduced by this procedure.

#### Optional royalty synchronization before activation

The [new F6 maximum-state rehearsal](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/recommendations-execution-20261120/GAS_REVIEW.md) validates this OPTIONAL sequence at999 active NFTs, two LPs and64 slow ERC20 currencies plus ETH. Operator-paid `syncAll()` estimates5,893,025 (full25%7,366,282 within24M). After its successful receipt, the exact freshly prepared ZZZ activation estimates23,112,361 (full20%27,734,834 within32M). Combined actual gas is27,954,608 across TWO transactions; no total-gas saving is claimed. All65 old-cohort books and newcomer exclusion remain, with sampled incumbent claim checks. New receipts may restore the work; always repeat the fresh exact entry review. That original F6 unsynchronized case refused32M; the newer bitmap/payload7 now fits its direct cold path without this optional preparation. Keep the two source scopes separate. This does not create a required holder step or automatic worker.


The historical [two-stage rehearsal](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/launch-workload-20261117/REVIEW.md#tested-optional-workflow-synchronize-before-activation) moved allocation into a separate operator-paid transaction at its earlier source. Current Factory6 passes the13 controlled cold cases without making pre-sync a required step. Synchronization remains optional; it does not promise less total gas, a new worker or another required holder transaction.

| Step | Existing call / inputs | What to verify |
| --- | --- | --- |
| Inspect currencies | `assetCount()`, `assets(index)`, `royaltySyncGas()` | Exact admitted list and current runtime/policy |
| Prepare synchronization | `RoyaltyRewards.syncAll()`, no arguments, zero ETH | Exact simulation, budget, full margin and fees |
| Isolate a broken currency | `RoyaltyRewards.sync(asset)`, one actual admitted address, zero ETH | Independently reviewed healthy selection |
| Verify confirmation | Read allocation, pending amounts and rights | Incumbents keep old funds; LP, owners and reserves unchanged |
| Prepare activation again | Entry review against fresh state | Existing loss guards, current prices, allowance and expiry |

Anyone may call sync; that grants no management or payout authority. The operator can pay this gas independently. Before the one-hour opening, sync holds receipts; at/after opening the fixed cutoff applies. `syncAll` is atomic: a bad currency can revert it. Never mark a failed sync as confirmed, skip its rights or auto-change its allowance. New receipts, activations and pool trading can occur between transactions, so prior sync is no guarantee that the next entry fits; use its exact fresh estimate. Use the live canonical ledger; canonical preparation/retirement retains its own restrictions. LP conversion and original-currency royalty claims remain separate.

For claims,32 is a total NFT/asset/ledger entry ceiling. The historical launch-workload1000-NFT cases include a19-entry pending mixed batch and32 LP entries that refused12M without losing rights. Those whole-claim gas numbers are not fresh F6 cold-batch qualification. Prepare the next exact smaller batch and replan after confirmation; choose healthy currencies when a selected transfer fails. Old schema1 clipping is not proof of full20% headroom. Raw fixed-ZZZ LP recovery remains distinct from normal ETH settlement and original-currency royalties.

The earlier [controlled qualification](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/gas-profiles-20261113/REVIEW.md)
passes all four $100/$5 contribution cases and six keeper operations at full
padding; worst measured padded gas is18,098,846/20M and21,046,237/24M. Its keeper
cases did not measure manual Migration C/D. The [manual recovery rehearsal](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/manual-recovery-rehearsal-20261115/REVIEW.md)
adds mint2/V10 C14, D14 and Parked D14/D0 CLI/receipt evidence at `da24f65`.
Use the [current reference-swap report](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/manual-reference-swap-fix-20261115/REVIEW.md)
for changed-source gas; historical values do not qualify its new runtimes.
Neither report qualifies maximum state, real markets, target providers or fees.
The [current32M profile package](../config/activation-gas-32m.candidate.json)
contains gas-only candidate overlays. The [earlier20M package](../reports/gas-profiles-20261113/backend/profiles.template.json)
retains its original evidence. Neither is a complete runnable configuration or
permission to deploy. Fee approvals, runtime/chain/configuration identities and
provider acceptance remain separate. The legacy12M defaults and both public
null configurations remain unchanged.

| Consumer | Operator-owned field | Candidate value and type | Full estimate margin |
| --- | --- | --- | --- |
| Activation/growth API | `schema:2`, `fee_policy.max_gas_limit` | `"32000000"`, decimal string |20%; maximum estimate26,666,666 |
| Matching source9/source10 website manifest | `activation_policy_schema:2`, `limits.gas` | `32000000`, JSON integer; exact backend configured value | Independently verifies the same20% |
| Keeper | `max_gas_limit` | `24000000`, JSON integer |25%; maximum estimate19,200,000 |
| Manual LP policy | `fee_policy.max_gas_limit` | `"24000000"`, decimal string |25%; maximum estimate19,200,000 |

The signed/reviewed gas allowance is the freshly padded estimate, not automatically the
entire32M/24M ceiling. A successful raw call without full padding is insufficient.
All smaller chain/provider bounds and separate fee/balance limits still apply.
Manual maintenance and keeper25% padding must not be replaced with the activation
API's20%. Claim policy1 remains12M; explicit holder-return distribution batches
retain their own frozen gas review. No source-call, solver, payout or royalty-sync
subcall budget changes with these profiles.

To prepare a future adoption, first select the exact current runtime/read
configuration and a provider supporting canonical-hash calls, complete estimates
and `callTracer` with logs. Review complete fee semantics, a nonzero fee evidence
hash and explicit gas-price/network/per-transaction/daily ceilings. The package's
false/null placeholders deliberately do not grant those approvals. Merge only
the named fields into a complete reviewed copy; never replace entire fee/limits
objects and accidentally discard existing financial or value limits.
Do not blindly copy false/null placeholders over reviewed operating values.

Activation `ActivationConfig` and mint/claim `TransactionConfig` are separate
policies, served by separate listeners. The existing command templates are:

```text
python -m frontend_api.activation_server --config READ_CONFIG --activation-config ACTIVATION32_CONFIG --port 8788
python -m frontend_api.server --config READ_CONFIG --transaction-config UNCHANGED_CLAIM_CONFIG --port 8787
```

These templates start nothing here; replace every path from the reviewed
inventory before later authorized use. A reviewed reverse proxy must route
`/v1/activation/prepare` to the activation listener and transaction/claim paths
to their own listener. Never combine the two policy JSON files or treat a gas-only
overlay as the read/deployment inventory. The existing request-time, worker,
response-size, trace-depth/frame and ingress limits remain unchanged.

For activation, hash the complete new API configuration, put that exact identity
and fee review in the matching unsigned website manifest, and verify the32M
configured ceilings match. For the keeper, reconcile pending receipts/spend and
stop new work before loading a reviewed24M configuration through a controlled
restart. Keep the original journal and pending review intact. Manual preparation
uses the new complete policy through the runnable wrapper:

```text
python scripts/prepare-manual-lp.py --fixed-artwork-source /review/NEW-PoPL --read-config READ_CONFIG --policy REVIEWED_POLICY --selection SELECTION --output NEW_OUTPUT
```

It never signs. Contract sealing requires no change and no on-chain governance
setter is called.

Dry-run exact actions, amounts and current state before any separately authorized
service/site rollout. Expire old unsigned reviews and verify new configuration
identities. A failed simulation, missing trace or exceeded fee ceiling stops the
operation; it must not raise budgets or choose a forced path. Roll back by restoring
the prior reviewed configuration/consumer and reconciling the same pending hashes,
never by deleting or relabeling journal entries. This qualification installs
nothing in a running environment.

<a id="local-manual-recovery-rehearsal"></a>

### Manual reference swaps and historical recovery evidence

The [current source](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/manual-reference-swap-fix-20261115/REVIEW.md)
supports an admitted external reference as the exact selected manual swap venue
without discarding selected financial guards. Refer to that report for its
source-specific verification/gas. The table below is exclusively the earlier
`da24f65` baseline; it must not approve a current runtime or spending budget.

The [historical rehearsal](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/manual-recovery-rehearsal-20261115/REVIEW.md)
uses a disposable EOA with actual governance authority, current Access/mint2/V10
and actual v4 contracts on
new owned local nodes. The production CLI retains two exact simulations, its
25-second budget, original caller inputs and full 25% padding:

| Flow | RPC estimate | Exact padded gas | Receipt gas |
| --- | ---: | ---: | ---: |
| C, checks14; same main |10,233,104|12,791,380|9,388,004|
| Active D, checks14; new main |10,408,641|13,010,802|9,520,341|
| Parked D, checks14 |8,822,193|11,027,742|8,181,893|
| Parked D, explicitly selected checks0 outage |3,007,714|3,759,643|2,626,114|

All pass a 24M cap, the exact padded call and local receipt under 32M blocks.
Trace, estimate and receipt gas are distinct; these are not Robinhood fee quotes
or automatic profile adoption. The fixture's token, feeds, VRF, Permit2, depth
and local admission remain controlled. The earlier source9/keeper evidence
retains its original scope. No unchanged suites were rerun; running services
were unchanged.

For the verified same-chain park/recovery journey: park closes both legs into
attributed idle, increments only the parking nonce and stays paused. Parked D
then redeploys idle/designated compound into one main, updates last rebalance
and preserves shares, earned rewards, last compound and custody counters.
C instead preserves the existing main/ticks/rebalance time, updates last
compound, increments both nonce and epoch, and completes residual mode OFF.
D does **not** turn desired residual mode OFF; disable it before preparing D
if future automatic adjustments must remain single-position. Both remain paused.
Inspect [the complete post-state checklist and reproduction inputs](MANUAL_LP_PREPARATION.md#local-manual-recovery-rehearsal)
before separately unpausing.

The baseline guarded rows used a non-reference execution venue and reproduced
the former reference-swap rejection. Current bit2/4 execution instead captures
starting bounds and authenticates only the actual quoted own-swap transition.
Live freshness/agreement, source/control revisions, spot/loss/idle limits, exact
settlement and caller floors remain; real market conditions can still reject.
The reference must remain separate from the same-core principal LP destination.
No route/mask/floor/expiry changes automatically. Checks0 is an explicit manual
emergency choice, never a keeper fallback or a way to improve a gas estimate.

The current reproduction helper `scripts/rehearse-manual-reference.py` accepts
fresh authenticated exports from `test/ManualReferenceSwapQualification.t.sol`,
the matching host artifact and local binary paths. Select exactly one guarded14
case: `active-c14`, `active-d14` or `parked-d14`. The earlier
`scripts/rehearse-manual-recovery.py` rejection probe and old gas captures remain
historical; the current wrapper reuses its pinned owned-node infrastructure.
It creates only a new PID-verified loopback chain 31337, records local intents/
receipts and stops its own node. It accepts no RPC URL or key, touches no existing
Anvil/journal and does not change either website. Its deadline option records
a new review before preparation; it does not extend an existing review.

<a id="robinhood-rpc-fees"></a>

### Review a Robinhood tracing RPC and complete fees

For V10, start with the [launch qualification](https://github.com/ABEF/AAA/blob/ed636580b72875d9f69d8d3cf1ec5d71b553fc2e/reports/CURRENT_REVIEW.md#v10-launch-dependency-qualification).
Review a dedicated QuickNode archive endpoint as a primary candidate and a
separately provisioned Chainstack Global archive endpoint as a fallback candidate.
Obtain each plan's documented call/estimate/trace gas, archive/proof horizon,
payload, log, timeout and quota limits. Keep URLs with credentials outside Git.
Run the same canonical-hash read/estimate/trace controls on both, including the
discarded Approval log. Keep each refusal with its provider. Do not combine a
trace from one endpoint and an estimate from another into a provider pass.
Use the real V10 inputs to reconcile execution and L1 posting fees exactly once,
then verify capacity and failover under the intended wallet and keeper load.

For market and feed qualification, use canonical-block reads. Record the original
publication time and source composition for each price. The observed Squidlor
AggregatorV3 timestamp tracked the block while its stored quote and observation
time stayed fixed. Reject it as a direct feed. Compare two independent ETH and
fixed-ZZZ valuation paths under the existing 300 bps agreement guard. For a pool
candidate, record the exact key, active depth, both directional full-fill quotes
and executable depth after excluding our LP. Compare the earned-fee route
separately against the 1% default. Keep the supplied pool for integration tests
until governance selects a production pool.

The [new external qualification](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/predeployment-qualification-20261113/REVIEW.md)
independently establishes genesis and passes all13 existing RPC checks through
unchanged `probe()` with1.5-second recording transport pacing. Specific historic
reads/logs and a tiny nonpersistent code override also work. Anonymous sustained
service, numerical32M/24M capacity, provider plan/SLA, real sources/routes and full
PoPL target fees remain unqualified; nothing is adopted or restarted.

| Review | Operator action | Required result |
| --- | --- | --- |
| Identity and tracing | Reuse reviewed genesis derivation and13-check evidence; check the intended endpoint/runtime | Point-in-time pass; no trust/SLA shortcut |
| Rate and history | Obtain endpoint/tier limits, history and a reviewed optional `--request-interval-ms` | Pacing consumes90s; refusal stops that endpoint |
|32M/24M capacity | Qualify selected contributions32M/full20% and maintenance24M/full25% with exact call/estimate/trace caps | Full padding fits; no clamp/fallback |
| Complete estimates | Reconcile Nitro total/posting components and real receipts | Posting included once; no fabricated full quote |
| Fees and funding | Approve gas-price, per-transaction/day/native-balance bounds and evidence hash | Explicit reviewed values; no automatic increase |
| Adoption | Reconcile pending records, pin complete configuration/consumer and dry-run | Separate authorized restart; original journals |

For a future private endpoint, keep its full URL/credentials in a local JSON
file outside Git. The existing read-only probe expects `chain_id:4663` and
`rpc_urls:[REVIEWED_URL]`. The [reviewed public identity pins](ROBINHOOD_GAS.md#observed-tracing-candidate-and-scope)
include independently derived genesis and the exact WETH probe runtime. Read
their derivation/limitations and recheck the intended network/runtime. The CLI
below shows argument shape only. The earlier passing network profile used an
inert captured wrapper. Current source now supports optional
`--request-interval-ms 1500`, with exact integer0–5000and default0. The13new
transport/CLI checks use inert bytes/fake clocks; they are not a fresh public
profile or provider-cadence approval. Review the provider's rate policy before
a new run; an earlier pass does not authorize anonymous high-rate use:

```text
python -m keeper.probe --config PRIVATE_RPC_CONFIG.json --profile activation_api_v1 --address REVIEWED_ERC20_ADDRESS --calldata 0x18160ddd --genesis-hash REVIEWED_GENESIS_HASH --runtime-hash REVIEWED_RUNTIME_HASH --output NEW_RPC_OBSERVATION.json
```

This simulates `approve(probeAddress,0)` and discards it; it sends no transaction
and changes no allowance. The WETH witness is only a probe, not admission of a
new contribution asset. The full probe's90-second/100-logical-call bounds and
other receipt/tag checks remain. A failing required check stays unavailable;
never use numbered-block substitution or omit the financial trace. Cheap gas
field acceptance is insufficient numerical-capacity evidence. Current pacing
is per actual HTTP start, including internal chain checks, within the same90s/
100logical/200post bounds. A too-large interval can leave required checks
incomplete. HTTP401/403/429 or sanitized rate-limit replies stop that endpoint;
never label those as missing-hash rejection. The remaining transport timeout
does not preempt stuck DNS/headers. Source publication neither runs this probe
nor changes an operating keeper's source identity/journal.

Before scheduling the full operation campaign, resolve [current market blockers](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/predeployment-qualification-20261113/markets/REVIEW.md):
two healthy independent ETH/ZZZ valuation paths and real compatible bidirectional
depth. Selected activeL0 does not mean every tick is empty; current conditional
quotes still show poor execution. Do not widen spot/loss guards, seed artificial
depth or switch destination merely to make qualification pass. The [provider
worksheet](../reports/predeployment-qualification-20261113/capacity/PROVIDER_ACCEPTANCE.json)
leaves plan/caps and operator spending approval unset. Qualify exact fresh mint2/
4663 state and complete execution/posting estimates next; old31337/mint1 override
payload sizes are a worksheet only. A tiny override success is not20M/24M work
acceptance. No deployment, paid subscription, service change or public transaction
is part of this procedure.

Robinhood uses inclusive Nitro fee accounting: a complete `eth_estimateGas`
contains execution and posting gas. A component quote is a reconciliation tool;
adding its posting fee again double counts. The10captured PoPL payloads have
L1-only component observations, not complete public PoPL execution estimates.
NodeInterface's prospective price may differ from the inclusion block price.
Prepare each real operation against exact current runtimes and state, retain
20% contribution/25% keeper padding and refresh the fee envelope before signing.
No approved fee hash or operator spending ceiling is invented here.

For compact V11, Pinax priced the exact captured three-NFT coordinator envelopes
for posting at a canonical Robinhood block. A second, historical anchor gave
positive posting quotes. Keep V10 as the baseline. A complete V11 quote still
requires exact execution state and verified provider capacity. For each
prospective phase, review exact calldata and authority, use the complete
inclusive estimate for the 24M/full 25% gas limit and refresh the separate fee
ceiling. Run the independent execution proof before approving a freeze. Treat an
empty address, unverified override or expired block as an unavailable estimate.
[V11 gas and fee procedure](ROBINHOOD_GAS.md#compact-v11-read-only-fee-qualification).

For an exact-state rehearsal, first authenticate the parked state and retain
separate successors at the completed-import cursor. Estimate the exact outer
envelope at each predecessor, including the actual governance wrapper if used.
The direct estimator's timestamp and storage checks must both pass. A positive
small RPC probe establishes support for those arguments. Use a qualified private
Nitro environment for replaying and estimating the full captured graph.
[Exact-state procedure](ROBINHOOD_GAS.md#estimate-both-v11-terminal-paths-from-exact-state).

On the isolated Nitro host, verify the runtime and fee model before loading any
fixture. A default standalone startup can return the right ArbOS version and
execution caps while using different posting rates and a different base fee.
Read back both values and validate the posting split on a harmless call.
Authenticate the application state projection separately from the whole Nitro
state root. Scope any off-host transfer of the private fixture to the reviewed
destination. [Nitro admission](ROBINHOOD_GAS.md#admit-an-isolated-nitro-runtime-and-fee-model).

Both matched V11 branches passed the isolated Nitro replay. The maximum
inclusive call used a 12,130,634 padded gas envelope under the 24M ceiling.
Review the two budgets separately. The complete lab estimate includes posting
at the bootstrap rate. The Robinhood-rate projection prices the direct
execution estimate at a separate canonical fee anchor with zero posting.
Before preparing an actual handoff, check the deployed bindings and actual
outer authority calls, then refresh both budgets and the per-call padded
estimates. Keep V10 as the baseline.
[Exact fee and gas procedure](ROBINHOOD_GAS.md#review-the-measured-v11-branch-fees).

A new explicit future-only keeper `submission_fee_profile:2` is restricted to
Robinhood4663 and inclusive receipt accounting. It prepares/simulates type2
transactions with priority0, passes the same envelope to Cast, and requires that
signed shape and canonical base-fee receipt during recovery. This avoids the
observed generic base+nonzero-tip overstatement without trusting an arbitrary
reported price. Profile omission/1 and original schema1 pending reviews retain
their original behavior. It enables no public signing or running service here.

For a later approved configuration, review these fields together with the
existing24M cap, complete gas-price/transaction/day ceilings and funding:

```json
{
  "submission_fee_profile": 2,
  "receipt_fee_policy": "included",
  "l1_fee_allowance_wei": 0
}
```

This is an incomplete future-only overlay, not a runnable or approved service
configuration. Stop new work, reconcile the exact pending hash under its saved
review, then separately authorize a configuration/source restart with the original
journal preserved. Never upgrade an old pending review to schema2, zero its tip,
resend it, edit historical spend or enable force as a qualification shortcut.
A source/provider/price failure stops preparation. Type2 simulation can require
native funding for the full configured gas ceiling, even when the later padded
transaction is smaller; fund and budget for this rather than overriding balances.
Rolling back source/config
must not make a schema2 pending review unreadable: finish its recovery with the
matching source first. A compatible source upgrade may recover an original
schema1 review unchanged; it does not require journal migration. No on-chain
setter, sealing or existing Anvil reset is needed for these backend settings.

## Current accounting7 deployment boundary

The selected V12 capsule uses Vault.ACCOUNTING_VERSION7, ProtocolPolicy2, Migration.CUSTODY_VERSION5,
Strategy maintenance3 / confirmation3 / portfolio2, Budget compound4, LP routing3 / execution-price1,
emergency2, Access.GOVERNANCE_VERSION2 and
`SCHEMA()==keccak256("ZZZ_CANONICAL_SAME_CHAIN_EXACT_LP_SEADROP_FIXED_ART_V12")`.
Verify exact chain/runtime/module/helper pins and the [selected profile](DEPLOYMENT_PREPARATION.md#fixed-artwork-release-candidate).
The [historical normal/static source evidence](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/test-seal-deep-review-20261117/VERIFICATION.md)
and historical [fee-flow evidence](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/fee-flow-audit-20261107/VERIFICATION.md)
and [actual Entry3 follow-up](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/source9-actual-entry-20261109/VERIFICATION.md)
retain their distinct source, fixture and execution limits. Historical Entry3
reports do not qualify later runtime changes. Live dependency/operating
qualification and independent review remain open.
Eight Position words remain; statuses are None0/Active1/Outbound2/Dormant3/
Parked4/Exited5. Historical profiles/Anvil/journals keep their own meanings.

- Contribution inputs remain native ETH and one fixed ZZZ. Entry binds exact
  value/approval, current owner, original source value, caller maximum and
  actual marginal LP. Activation/growth minima default100/5USD and are governed for future contributions;
  exact policy fingerprints and the3% default loss cap remain separate.
- Production LP admission is native ETH/fixedZZZ only through configureNative.
  Another reviewed fee tier is possible; ERC20-only LP admission is removed.
  Separate reward-conversion venues/currencies do not expand principal assets.
- Native LP fees retain80/10/5/5; claims and royalty weights are independent.
  Pending 5% compound belongs to principal on collective exit; designated buyback
  and already earned reward/royalty backing stay separate.
- Governance may pause and permanently start collective exit, close every bucket
  without swaps/USD price reads, allocate shares and deliver ETH+ZZZ to current
  owners in batches. No external custody recipient, recovery ingress, all-ZZZ
  conversion exit or royalty drain exists. [Exact procedure](HOLDER_COLLECTIVE_EXIT.md).
- Access.lpExitStarted is irreversible. Unpause cannot restart mint, activation,
  growth, LP maintenance or canonical replacement. Old claims/transfers and future
  royalties remain available; new LP earnings end after all buckets close.
- Default single main; governance may enable at most one residual in the same
  pool. Both actual LP NFTs belong to Vault and back the same independent NFT
  shares. Disabling desired mode does not hide a live residual before safe merge.
- Use explicit accounting7 API/keeper configuration and new state paths. ProtocolPolicy1
  pins apply to mint2. V12 consumers require reviewed ProtocolPolicy2 support. API
  requires principal_exit runtime/address pins; keeper also binds access/fees/
  vault. Existing accounting3 poplint stays unconfigured and is not a profile7
  frontend. Public signing stays Anvil-only; no deployment is authorized here.

### Offline audit and evidence tools

These calls use local files; they cannot approve release, sign, submit or seal.
The rehearsal row is a separate **future authorized local-chain operation**, not
part of this reconciliation. Preserve existing chains, journals and websites.

| Tool | Inputs | Example | Purpose |
| --- | --- | --- | --- |
| `prepare-deployment.py` | Reviewed fixed-artwork input, assembled source and new output | `python scripts/prepare-deployment.py --source-capsule /review/NEW-PoPL --input /review/fixed-artwork-input.json --output /review/NEW-plan.json` | Review unsigned constructor plan |
| `check-local-deployment-evidence.py` | Captured local rehearsal directory and fresh output | `python scripts/check-local-deployment-evidence.py --evidence C:/local-reviews/new-run --output C:/local-reviews/NEW-result.json` | Reconcile captured local construction |
| `check-market-evidence.py` | Exact dated16November market ZIP | `python scripts/check-market-evidence.py --evidence reports/real-market-refresh-20261116/evidence.zip` | Recompute dated market summaries |
| `rehearse-local-deployment.py` | Historical construction only. Use the original unguarded source and its own tools. | `python scripts/rehearse-local-deployment.py --build-profile fixed-artwork-20261212 --source-capsule C:/local-reviews/NEW-fixed-artwork-source --anvil C:/reviewed-tools/anvil.exe --output C:/local-reviews/new-run` | Measure isolated constructor execution |

Explicitly pass the V12 profile and capsule. The historical
`activation-gas-20261118` (Factory5),
`metadata2-20261116` and legacy
`manual-reference-20261115` remain separately pinned. The checker selects only
the captured closed build identity, and admits an absent ID only with the original
legacy pins. Neither a label nor an operator-selected `--build` directory can
replace those trusted hashes. Historical planning also needs its old exact source
checkout; old evidence replay does not. The [targeted metadata2 run](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/metadata2-rehearsal-20261116/REVIEW.md)
now supplies five changed local constructor/binding and cold-read measurements.
Final release dependencies, actual source-call cost and complete fees still need
qualification. No compiler rerun is required merely to inspect accepted artifacts. [Full procedure](DEPLOYMENT_PREPARATION.md).

The market checker accepts one dated capture schema and recomputes market rows,
fees, quotes, gas, source/pass flags and the deliberately null/empty candidate.
PASS means internal semantic evidence closure. It does not authenticate provider
truth, current prices, depth, source independence or a deployable route. All
`production_approved`, `deployable_configuration`, `template_ready` and
`live_market_qualification` outputs remain false. Original report files stay
unchanged; use the [reconciliation](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/five-audit-reconciliation-20261116/REVIEW.md)
for the stronger current checker. No keeper/server restart is needed to run an
offline check; no running service is changed by publishing these tools.

### Offline deployment preparation

Use the [offline construction planner](DEPLOYMENT_PREPARATION.md) before preparing
an actual deployment. It checks the accepted normal artifacts, exact known
constructor payloads, EIP-170/EIP-3860 limits and required construction/binding
order for `schema17/mint3/V12/execution1/LP3`. Planned addresses remain unverified
assignments, not CREATE predictions; factory-created ledger/assets addresses must
be discovered through actual getters. Partial inputs produce blocked previews.
It has no RPC, signer, broadcast or seal path. All outputs remain not ready for
submission and not production approved; live prerequisites and actual address,
nonce, runtime, gas and binding reconciliation are separate. Follow the owning
guide for typed inputs, output preservation and the pre-seal boundary.

For V10 preparation, use the exact `activation-bitmap-20261202` source and
artifact set in the owning guide. Keep the compact V11 checkout separate.
Changing the planner's build argument alone cannot bridge the four source
differences. The stock planner has verified the pinned V10 file closure.

### Prepare deployment addresses and nonces

Use the separate [conditional sequence planner](DEPLOYMENT_SEQUENCE.md). A contract
creation address depends on the sender and its transaction nonce; binding calls
consume sender nonces too. This tool derives25 top-level addresses across the
exact44-call phase and feeds them to the unchanged strict constructor reviewer.

| Tool/action | Required inputs | Example | Effect |
| --- | --- | --- | --- |
| Prepare conditional sequence | V12 constructor JSON, public direct-EOA sender, canonical decimal starting nonce, new output file | `python scripts/prepare-deployment-sequence.py --source-capsule /review/NEW-PoPL --input /review/fixed-artwork-input.json --deployer REVIEWED_PUBLIC_EOA --starting-nonce REVIEWED_DECIMAL_NONCE --output /review/new-sequence.json` | Review conditional deployment sequence |

Replace placeholders; no private key/RPC is used. All44 calls must be ordinary
successful transactions from the actual same bootstrap EOA, with no unexpected
nonce use. This is not a Safe/factory/delegated-account or resume path. Bootstrap
is Access's actual CREATE sender; governance is not automatically a substitute.
Existing nonnull address assignments must agree with predictions or reject.
Factory/helper/data-child addresses remain getter-discovered and unverified.

Exit0 means complete offline top-level input/sequence,2 means a blocked preview,
1 means invalid/unavailable/uncertain publication. All remain not ready or approved.
Preserve existing/possibly complete outputs and use a fresh path after inspection.
The new manifest hash is not a contract reviewHash or nonce reservation. Before a
separately authorized deployment, independently reconcile actual chain/code/caller,
confirmed/pending nonce, CREATE receipts, getters, runtimes and all bindings.
Changed/failed/replaced transactions require explicit reconciliation; never shift
old saved nonces or restart a partial graph blindly. Later configuration/sealing
is unprepared and needs additional reviewed nonce capacity. No current wallet,
journal, service, Anvil, website or monitoring change is made by this tool.

### Prepare unsigned pre-seal configuration

After reviewing constructors/bindings, use the [fresh configuration planner](PRESEAL_CONFIGURATION.md).
It covers the selected build's setup families with fixed ABI calls, actual bootstrap
as the conditional pre-seal caller and missing inputs explicitly blocked.

| Tool/action | Required inputs | Example | Effect |
| --- | --- | --- | --- |
| Prepare setup review | Reviewed [V12 example](../config/preseal-preparation.fixed-artwork.example.json), assembled capsule and new output | `python scripts/prepare-preseal.py --source-capsule /review/NEW-PoPL --input /review/fixed-artwork-preseal.json --output /review/NEW-review.json` | Review conditional setup calls |
| Inspect missing values | Output `missing_inputs` and each step's fields | Review `steps[].missing_inputs` | Resolve explicit setup blockers |
| Inspect deliberate stops | Output `explicit_operating_stops` | Empty venues, converterOFF, maximumGap0, per-pool operationsOFF | Identify intentionally stopped operations |

Keep unknowns null; exact booleans/decimal strings, nonzero code/review hashes and
all tuple fields are explained in the owning guide. The existing OpenSea proof
artifact is separately digest-pinned/rebuilt, not regenerated from guessed terms.
Supply actual getter-derived helper addresses; never infer factory addresses.
Before seal, governance is not automatically the authorized bootstrap.

Pool admission is followed by `Strategy.setRangeOrientation(poolId,1)` for the
approved ZZZ-in-ETH widths. Original-currency royalties stay separate. No loss,
range, feed, gas or sale default is silently loosened. Exact inputs and declared
stops are visible; static completeness is not operational readiness.

Exit0 is a complete conditional unsigned review;2 is a saved blocked preview;1
is invalid/unavailable/uncertain publication. All approval/runtime/permission
flags remain false. Output is preserved/exclusive; inspect possible complete
output after late failure before choosing another new path. Manifest SHA is not
an on-chain reviewHash or permission. No nonce/gas/signature/seal is prepared.

Independently verify actual fresh/unsealed/zero-mint state, bootstrap/canConfigure,
code/getters/bindings, feeds, markets, fixed artwork and empty upstream SeaDrop lists. Recheck
current sale price/payee/payers/windows and future `setMintEnd` at inclusion;
simulate and review full fees before separately authorized execution. This tool
does not clear/restart a partial setup or adopt an old profile. Existing services,
chains, journals, public-signing restrictions and paused monitoring remain.

### Isolated local construction rehearsal

Use the separate [local construction procedure](DEPLOYMENT_PREPARATION.md#isolated-local-construction-rehearsal)
for actual constructor/binding and gas verification. It launches a fresh owned
loopback chain, reuses exact normal objects, records local receipts and leaves
the graph unsealed. The offline planner remains unsigned and uses the explicitly reviewed build. Do not
point this workflow at an existing node, journal, website or public endpoint;
controlled external dependencies do not qualify live venue/SeaDrop operation or
Robinhood deployment fees. Follow the guide for output preservation, shutdown,
required final reads and separate release requirements.

Use the [V12 commands](#offline-audit-and-evidence-tools) with the selected
capsule. Expect 25 local creations, 19 local binding transactions, 39 instances
and 124 final observations. Reconcile all 44 full-cap simulations, estimates,
padded simulations, nonce reads, receipts and CREATE traces offline. Preserve
any failed output and start a fresh isolated run only after diagnosis. The
constructor fixture intentionally has no configured sale. Use the
[configured sale observer](#observe-the-unsealed-v12-sale) separately.

### Metadata2 construction and cold-read review

Use the [selective local evidence](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/metadata2-rehearsal-20261116/REVIEW.md)
and [owning procedure](DEPLOYMENT_PREPARATION.md#selective-metadata2-local-evidence)
for current metadata bytecode. Five creations/three bindings produce 12 real
instances and 63 getter/state checks. Access stays unsealed/bootstrap-owned with
no minted NFT. The test fixtures do not configure a live protocol.

For a future reviewed deployment, verify these actual reads before metadata use:

| Read | Expected binding/result | Purpose |
| --- | --- | --- |
| `NFTMetadata.access()` and `METADATA_LIFECYCLE_VERSION()` | Actual Access;2 | Verify renderer identity |
| `NFT.access()` and `metadataRenderer()` | Same Access; reviewed renderer | Verify fixed NFT renderer |
| `Access.module(keccak256("ZZZNFT"))` | Actual NFT | Verify collection binding |
| `Access.module(keccak256("ZZZNFTCanonical"))`, `NFTCanonical.access()` and `nft()` | Actual lens; same Access/NFT | Verify lifecycle lens |
| `Access.module(keccak256("ZZZMigration"))`, `Migration.validation()` | Actual Migration; constructor child | Verify settlement reader |
| `NFT.royaltyRewards()`, ledger `nft()`/`canonicalController()` | Actual ledger; same NFT/Access | Verify royalty reader |
| `NFT.claimRouter()`, router `nft()`/`royalties()` | Actual router; same NFT/ledger | Verify fixed claim links |

These reads select no authority, create no contracts and grant no seal/deployment
permission. Use exact reviewed actual addresses and runtime pins, not addresses
from the disposable rehearsal. The review hash/manifest is not an authorization.

For a cold metadata review, encode `NFT.tokenURI(id)` using the full uint256 ID
and pin the confirmed block. Run separate read-only `eth_call`s with no access
list; apply the provider's reviewed call-gas/timeout limits. Decode JSON and check
`metadata_schema`, snapshot block/time, intended valuation availability/tier,
lifecycle and principal status. A successful RPC alone does not prove a healthy
priced read. Explicit unavailable/Parked fallback and `LP exited` are valid only
for their corresponding states; no Dormant or paid status may be invented.

The historical mint2 controlled worst was 826,831 gas (unrevealed),992,198 with 20% padding, at a
41-byte test URI/full-width ID. This is an observed local budget, **not a default
change, universal minimum, real Oracle/feed cost or OpenSea limit**. Select final
URI/content and qualify actual source/provider/marketplace responses before
adoption. Read calls need no wallet signature or chain transaction gas payment.
Provider computation/billing may still apply. Changing only docs requires no
service or keeper restart; deploying/adopting new runtimes is separately reviewed.

### Review every irreversible boundary

Use the [complete before-seal guide](SEAL_READINESS.md) and its source inventory.
Primary mint is OpenSea through SeaDrop; OpenSea still reads the collection's
`tokenURI`, so its fixed artwork/renderer remain our responsibility. The new
V12 planner checks [directory syntax](#fixed-artwork-at-mint). Review the
actual immutable content and every evolution path independently.

The unsigned pre-seal output now includes `seal_boundary_review` for all39
construction instances and selected critical reads. Every actual identity and
seal-readiness field stays unverified; complete offline inputs do not authorize
sealing. In particular, verify pre-seal SeaDrop and LP-converter bindings, the
fixed native venue graph, correct home chain, V12 order hash and the initial sale
deadline. A previously configured mint end can expire during bootstrap and become
unextendable even with zero NFTs. Generic `Access.seal` is not a full release
validator and does not automatically reject every such omitted integration.

An initially unset `mintEnd` can still be configured after seal. Bind SeaDrop
and the LP converter before seal, but schedule the first deadline write near a
viable launch; an unset end is different from an expired nonzero end. Sale terms
and conversion routes retain their supported future configuration controls.

### Verify artwork before sealing

The current controller rejects `Access.seal()` while
`NFT.artworkBaseURI()` is empty. A blank NFT constructor root is still allowed
during setup: bootstrap must call the one-time `NFT.setBaseURI(base)` before
sealing. Read the root back, verify the reviewed immutable content and all four
evolution paths, then independently complete every other seal prerequisite.
The nonempty check does not validate a CID, hosted content or OpenSea retrieval.
A rejected seal preserves bootstrap and bindings; a successful seal erases
bootstrap and permanently prevents changing the artwork root. Do not seal merely
because this one read succeeds. Use the [fixed-artwork V12 capsule](DEPLOYMENT_PREPARATION.md#fixed-artwork-release-candidate).
Older construction receipts retain their original controller scope.

### Fixed ZZZ setup order

For a fresh deployment, bootstrap first deploys Access and the separately
predeployed `ProtocolPolicy(controller,initialMintRecipient)`, then calls
`Access.bindProtocolPolicy(policyAddress)` before constructing its consumers.
Verify exact controller/version/runtime and the initial valid mint recipient;
there is no dummy binding or post-seal helper replacement. Only then construct
and bind Oracle/other consumers and configure the two-source USD policies.
This documents setup order, not permission to deploy or seal.

Review and configure the two-source USD policies before source/pool admission. Bind
`ActivationAssets.configureZZZ(token,codeHash,reviewHash)` once before
`PoolRegistry.configureNative`; deploy/bind Buyback with that same immutable ZZZ,
then call the one-time `Migration.configureZZZ`. Verify matching nonzero source,
buyback and holder-return identities before sealing. A wrong immutable identity
requires a fresh reviewed deployment, not a post-seal repair setter. Raw emergency
exit does not gain a conversion/buyback dependency.

### Deployment and integration qualification

| Need | Procedure and boundary |
| --- | --- |
| Exact version, modules, helper runtimes and addresses | [Address inventory](DEPLOYMENT_ADDRESSES.md) and [schema17 preflight](PRODUCTION_PREFLIGHT.md), which observes17 modules/20 callable helpers and2 inert Factory data children; schema9/custody4, schema8/7/6 and older profiles are explicit historical inspection only. Observed code cannot approve its own runtime pin; retain creation-to-anchor policy history. |
| OpenSea primary mint and artwork | [V12 checkout](#resume-unsigned-opensea-checkout-qualification). Default paid gross is 0.05 ETH per NFT with the platform fee deducted and gas separate. Preserve free TEAM, paid ALLOWLIST and PUBLIC. Confirm custom publication, actual checkout, fee and content delivery. VRF applies only to mint2. |
| USD providers, proxy controls and update services | [Price security](PRICE_SECURITY.md), [service decisions](PRODUCTION_SERVICES.md) and optional [Pyth reader](PYTH_PRICE_SOURCE.md). Review upstream independence, update costs, funding and recovery; a matching ABI is not provider qualification. |
| Website read/unsigned review | [Served current3/fresh Entry3/accounting7 boundary](CURRENT_WEBSITE_PROFILE.md). Fresh profile7 readers are separate from the served accounting3 browser reader; source support is not a rollout. Neither accepts a historical accounting2 reader by relabeling. The [local source9/schema4 consumer](SOURCE9_WEBSITE_PROFILE.md) supports fresh reads/unsigned reviews; local actual Entry3 activation/growth evidence uses explicitly seeded depth; real market/provider/service/site acceptance remains open; public DEPLOYMENT is null and signing Anvil-only. |
| RPC and exact frozen audit inputs | [Bounded RPC qualification](ROBINHOOD_GAS.md#rpc-qualification-procedure) and [frozen review bundle](FROZEN_REVIEW_BUNDLE.md). A timeout is not proof of rejecting missing blocks; package export is not audit approval. |

Source-scoped audit results belong to [reports](../TODO.md#historical-sources), not to a
second release history in this manual. The historical [October31 analysis](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/day-audit-20261031/VERIFICATION.md)
has463 contextually dispositioned findings at the unchanged final source closure;
its source scope does not verify later window/capacity code. Current source evidence is the [same-main consolidation review](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/residual-main-consolidation-20261106/VERIFICATION.md); earlier royalty records retain their exact source scope. Older analyzer
and handwritten body reports retain their original scopes. Refresh analysis
after source changes and qualify actual dependencies, target-chain gas/operations
and independent audit before release; internal triage is not release approval.


## Liquidity placement and keeper policy

For current custody5 post-exit payouts, use governance-only allocation/distribution batches described in [collective holder return](#custody-and-lp-migration). Keep the keeper principal-distribution worker disabled; never place the governance key on its host. The [optional worker](KEEPER_RECOVERY.md#optional-automatic-principal-delivery) is historical custody4 behavior only.

Read [keeper safeguards](KEEPER_SAFEGUARDS.md) for the full protection inventory
and the distinction between on-chain enforcement and bypassable service policy.

Use [idle and dust ownership](IDLE_AND_DUST.md) before any cleanup. Contributions
default to 3% (97% marginal deployed LP), conversion 1%, maintenance 3%, gas separate.
Reviewed LP routing2/3 selects one bounded route/size using actual-core quotes and
executes zero or one balancing swap. Contributions can swap/deploy only their
own amounts; old idle/compound stays attributed for guarded maintenance and in
incumbent share NAV. Retained idle still backs the same bucket. There is no
general clear/sweep or operator dust recipient.

A top-up can also reject when its checkpoint would release accumulated incumbent
compound into idle above the entry idle ceiling. The new user's funds must not
be used to deploy that older backing. A rejected transaction restores funds and
reserve accounting; network gas remains spent. Read the bucket's idle/compound
and readiness first. When ordinary maintenance is eligible, the authorized
keeper calls `Compounder.compound(bucketId,minimumLiquidity,deadline)` with a
positive raw-liquidity floor and fresh absolute deadline, then prepare the
contribution again. If ordinary compounding is blocked by current geometry or
timing, use the applicable reviewed LP recovery/rebalance procedure. Never
silently loosen limits or turn a failed user contribution into forced maintenance.

### Restore a buyback venue after collective exit

Use this only once `Migration.exitPhase()==3` (`Ready`). Every LP bucket is
closed and principal allocated then; holder payout batches may still be pending.
During Closing/Allocating, pool admission/reopening remains blocked.

1. From the governance wallet, read the exact admitted/new ETH/fixed-ZZZ PoolKey,
   actual initialized fee/tick spacing, pinned native runtimes and fresh reviewed
   feeds. Copy/review the entire `PoolConfig`; set `depositsEnabled=false` and
   `operationsEnabled=true`, retaining supported parameter limits. Prefer stopping
   obsolete contribution/operation flags explicitly with `disablePool` where needed.
2. Simulate and call `PoolRegistry.configureNative(fullConfig)`. Inspect the
   returned PoolKey-derived ID, `PoolConfigured`, `get(id)`, `configurationRevision`
   and the unchanged irreversible exit flag. Full validation failure reverts all
   writes. This call cannot reopen principal or move funds.
3. Separately review the keeper buyback task's `pool_id` and ETH input/budget.
   Pool admission does not auto-select a job route. Stop/reconcile pending work,
   preserve journal/nonce/spend history, apply a controlled source/config reload
   and verify matching fresh health before enabling the changed job.
4. Actual `Buyback.execute` still requires the keeper grant and ordinary unpause,
   fresh prices, execution floors, reserve/operating ceilings and verified fixed-ZZZ
   supply burn. Governance may unpause these remaining ordinary operations; no
   principal path restarts. Migration-held holder funds are separate and cannot
   be spent by this venue configuration or buyback.

This source behavior requires the reviewed new Registry deployment. Existing
Anvil/old releases are not upgraded by changing configuration or this runbook.
[Scope and evidence](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/comprehensive-popl-20261029/VERIFICATION.md).

### Screen a deeper rebalance venue

**Do not admit any of the four active alternatives from the [14 December
screen](POOL_SELECTION.md#rebalance-depth-at-1-5-and-40-eth).** None passed
at 1, 5 or 40 ETH of total inventory. Missing independent prices also block
admission. To inspect the recorded result locally, run
`python -B rehearsal/v12-venues/assess.py` and
`python -B rehearsal/v12-venues/capacity_review.py` from the repository root.
Both read the saved snapshot offline. They cannot approve a new pool.

1. For a new review, pin the chain, block number and hash, core and StateView
   runtime identities, full keys and IDs, static and directional fees, both
   slot0 tuples and initialized tick books. Verify usable external liquidity
   across every crossed tick after excluding our main and residual. Check
   both independent valuation sources at the same block. Reject stale or
   divergent prices. Two RPCs reading one market count as one market.
2. Use actual ETH wei and ZZZ raw units (18 decimals). Include attributable
   idle and available compound, excluding holder and burn reserves. Simulate
   both directions near the 85% trigger and with all inventory in one token.
   For 40 ETH at the recorded mark, try roughly 9.55 ETH or 3.50 million
   ZZZ near the trigger and 10.86 ETH or 4.96 million ZZZ when one-sided.
   Recompute inputs for the exact tick, market, mode, size and fee before use.
3. Require full input consumption, minimum output, valid before/after venue
   spot, actual main and residual mint debts and the retained principal floor.
   An external swap moves its own pool. The LP destination must independently
   remain able to mint an active main. A tiny quote or high active liquidity
   on one side cannot qualify the reverse direction. Include the single-main
   policy and the largest expected future inventory before approval.
4. Verify the complete transaction, callbacks and post-state under the actual
   reviewed solver, gas and financial limits. The public Quoter's reported
   inner gas cannot prove the 200,000 default quote allowance or the 24M
   maintenance budget with 25% padding. Recheck under withdrawals, competing
   swaps and delayed inclusion. If a quote fails, preserve custody and pending
   work, identify the failing guard and refresh. Never force a trade simply
   to pass this review. A passing review still requires separate governance
   admission below.

### When a rebalance would require too much trading

**Keep the ordinary guards enabled.** Check the [low-swap comparison](LP_EXECUTION_POLICY.md#smaller-and-zero-swaps-at-1-5-and-40-eth)
before changing range or mode. A refusal leaves the old LP in place.
A successful zero-swap replacement closes the old positions and opens a
new main, sometimes with a new residual. It still needs gas and resets
the adjustment clock.

1. Re-read both LP IDs, actual ticks, spot, independent prices, pending
   settings, idle and compound at one confirmed block. Convert the two
   legs to raw ETH wei and ZZZ units separately. Exclude holder rewards
   and burn reserves. Never add the two liquidity numbers.
2. Simulate the full replacement using the active mode and approved
   widths. In hybrid mode the balancer can skip trading when the new
   active main naturally funds the configured minimum (at least 60%).
   Final debt, residual, idle and loss checks still apply. An entirely
   one-sided inventory cannot fund a new interior main without a trade.
   Disabling residual mode can increase required turnover.
3. For a required trade, check external depth after withdrawing both
   ranges, gross input relative to the whole inventory, complete fill,
   net output, both ending prices and funded LP. A failed search alone
   cannot prove the best possible trade. If the simulation refuses, keep
   hourly harvesting independent, alert on time out of range and refresh
   the complete review before retrying. Reconcile any pending receipt first.
4. Do not copy the modeled 5% input cap, asymmetric ticks or alternative
   quote sizes into keeper configuration or forced calls. V12 has no such
   ordinary settings. Unequal bounds may appear as an operator range
   change. No restart, key change or journal change is needed for this study.

For offline review, run `python -B rehearsal/v12-low-swap/check_paths.py`
and `python -B rehearsal/v12-low-swap/check_snapshot.py` from the repository
root. Both read saved evidence. The [study index](../evidence/v12-low-swap-20261214/INDEX.json)
lists the reproduction order and interpretation limits.

### Add or remove an execution pool after sealing

This changes the swap venue, not the LP contribution destination. Use the fresh
Manager `LP_ROUTING_VERSION()==3` with execution-price1, fixed `balancingRouter()` and typed
position/arithmetic children;
Entry routing3 is direct ETH/ZZZ input with no pre-Vault conversion child; LP routing3 is separate. Historical LP2 deployments are unchanged.

1. Review the future pool's full native ETH/fixed-ZZZ static hookless key,
   initialized state, pinned dependencies, actual fees/depth, independent prices
   and full-operation costs. Governance admits it through
   `PoolRegistry.configureNative(fullConfig)`, normally with
   `depositsEnabled=false, operationsEnabled=true`. One contribution pool remains.
2. Read the helper's current `executionPoolCount()`/`executionPoolAt(index)`.
   Governance submits the complete replacement list to
   `configureExecutionPools(ids,reviewHash)`: at most four unique admitted pools,
   nonzero reviewed evidence hash. Include the old venue only if still approved.
   Simulate actual post-close replacement and both contribution directions.
3. Verify the event, `executionRevision`, exact list, runtime/parent/core/state
   bindings and current execution-policy pins. Future balances compare valid
   candidates automatically on-chain; the keeper does not pick an arbitrary route.
   No LP move or Solidity edit is necessary for a compatible new pool.
4. To stop a bad route, remove it from the list, or use the existing dependency-
   free `disablePool(id,false,true)` stop. `configureExecutionPools([],reviewHash)`
   removes all swaps without price/core reads. There is no implicit target fallback.
   Balanced operations may continue; operations needing a swap must still pass
   final LP/value guards and otherwise revert. Re-admission requires full validation.
5. Reconcile pending work around changes. On-chain settings are read afresh; they
   normally require no keeper restart. Local version/runtime/endpoint/config
   changes need controlled restart with the same intact journal. A changed list
   does not cancel a broadcast transaction or waive caller limits.

A saved pending transaction is recovered before new LP-router metadata checks;
an unavailable router never permits a new balance operation. Runtime, signer,
accounting and nonce/receipt guards remain; due fee harvesting stays independent.

**If a reviewed replacement still fails:** do not loosen the final active-main
guard or repeat a known failing transaction. Fresh ordinary single/hybrid planning
now filters actual stored-tick activity before ranking, including initialized
downward crossings. Residual gap/rounding, bounded search, fees, depth, quote gas
and other financial/context checks can still block placement. Inspect the whole
post-close simulation, exact ticks, candidate list and each margin. Governance
may review and replace the complete execution list above with qualified compatible
alternatives, then re-simulate and reconcile pending work before a new submission.
This changes the swap list, not the LP destination, original ETH/ZZZ input or explicit
conversion/buyback requests. No global optimum or automatic fallback is promised.
An empty list disables swaps; no viable admitted venue leaves the operation
blocked. [Implemented repair and remaining qualification](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/lp-lifecycle-audit-20261102/REVIEW.md).

Governance can tune `configureSolver(iterations,gasLimit,reviewHash)` within 4-12
iterations and 100000-300000 gas per attempted quote; defaults8/200000. More search
can cost more gas; inadequate quote gas may skip a usable venue. Keep actual
measured operating values and simulate the whole call. The helper stops early
near a useful ratio and never performs a second real correction. Runtime pins
and this method do not qualify proxy controls, liquidity or market execution.

Idle-only reinvestment uses the existing `Compounder.compound(bucket,minLP,deadline)`
with current prices, actual LP, captured maintenance budget and its separate compound interval.
`Budget.lastCompound(bucket)` changes only on success. Configure keeper opt-in,
both actual currency thresholds and reviewed Budget pins using the specialist
[keeper/range guide](RANGE_POLICY_UPDATES.md). Stop scheduling and reconcile pending
hashes before changing services; do not reset journals or count principal as income.

### Explicit ZZZ-price orientation and two-range selection

For the selected operating policy, choose the width manually in steps1-2 and keep
automatic selection disabled. Steps3-6 describe the existing optional capability,
not a required service or newly added volatility analysis.

1. Read exact Strategy/Registry versions, runtimes, full pool config and physical
   ticks. New `RANGE_POLICY_VERSION()==1` profiles are explicit. Mode0 preserves
   historical raw `token1/token0`; mode1 means `token0/token1`, ETH per ZZZ for
   this native ETH/ZZZ key. Governance calls `setRangeOrientation(pool,1)` only
   if not already1. The change disables an enabled automatic policy and creates
   a desired tick mismatch; it does not move funds or instantly change artwork/NAV.
2. Choose initial `rangeBps`2500 or5000 through full pool configuration. In mode1,
   ZZZ price `P` in ETH has endpoints `[0.75P,1.25P]` or `[0.50P,1.50P]` before
   outward ticks. Normal oracle/spot checks still use the actual raw pool ratio.
3. Review drift thresholds and cadence economically, including MEV/turnover and
   both widening and narrowing. Governance explicitly calls
   `setKeeperRangePolicy(pool,true,narrowBps,widenBps,interval,reviewHash)` with
   `0<=narrowBps<widenBps<2500`,600 seconds<=interval<=7 days, and interval at
   least the pool cooldown. Trigger/deviation must fit the narrower width.
   No default production thresholds or continuous-volatility claim is supplied.
   This optional automatic policy cannot be enabled while confirmation3's
   `requireReferenceExit` protection is enabled. Preserve the selected manual
   policy; relaxing reference protection would be a separate explicit governance
   decision, not an automatic workaround for a rejected setter.
4. Verify orientation, complete `keeperRangePolicy(pool)` and configuration/review
   hashes. The fingerprint binds all PoolConfig fields except desired width plus
   orientation. A changed non-width config makes selection unavailable until
   governance re-reviews it. `keeperRangeTarget(pool)` returns0 unless all policy,
   lifecycle, actual-position, cooldown and unapplied-tick checks pass. Malformed or
   failed dependency reads can revert; report unavailable, never coerce them to 0.
5. Enable reviewed keeper `adaptive_range` only on this matching version/runtime.
   It calls `Strategy.applyKeeperRange(pool)` with no width argument. The on-chain
   rule chooses2500 or5000; the fixed Strategy's Registry callback can change
   only width, never assets, recipient, feeds, pool flags or loss limits.
6. Selection and LP movement are separate confirmed transactions. The normal
   `Vault.rebalance` then applies ticks under its cooldown, price/close/swap/deploy
   and captured maintenance floor. Verify actual LP/ticks/center, retained value,
   unchanged shares and claims. Failed execution leaves the old physical LP and
   desired width pending; no automatic raw exit or repeated width selection follows.

To stop automatic selection, governance calls
`setKeeperRangePolicy(pool,false,0,0,0,bytes32(0))`; disabling needs no healthy
Oracle/venue. Disable off-chain scheduling too and recover any saved hash before
restarting. This does not cancel a broadcast selection/rebalance or restore a
previous physical range. To restore manually, disable policy, review full pool
config/orientation and use ordinary guarded rebalance. Pause maintenance/disable
pool operations for containment; funded claims retain their existing rules.

The rule measures current oracle displacement from the last applied center;
it does not observe every intervening price or prove sustained low volatility.
The keeper cannot choose arbitrary widths, bypass prices or guarantee always-in-
range LP. Polling and a target width are not a promised execution time.

<a id="configure-stop-and-recover-usd-pricing---2026-10-24"></a>

## Configure, stop and recover USD pricing


Current qualification remains blocked; no governance call follows merely from
finding a provider or quote. Review these points before preparing a new policy:

- ETH and fixedZZZ each need two reviewed USD sources, even for ETH-only input.
  The LP still contains ZZZ. Check exact ABI words, original timestamps, decimals,
  runtime/proxy controls and market/publisher independence at one pinned block.
- At16November API3 ETH read reverts; current base/subscription is not refreshed.
  Earlier13November inactive base/name observations remain dated. Activation,
  renewal and a reviewed round-compatible reader are separate work. Do not weaken
  Oracle round/age checks. Robinhood is absent from Pyth's documented sponsored
  EVM list: qualify a compatible authenticated publisher, gas funding, age alerts
  and recovery if choosing that Core service. Prior zero update-fee observations
  do not establish free data access or operation.
- The correct-chain outage policy remains unresolved; Chainlink no longer
  expands uptime feeds to new networks. Do not copy an Arbitrum address or
  fabricate an always-up observation.
- Qualify each actual swap direction and raw size, complete input consumption,
  price bands and current quote/transaction gas budgets. A tiny quote can be
  favorable yet cost more gas than its output. A zero-L gap can cross in one
  direction; unknown errors are unavailable evidence, not empty-pool proofs.
- The larger known market and selected destination still cannot jointly pass
  ordinary reference bands at the16November anchor. A favorable forward quote
  does not repair that mismatch or prove reverse liquidity. Registering a venue
  alone does not make it usable.
  Converter rules and native principal rules remain separate; wrapperzero
  cannot gain v3 after sealing, and current automated conversion is native-v4 only.
- Compare the two values used by `ZZZContributionPricing.finish`. With
  hypothetical lower $100 and upper $103, 3% source agreement can pass but
  97% of the upper value requires **$99.91** in each of marginal physical LP
  and net NAV. A tighter 2% venue limit can independently require **$100.94**
  of net NAV. Inspect actual integer floors and rounding, plus idle and caller
  minima. Requote or await better execution when a guard fails.
- Verify archive **state**, not just headers. The public RPC later refused an
  eleven-minute-old state while retaining its header. Use a separately qualified
  archive/trace provider; never merge a later observation into an older review.

Before admission, use the [16 November market qualification record](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/real-market-refresh-20261116/REVIEW.md):
two proxy addresses may share one aggregator, and a deployed Pyth Core may hold
stale data. Feed catalogs and old answers are candidate discovery, never a live
policy. The3% source agreement bound and3% contribution cap are different tests;
source spread consumes execution margin. Do not loosen one to hide failure of
another. Check both swap directions at actual sizes through the complete
operation: nonzero active L does not prove liquid ticks exist ahead. Preserve
the exact blocker/output and re-review at a fresh canonical block. A current
slot0 read has no last-trade timestamp; a fresh ETH update does not establish
recent ZZZ price discovery. Keep source truth, observed stored spot, rawL ranking
and usable external depth separate.

Before selecting a secondary ETH service, record who publishes/funds/renews it,
its actual product/reader compatibility, data/API and gas costs, age alerts and
outage recovery. Prepare reviewed source/route manifests only after that evidence
exists. The diagnostic candidate JSON deliberately has null policy fields and
empty routes; it is not configuration to install. Follow the governance steps
below, then verify full contributions and conversions with actual gas/fee budgets.
No service restart, updater installation or route admission follows from this
read-only refresh. [Service decision procedure](PRODUCTION_SERVICES.md#concrete-provider-requests).

LP balancing admits native ETH/fixedZZZ v4 venues only. Existing v3/WETH earned
conversion requires a nonzero reviewed immutable wrapper selected BEFORE seal,
wrapper and route admission, plus its own pricing; wrapper0 cannot later gain
that capability. Fresh7 automated conversion is currently native-v4-only.
Neither observation implies deploying, enabling a route, replacing an Oracle,
restarting a service or funding an updater. Use the existing call tables only
after the actual sources, terms and reviewed manifest are available.

The [pricing-V2 guard](PRICE_SECURITY.md) requires two independently reviewed USD
sources per priced asset. The old single-feed `setFeed` entry point is removed;
its instructions and deployed profiles are historical. Do not use one ETH/USD source plus one
ZZZ/USD source as redundant coverage for both assets.

1. Disable affected pool contributions with `disablePool(poolId,true,false)`;
   pause broader maintenance if necessary. Stopping does not require a working
   price source. Preserve pending hashes, holders' ledgers and all raw balances.
2. Review both exact chain/source addresses, runtime and proxy/implementation
   authorities, underlying markets/reporters, USD denomination, decimals, ages,
   disagreement bounds, outages and depegs. Independence IDs and review hashes
   record reviewed assertions; they do not prove independence by themselves.
3. Simulate the exact governance call `Oracle.setDualFeed(token,primary,secondary,
   maxDeviationBps,reviewHash)`. Each source tuple contains `source`,
   `expectedCodeHash`, `independenceId`, `maxAge`, `feedDecimals`. Source age must
   be 1-86,400 seconds; spread is 0-500 bps, with zero requiring exact agreement.
   Those are hard code bounds. The user selected **300 bps (3%)** for the
   intended configuration. Both current rounds must already pass admission.
   Actual source pairs and freshness settings remain unqualified.
4. Execute through existing immediate governance, then verify `DualPolicyRecorded`,
   `DualPolicyActivated`, `activePolicy`, `policyAt`, the full immutable policy and
   `priceBounds`. Confirm lower/upper values, both rounds and fingerprint. The old
   policy remains in history. Never promote observed hashes to approved pins
   automatically or remove a safety check to make a price appear available.
5. Refresh the schema17 release inventory with explicit `pricing_version: 2` and
   all20 helpers, including `Oracle.contributionPricing()` and its `oracle()`/
   `access()` bindings. Update reviewed API/preparation/earnings configurations,
   source proxy pins and service alerts at one confirmed block. Keep old deployed
   epochs and wallet journals on their original profiles.
6. Qualify the current governed activation/growth minima (default100/5USD) in actual token units through the full
   route and LP operation, including callback/round changes, depegs, divergence,
   outages/recovery and worst-case gas. Reopen only with complete validated pool
   configuration and qualified dependencies. Retain actual receipts/evidence.

Entry freezes prices and both contribution/venue limits before the original
source transfer and conversion. Callback changes, even a later tighter limit,
require a fresh review. Existing ETH/fixed-ZZZ compound remains incumbent backing,
never the new LP floor. Foreign-token LP compound is unsupported in fresh7; the
historical-value compatibility reads return zero. Source uncertainty
uses some of the captured execution budget: even agreement inside 3% can fail
the separate default 3% contribution execution floor. A failed quote does not authorize an
automatic cap increase, stablecoin peg, spot price or single-source fallback.

If either source fails, retain unavailable status and disable affected work until
both sources recover or governance independently reviews a new pair. Raw-unit
funded claims need no USD feed; the paused collective holder close
keeps its separate exact minima and no USD guarantee. Failed pools/tokens can
still prevent movement. See [preflight](PRODUCTION_PREFLIGHT.md) and
[raw recovery controls](GOVERNED_CUSTODY_HANDOFF.md).

Source, asset-decimals and sequencer reads use ProtocolPolicy.sourceCallGas(),
default500,000 and governed100,000–1,000,000, with exact ABI checks. Qualify actual
proxy gas before changing it; the optional Pyth reader has its own immutable
300,000 upstream cap and may require a newly reviewed adapter. Strategy
read snapshots last one planning call only; execution/final checks re-read. Raw
funded claims do not need USD prices. Public push-feed reads need no per-read
LINK transfer, but adapters, updates, RPCs and VRF can cost money; review each
actual product and upstream authority. [Price operating requirements](PRICE_SECURITY.md).


<a id="pending-15-minute-rebalance-confirmation"></a>

The [whole-operation assessment](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/normal-operation-design-20261029/REVIEW.md) explains the different
contribution, reserve, idle, harvest and maintenance paths. The implemented
[read-only keeper review](KEEPER_COORDINATION.md#read-only-operation-review) covers
rebalance, compound and harvest; broader operation adapters remain unfinished.
It reports known blockers and explicitly unavailable evidence, not a universal
execution approval. Do not infer a specific cause from stale health or a generic
simulation error, or replace raw need with sampled readiness.

For `harvest_custody_unavailable`, compare the pinned Manager `ticks(lpId)` and
PosM `getPoolAndPositionInfo(lpId)`/owner for both actual legs. Stored geometry
must agree; Manager/child ticks forward to the same packed PosM record, so
`geometry_sources_independent:false` is deliberate. This is custody/geometry
coherence, not an independent stored ledger. No price feed or active-range
condition is required merely to harvest.
The report exposes validated main/per-leg ticks and its ProtocolPolicy version.
Keep the journal and current profiles intact; a report is not a transaction or an
instruction to alter geometry. [Exact diagnostic scope](KEEPER_COORDINATION.md#read-only-operation-review).

### Configure rebalance confirmation

For repeated adjustments, follow the [holder cost comparison](LP_EXECUTION_POLICY.md#compare-repeated-adjustments).
Check each call at its own prices and the entire period at one common price
vector. The per-operation limit does not cap cumulative losses.

The daemon now honors saved maturity/cooldown/jitter deadlines instead of
always adding the full outer interval. A recent validated head plus
monotonic elapsed time estimates local wake-up only; actual chain reads
still decide eligibility. Unknown/expired local anchors use normal polling;
overdue blocked candidates retry reads at most60seconds later without a
one-second busy loop. Pending recovery/global-error backoff remain unchanged.
Known incident clears precede unrelated router metadata checks; submission
still validates reviewed runtimes/authority/lifecycle/simulation/cost/nonce.
The15-minute initial enrollment lead is600+300seconds, not a15-minute window.
This source change needs a reviewed matching stop/reconcile/install/restart
through the existing recovery procedure. Keep deployment/profile/config and
pending/nonce/spend journal; no journal migration, reseal or setter is needed.
No running service was updated. [Audit](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/confirmation-audit-20261104/REVIEW.md).

For fresh confirmation3, resolve `Strategy.rebalanceConfirmation()` from the
sealed Access Strategy. Verify Strategy/helper/Budget capability3, Budget
compound4 and exact parent/runtime bindings. The standalone helper resolves its
fixed parent through the sealed controller; it has no mutable parent setter.
Old deployments and journals retain their explicit historical profiles.

1. Governance calls helper
   `configure(uint32 secondsRequired,uint32 maximumGap,bytes32 reviewed)` with
   intended values `600,300,<nonzero review hash>`: ten minutes of sampled
   evidence and a strict five-minute maximum confirmed gap. Supported duration
   is 60 seconds–7 days; maximumGap0 stops sampled market-trigger readiness, otherwise at most half
   the duration. Construction starts gap 0, not a fabricated operating approval.
2. Verify `ConfirmationConfigured`, duration/gap/review and increased
   `policyRevision`. Every reconfiguration, including change-and-restore,
   invalidates old samples. Ordinary pause permits configuration; preparation,
   canonical lifecycle and principal exit retain their locks.
3. Use the reviewed keeper/API configuration, Budget4 and the complete
   fixed helper graph for that deployment. The older accounting7/ProtocolPolicy1/
   portfolio2/maintenance3/confirmation3/LP2/quality1 configuration cannot
   qualify V12. [Check keeper compatibility](#start-a-current-keeper-configuration).
   Match runtime pins and source, preserve pending/nonce/spend truth, and use
   controlled restart for local config/release changes. An on-chain setter alone
   normally needs no host restart. Preflight/health can validate policy during
   cooldown without relying on a bucket price or readiness read.
4. The source checks ordinary physical/reference 85% threshold conditions every
   240 seconds even during the hard12-hour cooldown. Paid ordinary observations
   enroll near `earliestCooldown - duration - maximumGap`: initially 15 minutes
   before eligibility, or immediately if already due. Earlier off-chain checks
   and fault/identity resets continue; no twelve-hour price history is inferred.
   Existing foreign/reset/acknowledged records and pending recovery retain
   priority. A deliberately deferred old window is not deleted; a stale sample
   restarts when an authorized observation is later confirmed.
5. Read helper `condition(bucket)`, `observations(bucket)` and `ready(bucket)` at
   one canonical block. Physical/reference same-side samples must persist for
   the configured duration with no recorded gap above300 seconds. A known maturity
   boundary may cause an earlier read. `needsRebalance` additionally enforces
   cooldown; a candidate during cooldown is not execution permission. Main-loop
   `interval_seconds` must be explicitly60–240; actual latency may still miss
   the strict gap. Qualify inclusion and gas; do not add grace to hide an outage.
6. A deliberate width/mode/active residual-geometry change has its manual sample
   exception after cooldown. Threshold-side diagnostics are unavailable for this
   repair; price/tick, custody and ordinary execution guards remain. Raw side1/2
   are pool-ratio directions: side1 means higher ZZZ-in-ETH price, side2 lower.
7. After readiness, the service saves one OS-random60–300 second delay, excluding
   the preceding chosen delay for that bucket. Continue checks/samples through
   the wait and recheck before submission. Routine top-ups/harvest do not redraw
   it; it is not a promise of forever-unique delays, secrecy or MEV protection.
8. Return inside the threshold, side reversal, changed physical/policy identity,
   stale gaps or relevant observed faults invalidate evidence/jitter. The worker
   persists a clear-only reset and confirms `resetObservation(bucket)` before
   renewal. Startup, observed pause and interrupted recovery preserve these
   requirements. A reverted reset or maintenance transaction cannot persist a
   deletion; recover the same hash and do not repeat an ambiguous action.

**If prices diverge after scheduling.** Read `marketSides(bucket)`, `observations(bucket)`
and `ready(bucket)` on RebalanceConfirmation at one confirmed block. Compare
the physical and reference sides with the saved observation, policy and current
main position. With reference confirmation enabled, either side alone is
insufficient. Large deviations can also revert `Strategy.needsRebalance(bucket)`
with `Slippage`. Treat a failed read as unknown and investigate the venue and
feeds. Never enter an emergency bypass just to clear this warning.

A return to matching prices can make `ready` true again before a reset lands.
If the keeper recorded a reset, let it reconcile any pending transaction first,
verify the canonical `resetObservation(bucket)` receipt and re-read the empty
record. A new qualifying window and saved delay are required. Do not copy
an old deadline or infer a clear from a failed transaction. The [isolated
disagreement check](../evidence/v12-market-risk-20261214/DISAGREEMENT.json)
verified that restart preserved the reset and separately simulated the clear. No
operating receipt was created.

Known confirmation renewal/reset deadlines follow pending recovery and precede
optional nonce users. Unrelated job failures remain isolated; global authority,
head or canonical-checkpoint faults invalidate known relevant windows. A canonical
clear acknowledgement prevents repeated paid no-op resets while awaiting a fresh
healthy read. Foreign nonempty evidence requires another clear; only the worker's
own new observation intent removes the acknowledgement atomically with pending
persistence. Never edit a journal, move its nonce or erase a saved intent to pass.

Sampled confirmation does not prove every price, fault or pause between checks.
It adds neither privacy nor profitable-execution guarantees. Hourly harvest,
funded claims and original pending recovery remain independent. To deliberately
stop new market-triggered sampled readiness, configure reviewed gap0. This is
**not a universal rebalance stop**: a deliberate mode/range geometry change has
its own cooldown-gated exception. To stop ordinary execution entirely, use the
appropriate global pause, keeper revocation or pool-operation stop and reconcile
pending transactions. Follow [the policy](LP_EXECUTION_POLICY.md#requested-rebalance-confirmation-buffer)
and [keeper coordination](KEEPER_COORDINATION.md); exact operating latency/gas
qualification and matching worker/checker rollout remain open.


### Set additional execution loss

For fresh `EXECUTION_QUALITY_VERSION()==1`, governance calls
`Strategy.setAdditionalLossBps(uint16 limit,bytes32 reviewHash)`. The initial limit
is 100bps (1%) beyond actual directional LP/protocol fees; allowed0-1000bps.
Zero is a strict economic limit, not a disable switch. Use a nonzero review hash.
This is separate from venue gross slippage, total contribution/maintenance loss,
converter policy and caller minimums; the strongest relevant floor always wins.

1. Resolve the sealed Strategy from Access, verify its runtime/Access binding and
   capability, read current limit/MAX/revision and actual directional pool fees.
   Reconcile pending keeper work before changing policy. Qualify fee/depth/price
   assumptions; raising the setting accepts more possible loss.
2. Simulate and call the setter from governance (or valid pre-seal bootstrap).
   Ordinary global pause and post-LP-exit buyback configuration are supported;
   preparation/canonical locks reject. No keeper authorization permits this setter.
3. Confirm `AdditionalLossLimitChanged`, getter and incremented
   `executionQualityRevision`. Reprepare unsigned reviews. Changing and restoring
   policy mid-operation fails its captured fingerprint; later transactions use
   current inclusion-time settings. Reviewed Entry maximum binds the contribution
   cap, not a frozen copy of this quality setting.
4. Fresh keeper/API configurations declare `execution_quality_version:1` with
   reviewed Strategy/Manager/helper runtimes and bindings. Historical absent/0
   profiles stay separate. For an off-chain config/release change, stop/reconcile,
   preserve the journal, verify pins/dry run and restart the actual reviewed
   service; an on-chain setter alone needs no process restart. Never relabel an
   existing immutable deployment or delete pending state to pass a capability check.

No installed service was changed. Direct Manager swaps/buybacks additionally
require a constructible configured target range through the full context check;
near TickMath bounds that can stop execution. Inspect configuration and simulated
failure instead of bypassing prices/floors. The LP reward converter retains its
own all-in conversion limit. Current royalties remain in their received currency
and have no converter. See [fee-adjusted quality](EXECUTION_QUALITY.md)
for exact fee/rounding scope, 2% gross-floor interaction and recovery boundaries.

### Qualify current routing gas and telemetry

Use the [Robinhood gas procedure](ROBINHOOD_GAS.md) for current chain/provider
limits and complete fees. The bounded11November read found a public RPC and
32M transaction/block execution parameters; the header's synthetic `1<<50`
is not usable capacity. Its900-block public history cannot serve lifetime
replay, and complete-operation call/estimate gas caps remain unqualified.
Keep explicit activation/transaction-policy2 full20% headroom and manual-LP/keeper25%
padding. Legacy policy1 retains its original advisory-padding behavior and12M cap.

The [complete-operation measurements](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/gas-feasibility-20261111/REVIEW.md)
now cover real main/both-leg harvesting, Compounder and ordinary single/hybrid
replacement. Controlled raw gas is0.66M/1.02M for harvest,10.68M compound,
13.45M single replacement and16.63M next two-leg replacement. Their keeper25%
margins are0.83M/1.27M,13.35M,16.81M and20.79M respectively; these are arithmetic
on call measurements, not target-chain estimates or approved settings. Entry
activation is now14.64M ETH/14.96M ZZZ in the original$1,000 fixture, still above
default12M. Requalify actual$100/$5 inputs, cohorts, venue count and complete fees.

The blocked holder-exit keeper example's `max_gas_limit:2500000` is not a qualified
current-maintenance budget. Earlier cold routing fixtures measured balance alone
at 2,590,680 gas (one venue) and 5,963,090 gas (four), before full maintenance and the
keeper's 25% estimate padding. These are historical fixture observations, not
current Robinhood limits or safe launch values. The keeper must refuse work above
its configured ceiling; **never widen caps automatically**. Qualify exact current
catalog/search/depth and complete operations, including network fee accounting,
then deliberately set limits and daily budgets, simulate and dry-run. Reconcile
pending work and preserve the journal before any config/release restart.

Fresh keeper health schema2 separates confirmed execution/quality metadata from
`rebalance_confirmation_health.policy`: a fresh latest canonical policy-only
block/hash/time, config/source/runtime pins, helper/Budget versions and bindings.
Enabled confirmation1/2/3 requires this record independently of quality1, even during
cooldown with compounding off. It proves neither sampled readiness nor continuous
history. `stopped` means gap 0; `incompatible_cadence` means a nonzero gap below 240;
`unavailable` retains any old observation explicitly as stale. These states
degrade active-principal health without cancelling independent harvest. After
explicit terminal `lp_exit_started:true`, health treats stop/cadence as
informational; real bindings and freshness remain required. Saved pending work is recovered before
any new policy/quality reads. Metadata failure cannot refresh `last_success_at`
and increments failures. Local source hashes identify files, not the running
binary or provider authenticity. Fresh
healthy_v2/dry_run_v2 statuses require the matching checker; an old checker must
fail closed. Roll out writer/checker together only after authorized operating
qualification, with original journals intact. Discovery/health may reuse reads
only at the identical block hash/config within one cycle; pre-signing validation
stays fresh. Gas refusals report estimate,25%-padded requirement and configured
ceiling/reason, without widening any budget. [Telemetry/recovery](KEEPER_RECOVERY.md)
and [verification](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/practical-improvements-20261028/VERIFICATION.md).
No installed service changed.

## Typed conversion and loss-limit operations

[Typed v4 route setup](TYPED_V4_ROUTES.md) covers new pools/routes, exact policy
fields, activation `routing_version: 2`, converter workers and failure/restart.
[Execution-loss controls](EXECUTION_LOSS_POLICY.md) supersede earlier fixed-cap
wording in this manual: default **3% / 1% / 3%**, immediate governance **0-10%**,
network gas separate. Never assume an old default is the current on-chain value.

| Change | Exact current control | Preserve / recover |
| --- | --- | --- |
| Contribution or maintenance limit | Budget `setLossLimits(uint16 contribution,uint16 maintenance)` | Read both current values; preserve the other when changing one. Captured per-operation policy and caller-reviewed maxima never relax automatically. The retired custody-approval floor is not a current control. |
| LP reward conversion limit | LP reward converter `setConversionLossBps(uint16)` | Keep stronger caller minima, fresh independent quotes and exact source/native backing. Royalties are claimed in original currencies. |
| Add v4 conversion pool | Parent `addV4Route(Policy)` | Static hookless exact-input, pinned manager/StateView/assets, immutable parent output; separate from principal pool admission. |
| Stop/reopen conversion route | Parent `setRouteEnabled(id,bool)` | Stop has no dependency reads. Reopen requires exact dependency validation. Reconcile submitted transactions before replacing worker config. |
| Read current LP conversion limit | Pinned LP converter `conversionLossBps()` and `MAX_LOSS_BPS()` | Read actual operating cap and hard maximum; never substitute old royalty-reporting fields or a guessed default. |

Verify previous/new events and getters, then regenerate current reviews. An
ordinary pause allows policy changes; preparation/canonical locks and reentry do
not. Caps are per operation, not cumulative. Other venue guards can still be
stricter than 10%; raising a cap does not bypass those guards or guarantee a swap.
The public site remains simulated and signing remains Anvil-only.

### Apply the total contribution3% policy

Fresh Budget defaults to300bps. Existing deployments keep their actual stored
value; source publication changes no chain. If authorized to adopt this policy,
read `Budget.contributionLossBps()` and `maintenanceLossBps()`, then governance
calls `setLossLimits(300,CURRENT_MAINTENANCE_BPS)` preserving maintenance. At
maintenance300 the tuple is `(300,300)`. Simulate, confirm both getters/events,
and prepare new wallet reviews. Previously reviewed caller maximum200 remains
stricter and is rejected before input movement; do not widen an old review or
edit its journal. No keeper restart is inherently required for an on-chain
getter change, but independently approved service/client ceilings and pending
work must be reconciled before new execution. Pool spot/per-swap/retained-value,
conversion1%, maintenance and additional-loss settings remain unchanged.

## Read input units and validity

The [complete source/input audit](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/operator-input-audit-20261116/REVIEW.md)
distinguishes92 governance/bootstrap/keeper/nominated actions from the complete
ABI's reads, holder rights and module/callback endpoints. The
[per-function inventory](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/operator-input-audit-20261116/INVENTORY.md)
and [moving-state/guard matrix](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/operator-input-audit-20261116/OPERATIONS_AND_RISKS.md)
provide authority, input source, invalidation, effect and recovery context.
This is source review, not proof that every combination was dynamically tested.

| Input | Obtain/interpret it | What can change before inclusion |
| --- | --- | --- |
| Full NFT ID | `NFT.tokenAtOrdinal(ordinal)`, then `ownerOf(id)` | Transfer changes authorized owner; an ordinal is not a token ID. |
| Logical bucket / physical LP | `Vault.nftBucket(id)` / `group(bucket)` / actual Manager portfolio | Replacement changes LP IDs; contribution increases main L. Never substitute bucket for LP ID. |
| Existing lower/upper | `Manager.ticks(mainId)` | Bounds stay fixed through swaps; current tick/sqrt price and required ratio move. Reread after replacement. |
| Stable geometry hash | `Manager.portfolioFingerprint(mainId)` | Excludes L so ordinary growth does not reset observations. It is not a physical emergency snapshot. |
| Physical custody hash | Selected operation's `emergencyCustodyHash` or `consolidationCustodyHash`; Manager `executionPortfolioFingerprint` | Physical L changes can invalidate it; consolidation also binds its nonce/epoch/control. Reprepare instead of substituting another hash domain. |
| Policy/review fingerprints | Exact policy getter or source-bound review producer | A review hash identifies evidence, not authority. Source/control/revision changes can require a fresh review even after values are restored. |
| Amounts / minima | ETH wei, authenticated token decimals, USD18, or raw L as the ABI requires | Added L for compound/same-main; new L for replacement/resume. Never sum different currencies or L across ranges. |
| Percentages / time | BPS over10,000; pool fees in pips over1,000,000; Unix seconds | The stricter independent venue/user/value/idle/source guards still apply. Gas is separate. |
| Gas / expiry | Exact returned gas and original review deadline | Two simulations reserve no state or nonce. Begin/allocation/distribution artifact expiry is off-chain only. |

Examples are templates, not current executable values. `$100` is
`100000000000000000000` USD18; `0.01 ETH` is `10000000000000000` wei;
`300` loss BPS is3%. A `10020` pool fee is1.002% LP fee before its actual
directional protocol fee. ZZZ raw amounts require its authenticated decimals.
Emergency mask bits **retain** checks;0 does not disable authority/custody or
make an impossible trade safe. The expanded call tables now show separate
per-field meanings and operation-specific examples even for the same struct.

After a source change adopt matching reviewed preparers deliberately; keep old
artifacts/journals unchanged. Recover the original pending hash before a retry.
Guarded rejection after a real market or custody change can be correct. Same-main
consolidation already reinvests atomically and modeOFF is applied; no second LP
call is required. Full replacement is a different action when geometry must change.

## Before every management operation

1. **Identify the deployment:** chain ID, controller, canonical lifecycle, sealed module addresses and code hashes from the reviewed [inventory](DEPLOYMENT_ADDRESSES.md). Read `canonicalState()`, `preparationActive()` and `paused()`. An old retired deployment is not a valid target merely because its explorer page still exists.
2. **Identify the object:** PoPL NFT token ID, mint ordinal, bucket ID, pool ID and physical Uniswap position ID are different. Read `Vault.nftBucket(tokenId)`, `group(bucketId)`, `bucketTotalShares(bucketId)` and the registry. The keeper operates on shared buckets, not 1,000 independent NFTs.
3. **Read before changing:** preserve the complete current struct, asset units/decimals, balances, shares, current parameters and pending work. Use a confirmed block and record its hash. Do not copy example addresses or raw-token thresholds into production.
4. **Prepare exact calldata with the ABI for that release.** Simulate from the actual authorized caller, including value, bounds and dependent operations. Use fresh deadlines and meaningful minimum output/liquidity. If state/configuration changes, simulate again. Simulation does not guarantee later execution or prevent MEV.
5. **Execute through the proper authority**, wait for the configured confirmations/finality, then check receipts, events, getters and economic balances. A submitted hash or successful multisig proposal is not a successful target operation.
6. **Update off-chain configuration and the operation record:** runtime pins, asset/route inventories, API/indexer/keeper configuration, frontend supported actions, review evidence and rollback plan. Never put keys, RPC secrets or runtime state in Git. Record failures and failed-transaction gas too.

### Use an explorer or a smart-wallet transaction builder

After an actual compatible deployment is verified, open its exact address on
the **deployment chain's** explorer, choose Write Contract and connect the
authorized wallet. The source candidate currently has no approved production
address. Obtain targets from the reviewed address inventory/module getters, not
search results or an example. A pool ID is32bytes; it is not a contract address.

For a governance EOA, the EOA submits directly. For a Safe, prepare the target
call in its Transaction Builder so the **Safe** is `msg.sender`; one Safe owner
calling the explorer from a personal account has no inherited authority. A
reviewed batch is possible only when that wallet preserves the authorized
caller for every call. The controller supplies no generic multicall executor.

1. Read the exact deployed versions/runtimes/controller, roles, canonical state,
   pool/bucket and physical IDs at one recorded confirmed block.
2. Use the [named-input catalog](#manual-write-input-catalog) and full ABI. Expand
   tuple fields in their ABI order. Token amounts, USD18, BPS, ticks, IDs and
   timestamps are different units. Keep large integers as decimal strings in
   JSON tooling; JavaScript numbers can silently round wei/USD18/liquidity.
3. Build a fresh review record, then simulate the **complete** intended target
   call from its real authority, with exact value and current state. A prior
   setter/pause may invalidate fingerprints; reread after it. Simulation cannot
   guarantee inclusion, later prices or protection against public ordering.
4. Check transaction value separately: the management setters, residual close,
   park, emergency, move and resume are nonpayable and send0ETH. Gas is separate.
   Funding operations have their own documented value/approval rules; they do
   not grant permission to spend principal.
5. Submit once, retain the hash, reconcile final receipt/state/events, then take
   the documented next or reverse step. An approved wallet proposal is not an
   executed call. Expired/changed requests require fresh inputs, simulation and
   wallet approval; never reuse an ambiguous broadcast as a new operation.

These interfaces do not calculate a ParkingRequest/EmergencyRebalance or choose
safe economic minimums for you. The [offline review helper](#prepare-and-check-an-offline-reviewhash)
supplies provenance and exact input ordering only, not a live transaction planner.

### How governance calls work

After sealing, the wallet returned by `Access.governance()` calls the governed
module **directly**. The module authenticates it through `Access.canConfigure`.
Before seal, that predicate admits **only the bootstrap** while preparation is
inactive; an unrelated governance wallet is not an additional setup authority.
After seal it admits current governance only in operating canonical state and
outside preparation. Read `isSealed()`, `bootstrap()`, `governance()` and
`canConfigure(caller)` rather than assuming two wallet addresses are the same.
Special functions such as propose/accept governance and pause have their own
explicit permissions, as shown in the input catalog.
The controller has `GOVERNANCE_VERSION=2`; it has no scheduling, generic forwarding
executor or Timelock roles. If governance is a Safe, its owner uses the Safe's
transaction flow so the Safe itself is the target caller; that owner's personal
account does not inherit the Safe's authority. A governance EOA calls directly.
Review exact target, value, calldata and wallet nonce, simulate from that wallet,
then verify the finalized receipt and resulting getters. **There is no governance
waiting period.** A wallet proposal is not an executed target call. Cancel or
replace an unexecuted proposal using that wallet's own supported process; do not
retry a confirmed successful call. Lifecycle/preparation guards still apply.

To change the governance wallet, the current wallet calls
`Access.proposeGovernance(candidate)` and the candidate calls
`Access.acceptGovernance()`, with no cooldown. Verify `GovernanceAccepted`, the
new getter and zero `pendingGovernance()`. Proposing zero cancels a pending
handover; the current authority remains until acceptance. Both calls require
operating canonical state and inactive preparation. Keeper/guardian grants and
the separately governed future mint recipient do not change. A pending
recipient can still accept. [Check independent grants and nominations](#transfer-authority-without-leaving-old-grants)
before and after acceptance. See [governance semantics](GOVERNANCE.md)
and [controller source](../src/ZZZAccessController.sol).

## Authorities

| Authority | Management action | Rotation/recovery |
| --- | --- | --- |
| Governance wallet | Direct governed configuration, custody changes and replacement admission | Verify `governance()` and the wallet's own signers/threshold. Rotate via `proposeGovernance` then candidate `acceptGovernance`; zero proposal cancels. Changing owners/threshold of the same Safe uses that Safe's own process. No controller-admin recovery exists if governance is lost. |
| Guardian | Direct `AccessController.setPaused(true)` | Governance uses `setGuardian(address,bool)`. A guardian cannot unpause, choose a new pool, withdraw LP or repair lost governance. |
| Keeper | Eligible bounded maintenance; cannot approve or execute discretionary custody exits or same-pair pool moves | Governance uses `setKeeper(address,bool)`. Isolate/revoke a compromised signer, reconcile its pending transactions, then qualify a new signer and state. No salary, gas reimbursement or bounty is automatic. |
| Bootstrap | Initial bindings and sealing | `bind` and `seal` only before sealing; bootstrap is erased. Do not retain deployment keys as a supposed recovery backdoor. |
| Mint recipient | Receives future paid SeaDrop mint proceeds net of the actual platform fee; team mints are free. OpenSea acceptance remains open | Governance proposes through ProtocolPolicy, candidate accepts; zero cancels. Old payments and protocol rights never move. |

Roles can technically share an address, but this combines their compromise and availability risks. Immediate governance can approve unsafe dependencies or harmful replacement code; role separation and independent transaction review are operational defenses, not an on-chain delay. If every required governance authority/key is lost, there is no hidden admin recovery. Preserve reviewed multisig recovery arrangements before launch.

### Revoke and replace a keeper key

Keeper-only operations require an authorized keeper address. Harvesting and
metadata notifications are intentionally permissionless under their own guards;
their success does not prove keeper authority. The extra software
rule that waits near/outside the adjustment threshold or during pending geometry
remains **service-only by the operator's explicit decision**. An authorized key
using other software can ignore that extra rule where the contracts permit;
contract authorization, cooldowns, financial guards and atomic rollback remain.

For a compromised limited keeper key, use the separate uncompromised governance
wallet:

1. Pause ordinary operations with `Access.setPaused(true)` if the incident calls
   for it. Confirm the receipt; pause blocks both ordinary compound and harvest,
   while funded holder claims remain separate.
2. In the operating sealed lifecycle, call `Access.setKeeper(oldKeeper,false)`.
   Confirm `KeeperChanged(oldKeeper,false)`, `keepers(oldKeeper)==false` and
   `keeperAuthorized(oldKeeper)==false`. This setter works while paused. During
   reversible canonical preparation, configuration is locked: pause first and
   review the exact preparation cancellation before changing roles. Frozen or
   retired systems do not regain operating authority just to rotate a key.
3. Reconcile every pending hash, nonce and spend record. A transaction ordered
   before revocation can still execute; revocation does not undo a mined result.
   Do not delete a journal, guess nonce adoption or resend an uncertain action.
4. Qualify the replacement wallet and reviewed keeper release, then call
   `Access.setKeeper(newKeeper,true)` and verify its mapping/authorization.
   Configure the reviewed sender and a separately reviewed state identity; never
   relabel an old sender's journal. Fund gas and use the documented controlled
   service restart/adoption procedure. Source publication itself changes nothing
   running.
5. Review remaining incident causes, then governance may call
   `Access.setPaused(false)`. A new key does not reset cooldowns, observation
   evidence, liabilities, LP geometry or NFT shares. Verify old-key rejection
   and inspect new-key readiness before resuming work.

#### Pending transactions during keeper-key replacement

Revocation changes authorization at execution; it does not cancel a transaction
or undo an earlier result. Order transactions by their canonical block and
transaction index, not the time a wallet showed “submitted.”

| Old transaction outcome | Required treatment |
| --- | --- |
| Included successfully before revocation, awaiting confirmations | Recover that same hash under the old sender/configuration and original fee review. Verify canonical inclusion and confirmation depth; record its actual cost and authenticated maintenance clock. Revocation does not reverse it. |
| Keeper-only call executes after revocation | Its authorization fails while the old key remains revoked. Recover the actual reverted receipt and paid gas; do not mark maintenance successful or send the same operation again automatically. |
| Permissionless call executes after revocation | Revocation alone does not block it. `Vault.collectFees` is permissionless while its lifecycle/pause guards permit. Verify the actual receipt rather than expecting `Unauthorized`. |
| Pending, absent receipt, or saved intent without a known hash | Preserve the exact intent, hash/nonce evidence and original spend review. Resolve the existing submission; do not erase it, manufacture a receipt or blindly resend from either key. |

Stop and fence the entire old service group, including its signer children and
automatic restart paths. An active Cast may already have submitted; reconcile
its outcome after stopping. A file lock protects cooperating processes using the
same local lock, not a second host or someone holding the key. On-chain revocation
and old-host/credential isolation are separate controls.

The replacement uses its own reviewed sender, keystore, configuration and new
state/health/lock paths. Never relabel the old journal or copy its nonce/receipt
anchor into the new identity. For an unused new wallet, explicit dry-run state
initialization requires zero confirmed and pending nonces and no existing state;
a used wallet needs independently reviewed reconstruction instead.

Keep both histories. Review old actual costs, unresolved maximum fee commitments
and the new wallet's proposed work against the operator's same-day spending
approval. Each journal enforces its own configured cap; rotation does not
automatically aggregate several wallets' spending or grant a fresh project
allowance. Never edit historical `spent` entries to make a new review pass.
Verify old-key rejection on a genuinely keeper-only function, new-key authority,
matching deployment/source pins and a fresh dry run before the reviewed restart.
NFT ownership, shares, earned rewards and on-chain timing do not reset.

**Check the observation window during cutover.** At the same confirmed block
check both `keepers(address)` and `keeperAuthorized(address)` on Access for
both keys. A lifecycle restriction can hide a grant. Require the revoked key's
mapping to be false. Simulate a protected call to verify rejection in an
otherwise eligible state. Collection can still succeed from a revoked address. For each active bucket, read
`RebalanceConfirmation.observations(bucket)` and `ready(bucket)`. The contract
can accept a newly authorized key against the previous sender's ready window.
The maintained keeper requires a clear on first seeing nonempty prior evidence.
Resolve old pending work and preserve the reset across restarts. Confirm the
clear before collecting fresh samples. If the role, reset or receipt is
uncertain, keep automatic submissions stopped.
[Five settlement scenarios](../evidence/v12-rotation-20261214/INDEX.json)
and [projected role changes](../evidence/v12-market-risk-20261214/INDEX.json)
exercise separate parts of this procedure.

The [isolated Ubuntu record](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/ubuntu-key-rotation-20261124/REVIEW.md)
verifies the revocation-before-execution branch and separate replacement journal.
Recovery can clear the original pending hash and book reverted gas, then the same
cycle can correctly report unauthorized new work. Check durable state and receipt
logs; do not interpret that final role error as permission to resend. Recovery
without old encrypted signing files and full supervisor/off-host fencing remain
separate. Revoking a protocol role does not secure the compromised EOA itself.


One human may operate both roles, but reusing the same signing key removes this
recovery separation: compromised governance can grant authority again. There is
no hidden administrator that repairs lost or compromised governance.

<a id="deep-cleanup-review---2026-10-25"></a>

Monitor `GuardianChanged` and `KeeperChanged` from the controller's deployment
receipt, including initial grants, then reconcile their stored mappings with
canonical complete history. Older controllers without initial events require
constructor/call evidence. These events add visibility, not authority.


## Range and strategy

**You can change the supported strategy's parameters after sealing**, without replacing contracts. You cannot replace the algorithm itself by updating a number.

### Example: change the width

`rangeBps` is the approximate half-width around the independent oracle reference, with outward tick rounding. Its units follow explicit Strategy orientation: mode0 raw token1/token0 (historical); mode1 token0/token1 (ETH per ZZZ here). Read the configured mode, not the token label alone. It is not half the capital or an unchecked spot-centered range.

| Intended interval at reference price P | `rangeBps` | Example at P = 1 |
| --- | --- | --- |
| +/-50% | `5000` | 0.50 to 1.50 |
| +/-25% | `2500` | 0.75 to 1.25 |
| +/-20% | `2000` | 0.80 to 1.20 |
| Total width 20%, meaning +/-10% | `1000` | 0.90 to 1.10 |

1. Read `PoolRegistry.get(poolId)` and copy the **entire** `PoolConfig`, including its real venue key. Change only intended settings. Use `configureNative(config)` for supported native ETH/fixedZZZ fee tiers; generic ERC20 LP admission is removed. Current accounting7 retains the real zero ETH currency; do not substitute WETH or change slot ordering.
2. Check the dependent bounds below, oracle freshness, current price/spot difference, target ticks, actual swap costs and expected gas. Review narrower-range out-of-range exposure and turnover. Simulate the new configuration and maintenance on a fork at the same state before approval.
3. Governance executes the configuration. This **does not immediately close/reopen LP**. Inspect `Strategy.rangeUpdatePending(bucketId)` and `needsRebalance(bucketId)`.
4. The authorized keeper submits `Vault.rebalance(bucketId,minimumLiquidity,deadline)` when cooldown and guards permit. A width mismatch can trigger it even at a flat price. Fresh confirmation3 uses 240-second condition checks; historical ten-minute polling is not its operating schedule or a guaranteed rebalance deadline.
5. Verify the new physical LP ID/ticks/center, retained value, attributed idle, unchanged NFT shares and continued claims. A successful replacement clears the width mismatch. A revert preserves the old position and leaves the desired change pending.

Before execution, restoring the actual main's old width may clear that width
mismatch, only if no portfolio geometry revision remains pending. An ordinary
85% threshold candidate may still qualify after its sampled window and cooldown.
Mode/active geometry revisions are monotonic: changing and restoring the mode
does not cancel their pending replacement. After execution, reverting the width
requires another valid configuration/replacement, with new costs and cooldown.
Stop/reconcile in-flight keeper work around changes: a transaction is not bound
to an earlier off-chain review hash. See [range application](RANGE_POLICY_UPDATES.md).

The fresh [optional portfolio source](OPERATOR_MANUAL.md#portfolio-management-controls)
implements a main plus at most one residual. Scoped local actual-core integration
passes; live production qualification remains open. Historical deployments keep their own behavior;
never set legacy `triggerBps` to 8500 or use emergency as a routine substitute.

### Operator-selected LP policy

Fresh Strategy maintenance3, PortfolioPolicy2, Confirmation3 and Budget compound4
implement the [current source policy](LP_EXECUTION_POLICY.md). Choose main width
manually; disable on-chain automatic policies and local `adaptive_range.enabled`.
For the intended initial settings, use orientation1, `rangeBps=2500` or `5000`,
`minRebalanceInterval=43200` and
`maxPositionUSD=1000000000000000000000000` ($1m cumulative contributions per NFT,
USD18). Review/copy the entire actual native PoolConfig and preserve other guards.
These values are intended configuration, not an installed release or depth proof.

Ordinary market adjustment begins at 85% of actual centre-to-main-boundary
ZZZ-in-ETH price distance on the same physical/reference side, with the sampled
window and hard cooldown. A deliberate width/mode/active geometry request may
apply after cooldown while the old main is still active. `triggerBps` is a retained
legacy field, not this threshold or a 1% centring tolerance. Contributions keep the
actual main/residual portfolio and do not recenter it or reset the clock.

The source keeps four-minute condition checks during cooldown, enrolling paid
ordinary samples only near `earliestCooldown-duration-maximumGap` (initially the
last 15 minutes). Once ready, it saves one 60–300 second jitter while continuing
samples. A failed/ambiguous operation retains normal recovery/backoff; downtime
never replays missed rebalances. [Configure observations](#configure-rebalance-confirmation).

On-chain settings are read fresh and normally need no host restart/reseal.
Lowering a cooldown can make existing custody due sooner; it does not reset its
clock. Local source/config/version/runtime changes need a controlled matching
restart with original journal/pending/nonce/spend state preserved. Never relabel
an accounting4 service or deployment as profile7. Publication does not perform
an operating rollout or change the existing Anvil chain.

#### Review a proposed trigger or cooldown change

Keep the **85% / 12-hour** baseline pending selected-pool qualification. In the
[matched V12 comparison](LP_EXECUTION_POLICY.md#matched-v12-strategy-comparison)
waiting for 90% helped on two paths and hurt on two. The 48-hour alternative
once looked better solely because it still owed a rebalance.

**Before changing the trigger, check the ability to trade.** The
[historical comparison](LP_EXECUTION_POLICY.md#historical-eth-and-zzz-replay)
used real swaps but simulated the extra positions. The 0.1 ETH example
favored 85% / 12h in four of five paired timer sequences. At 1 ETH only
one of 15 full-period arms completed a replacement. A longer cooldown
cannot create missing depth.

- From the repository root, `python -B rehearsal/v12-history/review.py`
  checks the published input fingerprints, currency order, volume, elapsed
  exposure, replacement thresholds and closing books offline. To reproduce
  the paired model, run `python -B rehearsal/v12-history/compare.py`.
  It compares against the existing result and stops on a mismatch. Neither
  command uses a signer, provider, keeper journal or live configuration.
- Inspect [the raw comparison](../evidence/v12-history-20261214/COMPARISON.json).
  Match `budget_wei`, `width_bps` and `seed` across arms. Balances are
  [ETH wei, ZZZ raw units] with 18 decimals each. Divide `seconds.main_out`
  by 3,600 for hours. `checks` counts observations. `failures` counts
  hypothetical refused replacements by final solver check. They incurred no
  network fee here. A positive `end_local_side` flags a local trigger even
  if the other market or timer would prevent execution.
- On the eventual pool, capture both position IDs, actual ranges, fee
  settings, spot and both reference sources at one confirmed block.
  Exclude both legs from available swap depth. Simulate both directions
  for expected total inventory and larger future sizes. Confirm the full
  input, output floor, spot, new main and residual amounts, idle, loss and
  gas margins. Record actual costs, missing observations and retry time.
  A stale mark, empty book or refused quote calls for a fresh read and
  route review. Preserve the existing LP and all safeguards. The historical
  hooked observer is ineligible for automatic adoption.

1. Compare the same starting NFT books, absolute market prices, external
   depth, raw contributions, receipt timing and fees. Record both legs,
   idle, compound and funded LP claims once per bucket. Compare at the same
   closing marks. Track gas and failed calls separately. Flag an inactive main,
   cooldown, pending geometry or unfinished confirmation. Continue through
   the next eligible adjustment before calling a delayed expense a saving.
2. For a separately approved policy change, stop new keeper work, resolve
   submitted intents and read the policy, pool, positions and observations
   at one confirmed block. Simulate one change and recheck all inputs before
   execution. Only governance can change these settings.
   - **Global threshold.** Read `PortfolioPolicy.thresholdBps()`. The trial
     used `setTriggerBps(9000, reviewHash)` for 90%. The hash must identify
     this reviewed change. Do not edit the pool's legacy `triggerBps`.
   - **Pool cooldown.** Read `PoolRegistry.get(poolId)` and change only
     `minRebalanceInterval` in the complete tuple. The trial used 172800
     seconds. Simulate `PoolRegistry.configureNative(fullConfig)`.
3. Check the confirmed receipt, revision, full configuration and unchanged
   position IDs. Re-evaluate the clock from the last actual replacement.
   Confirm any required observation reset and obtain fresh evidence and
   jitter. Dry-run the matching keeper before resuming. No contract reseal
   or code restart is needed solely for a fresh on-chain read.
4. To reverse an approved change, re-read the current state and restore only
   the reviewed prior field. A threshold reversal needs its own review hash.
   Reducing the interval can make work due immediately. Never restore an old
   schedule, nonce or full tuple over intervening changes.

### Optional main and residual mode

Resolve `Strategy.portfolioPolicy()` and verify the exact policy/runtime/Access
binding, its Strategy parent, `PORTFOLIO_VERSION()==2`, trigger/revisions and the
actual `Manager.secondaryId(main)`. `ZZZLPPositionExecutor` is a fixed typed
contract child, not another human operator or a general executor. Validate its
immutable Manager/core/state/PosM/Permit2/router graph and the Balancer math child.

| Governance call on PortfolioPolicy | Inputs and result |
| --- | --- |
| `setMode(bytes32 pool,bool enabled,bytes32 reviewed)` | Reviewed admitted native ETH/fixed-ZZZ pool; true requests main+optional residual, false requests single main. Nonzero review hash. Updates desired mode and geometry/global revisions, emits `PortfolioModeConfigured`; does not move funds. Same-value mode requests revert. |
| `setTriggerBps(uint16 next,bytes32 reviewed)` |1–10000, initial 8500. Percentage of actual centre-to-edge ZZZ-in-ETH price distance. Emits `PortfolioTriggerConfigured`, advances global revision and invalidates samples/reviews; it does not create a manual geometry exception. |
| `configureResidualSide(bytes32 pool,uint16 next,bytes32 reviewed)` |1–10000, default 5000 uses half the corresponding main side in price distance;10000 remains the reviewed full-side option. With main50–150 around100, ideal residual75–100 or100–125 before spot gap/rounding. Emits `ResidualSideConfigured`; geometry advances when mode is enabled, global revision always advances. An unused setting while mode is off does not force a single-mode trade. |

1. Inspect current main and residual IDs/owners/ticks/liquidity/amounts, complete
   NAV, fees/reserves, desired mode and `geometryRevision(pool)`/
   `appliedRevision(main)`. Simulate the exact setter from governance and record
   the nonzero evidence commitment. No principal is sent to the policy helper.
2. Verify getter/event/revision, then `configurationPending(bucket)` and the
   aggregate `Strategy.rangeUpdatePending(bucket)`. A deliberate geometry change
   awaits the hard cooldown and guarded `Vault.rebalance`; it is not immediate.
3. In hybrid mode that operation closes the old one/two legs and rebuilds a main
   plus at most one useful one-sided residual. It seeks only the swap needed to
   meet the main floor among bounded reviewed samples. At the final captured
   price vector, actual main must meet minimumMainBps(pool), default60%, and the residual
   stays below its complementary ceiling, including attributed idle in the denominator.
   Governance can raise that main floor to9999bps; use single mode for100%.
   The captured maintenance idle cap (default5%) and loss guards remain separate.
   No residual allocation or continuous60/40ratio is promised.
4. The residual starts beyond spot by at least residualGapSpacings(pool) full tick-spacings on its main side;
   rounded geometry, useful size and actual inventory may leave no residual.
   It can later fill, unfill or become mixed. It remains accounted until the next
   whole adjustment; no unbounded additional positions are created.
5. Disabling mode leaves every live residual valued and harvested until a safe
   atomic merge succeeds after cooldown, or governance performs the separate
   [residual-only close](#close-only-the-second-position). Failure leaves old
   custody/rights intact. Do not hide an auxiliary ID in configuration.
   Mode/active geometry revisions are monotonic: flip-and-restore does not cancel
   pending replacement even if visible values match again. A pure width restored
   to matching ticks can cancel only its own mismatch, not a pending portfolio revision.
6. Confirm the successful operation's actual one/two Vault-owned IDs, applied
   revision, token amounts, unchanged NFT shares/rewards, retained backing, idle
   and new clock. On-chain settings need no service restart; matching fresh local
   source/config needs controlled rollout. Preserve submitted transaction truth.

#### Applying ON → OFF through ordinary keeper operations

For the pool and review commitment described above, governance calls
`PortfolioPolicy.setMode(POOL,true,reviewHash)` to request hybrid mode, or
`setMode(POOL,false,reviewHash)` to request single-main mode. Confirm the setter
receipt, desired mode and pending geometry revision. This call moves no funds.

Before retrying a geometry change, reconcile the original receipt and read
`PortfolioPolicy.geometryRevision(pool)`, `appliedRevision(mainPositionId)`
and `configurationPending(bucket)` together. While residual mode is enabled
even a repeated same-value `configureMainAllocation` or `configureResidualGap`
increments geometry revision and can schedule a replacement. A pending
configuration is a reason to check execution, not to submit the setter again.

The keeper applies the request through a successful ordinary `Vault.rebalance`
only after the configured hard cooldown—initially **12 hours since the last
successful replacement**—and a newly saved **60–300-second random delay**.
A deliberate mode change has the documented exception to the **600-second
sampled market-trigger window**; it does not bypass cooldown, prices, execution
limits or custody checks. A failed attempt leaves the requested change pending.

After switching ON, inspect the actual IDs: useful inventory and geometry may
produce one main plus one residual, or validly leave only the main. The main's
minimum60% allocation applies at replacement; no continuing exact60/40 ratio is
promised. After switching OFF, both existing legs remain valued and harvested
until a successful atomic merge closes them and creates one active main.
A subsequent ordinary merge still waits its own full cooldown and fresh delay.

Changing on-chain mode needs no keeper restart. Keep the matching reviewed
software/configuration, recover pending transactions first, and verify actual
positions and applied revisions after confirmation. The [Ubuntu hybrid
rehearsal](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/ubuntu-hybrid-20261124/REVIEW.md) records its executed cases
and limits; it is not production or continuous-market approval.

`portfolioAmounts(main)` is the sum of actual token amounts; never add raw
liquidity across ranges. Stable `portfolioFingerprint` excludes liquidity so
normal contributions do not reset samples. Custody reviews use the separate
liquidity-sensitive `executionPortfolioFingerprint`. Parking/move/holder return
must close both legs; canonical export requires no live residual. [Profile](POSITION_V7.md),
[range guide](RANGE_POLICY_UPDATES.md), [current source qualification](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/optional-portfolio-20261030/VERIFICATION.md).

Every ordinary replacement, including single mode, checks that the new main
is physically active before and after mint/refund callbacks. Narrow inverse-price
bands and admitted reference deviation can otherwise create an inactive main
despite good USD retention. A rejection rolls back both legs. Simulate the exact
configuration and candidate; review width/venue/reference validity rather than
automatically widening loss caps. The explicit paused-governance emergency is a
separate manual procedure, never a keeper fallback. Initial/growth outside-range
policy is unchanged. [Audit and remaining route-ranking limit](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/day-audit-20261031/REVIEW.md).

### Portfolio creation contexts

| Action | Can create a new residual? | Timing/control boundary |
| --- | --- | --- |
| First activation, growth, standalone compound | No; initial main or main increase only. | Entrant/compound rules remain separate. |
| Ordinary Vault.rebalance | Yes when desired mode ON, useful excess and feasible geometry. | Configured on-chain cooldown(initial12h), applicable sampled evidence; automation also waits jitter. Manual geometry has its explicit sample exception. |
| Governance moveFunds/resume | Yes under destination mode ON. | Live governance custody operation; no ordinary keeper timing gate. Normal financial/custody/deployment guards remain. |
| Paused emergencyRebalance | No; one explicit emergency main. | Governance manifest selects optional financial checks; desired mode is not changed. |

A useful-size skip or zero representable residual liquidity can validly leave
mode ON with one main. Infeasible positive geometry instead reverts. The global
activeSecondaryCount counts registered legs even when filled/outside; it is not
a count of fee-active ranges. At count4, a normal replacement first closes its
old residual before adding its new one, so it needs no fifth slot.

See the complete [market/lifecycle/recovery matrix](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/residual-lifecycle-20261106/LIFECYCLE.md).

### Portfolio management controls

This is the single operator procedure for the main and optional residual.
Both physical positions use the **same ETH/ZZZ pool** and remain Vault-owned,
attributed to the same NFT shares. A single concentrated position uses the
ratio required by its current price and ticks, **not necessarily50/50 USD**.
The hybrid60/40 limits describe allocation between positions at replacement,
not the token ratio or a continuously maintained allocation.

The [configuration section above](#optional-main-and-residual-mode) owns exact
PortfolioPolicy inputs, geometry and revision semantics. Inspect both actual
positions and desired settings before choosing an operation below. A matching
accounting label does not add a new write capability to historical deployments.

| Intent | Wallet and exact function | Effect |
| --- | --- | --- |
| Allow a residual | Governance → `PortfolioPolicy.setMode(pool,true,reviewHash)`. | Enables future guarded whole adjustment; creates no LP immediately and does not force a40%residual. |
| Stop future residual creation | Governance → `PortfolioPolicy.setMode(pool,false,reviewHash)`. | Immediately changes desired policy. Existing residual remains accounted until explicitly closed or consolidated. |
| Close only the residual now | Pause; governance → `Migration.closeResidual(ParkingRequest)`. | Harvests both legs, burns only the registered residual and attributes its actual ETH/ZZZ to the same bucket's idle. Main ID/ticks/liquidity/centre/clock and NFT shares remain unchanged. No swap or external payout. |
| Consolidate through ordinary upkeep | Set desired modefalse; a keeper-granted wallet → `Vault.rebalance(bucket,minimumLiquidity,deadline)` when ready. | Closes both, balances inventory and opens one main. Retains cooldown, price, execution and liquidity guards. A governance wallet needs a keeper grant for this ordinary function. |
| Consolidate urgently before cooldown | Pause; governance → `Migration.emergencyRebalance(request)`. | Always closes the whole current portfolio and creates one explicit emergency main. Select retained checks in the reviewed manifest. Does not automatically change desired mode. |
| Stay single after emergency consolidation | Governance sets modefalse **before** preparing/signing the emergency review. | Prevents a later ordinary adjustment from creating another residual. |
| Re-enable after closing it | Governance sets modetrue; use the next eligible guarded whole adjustment. | Existing unused principal remains included; a new residual can be created with actual inventory and approved geometry. |
| Reapply geometry when mode is already enabled | Governance → `configureResidualSide(pool,currentSideBps,reviewHash)`. | Same-value width review intentionally advances enabled geometry so the next guarded whole adjustment after cooldown can rebuild it. No artificial mode toggle or cooldown bypass. |
| Stop all LP without a swap | Governance → paused [parking](CUSTODY_PARKING.md). | Closes both legs into Vault-attributed idle; both optional raw floors may be zero. Later ordinary resume is guarded; paused emergency redeployment can bypass optional guards. |
| Permanently end LP and return principal | Governance → [collective holder exit](HOLDER_COLLECTIVE_EXIT.md). | Irreversible; closes both legs and returns actual ETH/ZZZ to NFT holders, while old rewards, future royalties and transfers remain. |

Every governance write requires a fresh nonzero review commitment where specified.
Governance is the user's authority, not the automated keeper. The sending wallet
or Safe execution pays network gas; principal does not pay an operator bounty.

#### Close only the second position

Use this when its inventory/range is no longer wanted but the main should remain
untouched. A residual that has filled or become mixed is still closable: the
receipt may include **both** ETH and ZZZ. Its historical one-sided label does not
restrict the returned assets.

1. Reconcile existing pending keeper/manual transactions and stop conflicting
   scheduling through the authorized operating procedure. A host stop or pause
   does not cancel a transaction already broadcast. Preserve journals and recover
   the same transaction hash rather than submitting a duplicate.
2. Governance calls `Access.setPaused(true)`. Verify sealed/current canonical
   operation, no preparation/import/retirement and no terminal LP exit. Claims and
   transfers retain their own existing permissions.
3. Read `PortfolioPolicy.enabled(pool)`. If it is true and the desired long-term
   policy is one position, call `PortfolioPolicy.setMode(pool,false,reviewHash)`
   first. The setter is available while paused; do not repeat it when the value
   is already false because same-value mode requests revert. If left enabled,
   closing the residual does **not** disable its future recreation at a later
   eligible whole adjustment.
4. Check `RESIDUAL_EXIT_VERSION()==1` on the exact reviewed Migration, Vault,
   Manager and typed position executor. Verify their code hashes, reciprocal
   bindings and the actual nonzero residual ID. A matching accounting version
   alone does not prove this new write is supported.
5. Prepare the same typed `Migration.ParkingRequest` shape used by raw parking:

| Field | Reviewed input |
| --- | --- |
| `bucketId`, `poolId`, `lpTokenId` | Exact current shared bucket, same ETH/ZZZ pool and actual main LP ID; not the individual NFT ID or residual ID. |
| `totalShares`, `depositUSD` | Exact current bucket shares and recorded contribution value. These are identity checks, not a request to rewrite either. |
| `custodyEpoch`, `nonce` | Current `Migration.custodyEpoch(bucket)` and shared `parkingNonce(bucket)`. |
| `token0`, `token1` | Native ETH zero address and the deployment's fixed ZZZ, matching the actual admitted ordered pair. |
| `minimum0`, `minimum1` | Raw minimum principal receipts from closing **only the residual**, excluding existing idle and harvested fees. ETH uses wei; ZZZ uses its reviewed decimals. Both may deliberately be zero for a raw governance close. Any positive floor remains binding; use fresh simulation when retaining output protection. |
| `deadline` | Unix seconds; inclusion must satisfy `now <= deadline <= now+600`. |
| `reviewHash` | Nonzero hash of the reviewed exact operation and supporting evidence. A hash records review intent, not review quality. |
| `portfolioHash` | Current `Manager.executionPortfolioFingerprint(main)`, including both physical IDs/ticks/liquidity. |

6. Simulate the exact governance sender and full Migration call at fresh confirmed
   state. Check both-leg fee collection, exact residual burn, raw minimums,
   main preservation and reserve backing. The transaction is nonpayable; no ETH
   contribution or approval is required. Use the real post-close receipt
   estimates, not total portfolio value, for `minimum0/1`.
7. Governance calls `Migration.closeResidual(request)` once. No keeper grant is
   required, no address can be chosen to receive principal and no swap occurs.
   A failed harvest, token call, burn, minimum or postcondition reverts the whole
   transaction, including fee allocation and nonce/association updates. Gas remains
   spent on a reverted transaction.
8. Confirm the successful canonical receipt and `ResidualClosed` event. Verify:
   residual association0 and burned old auxiliary ID; unchanged main owner/key/
   ticks/liquidity, centre, rebalance clock, shares and deposit; exact attributed
   idle increases; no reserve or unclaimed-reward diversion; incremented shared
   parking nonce and custody epoch. The protocol stays paused until separately
   reviewed unpause. Refresh policy/sample evidence and reconcile service state.

No healthy USD feed or swap route is required for this raw close. Operations can
be disabled for the pool while accounting/withdrawal remains readable. Fee
ledgers, the underlying pool, token transfers and raw receipt checks must still
work. A permanently broken token or venue can block it; this is not a universal
rescue or permission to bypass custody.

Market movement can change the residual's token mix without changing its LP
identity. A raw minimum for a side that has since fully converted can therefore
reject the request. Re-read and simulate the actual mix. Governance may instead
review a NEW request explicitly accepting both zero floors; this gives up
review-time token-output protection, not custody or exact settlement checks.

#### Returned idle and restarting deployment

The returned principal becomes **attributed idle**, still owned economically by
the same NFT shares. It is neither claimable reward nor a payout to governance.
The main continues to be the only physical position; its principal is not reopened
or recentered by the residual-only close.

A large idle balance is intentional recovery state. Ordinary activation/growth
still enforce their actual marginal deployment and total-idle guards; new users
cannot subsidize recovery. They may be blocked until existing funds are deployed.
Do not disable those checks or sweep the idle to an arbitrary wallet.

To reinvest while preserving the main, use the dedicated
[governance consolidation](#same-main-residual-consolidation) below. Full guarded
adjustment or explicit emergency replacement instead rebuilds the main. The
separately eligible compound path remains conditional: compounding still waits for a healthy,
in-range main below the adjustment threshold with no pending geometry. A pending
mode/width change, cooldown or price disagreement can require ordinary waiting
or the explicit emergency procedure. Governed same-pair move/resume is a
separate intended custody workflow, not ordinary keeper rebalance timing. Raw close does not reset the rebalance clock
or silently mark a pending desired configuration applied.

Fresh confirmation/jitter must reflect the changed physical association. A new
residual must never inherit a previous position's readiness. Existing claim,
royalty and direct holder-return accounting continue independently.

#### Same-main residual consolidation

Use **`Migration.consolidateResidual(request, forced)`** when you want the
residual's capital invested in the **existing main**, preserving its LP ID,
ticks, centre and rebalance clock. It also recovers positive attributed idle
after an earlier raw residual close, even when no residual remains.

This is paused **governance-only**, with `RESIDUAL_REINVEST_VERSION()==1` on
Migration, Vault, Budget, PortfolioPolicy and ContributionPricing. No keeper grant is needed. It is
not an automated keeper action. Use fresh schema17/runtime bindings; older
deployments and journals do not gain this function through publication.

The transaction harvests both legs, closes only the residual if present,
balances the attributed idle and increases that same main. Fees earned by its
balancing swap are harvested separately before the increase. No FeeController
compound reserve is released; it and holder rewards/buyback/royalty backing stay
separate. Existing idle of the same bucket is included. Raw prefunds are not.
On success it disables future residual creation and acknowledges that OFF state.
An independent pending main-range change stays pending. The compound clock is
updated to avoid immediate redundant compounding; lastRebalance is unchanged.

| Input | Exact meaning / how to obtain it |
| --- | --- |
| `request.bucket` | Current shared bucket ID from the confirmed Vault state; not the PoPL NFT ID. |
| `request.custodyHash` | Read **`Migration.consolidationCustodyHash(bucket)` after pausing**. This new operation-specific hash includes current physical/accounting identity, shared recovery nonce/epoch and policy controls. Do not substitute emergencyCustodyHash or reviewHash. |
| `request.checks` | Guarded `forced=false`: exactly **14** (2+4+8). Forced `true`: explicit retained mask0–31, described below. |
| `request.lower`, `request.upper` | Read `Manager.ticks(currentMainId)`. Both must equal the existing main's actual ticks. This operation cannot change range or pool. |
| `request.swapPool`, `zeroForOne`, `amountIn`, `minimumOut` | Guarded: zero bytes32, false,0,0; the existing reviewed router chooses zero/one trade. Forced: reviewed exact admitted swap pool, direction, raw input and positive raw output floor; or all zero/false for no swap. The input must fit the recovered/attributed idle, never main principal or reserves. |
| `request.minimumLiquidity` | Positive minimum **ADDED** Uniswap liquidity delta, not existing total L or USD. Obtain from a fresh complete simulation. |
| `request.deadline` | Unix seconds, now≤deadline≤now+600 at inclusion. |
| `request.reviewHash` | Nonzero source-bound review commitment from the operator review tool. It is public review data, not a secret, permission or simulation. |
| `forced` | false for guarded automatic routing; true only for the explicitly reviewed manual manifest and retained-check mask. |

Illustrative unresolved template, in tuple ABI order:

```text
consolidateResidual(
  [BUCKET_ID, CONSOLIDATION_CUSTODY_HASH, 14, CURRENT_LOWER, CURRENT_UPPER,
   ZERO_BYTES32, false, 0, 0, MINIMUM_ADDED_LIQUIDITY, UNIX_DEADLINE, REVIEW_HASH],
  false
)
```

These symbols are **not executable values**. Simulate the exact chain, current
governance sender, Migration destination, zero transaction value and full call.
No holder payment, token approval or ETH transfer is required from governance.

1. Reconcile pending transactions and conflicting keeper work without deleting
   journals; pause using governance `Access.setPaused(true)`.
2. Read actual main/residual/idle, current controls and the operation-specific
   hash. No earlier `setMode(false)` is required. It is also supported if already
   OFF with a pending residual-mode change. An empty no-residual/no-idle call fails.
3. Choose guarded or explicit force, calculate minimum added L, and simulate the
   complete harvest→close→swap→increase→OFF acknowledgment. Guarded requires the
   main physically in range before and after, fresh prices, operations enabled
   and financial limits. It has no keeper cooldown, sample, jitter or standalone
   compound-interval prerequisite.
4. Submit **once** from governance. Failure rolls back the close, fees, swap,
   increase, mode acknowledgment, nonce/epoch, clocks and temporary contexts.
   Earlier separately mined pause/configuration transactions remain; gas is spent.
5. Verify `ResidualConsolidated`, actual zero residual/appropriate count decrement,
   same main ID/owner/full info/ticks/centre/lastRebalance, positive L delta,
   unchanged shares/deposit, attributed balances/reserve backing, OFF applied,
   successful clock/nonce/epoch advances and cleared transient context. The
   operational event is not income. Only actual fee allocations credit earnings.
6. The protocol remains paused. Separately review `Access.setPaused(false)` and
   ordinary service recovery. On-chain setting changes alone need no host restart;
   a new runtime/capability needs a separately reviewed fresh deployment/config. The current
   seal checks do not independently prove every new capability/runtime binding;
   use the complete schema17 preflight before sealing, never mixed generations.

Force retains the existing mask meanings:1 raw rebalance trigger/cooldown,
2 independent spot/reference agreement,4 USD retention/venue quality/idle caps,
8 operations-enabled flags,16 applicable sampled confirmation (with its existing explicit-geometry exception). A retained bit can itself
block the operation; bits2/4 can require healthy prices and a restored sample
must still be valid. Mask0 deliberately bypasses these policies, **not** exact
caller custody, fixed pair, accounting, positive caller floors, approvals,
callbacks, canonical/preparation/terminal locks or the deadline. Financial bypass
can lose nearly all principal. Forced input is explicit; no oracle-failing
automatic quote or unsafe fallback is invented.

Force may increase an inactive unchanged main: that adds one-sided liquidity
inside its old ticks and does **not** restore active fee earning. To recenter or
change destination use whole replacement/move instead. Broken core/tokens can
still prevent execution. Tiny idle may fail positive delta-L rounding; it stays
attributed and must not be swept. Small normal rounding idle may remain within
the reviewed ceiling; this is not a zero-dust guarantee.

To re-enable optional hybrid management later, governance calls
`PortfolioPolicy.setMode(pool,true,reviewHash)`. No residual opens immediately;
the next eligible whole adjustment (or governed park/resume under destination
mode) may create one. Fresh readiness is required; old residual reviews cannot
qualify the new physical association.

#### Both moving-market flows and overlapping controls

Use the [complete input matrix](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/moving-market-flows-20261106/INPUT_MATRIX.md)
and [blocker/recovery table](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/moving-market-flows-20261106/BLOCKERS.md)
when diagnosing a failure. They separate fixed identity, live market, captured
budgets, service scheduling and receipt recovery; no guard is a general override.

| Intent | Actual operation and moving-input behavior |
| --- | --- |
| Automatic full rebalance, one or two positions | Keeper calls Vault.rebalance(bucket,minL,deadline), without old ticks or an off-chain swap quote. The atomic call captures current NAV/shares/controls, harvests both, includes released compound, closes both and calculates a new approved reference-based range/live route. Actual output and active new-main placement are checked. External swaps may run before/after, not between its internal steps. |
| Automatic two-to-one merge | Read enabled(pool); setMode(pool,false,reviewHash) if currently ON. After ordinary cooldown/applicable readiness, full replacement creates one new active main and acknowledges OFF. Old main need not stay in range to be replaced. Contributions before execution are included at current NAV and do not recenter/reset its clock or stable samples. |
| Manual keep the existing main | Confirm pause; use consolidateResidual(request,false) with current custody hash and exact existing bounds. Guarded routing now filters for an active resulting main, including our own projected swap. It still cannot promise activity if the market already left those immutable bounds. It advances compound/control/recovery state but preserves lastRebalance and leaves independent width changes pending. |
| Manual same-main force | consolidateResidual(request,true) uses the exact explicit swap/retained mask. With checks14 it keeps price/value/operation protections but can accept inactive one-sided LP; it does not recenter. No automatic conversion from guarded to forced request. |
| Manual full replacement | Use separately reviewed emergencyRebalance(request), or ordinary Vault.rebalance if your wallet has actual keeper permission and its on-chain guards pass. Emergency takes reviewed NEW ticks/route and has optional protections; even checks14 does not itself promise an active main. It closes both and releases designated compound. Keep desired mode OFF if future residual creation is not wanted. |

For ordinary keeper rebalance/compound, ONE additional complete eth_call runs
late inside the already-reviewed gas/gasPrice envelope, after the earlier
simulation/estimate and code/route checks. The known void ABI must return exactly
0x. Final service/lifecycle/stop checks still apply: a successful compound call
alone does not prove the service's stricter in-range/below-threshold policy.
Expected pending/latest nonce and gas funding are rechecked, then a final fresh
head checks the ORIGINAL deadline, retreat/invalid time, current UTC-day budget
and retry limit. No further RPC follows that final time/day proof. Only then
does the existing durable intent and signer path proceed. No floor, calldata,
deadline or spending limit is rewritten; this is not a simulation loop.

| Safe diagnostic | Meaning / action |
| --- | --- |
| lp_final_simulation_unavailable | Full call/gas/provider evidence failed or void reply was contradictory. No new intent/sign/spend; inspect the original response safely and re-review. An opaque revert is not a proved exact slippage cause. |
| lp_submission_head_invalid | Head/time retreated or cannot form a valid UTC date. Stop and verify provider/canonical evidence. |
| lp_submission_deadline_invalid | Original inclusion deadline expired or is outside the contract window. Let a new eligible cycle prepare new calldata; never silently extend it. |
| lp_submission_retry_cooldown | Existing per-action retry still applies. Preflight deferral is not a confirmed paid revert. |
| lp_submission_nonce_changed | Another same-key operation or inconsistent RPC state. Reconcile exact transactions/journal; never guess adoption. |
| lp_submission_balance_insufficient | Gas funding fell below the captured bounded cost. Fund the limited keeper gas wallet, not a new principal recipient. |
| cost_cap | Per-transaction or current-day budget is exhausted, including midnight during slow reads. Review configured budgets; no automatic increase. |

Confirmed reverts charge actual gas and retain the existing configurable
revert_cooldown_seconds (default3600, allowed60..86400). Independent healthy jobs
continue; pending/ambiguous transactions always recover first. Read-only
preflight faults send nothing. A running host still needs qualified provider
latency and crash/restore procedures. Local fsync/signing/network/inclusion can
age even the final check: inclusion-time contract guards remain necessary.

No new keeper authority, manual adaptive whole-bucket fallback, public wallet
signing, journal schema or live configuration is added. Apply matching reviewed
source/config/runtime pins through the existing controlled rollout and restart
procedure; source publication itself does not restart a service or upgrade a
sealed Manager. The offline reviewHash helper still does not fetch live inputs,
choose meaningful floors or simulate manual operations. Actual manual/provider/
target-gas rehearsals and independent approval remain open.

#### Fixed bounds, moving markets and fresh reviews

`Manager.ticks(mainPositionId)` returns the main's fixed lower/upper bounds,
not the pool's moving current tick. Trading changes the current price, token
composition and fees. Activation/growth increases main liquidity without
recentering it. A full rebalance/move replaces the main; discover the current
bucket/main ID for every operation rather than retaining an old ID for months.
Read `Vault.group(bucket).lpTokenId` first and authenticate its current custody;
do not use a PoPL NFT ID. Raw ticks alone do not prove a live LP: a burned or
invalid ID may return default zero bounds, which are not a usable range.

1. Reconcile pending work, call `Access.setPaused(true)`, and confirm the successful
   pause receipt at the deployment's reviewed canonical confirmation depth. Do
   not prepare the final operation from a merely submitted pause.
2. At one recorded canonical block hash, read the bucket/main ID, actual ticks,
   both liquidities/residual/idle and `consolidationCustodyHash(bucket)`. Use a
   provider that supports the reviewed pinned-block reads; if separate explorer
   reads cannot establish a coherent snapshot, use the approved read tooling.
   The offline review helper does not fetch such a snapshot.
3. Use the existing main ticks, not the moving pool tick or newly centred ticks.
   Choose meaningful positive added-L floors and a short valid deadline, then
   simulate the complete exact call from current governance against fresh
   canonical state. Guarded mode chooses its route at execution; its zero swap
   fields are not a promise of no swap or an old fixed quote.
4. Refresh reads, review and simulation after custody/geometry/configuration
   changes, changed quoted outcomes or expiry. Reorgs invalidate their old
   snapshot evidence. A failed hash/floor/price guard is not permission to weaken
   the limits or automatically enable force.

Pause blocks ordinary PoPL activation/growth/harvest/compound/rebalance. It does
not pause Uniswap trading, freeze fees/prices or block every governance action.
LP/royalty claims and NFT transfers retain their own permissions. A contribution
mined before the pause can change shares/L and invalidate an earlier review;
one mined after the confirmed pause fails its live gate until unpaused.

The custody hash binds physical/share/idle/recovery and selected portfolio
controls. It is **not** a market-price lock, a quote or a commitment to every
Registry/router/oracle/Budget setting. Price-only changes and accumulated fees
do not needlessly invalidate custody identity. Financial policies are read and
checked during execution; a governance configuration change before submission
still requires a fresh explicit operator review even if this hash is unchanged.

Guarded mode verifies actual main activity before and after the complete call,
using stored-tick semantics `lower <= tick < upper`. Near a downward exact lower
boundary the stored tick can be below lower although sqrt price is at the bound;
use actual slot0/physical checks, not only a chart or sqrt comparison.
It re-quotes/rebalances actual recovered inventory and checks current prices,
outputs, added L, accounting, custody and post-callback state. Other transactions
cannot interleave inside the transaction. Relevant callbacks remain checked.

The market may change after simulation or immediately after a successful call.
A failed guarded consolidation rolls back its close/swap/increase; prior external
trades, separately mined pause/settings and network gas are not rolled back.
If main is now outside, keeping its old ticks cannot make it active: review a
full recenter/replacement, wait for a suitable market, or deliberately use an
explicit emergency operation. Force may add one-sided inactive LP and may waive
financial guards; it is never an automatic retry. No finite execution check
guarantees that a position remains active in later blocks.

Recover pending or ambiguous submissions by the existing transaction hash before
preparing another transaction. After confirmed success, verify the same main ID,
ticks, actual L increase, zero residual and modeOFF before explicit unpause.
Normal entrant-only growth/activation then resumes; the residual is not recreated
until governance enables it and a later eligible whole adjustment deploys one.
Repeated months of operation require fresh IDs/state/reviews and preserved
receipts/journals, not replaying an old manifest. Target gas/provider/operating
and independent audit qualification remain open. See the
[focused read-to-execution review](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/consolidation-races-20261106/REVIEW.md).

<a id="forced-consolidation-and-exceptional-markets"></a>

#### Full emergency replacement and exceptional markets

This section describes **Migration.emergencyRebalance(request)**, which replaces
the main. For keeping the main, use [same-main consolidation](#same-main-residual-consolidation).

The existing [emergency procedure](EMERGENCY_REBALANCE.md) accepts explicit ticks,
one reviewed swap venue/input/output floor, minimum deployed liquidity, custody
hash, deadline, review hash and retained-check mask. It always creates **one**
position, even if optional mode remains enabled.

For timing-only override, retaining bits `2+4+8` preserves fresh independent prices,
financial floors and venue-operation checks while bypassing ordinary trigger/
cooldown/sample requirements. The exact manifest must be simulated; this is an
example selection, not a blanket recommendation. Some financial checks depend
on healthy prices even if another price bit is disabled.

Evaluate required inventory at the actual target ticks/current price and swap
against liquidity remaining after withdrawing our LP. Literal50/50 USD may leave
unused capital and does not prove correct concentrated-LP placement. Read the
actual post-execution range, liquidity, deployment and accounted idle.

Disabling financial guards can lose nearly all principal. A timer override cannot
manufacture initialized liquidity, repair a broken token or authorize an unsupported
venue. Emergency uses its separately reviewed exact swap manifest; its admitted
`swapPool` is not selected from the ordinary Balancer list, which may be empty.
If a safe swap is unavailable, raw residual close or full parking can preserve
attributed inventory without forcing a bad trade. They cannot guarantee USD value
or future fee income.

#### Repeated management, stale reviews and future changes

- A successful residual close consumes the shared parking nonce and increments
  custody epoch. An old raw parking/residual request cannot be replayed. Governance
  may call `invalidateParking(bucket)` to invalidate unsigned requests using that
  shared nonce; despite its historical name, it also invalidates residual reviews.
- A main top-up, portfolio change or other physical/custody mutation can invalidate
  the exact request. Prepare and simulate again rather than updating hash fields
  blindly. Submitted-transaction recovery remains tied to the original hash.
- Setting mode off and back on is a new reviewed geometry revision; it does not
  erase pending work or act as a cancellation shortcut. Mode changes may be
  configured after sealing; new algorithms require reviewed replacement contracts.
- If mode is already on but the residual was closed, a same-value
  `configureResidualSide` review can explicitly request reapplication. The setter
  permits it and increments enabled geometry, unlike same-value `setMode`, which
  rejects. The next whole adjustment still respects cooldown and financial guards.
- Existing mixed/fully converted residuals remain in NAV and fee collection until
  actually burned. At most one residual exists; whole adjustments close prior
  legs before creating a replacement pair.
- Before changing residual width, simulate `PortfolioPolicy.residualRange` with
  the actual proposed ticks/price and excess side. Tick rounding and the full
  spacing gap can make a narrow configured width unmintable. Configuration
  acceptance is not execution readiness; review a feasible width or disable
  optional mode rather than removing the geometry guard.
  The same applies to an excessive configured gap: setter admission alone does
  not prove either side can be placed. Reverting adjustment preserves the old
  portfolio. To return to one main, call `setMode(pool,false,reviewHash)` from
  governance and simulate the later guarded whole rebalance; it still needs
  cooldown, healthy prices/routes and execution floors. Changing policy does
  not move liquidity or restart the clock.
- During a USD-feed outage, do not invent NAV or force an ordinary swap. If the
  native pool/core/fixed token remain usable, permissionless
  `Vault.collectFees(bucketId,deadline)` can collect both legs while live, and
  current owners can claim funded raw currencies. This is not available through
  a global pause. Paused governance can instead use the reviewed raw
  `Migration.closeResidual(request)` path, which harvests internally and retains
  proceeds as attributed idle. Restore valid feeds and independently verify
  valuation before guarded deployment; unpause does not skip cooldown or merge
  automatically. A failed core or token may still block raw movement.
- Changing pool or fee tier uses [same-pair movement](GOVERNED_CUSTODY_HANDOFF.md),
  including both legs. Destination desired policy is separately reviewed; do not
  assume source mode or geometry automatically applies to another pool.
- Never use canonical import/write entrypoints, raw token transfers, a generic
  executor or an invented custody recipient as a residual recovery shortcut.
  Terminal holder exit cannot be undone or followed by reopening LP.
- On-chain setting changes do not require a keeper restart by themselves; source,
  runtime/configuration and journal-profile changes require the reviewed stop,
  reconcile, dry-run and controlled rollout. No operating rollout is performed
  by editing these guides.

Actual route/feed/token/gas/host qualification and independent audit remain open.
Current local tests establish their recorded source scope, not uninterrupted
operation, manipulation immunity, maximum-holder gas or production approval.
See the [residual-operation verification](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/residual-operations-20261031/VERIFICATION.md)
for actual executed cases and exact source boundaries.
The [November3 journeys](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/smart-contract-lp-audit-20261103/VERIFICATION.md)
exercise infeasible-gap rollback/single-mode recovery and minute-long synthetic
USD outage with harvest/partial claims/raw close/later merge. They do not qualify
the actual operator wallet, provider, token, market depth or recovery host.

### Adopting the reviewed source fixes

Use the [review and adoption checklist](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/whole-project-review-20261111/REVIEW.md)
before installing this candidate. Existing deployed code is not patched; source,
runtime/configuration fingerprints and unsigned reviews must match the reviewed
release. Old checkpoint1/2 artifacts bind `zzz_ops/abi.py`: retain raw/WAL backups
and explicitly rebuild/review checkpoints before enabling them with the new backend. Never re-pin
an old artifact merely to bypass source drift.

The indexer now rejects duplicate/malformed contract inventories before opening
the database. For an old invalid inventory, preserve a consistent database/WAL
backup and rebuild a separate index with a reviewed unique list. Do not edit its
identity/schema in place, delete history or rescan a running database implicitly.

The keeper validates known void/bool simulation output before any intent. Generic
harvest, buyback and other jobs also recheck the final head/current UTC-day gas
budget and known deadlines after slow reads. A rejection saves no new intent and
sends nothing. Preserve an existing pending intent and recover the same hash;
never repair this by clearing journals or automatic resubmission. No new ABI,
keeper power, gas ceiling, calldata rewriting or inclusion-time guarantee exists.
Review remaining budget, gas, expiry and current state before trying new work.

### Pool-spot valuation source: selection and replacement

Activation/growth placement uses current pool price and existing main bounds;
it does not use an average to decide the required token ratio. The optional
[spot composite reader](POOL_SPOT_PRICE_SOURCE.md) separately values fixed ZZZ
as reference-pool ETH per ZZZ times ETH/USD. Spot for both roles is the user
decision; this accepts transient reference-price manipulation risk.

Prefer the largest **qualifying external** native ETH/ZZZ pool. Record its
same-block ranking, actual bidirectional depth and exclusion of PoPL-owned
principal; displayed TVL and the raw active-L floor alone do not prove these.
Two readers of one pool with different ETH feeds are not independent ZZZ
references. No automatic TVL selection/rotation or pool-trade freshness claim
is implemented. Current two-source agreement and all financial/custody guards
remain; an incompatible hook/venue cannot be admitted by entering its ID.

Keep a same-core reference separate from the principal LP destination.
Older frozen-price profiles can reject a swap that changes a reference.
Fresh execution-price1/LP-routing3 supports a [reviewed swap through a
reference](#use-a-price-reference-pool-for-swaps) with captured valuation,
exact post-swap state and live source checks. Verify the actual profile
before simulating the complete route. Never assume a shared reference is
safe or substitute an unreviewed pool when those checks fail.

| Operation | Inputs | Result |
| --- | --- | --- |
| Deploy `ZZZV4SpotPriceFeed` | Reviewed `Config`: core/hash, StateView/hash, full PoolKey/PoolId, fixed ZZZ/hash, ETH/USD feed/hash, maximum ETH age, positive active-L minimum, review hash | Optional read-only reader |
| Verify reader | `config()`, `poolId()`, decimals getters, `latestRoundData()` | Check identity and observation |
| Activate/replace sources | `Oracle.setDualFeed(ZZZ, primary, secondary, 300, reviewHash)` with both complete reviewed SourcePolicy tuples | Immediate governed policy change |
| Verify resulting policy | `activePolicy(ZZZ)`, `policy(id)`, `priceBounds(ZZZ)` | Confirm bounds and fingerprint |

These are templates, not reviewed live values. SourcePolicy decimals for this
reader are18. Changing pool/source/age/L settings deploys a reviewed replacement
reader and uses `setDualFeed`, including **after sealing**; the keeper cannot
select it. Preserve pending evidence, stop affected automation, re-review
consumer pins/configuration and reprepare unsigned reviews before resuming.
No existing source, site or service is changed by adding the adapter. See the
[complete input and recovery procedure](POOL_SPOT_PRICE_SOURCE.md).

### Independent-reference and manual emergency controls

Confirmation3 normally requires our LP pool and the configured independent
reference to cross the same 85% price-distance threshold on the same side.
Target-only, reference-only and opposite-side conditions cannot authorize ordinary
adjustment. Read `marketSides`, `condition` and `ready` at one canonical block;
a failed read is unavailable, never a zero or a force instruction. Raw side1
means higher ZZZ-in-ETH price; side2 lower. Manual geometry repair deliberately
reports threshold sides unavailable while retaining price/tick checks.

Governance may call helper `setRequireReferenceExit(bool required,bytes32 reviewed)`
with a nonzero review commitment. Verify event/revision and expect old samples to
restart. Default true requires every automatic keeper-width policy disabled;
manual governance widths/modes retain their post-cooldown exception. On-chain
setters normally need no host restart; new runtime/capability profiles require a
fresh reviewed deployment/configuration, not relabeled old journals.

For an actual emergency, use [manual paused recovery](EMERGENCY_REBALANCE.md):
governance calls Migration `emergencyRebalance(request)` with capability2 and a
fresh custody hash binding both physical legs and liquidity. The five-bit mask
explicitly retains or bypasses timing, prices, financial floors, operation flags
and sampled confirmation. This is never a keeper fallback. It closes both old
legs and mints one emergency target, without independently creating a residual.
No principal goes to governance; financial bypass can still destroy nearly all
value. Simulate the whole operation, reconcile pending hashes and verify cleared
emergency state before separately authorized unpause/service restart.

Retaining bit2 or4 opens a whole manual price scope before the first fingerprint,
harvest or unwind; bit4 still needs USD data when bit2 is omitted. Exact selected
swap output/full post-state is proved before settlement, and source freshness,
agreement and callback checks remain live. Manager-only `quoteSwap` settles no
assets and does not independently require operations-enabled, but actual
execution still applies retained bit8; ordinary price paths still require the
flag. The same-core principal pool cannot double as the reference. Full details
and remaining real-market/gas/operating qualifications are in the
[current fix record](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/manual-reference-swap-fix-20261115/REVIEW.md).

### Force, close and redeploy: choose the correct call

An ordinary manual call is not a force call. Use the following recovery sequence
when deliberately bypassing optional policy; do not weaken the automated keeper.
The [audited safeguard matrix](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/manual-safeguard-audit-20261104/SAFEGUARD_MATRIX.md)
maps every operation and dependency.

| Intent | Governance transaction / inputs | Timing and financial policy |
| --- | --- | --- |
| Rebalance now, including before cooldown | Pause via `Access.setPaused(true)`; fresh `Migration.emergencyRebalance(request)` with explicit ticks, current custody hash, chosen swap and `checks=0`. | No sampled window, hard cooldown, service jitter, independent-price, USD-loss, idle-ceiling or enabled-operation policy. Positive explicit swap-output/LP floors still bind. |
| Close all LP temporarily | Paused `Migration.park(ParkingRequest)`; exact current main/both-leg fingerprint, shares/epoch/nonce, fresh deadline/reviewHash. | No trigger, timer, USD source or swap. `minimum0=minimum1=0` is an explicit raw-close choice; positive floors remain binding. Principal remains attributed in Vault. |
| LP again after parking, despite optional policy failure | Stay paused; recompute `emergencyCustodyHash(bucket)` from PARKED state; new `emergencyRebalance` with `checks=0`. | Uses current pool, explicit raw ticks/optional one swap, and attributed idle/designated compound. No stale Active review or old sample can be reused. |
| Close residual only | Paused `Migration.closeResidual(ParkingRequest)`; same exact review fields, minima apply ONLY to residual. | No timing, USD or swap dependency; both raw floors may be zero. Main/shares/clock remain; desired mode does not change. |
| Consolidate and remain single | Set desired modefalse BEFORE reviewing; paused emergency replacement into one main. | Same selectable emergency mask; emergency never creates a second position. |
| Deploy normally or select a different reviewed ETH/ZZZ pool | Unpaused `Migration.resume` or `moveFunds`, positive LP floor and deadline. | Ordinary pricing/admission/execution guards remain. Emergency targets the bucket's CURRENT pool; it does not admit arbitrary new pools. |
| Permanently return LP to holders | Paused collective-exit procedure and governed bounded batches. | Terminal. No emergency can reopen LP or bypass NFT-owner allocations. |

Emergency bits are RETAINED checks, not bypass bits. Bit1 retains raw trigger/
cooldown; bit16 retains existing samples independently of that clock. Selecting
16 without1 still needs fresh matching samples and their live price/control
dependencies. Bit4 still needs USD valuation even without2. Select zero only
after reviewing the loss of all optional economic protections. Review hashes
are audit references, not attestations that the trade is safe.

All these calls retain current authority/pause/lifecycle, exact fixed assets,
Vault ownership, actual receipts/shares/reserves, typed callbacks, bounded
deadline and structurally valid ticks/liquidity. The core's current-transaction
principal proof remains even when review-time output floors are zero. Broken
tokens/core, unavailable liquidity, invalid raw amounts/ticks or insufficient gas
can still prevent execution. Never invent a recipient, relabel a runtime or
automatically retry with weaker protection.

After successful emergency/parking/close, the protocol REMAINS PAUSED. Check
receipt, both LP IDs, attributed idle, shares, old rewards/reserves and cleared
emergency state. Restore healthy normal settings and separately unpause when
ready. New LP replacement starts a new rebalance clock; unpause alone does not
deploy parked assets. On-chain policy changes alone need no keeper restart;
new source/runtime adoption and out-of-band signer activity require the existing
stop, reconcile, dry-run and reviewed rollout procedure. No rollout is performed
by this documentation or source publication.

### Manual rebalance at a chosen time

A keeper-authorized wallet can call the existing nonpayable function:

`Vault.rebalance(bucketId,minimumLiquidity,deadline)`

This is the same guarded LP replacement as automated upkeep. It bypasses only
Python's evaluation schedule and random waiting; it cannot bypass sampled
confirmation3, hard on-chain cooldown, 85%-threshold/operator-geometry eligibility, pause/lifecycle, prices or
execution/minimum/backing checks. Submission time is your choice; inclusion at
an exact second is not guaranteed. No contract self-schedules a future call.

| Input or caller | Required value |
| --- | --- |
| Caller | `Access.keeperAuthorized(wallet)` must be true. Governance status alone is insufficient. Governance may call `Access.setKeeper(wallet,true)` first. This grants the existing general keeper capability, not just one rebalance; revoke a temporary grant only after its work is reconciled. No new human role or mandatory new wallet is implied. |
| `bucketId` | Read the real `Vault.poolBucket(poolId)` and `Vault.group(bucketId)`. It identifies the shared physical LP, not an individual NFT or its physical LP NFT ID. One call handles that bucket's NFT shares. Zero/missing/inactive custody is not eligible. |
| `minimumLiquidity` | Positive raw Uniswap liquidity units, with a meaningful minimum derived from a fresh complete simulation. It is neither token units nor USD; do not copy the fixture value1 as production protection. |
| `deadline` | Unix seconds; at execution `block.timestamp <= deadline <= block.timestamp+600`. Use a short fresh expiry, not a calendar schedule. |
| Native transaction value | Zero: `rebalance` is nonpayable. The external transaction submitter funds network gas separately; wallet/Safe execution follows that wallet's normal gas workflow. |

1. Verify exact chain/deployment/ABI/runtimes, selected pool, active LP/ticks,
   current interval, raw `Strategy.needsRebalance(bucketId)` and final
   `Strategy.rebalanceReady(bucketId)`. For ordinary confirmation3, authorized
   receipt-backed `observe(bucketId)` calls must establish the reviewed window
   first; a raw true alone is insufficient. See the confirmation procedure.
   A failed price/read
   is unavailable, not false or permission to force execution. Initial12 hours is
   the intended governed hard interval, not an immutable override of every config.
2. Coordinate the automated signer and reconcile any pending hash before manual
   submission. Use the controlled service stop/recovery procedure if needed;
   **do not globally pause to make this call**, because rebalance requires live,
   unpaused operation. A broadcast transaction is not cancelled by stopping a host.
3. Prefer an already available operator/governance wallet with its own reviewed
   keeper grant when keeping the service signer's nonce lane separate. Do not
   import the governance key into the keeper host. If the manual transaction uses
   the automated keeper's same address outside its journal, its saved nonce/spend/
   receipt checkpoint will become stale: restart alone cannot adopt that call.
   Stop signing and use reviewed reconciliation before resuming; never patch a
   nonce or delete state to silence the error. No automatic out-of-band importer
   is promised. [Nonce recovery](KEEPER_RECOVERY.md#deployment-and-journal-identity).
4. Simulate exact caller/target/value/calldata against fresh confirmed state and
   review output LP, loss/idle minima, fees and separate gas. Then sign once from
   the authorized wallet. The contract rechecks its guards at execution.
5. Verify the canonical successful receipt, `Rebalanced`, actual new LP ID/ticks,
   updated `lastRebalance`, retained backing and unchanged NFT shares/earned rights.
   Failure reverts LP/accounting changes but spends gas. An unresolved result is
   recovery of the same hash, not permission to submit another call.
6. Before resuming automated work, reconcile any original pending intent and
   same-key nonce/spend changes. With a separate manual signer, normal rediscovery
   recognizes the new physical LP/clock and invalidates only its obsolete jitter
   record. That timer update is not same-key nonce reconciliation. Resume through
   the matching configuration/health procedure; no journal reset or reseal.

[Current LP policy](LP_EXECUTION_POLICY.md), [range application](RANGE_POLICY_UPDATES.md),
[callable function](CONTRACT_FUNCTIONS.md#zzzvault), [service recovery](KEEPER_RECOVERY.md).
This procedure submits nothing by itself; current source is undeployed.

### Editable pool parameters and coupled limits

| Field | Current contract boundary | Practical meaning |
| --- | --- | --- |
| `rangeBps` | 100-9999, also greater than trigger and spot tolerance | Because `triggerBps >= 100` and must be smaller, 100 itself cannot form a valid complete configuration. Wider/narrower ranges still require representable ticks. |
| `triggerBps` | At least 100 and less than range | Retained ABI/config field; historical policy1 movement trigger. Fresh policy3 uses PortfolioPolicy.thresholdBps and explicit geometry, never this legacy movement field. |
| `minRebalanceInterval` | 600 seconds-7 days | Minimum time between rebalances; a safety cooldown, not a governance delay. |
| `maxSpotDeviationBps` | 1-500 and less than range | Spot/reference discrepancy permitted by guarded execution. Do not widen it simply to accept a manipulated market. |
| `maxSlippageBps` | 1-1000 in reviewed LP routing2/3; pool fee must be strictly below it in equivalent units | Operating values are not raised automatically. Selected LP fee10020 pips requires at least 101bps before other costs. Routing uses the tighter target/venue guard, plus actual protocol fee, impact, captured loss and caller floors. Historical profiles retain their original ceiling. |
| `minDepositUSD`, `maxPositionUSD` | Positive minimum; maximum at least minimum | Minimum for each contribution and maximum cumulative gross contribution per NFT, in 18-decimal USD units; not a live market-value ceiling or total pool cap. Lowering them cannot remove the current helper action floors(default$100 activation/$5 growth). The effective minimum is the larger of the action floor and configured minimum. Check existing NFT contributions/top-ups. |
| `depositsEnabled`, `operationsEnabled` | Full `configureNative` for enabling; `disablePool` can only clear flags | Different controls; see below. |

Read Budget `maintenanceLossBps()` as `L` before ordinary rebalance or supported
local move/resume. Its captured floor is `V - floor(V * L / 10000)`, equal to
`ceil(V * (10000 - L) / 10000)`, for starting principal plus released compound
`V` at one starting price vector. Retained LP plus attributed idle must meet that
floor; idle has its separate 5% ceiling. The default `L=300` means 97% retention,
not an immutable percentage. Contributions similarly capture
`contributionLossBps()` as `C`: both net added backing and marginal deployed LP,
valued at lower source bounds, must reach
`U - floor(U * C / 10000)` for upper-bound original input value `U`. The default
`C=300` means 97%; stronger venue/caller guards remain. Network gas is separate.
The user retained **per-operation limits only**: repeated permitted operations
can accumulate losses. Monitor turnover/costs and stop harmful activity; no
rolling loss breaker or guarantee against impermanent loss exists.

### PoolConfig form for Write Contract

`PoolRegistry.configureNative(config)` takes **one complete tuple**, not only the
changed value. Read `PoolRegistry.get(poolId)`, preserve all unrelated settings,
then change only reviewed fields. The exact field order is:

| Ordered field | ABI type | Input/source |
| --- | --- | --- |
| `key.currency0` | address | Native ETH: zero address. |
| `key.currency1` | address | This deployment's fixed ZZZ. |
| `key.fee` | uint24 | Actual initialized static LP fee in pips;1%=10000pips. |
| `key.tickSpacing` | int24 | Actual positive spacing of that initialized key. |
| `key.hooks` | address | Zero; custom hooks are unsupported. |
| `depositsEnabled` | bool | Whether this is the sole selected contribution pool; enabling another while one is selected reverts. |
| `operationsEnabled` | bool | Approved normal deployment/swap/maintenance capability; not a switch for external Uniswap trades or every raw recovery path. |
| `rangeBps` | uint16 | Main half-width;2500=±25%,5000=±50%, subject to the coupled bounds above. |
| `triggerBps` | uint16 | Preserve the valid legacy compatibility field; it is not the fresh85% threshold. |
| `maxSpotDeviationBps` | uint16 | Reviewed spot/reference allowance; independent from USD-source agreement. |
| `maxSlippageBps` | uint16 | Venue execution allowance, within hard bounds and stronger operation/caller floors. |
| `minRebalanceInterval` | uint32 | Seconds; initial43200. Changing it does not reset lastRebalance. |
| `minDepositUSD` | uint256 | Positive USD18 contribution minimum; may strengthen the current ProtocolPolicy activation/growth floors (default100/5USD). |
| `maxPositionUSD` | uint256 | Maximum cumulative contributed USD18 per NFT, not current NAV/collection total; intended1mUSD=10^24. |

The first five fields form the nested `key` tuple, followed by the nine remaining
fields. Changing a key field selects a different pool ID; it cannot edit the
existing pool's fee or spacing. Admit/qualify the new key and follow the reservation
and move sequence. Narrowing a width may require lowering its dependent trigger/
spot limits in the **same full config**. Restoring a previous config is a new
governance transaction and does not undo already executed swaps or range costs.

### Contribution minimums

For normal $5 increases, governance configures `minDepositUSD=5e18` through the
appropriate full `configureNative` call. After terminal exit, reserve-venue configuration requires Ready and deposits
disabled; activation/growth remain permanently stopped. Activation still requires
$100; each action must meet the captured contribution-loss floor above (97% at
the default 300 bps), gas separate. No per-user
override or new role exists. A higher pool minimum intentionally blocks smaller
increases. Follow [the exact procedure](CONTRIBUTION_MINIMUMS.md#operator-procedure)
for authority, simulation, verified getters/receipts, dependency-free stop,
validated restart and rollback. The floors are implementation changes, not a way
to modify sealed deployed bytecode. This candidate is undeployed publicly.

Local launcher source now uses the $5 pool minimum. Existing running fixtures
remain unchanged: build source-matched artifacts and launch a separate fresh
disposable session; do not silently erase holdings or reuse stale ABI/runtime pins.
Optional history failures now retain core confirmed balances with unavailable
history and a sanitized `local_earnings_unavailable` event. Inspect indexer/RPC
coverage before retrying a refresh; work-budget failures are terminal, core reads
still fail closed and refresh never repeats financial operations. Dormant NFTs
skip irrelevant history replay. See [local setup](LOCAL_TEST_STACK.md).

### Read-only selected-pool evidence

Use `scripts/verify-hookless-pool.py --block <confirmed-number> --expected-hash <reviewed-hash> --output <report.json>` with a reviewed RPC. It uses bounded read-only batches, EIP-1898 canonical-hash state selectors and reviewed dependency runtime pins. An incompatible provider fails; there is no latest-block or number-tag fallback. A failed observation/output replacement preserves the previous complete report, which remains old evidence and must not be mistaken for a fresh success. Check exit status and observation block/time. The report never authorizes deployment or financial actions and does not prove immutable proxy administrators, safe feeds or adequate liquidity. See [audit scope](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/daily-security-20261024/REVIEW.md).

## Activation assets and routes

Fresh Entry3 accepts only native ETH or fixed ZZZ and forwards the exact input to
Vault balancing; it has **no input conversion route, route toggle or executor
child**. Three separate controls must not be confused:

| What changes | Correct target | Effect |
| --- | --- | --- |
| Accept/stop ETH or fixed ZZZ as new contribution input | `ActivationAssets.setAsset` | Changes source admission; no swap or movement of existing principal. |
| Where Vault balances ETH/ZZZ for entry or maintenance | `Balancer.configureExecutionPools` | Changes the bounded reviewed venue list; LP destination/ownership remain separate. See [execution venue admission](#add-or-remove-an-execution-pool-after-sealing). |
| How already-earned LP rewards convert to ETH | LP reward converter's reviewed route functions | Converts that LP ledger's funded credits; royalties are claimed in original currencies and have no converter. Neither adds an Entry route or principal input. |

The exact fresh Request and policy inputs are in [direct Entry](ACTIVATION_ENTRY.md).
Changing one control never implicitly re-enables another stopped source/pool/route.

### Add or re-enable an input token

1. Only ETH and the reviewed ZZZ identity are contribution inputs. Do not add USDC, USDG or WETH as user sources. Marketplace royalty currencies are a separate policy.
2. Bind the initial ZZZ identity once before sealing using `ActivationAssets.configureZZZ(token,codeHash,reviewHash)` after reviewing its exact runtime, decimals, transfer behavior and two independent USD sources. The deployed identity cannot be replaced. An issuer migration uses terminal collective holder return and a fresh deployment; old ownership/reward records are not erased.
3. To stop either input, append its disabled `setAsset` policy; this stop requires no healthy token/feed. Re-enabling requires full review/validation. The helper cannot enable a third contribution currency.
4. Current principal destinations remain native ETH/fixedZZZ only. A new execution venue does not admit another input or target pair. Pin its exact venue/code/prices, simulate the complete direct/native operation and verify captured contribution floors before admission. Earned LP conversion has separate routes and permissions; current royalties have no conversion route. Pool/route reconfiguration does not reopen a disabled source.

Current native accounting uses explicitly admitted ETH at `address(0)`, reviewed two-source USD pricing and exact call value. It is never an ERC20 approval target. Re-enabling either existing input does not admit a new LP or royalty currency. Only native ETH and the fixed reviewed ZZZ may be user inputs. Actual Vault venues, prices and preparation remain subject to [qualification](ACTIVATION_PREPARATION.md).

### Replace a swap route when market liquidity moves

Choose the actual target first; there is no Entry3 `addRoute` call.

- **Vault balancing venue:** review/qualify the same-pair pool and its exact key,
  runtime, prices, fees, depth and execution parameters; follow [execution pool
  admission](#add-or-remove-an-execution-pool-after-sealing) and call
  `Balancer.configureExecutionPools(bytes32[] pools,bytes32 reviewHash)` from
  governance. The supplied list is the reviewed bounded list; an empty list
  disables swaps, with no unsafe fallback. This does not migrate the LP.
- **Earned LP conversion:** use the pinned LP converter's
  `addRoute(RoutePolicy)` or `addV4Route(Policy)`, qualify the returned immutable
  route ID, then update the matching LP-conversion worker's selected route and
  `setRouteEnabled(oldId,false)` when appropriate. Follow [typed conversion](TYPED_V4_ROUTES.md)
  and [LP settlement](LP_ETH_SETTLEMENT.md). Current [royalties](ROYALTY_SETTLEMENT.md)
  are paid in their original currency; there is no royalty converter or worker.
  Entry3 API source rows carry no route ID or Entry executor pin.

Immediate governance authorization has no timelock. Chain policy setters are
read dynamically only by matching reviewed consumers; a changed worker route or
runtime/configuration requires the documented journal-preserving reviewed rollout.
Old concurrent quotes can become invalid and need new review; a confirmed
approval is not repeated blindly. Already mined operations cannot be undone.

To stop an input immediately, use `ActivationAssets.setAsset(token,false,expectedCodeHash,reviewHash)` with the exact ETH-zero or fixed-ZZZ token and nonzero review hash; fresh Entry3 has no routes to disable. Disable paths deliberately avoid dependency calls needed for enabling; they can help when a token/feed is broken. Previously attached LP, shares and claims are not erased. Re-enabling requires valid current token/feed/code checks and new quotes. Pool configuration cannot silently re-enable an explicitly disabled source. See [Entry and source policy](ACTIVATION_ENTRY.md) and [routing](ACTIVATION_ENTRY.md#routing-controls).

## Pool admission and retirement

The [current physical LP rehearsal](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/pool-lifecycle-20261120/REVIEW.md) completes native Manager mint/increase, intended rollback, actual fee collection/no-repeat and closure on a new isolated fork. It uses typed test custody/control/price/funding fixtures; it is not a permission for an EOA to call Vault-only Manager methods, holder principal withdrawal, or production Entry/route qualification. The burned NFT is the underlying Uniswap position NFT, not a PoPL collection NFT. Final pool selection and actual sources/routes/depth remain unapproved.

### LP deadlines and ABI scalar inputs

The unchanged base contract accepts `now <= deadline <= now + 600 seconds`, using chain block time. Obtain a recent reviewed head and prepare a short deadline with room for inclusion; re-simulate when inputs/head or market conditions change. A one-hour deadline is invalid. The isolated fixture uses fresh300-second deadlines after owned empty test blocks; this does not instruct mining public blocks or changing a production clock. For native/token amounts use exact raw integer units, and ABI Booleans are `true`/`false` (not Python string spellings `True`/`False`). The rehearsal wrapper was corrected; no contract, financial guard or manual permission changed. Existing call tables and operation-specific input snapshots remain authoritative.


For a supported new LP venue, qualify the SAME native ETH/fixed-ZZZ identity, feeds, exact venue key/manager and strategy. Rewards books were bound before seal; a later same-pair fee tier does not call `Rewards.addAsset`. Then governance calls `configureNative`; the removed generic pool `configure` entrypoint is unavailable. Not every Uniswap v4 hook/native pair is supported. Native admission permits only supported static, hookless ETH/ZZZ keys on the pinned Robinhood dependencies; immutable bindings are not arbitrary venue plug-ins.

### One contribution pool at a time

**Test target versus production selection:** the supplied `0x501122...afe1b` pool
remains authorized for isolated fork tests even with zero active liquidity. Capture its
unmodified state first; any test liquidity must be added only to the new owned fork and
identified as synthetic depth. Preserve existing Anvil state and do not fund or change
the public pool. A locally funded success does not qualify independent depth, price
feeds or production routes. [Scope and next
rehearsal](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/test-pool-scope-20261120/REVIEW.md).

`PoolRegistry.contributionPool()` is the only pool whose `depositsEnabled` flag
can be true; zero means new activations/top-ups are stopped. Initial production
configuration must use the operator's later-selected, independently reviewed
compatible native ETH/fixed-ZZZ pool. The existing integration target
`0x501122bfd256e408a63bddad901cc19a2512d74b2006f0474a3cf480e94afe1b`
is a dated reference, not a required or approved launch destination.
Selection may change among compatible fee tiers; it cannot change this
deployment's fixed native ETH/ZZZ pair, chain or pinned core bindings. A second
enabled pool is rejected even through governance; comments/UI restrictions are
not the enforcement boundary. Disabling only operations retains its selection.

To switch contributions after sealing:

1. Review the supported destination and full config. It may be admitted with
   `depositsEnabled=false` for preparation/maintenance; this does not select it.
   Read `Vault.poolBucket(target)` and the existing bucket identity. If unreserved,
   call `Vault.reservePool(target,existingBucket)` **before** enabling destination
   deposits. If already reserved, require the same intended bucket. Never guess a
   new bucket ID: alias reservations and four registered bucket slots are permanent;
   an incorrectly selected bucket is not later reassigned/merged by moveFunds.
2. Governance disables the current pool with `disablePool(oldId,true,false)`,
   then fully validates/enables the new config through `configureNative`. When moving an existing shared bucket, **move it before
   enabling destination deposits**: admit the target with deposits=false and
   operations=true, disable source deposits, execute the guarded same-pair
   `Migration.moveFunds(bucket,target,minLiquidity,deadline)`, then enable target
   deposits. The existing move guard requires target operations, not deposits.
   If the governance wallet supports a reviewed atomic batch that preserves it
   as each target's caller, it can include this ordered sequence; target failure
   must revert the whole batch. Access does not supply a batch executor. Enabling first lets another activation
   occupy the destination bucket and block the intended move. If intentionally
   stopping first in a separate transaction, a failed enable leaves deposits
   stopped; retry only after resolving validation failures.
3. Verify `ContributionPoolChanged`, the getter, old flag=false and new flag=true
   at a confirmed block. Update the API's reviewed target/runtime pins and UI;
   discard old quotes and simulate fresh ones. Cancel obsolete wallet proposals.
4. A selection-only switch does not move LP. Existing NFTs in the old pool cannot top up until their shared bucket is moved
   to the selected destination, or governance switches contributions back. The
   selection alone does not move liquidity. Use the guarded migration/parking
   procedure; old claims, historical accounting and permitted maintenance remain.

For incidents, dependency-free `disablePool` clears the selection only when
stopping that pool's deposits. Repeated stops of a historical pool cannot clear
the new selection. Full `configureNative` with deposits=false also clears selection,
but still requires healthy dependencies. Roll back a selection using the same
validated switch; mined contributions cannot be undone. A canonical replacement
must explicitly configure its own selection; this is not imported economic state.
No new role or governance delay is introduced, and an already sealed old registry
cannot gain this rule through a configuration call.

The Vault has **four historical local bucket slots**, including permanent reservations/imports. Before a permanent reservation, read
`Vault.poolBucket(poolId)`, `VaultCanonical.bucketIdentity(poolId)`,
`VaultCanonical.aliasBucket(poolId)` and `Vault.bucketCount()/MAX_BUCKETS()`
from the same confirmed state. Enumerate `Vault.bucketAt(index)` for indexes
0 through count minus one to determine registration. There is no public
`registeredBucket` getter; registration is derived from the complete actual
bucket list, not a guessed mapping call or a supplied JSON flag. For a new
uninitialized first-activation target, use its exact canonical bucket ID if
reserving; arbitrary nonzero placeholders can permanently prevent activation.
Unreserved first activation can create its canonical slot only if capacity is
available. An already initialized bucket moved from another pool keeps its
original ID; do not force it to the destination pool's newly derived ID.

Do not execute destination reservations before canonical header import: the
importer requires empty local sequence/buckets/aliases and later imports the
authenticated source aliases. A planned inherited mapping is not permission to
pre-populate the replacement. The current schema17 observer checks these facts;
its narrow reservation status is not full transaction approval. A bad permanent
reservation has no delete/relabel fix: assess remaining capacity/another reviewed
pool or a fresh pre-deployment candidate, rather than rewriting off-chain state.

`Vault.reservePool(poolId,bucketId)` is governance-controlled and consumes permanent identity/capacity; repeated matching reservation is idempotent. An unfunded reservation cannot simply be deleted to recover capacity. Check occupancy/history before admitting or reserving a new bucket. Existing bucket moves/returns reuse their identity, subject to pool occupancy; NFTs cannot be arbitrarily split/merged by an admin operation.

| Desired effect | Action | What remains |
| --- | --- | --- |
| Stop fresh activation/top-up into one pool | Governance calls `PoolRegistry.disablePool(poolId,true,false)` | Existing custody and claims remain; it does not withdraw LP or stop every maintenance operation. |
| Stop ordinary price-guarded maintenance in one pool | Governance calls `PoolRegistry.disablePool(poolId,false,true)` | Existing LP remains at the venue; fresh contributions also fail execution guards. Governed exit paths can still exit a disabled source with their own checks. |
| Retire a pool but preserve users' rights | Disable new contributions, cancel conflicting plans, move or park the bucket using the next section | Retain pool/history/receipts; do not delete indexer history or reward assets. |
| Resume use | Review dependencies, configure intended flags, verify live/pause/preparation state, re-quote and simulate | Enabling a flag does not relocate parked LP or restart a stopped server. |

**Disable without healthy dependencies.** `PoolRegistry.disablePool(poolId,disableDeposits,disableOperations)` only clears the selected flags of an already admitted pool. Use `(poolId,true,true)` to clear both. A `false` argument leaves that flag unchanged; it never enables anything. At least one argument must be `true`; repeated stops are safe. The function does not call tokens, prices, wrapper, hook or venue, and does not change the PoolKey, range or limits. Read `get(poolId)` and the resulting flags in `PoolDisabled` after execution.

**Reopen only after validation.** Read the complete current config, set the intended enabled flags and call `configureNative`. After terminal exit only Ready-phase, deposits-disabled reserve venues may be restored. Full fresh token/price/admission/venue checks still apply; a failed attempt leaves the stopped config unchanged. A previously approved operation can still be executable: cancel obsolete approvals and coordinate keeper/user transactions before reopening. A stop cannot undo a mined transaction.

Both stop and re-enable are exact immediate governance operations; there is no new guardian or keeper permission. Global pause does not block these configuration controls. Preparation, frozen/importing/retired lifecycle states do block them: cancel reversible preparation first if configuration is needed, or use permitted drains. The existing guardian global pause remains available for incidents. `operationsEnabled=false` is not a universal freeze: claims, transfers and some receipt/harvest/exit paths are separate. For a protocol-wide incident use the stop matrix.

### Reserve a correct bucket without moving LP

1. Finish the complete module and Migration/validator bindings; read the current
   `Vault.canonicalModule()` and `Migration.validation()` addresses.
2. For a new bucket, read `VaultCanonical.bucketIdentity(poolId)` with the exact
   admitted pool ID. Use its uint256 result unchanged. It preserves canonical
   origin through replacements; do not hash the current Vault address manually.
3. Inspect `Vault.bucketCount()`, `bucketAt(index)` and `poolBucket(poolId)`.
   Governance calls `Vault.reservePool(poolId,bucketId)` with zero ETH. New-ID
   typos reject before capacity/alias writes. Repeating the same mapping is
   idempotent; reassignment remains forbidden. Valid reservations are permanent.
4. For a pool move, preserve the existing registered bucket. An alias consumes
   no new bucket slot. The read-only
   `CustodyValidation.validReservationIdentity(poolId,bucketId)` checks identity
   only; it neither grants authority nor validates pool admission/capacity.
5. Verify `PoolReserved`, the mapping and count. Reservation does not move funds,
   enable deposits or create LP. Do not alias an empty other-pool reservation as
   a fresh activation destination: activation still needs its canonical domain.
   Use the separately reviewed move/resume procedure for actual existing LP.

External swaps do not change these IDs. A different deployment target/lifecycle
still needs refreshed review. No restart is required for the contract call;
matching new runtimes/services are adopted only through their separate procedure.

## Custody and LP migration

There is **no external handoff custody address** in accounting7/custody5.
[Collective holder exit](HOLDER_COLLECTIVE_EXIT.md) replaces both principal and
royalty-custody drains. Normal moves and parking remain reversible before exit.

| Need | Exact control and verification |
| --- | --- |
| Switch to another same-pair pool | Admit the reviewed native ETH/fixedZZZ fee tier. Simulate governance Migration.moveFunds(bucket,pool,minLP,deadline); verify actual LP/ticks, unchanged shares, retained value and deliberate sole contribution-pool cutover. No external recipient. |
| Temporarily park LP | Pause; use exact Migration.park(ParkingRequest), current nonce/epoch/LP/shares/currencies and raw minima. Principal remains attributed in the Vault. No USD oracle required; venue/token checks remain. |
| Restart parked LP | Before collective exit, revalidate feeds/venue/limits, unpause and call Migration.resume(bucket,pool,minLP,deadline). Verify actual LP and unchanged shares. |
| End collection LP | Governance pauses and calls `Migration.beginCollectiveExit(reviewHash)` once. Requires at least one funded bucket. Irreversible. Enumerate `settlementBucketCount()` and `settlementBucketAt(index)` from zero. Call `closeBucket(id,minimumETH,minimumZZZ,deadline)` only for outstanding snapshots. Raw principal units, Unix deadline within ten minutes, no swap. |
| Deliver principal without holder action | Governance waits for `remainingBuckets()==0` then calls `allocatePrincipal(maximum)` for 1–32 ordinals until Ready. Call `distributePrincipal(ids)` for 1–32 NFT IDs. Reconcile each `principalOf(id)` and `claimablePrincipal(id)` plus both remaining totals. A successful batch can stop early without a deferred event. |
| Rejected or pending owner payment | Both legs remain owed on rejection. Retry unpaid IDs after receipt review. In Ready the current owner can call `claimPrincipal(id,recipient)` for a positive unpaid allocation even before a batch. No governance or ERC721 operator redirection. [Exit reconciliation](HOLDER_COLLECTIVE_EXIT.md#operator-procedure). |
| Token/chain migration | Exit returns assets to holders; no protocol bridge, issuer exchange or external treasury custody remains. A fresh project/deployment does not inherit these principal rights automatically. |

The exit is permanent: unpause cannot reopen minting, activation, growth,
rebalancing or resume. Current ownership carries unpaid principal and previous
unclaimed rewards. After payout there is no second principal payment on sale.
NFTs remain transferable/royalty-eligible; all LP earnings end after final close.
Whole-collection handoff after exit is blocked because its importer does not
carry terminal principal settlement. Follow the complete runbook for exact
phases, minima, rounding, failure recovery and receipt reconciliation.

### Reconcile holders with several NFTs

Build payout batches from actual NFT IDs, not wallet addresses or mint ordinals.
A wallet may appear repeatedly and own a mix of dormant/activated NFTs with
unrelated tiers, rarity and LP shares. Allocate all captured ordinals first;
then total each payable ID's raw ETH/ZZZ for its current owner. Dormant/zero
allocations do not need delivery and may retain paid=false with nothing owed.
Rarity/visual tier are never payout multipliers. Old reward claims are separate.

Read principalOf(id), claimablePrincipal(id), remainingETH/remainingZZZ and
receipt PrincipalPaid/PrincipalDeferred for each submitted batch. Do not infer
all IDs succeeded from one successful receipt. Verify the actual paid owner in
the receipt if NFTs transferred since preview; other NFTs in either wallet must
retain their own rights. Retry only unpaid nonzero allocations. Group transfers
by wallet for reconciliation, accounting separately for network gas and other
transactions when comparing wallet ETH balances. No service restart or protocol
setting change is required for multiple NFTs per wallet.

## Indexer fetch failures and retry limits

A refused `eth_getLogs` request does not always mean its block range is too
large. Current source stops range shrinking for known rate/authentication,
wrong-chain, expired work, invalid-parameter, missing-block, protocol and transport
failures. It preserves the original error and makes no new ingestion/cursor
advance from that refused fetch. A legitimate reorg reconciliation can already
have rolled back stale history before the later failure.

Opaque range-size errors and HTTP413retain bounded shrinking down to one block.
The shared transport's existing retries and the next normal polling iteration
remain; this change does not promise no retries anywhere. If the provider
documents a smaller supported range, review a smaller positive `block_chunk`
in the indexer configuration and use the normal controlled restart; preserve
its existing cursor, confirmations and database identity. Do not infer a new
chunk size from a rate/authentication or malformed-response failure. Inspect sanitized
failure evidence, review provider limits and recover at the same confirmed
history boundary. Do not reset a database, accept missing logs as zero or lower
confirmation/canonical checks. Preserve DB/raw/WAL backups and authorize the
normal stop/dry-run/restart process separately before adopting source changes.
No schema, stored event format or checkpoint identity changes solely for this
indexer scheduling correction. [Evidence](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/open-tasks-audit-20261113/REVIEW.md).

## Keeper interruption and recovery (Q06)

This is an off-chain service procedure; no contract write is required to restart
the keeper. Source publication does not restart or upgrade an installed service.
Use the actual reviewed unit/configuration, never an isolated test unit name.
See [Q06 evidence and limits](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/q06-keeper-recovery-20261117/REVIEW.md).

| Situation | Operator action / required input | Expected result |
| --- | --- | --- |
| Review the target supervisor | Read `systemd --version`; inspect the exact installed unit/drop-ins and `systemctl show <reviewed-unit>` for WatchdogUSec, WatchdogSignal, NotifyAccess, KillMode, SendSIGKILL, FinalKillSignal, LimitCORE and WatchdogTimestampMonotonic. | Matching effective safeguards. |
| Stop for reviewed maintenance | Stop/fence the exact reviewed unit and every signer descendant; preserve source/configuration and the original state, nonce, fee review and pending records before any controlled upgrade. | No overlapping signer. |
| Stop arrives while intent saves | Leave the saved hashless intent intact. Matching source observes stop before signer launch; inspect exact evidence and reconcile before new work. | Conservative recovery block. |
| A transaction hash is saved | Restart only the reviewed compatible source/configuration; recover that SAME hash and actual canonical receipt/cost before new work. | No repeat transaction. |
| Intent has no hash | Fence the old signer; reconcile exact chain, signer, nonce, transaction identity, fee review and canonical evidence. Follow `--resolve-pending` in the recovery runbook where applicable. | Never blind resend. |
| HTTP is progressing slowly | Completed attempts report main-thread watchdog progress; bounded failure remains degraded health. Do not increase timeout or reset state just because the whole failover exceeds120s. | Progress differs from blockage. |
| HTTP never completes / signer stalls | Inspect the actual manager result, all old descendant PIDs/cgroup and lock ownership before restart. Source120s watchdog,120s stop and30s restart are separate clocks; full recovery can take longer. | No assumed instant recovery. |
| Roll back source | Stop/fence first; restore a reviewed compatible code/unit pair while retaining the original journal and pending fee schema. Inspect effective settings again. | No journal relabelling. |

The 17 November Q06 partition used unprivileged private-network units, synthetic
contracts and an inert signer; its dispatcher proved recovery only. Later
[stock-daemon/Cast](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/ubuntu-complete-20261124/REVIEW.md),
[supervisor](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/ubuntu-supervisor-20261125/REVIEW.md) and
[c810 startup-limit recovery](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/keeper-full-audit-20261126/REVIEW.md)
provide separate finite proofs. Actual-provider delays, uncovered fault classes,
off-host restore/fencing/alerts, additional restart-storm cases and sustained
full-feature operation remain open. Existing services and journals remain
unchanged; the desktop chat heartbeat stays paused.

## Dependencies and pricing

| Change/problem | Control and checks | Fallback/limit |
| --- | --- | --- |
| USD source pair / freshness / disagreement | Governance `Oracle.setDualFeed(token,primary,secondary,maxDeviationBps,reviewHash)`; verify two independent reviewed sources, exact runtimes/decimals, valid current rounds, append-only identity and `priceBounds` fingerprint | Both sources are mandatory. No single-source, stale or $1 fallback. Spot composite sources require explicit review; an unreviewed target-pool spot is not a fallback. Disable affected work and follow the [pricing recovery procedure](#configure-stop-and-recover-usd-pricing---2026-10-24); raw funded claims and explicitly approved raw custody retain separate rules. |
| Sequencer feed replacement | `setSequencerFeed(source,expectedCodeHash,reviewHash)` after reviewing the new nonzero source | Replacement does not require the failed old feed to work. Existing recovery grace remains. No setter removes the protection by setting zero. |
| Pool manager, token, router or optional historical hook change | Compare actual code/config/authorities to the deployment pins; stop affected work | Some source/route policies can be replaced, but immutable venue bindings cannot be patched by changing a manifest. New unsupported implementations require compatible reviewed replacement work. |
| Contradictory pool sqrt/tick/fee observation | Unsigned contribution/route reviews and observed/manual inventory gates reject inconsistent integer slot0, malformed directional protocol fees or reviewed static-fee mismatch. Valid downward-crossing boundary ticks are preserved. | Stop the affected preparation/release review; retain sanitized block/hash/error evidence. Compare the same canonical block using a reviewed independent provider and check runtime/key pins. Do not edit the tick, relax checks or substitute latest state. Consistent fabrication still requires provider review; this validator is not authentication. [Market/input review](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/market-adversarial-20261026/REVIEW.md). |
| Malformed RPC identity/JSON or ambiguous success/error | Shared read transport rejects noncanonical chain quantities, duplicate fields, nonfinite values and invalid envelopes; decoder limits become bounded sanitized failures | Preserve pending intent/index evidence, compare the same canonical block at a reviewed alternate endpoint and inspect fixed error diagnostics. Do not relax parsing, guess zero, reset a journal or resend a saved transaction. A malformed result+error is not qualified missing-block rejection. [Exact scope](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/system-adversarial-20261026/VERIFICATION.md). |
| Stalled DNS or continuously trickled RPC data | Qualify the source120s systemd main-progress watchdog with matching code/unit, systemd>=240, main notification and full cgroup SIGKILL/no-core settings | A socket timeout alone is not total elapsed time; standalone commands remain unsupervised. Rehearse all-descendant kill/lock release and exact pending-journal recovery, with no automatic resend. Do not change a running unit without authorization. [Watchdog procedure](KEEPER_RECOVERY.md#stalled-rpc-and-progress-watchdog). |
| RPC/trace/archive outage | Use chain-checked reviewed endpoints with required hash-pinned reads and trace/receipt semantics | Never fall back to latest/unconfirmed state or a wrong chain. Serve unavailable status; retain indexes/state. |

Changing off-chain code hashes to whatever is currently deployed is not a review. Verify proxy implementation and external control as well as runtime bytecode. Governance configuration during canonical preparation is blocked; cancel preparation only if reopening is intended, not to bypass a migration freeze.

The [read-only LP report](KEEPER_COORDINATION.md#read-only-operation-review)
now shows `checks.local_retry` for each selected action. A matching future retry
deadline reports `not_due` for enabled, active work; disabled/inactive jobs keep
their earlier classification. Missing journal data remains null/unavailable.
Pending/lifecycle/authority blockers stay first. Wait and review again, or recover
the original journal; do not clear a retry or resend a saved transaction.

## Revenue operations

[Accounting7 LP rewards](EXACT_LP_ALLOCATION.md) connect to Vault, Membership,
claims, conversion and the matching canonical coordinator. Vault calls `syncShares`
after its atomic share writes. Membership calls `syncMembership` after activation.
Both settle earlier fees with stored old weights first. No manual checkpoint or
weight change is required. `Rewards.claim(id,asset)` or the fixed ClaimRouter
pays only the actual owner. Pause preserves funded claims while canonical state
is operating. `claimableComponents(id,asset)` reads the breakdown without a price feed.

A real `PoolManager.donate` becomes funded fee growth and is allocated at harvest
like other actual LP receipts. An unsolicited raw Vault balance remains a prefund,
not NFT income or new shares. Do not describe funded earnings alone as organic
trading volume or a sustainable yield; donation/wash-flow intent is not classified.

Hourly harvesting funds the 5% compound reserve; it does not require a compound
transaction at the same time. Compound itself harvests first before releasing
and reinvesting the reserve. Claims run neither job. Currency-specific
`compound_thresholds` already exists; use reviewed raw thresholds for both
actual ETH/ZZZ currencies. Idle compounding requires that map; the reserve-only
legacy/common fallback is not a qualified production economic threshold.

Revenue is receipt-based, not a per-minute promise. **80/10/5/5 is fixed**: individual LP shares / equal activated-NFT collective membership / compound reserve / buyback reserve. Rarity only weights the separate royalty ledger at x1/x2/x3. Allocation occurs at actual harvest. The 10% denominator is activated membership at that allocation, not remaining unclaimed NFTs; a claim never redistributes funds or runs the 5% jobs. Source: [timing and arithmetic](ECONOMICS.md#allocation-reinvestment-and-claim-timing).

| Operation | Entry point / owner of action | Verify and recover |
| --- | --- | --- |
| Harvest selected pool LP fees | Permissionless `Vault.collectFees(bucketId,deadline)` while live and locally active | Verify actual venue fees collected and funded 80/10/5/5 allocation. The existing hookless integration target has a static 1.002% LP fee; PoPL earns its eligible position's share, not Uniswap's separate protocol fee. No creator payment is required for this LP income. |
| Compound | Keeper `Compounder.compound(bucketId,minimumLiquidity,deadline)`; contributions/rebalances also pull the bucket's compound reserve | Current Budget4 / policy3 compound waits after both the last compound and LP replacement, and yields to eligible rebalance/range selection. Uses attributed backing and guards; funds never pass through keeper. Holder claim balances are separate. |
| Buy back and burn | Keeper `Buyback.execute(token,amount,poolId,deadline)` | Check reserve, oracle value ≤ current `operatingTradeUSD` ≤ reviewed `maxTradeUSD`, swap minima, actual ZZZ acquired and total-supply reduction. Governance tunes the operating ceiling with `setOperatingTradeUSD`; zero stops buys. The buyback target is immutable and must be the same ZZZ as contribution and collective holder return. There is no retargeting setter. Bind Buyback before `Migration.configureZZZ`; mismatched or unbound targets cannot complete setup. Token migration requires collective holder return and a fresh reviewed deployment. |
| Bind LP ZZZ book | Pre-seal governance `Rewards.addAsset(ZZZ_TOKEN)` | Exactly native ETH plus fixed ZZZ, maximum2total. One-time pre-seal binding, separate from venue or royalty admission. |
| Receive marketplace royalties | `NFT.royaltyInfo(tokenId,salePrice)` returns the NFT's royalty receiver and requested 5% | Configure marketplaces with the **returned contract receiver**, never a manager wallet. ERC2981 is a request, not universal enforcement on every marketplace. |
| Admit royalty currency | Governance `NFT.addRoyaltyAsset(token)` | ETH and independently reviewed ERC20 payment currencies are claimed as received; no royalty swap/oracle/route. Default16ERC20+ETH capacity can expand through reviewed governance to64ERC20+ETH after gas qualification. Pre-admission/no-cohort receipts require reviewed original-currency allocation; earned/deferred/opening rights remain protected. Admission does not restrict marketplace sales. |
| Synchronize/claim royalties | Permissionless `RoyaltyRewards.sync(asset)`/`syncAll`; actual owner calls ledger `claim` or bounded ClaimRouter | Direct royalty claim synchronizes pending admitted receipts. LP claim does not harvest new venue fees. Use current owner and actual funded amounts. |

A holder can claim both streams in a **1-32 operation atomic ClaimRouter batch**, or claim individually. One failed operation reverts the whole batch; simulate and split by asset/NFT if needed. No operator can choose a different beneficiary or claim just because it holds ERC721 approval. All unclaimed rights follow the current NFT owner; already paid funds do not travel with it. An escrow that owns the NFT is the contract-level holder. Lifetime claimed display requires complete confirmed index history, including predecessors after replacement.

32 is only a count ceiling. Fresh7 cold32-entry testing measured31,085,813raw
execution gas, above the unchanged12M service budget. Use the gas-aware next-batch
planner or smaller exact simulations, then replan after confirmation; do not raise
gas/fee limits or repeat a confirmed claim to make a stale review work. The direct
single-currency fixture measured1,259,505raw gas, excluding transaction overhead.
These are controlled-host measurements, not target-chain approval or a fixed
recommended batch size. [Scope](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/exact-lp-integration-20261106/VERIFICATION.md).

Pause generally preserves claims and transfers while canonical state is operating. A frozen/retired deployment has different rules; follow lifecycle status rather than presenting a failing claim button. Failed payout tokens, blacklists or recipient callbacks may still block their claims. There is no generic admin seizure/sweep/rewrite to clear a liability. Keep actual funded balances distinct from unharvested fees and UI estimates.

Stop scheduled compounding/buybacks using reviewed keeper configuration or by stopping/revoking the keeper. Accumulated reserves remain classified on-chain; no automatic transfer to the operator is allowed. Only LP reward conversion uses its separately bound guarded converter; royalties are claimed in their original currencies without a converter. LP payouts and the fixed 80/10/5/5 allocation are unchanged. Creator-payment inboxes and measurement jobs are retired. See [royalty/claim behavior](CLAIM_ROUTER.md).

Before enabling automated revenue operations, review the actual
[schedule and reserve checks](OPERATIONS.md#reward-timing-and-maintenance-schedule).
The historical accounting4 example polls every 60 seconds, evaluates eligible
confirmation every 240 seconds and schedules standalone
harvests every 3600 seconds (one hour), independently from rebalancing;
standalone compounding is off and `buybacks` is empty. These are blocked sample
settings, not an enabled production promise. Do not put swaps/compounding inside
the holder claim: a failed strategy or buyback should not block funded LP claims.

For a manual independent harvest, governance can call
`Vault.collectFees(bucketId,deadline)` directly; the deadline must be no more
than ten minutes ahead. The same transaction collects actual shared-position
fees and allocates80/10/5/5 to whole-unit books/reserves. The function is permissionless:
a caller pays gas but cannot choose the split or recipients, move principal or
initiate collective exit. The keeper normally submits it automatically. Native
ETH receipts fund ETH claims immediately; ZZZ portions still use their separate
reviewed conversion path for ETH settlement. Reserving the 5% allocations does
not execute compounding or buybacks. Sealed/live active custody and other guards
remain; no harvesting after terminal LP exit.

For that manual call, resolve `bucketId` from `Vault.nftBucket(actualNftId)` or
the authenticated bucket inventory, not the LP NFT ID or pool hash. Dormant
NFTs have no attached bucket to harvest. Read a fresh chain timestamp and choose
a deadline from that time through ten minutes ahead (the keeper uses180seconds).
Simulate the exact call from the sending wallet; it pays gas. One transaction
collects both registered legs, including a filled/mixed/outside residual, and
leaves their IDs, liquidity and NFT shares unchanged. Verify the canonical
`FeesCollected` and per-currency funded allocations;0/0is valid and needs no
allocation log. If either leg fails, the entire call reverts. Pending receipts
must be recovered by the same hash before retry; a manual call is not silently
adopted into the keeper's own harvest clock.

Small receipts carry to20raw-unit baskets. The existing share/membership barrier assigns remaining<=19raw units to incumbent individual rewards; this is a split-dust exception, not a second harvest. Fresh7 allocated LP units are wholly assigned and claimable, including the final unit. Old6 fractional receipts keep their historical semantics. [Current LP rule](EXACT_LP_ALLOCATION.md) and [integration review](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/exact-lp-integration-20261106/REVIEW.md) distinguish allocated books, unallocated receipts and upstream collection rounding.

### LP fee conversion and claim gas operations

LP fees arrive as native ETH+the SAME fixed ZZZ used by the LP. ETH is already
payable; earned ZZZ remains visibly awaiting conversion until the separate keeper
operation succeeds. Claiming does not force a swap. Normal ETH claims select ETH;
the current owner can explicitly claim source ZZZ as recovery. Royalties remain
original-currency settlement4 and never enter the LP converter.

Review the [fresh7 conversion procedure](LP_ETH_SETTLEMENT.md#exact-lp7-capacity-and-recovery)
for bounded affordable subsets, cursor continuation, strict pre-send probes and
late deadline/day-budget stops. Do not repeatedly sign one failing large batch,
reset journals, widen caps automatically or diagnose every EVM refusal as a token
fault. A valid smaller batch needs its own fresh quote/simulation and saved intent.
V3 manual conversion now requires both wrapper and native ETH references, plus
authenticated18-decimal wrapper behavior; missing feeds correctly defer conversion.

After terminal collective exit, already-earned ZZZ can still convert: governance
explicitly calls `Access.setPaused(false)` once permitted reward work should resume.
Keep the reviewed converter/route, usable external liquidity, prices and keeper
budgets available. This unpause cannot reopen principal. LP conversion routes are
separate from reserve-only PoolRegistry admission; keep custody5 keeper principal
distribution disabled. Already-funded ETH/source claims remain available while paused.

The default backend12M is policy1 software, not an on-chain governance gas cap.
Optional [policy2](FRONTEND_TRANSACTIONS.md#reviewed-gas-policy2-operator-configuration)
makes the operator file's `max_gas_limit` reviewable after sealing (21000–64M
engineering range, actual confirmed-block cap may be lower). It requires matching
schema2 consumers and full20% estimate headroom. Use the exact file/review/restart/
rollback procedure there; no running config or wallet/signing code changes here.
The router32 count ceiling stays fixed; ProtocolPolicy100k–1m internal-call limits
control different subcalls. Raising one does not raise the others or the network.

### Exact LP codec, currency and recovery controls

- Bind LP ZZZ once **before sealing** with `Rewards.addAsset(ZZZ_TOKEN)` after
  configuring the matching source identity. Native ETH already exists. This is
  not royalty-token admission and cannot add a third LP currency after seal.
  Before sealing verify `assetCount()==2`, `assets(0)==address(0)`,
  `assets(1)==ZZZ_TOKEN` and `isAsset(ZZZ_TOKEN)==true`, plus fixed source identity.
  Schema17 observes and rejects any other population; `Access.seal` alone does
  not prove this extension setup. The full release validator requires sealing,
  so perform these reads manually BEFORE seal rather than relying on a later pass.
  Omitting ZZZ cannot be repaired by post-seal admission; do not seal or use that
  misconfigured deployment.
- Read `Rewards.canonicalModule()`, then the child's `access()`/`rewards()` and
  exact runtime pins. It is constructor-created; do not deploy/bind another child.
  The complete schema17 inventory now has20 callable helpers plus2 inert data children.
- Use `RewardsCanonical.canonicalExport(row)` for operator reads during the
  coordinator's completed settlement/export phase. Parent `canonicalSeed`,
  `canonicalNode` and `canonicalBarrier` are **module-context reads**, not ordinary
  operator calls; table `M` marks their fixed-child context even though they are
  read-only. Parent `canonicalWrite`/`canonicalSend` are closed child-only hooks,
  never governance balance editors or a custody-exit recipient.
- For replacement, use coordinator steps in [whole-collection handoff](#whole-collection-replacement).
  Import NFT→Vault→Membership→LP→royalties→fees in order. LP seeds must finish
  before raw nodes. At most8rows per page; use smaller simulated pages if needed.
  Nonempty collections have2023LPnode rows (253pages), plus header/assets/NFTs;
  do not confuse aggregate rehearsal gas with one transaction or target fees.
- On interruption, read the SAME coordinator cursors/roots/backing flags and
  recover any submitted hash. Never regenerate old books from rounded balances,
  skip a monetary record or edit a journal to appear complete. Abort requires
  all transferred backing returned before reopening; source phase/books persist.
- Raw7 earnings replay, original-deployment checkpoint2 and lineage checkpoint3 are available; old
  checkpoint1 is incompatible. Keep complete raw history/WAL/backups. Do not
  relabel old6/V8 checkpoints, runtimes, Anvil accounts or saved operations.

### Coordinate compounding with rebalancing

Fresh Budget `IDLE_COMPOUNDING_VERSION()==4` exposes
`compoundInterval(poolId)` and `compoundReady(bucketId)`. Default compound
interval is 3600 seconds (one hour), independently from the 12-hour rebalance
configuration. This is earliest eligibility, not a promise to compound hourly.

Governance calls `Budget.setCompoundInterval(poolId,intervalSeconds)` on the
exact address returned by `Vault.migrationBudget()`. Allowed600 seconds-7 days;
verify admitted pool identity and `CompoundIntervalChanged`, then getter/readiness.
This changes no clock, shares or backing. It may be configured during ordinary
pause, but rejects preparation, non-operating canonical state and an active
captured operation. It needs no keeper restart; local scheduling intervals remain
additional delays and their JSON changes do require controlled restart.

Every standalone compound, including idle-only/no-swap, waits until
`max(lastCompound(bucket), Position.lastRebalance) + compoundInterval(poolId)`.
It yields to eligible rebalance or available optional adaptive selection. Rebalance
never reads lastCompound: compound cannot postpone the hard rebalance clock.
Keep automatic width selection disabled for the chosen manual operating policy.
Initial LP creation/replacement starts the compound wait; ordinary contributions
and harvesting do not reset it. A failed compound rolls back clocks and funds.

Current keeper policy3 verifies exact Budget runtime, mutual Vault binding and
capability4 before readiness. Enabled compound requires explicit positive
`compound_thresholds` for both actual ETH/ZZZ currencies; use raw units per asset.
Historical policy1/helper2 and older helper1 readers remain versioned separately.
No automatic journal or runtime migration is provided. Readiness does not replace
keeper authority, lifecycle, prices, gas, deadline or execution/backing checks.

Fresh accounting7/policy3 keeper source additionally waits while the main crosses
the 85% physical threshold, is outside its range, or operator width/mode/active
residual geometry is pending, including before
the 12-hour rebalance cooldown expires. This is service policy, not a new
contract restriction. Missing authenticated physical reader pins/data make
compound unavailable; due harvest remains independent. This also applies when
upgrading an LP-routing0 worker to the new source: qualify the reader bindings,
never invent a fallback or rewrite its journal. See
[coordination and read-only review](KEEPER_COORDINATION.md).

The maintained keeper now refreshes chain time after slow reserve/maintenance
reads **before** deciding whether enabled compound or standalone harvest is due.
The fresh head also supplies that action's deadline; a failed/retreated head is
not replaced with a guessed time. Pending-transaction recovery still comes
first. This avoids an extra polling delay when the interval passes during reads;
it does not promise a transaction at an exact hour. Existing intervals, gas
budgets and on-chain readiness remain. Adopting the changed worker requires a
reviewed controlled restart, preserving sender/configuration/journal identity;
no on-chain setting or old pending record is rewritten.

Harvest first creates the designated 5% reserve; standalone compound also harvests
before pulling/reinvesting it. Hourly harvesting and holder claims remain independent;
claims never run compounding/buybacks. Stop new compounds through local scheduling
or keeper revocation, reconcile pending hashes, and reopen only after fresh checks.
[Idle ownership](IDLE_AND_DUST.md), [policy/evidence](LP_EXECUTION_POLICY.md).

### Change the standalone harvesting interval

The fresh worker advances a successful standalone clock, or coalesces its own
successful compound/rebalance, only when exact saved calldata and canonical
receipt logs prove a matching bucket's Vault `FeesCollected` event.
A zero-fee collection counts; submission, reverts, ambiguous work, NAV changes
and unjournaled manual transactions do not. Missing optional proof preserves
paid recovery but leaves the clock unchanged. The next hourly collection is
measured from the verified receipt block time, not the wall-clock hour. Read
[proof and recovery rules](KEEPER_COORDINATION.md#harvest-clocks-follow-proved-collection).

As the sole operator, edit the **actual keeper service configuration**. The
setting is `maintenance.harvest_interval_seconds`, in seconds. The current
[historical accounting4 example](../keeper/config.holder-exit.example.json) uses **3600 = 1 hour**.
The historical accounting3 example retains 14400 seconds. This is an
off-chain scheduling change: no governance contract call, redeployment or
unsealing is required, and the 80/10/5/5 split does not change.

To use the current **one-hour** schedule, merge these fields into the existing `maintenance`
object, keeping its other settings intact:

```json
{
  "harvest": true,
  "harvest_interval_seconds": 3600
}
```

1. Identify the real service's config and unit/supervisor. Review its current
   pending intent, preserve the private config/journal/receipt evidence and
   follow [planned stop/recovery](KEEPER_RECOVERY.md). Stop only that authorized
   service cleanly and confirm it cannot keep signing from another host.
2. Set a positive whole-number interval: `1800` means 30 minutes, `3600` one hour,
   `14400` four hours. Review gas budgets before increasing frequency. Check
   `bucket_overrides["<actual bucket ID>"].harvest_interval_seconds` and `.harvest`:
   these override the global maintenance values. A bucket ID is not an NFT ID
   or a Uniswap pool ID. Change/remove only the intended override.
3. Keep chain, sender, runtime/authority pins, state/lock paths and original
   pending records intact. Run read-only preflight with the exact reviewed config:
   `python3 -m keeper.ops --config /path/to/reviewed-keeper.json preflight`.
   Reconcile pending work using its original evidence, not new assumed limits.
4. Under the authorized service rollout, restart the actual service with the
   reviewed config. The keeper loads config at startup; editing JSON alone does
   not reload it. Do not run another monitor against its journal alongside it.
5. Require a fresh healthy cycle with the matching `configuration_sha256`, then
   verify the canonical `FeesCollected` receipt when eligible and funded
   allocation when fees are nonzero. A valid 0/0 collection need not emit
   `FeesAllocated`. Health or dry run alone does not prove a harvest occurred.

The threshold uses the receipt block time of the last confirmed successful
`harvest:<bucket>` action or a proved own compound/rebalance harvest coalesced
into that clock. The latter requires matching canonical Vault event proof;
zero-fee collection is valid. Missing optional proof leaves the clock unchanged
while preserving paid recovery. Contributions, unjournaled manual activity,
submission, reverts and ambiguous work are not silently adopted. A restored
bucket label that disagrees with calldata/event cannot advance that clock.
Missing/mismatched optional proof still permits canonical paid nonce, spend and
receipt recovery; it may cause a redundant later harvest. Repair receipt-provider
metadata rather than changing the journal or resending paid work. A due harvest
gets a fresh180-second deadline after unrelated maintenance reads; a failed
fresh-head read does not submit an older deadline. A shorter
interval or no prior worker success record can make harvesting due at the next
eligible cycle. Restart does not reset the clock. Polling uses the
separate `interval_seconds` setting. Historical examples use 600 seconds; fresh
confirmation3 requires 60-240, with 60 in its example and 240-second eligible
observations. A harvest interval shorter than polling cannot make checks run
more often. Pending
receipts, other eligible jobs, pause/lifecycle and execution/gas guards can delay
execution; this is not an exact wall-clock promise.

If a price-dependent maintenance read/simulation fails, the keeper logs
`maintenance_deferred`; a due harvest can still pass its own normal checks for
the authenticated active bucket. This does not permit rebalancing with stale
prices. Invalid configuration/ABI, bad bucket identity, global pause and canonical
locks still fail closed. Treat degraded health as an issue to repair even when
fees were successfully collected. If any pending intent was saved, reconcile it
first; no fallback job may continue after an ambiguous submission.

Set `maintenance.harvest=false` to stop only scheduled standalone harvests;
implicit/manual harvesting and funded claims retain their existing behavior.
To roll back a schedule change, restore the prior reviewed config and repeat
the controlled restart/health checks. Never reset `last`, pending state, nonce,
budgets or health hashes to force a harvest or make a check pass. Review the
config change explicitly when using a backup bound to the old configuration.

### Tune or stop buyback trading

Read `Buyback.maxTradeUSD()` (reviewed maximum) and `operatingTradeUSD()`
(current limit), both USD18. The deployment default is the hard ceiling. Through
the current governance wallet, call the target directly:
`Buyback.setOperatingTradeUSD(limit)`, with `0 <= limit <= maxTradeUSD`.
Confirm `OperatingTradeLimitChanged(previous,current)` and the getter. Zero stops
new execution without querying the oracle or releasing reserves; it does not stop
LP maintenance, claims or royalty processing, and does not move accumulated funds.
Reopen by selecting a positive reviewed limit within the hard ceiling.
This is a per-trade USD limit, not a token quantity or daily/cumulative budget.
Current pricingV2 checks the upper admitted input price, rounded upward at token
precision. Reduce the raw task amount if disagreement makes it exceed the ceiling;
never switch to the lower mark just to make a batch pass.
Zero also stops direct ZZZ burns; it leaves the 5% buyback reserve backed in Fees.

Remove or resize the keeper's fixed `buybacks[].amount` tasks after lowering or
stopping the ceiling. The keeper still simulates exact execution; an oversized
task intentionally reverts and can cause error/backoff until its configuration is
adjusted. Do not clear pending journals or resend confirmed transactions. An old
review above the new limit fails at execution; inspect any already-submitted hash
before preparing another action. Pause allows configuration, while preparation,
canonical locks and reentry prevent it. A replacement reviews its own limit;
handoff does not copy the source's operating policy. Governance separately calls
`Buyback.setMaximumTradeUSD(limit,reviewHash)` to change the positive uint128
USD18 maximum. It must not be below operatingTradeUSD; lower the operating limit
first when shrinking. Verify MaximumTradeLimitChanged and both getters. This
changes no ZZZ identity, revenue allocation, holder entitlement or reserve. [Evidence and limits](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/post-seal-controls/VERIFICATION.md).

### Coordinate token and market dependencies

Use [Creator tasks / ZZZ team](../TODO.md#creator-tasks--zzz-team) to record public
ZZZ token controls, independent price sources and market continuity evidence.
Record each answer's date, authorized contact and supporting identifiers. Request
proof of control where relevant; never request a signing key. Creator-payment
terms, per-bucket funding receivers and measurement invoices no longer form part
of the selected hookless-pool operation. Marketplace royalties remain separate.

### Start a current keeper configuration

The shipped `keeper/config.example.json` is a historical accounting3 template;
`keeper/config.holder-exit.example.json` is historical accounting4. Neither is a
ready-made profile7 operating configuration. Do not merely relabel their version.

**Fixed-artwork V12 has a separate unsigned release.** Use the
[isolated V12 procedure](#run-the-unsigned-v12-keeper). Keep old writers,
packages and journals with their original releases. No live V12 configuration
is approved.

For the earlier mint2 build, prepare a separately reviewed configuration with accounting7, protocol_policy_version1, maintenance3,
confirmation3, portfolio2 and quality1. Select explicit `execution_price_version:1`
with `lp_routing_version:3` for the fresh execution-source capability; omission/0
retains the separately reviewed historical LP2 profile. Exact module/Budget/helper
runtime pins and reciprocal parents; the complete new policy/math/physical
executor graph; explicit 60–240 second main loop and new private state paths.
Earlier schema17/mint2 production observation is separate from keeper live
configuration; an inventory schema is not a keeper version or journal upgrade.
Leave live review/runtime pins unset and dry run enabled until real deployment
bindings, gas/spend limits, providers and schedules are qualified. Enable
compounding/conversions only with reviewed per-currency thresholds/routes, and
keep automatic width selection off for manual range policy.
Do not apply the fresh profile to an existing legacy journal or reuse its state path.
Preserve old hashes/nonces and follow [keeper recovery](KEEPER_RECOVERY.md).
Changing the example does not alter any installed service or saved journal.

### Marketplace currency and ETH payouts

Fresh royalty settlement4 pays original currencies: ETH, WETH, USDC or another
reviewed admitted token. No royalty converter, unwrap, route, feed or conversion
worker is involved. Use [settlement steps](ROYALTY_SETTLEMENT.md) and the complete
call tables. LP rewards keep their separate ETH-conversion policy.

Governance admits a reviewed token through `NFT.addRoyaltyAsset(token)`, including
after sealing, within configured capacity (initial16, reviewed maximum64ERC20 plus ETH). The current owner uses
`RoyaltyRewards.claim(id,asset)` or mixed `ClaimRouter.claimBatch` with at most32
NFT/asset/ledger entries. No approvals are required. Failed selected currencies
revert a batch; simulate/review healthy entries separately. Exact ticket units, prior
rights, current ownership and outage cohorts remain protected. Operators can
call permissionless `sync(asset)` after a token outage to enroll waiting NFTs.

With the fresh1M optional synchronization allowance, sixteen full-budget token
faults alone exceed a12M transaction envelope, before other activation work.
The operation must fail atomically if its approved budget is insufficient.
Qualify the admitted currency population and exact provider/transaction gas
limits; never assume a larger local test envelope is approved production gas.
No running service limit changes automatically with the policy default.

Many healthy currencies with expensive pending allocation can also exceed the
outer budget. You may call permissionless `RoyaltyRewards.sync(asset)` separately
for each healthy admitted currency, confirm, then prepare/simulate activation
again. This accounts existing entitlements; it does not pay or swap tokens, and
does not require a conversion worker. New receipts can recreate work. Do not
silently lower the isolated allowance, drop a currency, or raise a live outer
budget to hide a failed estimate; review the actual gas/capacity first.

### Royalty opening and capacity controls

Follow [the complete window/capacity procedure](ROYALTY_LAUNCH_WINDOW.md).
For the original V12 sale, read `RoyaltyRewards.mintEnd()` and
`mintEndRevision()` together at one confirmed block. Every successful end
setter increments the revision even for the same value. Refresh the sale
review and the matching SeaDrop settings after a change. No restart is needed.
V12 `ProtocolPolicy.mintFingerprint()` binds the sale policy. The unbound
direct-mint fixture uses `Vault.mintPolicyFingerprint()` to include the NFT,
royalty receiver, end and revision. Neither fingerprint is an input to
OpenSea calldata. Check the actual helper and platform terms separately.

Only on the original sale, set `NFT.setMintEnd(end)` to the final OpenSea stage Unix end BEFORE minting. Match
all mint paths. Governance can revise it while the previous sale remains open.
After closing it is fixed. Royalty claims open1hour later, independent of LP
claims. An activation at the deadline is late. Source's initial allocation is
lazy and automatic on healthy sync/claim/activation; no keeper opening job.
Zero initial participants and constructor/preadmission prefunds retain explicit
governance allocation. NFT ownership carries the rights, not an old wallet list.

For all reviewed unallocated units call RoyaltyRewards.allocateAllUnallocated
(asset,reviewHash). Read the exact return/event and remaining orphaned balance.
This never sweeps openingPool, earned backing or principal. For a partial
allocation keep allocateUnallocated(asset,amount,reviewHash). Both are irreversible
allocations under current active weights, require an open window/current sealed
lifecycle/unpaused/no preparation, and perform no payout or swap.

Changing end/capacity on-chain needs confirmed-state refresh, not an automatic
keeper restart. New currency admission additionally requires reviewed API/client
asset descriptors and the documented configuration reload procedure. Do not
relabel an old service or journal.

To exceed16ERC20 currencies, rehearse maximum cold/faulted activation and
API/history/canonical workloads, then governance calls
NFT.increaseRoyaltyAssetCapacity(newCapacity,capacityReviewHash), at most64.
Read assetCapacity and AssetCapacityIncreased; separately admit tokens and update
reviewed descriptors/worker profiles. Capacity cannot decrease or remove a token.
A review hash is not a gas proof. No public-chain expansion is qualified here.

Use reporting5 and explicit keeper royalty_settlement_version4 (no royalty swaps).
Old profiles/journals remain separate. [Canonical V12](CANONICAL_HANDOFF.md#royalty-opening-before-freeze) requires initial allocation of
every admitted currency complete before capture; sync each after opening first.
Emergency LP/terminal return remains independent. No server restart/deployment is
implied by a source/config edit; deploy reviewed matching services separately.

### Recover unexpected royalty currencies

Review [original-currency unallocated allocation](ROYALTY_SETTLEMENT.md#unexpected-currencies-and-unallocated-recovery).
For an unsupported asset review/admit it first; existing funds become unallocated.
Governance calls `RoyaltyRewards.allocateUnallocated(asset,amount,reviewHash)`
under recovery2, sealed/current/unpaused/no preparation and positive active weight.
Amount is positive raw units bounded by `orphaned(asset)` after sync; reviewHash
is a nonzero reviewed classification/beneficiary fingerprint, not an on-chain cohort lock. No swap, unwrap,
price, approval, external recipient or keeper authority. Accounted backing is
unchanged; source-currency orphaned decreases and exact ticket liabilities increase.
Existing earned/deferred/fraction funds are excluded. Verify
`UnallocatedRoyaltiesAllocated`, then holders claim the SAME asset. Success is
irreversible; failure reverts. No service restart is needed for the contract call.
Operating capacity starts16ERC20 and can increase after review to64;
pathological tokens remain a limit, not a sweep permit.

#### Stabilize the cohort for a reviewed recovery

Unallocated royalty recovery uses the active weighted cohort **when the
allocation transaction executes**. `reviewHash` records the review; it does not
freeze that cohort. An NFT activated ahead of allocation can join under the
approved economic rule. Already earned liabilities are never reallocated.

If a stable cohort is needed, governance can first confirm
`PoolRegistry.disablePool(currentPoolId,true,false)`, then read the cohort and
allocate the reviewed unallocated currency. This stops new activations/growth
through both Entry and direct Vault calls, without globally pausing recovery.
An activation ordered before the stop may still succeed. Keep global pause false
because royalty allocation rejects a globally paused controller. Restore the
reviewed complete pool configuration through `configureNative` afterward;
re-enabling requires healthy validation and is not a boolean-only undo. Existing
claims/transfers remain subject to their own rules. This is an optional use of
existing controls, not a new allocation permission or guaranteed recovery of a
broken token.

### Read royalty status and conversion history

Use [reporting schema5](ROYALTY_REPORTING.md):
`"royalty_reporting":{"schema":5,"converter":null}`. Authenticate exact runtime
and `ROYALTY_SETTLEMENT_VERSION()==4`, sale end and one-hour opening state.
Historical reporting3/settlement2 and reporting4/settlement3 remain separately pinned. Each currency has a separate raw claim,
eligibility and optional current-price USD value. Non-ETH funds are claimable in
their original currency, never pending ETH. Missing prices/metadata stay explicit.
Claims alone increase lifetime paid amounts. Old conversion history remains
historical and cannot be counted as new income. Rebuild/review checkpoints after
the semantic replay change; preserve original journals/runtime profiles.

### Exact-unit allocation and factory checks

Use [the complete exact allocation rule](EXACT_ROYALTY_ALLOCATION.md). Rarity
tickets are GCD-normalized so ideal integral shares remain exact. Every allocated
raw unit belongs to a ticket; there is no fresh royalty fraction/dust reserve.
True indivisible mixed-cohort leftovers rotate deterministically. Claims never
advance the rounding cursor or give the first claimant an advantage.

Use the [fixed code-data procedure](FACTORY_CODE_STORAGE.md). Match
RoyaltyFactory.CODE_STORAGE_VERSION()==2, creationCodeLength/royaltyCodeHash,
part0/part1 and both partCodeHash getters against independent final compiler
bytes. Authenticate both actual REVERT-prefixed data runtimes at one pinned
block using schema17; never accept self-reported pins. Construction creates
both children automatically. They have no operator call, funding or sweep.
Factory.create reconstructs the same ledger and binds its fixed controller.
Qualify exact constructor inputs and target gas; no deployment is authorized.

Optional royalty sync defaults to1m forwarded gas. A too-low governed value can
defer a healthy currency; simulate cold synchronization and inspect eligibility.
New currency admission/capacity still requires reviewed descriptors and actual
gas/work qualification. Current unsigned source helpers do not relabel an old
current3 site or old journal as the fresh native7 profile.

### Prepare and rotate an earnings checkpoint

Fresh7 uses full raw exact-tree replay by default, checkpoint2 for an original deployment, or checkpoint3 for the complete configured lineage. Preserve raw logs/WAL and never configure a checkpoint1 artifact for7. The builder chooses format1 only for historical accounting6/custody5/fee-intake1; no old artifact is relabelled.

Use [the exact checkpoint1/2/3 procedure](EARNINGS_CHECKPOINTS.md). The offline
`scripts/build-earnings-checkpoint.py` takes a reviewed API `--config`, confirmed
historical `--block` and new exclusive `--output`; optional offline budgets are
bounded separately. It creates only a candidate, without keys or contract writes.
Independently review its source/cutoff/raw-history evidence, then pin path/SHA-256
in `earnings_history.checkpoint` through a separately authorized API config/restart.
A served checkpoint must precede the complete24-hour window. Format1 preserves
historical fractions/cohorts; format2 preserves whole-unit trees, pending funds,
rounding phase, direct credits and royalty4 tickets. These formats support their
explicit6/5/1 and7/5/1 profiles without predecessors. Earnings use their reviewed
state; the new original-deployment exact7/read1 candidate also uses compact
history for ownership summaries with live rights and final checks retained.
Other readers keep their existing paths. Neither a printed digest nor a successful build approves
its own historical completeness or installs it in a running service.

On fault, preserve the artifact/config/WAL-consistent raw archive. A checkpoint
reorg, source change or malformed file is unavailable, never guessed zero. Restore
approved bytes, rebuild through reviewed bounded stages, or deliberately remove
the optional key/restart; full replay may still exceed its limits. No keeper,
nonce journal, wallet signing, pause or on-chain role change is required. No
installed service/configuration is changed by publishing this source.

For a replacement less than24hours old, choose an eligible older-epoch block so
the complete day remains raw across the handoff. Schema3 proves the current graph
before selecting that cursor; frozen/retired cursor states reject. Retirement
bookkeeping is checked without calling old royalty live-backing views, and every
NFT's lifetime paid/earned/remaining rights reconcile at the operating cursor.

| Tool/action | Required inputs | Example | Effect |
| --- | --- | --- | --- |
| Build lineage earnings candidate | Complete pinned lineage API config, eligible historical full block, new output path | `python scripts/build-earnings-checkpoint.py --config /secure/lineage.json --block ELIGIBLE_BLOCK --output /archive/new.json` | Prepare reviewed earnings prefix |
| Adopt after independent review | Exact candidate path and SHA-256; separately approved API stop/restart | `"checkpoint":{"path":"/archive/new.json","sha256":"REVIEWED_64_HEX_DIGEST"}` inside `earnings_history` | Enable bounded earnings replay |
| Advance same graph | Existing approved pin, later eligible block, new path | Same builder with later `--block` | Prepare later reporting prefix |
| Import matching extended graph | Complete target config with no checkpoint key, approved exact2/shorter3 path+SHA, eligible block, two new paths | `python scripts/import-earnings-checkpoint.py --config /secure/extended.json --prefix /archive/old.json --prefix-sha256 REVIEWED_64_HEX_DIGEST --block ELIGIBLE_BLOCK --output /archive/new.json --review-output /archive/import-review.json` | Prepare extended earnings candidate |

No wallet or on-chain call is used. Changed pinned reader/replay sources invalidate
old semantic pins, including1/2: rebuild/review, never edit stored hashes. The separate
importer changes no such source. The [explicit import
procedure](EARNINGS_CHECKPOINTS.md#import-a-reviewed-prefix-into-an-extended-graph) authenticates a strictly extended graph and every appended handoff using the
unchanged strict readers/builder. It preserves exact raw accounting and the entire
24-hour suffix. The separate producer-review file records new tool hashes and
false approval flags; neither file installs itself. Review and candidate are
published exclusively but not jointly atomically: inspect/preserve both paths
after interruption or error, then use fresh output names. Source publication
needs no service restart. Actual adoption requires the separately authorized
API configuration/restart above. No automatic rollout/pruning, signer or journal
change. Real archive/provider, maximum-state/long-history and restore qualification
remain open.

### Back up, verify and restore history

Use [the complete recovery procedure](HISTORY_RECOVERY.md) for current accounting7
API/indexer history. Snapshot all configured epochs and preserve exact checkpoint
bytes/full24-hour raw coverage. No wallet, RPC request, service restart or source
database write is needed. The tool never force-checkpoints source WAL. Ordinary
SQLite lock/SHM bookkeeping and legitimate concurrent writers remain separate.

| Tool/action | Required inputs | Example | Effect |
| --- | --- | --- | --- |
| Backup raw history | Reviewed API config; new directory under an existing parent | `python scripts/history-recovery.py backup --config /secure/api.json --output /archive/history-NEW` | Snapshot all retained history |
| Include import review | Same inputs plus exact sidecar path and externally reviewed SHA | Add `--review /archive/import-review.json --review-sha256 REVIEWED_64_LOWERCASE_HEX_DIGEST` to backup | Preserve reviewed import provenance |
| Verify sealed package | Bundle path; independently reviewed manifest SHA | `python scripts/history-recovery.py verify --bundle /archive/history-REVIEWED --manifest-sha256 REVIEWED_MANIFEST_SHA256` | Check snapshot integrity offline |
| Restore independent copies | Same verified bundle/SHA; another new directory | `python scripts/history-recovery.py restore --bundle /archive/history-REVIEWED --manifest-sha256 REVIEWED_MANIFEST_SHA256 --output /recovery/history-NEW` | Create separate recovery copies |
| Review larger offline job | Deliberate bounded time/total-byte allowance | Add `--max-seconds 120 --max-bytes 2147483648` | Bound offline recovery work |

Replace every placeholder. SHA-256 values have64 lowercase hex characters without
`0x`; these are not on-chain review hashes. Defaults60seconds/1GiB, maxima3600seconds/
1TiB; original API/event/graph/currency/checkpoint limits remain. Total bytes include
completion metadata/restore receipt; a near-cap restore may need its own larger
explicit allowance. Existing directories/paths are never overwritten; linked,
reparse, ambiguous, corrupt or unexpected files fail. Keep partial directories
after interruption and use a fresh path for retry. A manifest alone is not approval.

The generated profile removes RPC URLs/private paths and is deliberately offline.
Keep the original private configuration/credentials separately secured. Restore
does not install it: independently review new DB/checkpoint paths, source/runtime
and current canonical coverage before a separately authorized matching-service
rollout. Changing paths changes API configuration identity; checkpoint graph,
semantic pins, rights and original journals cannot be relabelled to match.
All snapshots preserve raw history, but are not globally atomic or proof of chain
completeness. Actual storage/off-host/host recovery still requires qualification.

#### Collection-scale history rehearsal

The [controlled 1,000-NFT record](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/history-scale-rehearsal-20261116/REVIEW.md) checks
three same-chain epochs, 900 active/100 dormant NFTs, exact LP/royalty units,
claims, conversions, the full 24-hour boundary, and backup/restore. It uses NEW
synthetic databases and controlled chain observations, never your installed DBs.

| Tool/action | Required inputs | Example | Effect |
| --- | --- | --- | --- |
| Rehearse isolated history recovery | A NEW output directory under an existing owner-controlled parent | `python -m tests_python.history_scale_rehearsal --output /review/new-scale-run` | Verify bounded synthetic recovery |

Keep every failed/partial output. The recorded default checkpoint refusal uses
4,096 reads. Positive offline construction explicitly uses the already-supported
65,536-call ceiling and unchanged 60-second deadline; this changes no default or
HTTP limit. Normal NFT/wallet/collection reads retain 25 seconds/1,024 calls,
and wallet chunks stay at most 16 NFTs. The fixture's history setting is 10,000
events; this is not a new production default. A pinned prior identical-workload
refusal can be reused with the rehearsal's paired `--prior-refusal` and
`--prior-refusal-sha256` arguments; it remains earlier source-scoped evidence.

Do not copy the synthetic addresses, configs or timing into production. Local
getter caching removes repeated fixture scans; it is not a live RPC cache or
latency approval. Select actual offline budgets only after measuring the real
provider, admission work, posts and latency. Keep existing bounds and fail closed
if the workload cannot finish. Review restored paths and canonical coverage before
separately authorized adoption. Off-host/Unix, maximal currencies/buckets/lineage,
lifetime history and independent operating approval remain open.

### Serve processed earnings and current-price values

Enable the optional `earnings_history` profile only after reviewing the
[exact configuration and backfill procedure](EARNINGS_HISTORY.md). It requires
all seven financial emitters from creation for each predecessor/current epoch;
changing an indexer address list without rebuilding complete coverage is invalid.
Use `/v1/earnings` and `/v1/nfts/<decimal-token-id>/earnings` for processed
all-time/24h earnings. NFT history follows the NFT across owners.

The accepted USD policy marks originally earned currencies at **today's confirmed
prices**. Show this label and snapshot time; do not add conversion credits as
income or confuse earned amounts with current claimable or lifetime paid amounts.
Missing prices are null, not zero. Pending/unprocessed revenue is excluded.

Before live cutover, use [independent-provider history comparison](HISTORY_AUDIT.md) over contiguous windows for every configured epoch, with the exact retirement/current cutoffs. Preserve both providers' evidence on mismatch; backfill a separate database and rerun economic reconciliation before reopening. The audit never repairs data or signs. The indexer's new ordered block/log index is created on restart, requiring disk space, a WAL-consistent backup and a reviewed maintenance window for large databases. No live restart is performed by this change.

Remove the optional profile and restart the read service to stop these views;
no contract action, keeper stop or claim restriction is needed. Preserve/backfill
history into a separate database after an outage. Reconcile against pinned
indexes/denominators and known NFT claims before reopening. Review changed
runtimes/feed policies instead of automatically accepting them. Real provider,
large-history/load and UI qualification remain open; source changes do not start
a service. The strict earnings endpoint may be unavailable during ledger/currency
faults even when the separate healthy-currency balance view still works.

## OpenSea primary-mint management

### Fixed artwork at mint

Use the [selected guarded build](#match-guarded-v12-consumers) with mint artwork
profile 3, ProtocolPolicy 2 and the fixed-artwork canonical schema.
[Fresh build procedure](DEPLOYMENT_PREPARATION.md#fixed-artwork-release-candidate).

| Call or check | Inputs and example | Purpose |
| --- | --- | --- |
| `NFT.MINT_ARTWORK_PROFILE()` | None. Expect `3`. | Verify mint profile |
| `NFT.artworkOrderHash()` | None. Expect `0x971234fbc413a456b1c55820f805b7e4026206930c37c8bc7ef10a89353f3646`. | Verify fixed artwork order |
| `NFT.artworkAtOrdinal(ordinal)` | One-based `uint256` mint index, e.g. `1`. Range `1…1000`. Returns rarity, palette, pattern and primary color. | Inspect assigned artwork |
| `NFT.setBaseURI(baseURI)` | Bootstrap while unsealed, only once if initially empty. Use the exact reviewed directory below. | Bind reviewed artwork storage |
| `NFT.setMintPaused(state)` | Bootstrap before seal, governance afterwards. Check `Access.canConfigure(caller)`. For a sale or metadata incident use `true`, recheck verified inputs and use `false` when resolved. | Stop or resume minting |

Use the [V12 constructor profile](DEPLOYMENT_PREPARATION.md#fixed-artwork-release-candidate),
[local construction rehearsal](#isolated-local-construction-rehearsal) and
[unsigned configuration planner](PRESEAL_CONFIGURATION.md). Put the same
directory into `inputs.base_uri` when set at construction,
`settings.artwork.content_uri` and the observer's `content_uri`. The renderer
appends filenames directly. Include the **final slash** and preserve case.

* Use `ipfs://CID/` with `Qm` plus 44 base58 characters or `b` plus at least
  20 lowercase base32 characters (`a–z`, `2–7`), or `ar://TRANSACTION_ID/artwork/`
  with a 43-character ID from `[A-Za-z0-9_-]`.
* Optional subdirectories use `[A-Za-z0-9._~-]+`. No dot or double-dot
  segments, empty segments, percent escapes, query or fragment. The full
  ASCII URI including scheme and trailing slash must fit 4,096 bytes.
* Syntax does not verify availability or contents. Retrieve and check every
  file against the reviewed catalogue before the irreversible binding.

Review the catalogue, the order hash, the immutable artwork root and the full
Merkle sale plan before publication. The artwork assigned is the next global
ordinal across all sale stages. Buyers can preview future rarities. Publish the
fixed order so this behavior is clear before mint. At transaction completion
verify `mintOrdinalOf(tokenId)`, `traitsReady(tokenId)`, the four trait getters
and `tokenURI(tokenId)`. An IPFS or marketplace rendering delay does not affect
assignment. NFT evolution still follows confirmed LP. Dormant NFTs have a
visible rarity weight and earn royalties only once activated.

On failure, check the exact receipt and then the on-chain ordinal and owner.
A reverted mint batch preserves the original ordinal, sale counts and ETH
payments. A confirmed mint uses its fixed artwork immediately. There is no
provider or reveal job to restart. [Same-chain replacement](#whole-collection-replacement)
requires the original sale to have ended and royalties to have opened.
Unused ordinals stay unused. The NFT canonical writers are internal module calls.
[Changed callable signatures and exact inputs](../profiles/fixed-artwork/FUNCTIONS.md).

Keep the Merkle team/allowlist proofs and public checkout. Obtain actual
OpenSea custom publication and unsigned checkout confirmation for those
stages. Follow the fee, payer and expiry checks in the sale procedure below.

#### Check whether standard Studio fits

First evaluate signed TEAM and ALLOWLIST followed by public FCFS. Use the
[compatibility checks](OPENSEA_MINT.md#standard-studio-compatibility-review).
Record the chain, drop, build, stage type, UTC seconds, payer, minter,
quantity, gross wei, fee basis points and recipient. Identify who enforces
each term. Check each transition at the exact second and one second before
and after. With the initial quotas, 13 TEAM and 400 ALLOWLIST mints leave
580 public slots and 7 reserved team slots.

For existing V12, stop if Studio requests a signer, owner transfer,
`multiConfigure` or a signed presale. Keep the unsigned response private and
record the mismatch. A signed ticket can still differ from the governed
price. Do not authorize a signer, change Access or edit calldata. Resume
the Merkle review below with compatible evidence. This review requires
no transaction, restart or rollback.

#### Review PUBLIC separately while presale support is pending

First compare [standard Studio publication and checkout](OPENSEA_MINT.md#v12-checkout-decision).
Preserve the V12 proof manifest and both reserved stages. Never enable a signer or
change contract ownership to obtain an example. An authenticated PUBLIC example
can be reviewed independently of TEAM and ALLOWLIST.

Use the same fields, units, byte limits and source checks in the next procedure.
In a fresh private plan set integer `schema` to `2` and include **only** the
`public` member inside `stages`. Keep the full manifest. The only required capture
pair is `public.request.json` and `public.response.json`. Use the actual stage UUID,
wallet intent and reviewed inclusive public window. For one default mint the
builder request has integer quantity 1 and `max_mint_price` string `"50000000000000000"`.

~~~text
python scripts/review-opensea-checkout.py /review/PUBLIC.json --public-only --manifest /review/NEW-proof.json --source-capsule /review/NEW-PoPL --captures /review/private-bodies --output /review/NEW-public.json
~~~

Expect `popl_v12_public_checkout_only` with two missing phases and a separate
digest. This cannot clear either presale, authenticate a body or prove settlement.
A mismatch stops review. Keep the refusal and investigate the original bytes,
caller, price, publication and recipient bindings. For full review collect all
three pairs and use schema 1 without the flag. Both forms reject the NFT,
SeaDrop and fixed native dependencies as creator or positive-fee recipients.
Check the full graph and actual payment acceptance separately.

#### Resume unsigned OpenSea checkout qualification

Start from the [published fixed-artwork build](https://github.com/ABEF/AAA/tree/cd3978263dd84f5caccbc5187632eb4dc61edff2/profiles/fixed-artwork).
Reuse its Foundry and proof-planner evidence. Checkout review can proceed
while the production LP pool is undecided.

1. Obtain OpenSea's supported route for the Robinhood custom drop. Confirm
   typed Access governance, runtime and collection binding, the single
   Merkle root for TEAM and ALLOWLIST, and how OpenSea would supply proofs.
   The documented Studio editor refuses Merkle presales, requires shared
   stage endpoints, and publishes from the contract owner using
   `multiConfigure`. PoPL has disjoint inclusive windows and typed setters.
   [Studio edits](https://docs.opensea.io/reference/save_drop_edits) ·
   [Studio publishing](https://docs.opensea.io/reference/build_drop_publish_transaction) ·
   [Custom contract requirements](https://docs.opensea.io/docs/customize-a-seadrop-contract).
2. Obtain one original unsigned platform payload for each of the three
   stages. Expect free TEAM, same-price paid ALLOWLIST and PUBLIC in their own
   inclusive windows. Record the platform fee recipient, exact fee and payer
   conditions. The last public stage end must equal `mintEnd()`.
   The documented unsigned builder requires an admitted drop slug and an
   API key. Where it is supported for this drop, pass the independently
   reviewed `expected_stage_uuid` and `max_mint_price` as total native wei:
   `"0"` for TEAM and quantity × reviewed unit price for paid stages
   (`"50000000000000000"` for one default-price mint). Gas is separate.
   Save the observed stage UUID, type and UTC window with each payload.
   Resolve missing stage data before accepting a match.
   [Unsigned mint builder](https://docs.opensea.io/reference/build_drop_mint_transaction).
3. Prepare the [source-bound manifest](OPENSEA_MINT.md) independently.
   Capture the exact successful builder request and response **body bytes**
   in a private directory as `team.request.json` and `team.response.json`,
   then the same pair for `allowlist` and `public`. No headers, credentials,
   SDK transformations or edits. Preserve origin evidence separately. The
   response omits the sender. Obtain it from the actual wallet intent.
4. Save an independent `PLAN.json` with exactly these fields. Use decimal
   strings without padding unless a JSON integer is specified. Limit the
   plan and each captured body to 64 KiB each and the manifest to 8 MiB.

| Object | Exact inputs | Source and checks |
| --- | --- | --- |
| Plan | `schema`, `slug`, `manifest_review_hash`, `mint_end`, `stages` | Integer `1`, admitted drop slug (1–255 ASCII letters, digits, `_` or `-`), reviewed manifest `review_hash`, public end as Unix seconds, then exactly `team`, `allowlist` and `public` objects. |
| Each stage | `stage_uuid`, `path` | Distinct nonzero UUID, 32 hex digits or standard hyphenation, matching the builder exactly. Recorded path `/api/v2/drops/SLUG/mint` using that slug. |
| Each stage | `caller`, `minter`, `quantity`, `review_timestamp` | Sender and NFT recipient addresses. A different sender requires an approved payer. Quantity `"1"`–`"10"` subject to proof and sale limits. Actual review time in Unix seconds inside that phase's inclusive window. |
| Request body | `minter`, `quantity`, `expected_stage_uuid`, `max_mint_price` | Quantity is a JSON integer here. Match the intent and exact gross wei string above. Optional `skip_balance_check` may only be `false`. No `token_id`. |
| Response body | `chain`, `to`, `data`, `value` | Expect `robinhood`, the reviewed SeaDrop singleton, exact unsigned calldata and total wei as a decimal string. |
| Response body | `stage_uuid`, `stage_type`, `stage_start_time`, `stage_end_time` | Require `merkle_presale` for TEAM and ALLOWLIST, `public_sale` for PUBLIC. Boundaries must match the plan exactly in whole-second UTC ISO 8601 using `Z` or `+00:00`. |

Run the three-stage check **offline**. Use fresh output filenames throughout.

```text
python scripts/review-opensea-checkout.py /review/PLAN.json --manifest /review/NEW-proof.json --source-capsule /review/NEW-PoPL --captures /review/private-bodies --output /review/NEW-result.json
```

Preserve the original bytes with the plan, source, manifest, reviewer, request,
response and calldata digests. Check each `intent_review_hash`, gross, expected
fee and creator net. TEAM pays zero. Paid fee is `floor(gross × feeBps / 10000)`
once per payment, with the balance to the creator. These are predictions.
A missing stage, duplicate key, unknown field, stale source, altered proof,
sender or value mismatch stops the review. Diagnose the reported step and
obtain a consistent fresh set. Never repair original responses or substitute
a [normalized one-mint check](#review-a-saved-mint-transaction-offline).
A different custom API format needs its own reviewed binding.

OpenSea custom publication, the project slug and the three genuine payloads
remain outstanding. A matching file cannot authenticate the platform, prove
the sender, establish actual settlement, or demonstrate that all wallet
limits still fit. Request staging examples and publishing details from
[OpenSea developer support](https://support.opensea.io/en/articles/8867137-do-you-offer-technical-support-for-developers).
If a deployed collection is a prerequisite, record that dependency for separate
authorization. See the [API schemas](https://github.com/ProjectOpenSea/api-types/blob/main/opensea-api.json).

#### Observe the unsealed V12 sale

Use this **read-only** check on the original configured sale only, once a
separately authorized deployment exists. The isolated constructor fixture has
no configured sale. The observer never signs or sends transactions. Generate
a private template and fill a separate copy from reviewed records.

The [separate local exercise](../evidence/fixed-artwork-launch-20261212/SALE.json)
checked the same sale before and after the deadline was set. Its second
snapshot had mint paused and global pause off. The very next block paused
the protocol. Always check subsequent changes and use a new confirmed
snapshot before acting. A matched block establishes only that block's state.

```text
python scripts/observe-fixed-artwork-mint.py --template --output /review/NEW-sale-template.json
python scripts/observe-fixed-artwork-mint.py --input /review/reviewed-sale.json --manifest /review/NEW-proof.json --source-capsule /review/NEW-PoPL --rpc-env POPL_REVIEW_RPC --output /review/NEW-observation.json
```

Use the endpoint's **environment variable name** only. Supply the same V12
proof manifest and capsule as above. The input limit is 512 KiB. Use JSON
integers for the numeric fields here and actual Booleans for both pause flags.

| Template fields | What to supply and verify |
| --- | --- |
| `schema`, `build`, `chain_id`, `genesis_hash` | `1`, `guarded-fixed-artwork-20261214`, `4663` and the independently verified genesis hash. Hashes use `0x` and 64 hex digits. |
| `observed_block`, `minimum_confirmations` | Confirmed canonical header with positive uint64 `number`, `timestamp` in Unix seconds and exact `hash`. Use the reviewed depth from 1 to 1,024. Anchor and both observed heads must precede `teamStart`. |
| `bootstrap`, `governance` | Access bootstrap and governance addresses. Require `pendingGovernance()` zero and active bootstrap configuration rights. |
| `mint_paused`, `protocol_paused` | Independently intended `NFT.mintPaused()` and `Access.paused()`. A snapshot match does not require either flag to be true. Verify intended closure separately. |
| `manifest_review_hash`, `content_uri` | Manifest `review_hash` and exact immutable [artwork directory](#fixed-artwork-at-mint). |
| `sale_revision`, `helper_revision` | Positive uint64 `ProtocolPolicy.salePolicy().revision` and `SeaDropMint.revision()`. Successful `configure` and each successful NFT-forwarded SeaDrop update increment the helper revision. Read it again after setup. |
| `mint_end_revision` | uint64 `RoyaltyRewards.mintEndRevision()`. Zero requires unset end and opening time. This produces `interim_without_deadline=true` and cannot clear the sale gate. Otherwise verify `mintEnd()==publicEnd` and `royaltiesOpenAt()==publicEnd+3600`. |
| `contracts` | Supply distinct `address` and reviewed `runtime_keccak256` for each of `access`, `protocol_policy`, `canonical`, `vault`, `nft`, `metadata_renderer`, `royalty_rewards` and `seadrop_mint`. Hash actual runtime bytes with immutable values resolved. SeaDrop itself is pinned separately. |

Compare `anchor`, `final_head`, `runtime_count`, `getter_count`, plan and
expectation digests, pause flags and `mint_end_set`. A match checks an unsealed,
unissued original graph, helper terms, root, payout, fee, payer set, fixed
order and ordinal samples 1 and 1,000. The 5% royalty query verifies the
requested recipient and rate. Marketplace payment remains external.
`prelaunch_snapshot_matched` cannot replace full [pre-seal verification](PRESEAL_CONFIGURATION.md),
catalogue checks, platform acceptance or a separate release decision.

The check uses a canonical block hash, a 60-second budget, 256 calls, 512
POSTs and at most 1M gas per getter. On a refusal preserve the evidence,
inspect the named getter or input, verify chain, confirmation depth, time,
runtime and permissions, then use a fresh reviewed anchor and output. Never
substitute latest state or change a reviewed expectation to fit the result.
If TEAM has begun, a pre-sale snapshot can no longer qualify that sale.

#### Extend the sale check to Policy2 and LP bindings

Use this opt-in read after the related roles, LP assets and conversion controls
are configured, while **unsealed**, with no mints and before TEAM. Make new
files for the template, filled review and result. The RPC argument names the
environment variable. No signing, setter, approval or service restart is involved.

~~~text
python scripts/observe-fixed-artwork-mint.py --template --with-policy --output /review/NEW-v12-policy.json
python scripts/observe-fixed-artwork-mint.py --with-policy --input /review/reviewed-policy.json --manifest /review/NEW-proof.json --source-capsule /review/NEW-PoPL --rpc-env POPL_REVIEW_RPC --output /review/NEW-policy-observation.json
~~~

Use integer schema 2 with all the preceding core fields and types. Obtain intended
values from independent approved records and resolve immutable runtime bytes
from the actual build. Never copy a failed observation back as its own expectation.

| Extra input | Units and source |
| --- | --- |
| `contracts` | Add address and Keccak runtime pins for `rewards`, `rewards_canonical`, `lp_converter`, `lp_v4_executor`, `pools`, `activation_assets`, `activation_assets_factory`, `buyback`, `migration` and fixed `zzz`. Include the matching child at `Handoff.moduleAt(3)`. SeaDrop remains pinned by the tool. |
| `policy2.entry` / `maintenance` | Canonical decimal strings for each template field including positive domain revision. Use USD × 10¹⁸ for activation and growth, basis points for idle (e.g. `"500"` for 5%). Compare the two distinct idle limits. |
| `policy2.gas` / `royalty_balance_gas` | Decimal strings in gas units. Payout, source call and royalty sync each 100,000–1,000,000. Separate balance cap 10,000–1,000,000. Include the gas revision even for a balance-only change. |
| `policy2.metadata` | Increasing positive enhanced and singularity thresholds in USD × 10¹⁸, plus revision, all decimal strings. |
| `policy2.configuration_revision` / `configuration_hash` | Decimal string equal to the sum of all five domain revisions minus five. Sale comes from the manifest and top-level sale revision. Independently review the ordered changes and nonzero bytes32 commitment. Matching the getter does not prove event history. |
| `lp_rewards` | Expected limited `keeper` address, Boolean `converter_enabled`, decimal strings `conversion_loss_bps` (0–1,000, e.g. `"100"`) and `zzz_decimals` (0–18). Use the exact reviewed token, never its symbol alone. |

Expect 19 pins and `lp_reward_bindings_matched=true`. Verify ETH then fixed ZZZ,
LP ledger and canonical peer, converter, executor, zero wrapper, zero ZZZ
allowance and pre-seal keeper enrollment. Enrollment alone does not permit
operation while unsealed. Missing deadline, stale blocks, changed code, broken
links, mismatched revisions or a failed read keep launch blocked. Correct setup
only under separate authority, then regenerate at a fresh confirmed anchor.
Schema 1 is the narrower sale check. Neither qualifies routes, full deployment,
platform acceptance, history, services or sealing.

#### Configure and recover the original V12 sale

Follow the [complete mint procedure](OPENSEA_MINT.md). Initial allocations are
20 free team, 500 same-price allowlist (one per listed address) and 480 public
FCFS. Unused allowlist supply rolls into public. Keep unused team slots reserved
(`releaseUnusedTeamToPublic=false`). Supply stays within 1,000 and lifetime
limits track original recipients across stages even after transfers.

Bind the renderer, NFT and helper in [constructor order](DEPLOYMENT_PREPARATION.md#fixed-artwork-release-candidate).
Bootstrap binds the singleton-specific helper once before sealing and any mint.
Canonical replacement requires matching transport and cannot rotate a failed
singleton. A free or paid mint gives fixed artwork and a Dormant NFT. LP and
royalty participation require activation.

For a separately authorized configuration, use the reviewed manifest's
`Mint.configure(config,expectedMintPrice,reviewHash)` with the full 15-field
tuple and exact current unit price. Match NFT-keyed `updatePublicDrop`,
`updateAllowList`, `updateCreatorPayoutAddress`, `updateAllowedFeeRecipient`,
`updatePayer`, optional `updateDropURI` and `setMintEnd`. Phase 0 is normal
before, between and after inclusive stages. Review the exact on-chain state
after changes and simulate the current platform transaction before accepting it.

For a live change, pause and reconcile minting, publish matching proofs and
settings, simulate, then deliberately unpause. No keeper restart is required.
End-of-sale restrictions still apply. Direct Vault paid mints are disabled
once bound. `mintSeaDrop` and the Vault recording branch are authenticated
module callbacks. Signed, token-gated, singleton rotation and supply changes
are unsupported.

SeaDrop receives gross ETH and pays the fee and creator net atomically after
the NFT callback. `Vault.DormantMinted.mintPrice` is zero on this path because
the Vault receives no proceeds. Rejected payments or receivers revert the
mint. Check receipts before retrying. The website mint remains demonstrative.


## Metadata lifecycle and marketplace recovery

Use [metadata2 rules](NFT_METADATA.md) and the [80-case matrix](METADATA_LIFECYCLE.md).
**LP exited is not Dormant.** It retains Activated art, old rewards and royalty
activation. Principal allocation, distribution readiness and completed payment
have separate labels; no image repair changes entitlements or reopens LP.

| Situation / function | Inputs | Example | Meaning / next check |
| --- | --- | --- | --- |
| `NFT.tokenURI(id)` | Actual uint256 ID | `tokenURI(EXACT_TOKEN_ID)` | Decode confirmed JSON; inspect schema2, lifecycle, availability and image. |
| `NFTMetadata.METADATA_LIFECYCLE_VERSION()` | None | `METADATA_LIFECYCLE_VERSION()` | Must equal2 for opt-in watcher2. |
| `NFTMetadata.metadataLifecycleFingerprint(id)` | Actual uint256 ID | `metadataLifecycleFingerprint(EXACT_TOKEN_ID)` | Read-only opaque change hash; **not reviewHash or permission**. |
| `NFTCanonical.metadataLifecycleState(id)` | Actual uint256 ID | `metadataLifecycleState(EXACT_TOKEN_ID)` | Flags + historical assigned ETH/ZZZ + successor; not remaining balances. |
| `NFTCanonical.metadataLifecycleContext(id)` | Actual uint256 ID | `metadataLifecycleContext(EXACT_TOKEN_ID)` | Comma-prefixed JSON fragment/label, not standalone tokenURI. |
| `NFT.refreshMetadata(id)` | Actual uint256 ID | `refreshMetadata(EXACT_TOKEN_ID)` | Anyone may emit event-only refresh; caller pays gas. |
| `NFT.refreshMetadataRange(firstOrdinal,lastOrdinal)` | Existing inclusive mint ordinals, max50 | `refreshMetadataRange(1,50)` if50minted | Emits each actual hashed ID; never pass ordinals as token-ID intervals. |
| `Migration.principalOf(id)` / `exitPhase()` | Actual ID / none | `principalOf(EXACT_TOKEN_ID)` | Authoritative assignment/paid state. Assigned amounts stay historical after payment. |

Exit start, each bucket close and final Ready emit a whole-collection ERC-4906
event without an NFT loop. Successful principal payment emits its per-NFT event;
failed isolated payments emit no successful notification. Preparation/cancel and
canonical state transitions notify after committed writes. The internal
`NFT.policyMetadataChanged()` hook accepts only bound Policy/controller/Migration,
not your governance EOA; use public event-only refresh calls above.

Never-activated NFTs remain Dormant; after terminal exit metadata separately says
activation is permanently closed. Preparing/frozen/importing are temporary/inert
canonical states, not permanent shutdown. Retired predecessors identify their
verified successor; cancelled importers cannot be presented as live rights.
Replacement does not move marketplace listings automatically.

For unavailable confirmed activated NAV, the renderer and integration source use
**Valuation unavailable · Activated fallback**. No guessed zero or last-good tier.
For pending contributions keep the target's confirmed image, or show no image if
there is no confirmed snapshot. Artwork changes only after confirmed LP state;
claims/approvals do not animate evolution or mark every card as updating.

The watcher stays disabled by default. To adopt lifecycle2, review exact fresh
NFT/renderer/NFTCanonical bindings and runtimes, accounting7 and
`METADATA_LIFECYCLE_VERSION()==2`; add `metadata_refresh.lifecycle_version:2`,
`renderer` and `renderer_code_hash` to the reviewed watcher configuration.
Omission/0 preserves the historical profile. Version/renderer pins are part of
the durable identity: recover pending work under its original configuration,
archive original journals and start only an explicitly reviewed new identity.
Never edit/downgrade checkpoints to make them pass. Merely disabling the worker
does not authorize new work or discard pending records. Configuration publication
does not restart any service. See [operations](OPERATIONS.md).

The fingerprint excludes numeric NAV, owner and read block/time. JSON snapshot
block/time describe the read, not feed freshness. Watcher receipts prove mined
notifications, not marketplace acknowledgement; at1000NFTs/50per scan at least20
passes plus receipt/budget/priority delays remain. Qualify actual host/collection,
read gas, content and eventual OpenSea JSON/media before promising latency.
[OpenSea updates](https://docs.opensea.io/docs/updating-metadata).
No API key/client, public transaction, site rollout or automatic market-adoption
procedure is added. Old profiles/reviews/journals remain source-scoped.

## Mint and metadata

Use [fixed artwork at mint](#fixed-artwork-at-mint) for V12.
Governance can change display thresholds. Enhanced must be positive and
Singularity strictly higher. Defaults are 1,000 and 10,000 USD, encoded
with 18 decimals. Changes emit ERC4906 invalidation and preserve traits,
balances, rarity and eligibility. Activated stage 1 comes from activation.
The initial USD minimum does not guarantee a permanent valuation floor.

### Historical mint2 randomness only

These controls and readiness responses apply only to earlier builds with
provider draws. V12 has no randomness configuration or pending draws.
For mint2, write randomness policy through **ProtocolPolicy**.
Configure before sealing/import preparation with the reviewed coordinator,
expected runtime codehash, lane, subscription ID, confirmations, callback gas,
payment mode and reviewHash. Initial defaults remain unconfigured. After all
minted draws finalize, governance may perform a planned provider/subscription/
lane/payment rotation. Pending original draws can never be retargeted or rerolled.
See [future controls](#future-operating-settings) and [VRF recovery limits](ADAPTABLE_POLICY.md#planned-vrf-rotation).

`ProtocolPolicy.setRandomnessRequestSettings(confirmations,callbackGas,reviewHash)`
changes future requests only, within3–200 confirmations and200,000–10,000,000 gas.
Qualify narrower actual provider bounds, simulate, then verify policy/revision
and `RandomnessSettingsConfigured`. Stop new mints during an outage with
`NFT.setMintPaused(true)`, recover original requests and finalize in order.
Raising the future callback budget cannot repair an already-created request.
New source controls do not add them to existing sealed code or select a provider.

The read API offers `GET /v1/mint-readiness`: confirmed minted/revealed counts, unfinished draws, earliest request/epoch, whether it awaits randomness or finalization, and the separate on-chain `mint_paused` flag. `new_minting_stopped` combines this flag with lifecycle controls; it is not a provider or gas-availability check. It checks inventory consistency and canonical deployment. It does **not** verify subscription funds, provider liveness, elapsed pending time, escrow compatibility or full handoff readiness; those fields are explicitly unverified. Correlate request/fulfillment events for latency and alert thresholds. The endpoint does not deploy a monitoring service or resume the paused chat monitor.

For a provider outage, governance calls `NFT.setMintPaused(true)` directly, with no waiting period. Verify `NFT.mintPaused()` and `MintPauseChanged(true)`. This blocks new NFT mint/randomness requests, including direct Vault callers; the complete transaction reverts without spending the mint payment. Pending original fulfillment and ordered finalization continue. Existing revealed NFTs can still activate/top up, transfer, claim and undergo LP maintenance when their independent guards permit. Pausing during the NFT receiver callback also rolls back that mint atomically.

To restart, qualify provider funding/liveness and reconcile pending requests; governance calls `NFT.setMintPaused(false)`, verifies the event/getter and simulates the complete mint. It does not clear global pause, preparation, canonical locks, exhausted supply or broken provider conditions. The mint switch is an operational setting, not an exported economic entitlement: for a replacement explicitly set/review the successor's desired state before locking it for import (fresh deployment default is `false`). It is not copied from the source and is not automatically cleared by handoff/abort. Existing sealed deployments without this function cannot acquire it by configuration.

There is **no pending-request coordinator retarget, reroll, administrator-selected trait or pending-request transfer**. Ordinary LP pool migration/rebalance has no reveal-completion requirement. Global pause remains the wider incident control; hiding the Mint button alone does not stop callers. A permanently unanswered draw still blocks whole-collection replacement.

### Artwork content and marketplace refresh

The current artwork revision replaces Vertical ribs with **Twin circuit routes**
in the existing `ribs` filename/slot 3. Do not rename or reorder the packed inventory.
Before first production deployment, regenerate and verify the complete content
bundle from the matching website revision, review the new root and metadata
renderer bytecode, and qualify marketplace retrieval. A previously prepared bundle
has the old appearance. Roll back the complete website release if needed, keeping
its matching manifest; do not mix old metadata/renderer labels with a new root.
This pre-deployment visual change adds no operator function or authority and does
not make sealed artwork mutable. See [verification](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/twin-circuits/VERIFICATION.md).

Artwork URI is fixed once configured: `setBaseURI` can populate an initially empty base only once before sealing. Keep the same IPFS/Arweave content available with redundant pinning; a gateway UI change does not change canonical metadata. Permissionless `refreshMetadata(tokenId)` or `refreshMetadataRange(firstOrdinal,lastOrdinal)` (maximum 50 inclusive ordinals) emits ERC4906 notifications. The optional keeper watcher can request refreshes, but marketplace caches choose when to refetch. Current LP valuation drives evolution and can fall; activation eligibility does not disappear just because artwork downgrades. Never replace unavailable prices with zero or lifetime deposits.

## Whole-collection replacement

Use [the exact handoff sequence](CANONICAL_HANDOFF.md) for a separately
reviewed, same-chain, pre-exit replacement. Match V12 peers for the selected
build. Historical V10 and V11 each require their own exact peer. No cross-profile
import or transport rotation is supported. Confirm no outstanding custody plans.

1. Review the successor's code, deployment commitment and economic compatibility.
   Run the [holder inventory and escrow cutover procedure](HOLDER_PREFLIGHT.md)
   before preparation and again after freeze. Confirm each contract owner can
   release and claim for the new collection. Never rewrite an owner.
2. Require `Access.lpExitStarted()==false`, matching `CanonicalHandoff.SCHEMA()`,
   `NFT.MINT_ARTWORK_PROFILE()==3`, `artworkOrderHash()`, `artworkBaseURI()`,
   evolution thresholds, helper `configurationValuesHash()` and SeaDrop address
   and runtime. Verify actual SeaDrop settings on both peers. On the unused
   successor configure matching historical helper terms but **leave mintEnd
   unset**. The royalty header imports the expired end. Do not invent a future
   one. Bootstrap calls `prepareImport(sourceController)` before any separately
   authorized successor seal.
3. Before freezing, verify every original fixed assignment. Require the source
   sale end plus 3,600 seconds, `royaltiesOpen()==true` and [completed opening
   for every admitted currency](CANONICAL_HANDOFF.md#royalty-opening-before-freeze).
   Check `RoyaltyOpeningFinalized` and per-currency `InitialRoyaltiesAllocated`
   events or authenticated inherited state. Anyone may call `syncAll()` or
   `sync(asset)` without ETH attached, using the zero address for native ETH.
   A failed currency can still block freeze. Resolve it and simulate again.
   Governance starts the reviewed notice against the sealed destination.
   New work stops. Claims, transfers and permitted parking remain available.
   To postpone before freeze, cancel the exact notice via
   `cancelPreparation(noticeHash)` and verify actual controls and custody.
   Commit and funded abort both preserve the expired sale. **No further mint
   uses an unassigned ordinal**, even if fewer than 1,000 sold.
4. Pause and park each live bucket with its exact reviewed request. Confirm no live LP remains. Governance calls `freeze()` to stop ownership and accounting changes before capture. Any caller can relay the six ordered `settle(slot)` calls, `exportRows(slot,count)` and `importRows(slot,records)`, `completeImport()`, and each `fund(slot,index)`. Check both coordinators' current handoff ID, cursors and roots before continuing after an interruption.
5. Verify every root, owner, trait, share, liability, reserve and exact backing. Governance `commit()` atomically retires the source and activates one successor. Finality remains required before service/marketplace cutover. Update canonical address/runtime and complete predecessor-history configuration, payout routing and marketplace collection records; old ERC721 approvals are not imported.
6. Before commit, `abort()` cancels the importer; return every funded leg via `returnFunds`, then `finishAbort()` only after full restoration. This is not immediate unlock. After successful commit the source cannot be revived by unpausing or cancelling preparation. Late royalty receipts forward one successor at a time through the supported royalty forwarding function. There is no creator-inbox forwarding path.

For a funded abort, save the handoff ID and read each domain's `assetCount(slot)`.
For each zero-based asset index, read `funded(slot,index)` and
`returned(slot,index)` on the source coordinator. For example, if vault slot 1
has funded asset index 0 and it has yet to return, call `returnFunds(1,0)` on
the source coordinator after governance calls `abort()`. Any caller may relay
the exact leg. Check the restored balance after each receipt. Governance calls
`finishAbort()` once every funded leg has returned and backing reconciles.
Confirm `canonicalState() == 0` and `preparationActive() == false` on the source
Access. Check `paused()` and the parked bucket separately before reviewing LP
resume or unpause. Holder claims can resume with the LP still parked.

For V12 compare `recordCount(slot)` with each module's `canonicalCount()`
after capture. Use the [V12 relay counts](CANONICAL_HANDOFF.md#workflow-size-and-relay-budget).
The NFT domain contains one header plus one record per minted NFT. For any
nonempty collection the LP rewards domain includes 2,023 flat node rows.
Export and import at most eight rows from one domain per call. Check every
actual gas estimate and use a smaller batch as necessary. Preserve original
`RecordExported` order and bytes. The [three-NFT test](CANONICAL_HANDOFF.md#isolated-v12-verification)
and [1,000-NFT rehearsal](CANONICAL_HANDOFF.md#guarded-v12-replacement-rehearsal)
exercise different states. Keep the direct-call budget. The grouped relay
exists only inside a test.

**If a relay fails or its receipt is missing**, stop and recover its hash
first. Anyone can advance a valid page. Re-read both handoff IDs, phases,
source state root, domain count, cursor and rolling root at one confirmed
block. Reconcile exported records and successful imports with that prefix.
If the cursor advanced, continue only from the verified new cursor.
If it stayed put and only gas is limiting, simulate a smaller consecutive
page from the same cursor. Never skip a row or relax an asset check.
Stop on disagreement or any single-row failure. Before commitment, review
the funded return procedure above if forward progress is unsafe.

Before switching readers, compare every ordinal, owner, original mint
recipient, artwork order, stage, shares, activation weight, claimable LP
component and original-currency entitlement with the frozen snapshot.
Check both backing deltas for each leg, including any external receipts
separately. After abort repeat on the restored source, which can remain
paused with parked principal. No holder payout should be sent as a test
on a live system.

### Historical mint2 handoff comparisons

For compact V11, `count` is the number of wire rows in that call, up to eight.
A single wire row may cover 32 artwork entries or eight LP nodes. Copy the
exact `RecordExported` bytes in order, including empty LP pages. For example,
`exportRows(3,1)` exports the next LP wire row. After source export is complete,
`importRows(3,[EXPORTED_ROW])` relays the exact bytes for the destination's next
LP cursor. Simulate the exact calldata and reduce the row count if the whole
bundle lacks the required gas headroom. Once imported, compare all six roots and
backing legs before funding. [Formats and counts](CANONICAL_HANDOFF.md#workflow-size-and-relay-budget).

The isolated V11 1,000-NFT tests passed commit and funded abort with both sparse
and dense LP state. The dense fixture used two LP wire rows per relay call.
The retained export logs now give a planning screen for both paths, including
a 16,164-byte dense import. Review the intended provider's exact request sizes
and re-estimate from the matching predecessor state before approving that
operation. [Maximum-fixture screen](ROBINHOOD_GAS.md#recovered-1000-nft-v11-calldata-and-fee-screen).
Choose the live row count from fresh estimates and the reviewed gas envelope
for the exact source and receiver. Aggregate cost and timeout planning remain
necessary even when a single page fits. [V11 gas and proof scope](https://github.com/ABEF/AAA/blob/ed636580b72875d9f69d8d3cf1ec5d71b553fc2e/reports/CURRENT_REVIEW.md#e18-compact-v11-handoff).

Before starting preparation for an actual V11 handoff, qualify the exact
provider, complete fees and worst-call gas for both paths. Include preparation,
parking and all dependent funding or return calls in the operator budget.
V10 is the comparison baseline for this historical compact project.
[Fee and gas gates](ROBINHOOD_GAS.md#compact-v11-read-only-fee-qualification).

The historical V10 rehearsal used 778 shared coordinator transactions
from freeze through completed import, plus nine for funding and commit or six
for the tested two-leg funded abort. Before starting a live handoff, measure the
exact row and backing counts against the target provider and budget for both the
largest call and the whole sequence. [Measured rehearsal and limits](https://github.com/ABEF/AAA/blob/ed636580b72875d9f69d8d3cf1ec5d71b553fc2e/reports/CURRENT_REVIEW.md#e18-same-chain-cutover-and-funded-abort).

For offline V11 constructor review, select the explicit build
`canonical-compact-20261212` and use input profile `schema17/mint2/V11/execution1/LP3`.
The unsigned constructor plan checks exact build and arguments. Complete reviewed
V11 pre-seal configuration, provider checks and matching runtime consumers are
separate release steps. Keep the V10 plan and journals bound to their original source.

### Receipts at a cancelled replacement royalty address

Use this only after abort backing is fully restored with `finishAbort()`. The
cancelled receiver cannot pay its inactive imported ledger. Its remaining receipts
can instead fund the reviewed **current active** royalty cohort; old earned rights
and the target's existing unallocated amounts are preserved separately. No holder
or custody wallet is selected as recipient.

| Call on the cancelled coordinator | Inputs | Example call inputs | Result |
| --- | --- | --- | --- |
| `cancelledRoyaltyReturnController` | None | `cancelledRoyaltyReturnController()` | Read current canonical destination |
| `advanceCancelledRoyaltyReturn` | None | `advanceCancelledRoyaltyReturn()` | Advance one verified successor |
| `recoverCancelledRoyalties` | Exact currency; nonzero review fingerprint | `recoverCancelledRoyalties("0x0000000000000000000000000000000000000000", REVIEW_HASH)` | Return reviewed royalty receipts |

Read the resolved controller first. If retired, advance one hop at a time until
it is operating; anyone can pay gas for this metadata-only step. An in-progress
successor handoff blocks advancement until it commits or fully aborts. There is
no arbitrary recipient or replacement-address input. The original source must
already have completed abort restoration; early recovery cannot take its backing.

Recovery itself must be submitted by the **resolved target's current governance
wallet**, even if the cancelled deployment has a different governance wallet.
Target must be sealed, unpaused, not preparing, have royalties open and at least
one active NFT. Admit the exact token at that target first; native ETH uses the
zero address. Review actual cancelled balance, resolved addresses and current
weights, retain the reviewed record and its nonzero `bytes32` hash, then simulate
the exact call with **zero transaction value**. `reviewHash` records that review;
it is not an automatic audit, price guarantee or live-snapshot proof.

The call moves **all actual remaining units of the selected currency** to the
fixed target royalty receiver, syncs before and after, and verifies unchanged
authority/lifecycle/membership. Existing target orphaned units stay unallocated
until their separate reviewed allocation. Current owners claim recovered units
through normal original-currency royalty claims. Inspect receipts and exact
balances after confirmation; repeat only for later receipts, never repeat an
already confirmed transaction. A failed token/transfer or changed lifecycle
reverts atomically. No keeper conversion, source reopening, LP action, generic
sweep or service restart occurs. See the [full recovery procedure](CANONICAL_HANDOFF.md#recover-receipts-sent-to-a-cancelled-importer).

Budget the complete workflow before preparation, using the [domain row/call
calculation](CANONICAL_HANDOFF.md#workflow-size-and-relay-budget). Four custody
slots do not bound lifetime aliases. Recover exact next cursors/roots after an
interruption; never skip rows or relax backing to fit a transaction budget.
This sizing review needs no service restart or on-chain configuration change.

A successful same-chain handoff does not qualify cross-chain finality, transport or post-halt recovery. Do not promise these are solved by external principal custody. The retired v3 principal bridge stack is not bound in new deployments. Collective exit must not have started; canonical V10 rejects terminal principal settlement. Imported local buckets retain their reviewed shares/backing. Track the remaining design in the [canonical recovery task](../TODO.md#task-security-chain-recovery).

## Stop controls

**These controls are not interchangeable.** First reconcile already-broadcast transactions; stopping a service or disabling a route cannot undo a mined operation.

| Control | Stops | Preserves / restart |
| --- | --- | --- |
| Hide a frontend action | That UI path only | Direct contract calls continue. Restore UI only after real backend/on-chain readiness. |
| Stop an API/indexer/keeper process | That service's new work | On-chain custody/rights persist; another authorized keeper/direct caller may operate. Recover durable state before restart. |
| Revoke keeper | New authorized keeper actions from that address | Permissionless claims, transfers and allowed fee synchronization remain. Governance must authorize a reviewed replacement. |
| Disable source asset | Affected contributions | Existing LP/funded claims remain. Earned LP conversion has separate controls; royalty claims retain their original-currency rules. Re-enable only after validation and fresh quotes. |
| Converter `setEnabled(false)` / `setRouteEnabled(id,false)` | New conversion through that converter/route | Existing earned currencies/credits stay backed; receipts and source claims keep their separate permissions. Review routes/runtime/prices and full simulation before re-enabling; an enabled getter alone is no qualification. |
| `NFT.setMintPaused(true)` | New NFT mints | Bootstrap before seal, governance afterwards. Existing rights and LP work retain their own guards. Resume with `false`. Global and lifecycle controls remain. |
| `Buyback.setOperatingTradeUSD(0)` | New buyback executions only | Immediate governance; no price/reserve query. Resize/remove keeper buyback tasks to avoid deliberate simulation failures. Accrued reserves stay classified; reopen with a reviewed positive limit no higher than `maxTradeUSD`. Preparation/canonical locks still apply. |
| `PoolRegistry.disablePool(id,stopDeposits,stopOperations)` | Pool-specific new contributions / ordinary guarded operations; no token/price/venue reads on disable | Governance only; flags only clear. Not universal pause. Reopen with full validated config; parked LP still needs resume. |
| `AccessController.setPaused(true)` | Ordinary mint, contributions, standalone harvest, rebalance/compound/buyback and moves/resume | Existing Uniswap LP stays deployed and can accrue actual in-range fees. Transfers/funded claims/royalty receipts retain separate guards. Governance unpauses with `setPaused(false)`; no other stopped flag is changed and terminal lpExitStarted is not reversed. |
| Canonical preparation | New economic work and normal protocol configuration | Claims, transfers and permitted drains remain available. Cancel the exact notice before freeze if postponing. |
| Canonical freeze | Ownership and ordinary reward/accounting operations | Only handoff settlement/export/funding/abort path. Fully restore abort or complete one successor; no guardian unlock. |
| `Migration.invalidateParking(bucket)` | An unused parking authorization at its current nonce | No funds move. Collective exit has no cancel/recover/reopen path; failed individual payments stay backed for retry or owner fallback. |

There is no independent pause for every individual feature/asset payout. Do not invent one in an incident. Source: [module guards](../src/base/ZZZModule.sol), [controller](../src/ZZZAccessController.sol), [recovery matrix](CHANGE_AND_RECOVERY.md).

<a id="portfolio-mode-states-and-reward-effects"></a>

### Portfolio mode states and reward effects

These are two LP positions in one ETH/ZZZ pool, not two independently activated
NFTs or two contribution pools. Read `PortfolioPolicy.enabled(pool)`,
`configurationPending(bucket)`, `Vault.group(bucket).lpTokenId` and
`Manager.secondaryId(mainId)` at one confirmed block. Desired mode and actual
physical inventory can legitimately differ.

| Confirmed state / intent | Call, caller and inputs | Expected result and next step |
| --- | --- | --- |
| Enable optional residual management | Governance `PortfolioPolicy.setMode(pool,true,reviewHash)` using the admitted pool bytes32 and source-bound nonzero reviewed bytes32 hash. Reconcile pending transactions first. | No immediate trade or new leg. Pending geometry waits for cooldown and guarded `Vault.rebalance(bucket,minimumLiquidity,deadline)` by a permitted keeper. Normal sampled price-trigger requirements have their documented manual-geometry exception; execution guards still apply. |
| Mode enabled, residual ID0 | Read applied/pending revisions and actual main. | This can be a valid completed adjustment: natural main allocation already meets the governed floor. Do not force a40% residual, repeat adjustments or fabricate a missing leg. |
| Disable while a residual exists | Governance `setMode(pool,false,reviewHash)`; later permitted keeper `Vault.rebalance(bucket,minimumLiquidity,deadline)`. | Both legs stay owned/valued/harvested until atomic guarded merge creates one active main. Failure preserves both old legs and rights; desired false remains pending. Do not mark the residual closed or the NFT dormant. |
| Enable-disable-enable before adjustment | Read current geometry/applied revisions after each confirmed setter. | Revision advances even when the final bool repeats its original value; pending replacement and invalidated samples are not cancelled by restoring the bool. Re-review exact current policy. |
| Close residual without changing main | Paused governance `Migration.closeResidual(ParkingRequest)` with exact physical/control snapshot, nonce/epoch and raw minima. Set modefalse first if future residuals are unwanted. | Both legs harvest; only residual closes to attributed Vault idle. Main/shares/clock stay. No swap, payout or automatic idle redeployment. Unpause separately; idle limits can still block contributions until guarded recovery. |
| Urgently force one main | Set modefalse if intended, pause, then governance `Migration.emergencyRebalance(request)` with exact manifest and deliberately selected financial safeguards. | Both legs close and one main is deployed at its actual range ratio; no guaranteed50/50 USD split. This does not change desired mode. Verify outputs and unpause explicitly. Optional bypass can lose nearly all principal; never automate it as fallback. |

`minimumLiquidity` is the reviewed raw main liquidity minimum, not USD or a sum
of raw L across different ticks; `deadline` is the reviewed future Unix timestamp.
Use [review preparation](#prepare-and-check-an-offline-reviewhash) and the
[callable reference](CONTRACT_FUNCTIONS.md) for exact manifest tuples/permissions.
The helper prepares a source-bound hash, not live simulation or authorization.

Mode changes create no new NFT membership and remove none. Current owners retain
previously accrued rewards and future royalty rights. Hourly harvest still
collects both actual legs, allocating actual ETH/ZZZ receipts80/10/5/5 once per
asset with carried dust. Claims spend only funded liabilities; they do not merge,
compound, burn or redistribute other holders' balances. A failed all-in-one
replacement rolls back its closes/harvest/mint, while earlier separately mined
policy/pause transactions remain in effect. [Lifecycle evidence](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/lp-lifecycle-audit-20261102/VERIFICATION.md).

The fresh internal `planReplacement`/quote ABI change requires new runtime and
constructor pins for a reviewed deployment. It changes no operator call and
cannot upgrade an old deployment, service, receipt or journal by relabelling it.

<a id="multi-day-mainresidual-operation"></a>

### Multi-day main/residual operation

Activation/growth funds only the current main, then buys NFT shares of aggregate
main+residual+attributed idle/compound NAV. It does not give that NFT exclusively
main-leg rights. Entrant swaps can change both legs' token mix/value even though
residual L, IDs, centre and rebalance clock stay unchanged. Never substitute the
new target range ratio for the existing main ratio in an entry review.

Residual ticks are contained within main ticks. An active residual therefore
implies an active main under this geometry. If price exits the main, both legs
are outside on the same asset side. A mixed or fully crossed residual remains
live inventory; do not delete it, force another residual or infer a missing ID
from desired mode. The default 60/40 bounds apply at replacement. Market
movements and contributions can change the proportions between adjustments.

**After each change**, compare the prior and confirmed block using the
[repeated-cycle checks](../evidence/v12-continuity-20261214/INDEX.json).

| Event | Verify before continuing |
| --- | --- |
| New activation or repeat growth | The existing main gained liquidity. Existing IDs, residual liquidity, ticks and rebalance clock stayed fixed. Reprice both positions and reconcile entrant shares and incumbent fee checkpoints. |
| Main outside its range | Entry can still pass using one asset in the main. Warn that it earns no swap fees while outside. An activation is neither a recenter nor proof of fee generation. Check both markets again before maintenance. |
| Desired mode changes during entry | Count actual LP IDs until a confirmed replacement. Recheck the approved revision. Keep both legs in value, fee and closure calculations, even when the residual has become mixed. |
| Full replacement in either mode | Reconcile both old balances, including harvested fees and dust. Check zero old liquidity and retired residual mapping, new IDs, applied revision, fresh clock and conserved NFT shares. A later adjustment may open a new residual. |
| Transfer, feed interruption, expired deadline or reversal | Discard stale preparation. Read current owner, allowance, balances, pending work and a fresh block. Verify the trigger again after jitter. Never repeat an approval or count an invalid observation. |

**If a large trade fails before an adjustment**, identify its sender and
the reverting contract first. The [day-ten refusal](../evidence/v12-market-move-20261214/INDEX.json)
came from a synthetic external trader. Its 12 million ZZZ cap is a fixture
input. It is unrelated to keeper gas budgets or holder contribution limits.

1. For a submitted operation, recover the original hash and receipt first.
   A failed simulation has no settlement to recover. Never resubmit based
   on an error selector alone.
2. Check the final pool price, actual LP IDs and liquidity, accrued fees,
   reserves and remaining allowance at a fresh confirmed block. A reverted
   swap can leave an earlier approval intact. No operator action is required
   on an unrelated trader's allowance.
3. Recheck both markets, the policy revision, pending mode, cooldown and
   timing evidence. An external trade cannot authorize an adjustment. A
   pending geometry change can qualify after cooldown under its own rules.
4. For a blocked protocol action, retain the refusal and obtain a fresh
   guarded simulation. Stop if depth, execution or accounting checks still
   fail. Never copy the lab's split into keeper execution, raise limits to
   reach a target, or force recovery automatically.

Record the active cohort separately for each royalty receipt. A later activation
must not inherit earlier allocated royalties. Keep previously unallocated amounts
under the existing unallocated-funds rules and check LP claims separately.

At each operating cycle, reconcile pending receipts first; read actual IDs,
aggregate amounts, desired/applied revisions, both range states, idle/reserves,
liabilities and price health at a consistent confirmed block. Harvest both when
due. Compound uses existing main only and waits for the service's in-range,
below-threshold/no-pending-geometry policy. Ordinary adjustment retains its hard
cooldown, sampled evidence, service jitter and financial gates. Do not repeatedly
rebuild just to restore an exact60/40 ratio or respond to residual fill alone.

Review daily realized execution costs, gas, inactive time and unprocessed idle
separately from market-value changes and earned fees. After an outage, resume
from confirmed chain state and the preserved nonce/receipt journal. Mode off
requests a later whole merge; urgent residual-only close returns attributed idle
and may block entry until guarded reinvestment. A failed step never authorizes
deleting backing, resetting journals or using the manual emergency automatically.
Required feed/token/venue failures can still prevent recovery; stop affected work
and retain the exact failing evidence.

The effective growth floor is max(ProtocolPolicy growth minimum,pool minDepositUSD).
For the default5USD flow the pool must also admit5USD; see
[configuration inputs](#contribution-minimums). Read current settings rather than
assuming a5USD action floor overrides a higher pool minimum. A separately mined
approval may remain after a failed contribution; inspect it before asking again.

The [case matrix](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/portfolio-long-horizon-20261102/CASE_MATRIX.md) covers
trends, reversals, ordering, repeated one/two-leg transitions and recovery.
[Virtual-time contract evidence](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/portfolio-long-horizon-20261102/VERIFICATION.md)
does not qualify live keeper cadence, browser/RPC concurrency or target gas.
On-chain setting changes need no host restart; installing matching service/config
still uses the controlled restart and pending-recovery procedure below.

### Common stop and restart sequences

| Intended outcome | Ordered calls and caller | Restart and failed-step handling |
| --- | --- | --- |
| Replace both legs with one main at the next safe adjustment | Governance reads `enabled(pool)`; if true calls `PortfolioPolicy.setMode(pool,false,reviewHash)`. An authorized keeper later calls `Vault.rebalance(bucket,minimumLiquidity,deadline)` after cooldown and execution guards. | No global pause. Both old legs close atomically and one active main is created. A failed replacement preserves both old legs; desired mode stays false/pending. Normal price/caller/retention/idle checks remain; small attributed idle may remain. |
| Close only residual immediately; main keeps trading | Reconcile pending work; pause; optionally set modefalse first; rebuild snapshot; governance calls `Migration.closeResidual(ParkingRequest)`. Verify main unchanged/residual0 and exact attributed idle, then governance `Access.setPaused(false)`. | Main was never removed. In-range underlying fees can accrue during the temporary PoPL pause. Unpause restores live PoPL actions, not deployment of returned idle. Large idle can block fresh contributions under the5%guard; perform separately guarded maintenance rather than bypassing it. |
| Preserve the current main and reinvest the residual/idle | Pause; governance `Migration.consolidateResidual(request,false)` with checks14 and actual main ticks, or explicitly reviewed forced manifest. | Same ID/ticks/centre/clock; positive added L; no designated compound release; atomic modeOFF acknowledgment. No keeper timing. See [inputs](#same-main-residual-consolidation). |
| Urgently replace both with one new main | Set modefalse if necessary; pause; read new custody hash; governance simulates/submits `Migration.emergencyRebalance(request)` with explicitly chosen retained checks; inspect one main/no residual; unpause when safe. | Emergency does not change desired mode. Failed trade/deployment reverts that operation but leaves earlier separately mined pause/policy calls in effect. Repair/resimulate; choose deliberately whether to remain paused. Never retry by silently dropping safeguards. |
| Stop all our deployed LP temporarily | Pause; governance explicitly disables intended deposits with `disablePool(pool,true,false)`, reads fresh snapshots, then parks each active shared bucket using its own `ParkingRequest`; verify both legs closed and classified idle. | Parking/pause do not clear deposit flags themselves. After fixing actual dependencies, unpause before normal `Migration.resume(bucket,pool,minimumLiquidity,deadline)`; inspect successful deployment before full validated re-enable of intended deposits. A failed resume leaves that bucket Parked; unpause alone cannot restart it. |
| Stop deposits only / stop one execution venue | `disablePool(pool,true,false)` for input stop; separately remove the unwanted swap venue through the reviewed Balancer catalog if swaps are the concern. | Copy/full-validate the intended pool config to re-enable. Pool flags and execution venue lists are different; disabling one must not be treated as disabling both. Empty execution list blocks swaps but a valid no-swap operation can remain possible. |
| Permanently return principal to holders | Paused governance `beginCollectiveExit(reviewHash)`; close every captured bucket, then advance bounded allocation/delivery with exact phase/cursors. | **No restart/unpause reversal.** Do not use terminal exit for a temporary pause, a residual merge or a routine fee-tier change. NFTs retain their separate transfer/royalty/old-reward rights. |

On-chain setters are read fresh; changing an on-chain value alone does not require
a host restart or resealing. Local keeper/API/indexer source or configuration
changes require the controlled restart procedure below. If multiple calls are
separate transactions, only each individual transaction is atomic: failed step3
does not undo successful steps1–2. Record the last confirmed state and use the
documented compensating control, never a guessed rollback or journal deletion.

## Services and server recovery

<a id="confirm-action-results-before-retry"></a>

### Confirm action results before retry

Changing RPC endpoints requires a reviewed configuration and controlled service
restart: existing clients retain their validated endpoint snapshot. Preserve the
same journal and resolve pending transactions/checkpoints; do not erase history
to switch providers. Call budgets cover both direct and convenience contract
reads. They do not replace the process/host watchdog for blocked network I/O.
[Current shared-client review](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/consolidation-20261103/REVIEW.md).

Keep transaction confirmation separate from availability of the next API read.
If the chain confirms an action but the API/prices fail for a minute, retain the
hash and confirmed status; refresh that action's post-state without submitting
again. Before retrying an unconfirmed action, recover its exact saved hash/nonce
and inspect allowances. A separately mined approval is not rolled back by a later
failed contribution, and network gas remains separate.

Verify operation events **and** current confirmed state. `FeesCollected` is the
actual combined receipt before allocation, not one NFT's payout. `Compounded`
reports released designated reserves, not total newly deployed LP if existing
idle also participates. Use actual LP/idle/reserve/share balances. Router claim
results are input-ordered raw amounts; never add unlike currencies. A failed
claim batch is atomic, not a partial payment. Conversion/claim/import is not new
income, and a reserved buyback allocation is not an executed burn.
[Action/output and fault matrix](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/action-resilience-audit-20261102/ACTION_MATRIX.md).

Maintenance defaults/overrides now reject unknown names. There is no
`rebalance:false` local stop setting. Use the actual documented Access/pool/pause
controls above. A validated saved transaction recovers before invalid new
maintenance values halt further work; repair config and restart with the same
journal/receipt/nonce history. Do not edit history to match a changed source hash.
[Exact fields and recovery boundary](OPERATIONS.md#maintenance-configuration-errors-and-paid-recovery).

Fresh schema17 preflight separates current `chains[].buyback_maximum_usd18` from
`constructor.maximum_buyback_usd18`. After reviewing a maximum-cap change, record
the actual pinned live getter as current policy, preserve creation provenance
and observe/validate again. Do not invent a value or edit constructor history to
make it pass. [Exact input and recovery](PRODUCTION_PREFLIGHT.md#current-buyback-maximum-and-creation-history).

For the unchanged confirmation3 policy,
`confirmation_observation_maintenance_policy_invalid` means the stored policy
record is missing, malformed, misbound or inconsistent. Preserve the original
evidence/config and collect a fresh matching observation; do not rewrite a
journal or insert guessed fields. The operation report separately uses
`maintenance_idle_policy_unavailable` to skip principal simulation after a failed
required idle-policy read. Independently due harvest remains evaluated. A report
or health checker cannot pause, repair or send transactions. Install matching
reviewed checker/source only through the authorized procedure below.

Before adopting a source release, run
`python3 scripts/check-python-publication.py --revision <exact-commit>` in its Git
checkout. It checks published static imports rather than allowing untracked local
readers to hide an incomplete release. Runtime/config/dependency checks and the
stop/reconcile/restart procedure below remain separate; this command starts no
service and changes no journal. [Publication/lineage repair](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/today-audit-20261031/REVIEW.md).

The read/activation service CLIs and indexer now reject duplicate JSON fields,
nonfinite numbers and nonobject configuration before starting resources. The
activation CLI also loads its request before RPC/projection construction. Keep
private original files for review and correct ambiguity explicitly; no file,
database, pending intent or chain state is automatically repaired. Frontend files
retain UTF-8; existing journal/indexer default encoding is unchanged. Roll out
matching source through this runbook with pending work preserved; changed local
source hashes are not a reason to edit a journal or claim a running deployment
has updated. [Scoped verification](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/historical-reconciliation-completion-20261029/VERIFICATION.md).

The heartbeat now includes `configuration_sha256`, a hash of the exact loaded
configuration. `keeper.ops health` requires the same hash, not merely chain and
sender. Old/missing/malformed or mismatched artifacts return `configuration_mismatch`.
Deploy matching writer/checker together only through an authorized rollout and
require a fresh matching cycle after a reviewed config change. Never patch the
hash, edit/reset a journal or assume this digest authenticates the host/provider.
There is no in-process config reload: finalize config before constructing Keeper.


Use the reviewed Linux/Unix release and separate service users. Fresh confirmation3 source requires an explicit60–240 second main loop; condition checks target240 seconds during cooldown too, paid sample enrollment starts near eligibility, and standalone harvesting defaults hourly. A main-loop wake is not an on-chain observation transaction. Historical ten-minute/four-hour examples retain their own scope. None guarantees inclusion. Change reviewed config for interval, thresholds, per-bucket overrides, minimum liquidity, gas/daily budgets, RPC providers and metadata scans; restart through the deployment's service manager after checking pending work. Do not guess a production unit name or reuse the isolated staging signer/config.

Read-only checks from the repository (replace paths with the actual reviewed configuration):

```sh
python3 -m keeper.ops --config /etc/zzz/keeper.json preflight
python3 -m keeper.ops --config /etc/zzz/keeper.json health --max-age 1800
python3 -m keeper.ops --config /etc/zzz/keeper.json snapshot --output /backup/keeper-UNIQUE-TIMESTAMP.json
python3 -m keeper.ops --config /etc/zzz/keeper.json verify-snapshot --input /backup/keeper-UNIQUE-TIMESTAMP.json --max-age 3600
```

For a planned stop, inspect pending intent, stop the exact reviewed unit, confirm signer children are stopped, snapshot state/logs and prevent a second host from signing. **Never delete state to clear an error.** A restart reads current buckets and reconciles receipts/nonces/budgets before new work; it does not replay every missed ten-minute interval or recover missed income.

For host loss, fence the old host, restore exact release/config/state from authenticated off-host backups, reconcile transactions/costs since backup and both pending/confirmed nonces, run preflight/dry cycle, then resume one live signer. Total state loss needs reviewed reconstruction or key rotation after reconciliation; chain discovery alone does not restore pending intent or daily expenditure. A fresh unused signer can use explicit `--initialize-state`; do not use it to reset a used signer's history. See [recovery runbook](KEEPER_RECOVERY.md) and [rehearsal commands](KEEPER_REHEARSALS.md).

The indexer needs complete confirmed logs, persistent SQLite/WAL handling and reorg recovery. Back up consistently, preserve deployment anchors and predecessor indexes, and rebuild into a separate validated database if required. Never substitute incomplete history for a zero balance or zero lifetime claims. After code/event-schema/canonical-address changes, update exact pins/config and qualify replay before serving results.

### Indexer startup failure and durable storage

The indexer validates SQLite-backed integer settings before creating directories
or opening a database: `chain_id`1..2^63-1, `start_block`0..2^63-2 and
`max_reorg_depth`1..2^63-2. These storage bounds are not sensible operating-size
recommendations; use the reviewed deployment anchor and practical reorg depth.
No CLI/config field, chain identity or event schema was added.

Startup reads current journal mode and rejects `OFF`, `MEMORY` or unknown modes
before schema writes. It performs schema/index setup, existing-identity check
and initial cursor insertion in ONE writer transaction. A rejected identity or
DDL/insert failure rolls that transaction back; its connection is closed.
WAL is requested only after the validated identity commits, outside the
transaction, and must actually return `wal`. A refused/failed WAL setup closes
the connection and does not start ingestion. A new database can then contain
coherently initialized empty tables/cursor for the SAME identity; this is not
partial event ingestion and is safe to retry after fixing the storage fault.

**Manage/restart:** use the existing service stop and consistent SQLite/WAL backup
procedure; review the SAME database path, chain/start/parent/contracts and storage
permissions/locking. Valid persistent databases require no schema migration or
rescan. The indexer retains current owners, log history and cursor on restart.
Installing source alone does not restart a process or repair its filesystem.

**Failure/reverse:** if identity changed, correct a mistaken config or perform the
already-reviewed separate database/rescan procedure for an intentional change.
If journal/storage admission fails, inspect the preserved files, permissions,
locks, free space and qualified WAL-capable local storage. Do not force OFF/
MEMORY, delete database/WAL, edit cursor/config identity or guess history to
obtain a successful startup. A previously used in-memory configuration is not a
supported persistent-history service. Preserve evidence before any approved
rebuild. Rollback of source does not undo an existing database or restore missing
history. Actual crash/power-loss/Unix/off-host restore qualification stays open.

[Consolidated findings and scoped verification](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/four-report-consolidation-20261104/VERIFICATION.md).

### Indexer anchor and ownership-history recovery

`indexer/monitor.py` validates and snapshots `start_parent_hash` when constructed.
An in-memory edit to the original configuration cannot move the running indexer's
first-block boundary or authorize rollback against another parent. A missing/null
anchor stays unanchored; it is not permission to erase all history after a reorg.
The existing database identity and SQL schema are unchanged. Null, or an exact
`0x` followed by 64 hexadecimal characters, are the accepted inputs; malformed values
fail before database creation. Valid existing anchor spelling is retained in the
stored identity, so changing its case is still a configuration change.

**Change/restart:** stop the exact reviewed indexer unit, take a consistent SQLite
backup including its WAL state, review chain/start/parent/contract identity, then
restart the source with matching configuration. No new unit name is assumed.
An intentional identity change needs a separately validated database/rescan;
do not modify an active database's cursor identity to bypass its startup check.
This source update does not restart any existing service automatically.

**Failure/reverse:** on ancestry disagreement or missing headers, retain the
database, cursor, logs and configuration. Retry a reviewed endpoint and prove the
bounded common ancestor; never substitute a new anchor to force deletion. For
rollback of this source-only update, stop the service first and use the previous
reviewed release with the same database/configuration; no schema migration is
required. Resume API earnings only after canonical coverage reconciles.

`nft_owners` now streams transfers and closes its cursor even on error. It retains
one current owner per surviving NFT rather than a Python list of every transfer.
Replay still scans historical rows and SQLite may sort them: this is not a
lifetime latency, maximum-scale or production-storage qualification. The public
API's separate complete-history bounds/unavailable behavior remain unchanged.


### API work and operating monitoring

The API has a shared 25-second work budget, finite RPC counts and expiry checks; command-line HTTP servers use a separate request process with a 30-second supervisor deadline and bounded termination cleanup. A blocked request must not leave abandoned work running. Keep it behind authenticated/reviewed ingress as appropriate, TLS, request-size/rate/connection limits and monitoring; the loopback example is not public hosting approval. A timeout/stale quote means **retry from a new snapshot**, not increase slippage or return an old transaction. No API worker holds a signer. See [API](FRONTEND_API.md) and [activation preparation](ACTIVATION_PREPARATION.md).

Watch heartbeat and backup age, stale heads, long-pending transactions, nonce drift, RPC failures, disk and permissions, gas balance, budget exhaustion, feed freshness, keeper authorization, range exposure, cumulative execution cost and unexpected dependency changes. Monitor fixed-order assignment and metadata retrieval on V12. Monitor randomness funding and latency only on mint2. Record observation gaps. The desktop chat monitor remains paused.

### Client admission and public API ingress

The infrastructure operator sets `--per-client-active` (default 2, range 1-4)
below the worker count and, only behind the reviewed local proxy, supplies
`--proxy-origin https://EXACT-WEBSITE-HOST` to both CLI services. Read and unsigned
preparation budgets are separate; 429/503 admission errors start no upstream work.
The proxy must overwrite `X-PoPL-Client-IP` from its TCP peer, strip other forwarding
and credential headers, and preserve the exact loopback Host. POST Origin must
match. Shared NAT users share the IP budget; no wallet authentication is inferred.

Follow [the complete procedure](API_INGRESS.md) for the Nginx includes, exact
commands/defaults, TLS/host prerequisites, log rotation, status/retry behavior and
local rehearsal. Validate the full configuration before reload; verify fresh
protocol state and unsigned preparation through the edge. For overload or a bad
release, disable public ingress, drain bounded work, stop the reviewed process
group, inspect provider/worker/limit evidence, then restart and reopen only after
verification. Restart resets in-memory client quotas; it cannot undo a transaction
or recover a failed claim. Roll back proxy and service policy together, never
bypass origin/identity checks to restore availability. No contract authority,
website deployment or paused-monitor restart is part of this procedure update.

## Incident recovery

| Symptom | First response | Safe return to service |
| --- | --- | --- |
| Compromised keeper / excessive rebalance cost | Pause or revoke signer, fence host, retain receipts/state | Reconcile pending transactions and losses, rotate key, review strategy/budgets; one tested signer only. |
| Suspected governance compromise | Guardian pause, secure the governance wallet/signers, cancel unauthorized wallet proposals where supported | Pause alone cannot defeat malicious governance, which can unpause/reconfigure immediately. Use the current wallet's legitimate recovery/rotation process and independent review; there is no controller-admin override or guaranteed rescue. |
| Oracle stale/depegged/wrong or sequencer down | Stop affected contribution/maintenance; preserve claims; consider parking if exact close can succeed | Reviewed new feed/policy, healthy rounds/grace and fresh full simulations; never blind unpause. |
| Out of range | Warn that conventional swap fees may be absent; show observed eligibility/next-check telemetry only if real | Eligible keeper rebalance with guards. Wide range/ten-minute polling cannot guarantee always in range; no fabricated ETA. |
| Repeated slippage/loss/minimum failure | Retain old position; inspect actual conversion, venue costs, liquidity and oracle | Inspect route/timing and accounting first. Governance may deliberately review loss limits within the 10% hard bound; exact approved custody/caller minima remain. A higher limit authorizes more loss and does not repair a failed dependency. |
| Gas spike/low keeper funds/daily budget reached | Stop new submissions; continue receipt reconciliation/alerts | Refill reviewed signer or revise operating budget after analysis; gas is not taken from arbitrary holder balances. |
| Unknown broadcast/nonce drift/reorg | Stop new signing, retain exact intent/hash and canonical anchors | Reconcile confirmed/pending transactions through recovery path; no blind resend or nonce reset. |
| Token blacklist/pause, optional wrapper upgrade or venue unusable | Stop the affected exposure, preserve ledger, review the actual dependency and exact exit | Policy update only where implemented and safe; venue/token/runtime failure can block parking/claim/abort. A wrapper failure affects an explicitly wrapped operation, not native ETH custody. No blanket rescue function. |
| Marketplace royalties missing | Check sale consideration, the exact royalty helper and confirmed transfers | Only payments actually received fund holder claims. Marketplace payment is not universally enforced; do not invent accrual or treat an API outage as a missing payment. |
| V12 artwork mismatch | Pause new minting. Compare the receipt, ordinal, traits, order hash and exact URI against the approved catalogue. | Resolve delivery or cache issues before resuming. Escalate an on-chain discrepancy. Never reroll, remint or substitute a new root. |
| Historical mint2 VRF unfulfilled / ordered reveals blocked | Verify subscription, provider and request. Stop new minting if needed. | Use the mint-only pause, original authenticated fulfillment and ordered finalize. Resume deliberately after service checks. Postpone replacement if unresolved. |
| Server/disk/backup failure | Stop unsafe signing; alert off-host, preserve damaged evidence | Restore/reconcile state, permissions and storage; qualify health before new work. |
| Venue/token fails during holder exit | Preserve exact phase, outputs, minima, receipts and liabilities; do not mark paid or erase pending | Governance must finish all bucket closes before payouts become ready. No administrator custody bypass exists. Repair the dependency if possible; lost governance or permanently broken venue/token can block progress. |
| Bad UI/API release | Roll back the service to a compatible verified build, disable affected UI actions | Verify code/ABI/config/chain/history compatibility before reopening. This does not roll back mined transactions or sealed contracts. |

For contract reverts, decode using the exact release ABI. `Unauthorized` means inspect caller/controller/roles, `Preparing` or `CanonicalLocked` means respect lifecycle, `InvalidConfiguration` may mean invalid bounds or pins, `InvalidPrice` means inspect feed/round/sequencer state, `Slippage` means execution bounds failed, and `Expired` means prepare fresh calldata. A retry is appropriate only after identifying the cause and simulating current state. Save sanitized errors and operation identity; do not log credentials or private signer output.

### Restart checklist for an actual incident

Record the cause, affected block/time/object, containment and exact state; verify recovered authority and dependencies; reconcile every in-flight transaction and classified balance; resimulate fresh intended work; restore the narrowest controls in order; execute a monitored bounded operation; verify finalized receipts, user claims and off-host health. Only then reopen normal UI/keeper work. Do not treat a green process status as economic/accounting recovery. Update the incident evidence, [Todo](../TODO.md) and this procedure if the incident revealed a missing case.

### Inspect current physical portfolio data

Fresh7 read/keeper policy checks independently recalculate each leg's raw
principal from captured sqrt price, ticks and actual PosM liquidity; require
residual containment; and match exact stable and liquidity-sensitive identities.
A matching aggregate alone is insufficient. Stable identity excludes changing L;
the custody manifest includes it. This adds one bounded structural read per
bucket; contribution preparation reuses that verified value, not a second read.
It adds no USD/reference dependency to physical-only reads or fee-only harvest.
No new operator function, contract input, approval or service restart is triggered
by source publication. A later source rollout needs the existing pending-first
reconcile/dry-run/restart procedure with original journals. Wrong physical data
is unavailable/error, never zero or permission to bypass guards.

### Unsigned mint and claim service

For V12 follow [the new backend procedure](#prepare-a-v12-backend).
Use Policy2 with mint3. Direct mint preparation is disabled. The settings
below describe the earlier ProtocolPolicy1 service. The [V12 sale observer](#observe-the-unsealed-v12-sale)
covers only its scoped unsealed reads.

**Authority:** the service operator enables an unhosted read-only adapter; no
governance permission or private key is needed. Wallet signatures and contracts
authorize eventual payments/claims. Review the exact chain, anchor, base module
pins plus the full accounting7 ProtocolPolicy1/Portfolio2 graph (historical profiles
retain their declared sets), helper pins and admitted assets first. The schema17
release inventory separately observes20 callable helpers plus2 inert Factory data children. Bind the separate fee policy to
`Projection.identity`; document full network-fee semantics, gas-price ceiling
and maximum suggested-limit cost. Placeholder reviews are not qualification.

Run `python -m frontend_api.server --config /operator/path/frontend-read.json
--transaction-config /operator/path/wallet-policy.json --port 8787` as one command.
The [configuration and response guide](FRONTEND_TRANSACTIONS.md) defines every
field. The flag enables typed `POST /v1/transactions/prepare` and
`POST /v1/claims/plan`; GET-only is the default. Use a separate listener for activation preparation. Keep TLS,
ingress/rate limits and logs under review. No arbitrary calls/signing are added.

Verify independently decoded target/value/calldata, snapshot and policy hashes,
separate estimated gas and draft expiry. The wallet must refresh gas/state and
confirm account/chain before signing. Mint checks the global/mint switches and
preparation; claims retain their independent availability. Selected currency
faults reject a batch; unselected faults do not excuse missing core/inventory
checks. The [full normal claim review](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/full-claim-admission-20261120/REVIEW.md)
confirms the complete F6 admission path on a controlled32-NFT/65-currency graph.
The planner now stops at the FIRST successful prefix to preserve request capacity
for complete final validation. Smaller batches may require more transactions.
Review only that draft, confirm it, refresh balances and replan the remainder.
Do not raise1,024 reads/25seconds/12M/full20% or repeat a confirmed claim to work
around a failed currency. A known healthy selection can omit the failed currency
while retaining its original entitlement; an opaque revert proves no token cause.
For source adoption, discard old reviews and use the existing reviewed service
rollout procedure. No running service or website is changed by source publication.

Use [gas-aware claim planning](CLAIM_PLANNING.md) for an explicit selection
of at most32 NFT/currency/ledger entries. Review only next_batch, submit through
the independently reviewed wallet, confirm it, then replan remaining_claims.
Compare the refreshed results with the receipt. If all selected claims paid, a
fresh review of those entries should show zero unless new receipts accrued. If
an NFT transferred, resolve its current owner and use that wallet for a fresh
review of attached unpaid rights. When a currency recovers, review its original
raw amount again before trying the claim. [Isolated qualification](https://github.com/ABEF/AAA/blob/ed636580b72875d9f69d8d3cf1ec5d71b553fc2e/reports/CURRENT_REVIEW.md#q03-mixed-claim-planning-and-settlement).
Every zero, blocked or unavailable entry stays explicit; opaque refusal does
not prove a bad currency. No batch queue, autoresend or limit increase occurs.
No service restart/config change is authorized by this source update.
Claims do not fund their
own upfront gas. Missing canonical estimation or omitted fee components means
unavailable, never a latest-state or zero-cost fallback.

**Stop/recover:** stop the listener or restart without `--transaction-config` to
return to GET-only. Inspect sanitized error/deadline/cleanup outcomes and review
runtime/configuration/provider/control changes. Reconcile already submitted
wallet transactions; do not resend payments automatically. Re-enable only after
fresh validation with a compatible reviewed policy. A configuration/code change
requires old drafts to be discarded; mined transactions cannot be rolled back.
This service is not installed on the server by this change.

## Financial reporting and recovery

This [backend correction](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/backend-remediation-20261026/REVIEW.md)
adds no on-chain function, permission, config key, write action or service rollout.

| Check / symptom | Operator procedure |
| --- | --- |
| Current LP-only fee history | Keep explicit fee intake 1. Verify actual `FeeController.FEE_INTAKE_VERSION()`, sealed module/runtime pins, all seven emitters and the same confirmed cutoff. Replay requires exact funded-credit/allocation pairs and actual `dust(bucket,asset)` for observed keys. Native address zero is permitted only in that getter's currency argument. |
| Fee/dust mismatch or malformed core value | Stop serving the affected report; preserve raw logs, database, request/config hash, cutoff and error. Compare a separate replay copy with authentic independent-provider windows. Do not edit/delete history, guess zero, relabel a profile or trigger a financial transaction to hide an error. |
| Malformed stored JSON or event envelope | Duplicate fields, nonfinite numbers, missing `removed:false`, malformed hex data and parser-resource failures make history unavailable. Preserve the original DB/WAL; restore/replay a consistent separate copy. Do not normalize corrupt evidence into apparently clean claims or earnings. |
| Optional royalty-currency outage and wallet inventory | Ownership inventory retains exact admitted addresses, lifecycle/history, balance and owner checks even if optional token runtime/decimals fail. It reports no token balances; affected financial metrics remain unavailable. Required module, asset-list, history, budget or canonical faults still reject. Roll out/rollback only a compatible reviewed API release when authorized. |
| Accounting3/4/5/6 balances | Rewards inventory must actually start with native ETH. An NFT that never activated cannot have positive available LP/royalty entitlement. Optional unavailable currencies remain null. Activated parked NFTs and accounting4/5/6 Exited NFTs retain eligible funded rewards; historical outbound semantics remain profile-specific. |
| Wallet read budget | Accounting3/4 checks pinned `weightOf(id)` and `nftStatus(id)` per NFT. This follow-up adds one custody read to profile3; profile4 strengthens its existing status read. Historical1/2 read shapes remain. Keep16-item chunks, finite request limits and complete same-block chunk verification. Requalify actual latency/budgets before rollout; no unbounded retry or limit relaxation. |
| Display totals | Ready to claim = funded LP plus royalty balances now. Earnings 24h/all time includes earlier claims and past owners; claims/conversions are not new income. Compound/buyback/gross receipts are not additional NFT claimable funds. |

Recover by correcting provider/history/configuration evidence and rerunning the
bounded read on a separate copy. Upgrade/rollback only matching API releases
under the existing service runbook when separately authorized; never reset chain
or journals. Genuine view outages may null only their metric; malformed Boolean,
ABI, or contradictory available/value data now rejects the request. See
[earnings operations](EARNINGS_HISTORY.md) and [167-method evidence](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/backend-remediation-20261026/VERIFICATION.md).
Production feeds/history capacity and service acceptance remain open.

In accounting4/5/6, native royalty eligibility cannot be delayed by an external
custody transfer because that drain is removed. Optional ERC20 royalty currency
faults still defer only that currency's new eligibility; recovery synchronization
protects the older cohort. Historical profile3 custody events remain readable,
but there is no current returnCustody operator action.

Retired `forwardLate(asset)` accepts admitted or unsupported currencies and sends
only to the authenticated immediate successor. The successor separately admits or
recovers unknown currencies; forwarding does not choose an entitlement cohort.
Current governance can use restricted [unallocated recovery](ROYALTY_SETTLEMENT.md#unexpected-currencies-and-unallocated-recovery),
with exact inputs and source classification, to allocate genuinely unallocated
raw units of the SAME admitted currency at current active rarity weights. No
conversion or payout occurs in allocation. Existing/deferred/opening entitlements
stay separate. Broken/frozen/unreadable token behavior can still block transfer;
raw claims require no USD price or swap liquidity, and no arbitrary sweep exists.


## Disposable local testing

Use the [local stack](LOCAL_TEST_STACK.md), [website harness](LOCAL_WEBSITE.md)
and [isolated API rehearsal](LOCAL_API_REHEARSAL.md) for disposable Anvil flows.
Verify the exact fixture profile/build/runtime and preserve existing NFT/LP,
balances, receipts and journals. A launcher restart may create a new fixture;
it is not chain recovery. Do not restart/reset an existing lab to clear a wallet
error. Historical named USDC/USDG/WETH fixtures are test-only and are not current
ETH/fixed-ZZZ production inputs.

A token approval is separate from activation/growth. Confirm at most the exact
required ERC20 approval then the reviewed Entry call; sufficient allowance skips
approval. Native ETH uses exact call value, no approval. Before showing new LP or
evolution, verify successful confirmed execution and increased actual deployed LP.
Reverts preserve Entry input/conversion/LP changes, but gas and an earlier
approval remain separate. A failed post-confirmation read requires recovery,
not another contribution.

<a id="local-contribution-form-troubleshooting"></a>
<a id="local-activation-review-during-a-busy-refresh"></a>
<a id="two-transaction-contribution-operation"></a>
<a id="two-browsers-using-local-wallets"></a>
<a id="local-submission-lock-recovery---2026-10-20"></a>
<a id="independent-local-wallet-confirmations---2026-10-20"></a>

Local busy/review/nonce handling belongs to the matching fixture's
[runbook](LOCAL_WEBSITE.md) and [concurrency evidence](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/local-wallet-concurrency/VERIFICATION.md).
Keep the serialized local signer/mutation lock. Retry only a documented rejection
that occurred before work began, using the identical saved operation identity;
never retry an ambiguous broadcast as a new action. Two browsers have independent
accounts/sessions; do not erase recovery storage to work around a conflict.

## Main website pending-action and storage recovery

Use [browser-wallet signing and recovery](BROWSER_WALLET.md) for the opt-in local
extension profile; demo storage and launcher-owned signing are different modes.
Reads use the exact deployment-pinned RPC; the extension authorizes/signs.
Reverify exposed account, chain/genesis, runtime pins and original reviewed limits.
A selected wallet label alone proves none of these. Public signing stays disabled;
production must use an independently reviewed Robinhood manifest, never an Anvil
fallback or a guessed network name.

Preserve the hash, exact review, nonce/account/chain and saved operation before
recovering pending, missing, changed or mismatched receipts. Close/refresh does
not cancel a transaction. Recovery checks the same hash, never sends it again.
Check the [nonce-queue procedure](BROWSER_WALLET.md#queued-or-changed-transaction-numbers)
before any separately authorized reconciliation; do not fill gaps or reset state.
A confirmed approval is not Entry execution. A confirmed Entry remains effective
when the UI read fails. Mask stale amounts and disable conflicting actions; only
the target NFT's confirmed LP/tier change may update its artwork.

The known local nonce 35 incident retains its separate
[reconciliation evidence](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/browser-wallet/local-mint-reconciliation/RECONCILIATION.md);
it is not a general authorization to clean pending state. Local two-wallet manual
acceptance is [recorded](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/local-wallet-concurrency/MANUAL_ACCEPTANCE.md).
The 10/25/100-user campaign is deferred, not passed or implicitly scheduled.

## Concurrent read and preparation services

Follow [bounded workers and cleanup](CONCURRENT_SERVICES.md) and
[public ingress](API_INGRESS.md) for exact flags, limits and start/stop procedures.
Services are read-only or prepare unsigned transactions; they hold no wallet key.
Busy429/503 responses permit finite read backoff, not another financial intent.
A failed cleanup quarantines its worker slot: drain ingress, stop the reviewed
process group, preserve evidence, correct the cause and verify fresh state before
reopening. Never raise budgets or return stale financial data to hide failure.
One-host browser/demo locks do not establish production wallet authorization or
100-user capacity; actual Linux/provider/monitoring qualification remains open.

## Holder payout currencies

Royalties are claimed in their original currencies under settlement4; WETH
remains WETH. LP holder rewards retain their separate approved ETH-conversion
path. [Royalty settlement](ROYALTY_SETTLEMENT.md), [LP settlement](LP_ETH_SETTLEMENT.md).
Never sum raw currencies or call a missing price zero. A source token claim uses
no price feed; optional USD display and LP conversions have separate requirements.

## Convert LP holder fees to ETH

The [current maximum-state rehearsal](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/lp-claims-maximum-20261120/REVIEW.md)
checks same-NFT conversion and current-owner claims with1,000 activated NFTs,
main+residual and65 royalty currencies. Keep conversion24M/full25% and claim12M
qualification/full20%; no default changes. Sixteen conversions fit the tested
state;32 need24,958,173 padded and refuse. Eight unsettled LP-ETH claims fit;
16 need13,656,959 padded and refuse. These are examples, never fixed safe sizes.

For conversion, prepare a fresh sorted subset and retain its remainder; do not
replace a refused review with a higher gas allowance. For claims, review only
`next_batch`, confirm it, refresh actual balances and replan remaining entries.
A failed selected royalty balance read must not be guessed as zero: choose a
fresh healthy subset, retain the failed currency and retry after recovery.
Transfers carry unpaid/converted rights to the current owner. Raw ZZZ recovery
is explicit; normal LP settlement remains ETH and royalties stay original-currency.
The claim planner reuses exact runtime proofs only within one canonical request;
its mutable/final checks,25-second and RPC bounds are unchanged. Source publication
is not a running-service or website update. Full production API admission and
actual route/fee/provider acceptance remain separate from the fixture proof.

Before sealing, bind the reviewed LP converter and any explicitly used wrapper;
qualify actual typed routes, independent feeds, recipient behavior and keeper gas.
Default conversion loss is 1%, governance maximum 10%, gas separate. Follow the
[operator procedure](LP_ETH_SETTLEMENT.md#operator-procedure) and
[bounded scheduling](LP_ETH_SETTLEMENT.md#keeper-configuration-and-scheduling)
for stop/reopen, route rotation, source claims and pending-intent recovery.
Existing sealed deployments/journals cannot acquire new bindings through a config
edit. Service changes need separate rollout authorization.

<a id="capacity-decision-and-manual-acceptance---2026-10-20"></a>
<a id="queued-wallet-transaction-recovery"></a>
<a id="real-local-api-rehearsal-and-complete-wallet-totals"></a>
<a id="collection-data-operations---2026-10-23"></a>

[Confirmed collection reads](COLLECTION_READS.md) and
[current-holdings totals](EARNINGS_HISTORY.md#current-holdings-totals) require
complete same-block inventory/chunks and authentic history. Retain nulls on missing
prices/history. No local manual acceptance or sample reward funds qualify the
current production integration.

## Fixed boundaries

| Desired future change | Current boundary |
| --- | --- |
| Enable/disable ETH or fixed ZZZ; reviewed routes, prices, pool parameters, operators | Governed configuration after sealing, within code constraints; immediate authorization, no delay. |
| Future mint price/recipient, entry minima, gas/idle/display policy | Governed through ProtocolPolicy within bounds. [Future settings](#future-operating-settings) explain inputs. For a live sale, match helper terms, proofs and SeaDrop settings before resuming. Existing payments and rights stay unchanged. |
| Supply/rarity quotas, final traits/art root,80/10/5/5, requested5% royalty rate/weights | No ordinary post-seal setter; protected rights/identity remain. |
| Historical mint2 randomness provider/lane/subscription/payment | Planned ProtocolPolicy rotation requires every draw finalized. No provider or draw exists on V12. |
| Canonical artwork base, module/helper implementations, core strategy/adapter identity | Fixed after sealing. Bounded policy/geometry changes are not a replacement algorithm or arbitrary proxy upgrade. |
| Future activation/growth minima | ProtocolPolicy allows reviewed USD18 minima>=1USD, growth<=activation; defaults100/5USD. Stronger pool minima and marginal LP floors remain. A smaller minimum changes future participation economics; no deployment/test action is implied. |
| Exceed normal10% loss ceilings or lower hybrid main below60% | No ordinary configurable path. Defaults3%/1%/3%; main floor6000–9999bps or single mode. Separate paused-governance emergency manifests may explicitly bypass selected financial checks; they are not a way to raise normal caps and can lose nearly all principal. |
| Holder withdrawal during normal operation, reroll rarity, overwrite owners/reward balances, sweep liabilities | Not supported. Governance terminal collective return is a separate irreversible procedure, not a holder-facing withdrawal or custody sweep. |
| Add arbitrary pair conversion, hooks, chains, cross-chain canonical replacement or post-halt recovery | Not made functional just by adding an address. Complete missing design, source support, independent review and rehearsals before relying on it. |

Future changes must preserve this distinction: what can be configured now, what requires new compatible code, what has actually been qualified, and what cannot be recovered. Do not describe a possible new deployment as a repair guaranteed to work with every already sealed predecessor.

## Reviewing an old audit recommendation before operating

Start with the [current reconciliation](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/full-history-reconciliation-20261104/REVIEW.md)
and [sole Todo](../TODO.md), then the exact current procedure/profile and deployed
runtime. Old wording such as “current”, “complete”, outside-only,15minutes,
creator inbox, bridge or custody recipient describes that old revision. It does
not authorize a current call or restore a removed feature. A past local incident
permission does not authorize another pending-record reset.

Read-only commands from the repository root verify the single Todo and its summary counts
and the selected static-review gate:

```bash
python scripts/sync-project-todo.py --check
python -m unittest tests_python.test_bitmap_static_review tests_python.test_slither_current_default
python scripts/check-slither-review.py /path/to/captured/slither-output.json
```

The source-current default is `evidence/bitmap-static-20261203/static-review.json`
for the bitmap/payload7 build. Its604 alerts are all retained:40 freshly reviewed
contexts and564 exact-description/referenced-source reuses. False positives and
accepted risks are explained, not removed. The frozen F6 default remains available
only through an explicit `--review` and rejects current bitmap sources.

The last input must be actual complete successful analyzer JSON for the reviewed
source, or the complete four-field detector projection from that capture. The
published `evidence/bitmap-static-20261203/static-input.json.gz` must first be
decompressed to a NEW private `.json` file; keep its recorded source/hash scope.
Never substitute the review itself or a hand-written clean report. This input
is not reviewHash, a transaction or a simulation. Source/toolchain or
unreviewed detector drift must fail; do not edit historical evidence to make it
pass. [Development](DEVELOPMENT.md) explains a fresh analyzer run when justified.
The three new bitmap checks and two affected current-default checks are
development/admission checks, not a rescan
or holder-action rehearsal. No operator call, input unit, permission, economic
right or32M/full20% profile changes. These checks need no wallet, gas, pause or
service restart. They neither upgrade
old deployments/services nor close external qualification. No reverse transaction
is needed; restore a mistaken documentation/default change through reviewed Git,
preserving its evidence. Never change a running journal to match a report label.

<a id="callable-contract-reference"></a>

## Callable contract reference: reads, writes, inputs and outputs

Use the [short operator tables](#operator-call-tables) for quick calls and the
[source-bound reference](CONTRACT_FUNCTIONS.md) for exact outputs, full permission
and input/value explanations. Reads may revert; writes require a confirmed receipt
and state check. A simulated return is not a transaction result. Inputs, transaction
value and network gas are separate. ABI visibility never grants operator authority.

## Inspect consolidated findings and historical evidence

Use [current findings](../TODO.md#open-findings) to distinguish code corrections,
retained policy and actual release qualification. `python scripts/check-focused-evidence.py`
only checks its pinned historical records and exact method identities. A weaker
claim-only evidence tier stays weaker. It runs no test, RPC, compiler or wallet
action, and neither generates an operation `reviewHash` nor approves sealing.
Use the applicable current preparation procedure for actual function inputs.

## Prepare typed unsigned manual LP operations

For an Active bucket and direct empty-code governance wallet, use the
[B/C/D preparation procedure](MANUAL_LP_PREPARATION.md). Contract wallets and
delegated EOAs are explicitly unsupported by this tool: use their separately
reviewed execution envelope. Do not change protocol governance merely to use
this utility. The contracts retain their existing governance permissions.


| Selection | Contract call | Explicit floor | Purpose |
| --- | --- | --- | --- |
| B | `Migration.consolidateResidual(request,false)` | Added main liquidity | Guarded existing-main reinvestment |
| C | `Migration.consolidateResidual(request,true)` | Added main liquidity | Forced existing-main reinvestment |
| D | `Migration.emergencyRebalance(request)` | New position liquidity | Forced full LP replacement |

Run `scripts/prepare-manual-lp.py --fixed-artwork-source /review/NEW-PoPL` with reviewed `--read-config`, `--policy`,
`--selection` and a NEW `--output`. The read-only tool supplies the exact custody
and review hashes, ordered inputs and unsigned calldata after authenticated
snapshots, complete simulations and separate gas review. You explicitly choose
floors, ticks, swap and retained safeguards; failed guarded work never switches
to force. Healthy market motion is re-simulated, not silently re-priced by
changing your inputs. Custody/settings changes require a new preparation.

The preparer rechecks the exact simulated block after its last head read,
including when a newer head appears. `final_anchor_changed` means discard
that candidate and prepare again from current canonical state; do not extend
its expiry or edit the saved artifact. Healthy head advancement can pass.
These separate reads are not an atomic guarantee against later reorgs or
market changes; repeat exact validation through the authorized wallet.

No key, nonce, signer or pending journal is accessed. Output is a review candidate,
not production approval or a submission instruction; verify the current network,
governance, target, expiry and exact inputs before any authorized wallet action.
After submitting elsewhere, recover that hash/receipt before preparing a repeat.
Both operations leave the protocol paused; verify the intended main/residual and
accounting state, then governance may unpause ordinary work deliberately.
Parked-state recovery requires the [explicit schema2 D selection](MANUAL_LP_PREPARATION.md#parked-emergency-recovery-explicit-schema2),
with its own current-pool custody and bypass disclosure. The [actual local
rehearsal](#local-manual-recovery-rehearsal) covers that path; other actions retain
their separate pause/lifecycle procedures.

## Prepare and check an offline reviewHash

The [local helper](../scripts/prepare-operator-review.py) now generates a
reproducible review reference and **ordered explorer inputs**. It is not a live
state reader, fee/range planner, simulation service, signer, raw calldata builder
or Safe transaction JSON. It creates no network transaction and never loads a
private key. `ready_for_submission` and all live qualification flags stayfalse.

**V12.** Use the exact assembled capsule and put the profile option before
each subcommand. Obtain fresh `profile`, `reference_sha256` and
`source_snapshot_sha256` values. Use the request fields below. The profile is
`guarded-fixed-artwork-20261214/mint3/Policy2/canonicalV12/management1`. Supply
`chain.id` as `"4663"` and the real distinct governance and controller.
Only an AccessController call targets the controller itself. Fixed external
dependencies cannot substitute for these identities.

~~~sh
python scripts/prepare-operator-review.py --fixed-artwork-source /review/NEW-PoPL profile --output /review/NEW-v12-profile.json
python scripts/prepare-operator-review.py --fixed-artwork-source /review/NEW-PoPL prepare /review/v12-request.json --output /review/NEW-v12-review.json
python scripts/prepare-operator-review.py --fixed-artwork-source /review/NEW-PoPL check /review/NEW-v12-review.json --output /review/NEW-v12-check.json
~~~

For `ZZZPortfolioPolicy` and `setMode(bytes32,bool,bytes32)` the named
arguments are `{"pool":"<reviewed pool ID>","next":false,"reviewed":"$REVIEW_HASH"}`.
Replace the pool placeholder with its actual lowercase bytes32 ID. The
V12 catalogue covers 80 management and bootstrap layouts. Hashless calls
only produce an audit record. `ZZZSeaDropMint.configure` requires the
[separate Merkle commitment](OPENSEA_MINT.md#prepare-the-plan-and-proofs-offline).
A valid record alone proves neither live authority nor executable inputs.

The profile flag is required. All 80 management and bootstrap layouts
are reconstructed from the guarded ABI and checked against the reviewed
catalogue. Copy all three profile fields anew, including the profile string
in older illustrative templates. Regenerate the operation hash for the
confirmed chain snapshot. Never reuse an earlier review.

Start from a deliberately non-submittable example: [mode off](../config/operator-review.mode.example.json),
[close residual](../config/operator-review.residual-close.example.json) or
[emergency consolidation](../config/operator-review.emergency.example.json).
Replace every placeholder using the actual reviewed deployment and current
`profile` output. The examples contain no valid deployment addresses or chosen
execution minimums; they are rejected until completed. Runtime hashes and
contract custody/portfolio fingerprints use their documented Ethereum hashing,
not this helper's SHA256 review convention.

Each output path must be **new**. Files are written as UTF-8; existing files are
never overwritten. Avoid a shell redirection whose encoding may vary. On failed
write, retain evidence and do not use a partial artifact. Validation/source
refusal creates no output. A successful `check` proves only local consistency,
not authority, current chain state, freshness, execution quality or simulation.

Prepare the request as a strict JSON object with exactly these fields:

| Field | Required value and where it comes from |
| --- | --- |
| `schema` | JSON integer1. |
| `profile`, `reference_sha256`, `source_snapshot_sha256` | Copy exact values from `profile` for the reviewed local release. It checks local source/dependency/build pins; this does not authenticate a downloaded release or deployed address. |
| `chain` | Object: `id` (decimal string), `controller`, `governance`, `target` (lowercase nonzero addresses), `target_runtime_keccak256` (lowercase nonzero32-byte0x hash). Read/verify from the real deployment independently; these supplied values are not verified by this offline tool. |
| `snapshot` | Object: `block_number` and `timestamp` as decimal strings, `block_hash` as lowercase nonzero32-byte0x hash. Supply one actual confirmed snapshot; the tool does not determine finality or current age. |
| `contract` | Exact source name, e.g. `ZZZPortfolioPolicy` or `ZZZMigration`. |
| `signature` | Exact full canonical signature, not only its name. For example `setMode(bytes32,bool,bytes32)`. Overloads/tuples use the complete ABI signature in the callable reference. |
| `arguments` | Object with every named input and no extra fields. A struct is another named object. Use **decimal strings for every ABI integer**, JSONtrue/false for bools, canonical lowercase hex for addresses/bytes and source names/order from the reference. No approximate USD numbers or scientific notation. |
| `review_notes_sha256` |64 lowercase hex characters without0x, hashing the retained human review record. Keep the record separately. No secret, password, endpoint or arbitrary narrative belongs in this field. |
| `evidence_sha256` |1–16 unique64-character lowercase SHA256 digests without0x for the retained reads/simulation/supporting evidence. Supplying a digest does not prove its content or quality. |

For a mode change the `arguments` object has `pool`, `next`, `reviewed`; set the
last field to the literal string **`$REVIEW_HASH`**. For residual close it has
one `r` object with every ParkingRequest field. Emergency uses one `request`
object with every EmergencyRebalance field. Copy actual ABI labels, not a guessed
`request` name for every struct. All exact `bytes32` fields called `reviewHash`
or `reviewed` use that marker. Never use it for the independently read
`portfolioHash`, `custodyHash`, a runtime hash or a pool ID.

The helper replaces markers only in the ordered explorer output; the retained
manifest still contains them, avoiding a self-referential hash. Its convention is
SHA256 of ASCII domain `ZZZ_POPL_OPERATOR_FIXED_ARTWORK_V12_REVIEW_V1` for V12 or `ZZZ_POPL_OPERATOR_REVIEW_V1` for legacy, followed by LF, then canonical
ASCII JSON with sorted keys, comma/colon separators and no floats/trailing LF.
The result is `0x` plus64hex digits. **The contract does not mandate this scheme**:
it checks a nonzero provenance value and records it, not the review preimage.
This is not the transaction hash or a contract-produced custody fingerprint.

Review `explorer.argument_order`, recursively ordered `explorer.arguments` and
the actual catalog access description, then perform the separate complete live
simulation/authority/deployment checks. An ABI-visible fixed-module/callback
function is still not human-callable. Do not import this artifact as a ready Safe
transaction or send it to a public wallet API. Any source/catalog/argument/evidence
change requires a new artifact. Never update pins blindly merely to make it pass.

The helper has strict size/depth/array/byte limits, so it is not intended to
prepare an arbitrarily large handoff batch. Split only along actual contract
cursor/batch rules. It checks Solidity types and precision, **not** contextual
limits such as same-value mode, minimum receipts, tick spacing, supported route,
actual owner, sufficient balances, deadline freshness or lifecycle readiness.

Use a private local directory for operation records, evidence, receipt and final
state verification; never commit keys, credentialed endpoints or journal state.
Publishing a review hash does not attest the keeper host or eliminate governance
trust. No particular operator wallet type, extra person or timelock is required.

<a id="manual-write-input-catalog"></a>

## Short call catalog

The former partial write catalog is consolidated into the [complete operator
call tables](#operator-call-tables) below: exact inputs, examples and brief
explanations for every current ABI function. Named tuple fields are expanded
there. The task procedures above retain their permission, sequencing, verification,
stop/restart and irreversible boundaries; the table is an index, not a bypass.

## Future operating settings

The selected V12 graph uses **ProtocolPolicy2** and PortfolioPolicy2.
Historical mint2 uses ProtocolPolicy1. [Earlier settings and defaults](ADAPTABLE_POLICY.md)
must be read with the [V12 changes](../profiles/fixed-artwork/FUNCTIONS.md).
The module address is fixed after seal; bounded values remain configurable.
Use the governance wallet (bootstrap before sealing), confirmed state, matching
ABI/runtime pins, meaningful nonzero reviewHash and exact unsigned simulation.
Configuration is blocked during preparation/canonical locks, including an
unsealed importer. Configure the successor **before** prepareImport.

| Target and function | Ordered inputs / units | Verify and recovery |
| --- | --- | --- |
| Access.bindProtocolPolicy | Implementation address with matching controller. Require version 2 for V12. | Bootstrap only, once before consumers and seal. Verify ProtocolPolicyBound and getter. A wrong binding needs fresh deployment. |
| ProtocolPolicy.setEntryPolicy | uint128 activationUSD, uint128 growthUSD, uint16 maxIdleBps, bytes32 reviewHash | Minima USD18, each>=10^18, growth<=activation; idle0–4000bps. Default100/5USD and500bps. Verify tuple/revision/EntryPolicyConfigured. Restore reviewed values with a new revision; old reviews stay stale. Stronger pool minimum and captured marginal LP floors remain. |
| ProtocolPolicy.setMaintenancePolicy | uint16 maxIdleBps, bytes32 reviewHash |0–4000bps, default500. Verify MaintenancePolicyConfigured/fingerprint. Relevant confirmation samples restart; does not transfer or reinvest idle itself. |
| ProtocolPolicy.setGasPolicy | uint32 payoutGas, uint32 sourceCallGas, uint32 royaltySyncGas, bytes32 reviewHash | Each100000–1000000; defaults180000/500000/1000000. Verify GasPolicyConfigured/tuple and lean getters. Simulate actual owner/currency/provider and total transaction gas; reduce batch size if needed. No automatic widening and no change to earned backing. |
| ProtocolPolicy.setMintPrice | uint128 price, bytes32 reviewHash | Positive native wei, default 50000000000000000. Verify MintPriceConfigured, Vault.mintPrice and fresh mint fingerprint. For future paid OpenSea stages reconcile the [entire sale](#configure-and-recover-the-original-v12-sale) before resuming. |
| ProtocolPolicy.proposeMintRecipient | address candidate, bytes32 reviewHash | Candidate must be valid external payee, not accounting/custody module. Zero cancels. Verify pendingRecipient/revision/event. Proposal invalidates older mint reviews but moves no funds. |
| ProtocolPolicy.acceptMintRecipient | No inputs; candidate itself sends | Verify MintRecipientAccepted/current recipient/pending zero. No governance rights granted. To reverse, propose/accept a later payee; never rewrite past payments. |
| ProtocolPolicy.setEvolutionThresholds | uint128 enhancedUSD, uint128 singularityUSD, bytes32 reviewHash | USD18, 0<enhanced<singularity; defaults1000e18/10000e18. Verify metadata tuple and ERC4906 batch event; market caches may refresh later. Restore reviewed thresholds with new revision; no economic-right changes. |
| ProtocolPolicy.configureRandomness | address coordinator, bytes32 expectedCodeHash, bytes32 keyHash, uint256 subscriptionId, uint16 confirmations, uint32 callbackGas, bool nativePayment, bytes32 reviewHash | Initial setup only before seal and before importing, code/key/sub nonzero; provider runtime must match;3–200confirmations and200000–10000000callback gas. Qualify consumer/funding/provider proof/upgrade risk; verify configured tuple, generation0 and RandomnessConfigured. No invented live provider. |
| ProtocolPolicy.rotateRandomness | Same8 ordered inputs as configureRandomness | Post-seal planned rotation only; all draws finalized, principal activity not terminal. Stop minting, drain original requests, verify nextToFinalize=mintedCount+1, qualify/fund new subscription, simulate, execute, inspect generation/revision; then fresh request rehearsal and intentional mint resume. Failed original provider must recover before rotation; no reroll workaround. |
| ProtocolPolicy.setRandomnessRequestSettings | uint16 confirmations, uint32 callbackGas, bytes32 reviewHash | Configured provider, future requests only. Verify RandomnessSettingsConfigured and policy revision. Existing request payload/callback words remain unchanged. |
| PortfolioPolicy.configureMainAllocation | bytes32 pool, uint16 next, bytes32 reviewed |6000–9999bps, default6000. Verify minimumMainBps(pool), maximumResidualBps(pool), geometry/control revision and MainAllocationConfigured. Use setMode(false) for a one-position100% main. Pending geometry applies at the next guarded adjustment; existing residual remains accounted. |
| PortfolioPolicy.configureResidualGap | bytes32 pool, uint24 next, bytes32 reviewed | Positive number of full tick-spacings, default1; mathematical TickMath bound plus actual side feasibility. Verify ResidualGapConfigured/gap getter. Excessive gaps can block placement; lower deliberately or disable mode, never discard a live residual. |
| Buyback.setMaximumTradeUSD | uint256 limit, bytes32 reviewHash | Positive, <=uint128.max USD18, >=operatingTradeUSD. Verify event/current maximum. setOperatingTradeUSD(0) stops buys; lower operating first when lowering maximum. Fixed reserve ownership and ZZZ remain. |

Read all tuple fields with ProtocolPolicy.entryPolicy/maintenancePolicy/gasPolicy/
salePolicy/metadataPolicy. **The three randomness rows above and `vrfPolicy`
apply only to mint2.** On V12 the mint fingerprint binds the sale policy.
Entry and maintenance have separate fingerprints. Cosmetic, gas and sale
changes do not reset unrelated LP evidence. A reviewHash records provenance
and grants no execution rights.

Only in an unbound local fixture, `Vault.mintDormant(expectedMintPolicy)`
uses the current price and `Vault.mintPolicyFingerprint()`. A bound V12
sale uses the [OpenSea checkout](#resume-unsigned-opensea-checkout-qualification).
Direct Entry3/review-policy2 calls `executeReviewed(request,maximumLossBps,expectedContributionPolicy)`
using ProtocolPolicy.entryFingerprint. Stale reviews or mid-call policy changes
revert atomically. No local/public signer extension is included. Old Anvil selectors,
services, transaction hashes and recovery codecs remain historical and unchanged.

For a manual main width beyond±25/50, use the existing **complete**
PoolRegistry.configureNative tuple and preserve unrelated fields. rangeBps is the
human-price half-width, strictly<10000, with trigger/deviation below it, positive
aligned geometry and actual TickMath/execution feasibility. Width must exceed
100bps under the coupled admission rules. The old optional automatic two-width
policy remains distinct. Changed geometry applies only on the next guarded full
adjustment; it does not immediately remove LP or waive cooldown/confirmation.

On-chain policy changes need no service restart only for a **matching** source9
worker that reads them dynamically. Adopting direct Entry3/accounting7/schema17/new runtime pins
requires separate reviewed installation/configuration and controlled restart;
editing this manual does not authorize one. Preserve pending hashes/journals and
reconcile nonce/receipts/spend before any operating change. Requalify gas/load,
minimum economics, wallet review and provider behavior after material tuning.

Fixed after seal: core/helper implementations, ETH/fixed-ZZZ identities, supply/
quotas/final traits/art root,80/10/5/5, royalty weights/5% request, exact shares/
backing/current-owner rights, terminal holder return, no external custody sweep/
bridge and normal10% loss ceilings. These are not operational knobs.


## Read this before using the call tables

Use the exact verified deployment, chain, ABI and caller. No production address is
configured here. Examples are input templates, not executed transactions. In an
explorer select **Read** or **Write Contract**, the named contract and matching
overload; fill its ordered fields. A Safe must submit as the Safe. Module/callback
rows cannot be called from your wallet. Follow the linked operation's guards.

### Resolve IDs, hashes and amounts

| Input symbol | Expected source | Example read / preparation | Meaning |
| --- | --- | --- | --- |
| `NFT_ID` | Actual canonical NFT ID | `NFT.tokenAtOrdinal(1)` | Full hashed NFT identifier |
| `POOL_ID` | Admitted contribution destination | `PoolRegistry.contributionPool()` | PoolKey hash; no address |
| `BUCKET_ID` | Existing NFT/pool bucket | `Vault.nftBucket(NFT_ID)` or `Vault.poolBucket(POOL_ID)` | Shared custody account identifier |
| `EXPECTED_CONTRIBUTION_POLICY` | Current scoped entry policy | `ProtocolPolicy.entryFingerprint()` | Contribution policy; not reviewHash |
| `EXPECTED_MINT_POLICY` | Unbound direct-mint fixture only | `Vault.mintPolicyFingerprint()` | Direct mint policy fingerprint |
| `CUSTODY_HASH` | Current emergency custody | `Migration.emergencyCustodyHash(BUCKET_ID)` | Exact emergency snapshot identity |
| `LP_TOKEN_ID` | Actual main PositionManager NFT ID | Read `Vault.group(BUCKET_ID)`; use `lpTokenId` | Physical LP; not PoPL NFT |
| `PORTFOLIO_HASH` | Current registered physical positions | `LiquidityManager.portfolioFingerprint(LP_TOKEN_ID)` | Includes current physical liquidity |
| `CURRENT_NONCE`, `CUSTODY_EPOCH` | Current parking/recovery state | `Migration.parkingNonce(BUCKET_ID)`; `Migration.custodyEpoch(BUCKET_ID)` | Reject stale operation replay |
| `REVIEW_HASH` | Your saved reviewed manifest | [Offline review procedure](#prepare-and-check-an-offline-reviewhash) | Fingerprint; never authorization proof |
| `MINT_PRICE_WEI` | Current sale terms | `Vault.mintPrice()` | Exact native mint payment |
| `UNIX_DEADLINE` | Fresh chain time and operation rules | Reviewed timestamp through allowed limit | Seconds; not an expired example |
| `*_ADDRESS`, `*_CODE_HASH` | Exact reviewed deployment/runtime inventory | [Address and runtime inventory](DEPLOYMENT_ADDRESSES.md) | Never ticker-based guesses |
| `*_USD` | USD18 integer amount | `$100 = 100000000000000000000` | Dollar value; not token units |
| `*_WEI` | Exact native ETH units | `0.05 ETH = 50000000000000000` | Native amount; gas separate |
| `RAW_UNITS` | Actual source-token decimals | `1 token = 10^actualDecimals` | No assumed stablecoin peg |
| `MINIMUM_LIQUIDITY`, ticks, minima | Reviewed simulation/physical placement | [Contribution preparation](ACTIVATION_PREPARATION.md), [emergency review](EMERGENCY_REBALANCE.md) | Not USD or guessed liquidity |

Other uppercase labels identify that operation's corresponding input; obtain them
from its linked procedure/current snapshot. They are not optional defaults. Primary
and secondary feeds must have distinct reviewed identities and independent
upstreams; replacing both with one feed is invalid. Capture review fingerprints
again after a relevant setting changes, including restore-to-old-value changes.

### Wallet flows and external token approvals

The external fixed ZZZ ERC20 is not one of the39PoPL contract ABIs. Its approval
calls are separate from NFT approvals:

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `ZZZ.allowance` | Current owner, selected spender | `allowance(OWNER_ADDRESS, ENTRY_ADDRESS)` | Read current token allowance |
| `ZZZ.approve` | Exact reviewed spender/amount | `approve(ENTRY_ADDRESS, EXACT_ZZZ_RAW_UNITS)` | Approve exact contribution only |
| `ZZZ.approve` | Confirmed stale allowance, spender | `approve(ENTRY_ADDRESS, 0)` | Revoke unused token allowance |

The spender above is for the reviewed Entry flow. Direct Vault funding uses its
own exact reviewed spender; never substitute one arbitrarily. ETH needs no ERC20
approval. Reprepare after an approval confirms. `NFT.approve/setApprovalForAll`
permits NFT transfers, not contribution spending. Do not use unlimited approvals.
Entry `increase=false` activates; `increase=true` grows existing LP. Its example
below shows native ETH; fixed-ZZZ input uses its exact token address and
transaction value0. Artwork and shares change only after confirmed actual LP.

The generated base tables retain their original ABI profile. For the selected
V12 overlay, use [the complete V12 call sheet](V12_CALLS.md) and [the changed signatures](../profiles/fixed-artwork/FUNCTIONS.md).
Skip every randomness, provider and ordered-reveal operation from mint2.

<!-- BEGIN GENERATED OPERATOR CALLS -->

## Operator call tables

Source-bound coverage: **968 functions, 40 constructors and 13 ETH receivers**. Every overload has its own row. Internal Solidity functions are not external entrypoints.

Four columns only; explanations contain at most five words. Click a function for outputs, full caller restrictions and safety conditions. These are **unresolved input templates**, not simulated or approved transactions. Replace ALL uppercase symbols from the reviewed deployment/current snapshot. Never paste a symbol, guessed address, stale hash or illustrative setting into a wallet.

Resolve [IDs, hashes and units](#resolve-ids-hashes-and-amounts) first; see [wallet/token approvals](#wallet-flows-and-external-token-approvals) for exact funding and transaction value.

**Caller keys:** `G` governance after seal/bootstrap before seal; `B` bootstrap only; `K` keeper-authorized wallet; `H` NFT owner/approved NFT transfer caller as specified; `P` permissionless; `N` exact nominated recipient/provider; `M` fixed module/parent only; `C` authenticated callback only; `D` deployment only; `R` read, possibly guarded. These keys do not replace the linked exact permission. Governance is not automatically keeper-authorized. Guardian may pause, never unpause.

**Input format:** examples show function(arguments), not transaction calldata. Tuple/array brackets preserve ABI order; addresses and decimal integers are quoted for JSON precision. Quoted uppercase names are unresolved replacements, not literal values; replace boolean placeholders with true/false. Enter separate arguments/expanded tuple fields in the explorer or reviewed ABI tool. A tuple/array is ONE top-level argument. Use exact integer strings, never floats. Transaction value/gas are separate. Buyers use the reviewed SeaDrop V1 flow; NFT mintSeaDrop and the Vault mintDormant module branch accept zero native value. The unbound direct-mint fixture is not the production path. These tables do not establish OpenSea onboarding. Pure unsupported setters are listed as reads and always revert.

**Order:** read identities/state → capture current inputs → review → simulate exact caller/value/calldata → sign if authorized → verify receipt/state. Failed/reverted/unresolved operations need receipt reconciliation; do not guess success, resend, reset journals or restart services from this table.

### Table navigation

- [Safety, governance and permissions](#calls-safety)
- [Daily LP management](#calls-liquidity)
- [Pools, ranges, execution and prices](#calls-policy)
- [LP rewards, royalties and claims](#calls-revenue)
- [Primary mint and sale stages](#calls-mint)
- [Parking, holder return and canonical replacement](#calls-recovery)
- [NFTs, contributions and metadata](#calls-holders)
- [Bound modules, helpers and factories](#calls-internals)
- [Expanded tuple examples](#expanded-tuple-examples)
- [Deployment constructors](#deployment-constructors)
- [ETH receive hooks](#eth-receive-hooks)

<a id="calls-safety"></a>

### Safety, governance and permissions

<a id="zzzaccesscontroller"></a>

#### AccessController

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `G` [AccessController.setPaused](CONTRACT_FUNCTIONS.md#zzzaccesscontroller) | `state: bool` | `setPaused(true)` | Pause or resume ordinary operations |
| `G` [AccessController.setKeeper](CONTRACT_FUNCTIONS.md#zzzaccesscontroller) | `who: address`<br>`enabled: bool` | `setKeeper(KEEPER_ADDRESS, true)` | Grant or revoke keeper |
| `G` [AccessController.setGuardian](CONTRACT_FUNCTIONS.md#zzzaccesscontroller) | `who: address`<br>`enabled: bool` | `setGuardian(GUARDIAN_ADDRESS, true)` | Grant or revoke guardian |
| `G` [AccessController.proposeGovernance](CONTRACT_FUNCTIONS.md#zzzaccesscontroller) | `candidate: address` | `proposeGovernance(CANDIDATE_ADDRESS)` | Propose next governance wallet |
| `N` [AccessController.acceptGovernance](CONTRACT_FUNCTIONS.md#zzzaccesscontroller) | None | `acceptGovernance()` | Accept governance authority |
| `G` [AccessController.startPreparation](CONTRACT_FUNCTIONS.md#zzzaccesscontroller) | `notice` [ZZZAccessController.PreparationNotice](#input-zzzaccesscontroller-preparationnotice) | `startPreparation(["DESTINATION_CHAIN", "SUCCESSOR_CONTROLLER_ADDRESS", "DEPLOYMENT_COMMITMENT", "REVIEW_HASH"])` | Announce reviewed canonical replacement |
| `G` [AccessController.cancelPreparation](CONTRACT_FUNCTIONS.md#zzzaccesscontroller) | `noticeHash: bytes32` | `cancelPreparation(NOTICE_HASH)` | Cancel replacement preparation |
| `B` [AccessController.bindProtocolPolicy](CONTRACT_FUNCTIONS.md#zzzaccesscontroller) | `implementation: address` | `bindProtocolPolicy(IMPLEMENTATION_ADDRESS)` | Bind operating policy once |
| `B` [AccessController.bind](CONTRACT_FUNCTIONS.md#zzzaccesscontroller) | `id: bytes32`<br>`implementation: address` | `bind(MODULE_ID, IMPLEMENTATION_ADDRESS)` | Bind protocol module |
| `B` [AccessController.seal](CONTRACT_FUNCTIONS.md#zzzaccesscontroller) | None | `seal()` | Seal immutable protocol bindings |

<details>
<summary>Read functions and constants (25)</summary>

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `R` [AccessController.GOVERNANCE_VERSION](CONTRACT_FUNCTIONS.md#zzzaccesscontroller) | None | `GOVERNANCE_VERSION()` | Read governance version |
| `R` [AccessController.activationAssetsFactory](CONTRACT_FUNCTIONS.md#zzzaccesscontroller) | None | `activationAssetsFactory()` | Read activation assets factory |
| `R` [AccessController.bootstrap](CONTRACT_FUNCTIONS.md#zzzaccesscontroller) | None | `bootstrap()` | Read bootstrap |
| `R` [AccessController.canConfigure](CONTRACT_FUNCTIONS.md#zzzaccesscontroller) | `account: address` | `canConfigure(ACCOUNT_ADDRESS)` | Read can configure |
| `R` [AccessController.canonicalHandoff](CONTRACT_FUNCTIONS.md#zzzaccesscontroller) | None | `canonicalHandoff()` | Read canonical handoff |
| `R` [AccessController.canonicalSettling](CONTRACT_FUNCTIONS.md#zzzaccesscontroller) | None | `canonicalSettling()` | Read canonical settling |
| `R` [AccessController.canonicalState](CONTRACT_FUNCTIONS.md#zzzaccesscontroller) | None | `canonicalState()` | Read canonical state |
| `R` [AccessController.governance](CONTRACT_FUNCTIONS.md#zzzaccesscontroller) | None | `governance()` | Read governance |
| `R` [AccessController.guardians](CONTRACT_FUNCTIONS.md#zzzaccesscontroller) | `input0: address` | `guardians(TARGET_ADDRESS)` | Read guardians |
| `R` [AccessController.isSealed](CONTRACT_FUNCTIONS.md#zzzaccesscontroller) | None | `isSealed()` | Read is sealed |
| `R` [AccessController.keeperAuthorized](CONTRACT_FUNCTIONS.md#zzzaccesscontroller) | `caller: address` | `keeperAuthorized(CALLER_ADDRESS)` | Read keeper authorized |
| `R` [AccessController.keepers](CONTRACT_FUNCTIONS.md#zzzaccesscontroller) | `input0: address` | `keepers(TARGET_ADDRESS)` | Read keepers |
| `R` [AccessController.lpExitStarted](CONTRACT_FUNCTIONS.md#zzzaccesscontroller) | None | `lpExitStarted()` | Read lp exit started |
| `R` [AccessController.module](CONTRACT_FUNCTIONS.md#zzzaccesscontroller) | `input0: bytes32` | `module(MODULE_ID)` | Read module |
| `R` [AccessController.moduleAuthorized](CONTRACT_FUNCTIONS.md#zzzaccesscontroller) | `id: bytes32`<br>`caller: address` | `moduleAuthorized(MODULE_ID, CALLER_ADDRESS)` | Read module authorized |
| `R` [AccessController.paused](CONTRACT_FUNCTIONS.md#zzzaccesscontroller) | None | `paused()` | Read paused |
| `R` [AccessController.pendingGovernance](CONTRACT_FUNCTIONS.md#zzzaccesscontroller) | None | `pendingGovernance()` | Read pending governance |
| `R` [AccessController.preparationActive](CONTRACT_FUNCTIONS.md#zzzaccesscontroller) | None | `preparationActive()` | Read preparation active |
| `R` [AccessController.preparationHash](CONTRACT_FUNCTIONS.md#zzzaccesscontroller) | None | `preparationHash()` | Read preparation hash |
| `R` [AccessController.preparationNonce](CONTRACT_FUNCTIONS.md#zzzaccesscontroller) | None | `preparationNonce()` | Read preparation nonce |
| `R` [AccessController.preparationNotice](CONTRACT_FUNCTIONS.md#zzzaccesscontroller) | None | `preparationNotice()` | Read preparation notice |
| `R` [AccessController.preparationReadyDestination](CONTRACT_FUNCTIONS.md#zzzaccesscontroller) | None | `preparationReadyDestination()` | Read preparation ready destination |
| `R` [AccessController.preparationStartedAt](CONTRACT_FUNCTIONS.md#zzzaccesscontroller) | None | `preparationStartedAt()` | Read preparation started at |
| `R` [AccessController.protocolPolicy](CONTRACT_FUNCTIONS.md#zzzaccesscontroller) | None | `protocolPolicy()` | Read protocol policy |
| `R` [AccessController.royaltyFactory](CONTRACT_FUNCTIONS.md#zzzaccesscontroller) | None | `royaltyFactory()` | Read royalty factory |

</details>

<details>
<summary>Contract-only calls: use the parent workflow (2)</summary>

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `M` [AccessController.canonicalTransition](CONTRACT_FUNCTIONS.md#zzzaccesscontroller) | `state: uint8`<br>`settling: bool`<br>`clearPreparation: bool` | `canonicalTransition(STATE, SETTLING, CLEAR_PREPARATION)` | Advance canonical controller phase |
| `M` [AccessController.startLPExit](CONTRACT_FUNCTIONS.md#zzzaccesscontroller) | None | `startLPExit()` | Authorize terminal LP shutdown |

</details>

<a id="calls-liquidity"></a>

### Daily LP management

<a id="zzzvault"></a>

#### Vault

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `P` [Vault.collectFees](CONTRACT_FUNCTIONS.md#zzzvault) | `id: uint256`<br>`deadline: uint256` | `collectFees(BUCKET_ID, UNIX_DEADLINE)` | Harvest and allocate fees |
| `K` [Vault.rebalance](CONTRACT_FUNCTIONS.md#zzzvault) | `id: uint256`<br>`minimumLiquidity: uint128`<br>`deadline: uint256` | `rebalance(BUCKET_ID, MINIMUM_LIQUIDITY, UNIX_DEADLINE)` | Replace shared LP positions |
| `H` [Vault.activate](CONTRACT_FUNCTIONS.md#zzzvault) | `id: uint256`<br>`poolId: bytes32`<br>`amount0: uint256`<br>`amount1: uint256`<br>`minimumLiquidity: uint128`<br>`deadline: uint256`<br>`value: wei` (separate) | `activate(NFT_ID, POOL_ID, ETH_INPUT_WEI, 0, MINIMUM_LIQUIDITY, UNIX_DEADLINE); value=ETH_INPUT_WEI wei` | Activate dormant NFT liquidity |
| `H` [Vault.increase](CONTRACT_FUNCTIONS.md#zzzvault) | `id: uint256`<br>`amount0: uint256`<br>`amount1: uint256`<br>`minimumLiquidity: uint128`<br>`deadline: uint256`<br>`value: wei` (separate) | `increase(NFT_ID, ETH_INPUT_WEI, 0, MINIMUM_LIQUIDITY, UNIX_DEADLINE); value=ETH_INPUT_WEI wei` | Grow existing attached LP |
| `G` [Vault.reservePool](CONTRACT_FUNCTIONS.md#zzzvault) | `pool: bytes32`<br>`bucket: uint256` | `reservePool(POOL_ID, BUCKET_ID)` | Reserve canonical custody capacity |

<details>
<summary>Read functions and constants (23)</summary>

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `R` [Vault.ACCOUNTING_VERSION](CONTRACT_FUNCTIONS.md#zzzvault) | None | `ACCOUNTING_VERSION()` | Read accounting version |
| `R` [Vault.MAX_BUCKETS](CONTRACT_FUNCTIONS.md#zzzvault) | None | `MAX_BUCKETS()` | Read max buckets |
| `R` [Vault.RESIDUAL_EXIT_VERSION](CONTRACT_FUNCTIONS.md#zzzvault) | None | `RESIDUAL_EXIT_VERSION()` | Read residual exit version |
| `R` [Vault.RESIDUAL_REINVEST_VERSION](CONTRACT_FUNCTIONS.md#zzzvault) | None | `RESIDUAL_REINVEST_VERSION()` | Read residual reinvest capability |
| `R` [Vault.access](CONTRACT_FUNCTIONS.md#zzzvault) | None | `access()` | Read access |
| `R` [Vault.bucketAt](CONTRACT_FUNCTIONS.md#zzzvault) | `index: uint256` | `bucketAt(0)` | Read bucket at |
| `R` [Vault.bucketCount](CONTRACT_FUNCTIONS.md#zzzvault) | None | `bucketCount()` | Read bucket count |
| `R` [Vault.bucketTotalShares](CONTRACT_FUNCTIONS.md#zzzvault) | `input0: uint256` | `bucketTotalShares(BUCKET_ID)` | Read bucket total shares |
| `R` [Vault.canonicalChainId](CONTRACT_FUNCTIONS.md#zzzvault) | None | `canonicalChainId()` | Read canonical chain id |
| `R` [Vault.canonicalModule](CONTRACT_FUNCTIONS.md#zzzvault) | None | `canonicalModule()` | Read canonical module |
| `R` [Vault.contributionUSD](CONTRACT_FUNCTIONS.md#zzzvault) | `input0: uint256` | `contributionUSD(NFT_ID)` | Read contribution usd |
| `R` [Vault.group](CONTRACT_FUNCTIONS.md#zzzvault) | `bucket: uint256` | `group(BUCKET_ID)` | Read group |
| `R` [Vault.homePoolId](CONTRACT_FUNCTIONS.md#zzzvault) | `input0: uint256` | `homePoolId(BUCKET_ID)` | Read home pool id |
| `R` [Vault.migrationBudget](CONTRACT_FUNCTIONS.md#zzzvault) | None | `migrationBudget()` | Read migration budget |
| `R` [Vault.mintPolicyFingerprint](CONTRACT_FUNCTIONS.md#zzzvault) | None | `mintPolicyFingerprint()` | Read current mint policy |
| `R` [Vault.mintPrice](CONTRACT_FUNCTIONS.md#zzzvault) | None | `mintPrice()` | Read mint price |
| `R` [Vault.mintProceedsRecipient](CONTRACT_FUNCTIONS.md#zzzvault) | None | `mintProceedsRecipient()` | Read mint proceeds recipient |
| `R` [Vault.nftBucket](CONTRACT_FUNCTIONS.md#zzzvault) | `input0: uint256` | `nftBucket(NFT_ID)` | Read NFT custody bucket |
| `R` [Vault.nftStatus](CONTRACT_FUNCTIONS.md#zzzvault) | `id: uint256` | `nftStatus(NFT_ID)` | Read nft status |
| `R` [Vault.poolBucket](CONTRACT_FUNCTIONS.md#zzzvault) | `input0: bytes32` | `poolBucket(POOL_ID)` | Read pool custody bucket |
| `R` [Vault.sequence](CONTRACT_FUNCTIONS.md#zzzvault) | None | `sequence()` | Read sequence |
| `R` [Vault.sharesOf](CONTRACT_FUNCTIONS.md#zzzvault) | `input0: uint256` | `sharesOf(NFT_ID)` | Read shares of |
| `R` [Vault.totalIdle](CONTRACT_FUNCTIONS.md#zzzvault) | `input0: address` | `totalIdle(TARGET_ADDRESS)` | Read total idle |

</details>

<details>
<summary>Contract-only calls: use the parent workflow (13)</summary>

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `M` [Vault.beginLPExit](CONTRACT_FUNCTIONS.md#zzzvault) | None | `beginLPExit()` | Commit terminal principal lock |
| `M` [Vault.canonicalBarrier](CONTRACT_FUNCTIONS.md#zzzvault) | None | `canonicalBarrier()` | Set canonical accounting barrier |
| `M` [Vault.canonicalSend](CONTRACT_FUNCTIONS.md#zzzvault) | `token: address`<br>`destination: address`<br>`amount: uint256` | `canonicalSend(ZZZ_ADDRESS, DESTINATION_ADDRESS, AMOUNT)` | Send authenticated canonical backing |
| `M` [Vault.canonicalWrite](CONTRACT_FUNCTIONS.md#zzzvault) | `kind: uint8`<br>`row: bytes` | `canonicalWrite(KIND, ROW)` | Write authenticated imported accounting |
| `M` [Vault.closeResidual](CONTRACT_FUNCTIONS.md#zzzvault) | `id: uint256`<br>`deadline: uint256` | `closeResidual(BUCKET_ID, UNIX_DEADLINE)` | Close residual; retain main |
| `M` [Vault.compound](CONTRACT_FUNCTIONS.md#zzzvault) | `id: uint256`<br>`minimumLiquidity: uint128`<br>`deadline: uint256` | `compound(BUCKET_ID, MINIMUM_LIQUIDITY, UNIX_DEADLINE)` | Reinvest designated LP reserves |
| `M` [Vault.emergencyRebalance](CONTRACT_FUNCTIONS.md#zzzvault) | `id: uint256`<br>`minimumLiquidity: uint128`<br>`deadline: uint256` | `emergencyRebalance(BUCKET_ID, MINIMUM_LIQUIDITY, UNIX_DEADLINE)` | Execute typed manual LP operation |
| `M` [Vault.exitBucketToHolders](CONTRACT_FUNCTIONS.md#zzzvault) | `id: uint256`<br>`minimumETH: uint256`<br>`minimumZZZ: uint256`<br>`deadline: uint256` | `exitBucketToHolders(BUCKET_ID, MINIMUM_ETH_WEI, MINIMUM_ZZZ, UNIX_DEADLINE)` | Return bucket principal internally |
| `M` [Vault.mintDormant](CONTRACT_FUNCTIONS.md#zzzvault) | `expectedMintPolicy: bytes32`<br>`value: wei` (separate) | `mintDormant(ACTIVE_BATCH_FINGERPRINT); value=0 wei` | Record SeaDrop dormant identity |
| `M` [Vault.movePool](CONTRACT_FUNCTIONS.md#zzzvault) | `id: uint256`<br>`newPool: bytes32`<br>`minimumLiquidity: uint128`<br>`deadline: uint256` | `movePool(BUCKET_ID, POOL_ID, MINIMUM_LIQUIDITY, UNIX_DEADLINE)` | Execute authenticated pool movement |
| `C` [Vault.onERC721Received](CONTRACT_FUNCTIONS.md#zzzvault) | `input0: address`<br>`input1: address`<br>`input2: uint256`<br>`input3: bytes` | `onERC721Received(TARGET_ADDRESS, TARGET_ADDRESS, INPUT2, ENCODED_BYTES)` | Read on erc721 received |
| `M` [Vault.park](CONTRACT_FUNCTIONS.md#zzzvault) | `id: uint256`<br>`deadline: uint256` | `park(BUCKET_ID, UNIX_DEADLINE)` | Close LP into attributed idle |
| `M` [Vault.resume](CONTRACT_FUNCTIONS.md#zzzvault) | `id: uint256`<br>`newPool: bytes32`<br>`minimumLiquidity: uint128`<br>`deadline: uint256` | `resume(BUCKET_ID, POOL_ID, MINIMUM_LIQUIDITY, UNIX_DEADLINE)` | Redeploy parked LP principal |

</details>

<a id="zzzstrategy"></a>

#### Strategy

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `K` [Strategy.applyKeeperRange](CONTRACT_FUNCTIONS.md#zzzstrategy) | `poolId: bytes32` | `applyKeeperRange(POOL_ID)` | Apply approved range choice |
| `G` [Strategy.setAdditionalLossBps](CONTRACT_FUNCTIONS.md#zzzstrategy) | `limit: uint16`<br>`reviewHash: bytes32` | `setAdditionalLossBps(1, REVIEW_HASH)` | Set additional execution-loss limit |
| `G` [Strategy.setKeeperRangePolicy](CONTRACT_FUNCTIONS.md#zzzstrategy) | `poolId: bytes32`<br>`enabled: bool`<br>`narrowTriggerBps: uint16`<br>`widenTriggerBps: uint16`<br>`minInterval: uint32`<br>`reviewHash: bytes32` | `setKeeperRangePolicy(POOL_ID, false, NARROW_TRIGGER_BPS, WIDEN_TRIGGER_BPS, MIN_INTERVAL, REVIEW_HASH)` | Configure approved range choices |
| `G` [Strategy.setRangeOrientation](CONTRACT_FUNCTIONS.md#zzzstrategy) | `poolId: bytes32`<br>`orientation: uint8` | `setRangeOrientation(POOL_ID, ORIENTATION)` | Configure human-price range orientation |

<details>
<summary>Read functions and constants (28)</summary>

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `R` [Strategy.EXECUTION_PRICE_VERSION](CONTRACT_FUNCTIONS.md#zzzstrategy) | None | `EXECUTION_PRICE_VERSION()` | Read execution pricing version |
| `R` [Strategy.EXECUTION_QUALITY_VERSION](CONTRACT_FUNCTIONS.md#zzzstrategy) | None | `EXECUTION_QUALITY_VERSION()` | Read execution quality version |
| `R` [Strategy.MAINTENANCE_POLICY_VERSION](CONTRACT_FUNCTIONS.md#zzzstrategy) | None | `MAINTENANCE_POLICY_VERSION()` | Read maintenance policy version |
| `R` [Strategy.MAX_ADDITIONAL_LOSS_BPS](CONTRACT_FUNCTIONS.md#zzzstrategy) | None | `MAX_ADDITIONAL_LOSS_BPS()` | Read max additional loss bps |
| `R` [Strategy.PORTFOLIO_VERSION](CONTRACT_FUNCTIONS.md#zzzstrategy) | None | `PORTFOLIO_VERSION()` | Read portfolio version |
| `R` [Strategy.RANGE_POLICY_VERSION](CONTRACT_FUNCTIONS.md#zzzstrategy) | None | `RANGE_POLICY_VERSION()` | Read range policy version |
| `R` [Strategy.REBALANCE_CONFIRMATION_VERSION](CONTRACT_FUNCTIONS.md#zzzstrategy) | None | `REBALANCE_CONFIRMATION_VERSION()` | Read rebalance confirmation version |
| `R` [Strategy.access](CONTRACT_FUNCTIONS.md#zzzstrategy) | None | `access()` | Read access |
| `R` [Strategy.activeKeeperRangePolicies](CONTRACT_FUNCTIONS.md#zzzstrategy) | None | `activeKeeperRangePolicies()` | Read active keeper range policies |
| `R` [Strategy.additionalLossBps](CONTRACT_FUNCTIONS.md#zzzstrategy) | None | `additionalLossBps()` | Read additional loss bps |
| `R` [Strategy.compoundPlan](CONTRACT_FUNCTIONS.md#zzzstrategy) | `id: uint256`<br>`amount0: uint256`<br>`amount1: uint256` | `compoundPlan(BUCKET_ID, AMOUNT0, AMOUNT1)` | Read compound plan |
| `R` [Strategy.executionQualityRevision](CONTRACT_FUNCTIONS.md#zzzstrategy) | None | `executionQualityRevision()` | Read execution quality revision |
| `R` [Strategy.keeperRangePolicy](CONTRACT_FUNCTIONS.md#zzzstrategy) | `input0: bytes32` | `keeperRangePolicy(POOL_ID)` | Read keeper range policy |
| `R` [Strategy.keeperRangeTarget](CONTRACT_FUNCTIONS.md#zzzstrategy) | `poolId: bytes32` | `keeperRangeTarget(POOL_ID)` | Read keeper range target |
| `R` [Strategy.minimumOutput](CONTRACT_FUNCTIONS.md#zzzstrategy) | `poolId: bytes32`<br>`direction: bool`<br>`amount: uint256` | `minimumOutput(POOL_ID, DIRECTION, AMOUNT)` | Read minimum output |
| `R` [Strategy.minimumOutputForExit](CONTRACT_FUNCTIONS.md#zzzstrategy) | `poolId: bytes32`<br>`direction: bool`<br>`amount: uint256` | `minimumOutputForExit(POOL_ID, DIRECTION, AMOUNT)` | Read minimum output for exit |
| `R` [Strategy.needsRebalance](CONTRACT_FUNCTIONS.md#zzzstrategy) | `id: uint256` | `needsRebalance(BUCKET_ID)` | Check raw adjustment need |
| `R` [Strategy.portfolioPolicy](CONTRACT_FUNCTIONS.md#zzzstrategy) | None | `portfolioPolicy()` | Read portfolio policy |
| `R` [Strategy.rangeOrientation](CONTRACT_FUNCTIONS.md#zzzstrategy) | `input0: bytes32` | `rangeOrientation(POOL_ID)` | Read range orientation |
| `R` [Strategy.rangeUpdatePending](CONTRACT_FUNCTIONS.md#zzzstrategy) | `id: uint256` | `rangeUpdatePending(BUCKET_ID)` | Read range update pending |
| `R` [Strategy.rebalanceCondition](CONTRACT_FUNCTIONS.md#zzzstrategy) | `id: uint256` | `rebalanceCondition(BUCKET_ID)` | Read rebalance condition |
| `R` [Strategy.rebalanceConfirmation](CONTRACT_FUNCTIONS.md#zzzstrategy) | None | `rebalanceConfirmation()` | Read rebalance confirmation |
| `R` [Strategy.rebalanceObservation](CONTRACT_FUNCTIONS.md#zzzstrategy) | `id: uint256` | `rebalanceObservation(BUCKET_ID)` | Read rebalance observation |
| `R` [Strategy.rebalanceReady](CONTRACT_FUNCTIONS.md#zzzstrategy) | `id: uint256` | `rebalanceReady(BUCKET_ID)` | Read rebalance ready |
| `R` [Strategy.swapPlan](CONTRACT_FUNCTIONS.md#zzzstrategy) | `poolId: bytes32`<br>`amount0: uint256`<br>`amount1: uint256` | `swapPlan(POOL_ID, AMOUNT0, AMOUNT1)` | Read swap plan |
| `R` [Strategy.target](CONTRACT_FUNCTIONS.md#zzzstrategy) | `poolId: bytes32` | `target(POOL_ID)` | Read target |
| `R` [Strategy.validateExitPrice](CONTRACT_FUNCTIONS.md#zzzstrategy) | `poolId: bytes32` | `validateExitPrice(POOL_ID)` | Read validate exit price |
| `R` [Strategy.validatePrice](CONTRACT_FUNCTIONS.md#zzzstrategy) | `poolId: bytes32` | `validatePrice(POOL_ID)` | Read validate price |

</details>

<a id="zzzrebalanceconfirmation"></a>

#### RebalanceConfirmation

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `G` [RebalanceConfirmation.configure](CONTRACT_FUNCTIONS.md#zzzrebalanceconfirmation) | `secondsRequired: uint32`<br>`maximumGap: uint32`<br>`reviewed: bytes32` | `configure(600, 300, REVIEW_HASH)` | Configure sampled confirmation timing |
| `K` [RebalanceConfirmation.observe](CONTRACT_FUNCTIONS.md#zzzrebalanceconfirmation) | `bucket: uint256` | `observe(BUCKET_ID)` | Record sampled trigger evidence |
| `K` [RebalanceConfirmation.resetObservation](CONTRACT_FUNCTIONS.md#zzzrebalanceconfirmation) | `bucket: uint256` | `resetObservation(BUCKET_ID)` | Clear stale sampled evidence |
| `G` [RebalanceConfirmation.setRequireReferenceExit](CONTRACT_FUNCTIONS.md#zzzrebalanceconfirmation) | `required: bool`<br>`reviewed: bytes32` | `setRequireReferenceExit(REQUIRED, REVIEWED)` | Configure independent trigger corroboration |

<details>
<summary>Read functions and constants (17)</summary>

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `R` [RebalanceConfirmation.MAX_DURATION](CONTRACT_FUNCTIONS.md#zzzrebalanceconfirmation) | None | `MAX_DURATION()` | Read max duration |
| `R` [RebalanceConfirmation.REBALANCE_CONFIRMATION_VERSION](CONTRACT_FUNCTIONS.md#zzzrebalanceconfirmation) | None | `REBALANCE_CONFIRMATION_VERSION()` | Read rebalance confirmation version |
| `R` [RebalanceConfirmation.access](CONTRACT_FUNCTIONS.md#zzzrebalanceconfirmation) | None | `access()` | Read access |
| `R` [RebalanceConfirmation.condition](CONTRACT_FUNCTIONS.md#zzzrebalanceconfirmation) | `bucket: uint256` | `condition(BUCKET_ID)` | Read sampled trigger condition |
| `R` [RebalanceConfirmation.controlFingerprint](CONTRACT_FUNCTIONS.md#zzzrebalanceconfirmation) | `poolId: bytes32` | `controlFingerprint(POOL_ID)` | Read current control identity |
| `R` [RebalanceConfirmation.duration](CONTRACT_FUNCTIONS.md#zzzrebalanceconfirmation) | None | `duration()` | Read duration |
| `R` [RebalanceConfirmation.emergencyReady](CONTRACT_FUNCTIONS.md#zzzrebalanceconfirmation) | `bucket: uint256` | `emergencyReady(BUCKET_ID)` | Read emergency ready |
| `R` [RebalanceConfirmation.marketSides](CONTRACT_FUNCTIONS.md#zzzrebalanceconfirmation) | `bucket: uint256` | `marketSides(BUCKET_ID)` | Read market sides |
| `R` [RebalanceConfirmation.maxObservationGap](CONTRACT_FUNCTIONS.md#zzzrebalanceconfirmation) | None | `maxObservationGap()` | Read max observation gap |
| `R` [RebalanceConfirmation.observationFingerprint](CONTRACT_FUNCTIONS.md#zzzrebalanceconfirmation) | `bucket: uint256`<br>`poolId: bytes32` | `observationFingerprint(BUCKET_ID, POOL_ID)` | Read observation fingerprint |
| `R` [RebalanceConfirmation.observations](CONTRACT_FUNCTIONS.md#zzzrebalanceconfirmation) | `input0: uint256` | `observations(BUCKET_ID)` | Read observations |
| `R` [RebalanceConfirmation.policyRevision](CONTRACT_FUNCTIONS.md#zzzrebalanceconfirmation) | None | `policyRevision()` | Read policy revision |
| `R` [RebalanceConfirmation.ready](CONTRACT_FUNCTIONS.md#zzzrebalanceconfirmation) | `bucket: uint256` | `ready(BUCKET_ID)` | Check sampled adjustment readiness |
| `R` [RebalanceConfirmation.referenceReviewHash](CONTRACT_FUNCTIONS.md#zzzrebalanceconfirmation) | None | `referenceReviewHash()` | Read reference review hash |
| `R` [RebalanceConfirmation.requireReferenceExit](CONTRACT_FUNCTIONS.md#zzzrebalanceconfirmation) | None | `requireReferenceExit()` | Read require reference exit |
| `R` [RebalanceConfirmation.reviewHash](CONTRACT_FUNCTIONS.md#zzzrebalanceconfirmation) | None | `reviewHash()` | Read review hash |
| `R` [RebalanceConfirmation.strategy](CONTRACT_FUNCTIONS.md#zzzrebalanceconfirmation) | None | `strategy()` | Read strategy |

</details>

<details>
<summary>Contract-only calls: use the parent workflow (1)</summary>

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `M` [RebalanceConfirmation.invalidatePolicy](CONTRACT_FUNCTIONS.md#zzzrebalanceconfirmation) | None | `invalidatePolicy()` | Invalidate sampled policy evidence |

</details>

<a id="zzzcompounder"></a>

#### Compounder

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `K` [Compounder.compound](CONTRACT_FUNCTIONS.md#zzzcompounder) | `id: uint256`<br>`minimumLiquidity: uint128`<br>`deadline: uint256` | `compound(BUCKET_ID, MINIMUM_LIQUIDITY, UNIX_DEADLINE)` | Reinvest designated LP reserves |

<details>
<summary>Read functions and constants (1)</summary>

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `R` [Compounder.access](CONTRACT_FUNCTIONS.md#zzzcompounder) | None | `access()` | Read access |

</details>

<a id="zzzbuyback"></a>

#### Buyback

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `K` [Buyback.execute](CONTRACT_FUNCTIONS.md#zzzbuyback) | `token: address`<br>`amount: uint256`<br>`poolId: bytes32`<br>`deadline: uint256` | `execute(ZZZ_ADDRESS, AMOUNT, POOL_ID, UNIX_DEADLINE)` | Execute guarded reserve buyback |
| `G` [Buyback.setMaximumTradeUSD](CONTRACT_FUNCTIONS.md#zzzbuyback) | `limit: uint256`<br>`reviewHash: bytes32` | `setMaximumTradeUSD(1, REVIEW_HASH)` | Set reviewed buyback maximum |
| `G` [Buyback.setOperatingTradeUSD](CONTRACT_FUNCTIONS.md#zzzbuyback) | `limit: uint256` | `setOperatingTradeUSD(1)` | Set buyback operating amount |

<details>
<summary>Read functions and constants (4)</summary>

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `R` [Buyback.access](CONTRACT_FUNCTIONS.md#zzzbuyback) | None | `access()` | Read access |
| `R` [Buyback.maxTradeUSD](CONTRACT_FUNCTIONS.md#zzzbuyback) | None | `maxTradeUSD()` | Read max trade usd |
| `R` [Buyback.operatingTradeUSD](CONTRACT_FUNCTIONS.md#zzzbuyback) | None | `operatingTradeUSD()` | Read operating trade usd |
| `R` [Buyback.zzz](CONTRACT_FUNCTIONS.md#zzzbuyback) | None | `zzz()` | Read zzz |

</details>

<a id="calls-policy"></a>

### Pools, ranges, execution and prices

<a id="zzzpoolregistry"></a>

#### PoolRegistry

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `G` [PoolRegistry.configureNative](CONTRACT_FUNCTIONS.md#zzzpoolregistry) | `config` [PoolConfig](#input-poolconfig) | `configureNative([["0x0000000000000000000000000000000000000000", "ZZZ_ADDRESS", "FEE", "TICK_SPACING", "0x0000000000000000000000000000000000000000"], "DEPOSITS_ENABLED", "OPERATIONS_ENABLED", "RANGE_BPS", "TRIGGER_BPS", "MAX_SPOT_DEVIATION_BPS", "MAX_SLIPPAGE_BPS", "MIN_REBALANCE_INTERVAL", "MIN_DEPOSIT_USD", "MAX_POSITION_USD"])` | Admit configured ETH/ZZZ pool |
| `G` [PoolRegistry.disablePool](CONTRACT_FUNCTIONS.md#zzzpoolregistry) | `poolId: bytes32`<br>`disableDeposits: bool`<br>`disableOperations: bool` | `disablePool(POOL_ID, DISABLE_DEPOSITS, DISABLE_OPERATIONS)` | Stop selected pool operations |

<details>
<summary>Read functions and constants (11)</summary>

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `R` [PoolRegistry.SELECTED_NATIVE_POOL](CONTRACT_FUNCTIONS.md#zzzpoolregistry) | None | `SELECTED_NATIVE_POOL()` | Read selected native pool |
| `R` [PoolRegistry.access](CONTRACT_FUNCTIONS.md#zzzpoolregistry) | None | `access()` | Read access |
| `R` [PoolRegistry.accounting](CONTRACT_FUNCTIONS.md#zzzpoolregistry) | `poolId: bytes32` | `accounting(POOL_ID)` | Read accounting |
| `R` [PoolRegistry.activationAssets](CONTRACT_FUNCTIONS.md#zzzpoolregistry) | None | `activationAssets()` | Read activation assets |
| `R` [PoolRegistry.activationEntry](CONTRACT_FUNCTIONS.md#zzzpoolregistry) | None | `activationEntry()` | Read activation entry |
| `R` [PoolRegistry.configurationRevision](CONTRACT_FUNCTIONS.md#zzzpoolregistry) | None | `configurationRevision()` | Read configuration revision |
| `R` [PoolRegistry.contributionPool](CONTRACT_FUNCTIONS.md#zzzpoolregistry) | None | `contributionPool()` | Read current contribution pool |
| `R` [PoolRegistry.contributionValue](CONTRACT_FUNCTIONS.md#zzzpoolregistry) | `poolId: bytes32`<br>`amount0: uint256`<br>`amount1: uint256` | `contributionValue(POOL_ID, AMOUNT0, AMOUNT1)` | Read contribution value |
| `R` [PoolRegistry.exists](CONTRACT_FUNCTIONS.md#zzzpoolregistry) | `input0: bytes32` | `exists(POOL_ID)` | Read exists |
| `R` [PoolRegistry.get](CONTRACT_FUNCTIONS.md#zzzpoolregistry) | `poolId: bytes32` | `get(POOL_ID)` | Read get |
| `R` [PoolRegistry.isNativePool](CONTRACT_FUNCTIONS.md#zzzpoolregistry) | `poolId: bytes32` | `isNativePool(POOL_ID)` | Read is native pool |

</details>

<details>
<summary>Contract-only calls: use the parent workflow (1)</summary>

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `M` [PoolRegistry.applyKeeperRange](CONTRACT_FUNCTIONS.md#zzzpoolregistry) | `poolId: bytes32`<br>`width: uint16` | `applyKeeperRange(POOL_ID, WIDTH)` | Apply approved range choice |

</details>

<a id="zzzactivationassets"></a>

#### ActivationAssets

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `B` [ActivationAssets.configureZZZ](CONTRACT_FUNCTIONS.md#zzzactivationassets) | `token: address`<br>`expectedCodeHash: bytes32`<br>`reviewHash: bytes32` | `configureZZZ(ZZZ_ADDRESS, EXPECTED_CODE_HASH, REVIEW_HASH)` | Bind fixed ZZZ identity |
| `G` [ActivationAssets.setAsset](CONTRACT_FUNCTIONS.md#zzzactivationassets) | `token: address`<br>`enabled: bool`<br>`expectedCodeHash: bytes32`<br>`reviewHash: bytes32` | `setAsset(ZZZ_ADDRESS, true, EXPECTED_CODE_HASH, REVIEW_HASH)` | Enable or disable contribution asset |

<details>
<summary>Read functions and constants (12)</summary>

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `R` [ActivationAssets.NATIVE_ASSET_CODE_HASH](CONTRACT_FUNCTIONS.md#zzzactivationassets) | None | `NATIVE_ASSET_CODE_HASH()` | Read native asset code hash |
| `R` [ActivationAssets.SOURCE_POLICY_VERSION](CONTRACT_FUNCTIONS.md#zzzactivationassets) | None | `SOURCE_POLICY_VERSION()` | Read source policy version |
| `R` [ActivationAssets.access](CONTRACT_FUNCTIONS.md#zzzactivationassets) | None | `access()` | Read access |
| `R` [ActivationAssets.activePolicy](CONTRACT_FUNCTIONS.md#zzzactivationassets) | `input0: address` | `activePolicy(TARGET_ADDRESS)` | Read active policy |
| `R` [ActivationAssets.isContributionAsset](CONTRACT_FUNCTIONS.md#zzzactivationassets) | `token: address` | `isContributionAsset(ZZZ_ADDRESS)` | Read is contribution asset |
| `R` [ActivationAssets.policies](CONTRACT_FUNCTIONS.md#zzzactivationassets) | `input0: bytes32` | `policies(ASSET_POLICY_ID)` | Read policies |
| `R` [ActivationAssets.policyAt](CONTRACT_FUNCTIONS.md#zzzactivationassets) | `ordinal: uint256` | `policyAt(1)` | Read policy at |
| `R` [ActivationAssets.policyCount](CONTRACT_FUNCTIONS.md#zzzactivationassets) | None | `policyCount()` | Read policy count |
| `R` [ActivationAssets.registry](CONTRACT_FUNCTIONS.md#zzzactivationassets) | None | `registry()` | Read registry |
| `R` [ActivationAssets.validateInput](CONTRACT_FUNCTIONS.md#zzzactivationassets) | `token: address` | `validateInput(CONTRIBUTION_ASSET)` | Check contribution asset admission |
| `R` [ActivationAssets.value](CONTRACT_FUNCTIONS.md#zzzactivationassets) | `token: address`<br>`amount: uint256` | `value(ZZZ_ADDRESS, AMOUNT)` | Value reviewed asset amount |
| `R` [ActivationAssets.zzz](CONTRACT_FUNCTIONS.md#zzzactivationassets) | None | `zzz()` | Read zzz |

</details>

<details>
<summary>Contract-only calls: use the parent workflow (1)</summary>

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `M` [ActivationAssets.admitPoolAsset](CONTRACT_FUNCTIONS.md#zzzactivationassets) | `token: address` | `admitPoolAsset(ZZZ_ADDRESS)` | Register pool asset identity |

</details>

<a id="zzzportfoliopolicy"></a>

#### PortfolioPolicy

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `G` [PortfolioPolicy.setMode](CONTRACT_FUNCTIONS.md#zzzportfoliopolicy) | `pool: bytes32`<br>`next: bool`<br>`reviewed: bytes32` | `setMode(POOL_ID, NEXT, REVIEWED)` | Enable or disable residual |
| `G` [PortfolioPolicy.configureMainAllocation](CONTRACT_FUNCTIONS.md#zzzportfoliopolicy) | `pool: bytes32`<br>`next: uint16`<br>`reviewed: bytes32` | `configureMainAllocation(POOL_ID, 6000, REVIEWED)` | Configure minimum main allocation |
| `G` [PortfolioPolicy.configureResidualSide](CONTRACT_FUNCTIONS.md#zzzportfoliopolicy) | `pool: bytes32`<br>`next: uint16`<br>`reviewed: bytes32` | `configureResidualSide(POOL_ID, 5000, REVIEW_HASH)` | Configure residual side geometry |
| `G` [PortfolioPolicy.configureResidualGap](CONTRACT_FUNCTIONS.md#zzzportfoliopolicy) | `pool: bytes32`<br>`next: uint24`<br>`reviewed: bytes32` | `configureResidualGap(POOL_ID, 1, REVIEWED)` | Configure residual spacing gap |
| `G` [PortfolioPolicy.setTriggerBps](CONTRACT_FUNCTIONS.md#zzzportfoliopolicy) | `next: uint16`<br>`reviewed: bytes32` | `setTriggerBps(8500, REVIEW_HASH)` | Configure portfolio adjustment threshold |

<details>
<summary>Read functions and constants (26)</summary>

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `R` [PortfolioPolicy.DEFAULT_RESIDUAL_SIDE_BPS](CONTRACT_FUNCTIONS.md#zzzportfoliopolicy) | None | `DEFAULT_RESIDUAL_SIDE_BPS()` | Read default residual side bps |
| `R` [PortfolioPolicy.HARD_MAXIMUM_RESIDUAL_BPS](CONTRACT_FUNCTIONS.md#zzzportfoliopolicy) | None | `HARD_MAXIMUM_RESIDUAL_BPS()` | Read hard maximum residual bps |
| `R` [PortfolioPolicy.HARD_MINIMUM_MAIN_BPS](CONTRACT_FUNCTIONS.md#zzzportfoliopolicy) | None | `HARD_MINIMUM_MAIN_BPS()` | Read hard minimum main bps |
| `R` [PortfolioPolicy.PORTFOLIO_VERSION](CONTRACT_FUNCTIONS.md#zzzportfoliopolicy) | None | `PORTFOLIO_VERSION()` | Read portfolio version |
| `R` [PortfolioPolicy.RESIDUAL_REINVEST_VERSION](CONTRACT_FUNCTIONS.md#zzzportfoliopolicy) | None | `RESIDUAL_REINVEST_VERSION()` | Read residual reinvest capability |
| `R` [PortfolioPolicy.access](CONTRACT_FUNCTIONS.md#zzzportfoliopolicy) | None | `access()` | Read access |
| `R` [PortfolioPolicy.appliedRevision](CONTRACT_FUNCTIONS.md#zzzportfoliopolicy) | `input0: uint256` | `appliedRevision(LP_TOKEN_ID)` | Read applied revision |
| `R` [PortfolioPolicy.configurationPending](CONTRACT_FUNCTIONS.md#zzzportfoliopolicy) | `bucket: uint256` | `configurationPending(BUCKET_ID)` | Read configuration pending |
| `R` [PortfolioPolicy.controlFingerprint](CONTRACT_FUNCTIONS.md#zzzportfoliopolicy) | `pool: bytes32` | `controlFingerprint(POOL_ID)` | Read current control identity |
| `R` [PortfolioPolicy.controlRevision](CONTRACT_FUNCTIONS.md#zzzportfoliopolicy) | `input0: bytes32` | `controlRevision(POOL_ID)` | Read control revision |
| `R` [PortfolioPolicy.enabled](CONTRACT_FUNCTIONS.md#zzzportfoliopolicy) | `input0: bytes32` | `enabled(POOL_ID)` | Read enabled |
| `R` [PortfolioPolicy.geometryRevision](CONTRACT_FUNCTIONS.md#zzzportfoliopolicy) | `input0: bytes32` | `geometryRevision(POOL_ID)` | Read geometry revision |
| `R` [PortfolioPolicy.maximumResidualBps](CONTRACT_FUNCTIONS.md#zzzportfoliopolicy) | `pool: bytes32` | `maximumResidualBps(POOL_ID)` | Read maximum residual bps |
| `R` [PortfolioPolicy.minimumMainBps](CONTRACT_FUNCTIONS.md#zzzportfoliopolicy) | `pool: bytes32` | `minimumMainBps(POOL_ID)` | Read minimum main bps |
| `R` [PortfolioPolicy.modeReviewHash](CONTRACT_FUNCTIONS.md#zzzportfoliopolicy) | `input0: bytes32` | `modeReviewHash(POOL_ID)` | Read mode review hash |
| `R` [PortfolioPolicy.range](CONTRACT_FUNCTIONS.md#zzzportfoliopolicy) | `c` [PoolConfig](#input-poolconfig-89a1cfd481b0)<br>`referenceX96: uint160`<br>`orientation: uint8` | `range([["0x0000000000000000000000000000000000000000", "ZZZ_ADDRESS", "FEE", "TICK_SPACING", "0x0000000000000000000000000000000000000000"], "DEPOSITS_ENABLED", "OPERATIONS_ENABLED", "RANGE_BPS", "TRIGGER_BPS", "MAX_SPOT_DEVIATION_BPS", "MAX_SLIPPAGE_BPS", "MIN_REBALANCE_INTERVAL", "MIN_DEPOSIT_USD", "MAX_POSITION_USD"], REFERENCE_X96, ORIENTATION)` | Read range |
| `R` [PortfolioPolicy.residualGapSpacings](CONTRACT_FUNCTIONS.md#zzzportfoliopolicy) | `pool: bytes32` | `residualGapSpacings(POOL_ID)` | Read residual gap spacings |
| `R` [PortfolioPolicy.residualRange](CONTRACT_FUNCTIONS.md#zzzportfoliopolicy) | `pool: bytes32`<br>`current: uint160`<br>`mainLower: int24`<br>`mainUpper: int24`<br>`residual0: bool` | `residualRange(POOL_ID, CURRENT, MAIN_LOWER, MAIN_UPPER, RESIDUAL0)` | Read residual range |
| `R` [PortfolioPolicy.residualReviewHash](CONTRACT_FUNCTIONS.md#zzzportfoliopolicy) | `input0: bytes32` | `residualReviewHash(POOL_ID)` | Read residual review hash |
| `R` [PortfolioPolicy.residualSideBps](CONTRACT_FUNCTIONS.md#zzzportfoliopolicy) | `pool: bytes32` | `residualSideBps(POOL_ID)` | Read residual side bps |
| `R` [PortfolioPolicy.revision](CONTRACT_FUNCTIONS.md#zzzportfoliopolicy) | None | `revision()` | Read revision |
| `R` [PortfolioPolicy.strategy](CONTRACT_FUNCTIONS.md#zzzportfoliopolicy) | None | `strategy()` | Read strategy |
| `R` [PortfolioPolicy.thresholdBps](CONTRACT_FUNCTIONS.md#zzzportfoliopolicy) | None | `thresholdBps()` | Read threshold bps |
| `R` [PortfolioPolicy.thresholdSide](CONTRACT_FUNCTIONS.md#zzzportfoliopolicy) | `center: uint160`<br>`lower: int24`<br>`upper: int24`<br>`price: uint160` | `thresholdSide(CENTER, LOWER_TICK, UPPER_TICK, PRICE)` | Read threshold side |
| `R` [PortfolioPolicy.triggerReviewHash](CONTRACT_FUNCTIONS.md#zzzportfoliopolicy) | None | `triggerReviewHash()` | Read trigger review hash |
| `R` [PortfolioPolicy.triggerRevision](CONTRACT_FUNCTIONS.md#zzzportfoliopolicy) | None | `triggerRevision()` | Read trigger revision |

</details>

<details>
<summary>Contract-only calls: use the parent workflow (2)</summary>

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `M` [PortfolioPolicy.completeConsolidation](CONTRACT_FUNCTIONS.md#zzzportfoliopolicy) | None | `completeConsolidation()` | Complete verified single-main policy |
| `M` [PortfolioPolicy.recordApplied](CONTRACT_FUNCTIONS.md#zzzportfoliopolicy) | `main: uint256`<br>`pool: bytes32` | `recordApplied(LP_TOKEN_ID, POOL_ID)` | Record applied portfolio policy |

</details>

<a id="zzzprotocolpolicy"></a>

#### ProtocolPolicy

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `G` [ProtocolPolicy.setEntryPolicy](CONTRACT_FUNCTIONS.md#zzzprotocolpolicy) | `activationUSD: uint128`<br>`growthUSD: uint128`<br>`maxIdleBps: uint16`<br>`reviewHash: bytes32` | `setEntryPolicy(100000000000000000000, 5000000000000000000, 500, REVIEW_HASH)` | Set future contribution minima |
| `G` [ProtocolPolicy.setMaintenancePolicy](CONTRACT_FUNCTIONS.md#zzzprotocolpolicy) | `maxIdleBps: uint16`<br>`reviewHash: bytes32` | `setMaintenancePolicy(500, REVIEW_HASH)` | Set maintenance idle ceiling |
| `G` [ProtocolPolicy.setGasPolicy](CONTRACT_FUNCTIONS.md#zzzprotocolpolicy) | `payoutGas: uint32`<br>`sourceCallGas: uint32`<br>`royaltySyncGas: uint32`<br>`reviewHash: bytes32` | `setGasPolicy(PAYOUT_GAS, SOURCE_CALL_GAS, ROYALTY_SYNC_GAS, REVIEW_HASH)` | Set bounded callback gas |
| `G` [ProtocolPolicy.setMintPrice](CONTRACT_FUNCTIONS.md#zzzprotocolpolicy) | `price: uint128`<br>`reviewHash: bytes32` | `setMintPrice(50000000000000000, REVIEW_HASH)` | Set future mint price |
| `G` [ProtocolPolicy.proposeMintRecipient](CONTRACT_FUNCTIONS.md#zzzprotocolpolicy) | `candidate: address`<br>`reviewHash: bytes32` | `proposeMintRecipient(CANDIDATE_ADDRESS, REVIEW_HASH)` | Propose future mint recipient |
| `N` [ProtocolPolicy.acceptMintRecipient](CONTRACT_FUNCTIONS.md#zzzprotocolpolicy) | None | `acceptMintRecipient()` | Accept future mint proceeds |
| `G` [ProtocolPolicy.setEvolutionThresholds](CONTRACT_FUNCTIONS.md#zzzprotocolpolicy) | `enhancedUSD: uint128`<br>`singularityUSD: uint128`<br>`reviewHash: bytes32` | `setEvolutionThresholds(1000000000000000000000, 10000000000000000000000, REVIEW_HASH)` | Set cosmetic evolution thresholds |
| `B` [ProtocolPolicy.configureRandomness](CONTRACT_FUNCTIONS.md#zzzprotocolpolicy) | `coordinator: address`<br>`expectedCodeHash: bytes32`<br>`keyHash: bytes32`<br>`subscriptionId: uint256`<br>`confirmations: uint16`<br>`callbackGas: uint32`<br>`nativePayment: bool`<br>`reviewHash: bytes32` | `configureRandomness(COORDINATOR_ADDRESS, EXPECTED_CODE_HASH, KEY_HASH, SUBSCRIPTION_ID, CONFIRMATIONS, CALLBACK_GAS, NATIVE_PAYMENT, REVIEW_HASH)` | Configure initial randomness provider |
| `G` [ProtocolPolicy.setRandomnessRequestSettings](CONTRACT_FUNCTIONS.md#zzzprotocolpolicy) | `confirmations: uint16`<br>`callbackGas: uint32`<br>`reviewHash: bytes32` | `setRandomnessRequestSettings(CONFIRMATIONS, CALLBACK_GAS, REVIEW_HASH)` | Set future randomness request settings |
| `G` [ProtocolPolicy.rotateRandomness](CONTRACT_FUNCTIONS.md#zzzprotocolpolicy) | `coordinator: address`<br>`expectedCodeHash: bytes32`<br>`keyHash: bytes32`<br>`subscriptionId: uint256`<br>`confirmations: uint16`<br>`callbackGas: uint32`<br>`nativePayment: bool`<br>`reviewHash: bytes32` | `rotateRandomness(COORDINATOR_ADDRESS, EXPECTED_CODE_HASH, KEY_HASH, SUBSCRIPTION_ID, CONFIRMATIONS, CALLBACK_GAS, NATIVE_PAYMENT, REVIEW_HASH)` | Rotate fully drained provider |
| `G` [ProtocolPolicy.setRoyaltyBalanceGas](CONTRACT_FUNCTIONS.md#zzzprotocolpolicy) | `gasLimit: uint32`<br>`reviewHash: bytes32` | `setRoyaltyBalanceGas(50000, REVIEW_HASH)` | Limit activation balance reads |

<details>
<summary>Read functions and constants (25)</summary>

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `R` [ProtocolPolicy.MAX_CALL_GAS](CONTRACT_FUNCTIONS.md#zzzprotocolpolicy) | None | `MAX_CALL_GAS()` | Read max call gas |
| `R` [ProtocolPolicy.MAX_IDLE_BPS](CONTRACT_FUNCTIONS.md#zzzprotocolpolicy) | None | `MAX_IDLE_BPS()` | Read max idle bps |
| `R` [ProtocolPolicy.MIN_CALL_GAS](CONTRACT_FUNCTIONS.md#zzzprotocolpolicy) | None | `MIN_CALL_GAS()` | Read min call gas |
| `R` [ProtocolPolicy.PROTOCOL_POLICY_VERSION](CONTRACT_FUNCTIONS.md#zzzprotocolpolicy) | None | `PROTOCOL_POLICY_VERSION()` | Read protocol policy version |
| `R` [ProtocolPolicy.access](CONTRACT_FUNCTIONS.md#zzzprotocolpolicy) | None | `access()` | Read access |
| `R` [ProtocolPolicy.configurationHash](CONTRACT_FUNCTIONS.md#zzzprotocolpolicy) | None | `configurationHash()` | Read configuration hash |
| `R` [ProtocolPolicy.configurationRevision](CONTRACT_FUNCTIONS.md#zzzprotocolpolicy) | None | `configurationRevision()` | Read configuration revision |
| `R` [ProtocolPolicy.entryFingerprint](CONTRACT_FUNCTIONS.md#zzzprotocolpolicy) | None | `entryFingerprint()` | Read current contribution policy |
| `R` [ProtocolPolicy.entryPolicy](CONTRACT_FUNCTIONS.md#zzzprotocolpolicy) | None | `entryPolicy()` | Read entry policy |
| `R` [ProtocolPolicy.gasFingerprint](CONTRACT_FUNCTIONS.md#zzzprotocolpolicy) | None | `gasFingerprint()` | Read gas fingerprint |
| `R` [ProtocolPolicy.gasPolicy](CONTRACT_FUNCTIONS.md#zzzprotocolpolicy) | None | `gasPolicy()` | Read gas policy |
| `R` [ProtocolPolicy.maintenanceFingerprint](CONTRACT_FUNCTIONS.md#zzzprotocolpolicy) | None | `maintenanceFingerprint()` | Read maintenance fingerprint |
| `R` [ProtocolPolicy.maintenancePolicy](CONTRACT_FUNCTIONS.md#zzzprotocolpolicy) | None | `maintenancePolicy()` | Read maintenance policy |
| `R` [ProtocolPolicy.metadataFingerprint](CONTRACT_FUNCTIONS.md#zzzprotocolpolicy) | None | `metadataFingerprint()` | Read metadata fingerprint |
| `R` [ProtocolPolicy.metadataPolicy](CONTRACT_FUNCTIONS.md#zzzprotocolpolicy) | None | `metadataPolicy()` | Read metadata policy |
| `R` [ProtocolPolicy.mintFingerprint](CONTRACT_FUNCTIONS.md#zzzprotocolpolicy) | None | `mintFingerprint()` | Read mint fingerprint |
| `R` [ProtocolPolicy.payoutGas](CONTRACT_FUNCTIONS.md#zzzprotocolpolicy) | None | `payoutGas()` | Read payout gas |
| `R` [ProtocolPolicy.royaltyBalanceGas](CONTRACT_FUNCTIONS.md#zzzprotocolpolicy) | None | `royaltyBalanceGas()` | Read activation balance gas |
| `R` [ProtocolPolicy.royaltySyncGas](CONTRACT_FUNCTIONS.md#zzzprotocolpolicy) | None | `royaltySyncGas()` | Read royalty sync gas |
| `R` [ProtocolPolicy.saleFingerprint](CONTRACT_FUNCTIONS.md#zzzprotocolpolicy) | None | `saleFingerprint()` | Read sale fingerprint |
| `R` [ProtocolPolicy.salePolicy](CONTRACT_FUNCTIONS.md#zzzprotocolpolicy) | None | `salePolicy()` | Read sale policy |
| `R` [ProtocolPolicy.sourceCallGas](CONTRACT_FUNCTIONS.md#zzzprotocolpolicy) | None | `sourceCallGas()` | Read source call gas |
| `R` [ProtocolPolicy.validateMintRecipient](CONTRACT_FUNCTIONS.md#zzzprotocolpolicy) | None | `validateMintRecipient()` | Read validate mint recipient |
| `R` [ProtocolPolicy.vrfPolicy](CONTRACT_FUNCTIONS.md#zzzprotocolpolicy) | None | `vrfPolicy()` | Read vrf policy |
| `R` [ProtocolPolicy.vrfRevision](CONTRACT_FUNCTIONS.md#zzzprotocolpolicy) | None | `vrfRevision()` | Read vrf revision |

</details>

<a id="zzzoracle"></a>

#### Oracle

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `G` [Oracle.setDualFeed](CONTRACT_FUNCTIONS.md#zzzoracle) | `token: address`<br>`primary` [ZZZOracle.SourcePolicy](#input-zzzoracle-sourcepolicy)<br>`secondary` [ZZZOracle.SourcePolicy](#input-zzzoracle-sourcepolicy-3cafc86a58ce)<br>`maxDeviationBps: uint16`<br>`reviewHash: bytes32` | `setDualFeed(ZZZ_ADDRESS, ["PRIMARY_FEED_ADDRESS", "PRIMARY_CODE_HASH", "PRIMARY_INDEPENDENCE_ID", "PRIMARY_MAX_AGE", "PRIMARY_FEED_DECIMALS"], ["SECONDARY_FEED_ADDRESS", "SECONDARY_CODE_HASH", "SECONDARY_INDEPENDENCE_ID", "SECONDARY_MAX_AGE", "SECONDARY_FEED_DECIMALS"], 300, REVIEW_HASH)` | Configure independent price sources |
| `G` [Oracle.setExecutionSource](CONTRACT_FUNCTIONS.md#zzzoracle) | `source: address`<br>`enabled: bool`<br>`expectedCodeHash: bytes32`<br>`reviewHash: bytes32` | `setExecutionSource(COMPOSITE_READER_ADDRESS, true, READER_RUNTIME_HASH, SOURCE_REVIEW_HASH)` | Configure reviewed execution source |
| `G` [Oracle.setSequencerFeed](CONTRACT_FUNCTIONS.md#zzzoracle) | `source: address`<br>`expectedCodeHash: bytes32`<br>`reviewHash: bytes32` | `setSequencerFeed(SOURCE_ADDRESS, EXPECTED_CODE_HASH, REVIEW_HASH)` | Configure sequencer outage guard |

<details>
<summary>Read functions and constants (28)</summary>

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `R` [Oracle.EXECUTION_PRICE_VERSION](CONTRACT_FUNCTIONS.md#zzzoracle) | None | `EXECUTION_PRICE_VERSION()` | Read execution pricing version |
| `R` [Oracle.FINGERPRINT_DOMAIN](CONTRACT_FUNCTIONS.md#zzzoracle) | None | `FINGERPRINT_DOMAIN()` | Read fingerprint domain |
| `R` [Oracle.MAX_DEVIATION_BPS](CONTRACT_FUNCTIONS.md#zzzoracle) | None | `MAX_DEVIATION_BPS()` | Read max deviation bps |
| `R` [Oracle.PRICING_VERSION](CONTRACT_FUNCTIONS.md#zzzoracle) | None | `PRICING_VERSION()` | Read pricing version |
| `R` [Oracle.SEQUENCER_GRACE](CONTRACT_FUNCTIONS.md#zzzoracle) | None | `SEQUENCER_GRACE()` | Read sequencer grace |
| `R` [Oracle.access](CONTRACT_FUNCTIONS.md#zzzoracle) | None | `access()` | Read access |
| `R` [Oracle.activePolicy](CONTRACT_FUNCTIONS.md#zzzoracle) | `input0: address` | `activePolicy(TARGET_ADDRESS)` | Read active policy |
| `R` [Oracle.activeSequencerPolicy](CONTRACT_FUNCTIONS.md#zzzoracle) | None | `activeSequencerPolicy()` | Read active sequencer policy |
| `R` [Oracle.contributionPricing](CONTRACT_FUNCTIONS.md#zzzoracle) | None | `contributionPricing()` | Read contribution pricing |
| `R` [Oracle.executionActive](CONTRACT_FUNCTIONS.md#zzzoracle) | None | `executionActive()` | Read transient execution presence |
| `R` [Oracle.executionBounds](CONTRACT_FUNCTIONS.md#zzzoracle) | `token: address` | `executionBounds(ETH_OR_FIXED_ZZZ_ADDRESS)` | Read captured execution bounds |
| `R` [Oracle.executionReferenceX96](CONTRACT_FUNCTIONS.md#zzzoracle) | `token0: address`<br>`token1: address` | `executionReferenceX96(0x0000000000000000000000000000000000000000, ZZZ_ADDRESS)` | Read captured price reference |
| `R` [Oracle.executionSourcePolicies](CONTRACT_FUNCTIONS.md#zzzoracle) | `input0: address` | `executionSourcePolicies(COMPOSITE_READER_ADDRESS)` | Read execution source policy |
| `R` [Oracle.executionSourceRevision](CONTRACT_FUNCTIONS.md#zzzoracle) | None | `executionSourceRevision()` | Read execution source revision |
| `R` [Oracle.policy](CONTRACT_FUNCTIONS.md#zzzoracle) | `id: bytes32` | `policy(PRICE_POLICY_ID)` | Read policy |
| `R` [Oracle.policyAt](CONTRACT_FUNCTIONS.md#zzzoracle) | `ordinal: uint256` | `policyAt(1)` | Read policy at |
| `R` [Oracle.policyCount](CONTRACT_FUNCTIONS.md#zzzoracle) | None | `policyCount()` | Read policy count |
| `R` [Oracle.price](CONTRACT_FUNCTIONS.md#zzzoracle) | `token: address` | `price(ZZZ_ADDRESS)` | Read price |
| `R` [Oracle.priceBounds](CONTRACT_FUNCTIONS.md#zzzoracle) | `token: address` | `priceBounds(ZZZ_ADDRESS)` | Read independent price bounds |
| `R` [Oracle.quote](CONTRACT_FUNCTIONS.md#zzzoracle) | `input: address`<br>`output: address`<br>`amount: uint256` | `quote(INPUT_ADDRESS, OUTPUT_ADDRESS, AMOUNT)` | Quote reviewed asset value |
| `R` [Oracle.referenceX96](CONTRACT_FUNCTIONS.md#zzzoracle) | `token0: address`<br>`token1: address` | `referenceX96(0x0000000000000000000000000000000000000000, ZZZ_ADDRESS)` | Read reference x96 |
| `R` [Oracle.sequencerFeed](CONTRACT_FUNCTIONS.md#zzzoracle) | None | `sequencerFeed()` | Read sequencer feed |
| `R` [Oracle.sequencerPolicies](CONTRACT_FUNCTIONS.md#zzzoracle) | `input0: bytes32` | `sequencerPolicies(SEQUENCER_POLICY_ID)` | Read sequencer policies |
| `R` [Oracle.sequencerPolicyAt](CONTRACT_FUNCTIONS.md#zzzoracle) | `ordinal: uint256` | `sequencerPolicyAt(1)` | Read sequencer policy at |
| `R` [Oracle.sequencerPolicyCount](CONTRACT_FUNCTIONS.md#zzzoracle) | None | `sequencerPolicyCount()` | Read sequencer policy count |
| `R` [Oracle.tokenDecimals](CONTRACT_FUNCTIONS.md#zzzoracle) | `token: address` | `tokenDecimals(ZZZ_ADDRESS)` | Read token decimals |
| `R` [Oracle.validateExecution](CONTRACT_FUNCTIONS.md#zzzoracle) | None | `validateExecution()` | Validate captured execution proof |
| `R` [Oracle.value](CONTRACT_FUNCTIONS.md#zzzoracle) | `token: address`<br>`amount: uint256` | `value(ZZZ_ADDRESS, AMOUNT)` | Value reviewed asset amount |

</details>

<details>
<summary>Contract-only calls: use the parent workflow (6)</summary>

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `M` [Oracle.afterSwap](CONTRACT_FUNCTIONS.md#zzzoracle) | None | `afterSwap()` | Verify exact swap transition |
| `M` [Oracle.beforeSwap](CONTRACT_FUNCTIONS.md#zzzoracle) | `core: address`<br>`stateView: address`<br>`poolId: bytes32`<br>`expectedAfter` [MarketState](#input-marketstate) | `beforeSwap(POOL_MANAGER_ADDRESS, STATE_VIEW_ADDRESS, EXECUTION_POOL_ID, ["POST_SWAP_SQRT_PRICE_X96", "POST_SWAP_TICK", "PROTOCOL_FEE", "LP_FEE", "POST_SWAP_LIQUIDITY"])` | Arm exact swap transition |
| `M` [Oracle.beginExecution](CONTRACT_FUNCTIONS.md#zzzoracle) | `zzz: address` | `beginExecution(ZZZ_ADDRESS)` | Begin pricing execution context |
| `M` [Oracle.beginManagerExecution](CONTRACT_FUNCTIONS.md#zzzoracle) | `zzz: address`<br>`destination: bytes32`<br>`borrowVault: bool` | `beginManagerExecution(ZZZ_ADDRESS, LP_DESTINATION_POOL_ID, AUTHENTICATED_VAULT_CALL)` | Begin manager execution context |
| `M` [Oracle.endExecution](CONTRACT_FUNCTIONS.md#zzzoracle) | None | `endExecution()` | End pricing execution context |
| `M` [Oracle.endManagerExecution](CONTRACT_FUNCTIONS.md#zzzoracle) | `owned: bool` | `endManagerExecution(RETURNED_OWNED_FLAG)` | End manager execution context |

</details>

<a id="zzzlpbalancer"></a>

#### LPBalancer

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `G` [LPBalancer.configureExecutionPools](CONTRACT_FUNCTIONS.md#zzzlpbalancer) | `pools: bytes32[]`<br>`reviewHash: bytes32` | `configureExecutionPools(["POOLS"], REVIEWED_ROUTE_ID)` | Configure reviewed execution venues |
| `G` [LPBalancer.configureSolver](CONTRACT_FUNCTIONS.md#zzzlpbalancer) | `iterations: uint8`<br>`gasLimit: uint32`<br>`reviewHash: bytes32` | `configureSolver(ITERATIONS, GAS_LIMIT, REVIEW_HASH)` | Configure bounded sizing solver |

<details>
<summary>Read functions and constants (19)</summary>

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `R` [LPBalancer.EXECUTION_PRICE_VERSION](CONTRACT_FUNCTIONS.md#zzzlpbalancer) | None | `EXECUTION_PRICE_VERSION()` | Read execution pricing version |
| `R` [LPBalancer.EXECUTION_QUALITY_VERSION](CONTRACT_FUNCTIONS.md#zzzlpbalancer) | None | `EXECUTION_QUALITY_VERSION()` | Read execution quality version |
| `R` [LPBalancer.LP_ROUTING_VERSION](CONTRACT_FUNCTIONS.md#zzzlpbalancer) | None | `LP_ROUTING_VERSION()` | Read lp routing version |
| `R` [LPBalancer.MAX_ADDITIONAL_LOSS_BPS](CONTRACT_FUNCTIONS.md#zzzlpbalancer) | None | `MAX_ADDITIONAL_LOSS_BPS()` | Read max additional loss bps |
| `R` [LPBalancer.MAX_EXECUTION_POOLS](CONTRACT_FUNCTIONS.md#zzzlpbalancer) | None | `MAX_EXECUTION_POOLS()` | Read max execution pools |
| `R` [LPBalancer.access](CONTRACT_FUNCTIONS.md#zzzlpbalancer) | None | `access()` | Read access |
| `R` [LPBalancer.additionalLossBps](CONTRACT_FUNCTIONS.md#zzzlpbalancer) | None | `additionalLossBps()` | Read additional loss bps |
| `R` [LPBalancer.balanceMath](CONTRACT_FUNCTIONS.md#zzzlpbalancer) | None | `balanceMath()` | Read balance math |
| `R` [LPBalancer.deploymentAmounts](CONTRACT_FUNCTIONS.md#zzzlpbalancer) | `current: uint160`<br>`lower: int24`<br>`upper: int24`<br>`amount0: uint256`<br>`amount1: uint256` | `deploymentAmounts(CURRENT, LOWER_TICK, UPPER_TICK, AMOUNT0, AMOUNT1)` | Read deployment amounts |
| `R` [LPBalancer.executionPoolAt](CONTRACT_FUNCTIONS.md#zzzlpbalancer) | `index: uint256` | `executionPoolAt(0)` | Read execution pool at |
| `R` [LPBalancer.executionPoolCount](CONTRACT_FUNCTIONS.md#zzzlpbalancer) | None | `executionPoolCount()` | Read execution pool count |
| `R` [LPBalancer.executionRevision](CONTRACT_FUNCTIONS.md#zzzlpbalancer) | None | `executionRevision()` | Read execution revision |
| `R` [LPBalancer.liquidityManager](CONTRACT_FUNCTIONS.md#zzzlpbalancer) | None | `liquidityManager()` | Read liquidity manager |
| `R` [LPBalancer.policyFingerprint](CONTRACT_FUNCTIONS.md#zzzlpbalancer) | `target: bytes32`<br>`venue: bytes32` | `policyFingerprint(POOL_ID, POOL_ID)` | Read policy fingerprint |
| `R` [LPBalancer.poolManager](CONTRACT_FUNCTIONS.md#zzzlpbalancer) | None | `poolManager()` | Read pool manager |
| `R` [LPBalancer.principalAmounts](CONTRACT_FUNCTIONS.md#zzzlpbalancer) | `id: uint256` | `principalAmounts(LP_TOKEN_ID)` | Read principal amounts |
| `R` [LPBalancer.quoteGasLimit](CONTRACT_FUNCTIONS.md#zzzlpbalancer) | None | `quoteGasLimit()` | Read quote gas limit |
| `R` [LPBalancer.searchIterations](CONTRACT_FUNCTIONS.md#zzzlpbalancer) | None | `searchIterations()` | Read search iterations |
| `R` [LPBalancer.stateView](CONTRACT_FUNCTIONS.md#zzzlpbalancer) | None | `stateView()` | Read state view |

</details>

<details>
<summary>Contract-only calls: use the parent workflow (6)</summary>

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `M` [LPBalancer.plan](CONTRACT_FUNCTIONS.md#zzzlpbalancer) | `target: bytes32`<br>`lower: int24`<br>`upper: int24`<br>`amount0: uint256`<br>`amount1: uint256` | `plan(TARGET, LOWER_TICK, UPPER_TICK, AMOUNT0, AMOUNT1)` | Plan bounded balancing operation |
| `M` [LPBalancer.planReplacement](CONTRACT_FUNCTIONS.md#zzzlpbalancer) | `target: bytes32`<br>`lower: int24`<br>`upper: int24`<br>`amount0: uint256`<br>`amount1: uint256`<br>`mainFloor: uint16`<br>`marks: uint256[4]` | `planReplacement(POOL_ID, LOWER_TICK, UPPER_TICK, AMOUNT0, AMOUNT1, MAIN_FLOOR, ["MARKS", "MARKS", "MARKS", "MARKS"])` | Plan replacement LP inventory |
| `M` [LPBalancer.quoteCandidate](CONTRACT_FUNCTIONS.md#zzzlpbalancer) | `key` [PoolKey](#input-poolkey)<br>`direction: bool`<br>`amount: uint256` | `quoteCandidate(["0x0000000000000000000000000000000000000000", "ZZZ_ADDRESS", "FEE", "TICK_SPACING", "0x0000000000000000000000000000000000000000"], DIRECTION, AMOUNT)` | Quote candidate execution venue |
| `M` [LPBalancer.quoteSwap](CONTRACT_FUNCTIONS.md#zzzlpbalancer) | `poolId: bytes32`<br>`direction: bool`<br>`amount: uint256` | `quoteSwap(EXECUTION_POOL_ID, DIRECTION, INPUT_RAW)` | Quote exact manager swap |
| `M` [LPBalancer.routePlan](CONTRACT_FUNCTIONS.md#zzzlpbalancer) | `x` [ZZZLPBalanceMath.Context](#input-zzzlpbalancemath-context)<br>`id: bytes32`<br>`direction: bool`<br>`requireActive: bool` | `routePlan(["TARGET", "SPOT", "LOWER", "UPPER", "AMOUNT0", "AMOUNT1", ["LOWER0", "UPPER0", "LOWER1", "UPPER1", "SCALE1", "REFERENCE_X96", "EXTRA_LOSS"], "MAIN_FLOOR", ["MARKS", "MARKS", "MARKS", "MARKS"]], POOL_ID, DIRECTION, REQUIRE_ACTIVE)` | Choose reviewed balancing route |
| `C` [LPBalancer.unlockCallback](CONTRACT_FUNCTIONS.md#zzzlpbalancer) | `data: bytes` | `unlockCallback(0x)` | Settle authenticated core callback |

</details>

<a id="zzzmigrationbudget"></a>

#### MigrationBudget

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `G` [MigrationBudget.setCompoundInterval](CONTRACT_FUNCTIONS.md#zzzmigrationbudget) | `poolId: bytes32`<br>`interval: uint32` | `setCompoundInterval(POOL_ID, 3600)` | Set standalone compounding interval |
| `G` [MigrationBudget.setLossLimits](CONTRACT_FUNCTIONS.md#zzzmigrationbudget) | `contribution: uint16`<br>`maintenance: uint16` | `setLossLimits(300, 300)` | Set contribution/maintenance loss limits |

<details>
<summary>Read functions and constants (42)</summary>

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `R` [MigrationBudget.DEFAULT_COMPOUND_INTERVAL](CONTRACT_FUNCTIONS.md#zzzmigrationbudget) | None | `DEFAULT_COMPOUND_INTERVAL()` | Read default compound interval |
| `R` [MigrationBudget.EMERGENCY_REBALANCE_VERSION](CONTRACT_FUNCTIONS.md#zzzmigrationbudget) | None | `EMERGENCY_REBALANCE_VERSION()` | Read emergency rebalance version |
| `R` [MigrationBudget.IDLE_COMPOUNDING_VERSION](CONTRACT_FUNCTIONS.md#zzzmigrationbudget) | None | `IDLE_COMPOUNDING_VERSION()` | Read idle compounding version |
| `R` [MigrationBudget.MAX_LOSS_BPS](CONTRACT_FUNCTIONS.md#zzzmigrationbudget) | None | `MAX_LOSS_BPS()` | Read max loss bps |
| `R` [MigrationBudget.REBALANCE_CONFIRMATION_VERSION](CONTRACT_FUNCTIONS.md#zzzmigrationbudget) | None | `REBALANCE_CONFIRMATION_VERSION()` | Read rebalance confirmation version |
| `R` [MigrationBudget.RESIDUAL_REINVEST_VERSION](CONTRACT_FUNCTIONS.md#zzzmigrationbudget) | None | `RESIDUAL_REINVEST_VERSION()` | Read residual reinvest capability |
| `R` [MigrationBudget.access](CONTRACT_FUNCTIONS.md#zzzmigrationbudget) | None | `access()` | Read access |
| `R` [MigrationBudget.assertDeployed](CONTRACT_FUNCTIONS.md#zzzmigrationbudget) | `id: uint256` | `assertDeployed(BUCKET_ID)` | Read assert deployed |
| `R` [MigrationBudget.assertIdle](CONTRACT_FUNCTIONS.md#zzzmigrationbudget) | `id: uint256` | `assertIdle(BUCKET_ID)` | Read assert idle |
| `R` [MigrationBudget.assertIdleLoss](CONTRACT_FUNCTIONS.md#zzzmigrationbudget) | `id: uint256`<br>`beforeValue: uint256` | `assertIdleLoss(BUCKET_ID, BEFORE_VALUE)` | Read assert idle loss |
| `R` [MigrationBudget.assertPut](CONTRACT_FUNCTIONS.md#zzzmigrationbudget) | `id: uint256`<br>`a0: uint256`<br>`a1: uint256`<br>`spent0: uint256`<br>`spent1: uint256`<br>`before0: uint256`<br>`before1: uint256` | `assertPut(BUCKET_ID, A0, A1, SPENT0, SPENT1, BEFORE0, BEFORE1)` | Read assert put |
| `R` [MigrationBudget.balanceContext](CONTRACT_FUNCTIONS.md#zzzmigrationbudget) | `id: uint256` | `balanceContext(BUCKET_ID)` | Read balance context |
| `R` [MigrationBudget.compositionEpoch](CONTRACT_FUNCTIONS.md#zzzmigrationbudget) | `input0: uint256` | `compositionEpoch(BUCKET_ID)` | Read composition epoch |
| `R` [MigrationBudget.compoundInterval](CONTRACT_FUNCTIONS.md#zzzmigrationbudget) | `poolId: bytes32` | `compoundInterval(POOL_ID)` | Read compound interval |
| `R` [MigrationBudget.compoundReady](CONTRACT_FUNCTIONS.md#zzzmigrationbudget) | `id: uint256` | `compoundReady(BUCKET_ID)` | Read compound ready |
| `R` [MigrationBudget.contributionLossBps](CONTRACT_FUNCTIONS.md#zzzmigrationbudget) | None | `contributionLossBps()` | Read contribution loss bps |
| `R` [MigrationBudget.emergencyActive](CONTRACT_FUNCTIONS.md#zzzmigrationbudget) | None | `emergencyActive()` | Read emergency active |
| `R` [MigrationBudget.emergencyBucket](CONTRACT_FUNCTIONS.md#zzzmigrationbudget) | None | `emergencyBucket()` | Read emergency bucket |
| `R` [MigrationBudget.emergencyChecks](CONTRACT_FUNCTIONS.md#zzzmigrationbudget) | None | `emergencyChecks()` | Read emergency checks |
| `R` [MigrationBudget.emergencyFingerprint](CONTRACT_FUNCTIONS.md#zzzmigrationbudget) | None | `emergencyFingerprint()` | Read emergency fingerprint |
| `R` [MigrationBudget.historicalCompoundValue](CONTRACT_FUNCTIONS.md#zzzmigrationbudget) | `id: uint256` | `historicalCompoundValue(BUCKET_ID)` | Read zero compatibility sentinel |
| `R` [MigrationBudget.idleValue](CONTRACT_FUNCTIONS.md#zzzmigrationbudget) | `id: uint256` | `idleValue(BUCKET_ID)` | Read idle value |
| `R` [MigrationBudget.lastCompound](CONTRACT_FUNCTIONS.md#zzzmigrationbudget) | `input0: uint256` | `lastCompound(BUCKET_ID)` | Read last compound |
| `R` [MigrationBudget.maintenanceBucket](CONTRACT_FUNCTIONS.md#zzzmigrationbudget) | None | `maintenanceBucket()` | Read maintenance bucket |
| `R` [MigrationBudget.maintenanceLossBps](CONTRACT_FUNCTIONS.md#zzzmigrationbudget) | None | `maintenanceLossBps()` | Read maintenance loss bps |
| `R` [MigrationBudget.maintenancePrices](CONTRACT_FUNCTIONS.md#zzzmigrationbudget) | None | `maintenancePrices()` | Read maintenance prices |
| `R` [MigrationBudget.mintTarget](CONTRACT_FUNCTIONS.md#zzzmigrationbudget) | `id: uint256` | `mintTarget(BUCKET_ID)` | Read mint target |
| `R` [MigrationBudget.nav](CONTRACT_FUNCTIONS.md#zzzmigrationbudget) | `id: uint256` | `nav(BUCKET_ID)` | Read nav |
| `R` [MigrationBudget.poolTokens](CONTRACT_FUNCTIONS.md#zzzmigrationbudget) | `poolId: bytes32` | `poolTokens(POOL_ID)` | Read pool tokens |
| `R` [MigrationBudget.validateCanonicalWriter](CONTRACT_FUNCTIONS.md#zzzmigrationbudget) | `caller: address` | `validateCanonicalWriter(CALLER_ADDRESS)` | Read validate canonical writer |
| `R` [MigrationBudget.validateEmergency](CONTRACT_FUNCTIONS.md#zzzmigrationbudget) | `bucket: uint256` | `validateEmergency(BUCKET_ID)` | Read validate emergency |
| `R` [MigrationBudget.validateHolderExit](CONTRACT_FUNCTIONS.md#zzzmigrationbudget) | `id: uint256`<br>`migrationCaller: address` | `validateHolderExit(BUCKET_ID, MIGRATION_CALLER_ADDRESS)` | Read validate holder exit |
| `R` [MigrationBudget.validateLPReceiver](CONTRACT_FUNCTIONS.md#zzzmigrationbudget) | `sender: address` | `validateLPReceiver(SENDER_ADDRESS)` | Read validate lpreceiver |
| `R` [MigrationBudget.validateMove](CONTRACT_FUNCTIONS.md#zzzmigrationbudget) | `id: uint256`<br>`nextPool: bytes32`<br>`minimumLiquidity: uint128` | `validateMove(BUCKET_ID, POOL_ID, MINIMUM_LIQUIDITY)` | Read validate move |
| `R` [MigrationBudget.validateNativeSender](CONTRACT_FUNCTIONS.md#zzzmigrationbudget) | `sender: address` | `validateNativeSender(SENDER_ADDRESS)` | Read validate native sender |
| `R` [MigrationBudget.validateOwner](CONTRACT_FUNCTIONS.md#zzzmigrationbudget) | `id: uint256`<br>`caller: address`<br>`minted: bool`<br>`activation: bool` | `validateOwner(NFT_ID, CALLER_ADDRESS, MINTED, ACTIVATION)` | Read validate owner |
| `R` [MigrationBudget.validateRebalance](CONTRACT_FUNCTIONS.md#zzzmigrationbudget) | `id: uint256`<br>`minimumLiquidity: uint128` | `validateRebalance(BUCKET_ID, MINIMUM_LIQUIDITY)` | Read validate rebalance |
| `R` [MigrationBudget.validateReservation](CONTRACT_FUNCTIONS.md#zzzmigrationbudget) | `poolId: bytes32`<br>`bucket: uint256` | `validateReservation(POOL_ID, BUCKET_ID)` | Read validate reservation |
| `R` [MigrationBudget.validateResidualClose](CONTRACT_FUNCTIONS.md#zzzmigrationbudget) | `id: uint256` | `validateResidualClose(BUCKET_ID)` | Read validate residual close |
| `R` [MigrationBudget.validateUnwind](CONTRACT_FUNCTIONS.md#zzzmigrationbudget) | `id: uint256` | `validateUnwind(BUCKET_ID)` | Read validate unwind |
| `R` [MigrationBudget.valueBucket](CONTRACT_FUNCTIONS.md#zzzmigrationbudget) | `bucket: uint256`<br>`amount0: uint256`<br>`amount1: uint256` | `valueBucket(BUCKET_ID, AMOUNT0, AMOUNT1)` | Read value bucket |
| `R` [MigrationBudget.vault](CONTRACT_FUNCTIONS.md#zzzmigrationbudget) | None | `vault()` | Read vault |

</details>

<details>
<summary>Contract-only calls: use the parent workflow (8)</summary>

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `M` [MigrationBudget.beginEmergency](CONTRACT_FUNCTIONS.md#zzzmigrationbudget) | `bucket: uint256`<br>`checks: uint8` | `beginEmergency(BUCKET_ID, 31)` | Begin reviewed emergency context |
| `M` [MigrationBudget.checkpoint](CONTRACT_FUNCTIONS.md#zzzmigrationbudget) | `id: uint256`<br>`phase: uint8` | `checkpoint(BUCKET_ID, PHASE)` | Capture maintenance valuation |
| `M` [MigrationBudget.contributionNav](CONTRACT_FUNCTIONS.md#zzzmigrationbudget) | `id: uint256` | `contributionNav(BUCKET_ID)` | Measure incumbent attributed NAV |
| `M` [MigrationBudget.contributionResult](CONTRACT_FUNCTIONS.md#zzzmigrationbudget) | `bucket: uint256`<br>`inputUSD: uint256`<br>`supply: uint256`<br>`incumbentNAV: uint256`<br>`incumbentDeployed: uint256`<br>`deployed: uint256`<br>`idle: uint256`<br>`limits: uint32` | `contributionResult(BUCKET_ID, INPUT_USD, SUPPLY, INCUMBENT_NAV, INCUMBENT_DEPLOYED, DEPLOYED, IDLE, LIMITS)` | Verify contribution deployment result |
| `M` [MigrationBudget.endEmergency](CONTRACT_FUNCTIONS.md#zzzmigrationbudget) | None | `endEmergency()` | Close emergency operation context |
| `M` [MigrationBudget.importComposition](CONTRACT_FUNCTIONS.md#zzzmigrationbudget) | `id: uint256`<br>`epoch: uint64` | `importComposition(BUCKET_ID, EPOCH)` | Import physical portfolio accounting |
| `M` [MigrationBudget.recordComposition](CONTRACT_FUNCTIONS.md#zzzmigrationbudget) | `id: uint256` | `recordComposition(BUCKET_ID)` | Record physical portfolio accounting |
| `M` [MigrationBudget.validateContribution](CONTRACT_FUNCTIONS.md#zzzmigrationbudget) | `id: uint256`<br>`bucket: uint256`<br>`inputUSD: uint256`<br>`inputTotal: uint256`<br>`minimumLiquidity: uint128`<br>`activation: bool` | `validateContribution(NFT_ID, BUCKET_ID, INPUT_USD, INPUT_TOTAL, MINIMUM_LIQUIDITY, ACTIVATION)` | Verify isolated contribution floors |

</details>

<a id="calls-revenue"></a>

### LP rewards, royalties and claims

<a id="zzzfeecontroller"></a>

#### FeeController

<details>
<summary>Read functions and constants (9)</summary>

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `R` [FeeController.FEE_INTAKE_VERSION](CONTRACT_FUNCTIONS.md#zzzfeecontroller) | None | `FEE_INTAKE_VERSION()` | Read fee intake version |
| `R` [FeeController.access](CONTRACT_FUNCTIONS.md#zzzfeecontroller) | None | `access()` | Read access |
| `R` [FeeController.accounted](CONTRACT_FUNCTIONS.md#zzzfeecontroller) | `input0: address` | `accounted(TARGET_ADDRESS)` | Read accounted |
| `R` [FeeController.buybackBalance](CONTRACT_FUNCTIONS.md#zzzfeecontroller) | `input0: address` | `buybackBalance(TARGET_ADDRESS)` | Read buyback balance |
| `R` [FeeController.canonicalBucketRecord](CONTRACT_FUNCTIONS.md#zzzfeecontroller) | `id: uint256`<br>`asset: address` | `canonicalBucketRecord(BUCKET_ID, ASSET_ADDRESS)` | Read canonical bucket record |
| `R` [FeeController.canonicalModule](CONTRACT_FUNCTIONS.md#zzzfeecontroller) | None | `canonicalModule()` | Read canonical module |
| `R` [FeeController.canonicalState](CONTRACT_FUNCTIONS.md#zzzfeecontroller) | None | `canonicalState()` | Read canonical state |
| `R` [FeeController.compoundBalance](CONTRACT_FUNCTIONS.md#zzzfeecontroller) | `input0: uint256`<br>`input1: address` | `compoundBalance(BUCKET_ID, TARGET_ADDRESS)` | Read compound balance |
| `R` [FeeController.dust](CONTRACT_FUNCTIONS.md#zzzfeecontroller) | `input0: uint256`<br>`input1: address` | `dust(BUCKET_ID, TARGET_ADDRESS)` | Read dust |

</details>

<details>
<summary>Contract-only calls: use the parent workflow (8)</summary>

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `M` [FeeController.allocate](CONTRACT_FUNCTIONS.md#zzzfeecontroller) | `id: uint256`<br>`token: address`<br>`amount: uint256`<br>`value: wei` (separate) | `allocate(BUCKET_ID, ZZZ_ADDRESS, AMOUNT); value=SETTLEMENT_WEI wei` | Split actual harvested fees |
| `M` [FeeController.canonicalBarrier](CONTRACT_FUNCTIONS.md#zzzfeecontroller) | None | `canonicalBarrier()` | Set canonical accounting barrier |
| `M` [FeeController.canonicalFlush](CONTRACT_FUNCTIONS.md#zzzfeecontroller) | `id: uint256`<br>`asset: address` | `canonicalFlush(BUCKET_ID, ASSET_ADDRESS)` | Flush captured accounting dust |
| `M` [FeeController.canonicalSend](CONTRACT_FUNCTIONS.md#zzzfeecontroller) | `asset: address`<br>`destination: address`<br>`amount: uint256` | `canonicalSend(ASSET_ADDRESS, DESTINATION_ADDRESS, AMOUNT)` | Send authenticated canonical backing |
| `M` [FeeController.canonicalWrite](CONTRACT_FUNCTIONS.md#zzzfeecontroller) | `kind: uint8`<br>`record: bytes` | `canonicalWrite(KIND, RECORD)` | Write authenticated imported accounting |
| `M` [FeeController.flushDust](CONTRACT_FUNCTIONS.md#zzzfeecontroller) | `id: uint256`<br>`token: address` | `flushDust(BUCKET_ID, ZZZ_ADDRESS)` | Settle incumbent fee dust |
| `M` [FeeController.releaseBuyback](CONTRACT_FUNCTIONS.md#zzzfeecontroller) | `token: address`<br>`amount: uint256` | `releaseBuyback(ZZZ_ADDRESS, AMOUNT)` | Release designated buyback reserve |
| `M` [FeeController.releaseCompound](CONTRACT_FUNCTIONS.md#zzzfeecontroller) | `id: uint256`<br>`token: address` | `releaseCompound(BUCKET_ID, ZZZ_ADDRESS)` | Release designated compound reserve |

</details>

<a id="zzzmembership"></a>

#### Membership

<details>
<summary>Read functions and constants (7)</summary>

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `R` [Membership.access](CONTRACT_FUNCTIONS.md#zzzmembership) | None | `access()` | Read access |
| `R` [Membership.canonicalAssetCount](CONTRACT_FUNCTIONS.md#zzzmembership) | None | `canonicalAssetCount()` | Read canonical asset count |
| `R` [Membership.canonicalCount](CONTRACT_FUNCTIONS.md#zzzmembership) | None | `canonicalCount()` | Read canonical count |
| `R` [Membership.canonicalExport](CONTRACT_FUNCTIONS.md#zzzmembership) | `row: uint256` | `canonicalExport(0)` | Read canonical export |
| `R` [Membership.canonicalValidate](CONTRACT_FUNCTIONS.md#zzzmembership) | None | `canonicalValidate()` | Validate imported classified backing |
| `R` [Membership.eligible](CONTRACT_FUNCTIONS.md#zzzmembership) | `input0: uint256` | `eligible(NFT_ID)` | Read eligible |
| `R` [Membership.totalEligible](CONTRACT_FUNCTIONS.md#zzzmembership) | None | `totalEligible()` | Read total eligible |

</details>

<details>
<summary>Contract-only calls: use the parent workflow (6)</summary>

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `M` [Membership.activate](CONTRACT_FUNCTIONS.md#zzzmembership) | `id: uint256` | `activate(NFT_ID)` | Register equal collective membership |
| `M` [Membership.canonicalActivate](CONTRACT_FUNCTIONS.md#zzzmembership) | None | `canonicalActivate()` | Activate imported ledger state |
| `M` [Membership.canonicalCapture](CONTRACT_FUNCTIONS.md#zzzmembership) | None | `canonicalCapture()` | Capture classified ledger backing |
| `M` [Membership.canonicalImport](CONTRACT_FUNCTIONS.md#zzzmembership) | `row: uint256`<br>`record: bytes` | `canonicalImport(0, RECORD)` | Import authenticated accounting row |
| `M` [Membership.canonicalSettle](CONTRACT_FUNCTIONS.md#zzzmembership) | None | `canonicalSettle()` | Settle captured reward indexes |
| `M` [Membership.settleDust](CONTRACT_FUNCTIONS.md#zzzmembership) | None | `settleDust()` | Settle pre-membership fee dust |

</details>

<a id="zzzrewards"></a>

#### Rewards

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `B` [Rewards.addAsset](CONTRACT_FUNCTIONS.md#zzzrewards) | `token: address` | `addAsset(ZZZ_TOKEN_ADDRESS)` | Bind fixed ZZZ book |
| `B` [Rewards.bindConverter](CONTRACT_FUNCTIONS.md#zzzrewards) | `candidate: address` | `bindConverter(CANDIDATE_ADDRESS)` | Bind conversion implementation once |
| `H` [Rewards.claim](CONTRACT_FUNCTIONS.md#zzzrewards) | `id: uint256`<br>`token: address` | `claim(NFT_ID, 0x0000000000000000000000000000000000000000)` | Claim current owner's rewards |
| `K` [Rewards.convertBatch](CONTRACT_FUNCTIONS.md#zzzrewards) | `token: address`<br>`ids: uint256[]`<br>`routeId: bytes32`<br>`minimumETH: uint256`<br>`deadline: uint256` | `convertBatch(ZZZ_ADDRESS, ["IDS"], REVIEWED_ROUTE_ID, MINIMUM_ETH_WEI, UNIX_DEADLINE)` | Convert earned balances proportionally |

<details>
<summary>Read functions and constants (17)</summary>

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `R` [Rewards.LP_ALLOCATION_VERSION](CONTRACT_FUNCTIONS.md#zzzrewards) | None | `LP_ALLOCATION_VERSION()` | Read LP allocation version |
| `R` [Rewards.MAX_ASSETS](CONTRACT_FUNCTIONS.md#zzzrewards) | None | `MAX_ASSETS()` | Read max assets |
| `R` [Rewards.MAX_CONVERSION_NFTS](CONTRACT_FUNCTIONS.md#zzzrewards) | None | `MAX_CONVERSION_NFTS()` | Read max conversion nfts |
| `R` [Rewards.MAX_ERC20_ASSETS](CONTRACT_FUNCTIONS.md#zzzrewards) | None | `MAX_ERC20_ASSETS()` | Read max erc20 assets |
| `R` [Rewards.access](CONTRACT_FUNCTIONS.md#zzzrewards) | None | `access()` | Read access |
| `R` [Rewards.allocationTree](CONTRACT_FUNCTIONS.md#zzzrewards) | `bucket: uint256` | `allocationTree(0)` | Read reward tree totals |
| `R` [Rewards.assetCount](CONTRACT_FUNCTIONS.md#zzzrewards) | None | `assetCount()` | Read asset count |
| `R` [Rewards.assets](CONTRACT_FUNCTIONS.md#zzzrewards) | `input0: uint256` | `assets(0)` | Read assets |
| `R` [Rewards.canonicalModule](CONTRACT_FUNCTIONS.md#zzzrewards) | None | `canonicalModule()` | Read fixed LP codec |
| `R` [Rewards.claimable](CONTRACT_FUNCTIONS.md#zzzrewards) | `id: uint256`<br>`token: address` | `claimable(NFT_ID, ZZZ_ADDRESS)` | Read funded claimable balance |
| `R` [Rewards.claimableComponents](CONTRACT_FUNCTIONS.md#zzzrewards) | `id: uint256`<br>`token: address` | `claimableComponents(NFT_ID, 0x0000000000000000000000000000000000000000)` | Read whole LP components |
| `R` [Rewards.converter](CONTRACT_FUNCTIONS.md#zzzrewards) | None | `converter()` | Read converter |
| `R` [Rewards.directLiabilities](CONTRACT_FUNCTIONS.md#zzzrewards) | `input0: address` | `directLiabilities(0x0000000000000000000000000000000000000000)` | Read direct credit liabilities |
| `R` [Rewards.isAsset](CONTRACT_FUNCTIONS.md#zzzrewards) | `input0: address` | `isAsset(TARGET_ADDRESS)` | Read is asset |
| `R` [Rewards.liabilities](CONTRACT_FUNCTIONS.md#zzzrewards) | `input0: address` | `liabilities(TARGET_ADDRESS)` | Read liabilities |
| `R` [Rewards.orphaned](CONTRACT_FUNCTIONS.md#zzzrewards) | `input0: address` | `orphaned(TARGET_ADDRESS)` | Read orphaned |
| `R` [Rewards.rewardBucket](CONTRACT_FUNCTIONS.md#zzzrewards) | `input0: uint256` | `rewardBucket(NFT_ID)` | Read enrolled reward bucket |

</details>

<details>
<summary>Contract-only calls: use the parent workflow (10)</summary>

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `M` [Rewards.canonicalBarrier](CONTRACT_FUNCTIONS.md#zzzrewards) | None | `canonicalBarrier()` | Check frozen callback barrier |
| `M` [Rewards.canonicalNode](CONTRACT_FUNCTIONS.md#zzzrewards) | `node: uint256` | `canonicalNode(1)` | Read raw allocation node |
| `M` [Rewards.canonicalSeed](CONTRACT_FUNCTIONS.md#zzzrewards) | `id: uint256` | `canonicalSeed(NFT_ID)` | Read exact NFT seed |
| `M` [Rewards.canonicalSend](CONTRACT_FUNCTIONS.md#zzzrewards) | `token: address`<br>`destination: address`<br>`amount: uint256` | `canonicalSend(0x0000000000000000000000000000000000000000, PEER_CANONICAL_MODULE_ADDRESS, CAPTURED_BACKING_WEI)` | Send reviewed canonical backing |
| `M` [Rewards.canonicalWrite](CONTRACT_FUNCTIONS.md#zzzrewards) | `kind: uint8`<br>`record: bytes` | `canonicalWrite(1, SOURCE_AUTHENTICATED_SEED_BYTES)` | Restore typed LP record |
| `M` [Rewards.claimFor](CONTRACT_FUNCTIONS.md#zzzrewards) | `id: uint256`<br>`token: address`<br>`owner: address` | `claimFor(NFT_ID, 0x0000000000000000000000000000000000000000, OWNER_ADDRESS)` | Forward authenticated owner claim |
| `M` [Rewards.creditCanonicalCutoff](CONTRACT_FUNCTIONS.md#zzzrewards) | `bucketId: uint256`<br>`token: address`<br>`personal: uint256`<br>`shared: uint256`<br>`value: wei` (separate) | `creditCanonicalCutoff(BUCKET_ID, ZZZ_ADDRESS, PERSONAL, SHARED); value=SETTLEMENT_WEI wei` | Credit captured cutoff rewards |
| `M` [Rewards.creditPool](CONTRACT_FUNCTIONS.md#zzzrewards) | `bucketId: uint256`<br>`token: address`<br>`personal: uint256`<br>`shared: uint256`<br>`value: wei` (separate) | `creditPool(BUCKET_ID, ZZZ_ADDRESS, PERSONAL, SHARED); value=SETTLEMENT_WEI wei` | Credit funded LP rewards |
| `M` [Rewards.syncMembership](CONTRACT_FUNCTIONS.md#zzzrewards) | `id: uint256` | `syncMembership(NFT_ID)` | Enroll one collective share |
| `M` [Rewards.syncShares](CONTRACT_FUNCTIONS.md#zzzrewards) | `id: uint256` | `syncShares(NFT_ID)` | Synchronize authenticated LP shares |

</details>

<a id="zzzroyaltyrewards"></a>

#### RoyaltyRewards

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `P` [RoyaltyRewards.sync](CONTRACT_FUNCTIONS.md#zzzroyaltyrewards) | `asset: address` | `sync(ASSET_ADDRESS)` | Synchronize actual royalty receipts |
| `P` [RoyaltyRewards.syncAll](CONTRACT_FUNCTIONS.md#zzzroyaltyrewards) | None | `syncAll()` | Synchronize all admitted currencies |
| `G` [RoyaltyRewards.allocateUnallocated](CONTRACT_FUNCTIONS.md#zzzroyaltyrewards) | `asset: address`<br>`amount: uint256`<br>`reviewHash: bytes32` | `allocateUnallocated(ADMITTED_ROYALTY_ASSET, UNALLOCATED_RAW_AMOUNT, REVIEW_HASH)` | Allocate reviewed original-currency royalties |
| `H` [RoyaltyRewards.claim](CONTRACT_FUNCTIONS.md#zzzroyaltyrewards) | `id: uint256`<br>`asset: address` | `claim(NFT_ID, 0x0000000000000000000000000000000000000000)` | Claim current owner's rewards |
| `P` [RoyaltyRewards.forwardLate](CONTRACT_FUNCTIONS.md#zzzroyaltyrewards) | `asset: address` | `forwardLate(ASSET_ADDRESS)` | Forward receipts to successor |
| `P` [RoyaltyRewards.fund](CONTRACT_FUNCTIONS.md#zzzroyaltyrewards) | `asset: address`<br>`amount: uint256` | `fund(ASSET_ADDRESS, AMOUNT)` | Fund actual received royalties |
| `G` [RoyaltyRewards.allocateAllUnallocated](CONTRACT_FUNCTIONS.md#zzzroyaltyrewards) | `asset: address`<br>`reviewHash: bytes32` | `allocateAllUnallocated(ADMITTED_ROYALTY_ASSET, REVIEW_HASH)` | Allocate all unallocated royalties |

<details>
<summary>Read functions and constants (38)</summary>

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `R` [RoyaltyRewards.ACTIVATION_WINDOW](CONTRACT_FUNCTIONS.md#zzzroyaltyrewards) | None | `ACTIVATION_WINDOW()` | Read activation grace duration |
| `R` [RoyaltyRewards.MAX_ASSETS](CONTRACT_FUNCTIONS.md#zzzroyaltyrewards) | None | `MAX_ASSETS()` | Read max assets |
| `R` [RoyaltyRewards.MAX_ERC20_ASSETS](CONTRACT_FUNCTIONS.md#zzzroyaltyrewards) | None | `MAX_ERC20_ASSETS()` | Read max erc20 assets |
| `R` [RoyaltyRewards.ROYALTY_ALLOCATION_VERSION](CONTRACT_FUNCTIONS.md#zzzroyaltyrewards) | None | `ROYALTY_ALLOCATION_VERSION()` | Read royalty allocation version |
| `R` [RoyaltyRewards.ROYALTY_RECOVERY_VERSION](CONTRACT_FUNCTIONS.md#zzzroyaltyrewards) | None | `ROYALTY_RECOVERY_VERSION()` | Read royalty recovery version |
| `R` [RoyaltyRewards.ROYALTY_SETTLEMENT_VERSION](CONTRACT_FUNCTIONS.md#zzzroyaltyrewards) | None | `ROYALTY_SETTLEMENT_VERSION()` | Read original-currency capability |
| `R` [RoyaltyRewards.accounted](CONTRACT_FUNCTIONS.md#zzzroyaltyrewards) | `asset: address` | `accounted(TARGET_ADDRESS)` | Read accounted |
| `R` [RoyaltyRewards.accrued](CONTRACT_FUNCTIONS.md#zzzroyaltyrewards) | `input0: uint256`<br>`input1: address` | `accrued(NFT_ID, TARGET_ADDRESS)` | Read accrued |
| `R` [RoyaltyRewards.activationCount](CONTRACT_FUNCTIONS.md#zzzroyaltyrewards) | None | `activationCount()` | Read activation count |
| `R` [RoyaltyRewards.activationOrdinal](CONTRACT_FUNCTIONS.md#zzzroyaltyrewards) | `input0: uint256` | `activationOrdinal(NFT_ID)` | Read activation ordinal |
| `R` [RoyaltyRewards.allocationCursor](CONTRACT_FUNCTIONS.md#zzzroyaltyrewards) | `asset: address` | `allocationCursor(ADMITTED_ROYALTY_ASSET)` | Read currency rounding cursor |
| `R` [RoyaltyRewards.assetCapacity](CONTRACT_FUNCTIONS.md#zzzroyaltyrewards) | None | `assetCapacity()` | Read operating currency capacity |
| `R` [RoyaltyRewards.assetCount](CONTRACT_FUNCTIONS.md#zzzroyaltyrewards) | None | `assetCount()` | Read asset count |
| `R` [RoyaltyRewards.assets](CONTRACT_FUNCTIONS.md#zzzroyaltyrewards) | `input0: uint256` | `assets(0)` | Read assets |
| `R` [RoyaltyRewards.canonicalAssetCount](CONTRACT_FUNCTIONS.md#zzzroyaltyrewards) | None | `canonicalAssetCount()` | Read canonical asset count |
| `R` [RoyaltyRewards.canonicalBacking](CONTRACT_FUNCTIONS.md#zzzroyaltyrewards) | `i: uint256` | `canonicalBacking(0)` | Read canonical backing |
| `R` [RoyaltyRewards.canonicalController](CONTRACT_FUNCTIONS.md#zzzroyaltyrewards) | None | `canonicalController()` | Read canonical controller |
| `R` [RoyaltyRewards.canonicalCount](CONTRACT_FUNCTIONS.md#zzzroyaltyrewards) | None | `canonicalCount()` | Read canonical count |
| `R` [RoyaltyRewards.canonicalExport](CONTRACT_FUNCTIONS.md#zzzroyaltyrewards) | `row: uint256` | `canonicalExport(0)` | Read canonical export |
| `R` [RoyaltyRewards.canonicalValidate](CONTRACT_FUNCTIONS.md#zzzroyaltyrewards) | None | `canonicalValidate()` | Validate imported classified backing |
| `R` [RoyaltyRewards.claimable](CONTRACT_FUNCTIONS.md#zzzroyaltyrewards) | `id: uint256`<br>`asset: address` | `claimable(NFT_ID, ASSET_ADDRESS)` | Read funded claimable balance |
| `R` [RoyaltyRewards.effectiveEligibleCount](CONTRACT_FUNCTIONS.md#zzzroyaltyrewards) | `asset: address` | `effectiveEligibleCount(ADMITTED_ROYALTY_ASSET)` | Read effective eligible prefix |
| `R` [RoyaltyRewards.eligibleCount](CONTRACT_FUNCTIONS.md#zzzroyaltyrewards) | `asset: address` | `eligibleCount(TARGET_ADDRESS)` | Read eligible count |
| `R` [RoyaltyRewards.eligibleFor](CONTRACT_FUNCTIONS.md#zzzroyaltyrewards) | `id: uint256`<br>`asset: address` | `eligibleFor(NFT_ID, ASSET_ADDRESS)` | Read eligible for |
| `R` [RoyaltyRewards.eligibleWeight](CONTRACT_FUNCTIONS.md#zzzroyaltyrewards) | `asset: address` | `eligibleWeight(TARGET_ADDRESS)` | Read eligible weight |
| `R` [RoyaltyRewards.isAsset](CONTRACT_FUNCTIONS.md#zzzroyaltyrewards) | `input0: address` | `isAsset(TARGET_ADDRESS)` | Read is asset |
| `R` [RoyaltyRewards.liabilities](CONTRACT_FUNCTIONS.md#zzzroyaltyrewards) | `input0: address` | `liabilities(TARGET_ADDRESS)` | Read liabilities |
| `R` [RoyaltyRewards.mintEnd](CONTRACT_FUNCTIONS.md#zzzroyaltyrewards) | None | `mintEnd()` | Read official sale end |
| `R` [RoyaltyRewards.mintEndRevision](CONTRACT_FUNCTIONS.md#zzzroyaltyrewards) | None | `mintEndRevision()` | Read sale review revision |
| `R` [RoyaltyRewards.nft](CONTRACT_FUNCTIONS.md#zzzroyaltyrewards) | None | `nft()` | Read nft |
| `R` [RoyaltyRewards.openingPool](CONTRACT_FUNCTIONS.md#zzzroyaltyrewards) | `input0: address` | `openingPool(ADMITTED_ROYALTY_ASSET)` | Read initial royalty pool |
| `R` [RoyaltyRewards.orphaned](CONTRACT_FUNCTIONS.md#zzzroyaltyrewards) | `input0: address` | `orphaned(TARGET_ADDRESS)` | Read orphaned |
| `R` [RoyaltyRewards.pending](CONTRACT_FUNCTIONS.md#zzzroyaltyrewards) | `asset: address` | `pending(ASSET_ADDRESS)` | Read unprocessed royalty receipts |
| `R` [RoyaltyRewards.royaltiesOpen](CONTRACT_FUNCTIONS.md#zzzroyaltyrewards) | None | `royaltiesOpen()` | Check royalty claim opening |
| `R` [RoyaltyRewards.royaltiesOpenAt](CONTRACT_FUNCTIONS.md#zzzroyaltyrewards) | None | `royaltiesOpenAt()` | Read royalty opening time |
| `R` [RoyaltyRewards.ticketStart](CONTRACT_FUNCTIONS.md#zzzroyaltyrewards) | `input0: uint256` | `ticketStart(NFT_ID)` | Read raw ticket start |
| `R` [RoyaltyRewards.totalWeight](CONTRACT_FUNCTIONS.md#zzzroyaltyrewards) | None | `totalWeight()` | Read total weight |
| `R` [RoyaltyRewards.weightOf](CONTRACT_FUNCTIONS.md#zzzroyaltyrewards) | `input0: uint256` | `weightOf(NFT_ID)` | Read weight of |

</details>

<details>
<summary>Contract-only calls: use the parent workflow (15)</summary>

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `M` [RoyaltyRewards.activate](CONTRACT_FUNCTIONS.md#zzzroyaltyrewards) | `id: uint256`<br>`weight: uint256` | `activate(NFT_ID, WEIGHT)` | Register activated royalty weight |
| `M` [RoyaltyRewards.addAsset](CONTRACT_FUNCTIONS.md#zzzroyaltyrewards) | `token: address` | `addAsset(ROYALTY_TOKEN_ADDRESS)` | Admit reward currency |
| `M` [RoyaltyRewards.bindCanonicalController](CONTRACT_FUNCTIONS.md#zzzroyaltyrewards) | `controller: address` | `bindCanonicalController(CONTROLLER_ADDRESS)` | Bind canonical controller once |
| `M` [RoyaltyRewards.canonicalAccept](CONTRACT_FUNCTIONS.md#zzzroyaltyrewards) | `i: uint256`<br>`input1: address`<br>`value: wei` (separate) | `canonicalAccept(0, TARGET_ADDRESS); value=0 wei` | Accept authenticated classified backing |
| `M` [RoyaltyRewards.canonicalActivate](CONTRACT_FUNCTIONS.md#zzzroyaltyrewards) | None | `canonicalActivate()` | Activate imported ledger state |
| `M` [RoyaltyRewards.canonicalCapture](CONTRACT_FUNCTIONS.md#zzzroyaltyrewards) | None | `canonicalCapture()` | Capture classified ledger backing |
| `M` [RoyaltyRewards.canonicalImport](CONTRACT_FUNCTIONS.md#zzzroyaltyrewards) | `row: uint256`<br>`record: bytes` | `canonicalImport(0, RECORD)` | Import authenticated accounting row |
| `M` [RoyaltyRewards.canonicalRecoverCancelled](CONTRACT_FUNCTIONS.md#zzzroyaltyrewards) | `asset: address`<br>`receiver: address` | `canonicalRecoverCancelled(ADMITTED_ROYALTY_ASSET, VERIFIED_ACTIVE_ROYALTY_LEDGER)` | Return cancelled royalty currency |
| `M` [RoyaltyRewards.canonicalRelease](CONTRACT_FUNCTIONS.md#zzzroyaltyrewards) | `i: uint256`<br>`destination: address` | `canonicalRelease(0, DESTINATION_ADDRESS)` | Release authenticated classified backing |
| `M` [RoyaltyRewards.canonicalRestore](CONTRACT_FUNCTIONS.md#zzzroyaltyrewards) | `i: uint256`<br>`input1: address`<br>`value: wei` (separate) | `canonicalRestore(0, TARGET_ADDRESS); value=0 wei` | Restore captured source backing |
| `M` [RoyaltyRewards.canonicalSettle](CONTRACT_FUNCTIONS.md#zzzroyaltyrewards) | None | `canonicalSettle()` | Settle captured reward indexes |
| `M` [RoyaltyRewards.claimFor](CONTRACT_FUNCTIONS.md#zzzroyaltyrewards) | `id: uint256`<br>`asset: address`<br>`owner: address` | `claimFor(NFT_ID, 0x0000000000000000000000000000000000000000, OWNER_ADDRESS)` | Forward authenticated owner claim |
| `M` [RoyaltyRewards.increaseAssetCapacity](CONTRACT_FUNCTIONS.md#zzzroyaltyrewards) | `capacity: uint8`<br>`reviewHash: bytes32` | `increaseAssetCapacity(32, CAPACITY_REVIEW_HASH)` | Increase authenticated currency capacity |
| `M` [RoyaltyRewards.setMintEnd](CONTRACT_FUNCTIONS.md#zzzroyaltyrewards) | `end: uint64` | `setMintEnd(OFFICIAL_MINT_END_UNIX_SECONDS)` | Set authenticated sale end |
| `M` [RoyaltyRewards.syncForActivation](CONTRACT_FUNCTIONS.md#zzzroyaltyrewards) | `asset: address`<br>`readLimits: uint256` | `syncForActivation(ASSET_ADDRESS, AUTHENTICATED_READ_LIMITS)` | Isolate optional currency synchronization |

</details>

<a id="zzzlprewardconverter"></a>

#### LPRewardConverter

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `G` [LPRewardConverter.addRoute](CONTRACT_FUNCTIONS.md#zzzlprewardconverter) | `policy` [ZZZRewardConverter.RoutePolicy](#input-zzzrewardconverter-routepolicy) | `addRoute(["SOURCE_ADDRESS", "ROUTER_ADDRESS", "FACTORY_ADDRESS", "POOL_ADDRESS", "FEE", "SOURCE_CODE_HASH", "ROUTER_CODE_HASH", "FACTORY_CODE_HASH", "POOL_CODE_HASH", "REVIEW_HASH"])` | Admit reviewed swap route |
| `G` [LPRewardConverter.addV4Route](CONTRACT_FUNCTIONS.md#zzzlprewardconverter) | `policy` [ZZZV4RouteExecutor.Policy](#input-zzzv4routeexecutor-policy) | `addV4Route(["SOURCE_ADDRESS", "OUTPUT_ADDRESS", ["0x0000000000000000000000000000000000000000", "ZZZ_ADDRESS", "FEE", "TICK_SPACING", "0x0000000000000000000000000000000000000000"], "POOL_MANAGER_ADDRESS", "STATE_VIEW_ADDRESS", "SOURCE_CODE_HASH", "OUTPUT_CODE_HASH", "POOL_MANAGER_CODE_HASH", "STATE_VIEW_CODE_HASH", "REVIEW_HASH"])` | Admit native conversion route |
| `G` [LPRewardConverter.configureWrapper](CONTRACT_FUNCTIONS.md#zzzlprewardconverter) | `policy` [ZZZRewardConverter.WrapperPolicy](#input-zzzrewardconverter-wrapperpolicy) | `configureWrapper(["CODE_HASH", "ADMIN_ADDRESS", "IMPLEMENTATION_ADDRESS", "ADMIN_OWNER_ADDRESS", "ADMIN_CODE_HASH", "IMPLEMENTATION_CODE_HASH", "REVIEW_HASH"])` | Configure reviewed wrapper policy |
| `G` [LPRewardConverter.setConversionLossBps](CONTRACT_FUNCTIONS.md#zzzlprewardconverter) | `value: uint16` | `setConversionLossBps(100)` | Set conversion execution-loss limit |
| `G` [LPRewardConverter.setEnabled](CONTRACT_FUNCTIONS.md#zzzlprewardconverter) | `value: bool` | `setEnabled(VALUE)` | Enable or disable conversion |
| `G` [LPRewardConverter.setRouteEnabled](CONTRACT_FUNCTIONS.md#zzzlprewardconverter) | `id: bytes32`<br>`value: bool` | `setRouteEnabled(REVIEWED_ROUTE_ID, VALUE)` | Enable or disable reviewed route |

<details>
<summary>Read functions and constants (13)</summary>

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `R` [LPRewardConverter.MAX_LOSS_BPS](CONTRACT_FUNCTIONS.md#zzzlprewardconverter) | None | `MAX_LOSS_BPS()` | Read max loss bps |
| `R` [LPRewardConverter.access](CONTRACT_FUNCTIONS.md#zzzlprewardconverter) | None | `access()` | Read access |
| `R` [LPRewardConverter.conversionLossBps](CONTRACT_FUNCTIONS.md#zzzlprewardconverter) | None | `conversionLossBps()` | Read conversion loss bps |
| `R` [LPRewardConverter.enabled](CONTRACT_FUNCTIONS.md#zzzlprewardconverter) | None | `enabled()` | Read enabled |
| `R` [LPRewardConverter.ledger](CONTRACT_FUNCTIONS.md#zzzlprewardconverter) | None | `ledger()` | Read ledger |
| `R` [LPRewardConverter.route](CONTRACT_FUNCTIONS.md#zzzlprewardconverter) | `id: bytes32` | `route(REVIEWED_ROUTE_ID)` | Read route |
| `R` [LPRewardConverter.routeEnabled](CONTRACT_FUNCTIONS.md#zzzlprewardconverter) | `id: bytes32` | `routeEnabled(REVIEWED_ROUTE_ID)` | Read route enabled |
| `R` [LPRewardConverter.routeExists](CONTRACT_FUNCTIONS.md#zzzlprewardconverter) | `id: bytes32` | `routeExists(REVIEWED_ROUTE_ID)` | Read route exists |
| `R` [LPRewardConverter.routeKind](CONTRACT_FUNCTIONS.md#zzzlprewardconverter) | `id: bytes32` | `routeKind(REVIEWED_ROUTE_ID)` | Read route kind |
| `R` [LPRewardConverter.v4Executor](CONTRACT_FUNCTIONS.md#zzzlprewardconverter) | None | `v4Executor()` | Read v4 executor |
| `R` [LPRewardConverter.v4Route](CONTRACT_FUNCTIONS.md#zzzlprewardconverter) | `id: bytes32` | `v4Route(REVIEWED_ROUTE_ID)` | Read v4 route |
| `R` [LPRewardConverter.wrapper](CONTRACT_FUNCTIONS.md#zzzlprewardconverter) | None | `wrapper()` | Read wrapper |
| `R` [LPRewardConverter.wrapperPolicy](CONTRACT_FUNCTIONS.md#zzzlprewardconverter) | None | `wrapperPolicy()` | Read wrapper policy |

</details>

<details>
<summary>Contract-only calls: use the parent workflow (1)</summary>

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `M` [LPRewardConverter.convert](CONTRACT_FUNCTIONS.md#zzzlprewardconverter) | `source: address`<br>`amount: uint256`<br>`routeId: bytes32`<br>`minimumETH: uint256`<br>`deadline: uint256` | `convert(SOURCE_ADDRESS, AMOUNT, REVIEWED_ROUTE_ID, MINIMUM_ETH_WEI, UNIX_DEADLINE)` | Convert authenticated ledger funds |

</details>

<a id="zzzclaimrouter"></a>

#### ClaimRouter

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `H` [ClaimRouter.claimBatch](CONTRACT_FUNCTIONS.md#zzzclaimrouter) | `claims` [ZZZClaimRouter.Claim[]](#input-zzzclaimrouter-claim-array) | `claimBatch([["NFT_ID", "0x0000000000000000000000000000000000000000", false], ["NFT_ID", "0x0000000000000000000000000000000000000000", true]])` | Claim selected funded rewards |

<details>
<summary>Read functions and constants (4)</summary>

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `R` [ClaimRouter.MAX_CLAIMS](CONTRACT_FUNCTIONS.md#zzzclaimrouter) | None | `MAX_CLAIMS()` | Read max claims |
| `R` [ClaimRouter.access](CONTRACT_FUNCTIONS.md#zzzclaimrouter) | None | `access()` | Read access |
| `R` [ClaimRouter.nft](CONTRACT_FUNCTIONS.md#zzzclaimrouter) | None | `nft()` | Read nft |
| `R` [ClaimRouter.royalties](CONTRACT_FUNCTIONS.md#zzzclaimrouter) | None | `royalties()` | Read royalties |

</details>

<a id="calls-mint"></a>

### Primary mint and sale stages

<a id="zzzseadropmint"></a>

#### SeaDropMint

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `G` [SeaDropMint.configure](CONTRACT_FUNCTIONS.md#zzzseadropmint) | `next` [ZZZSeaDropMint.MintConfig](#input-zzzseadropmint-mintconfig)<br>`expectedMintPrice: uint128`<br>`reviewHash: bytes32` | `configure(["20", "500", "PUBLIC_LIFETIME_WALLET_LIMIT", "REVIEWED_PRIMARY_FEE_BPS", "CONFIGURED_MAX_MINT_BATCH", "TEAM_START_UNIX", "TEAM_END_UNIX", "ALLOWLIST_START_UNIX", "ALLOWLIST_END_UNIX", "PUBLIC_START_UNIX", "PUBLIC_END_UNIX", false, "REVIEWED_TEAM_ALLOWLIST_ROOT", "REVIEWED_PLATFORM_FEE_RECIPIENT_ADDRESS", "REVIEWED_SORTED_PAYERS_ARRAY_HASH"], REVIEWED_MINT_PRICE_WEI, SOURCE_BOUND_MANIFEST_REVIEW_HASH)` | Configure reviewed mint stages |

<details>
<summary>Read functions and constants (33)</summary>

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `R` [SeaDropMint.ALLOWLIST](CONTRACT_FUNCTIONS.md#zzzseadropmint) | None | `ALLOWLIST()` | Read allowlist phase code |
| `R` [SeaDropMint.MAX_BATCH_ENGINEERING](CONTRACT_FUNCTIONS.md#zzzseadropmint) | None | `MAX_BATCH_ENGINEERING()` | Read batch engineering ceiling |
| `R` [SeaDropMint.MAX_PAYERS_ENGINEERING](CONTRACT_FUNCTIONS.md#zzzseadropmint) | None | `MAX_PAYERS_ENGINEERING()` | Read payer engineering ceiling |
| `R` [SeaDropMint.MAX_SUPPLY](CONTRACT_FUNCTIONS.md#zzzseadropmint) | None | `MAX_SUPPLY()` | Read fixed supply ceiling |
| `R` [SeaDropMint.MINT_INTEGRATION_VERSION](CONTRACT_FUNCTIONS.md#zzzseadropmint) | None | `MINT_INTEGRATION_VERSION()` | Read mint integration version |
| `R` [SeaDropMint.PUBLIC](CONTRACT_FUNCTIONS.md#zzzseadropmint) | None | `PUBLIC()` | Read public phase code |
| `R` [SeaDropMint.TEAM](CONTRACT_FUNCTIONS.md#zzzseadropmint) | None | `TEAM()` | Read free-team phase code |
| `R` [SeaDropMint.access](CONTRACT_FUNCTIONS.md#zzzseadropmint) | None | `access()` | Read immutable authority controller |
| `R` [SeaDropMint.activeFingerprint](CONTRACT_FUNCTIONS.md#zzzseadropmint) | None | `activeFingerprint()` | Read in-flight batch fingerprint |
| `R` [SeaDropMint.activeRecipient](CONTRACT_FUNCTIONS.md#zzzseadropmint) | None | `activeRecipient()` | Read in-flight mint beneficiary |
| `R` [SeaDropMint.allowlistMinted](CONTRACT_FUNCTIONS.md#zzzseadropmint) | `input0: address` | `allowlistMinted(ORIGINAL_MINT_RECIPIENT_ADDRESS)` | Read paid allowlist usage |
| `R` [SeaDropMint.assertCanonicalCount](CONTRACT_FUNCTIONS.md#zzzseadropmint) | None | `assertCanonicalCount()` | Validate aggregate mint counts |
| `R` [SeaDropMint.configurationHash](CONTRACT_FUNCTIONS.md#zzzseadropmint) | None | `configurationHash()` | Read local configuration hash |
| `R` [SeaDropMint.configurationReviewHash](CONTRACT_FUNCTIONS.md#zzzseadropmint) | None | `configurationReviewHash()` | Read manifest review commitment |
| `R` [SeaDropMint.configurationValuesHash](CONTRACT_FUNCTIONS.md#zzzseadropmint) | None | `configurationValuesHash()` | Read semantic settings hash |
| `R` [SeaDropMint.configured](CONTRACT_FUNCTIONS.md#zzzseadropmint) | None | `configured()` | Read configuration presence |
| `R` [SeaDropMint.currentPhase](CONTRACT_FUNCTIONS.md#zzzseadropmint) | None | `currentPhase()` | Read current mint phase |
| `R` [SeaDropMint.expectedPublicDrop](CONTRACT_FUNCTIONS.md#zzzseadropmint) | None | `expectedPublicDrop()` | Read expected public terms |
| `R` [SeaDropMint.lifetimeMinted](CONTRACT_FUNCTIONS.md#zzzseadropmint) | `input0: address` | `lifetimeMinted(ORIGINAL_MINT_RECIPIENT_ADDRESS)` | Read original lifetime issuance |
| `R` [SeaDropMint.mintConfig](CONTRACT_FUNCTIONS.md#zzzseadropmint) | None | `mintConfig()` | Read reviewed mint settings |
| `R` [SeaDropMint.mintStage](CONTRACT_FUNCTIONS.md#zzzseadropmint) | `input0: uint256` | `mintStage(SOURCE_MINT_ORDINAL)` | Read ordinal issuance phase |
| `R` [SeaDropMint.mintStats](CONTRACT_FUNCTIONS.md#zzzseadropmint) | `recipient: address` | `mintStats(ORIGINAL_MINT_RECIPIENT_ADDRESS)` | Read complete issuance statistics |
| `R` [SeaDropMint.minting](CONTRACT_FUNCTIONS.md#zzzseadropmint) | None | `minting()` | Read active batch flag |
| `R` [SeaDropMint.nft](CONTRACT_FUNCTIONS.md#zzzseadropmint) | None | `nft()` | Read fixed NFT caller |
| `R` [SeaDropMint.originalMintRecipient](CONTRACT_FUNCTIONS.md#zzzseadropmint) | `input0: uint256` | `originalMintRecipient(SOURCE_MINT_ORDINAL)` | Read ordinal original recipient |
| `R` [SeaDropMint.phaseMinted](CONTRACT_FUNCTIONS.md#zzzseadropmint) | `input0: uint8` | `phaseMinted(3)` | Read phase issuance total |
| `R` [SeaDropMint.reviewedMintPrice](CONTRACT_FUNCTIONS.md#zzzseadropmint) | None | `reviewedMintPrice()` | Read reviewed paid mint price |
| `R` [SeaDropMint.revision](CONTRACT_FUNCTIONS.md#zzzseadropmint) | None | `revision()` | Read mint configuration revision |
| `R` [SeaDropMint.seaDrop](CONTRACT_FUNCTIONS.md#zzzseadropmint) | None | `seaDrop()` | Read fixed mint singleton |
| `R` [SeaDropMint.seaDropCodeHash](CONTRACT_FUNCTIONS.md#zzzseadropmint) | None | `seaDropCodeHash()` | Read singleton runtime hash |
| `R` [SeaDropMint.totalMinted](CONTRACT_FUNCTIONS.md#zzzseadropmint) | None | `totalMinted()` | Read lifetime issued total |
| `R` [SeaDropMint.validateBinding](CONTRACT_FUNCTIONS.md#zzzseadropmint) | None | `validateBinding()` | Validate empty binding handshake |
| `R` [SeaDropMint.validateMintReview](CONTRACT_FUNCTIONS.md#zzzseadropmint) | `fingerprint: bytes32` | `validateMintReview(ACTIVE_BATCH_FINGERPRINT)` | Read authenticated active beneficiary |

</details>

<details>
<summary>Contract-only calls: use the parent workflow (4)</summary>

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `M` [SeaDropMint.beginMint](CONTRACT_FUNCTIONS.md#zzzseadropmint) | `caller: address`<br>`recipient: address`<br>`quantity: uint256` | `beginMint(FIXED_SEADROP_ADDRESS, ORIGINAL_MINT_RECIPIENT_ADDRESS, 1)` | Reserve complete authenticated batch |
| `M` [SeaDropMint.finishMint](CONTRACT_FUNCTIONS.md#zzzseadropmint) | `fingerprint: bytes32` | `finishMint(ACTIVE_BATCH_FINGERPRINT)` | Finish authenticated NFT callback |
| `M` [SeaDropMint.prepareUpdate](CONTRACT_FUNCTIONS.md#zzzseadropmint) | `caller: address`<br>`originalData: bytes` | `prepareUpdate(FORWARDED_GOVERNANCE_ADDRESS, EXACT_TYPED_NFT_SETTER_CALLDATA)` | Prepare fixed typed setter |
| `M` [SeaDropMint.restoreMint](CONTRACT_FUNCTIONS.md#zzzseadropmint) | `ordinal: uint256`<br>`recipient: address`<br>`phase: uint8` | `restoreMint(SOURCE_MINT_ORDINAL, ORIGINAL_MINT_RECIPIENT_ADDRESS, SOURCE_MINT_STAGE)` | Restore original issuance books |

</details>

<a id="calls-recovery"></a>

### Parking, holder return and canonical replacement

<a id="zzzmigration"></a>

#### Migration

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `G` [Migration.park](CONTRACT_FUNCTIONS.md#zzzmigration) | `r` [ZZZMigration.ParkingRequest](#input-zzzmigration-parkingrequest) | `park(["BUCKET_ID", "POOL_ID", "LP_TOKEN_ID", "TOTAL_SHARES", "DEPOSIT_USD", "CUSTODY_EPOCH", "CURRENT_NONCE", "0x0000000000000000000000000000000000000000", "ZZZ_ADDRESS", "MINIMUM0", "MINIMUM1", "UNIX_DEADLINE", "REVIEW_HASH", "PORTFOLIO_HASH"])` | Close LP into attributed idle |
| `G` [Migration.closeResidual](CONTRACT_FUNCTIONS.md#zzzmigration) | `r` [ZZZMigration.ParkingRequest](#input-zzzmigration-parkingrequest-9ddf4a5cd872) | `closeResidual(["BUCKET_ID", "POOL_ID", "LP_TOKEN_ID", "TOTAL_SHARES", "DEPOSIT_USD", "CUSTODY_EPOCH", "CURRENT_NONCE", "0x0000000000000000000000000000000000000000", "ZZZ_ADDRESS", "MINIMUM0", "MINIMUM1", "UNIX_DEADLINE", "REVIEW_HASH", "PORTFOLIO_HASH"])` | Close residual; retain main |
| `G` [Migration.consolidateResidual](CONTRACT_FUNCTIONS.md#zzzmigration) | `request` [EmergencyRebalance](#input-emergencyrebalance)<br>`forced: bool` | `consolidateResidual(["BUCKET_ID", "CONSOLIDATION_CUSTODY_HASH", "14", "CURRENT_MAIN_LOWER_TICK", "CURRENT_MAIN_UPPER_TICK", "0x0000000000000000000000000000000000000000000000000000000000000000", false, "0", "0", "MINIMUM_ADDED_LIQUIDITY", "UNIX_DEADLINE", "REVIEW_HASH"], false)` | Reinvest residual into same main |
| `G` [Migration.resume](CONTRACT_FUNCTIONS.md#zzzmigration) | `id: uint256`<br>`pool: bytes32`<br>`minimum: uint128`<br>`deadline: uint256` | `resume(BUCKET_ID, POOL_ID, MINIMUM, UNIX_DEADLINE)` | Redeploy parked LP principal |
| `G` [Migration.moveFunds](CONTRACT_FUNCTIONS.md#zzzmigration) | `id: uint256`<br>`pool: bytes32`<br>`minimum: uint128`<br>`deadline: uint256` | `moveFunds(BUCKET_ID, POOL_ID, MINIMUM, UNIX_DEADLINE)` | Move LP between admitted pools |
| `G` [Migration.emergencyRebalance](CONTRACT_FUNCTIONS.md#zzzmigration) | `request` [EmergencyRebalance](#input-emergencyrebalance-ad5166df574a) | `emergencyRebalance(["BUCKET_ID", "CUSTODY_HASH", "31", "LOWER_TICK", "UPPER_TICK", "SWAP_POOL", "ZERO_FOR_ONE", "AMOUNT_IN", "MINIMUM_OUT", "MINIMUM_LIQUIDITY", "UNIX_DEADLINE", "REVIEW_HASH"])` | Force reviewed emergency consolidation |
| `G` [Migration.beginCollectiveExit](CONTRACT_FUNCTIONS.md#zzzmigration) | `reviewHash: bytes32` | `beginCollectiveExit(REVIEW_HASH)` | Start irreversible holder return |
| `G` [Migration.closeBucket](CONTRACT_FUNCTIONS.md#zzzmigration) | `bucket: uint256`<br>`minimumETH: uint256`<br>`minimumZZZ: uint256`<br>`deadline: uint256` | `closeBucket(BUCKET_ID, MINIMUM_ETH_WEI, MINIMUM_ZZZ, UNIX_DEADLINE)` | Close terminal principal bucket |
| `G` [Migration.allocatePrincipal](CONTRACT_FUNCTIONS.md#zzzmigration) | `maximum: uint256` | `allocatePrincipal(MAXIMUM)` | Allocate terminal holder principal |
| `G` [Migration.distributePrincipal](CONTRACT_FUNCTIONS.md#zzzmigration) | `ids: uint256[]` | `distributePrincipal(["NFT_ID"])` | Pay terminal current holders |
| `H` [Migration.claimPrincipal](CONTRACT_FUNCTIONS.md#zzzmigration) | `id: uint256`<br>`recipient: address` | `claimPrincipal(NFT_ID, RECIPIENT_ADDRESS)` | Claim failed principal payout |
| `G` [Migration.invalidateParking](CONTRACT_FUNCTIONS.md#zzzmigration) | `id: uint256` | `invalidateParking(BUCKET_ID)` | Invalidate reviewed parking nonce |
| `B` [Migration.configureZZZ](CONTRACT_FUNCTIONS.md#zzzmigration) | `token: address`<br>`codeHash: bytes32`<br>`reviewHash: bytes32` | `configureZZZ(ZZZ_ADDRESS, CODE_HASH, REVIEW_HASH)` | Bind fixed ZZZ identity |

<details>
<summary>Read functions and constants (31)</summary>

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `R` [Migration.CUSTODY_VERSION](CONTRACT_FUNCTIONS.md#zzzmigration) | None | `CUSTODY_VERSION()` | Read custody version |
| `R` [Migration.EMERGENCY_REBALANCE_VERSION](CONTRACT_FUNCTIONS.md#zzzmigration) | None | `EMERGENCY_REBALANCE_VERSION()` | Read emergency rebalance version |
| `R` [Migration.MAX_BATCH](CONTRACT_FUNCTIONS.md#zzzmigration) | None | `MAX_BATCH()` | Read max batch |
| `R` [Migration.RESIDUAL_EXIT_VERSION](CONTRACT_FUNCTIONS.md#zzzmigration) | None | `RESIDUAL_EXIT_VERSION()` | Read residual exit version |
| `R` [Migration.RESIDUAL_REINVEST_VERSION](CONTRACT_FUNCTIONS.md#zzzmigration) | None | `RESIDUAL_REINVEST_VERSION()` | Read residual reinvest capability |
| `R` [Migration.access](CONTRACT_FUNCTIONS.md#zzzmigration) | None | `access()` | Read access |
| `R` [Migration.activePlan](CONTRACT_FUNCTIONS.md#zzzmigration) | `input0: uint256` | `activePlan(BUCKET_ID)` | Read active plan |
| `R` [Migration.allocationCursor](CONTRACT_FUNCTIONS.md#zzzmigration) | None | `allocationCursor()` | Read allocation cursor |
| `R` [Migration.bucketSettlement](CONTRACT_FUNCTIONS.md#zzzmigration) | `input0: uint256` | `bucketSettlement(BUCKET_ID)` | Read bucket settlement |
| `R` [Migration.claimablePrincipal](CONTRACT_FUNCTIONS.md#zzzmigration) | `id: uint256` | `claimablePrincipal(NFT_ID)` | Read claimable principal |
| `R` [Migration.consolidationActive](CONTRACT_FUNCTIONS.md#zzzmigration) | None | `consolidationActive()` | Read transient consolidation context |
| `R` [Migration.consolidationCustodyHash](CONTRACT_FUNCTIONS.md#zzzmigration) | `bucket: uint256` | `consolidationCustodyHash(BUCKET_ID)` | Read consolidation custody hash |
| `R` [Migration.currentZZZ](CONTRACT_FUNCTIONS.md#zzzmigration) | None | `currentZZZ()` | Read current zzz |
| `R` [Migration.custodyEpoch](CONTRACT_FUNCTIONS.md#zzzmigration) | `input0: uint256` | `custodyEpoch(BUCKET_ID)` | Read custody epoch |
| `R` [Migration.emergencyCustodyHash](CONTRACT_FUNCTIONS.md#zzzmigration) | `bucket: uint256` | `emergencyCustodyHash(BUCKET_ID)` | Read emergency custody identity |
| `R` [Migration.emergencyFingerprint](CONTRACT_FUNCTIONS.md#zzzmigration) | None | `emergencyFingerprint()` | Read emergency fingerprint |
| `R` [Migration.emergencyRequest](CONTRACT_FUNCTIONS.md#zzzmigration) | None | `emergencyRequest()` | Read emergency request |
| `R` [Migration.emergencyTarget](CONTRACT_FUNCTIONS.md#zzzmigration) | None | `emergencyTarget()` | Read emergency target |
| `R` [Migration.exitMintedCount](CONTRACT_FUNCTIONS.md#zzzmigration) | None | `exitMintedCount()` | Read exit minted count |
| `R` [Migration.exitPhase](CONTRACT_FUNCTIONS.md#zzzmigration) | None | `exitPhase()` | Read exit phase |
| `R` [Migration.exitReviewHash](CONTRACT_FUNCTIONS.md#zzzmigration) | None | `exitReviewHash()` | Read exit review hash |
| `R` [Migration.outstandingCount](CONTRACT_FUNCTIONS.md#zzzmigration) | None | `outstandingCount()` | Read outstanding count |
| `R` [Migration.parkingNonce](CONTRACT_FUNCTIONS.md#zzzmigration) | `input0: uint256` | `parkingNonce(BUCKET_ID)` | Read parking nonce |
| `R` [Migration.principalOf](CONTRACT_FUNCTIONS.md#zzzmigration) | `input0: uint256` | `principalOf(NFT_ID)` | Read principal of |
| `R` [Migration.remainingBuckets](CONTRACT_FUNCTIONS.md#zzzmigration) | None | `remainingBuckets()` | Read remaining buckets |
| `R` [Migration.remainingETH](CONTRACT_FUNCTIONS.md#zzzmigration) | None | `remainingETH()` | Read remaining eth |
| `R` [Migration.remainingZZZ](CONTRACT_FUNCTIONS.md#zzzmigration) | None | `remainingZZZ()` | Read remaining zzz |
| `R` [Migration.settlementBucketAt](CONTRACT_FUNCTIONS.md#zzzmigration) | `index: uint256` | `settlementBucketAt(0)` | Read settlement bucket at |
| `R` [Migration.settlementBucketCount](CONTRACT_FUNCTIONS.md#zzzmigration) | None | `settlementBucketCount()` | Read settlement bucket count |
| `R` [Migration.validation](CONTRACT_FUNCTIONS.md#zzzmigration) | None | `validation()` | Read validation |
| `R` [Migration.zzzCodeHash](CONTRACT_FUNCTIONS.md#zzzmigration) | None | `zzzCodeHash()` | Read zzz code hash |

</details>

<details>
<summary>Contract-only calls: use the parent workflow (1)</summary>

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `M` [Migration.payCurrentOwner](CONTRACT_FUNCTIONS.md#zzzmigration) | `id: uint256` | `payCurrentOwner(NFT_ID)` | Pay authenticated current owner |

</details>

<a id="zzzcanonicalhandoff"></a>

#### CanonicalHandoff

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `G` [CanonicalHandoff.abort](CONTRACT_FUNCTIONS.md#zzzcanonicalhandoff) | None | `abort()` | Abort canonical replacement |
| `P` [CanonicalHandoff.advanceCancelledRoyaltyReturn](CONTRACT_FUNCTIONS.md#zzzcanonicalhandoff) | None | `advanceCancelledRoyaltyReturn()` | Advance verified return hop |
| `G` [CanonicalHandoff.commit](CONTRACT_FUNCTIONS.md#zzzcanonicalhandoff) | None | `commit()` | Commit canonical replacement atomically |
| `P` [CanonicalHandoff.completeImport](CONTRACT_FUNCTIONS.md#zzzcanonicalhandoff) | None | `completeImport()` | Complete authenticated row import |
| `P` [CanonicalHandoff.exportRows](CONTRACT_FUNCTIONS.md#zzzcanonicalhandoff) | `slot: uint8`<br>`count: uint256` | `exportRows(SLOT, 1)` | Export authenticated canonical rows |
| `G` [CanonicalHandoff.finishAbort](CONTRACT_FUNCTIONS.md#zzzcanonicalhandoff) | None | `finishAbort()` | Finish fully funded abort |
| `G` [CanonicalHandoff.freeze](CONTRACT_FUNCTIONS.md#zzzcanonicalhandoff) | None | `freeze()` | Freeze canonical ownership accounting |
| `P` [CanonicalHandoff.fund](CONTRACT_FUNCTIONS.md#zzzcanonicalhandoff) | `slot: uint8`<br>`index: uint256` | `fund(SLOT, 0)` | Transfer authenticated canonical backing |
| `P` [CanonicalHandoff.importRows](CONTRACT_FUNCTIONS.md#zzzcanonicalhandoff) | `slot: uint8`<br>`records: bytes[]` | `importRows(SLOT, ["RECORDS"])` | Import authenticated canonical rows |
| `B` [CanonicalHandoff.prepareImport](CONTRACT_FUNCTIONS.md#zzzcanonicalhandoff) | `sourceController: address` | `prepareImport(SOURCE_CONTROLLER_ADDRESS)` | Prepare successor import binding |
| `G` [CanonicalHandoff.recoverCancelledRoyalties](CONTRACT_FUNCTIONS.md#zzzcanonicalhandoff) | `asset: address`<br>`reviewHash: bytes32` | `recoverCancelledRoyalties(ADMITTED_ROYALTY_ASSET, REVIEW_HASH)` | Recover cancelled royalty currency |
| `P` [CanonicalHandoff.returnFunds](CONTRACT_FUNCTIONS.md#zzzcanonicalhandoff) | `slot: uint8`<br>`index: uint256` | `returnFunds(SLOT, 0)` | Restore selected source backing |
| `P` [CanonicalHandoff.settle](CONTRACT_FUNCTIONS.md#zzzcanonicalhandoff) | `slot: uint8` | `settle(SLOT)` | Settle next canonical step |

<details>
<summary>Read functions and constants (23)</summary>

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `R` [CanonicalHandoff.MAX_ROWS](CONTRACT_FUNCTIONS.md#zzzcanonicalhandoff) | None | `MAX_ROWS()` | Read max rows |
| `R` [CanonicalHandoff.SCHEMA](CONTRACT_FUNCTIONS.md#zzzcanonicalhandoff) | None | `SCHEMA()` | Read schema |
| `R` [CanonicalHandoff.SLOTS](CONTRACT_FUNCTIONS.md#zzzcanonicalhandoff) | None | `SLOTS()` | Read slots |
| `R` [CanonicalHandoff.access](CONTRACT_FUNCTIONS.md#zzzcanonicalhandoff) | None | `access()` | Read access |
| `R` [CanonicalHandoff.assetCount](CONTRACT_FUNCTIONS.md#zzzcanonicalhandoff) | `input0: uint256` | `assetCount(0)` | Read asset count |
| `R` [CanonicalHandoff.cancelledRoyaltyReturnController](CONTRACT_FUNCTIONS.md#zzzcanonicalhandoff) | None | `cancelledRoyaltyReturnController()` | Read verified return controller |
| `R` [CanonicalHandoff.deploymentCommitment](CONTRACT_FUNCTIONS.md#zzzcanonicalhandoff) | None | `deploymentCommitment()` | Read deployment commitment |
| `R` [CanonicalHandoff.destinationController](CONTRACT_FUNCTIONS.md#zzzcanonicalhandoff) | None | `destinationController()` | Read destination controller |
| `R` [CanonicalHandoff.exportCursor](CONTRACT_FUNCTIONS.md#zzzcanonicalhandoff) | `input0: uint256` | `exportCursor(0)` | Read export cursor |
| `R` [CanonicalHandoff.exportRoot](CONTRACT_FUNCTIONS.md#zzzcanonicalhandoff) | `input0: uint256` | `exportRoot(0)` | Read export root |
| `R` [CanonicalHandoff.funded](CONTRACT_FUNCTIONS.md#zzzcanonicalhandoff) | `input0: uint8`<br>`input1: uint256` | `funded(0, 0)` | Read funded |
| `R` [CanonicalHandoff.handoffId](CONTRACT_FUNCTIONS.md#zzzcanonicalhandoff) | None | `handoffId()` | Read handoff id |
| `R` [CanonicalHandoff.importComplete](CONTRACT_FUNCTIONS.md#zzzcanonicalhandoff) | None | `importComplete()` | Read import complete |
| `R` [CanonicalHandoff.importCursor](CONTRACT_FUNCTIONS.md#zzzcanonicalhandoff) | `input0: uint256` | `importCursor(0)` | Read import cursor |
| `R` [CanonicalHandoff.importRoot](CONTRACT_FUNCTIONS.md#zzzcanonicalhandoff) | `input0: uint256` | `importRoot(0)` | Read import root |
| `R` [CanonicalHandoff.incomingFunded](CONTRACT_FUNCTIONS.md#zzzcanonicalhandoff) | `input0: uint8`<br>`input1: uint256` | `incomingFunded(0, 0)` | Read incoming funded |
| `R` [CanonicalHandoff.incomingSource](CONTRACT_FUNCTIONS.md#zzzcanonicalhandoff) | None | `incomingSource()` | Read incoming source |
| `R` [CanonicalHandoff.moduleAt](CONTRACT_FUNCTIONS.md#zzzcanonicalhandoff) | `slot: uint8` | `moduleAt(SLOT)` | Read module at |
| `R` [CanonicalHandoff.phase](CONTRACT_FUNCTIONS.md#zzzcanonicalhandoff) | None | `phase()` | Read phase |
| `R` [CanonicalHandoff.recordCount](CONTRACT_FUNCTIONS.md#zzzcanonicalhandoff) | `input0: uint256` | `recordCount(0)` | Read record count |
| `R` [CanonicalHandoff.returned](CONTRACT_FUNCTIONS.md#zzzcanonicalhandoff) | `input0: uint8`<br>`input1: uint256` | `returned(0, 0)` | Read returned |
| `R` [CanonicalHandoff.settlementCursor](CONTRACT_FUNCTIONS.md#zzzcanonicalhandoff) | None | `settlementCursor()` | Read settlement cursor |
| `R` [CanonicalHandoff.stateRoot](CONTRACT_FUNCTIONS.md#zzzcanonicalhandoff) | None | `stateRoot()` | Read state root |

</details>

<details>
<summary>Contract-only calls: use the parent workflow (5)</summary>

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `M` [CanonicalHandoff.acceptFunding](CONTRACT_FUNCTIONS.md#zzzcanonicalhandoff) | `slot: uint8`<br>`index: uint256` | `acceptFunding(SLOT, 0)` | Acknowledge authenticated funding |
| `M` [CanonicalHandoff.activate](CONTRACT_FUNCTIONS.md#zzzcanonicalhandoff) | None | `activate()` | Activate authenticated successor deployment |
| `M` [CanonicalHandoff.bindFrozen](CONTRACT_FUNCTIONS.md#zzzcanonicalhandoff) | `id: bytes32` | `bindFrozen(ID)` | Bind frozen source snapshot |
| `M` [CanonicalHandoff.cancelImport](CONTRACT_FUNCTIONS.md#zzzcanonicalhandoff) | None | `cancelImport()` | Cancel authenticated import |
| `M` [CanonicalHandoff.returnFunding](CONTRACT_FUNCTIONS.md#zzzcanonicalhandoff) | `slot: uint8`<br>`index: uint256` | `returnFunding(SLOT, 0)` | Return authenticated abort funding |

</details>

<a id="calls-holders"></a>

### NFTs, contributions and metadata

<a id="zzznft"></a>

#### NFT

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `G` [NFT.setMintPaused](CONTRACT_FUNCTIONS.md#zzznft) | `state: bool` | `setMintPaused(true)` | Pause or resume minting |
| `B` [NFT.setSeaDropMint](CONTRACT_FUNCTIONS.md#zzznft) | `helper: address` | `setSeaDropMint(REVIEWED_MINT_HELPER_ADDRESS)` | Bind reviewed mint helper |
| `G` [NFT.setMintEnd](CONTRACT_FUNCTIONS.md#zzznft) | `end: uint64` | `setMintEnd(OFFICIAL_MINT_END_UNIX_SECONDS)` | Set official sale end |
| `G` [NFT.updatePublicDrop](CONTRACT_FUNCTIONS.md#zzznft) | `input0: address`<br>`input1` [PublicDrop](#input-publicdrop) | `updatePublicDrop(FIXED_SEADROP_ADDRESS, ["REVIEWED_MINT_PRICE_WEI", "PUBLIC_START_UNIX", "PUBLIC_END_UNIX", "PUBLIC_LIFETIME_WALLET_LIMIT", "REVIEWED_PRIMARY_FEE_BPS", true])` | Synchronize public mint terms |
| `G` [NFT.updateAllowList](CONTRACT_FUNCTIONS.md#zzznft) | `input0: address`<br>`input1` [AllowListData](#input-allowlistdata) | `updateAllowList(FIXED_SEADROP_ADDRESS, ["REVIEWED_TEAM_ALLOWLIST_ROOT", ["REVIEWED_PUBLIC_KEY_URI"], "SOURCE_BOUND_PROOF_MANIFEST_URI"])` | Synchronize reviewed proof root |
| `G` [NFT.updateCreatorPayoutAddress](CONTRACT_FUNCTIONS.md#zzznft) | `input0: address`<br>`input1: address` | `updateCreatorPayoutAddress(FIXED_SEADROP_ADDRESS, ACCEPTED_PRIMARY_MINT_RECIPIENT_ADDRESS)` | Synchronize accepted mint payee |
| `G` [NFT.updateAllowedFeeRecipient](CONTRACT_FUNCTIONS.md#zzznft) | `input0: address`<br>`input1: address`<br>`input2: bool` | `updateAllowedFeeRecipient(FIXED_SEADROP_ADDRESS, REVIEWED_PLATFORM_FEE_RECIPIENT_ADDRESS, true)` | Admit reviewed platform recipient |
| `G` [NFT.updatePayer](CONTRACT_FUNCTIONS.md#zzznft) | `input0: address`<br>`input1: address`<br>`input2: bool` | `updatePayer(FIXED_SEADROP_ADDRESS, REVIEWED_THIRD_PARTY_PAYER_ADDRESS, true)` | Admit reviewed third-party payer |
| `G` [NFT.updateDropURI](CONTRACT_FUNCTIONS.md#zzznft) | `input0: address`<br>`input1: string` | `updateDropURI(FIXED_SEADROP_ADDRESS, REVIEWED_DROP_URI)` | Emit reviewed drop URI |
| `G` [NFT.addRoyaltyAsset](CONTRACT_FUNCTIONS.md#zzznft) | `token: address` | `addRoyaltyAsset(ROYALTY_TOKEN_ADDRESS)` | Admit royalty payment currency |
| `H` [NFT.approve](CONTRACT_FUNCTIONS.md#zzznft) | `to: address`<br>`tokenId: uint256` | `approve(TO_ADDRESS, NFT_ID)` | Approve one NFT transfer |
| `P` [NFT.finalizeTraits](CONTRACT_FUNCTIONS.md#zzznft) | `id: uint256` | `finalizeTraits(NFT_ID)` | Finalize original artwork draw |
| `G` [NFT.increaseRoyaltyAssetCapacity](CONTRACT_FUNCTIONS.md#zzznft) | `capacity: uint8`<br>`reviewHash: bytes32` | `increaseRoyaltyAssetCapacity(32, CAPACITY_REVIEW_HASH)` | Increase reviewed currency capacity |
| `P` [NFT.refreshMetadata](CONTRACT_FUNCTIONS.md#zzznft) | `id: uint256` | `refreshMetadata(NFT_ID)` | Refresh one NFT metadata |
| `P` [NFT.refreshMetadataRange](CONTRACT_FUNCTIONS.md#zzznft) | `firstOrdinal: uint256`<br>`lastOrdinal: uint256` | `refreshMetadataRange(1, LAST_ORDINAL)` | Refresh bounded metadata range |
| `H` [NFT.safeTransferFrom](CONTRACT_FUNCTIONS.md#zzznft) | `from: address`<br>`to: address`<br>`tokenId: uint256` | `safeTransferFrom(FROM_ADDRESS, TO_ADDRESS, NFT_ID)` | Safely transfer NFT ownership |
| `H` [NFT.safeTransferFrom](CONTRACT_FUNCTIONS.md#zzznft) | `from: address`<br>`to: address`<br>`tokenId: uint256`<br>`data: bytes` | `safeTransferFrom(FROM_ADDRESS, TO_ADDRESS, NFT_ID, 0x)` | Safely transfer NFT ownership |
| `H` [NFT.setApprovalForAll](CONTRACT_FUNCTIONS.md#zzznft) | `operator: address`<br>`approved: bool` | `setApprovalForAll(OPERATOR_ADDRESS, false)` | Set NFT operator approval |
| `B` [NFT.setBaseURI](CONTRACT_FUNCTIONS.md#zzznft) | `baseURI: string` | `setBaseURI(IPFS_BASE_URI)` | Bind permanent artwork base |
| `H` [NFT.transferFrom](CONTRACT_FUNCTIONS.md#zzznft) | `from: address`<br>`to: address`<br>`tokenId: uint256` | `transferFrom(FROM_ADDRESS, TO_ADDRESS, NFT_ID)` | Transfer NFT ownership |

<details>
<summary>Read functions and constants (55)</summary>

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `R` [NFT.MAX_METADATA_REFRESH_BATCH](CONTRACT_FUNCTIONS.md#zzznft) | None | `MAX_METADATA_REFRESH_BATCH()` | Read max metadata refresh batch |
| `R` [NFT.MAX_SUPPLY](CONTRACT_FUNCTIONS.md#zzznft) | None | `MAX_SUPPLY()` | Read max supply |
| `R` [NFT.access](CONTRACT_FUNCTIONS.md#zzznft) | None | `access()` | Read access |
| `R` [NFT.artworkBaseURI](CONTRACT_FUNCTIONS.md#zzznft) | None | `artworkBaseURI()` | Read artwork base uri |
| `R` [NFT.balanceOf](CONTRACT_FUNCTIONS.md#zzznft) | `owner: address` | `balanceOf(OWNER_ADDRESS)` | Read balance of |
| `R` [NFT.baseURI](CONTRACT_FUNCTIONS.md#zzznft) | None | `baseURI()` | Read prepared artwork root |
| `R` [NFT.callbackGasLimit](CONTRACT_FUNCTIONS.md#zzznft) | None | `callbackGasLimit()` | Read callback gas limit |
| `R` [NFT.canonicalArtwork](CONTRACT_FUNCTIONS.md#zzznft) | `rarity: uint8`<br>`item: uint256` | `canonicalArtwork(0, ITEM)` | Read canonical artwork |
| `R` [NFT.canonicalModule](CONTRACT_FUNCTIONS.md#zzznft) | None | `canonicalModule()` | Read canonical module |
| `R` [NFT.canonicalRandomness](CONTRACT_FUNCTIONS.md#zzznft) | `id: uint256` | `canonicalRandomness(NFT_ID)` | Read canonical randomness |
| `R` [NFT.canonicalSuccessor](CONTRACT_FUNCTIONS.md#zzznft) | None | `canonicalSuccessor()` | Read canonical successor |
| `R` [NFT.claimRouter](CONTRACT_FUNCTIONS.md#zzznft) | None | `claimRouter()` | Read claim router |
| `R` [NFT.colorOf](CONTRACT_FUNCTIONS.md#zzznft) | `input0: uint256` | `colorOf(NFT_ID)` | Read color of |
| `R` [NFT.currentLPValue](CONTRACT_FUNCTIONS.md#zzznft) | `id: uint256` | `currentLPValue(NFT_ID)` | Read current lpvalue |
| `R` [NFT.evolution](CONTRACT_FUNCTIONS.md#zzznft) | `id: uint256` | `evolution(NFT_ID)` | Read evolution |
| `R` [NFT.getApproved](CONTRACT_FUNCTIONS.md#zzznft) | `tokenId: uint256` | `getApproved(NFT_ID)` | Read get approved |
| `R` [NFT.getMintStats](CONTRACT_FUNCTIONS.md#zzznft) | `minter: address` | `getMintStats(ORIGINAL_MINT_RECIPIENT_ADDRESS)` | Read original issuance counts |
| `R` [NFT.isApprovedForAll](CONTRACT_FUNCTIONS.md#zzznft) | `owner: address`<br>`operator: address` | `isApprovedForAll(OWNER_ADDRESS, OPERATOR_ADDRESS)` | Read is approved for all |
| `R` [NFT.keyHash](CONTRACT_FUNCTIONS.md#zzznft) | None | `keyHash()` | Read key hash |
| `R` [NFT.maxSupply](CONTRACT_FUNCTIONS.md#zzznft) | None | `maxSupply()` | Read fixed supply ceiling |
| `R` [NFT.metadataRenderer](CONTRACT_FUNCTIONS.md#zzznft) | None | `metadataRenderer()` | Read metadata renderer |
| `R` [NFT.mintOrdinalOf](CONTRACT_FUNCTIONS.md#zzznft) | `input0: uint256` | `mintOrdinalOf(NFT_ID)` | Read mint ordinal of |
| `R` [NFT.mintPaused](CONTRACT_FUNCTIONS.md#zzznft) | None | `mintPaused()` | Read mint paused |
| `R` [NFT.mintStageOf](CONTRACT_FUNCTIONS.md#zzznft) | `id: uint256` | `mintStageOf(NFT_ID)` | Read original issuance stage |
| `R` [NFT.mintedCount](CONTRACT_FUNCTIONS.md#zzznft) | None | `mintedCount()` | Read minted count |
| `R` [NFT.name](CONTRACT_FUNCTIONS.md#zzznft) | None | `name()` | Read name |
| `R` [NFT.nativePayment](CONTRACT_FUNCTIONS.md#zzznft) | None | `nativePayment()` | Read native payment |
| `R` [NFT.nextToFinalize](CONTRACT_FUNCTIONS.md#zzznft) | None | `nextToFinalize()` | Read next to finalize |
| `R` [NFT.originalMintRecipient](CONTRACT_FUNCTIONS.md#zzznft) | `input0: uint256` | `originalMintRecipient(NFT_ID)` | Read original mint recipient |
| `R` [NFT.ownerOf](CONTRACT_FUNCTIONS.md#zzznft) | `tokenId: uint256` | `ownerOf(NFT_ID)` | Read current NFT owner |
| `R` [NFT.paletteOf](CONTRACT_FUNCTIONS.md#zzznft) | `input0: uint256` | `paletteOf(NFT_ID)` | Read palette of |
| `R` [NFT.patternOf](CONTRACT_FUNCTIONS.md#zzznft) | `input0: uint256` | `patternOf(NFT_ID)` | Read pattern of |
| `R` [NFT.randomnessConfigured](CONTRACT_FUNCTIONS.md#zzznft) | None | `randomnessConfigured()` | Read randomness configured |
| `R` [NFT.randomnessCoordinator](CONTRACT_FUNCTIONS.md#zzznft) | None | `randomnessCoordinator()` | Read randomness coordinator |
| `R` [NFT.randomnessEpoch](CONTRACT_FUNCTIONS.md#zzznft) | None | `randomnessEpoch()` | Read randomness epoch |
| `R` [NFT.rarityOf](CONTRACT_FUNCTIONS.md#zzznft) | `input0: uint256` | `rarityOf(NFT_ID)` | Read rarity of |
| `R` [NFT.rarityRemaining](CONTRACT_FUNCTIONS.md#zzznft) | `input0: uint256` | `rarityRemaining(0)` | Read rarity remaining |
| `R` [NFT.remainingToReveal](CONTRACT_FUNCTIONS.md#zzznft) | None | `remainingToReveal()` | Read remaining to reveal |
| `R` [NFT.requestConfirmations](CONTRACT_FUNCTIONS.md#zzznft) | None | `requestConfirmations()` | Read request confirmations |
| `R` [NFT.requestEpochOf](CONTRACT_FUNCTIONS.md#zzznft) | `input0: uint256` | `requestEpochOf(NFT_ID)` | Read request epoch of |
| `R` [NFT.requestOf](CONTRACT_FUNCTIONS.md#zzznft) | `input0: uint256` | `requestOf(NFT_ID)` | Read request of |
| `R` [NFT.royaltyInfo](CONTRACT_FUNCTIONS.md#zzznft) | `input0: uint256`<br>`salePrice: uint256` | `royaltyInfo(NFT_ID, 1000000000000000000)` | Read requested royalty payment |
| `R` [NFT.royaltyRewards](CONTRACT_FUNCTIONS.md#zzznft) | None | `royaltyRewards()` | Read royalty rewards |
| `R` [NFT.seaDropMint](CONTRACT_FUNCTIONS.md#zzznft) | None | `seaDropMint()` | Read fixed mint helper |
| `R` [NFT.seaDropMintRecipient](CONTRACT_FUNCTIONS.md#zzznft) | `review: bytes32` | `seaDropMintRecipient(ACTIVE_BATCH_FINGERPRINT)` | Read in-flight mint beneficiary |
| `R` [NFT.setMaxSupply](CONTRACT_FUNCTIONS.md#zzznft) | `input0: uint256` | `setMaxSupply(1000)` | Reject supply changes |
| `R` [NFT.subscriptionId](CONTRACT_FUNCTIONS.md#zzznft) | None | `subscriptionId()` | Read subscription id |
| `R` [NFT.supportsInterface](CONTRACT_FUNCTIONS.md#zzznft) | `interfaceId: bytes4` | `supportsInterface(0x2a55205a)` | Read supports interface |
| `R` [NFT.symbol](CONTRACT_FUNCTIONS.md#zzznft) | None | `symbol()` | Read symbol |
| `R` [NFT.tokenAtOrdinal](CONTRACT_FUNCTIONS.md#zzznft) | `input0: uint256` | `tokenAtOrdinal(1)` | Read token at ordinal |
| `R` [NFT.tokenURI](CONTRACT_FUNCTIONS.md#zzznft) | `id: uint256` | `tokenURI(NFT_ID)` | Read token uri |
| `R` [NFT.traitsReady](CONTRACT_FUNCTIONS.md#zzznft) | `input0: uint256` | `traitsReady(NFT_ID)` | Read traits ready |
| `R` [NFT.updateAllowedSeaDrop](CONTRACT_FUNCTIONS.md#zzznft) | `input0: address[]` | `updateAllowedSeaDrop(["FIXED_SEADROP_ADDRESS"])` | Reject singleton rotation |
| `R` [NFT.updateSignedMintValidationParams](CONTRACT_FUNCTIONS.md#zzznft) | `input0: address`<br>`input1: address`<br>`input2` [SignedMintValidationParams](#input-signedmintvalidationparams) | `updateSignedMintValidationParams(FIXED_SEADROP_ADDRESS, UNSUPPORTED_SIGNER_ADDRESS, ["UNSUPPORTED_MIN_MINT_WEI", "UNSUPPORTED_WALLET_LIMIT", "UNSUPPORTED_MIN_START_UNIX", "UNSUPPORTED_MAX_END_UNIX", "UNSUPPORTED_STAGE_SUPPLY", "UNSUPPORTED_MIN_FEE_BPS", "UNSUPPORTED_MAX_FEE_BPS"])` | Reject signed mint configuration |
| `R` [NFT.updateTokenGatedDrop](CONTRACT_FUNCTIONS.md#zzznft) | `input0: address`<br>`input1: address`<br>`input2` [TokenGatedDropStage](#input-tokengateddropstage) | `updateTokenGatedDrop(FIXED_SEADROP_ADDRESS, UNSUPPORTED_GATING_TOKEN_ADDRESS, ["UNSUPPORTED_MINT_PRICE_WEI", "UNSUPPORTED_WALLET_LIMIT", "UNSUPPORTED_START_UNIX", "UNSUPPORTED_END_UNIX", "UNSUPPORTED_STAGE_INDEX", "UNSUPPORTED_STAGE_SUPPLY", "UNSUPPORTED_FEE_BPS", true])` | Reject token-gated mint configuration |

</details>

<details>
<summary>Contract-only calls: use the parent workflow (9)</summary>

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `M` [NFT.canonicalRetire](CONTRACT_FUNCTIONS.md#zzznft) | None | `canonicalRetire()` | Retire source NFT authority |
| `M` [NFT.canonicalWriteArtwork](CONTRACT_FUNCTIONS.md#zzznft) | `rarity: uint8`<br>`item: uint256`<br>`value: uint16` | `canonicalWriteArtwork(0, ITEM, VALUE)` | Import authenticated artwork draw |
| `M` [NFT.canonicalWriteHeader](CONTRACT_FUNCTIONS.md#zzznft) | `count: uint256`<br>`next: uint256`<br>`remaining: uint256`<br>`quotas: uint16[3]`<br>`epoch: uint256` | `canonicalWriteHeader(1, NEXT, REMAINING, ["QUOTAS", "QUOTAS", "QUOTAS"], EPOCH)` | Import authenticated NFT header |
| `M` [NFT.canonicalWriteRecord](CONTRACT_FUNCTIONS.md#zzznft) | `row: uint256`<br>`value` [CanonicalNFTRecord](#input-canonicalnftrecord) | `canonicalWriteRecord(ROW, ["ID", "OWNER_ADDRESS", "RARITY", "COLOR", "PALETTE", "PATTERN", "REQUEST_ID", "REQUEST_EPOCH", "RARITY_WORD", "COLOR_WORD", "ORIGINAL_MINT_RECIPIENT_ADDRESS", "SOURCE_MINT_STAGE"])` | Import authenticated NFT record |
| `M` [NFT.mint](CONTRACT_FUNCTIONS.md#zzznft) | `to: address`<br>`id: uint256` | `mint(TO_ADDRESS, NFT_ID)` | Mint unbound fixture only |
| `M` [NFT.mintSeaDrop](CONTRACT_FUNCTIONS.md#zzznft) | `minter: address`<br>`quantity: uint256`<br>`value: wei` (separate) | `mintSeaDrop(ORIGINAL_MINT_RECIPIENT_ADDRESS, 1); value=0 wei` | Receive authenticated SeaDrop mint |
| `M` [NFT.notifyContribution](CONTRACT_FUNCTIONS.md#zzznft) | `id: uint256` | `notifyContribution(NFT_ID)` | Register successful contribution rights |
| `M` [NFT.policyMetadataChanged](CONTRACT_FUNCTIONS.md#zzznft) | None | `policyMetadataChanged()` | Announce changed display policy |
| `C` [NFT.rawFulfillRandomWords](CONTRACT_FUNCTIONS.md#zzznft) | `requestId: uint256`<br>`words: uint256[]` | `rawFulfillRandomWords(REQUEST_ID, ["RARITY_WORD", "ARTWORK_WORD"])` | Record original provider randomness |

</details>

<a id="zzzactivationentry"></a>

#### ActivationEntry

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `H` [ActivationEntry.executeReviewed](CONTRACT_FUNCTIONS.md#zzzactivationentry) | `request` [ZZZActivationEntry.Request](#input-zzzactivationentry-request)<br>`maximumLossBps: uint16`<br>`expectedContributionPolicy: bytes32`<br>`value: wei` (separate) | `executeReviewed(["NFT_ID", "POOL_ID", "0x0000000000000000000000000000000000000000", "ETH_INPUT_WEI", "MINIMUM_LIQUIDITY", "UNIX_DEADLINE", false], 300, EXPECTED_CONTRIBUTION_POLICY); value=ETH_INPUT_WEI wei` | Activate or grow attached LP |

<details>
<summary>Read functions and constants (8)</summary>

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `R` [ActivationEntry.ENTRY_ROUTING_VERSION](CONTRACT_FUNCTIONS.md#zzzactivationentry) | None | `ENTRY_ROUTING_VERSION()` | Read entry routing version |
| `R` [ActivationEntry.REVIEW_POLICY_VERSION](CONTRACT_FUNCTIONS.md#zzzactivationentry) | None | `REVIEW_POLICY_VERSION()` | Read review policy version |
| `R` [ActivationEntry.access](CONTRACT_FUNCTIONS.md#zzzactivationentry) | None | `access()` | Read access |
| `R` [ActivationEntry.activationAssets](CONTRACT_FUNCTIONS.md#zzzactivationentry) | None | `activationAssets()` | Read activation assets |
| `R` [ActivationEntry.pricingContext](CONTRACT_FUNCTIONS.md#zzzactivationentry) | `id: uint256`<br>`pool: bytes32`<br>`packed: uint256`<br>`gross: uint256` | `pricingContext(NFT_ID, POOL_ID, PACKED, GROSS)` | Read pricing context |
| `R` [ActivationEntry.registry](CONTRACT_FUNCTIONS.md#zzzactivationentry) | None | `registry()` | Read registry |
| `R` [ActivationEntry.sourceValue](CONTRACT_FUNCTIONS.md#zzzactivationentry) | `poolId: bytes32`<br>`amount0: uint256`<br>`amount1: uint256` | `sourceValue(POOL_ID, AMOUNT0, AMOUNT1)` | Read source value |
| `R` [ActivationEntry.validateOwner](CONTRACT_FUNCTIONS.md#zzzactivationentry) | `id: uint256`<br>`vaultCallHash: bytes32` | `validateOwner(NFT_ID, VAULT_CALL_HASH)` | Read validate owner |

</details>

<a id="zzznftmetadata"></a>

#### NFTMetadata

<details>
<summary>Read functions and constants (10)</summary>

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `R` [NFTMetadata.METADATA_LIFECYCLE_VERSION](CONTRACT_FUNCTIONS.md#zzznftmetadata) | None | `METADATA_LIFECYCLE_VERSION()` | Read metadata capability |
| `R` [NFTMetadata.access](CONTRACT_FUNCTIONS.md#zzznftmetadata) | None | `access()` | Read access |
| `R` [NFTMetadata.artworkItem](CONTRACT_FUNCTIONS.md#zzznftmetadata) | `rarity: uint8`<br>`item: uint256` | `artworkItem(RARITY, 0)` | Read artwork item |
| `R` [NFTMetadata.currentValue](CONTRACT_FUNCTIONS.md#zzznftmetadata) | `id: uint256` | `currentValue(NFT_ID)` | Read current value |
| `R` [NFTMetadata.evolutionOf](CONTRACT_FUNCTIONS.md#zzznftmetadata) | `id: uint256` | `evolutionOf(NFT_ID)` | Read canonical artwork stage |
| `R` [NFTMetadata.markedValue](CONTRACT_FUNCTIONS.md#zzznftmetadata) | `id: uint256` | `markedValue(NFT_ID)` | Read marked NFT liquidity |
| `R` [NFTMetadata.metadataLifecycleFingerprint](CONTRACT_FUNCTIONS.md#zzznftmetadata) | `id: uint256` | `metadataLifecycleFingerprint(ACTUAL_NFT_ID)` | Read lifecycle change hash |
| `R` [NFTMetadata.render](CONTRACT_FUNCTIONS.md#zzznftmetadata) | `input` [NFTMetadataInput](#input-nftmetadatainput) | `render(["ID", "RARITY", "PALETTE", "PATTERN", "STAGE", "TRAITS_READY", "VALUATION_AVAILABLE", "VALUE_USD", "ROYALTY_WEIGHT", "IPFS_BASE_URI"])` | Read render |
| `R` [NFTMetadata.tokenMetadata](CONTRACT_FUNCTIONS.md#zzznftmetadata) | `id: uint256` | `tokenMetadata(NFT_ID)` | Read canonical NFT metadata |
| `R` [NFTMetadata.validateBaseURI](CONTRACT_FUNCTIONS.md#zzznftmetadata) | `uri: string` | `validateBaseURI(REVIEWED_ARTWORK_ROOT_URI)` | Validate artwork root syntax |

</details>

<a id="calls-internals"></a>

### Bound modules, helpers and factories

<a id="zzzcontributionpricing"></a>

#### ContributionPricing

<details>
<summary>Read functions and constants (17)</summary>

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `R` [ContributionPricing.ENTRY_REVIEW_VERSION](CONTRACT_FUNCTIONS.md#zzzcontributionpricing) | None | `ENTRY_REVIEW_VERSION()` | Read entry review version |
| `R` [ContributionPricing.EXECUTION_PRICE_VERSION](CONTRACT_FUNCTIONS.md#zzzcontributionpricing) | None | `EXECUTION_PRICE_VERSION()` | Read execution pricing version |
| `R` [ContributionPricing.RESIDUAL_REINVEST_VERSION](CONTRACT_FUNCTIONS.md#zzzcontributionpricing) | None | `RESIDUAL_REINVEST_VERSION()` | Read residual reinvest capability |
| `R` [ContributionPricing.access](CONTRACT_FUNCTIONS.md#zzzcontributionpricing) | None | `access()` | Read access |
| `R` [ContributionPricing.active](CONTRACT_FUNCTIONS.md#zzzcontributionpricing) | None | `active()` | Read active |
| `R` [ContributionPricing.assertDeployed](CONTRACT_FUNCTIONS.md#zzzcontributionpricing) | `bucket: uint256`<br>`maxIdleBps: uint16` | `assertDeployed(BUCKET_ID, MAX_IDLE_BPS)` | Read assert deployed |
| `R` [ContributionPricing.assertPortfolioUtilization](CONTRACT_FUNCTIONS.md#zzzcontributionpricing) | `bucket: uint256`<br>`price0: uint256`<br>`price1: uint256`<br>`scale0: uint256`<br>`scale1: uint256` | `assertPortfolioUtilization(BUCKET_ID, PRICE0, PRICE1, SCALE0, SCALE1)` | Read assert portfolio utilization |
| `R` [ContributionPricing.checkMaintenance](CONTRACT_FUNCTIONS.md#zzzcontributionpricing) | `bucket: uint256`<br>`beforeValue: uint256`<br>`price0: uint256`<br>`price1: uint256`<br>`scale0: uint256`<br>`scale1: uint256`<br>`lossBps: uint16`<br>`maxIdleBps: uint16`<br>`expectedMaintenancePolicy: bytes32` | `checkMaintenance(BUCKET_ID, BEFORE_VALUE, PRICE0, PRICE1, SCALE0, SCALE1, LOSS_BPS, MAX_IDLE_BPS, EXPECTED_MAINTENANCE_POLICY)` | Read check maintenance |
| `R` [ContributionPricing.compoundReady](CONTRACT_FUNCTIONS.md#zzzcontributionpricing) | `bucket: uint256` | `compoundReady(BUCKET_ID)` | Read compound ready |
| `R` [ContributionPricing.entryIdleLimit](CONTRACT_FUNCTIONS.md#zzzcontributionpricing) | `bucket: uint256` | `entryIdleLimit(BUCKET_ID)` | Read entry idle limit |
| `R` [ContributionPricing.historicalValue](CONTRACT_FUNCTIONS.md#zzzcontributionpricing) | `bucket: uint256` | `historicalValue(BUCKET_ID)` | Read zero compatibility sentinel |
| `R` [ContributionPricing.idleValue](CONTRACT_FUNCTIONS.md#zzzcontributionpricing) | `bucket: uint256` | `idleValue(BUCKET_ID)` | Read idle value |
| `R` [ContributionPricing.nav](CONTRACT_FUNCTIONS.md#zzzcontributionpricing) | `bucket: uint256` | `nav(BUCKET_ID)` | Read nav |
| `R` [ContributionPricing.oracle](CONTRACT_FUNCTIONS.md#zzzcontributionpricing) | None | `oracle()` | Read oracle |
| `R` [ContributionPricing.validateRebalance](CONTRACT_FUNCTIONS.md#zzzcontributionpricing) | `bucket: uint256`<br>`minimumLiquidity: uint128`<br>`emergency: bool`<br>`checks: uint8` | `validateRebalance(BUCKET_ID, MINIMUM_LIQUIDITY, EMERGENCY_ACTIVE, RETAINED_CHECKS)` | Validate public rebalance timing |
| `R` [ContributionPricing.validateResidualClose](CONTRACT_FUNCTIONS.md#zzzcontributionpricing) | `bucket: uint256`<br>`busy: bool` | `validateResidualClose(BUCKET_ID, BUDGET_BUSY)` | Validate raw residual closure |
| `R` [ContributionPricing.valueBucket](CONTRACT_FUNCTIONS.md#zzzcontributionpricing) | `bucket: uint256`<br>`amount0: uint256`<br>`amount1: uint256` | `valueBucket(BUCKET_ID, AMOUNT0, AMOUNT1)` | Read value bucket |

</details>

<details>
<summary>Contract-only calls: use the parent workflow (8)</summary>

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `M` [ContributionPricing.begin](CONTRACT_FUNCTIONS.md#zzzcontributionpricing) | `nft: uint256`<br>`bucket: uint256`<br>`packed: uint256`<br>`inputUSD: uint256`<br>`limits: uint32` | `begin(NFT_ID, BUCKET_ID, PACKED, INPUT_USD, LIMITS)` | Begin contribution pricing |
| `M` [ContributionPricing.beginEntryReviewed](CONTRACT_FUNCTIONS.md#zzzcontributionpricing) | `nft: uint256`<br>`pool: bytes32`<br>`source: address`<br>`amount: uint256`<br>`maximumLossBps: uint16`<br>`expectedContributionPolicy: bytes32` | `beginEntryReviewed(NFT_ID, POOL_ID, SOURCE_ADDRESS, AMOUNT, MAXIMUM_LOSS_BPS, EXPECTED_CONTRIBUTION_POLICY)` | Capture reviewed contribution context |
| `M` [ContributionPricing.contributionNav](CONTRACT_FUNCTIONS.md#zzzcontributionpricing) | `bucket: uint256` | `contributionNav(BUCKET_ID)` | Measure incumbent attributed NAV |
| `M` [ContributionPricing.emergencyExecution](CONTRACT_FUNCTIONS.md#zzzcontributionpricing) | `bucket: uint256`<br>`opening: bool` | `emergencyExecution(BUCKET_ID, OPENING_SCOPE)` | Manage priced manual scope |
| `M` [ContributionPricing.endEntry](CONTRACT_FUNCTIONS.md#zzzcontributionpricing) | None | `endEntry()` | Close reviewed entry context |
| `M` [ContributionPricing.endMaintenance](CONTRACT_FUNCTIONS.md#zzzcontributionpricing) | `bucket: uint256` | `endMaintenance(BUCKET_ID)` | End maintenance pricing scope |
| `M` [ContributionPricing.finish](CONTRACT_FUNCTIONS.md#zzzcontributionpricing) | `bucket: uint256`<br>`inputUSD: uint256`<br>`supply: uint256`<br>`incumbentNAV: uint256`<br>`incumbentDeployed: uint256`<br>`deployed: uint256`<br>`idle: uint256`<br>`limits: uint32` | `finish(BUCKET_ID, INPUT_USD, SUPPLY, INCUMBENT_NAV, INCUMBENT_DEPLOYED, DEPLOYED, IDLE, LIMITS)` | Finish contribution pricing context |
| `M` [ContributionPricing.markMaintenance](CONTRACT_FUNCTIONS.md#zzzcontributionpricing) | `bucket: uint256` | `markMaintenance(BUCKET_ID)` | Begin captured maintenance scope |

</details>

<a id="zzzliquiditymanager"></a>

#### LiquidityManager

<details>
<summary>Read functions and constants (27)</summary>

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `R` [LiquidityManager.EMERGENCY_REBALANCE_VERSION](CONTRACT_FUNCTIONS.md#zzzliquiditymanager) | None | `EMERGENCY_REBALANCE_VERSION()` | Read emergency rebalance version |
| `R` [LiquidityManager.EXECUTION_PRICE_VERSION](CONTRACT_FUNCTIONS.md#zzzliquiditymanager) | None | `EXECUTION_PRICE_VERSION()` | Read execution pricing version |
| `R` [LiquidityManager.EXECUTION_QUALITY_VERSION](CONTRACT_FUNCTIONS.md#zzzliquiditymanager) | None | `EXECUTION_QUALITY_VERSION()` | Read execution quality version |
| `R` [LiquidityManager.LP_ROUTING_VERSION](CONTRACT_FUNCTIONS.md#zzzliquiditymanager) | None | `LP_ROUTING_VERSION()` | Read lp routing version |
| `R` [LiquidityManager.PORTFOLIO_VERSION](CONTRACT_FUNCTIONS.md#zzzliquiditymanager) | None | `PORTFOLIO_VERSION()` | Read portfolio version |
| `R` [LiquidityManager.RESIDUAL_EXIT_VERSION](CONTRACT_FUNCTIONS.md#zzzliquiditymanager) | None | `RESIDUAL_EXIT_VERSION()` | Read residual exit version |
| `R` [LiquidityManager.access](CONTRACT_FUNCTIONS.md#zzzliquiditymanager) | None | `access()` | Read access |
| `R` [LiquidityManager.activeSecondaryCount](CONTRACT_FUNCTIONS.md#zzzliquiditymanager) | None | `activeSecondaryCount()` | Read active secondary count |
| `R` [LiquidityManager.amounts](CONTRACT_FUNCTIONS.md#zzzliquiditymanager) | `id: uint256` | `amounts(LP_TOKEN_ID)` | Read amounts |
| `R` [LiquidityManager.balanceContext](CONTRACT_FUNCTIONS.md#zzzliquiditymanager) | `targetPool: bytes32` | `balanceContext(POOL_ID)` | Read balance context |
| `R` [LiquidityManager.balancingRouter](CONTRACT_FUNCTIONS.md#zzzliquiditymanager) | None | `balancingRouter()` | Read balancing router |
| `R` [LiquidityManager.executionConfig](CONTRACT_FUNCTIONS.md#zzzliquiditymanager) | `pool: bytes32`<br>`ops: bool` | `executionConfig(POOL_ID, OPS)` | Read execution config |
| `R` [LiquidityManager.executionHybridReplacement](CONTRACT_FUNCTIONS.md#zzzliquiditymanager) | `pool: bytes32` | `executionHybridReplacement(POOL_ID)` | Read execution hybrid replacement |
| `R` [LiquidityManager.executionOrdinaryReplacement](CONTRACT_FUNCTIONS.md#zzzliquiditymanager) | None | `executionOrdinaryReplacement()` | Read execution ordinary replacement |
| `R` [LiquidityManager.executionPortfolioFingerprint](CONTRACT_FUNCTIONS.md#zzzliquiditymanager) | `main: uint256` | `executionPortfolioFingerprint(LP_TOKEN_ID)` | Read execution portfolio fingerprint |
| `R` [LiquidityManager.executionSpot](CONTRACT_FUNCTIONS.md#zzzliquiditymanager) | `pool: bytes32` | `executionSpot(POOL_ID)` | Read execution spot |
| `R` [LiquidityManager.executionStrategy](CONTRACT_FUNCTIONS.md#zzzliquiditymanager) | None | `executionStrategy()` | Read execution arithmetic helper |
| `R` [LiquidityManager.permit2](CONTRACT_FUNCTIONS.md#zzzliquiditymanager) | None | `permit2()` | Read permit2 |
| `R` [LiquidityManager.poolManager](CONTRACT_FUNCTIONS.md#zzzliquiditymanager) | None | `poolManager()` | Read pool manager |
| `R` [LiquidityManager.portfolioAmounts](CONTRACT_FUNCTIONS.md#zzzliquiditymanager) | `main: uint256` | `portfolioAmounts(LP_TOKEN_ID)` | Read portfolio amounts |
| `R` [LiquidityManager.portfolioFingerprint](CONTRACT_FUNCTIONS.md#zzzliquiditymanager) | `main: uint256` | `portfolioFingerprint(LP_TOKEN_ID)` | Read physical portfolio identity |
| `R` [LiquidityManager.positionManager](CONTRACT_FUNCTIONS.md#zzzliquiditymanager) | None | `positionManager()` | Read position manager |
| `R` [LiquidityManager.positionOperator](CONTRACT_FUNCTIONS.md#zzzliquiditymanager) | None | `positionOperator()` | Read position operator |
| `R` [LiquidityManager.secondaryId](CONTRACT_FUNCTIONS.md#zzzliquiditymanager) | `main: uint256` | `secondaryId(LP_TOKEN_ID)` | Read secondary id |
| `R` [LiquidityManager.spot](CONTRACT_FUNCTIONS.md#zzzliquiditymanager) | `poolId: bytes32` | `spot(POOL_ID)` | Read spot |
| `R` [LiquidityManager.stateView](CONTRACT_FUNCTIONS.md#zzzliquiditymanager) | None | `stateView()` | Read state view |
| `R` [LiquidityManager.ticks](CONTRACT_FUNCTIONS.md#zzzliquiditymanager) | `id: uint256` | `ticks(LP_TOKEN_ID)` | Read ticks |

</details>

<details>
<summary>Contract-only calls: use the parent workflow (10)</summary>

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `M` [LiquidityManager.balance](CONTRACT_FUNCTIONS.md#zzzliquiditymanager) | `targetPool: bytes32`<br>`existingLpId: uint256`<br>`amount0: uint256`<br>`amount1: uint256`<br>`deadline: uint256`<br>`value: wei` (separate) | `balance(POOL_ID, LP_TOKEN_ID, AMOUNT0, AMOUNT1, UNIX_DEADLINE); value=SETTLEMENT_WEI wei` | Balance attributed token inventory |
| `M` [LiquidityManager.beginEmergency](CONTRACT_FUNCTIONS.md#zzzliquiditymanager) | None | `beginEmergency()` | Begin reviewed emergency context |
| `M` [LiquidityManager.close](CONTRACT_FUNCTIONS.md#zzzliquiditymanager) | `pool: bytes32`<br>`id: uint256`<br>`deadline: uint256` | `close(POOL_ID, LP_TOKEN_ID, UNIX_DEADLINE)` | Close registered main LP |
| `M` [LiquidityManager.closeSecondary](CONTRACT_FUNCTIONS.md#zzzliquiditymanager) | `pool: bytes32`<br>`main: uint256`<br>`deadline: uint256` | `closeSecondary(POOL_ID, LP_TOKEN_ID, UNIX_DEADLINE)` | Close registered residual LP |
| `M` [LiquidityManager.collect](CONTRACT_FUNCTIONS.md#zzzliquiditymanager) | `pool: bytes32`<br>`id: uint256`<br>`deadline: uint256` | `collect(POOL_ID, LP_TOKEN_ID, UNIX_DEADLINE)` | Harvest actual position fees |
| `M` [LiquidityManager.endEmergency](CONTRACT_FUNCTIONS.md#zzzliquiditymanager) | None | `endEmergency()` | Close emergency operation context |
| `M` [LiquidityManager.increase](CONTRACT_FUNCTIONS.md#zzzliquiditymanager) | `pool: bytes32`<br>`id: uint256`<br>`a0: uint256`<br>`a1: uint256`<br>`minL: uint128`<br>`deadline: uint256`<br>`value: wei` (separate) | `increase(POOL_ID, LP_TOKEN_ID, A0, A1, MIN_L, UNIX_DEADLINE); value=SETTLEMENT_WEI wei` | Grow existing attached LP |
| `M` [LiquidityManager.mint](CONTRACT_FUNCTIONS.md#zzzliquiditymanager) | `pool: bytes32`<br>`lower: int24`<br>`upper: int24`<br>`a0: uint256`<br>`a1: uint256`<br>`minL: uint128`<br>`deadline: uint256`<br>`value: wei` (separate) | `mint(POOL_ID, LOWER_TICK, UPPER_TICK, A0, A1, MIN_L, UNIX_DEADLINE); value=SETTLEMENT_WEI wei` | Mint authenticated NFT position |
| `M` [LiquidityManager.swap](CONTRACT_FUNCTIONS.md#zzzliquiditymanager) | `poolId: bytes32`<br>`zeroForOne: bool`<br>`amountIn: uint256`<br>`minimumOut: uint256`<br>`deadline: uint256`<br>`value: wei` (separate) | `swap(POOL_ID, ZERO_FOR_ONE, AMOUNT_IN, MINIMUM_OUT, UNIX_DEADLINE); value=SETTLEMENT_WEI wei` | Execute authenticated bounded swap |
| `C` [LiquidityManager.unlockCallback](CONTRACT_FUNCTIONS.md#zzzliquiditymanager) | `data: bytes` | `unlockCallback(0x)` | Settle authenticated core callback |

</details>

<a id="zzzlppositionexecutor"></a>

#### LPPositionExecutor

<details>
<summary>Read functions and constants (16)</summary>

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `R` [LPPositionExecutor.EXECUTION_PRICE_VERSION](CONTRACT_FUNCTIONS.md#zzzlppositionexecutor) | None | `EXECUTION_PRICE_VERSION()` | Read execution pricing version |
| `R` [LPPositionExecutor.LP_POSITION_EXECUTOR_VERSION](CONTRACT_FUNCTIONS.md#zzzlppositionexecutor) | None | `LP_POSITION_EXECUTOR_VERSION()` | Read lp position executor version |
| `R` [LPPositionExecutor.RESIDUAL_EXIT_VERSION](CONTRACT_FUNCTIONS.md#zzzlppositionexecutor) | None | `RESIDUAL_EXIT_VERSION()` | Read residual exit version |
| `R` [LPPositionExecutor.access](CONTRACT_FUNCTIONS.md#zzzlppositionexecutor) | None | `access()` | Read access |
| `R` [LPPositionExecutor.activeSecondaryCount](CONTRACT_FUNCTIONS.md#zzzlppositionexecutor) | None | `activeSecondaryCount()` | Read active secondary count |
| `R` [LPPositionExecutor.amounts](CONTRACT_FUNCTIONS.md#zzzlppositionexecutor) | `id: uint256` | `amounts(LP_TOKEN_ID)` | Read amounts |
| `R` [LPPositionExecutor.balancingRouter](CONTRACT_FUNCTIONS.md#zzzlppositionexecutor) | None | `balancingRouter()` | Read balancing router |
| `R` [LPPositionExecutor.liquidityManager](CONTRACT_FUNCTIONS.md#zzzlppositionexecutor) | None | `liquidityManager()` | Read liquidity manager |
| `R` [LPPositionExecutor.permit2](CONTRACT_FUNCTIONS.md#zzzlppositionexecutor) | None | `permit2()` | Read permit2 |
| `R` [LPPositionExecutor.poolManager](CONTRACT_FUNCTIONS.md#zzzlppositionexecutor) | None | `poolManager()` | Read pool manager |
| `R` [LPPositionExecutor.portfolioAmounts](CONTRACT_FUNCTIONS.md#zzzlppositionexecutor) | `mainId: uint256` | `portfolioAmounts(LP_TOKEN_ID)` | Read portfolio amounts |
| `R` [LPPositionExecutor.portfolioFingerprint](CONTRACT_FUNCTIONS.md#zzzlppositionexecutor) | `mainId: uint256` | `portfolioFingerprint(LP_TOKEN_ID)` | Read physical portfolio identity |
| `R` [LPPositionExecutor.positionManager](CONTRACT_FUNCTIONS.md#zzzlppositionexecutor) | None | `positionManager()` | Read position manager |
| `R` [LPPositionExecutor.secondaryId](CONTRACT_FUNCTIONS.md#zzzlppositionexecutor) | `input0: uint256` | `secondaryId(LP_TOKEN_ID)` | Read secondary id |
| `R` [LPPositionExecutor.stateView](CONTRACT_FUNCTIONS.md#zzzlppositionexecutor) | None | `stateView()` | Read state view |
| `R` [LPPositionExecutor.ticks](CONTRACT_FUNCTIONS.md#zzzlppositionexecutor) | `id: uint256` | `ticks(LP_TOKEN_ID)` | Read ticks |

</details>

<details>
<summary>Contract-only calls: use the parent workflow (5)</summary>

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `M` [LPPositionExecutor.close](CONTRACT_FUNCTIONS.md#zzzlppositionexecutor) | `poolId: bytes32`<br>`id: uint256`<br>`deadline: uint256` | `close(POOL_ID, LP_TOKEN_ID, UNIX_DEADLINE)` | Close registered main LP |
| `M` [LPPositionExecutor.closeSecondary](CONTRACT_FUNCTIONS.md#zzzlppositionexecutor) | `poolId: bytes32`<br>`main: uint256`<br>`deadline: uint256` | `closeSecondary(POOL_ID, LP_TOKEN_ID, UNIX_DEADLINE)` | Close registered residual LP |
| `M` [LPPositionExecutor.collect](CONTRACT_FUNCTIONS.md#zzzlppositionexecutor) | `poolId: bytes32`<br>`id: uint256`<br>`deadline: uint256` | `collect(POOL_ID, LP_TOKEN_ID, UNIX_DEADLINE)` | Harvest actual position fees |
| `M` [LPPositionExecutor.increase](CONTRACT_FUNCTIONS.md#zzzlppositionexecutor) | `poolId: bytes32`<br>`id: uint256`<br>`amount0: uint256`<br>`amount1: uint256`<br>`minimumLiquidity: uint128`<br>`deadline: uint256`<br>`value: wei` (separate) | `increase(POOL_ID, LP_TOKEN_ID, AMOUNT0, AMOUNT1, MINIMUM_LIQUIDITY, UNIX_DEADLINE); value=SETTLEMENT_WEI wei` | Grow existing attached LP |
| `M` [LPPositionExecutor.mint](CONTRACT_FUNCTIONS.md#zzzlppositionexecutor) | `poolId: bytes32`<br>`lower: int24`<br>`upper: int24`<br>`amount0: uint256`<br>`amount1: uint256`<br>`minimumLiquidity: uint128`<br>`deadline: uint256`<br>`value: wei` (separate) | `mint(POOL_ID, LOWER_TICK, UPPER_TICK, AMOUNT0, AMOUNT1, MINIMUM_LIQUIDITY, UNIX_DEADLINE); value=SETTLEMENT_WEI wei` | Mint authenticated NFT position |

</details>

<a id="zzzlpbalancemath"></a>

#### LPBalanceMath

<details>
<summary>Read functions and constants (25)</summary>

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `R` [LPBalanceMath.EXECUTION_PRICE_VERSION](CONTRACT_FUNCTIONS.md#zzzlpbalancemath) | None | `EXECUTION_PRICE_VERSION()` | Read execution pricing version |
| `R` [LPBalanceMath.LP_BALANCE_MATH_VERSION](CONTRACT_FUNCTIONS.md#zzzlpbalancemath) | None | `LP_BALANCE_MATH_VERSION()` | Read lp balance math version |
| `R` [LPBalanceMath.assertPortfolioUtilization](CONTRACT_FUNCTIONS.md#zzzlpbalancemath) | `bucket: uint256`<br>`price0: uint256`<br>`price1: uint256`<br>`scale0: uint256`<br>`scale1: uint256` | `assertPortfolioUtilization(BUCKET_ID, ETH_PRICE_USD18, ZZZ_PRICE_USD18, ETH_RAW_SCALE, ZZZ_RAW_SCALE)` | Check main residual allocation |
| `R` [LPBalanceMath.balancer](CONTRACT_FUNCTIONS.md#zzzlpbalancemath) | None | `balancer()` | Read balancer |
| `R` [LPBalanceMath.checkMaintenance](CONTRACT_FUNCTIONS.md#zzzlpbalancemath) | `bucket: uint256`<br>`beforeValue: uint256`<br>`price0: uint256`<br>`price1: uint256`<br>`scale0: uint256`<br>`scale1: uint256`<br>`lossBps: uint16`<br>`maxIdleBps: uint16`<br>`expectedPolicy: bytes32` | `checkMaintenance(BUCKET_ID, STARTING_USD18, ETH_PRICE_USD18, ZZZ_PRICE_USD18, ETH_RAW_SCALE, ZZZ_RAW_SCALE, MAINTENANCE_LOSS_BPS, MAX_IDLE_BPS, MAINTENANCE_POLICY_HASH)` | Check maintenance value budget |
| `R` [LPBalanceMath.compoundReady](CONTRACT_FUNCTIONS.md#zzzlpbalancemath) | `bucket: uint256`<br>`budget: address` | `compoundReady(BUCKET_ID, VAULT_BUDGET_ADDRESS)` | Check compound eligibility |
| `R` [LPBalanceMath.deploymentAmounts](CONTRACT_FUNCTIONS.md#zzzlpbalancemath) | `current: uint160`<br>`lower: int24`<br>`upper: int24`<br>`amount0: uint256`<br>`amount1: uint256` | `deploymentAmounts(CURRENT, LOWER_TICK, UPPER_TICK, AMOUNT0, AMOUNT1)` | Read deployment amounts |
| `R` [LPBalanceMath.deploymentDebts](CONTRACT_FUNCTIONS.md#zzzlpbalancemath) | `current: uint160`<br>`lower: int24`<br>`upper: int24`<br>`liquidity: uint128` | `deploymentDebts(CURRENT, LOWER_TICK, UPPER_TICK, LIQUIDITY)` | Read deployment debts |
| `R` [LPBalanceMath.evaluate](CONTRACT_FUNCTIONS.md#zzzlpbalancemath) | `x` [ZZZLPBalanceMath.Context](#input-zzzlpbalancemath-context)<br>`price: uint160`<br>`a0: uint256`<br>`a1: uint256` | `evaluate(["TARGET", "SPOT", "LOWER", "UPPER", "AMOUNT0", "AMOUNT1", ["LOWER0", "UPPER0", "LOWER1", "UPPER1", "SCALE1", "REFERENCE_X96", "EXTRA_LOSS"], "MAIN_FLOOR", ["MARKS", "MARKS", "MARKS", "MARKS"]], PRICE, A0, A1)` | Read evaluate |
| `R` [LPBalanceMath.executionMinimumOutput](CONTRACT_FUNCTIONS.md#zzzlpbalancemath) | `pool: bytes32`<br>`direction: bool`<br>`amount: uint256` | `executionMinimumOutput(EXECUTION_POOL_ID, DIRECTION, INPUT_RAW)` | Calculate guarded execution minimum |
| `R` [LPBalanceMath.executionMinimumOutputForExit](CONTRACT_FUNCTIONS.md#zzzlpbalancemath) | `pool: bytes32`<br>`direction: bool`<br>`amount: uint256` | `executionMinimumOutputForExit(POOL_ID, ZERO_FOR_ONE, EXACT_INPUT)` | Read guarded manual output |
| `R` [LPBalanceMath.executionPrices](CONTRACT_FUNCTIONS.md#zzzlpbalancemath) | `token: address` | `executionPrices(ZZZ_ADDRESS)` | Read execution price vector |
| `R` [LPBalanceMath.executionTarget](CONTRACT_FUNCTIONS.md#zzzlpbalancemath) | `pool: bytes32` | `executionTarget(LP_DESTINATION_POOL_ID)` | Read captured target geometry |
| `R` [LPBalanceMath.executionValidateExitPrice](CONTRACT_FUNCTIONS.md#zzzlpbalancemath) | `pool: bytes32` | `executionValidateExitPrice(POOL_ID)` | Validate manual spot band |
| `R` [LPBalanceMath.executionValidatePrice](CONTRACT_FUNCTIONS.md#zzzlpbalancemath) | `pool: bytes32` | `executionValidatePrice(POOL_ID)` | Validate captured venue price |
| `R` [LPBalanceMath.fixedZZZ](CONTRACT_FUNCTIONS.md#zzzlpbalancemath) | None | `fixedZZZ()` | Read fixed ZZZ identity |
| `R` [LPBalanceMath.maintenanceValues](CONTRACT_FUNCTIONS.md#zzzlpbalancemath) | `bucket: uint256`<br>`price0: uint256`<br>`price1: uint256`<br>`scale0: uint256`<br>`scale1: uint256` | `maintenanceValues(BUCKET_ID, ETH_PRICE_USD18, ZZZ_PRICE_USD18, ETH_RAW_SCALE, ZZZ_RAW_SCALE)` | Value maintenance principal |
| `R` [LPBalanceMath.minimumOutput](CONTRACT_FUNCTIONS.md#zzzlpbalancemath) | `p` [ZZZLPBalanceMath.Prices](#input-zzzlpbalancemath-prices)<br>`direction: bool`<br>`amount: uint256`<br>`loss: uint16`<br>`fee: uint256` | `minimumOutput(["ETH_LOWER_USD18", "ETH_UPPER_USD18", "ZZZ_LOWER_USD18", "ZZZ_UPPER_USD18", "ZZZ_RAW_SCALE", "REFERENCE_SQRT_PRICE_X96", "ADDITIONAL_LOSS_BPS"], DIRECTION, INPUT_RAW, GROSS_LOSS_BPS, DIRECTIONAL_FEE_PPM)` | Calculate fee-aware output minimum |
| `R` [LPBalanceMath.nativeConfig](CONTRACT_FUNCTIONS.md#zzzlpbalancemath) | `pool: bytes32`<br>`requireOperations: bool` | `nativeConfig(POOL_ID, REQUIRE_OPERATIONS)` | Validate native pool configuration |
| `R` [LPBalanceMath.policyFingerprint](CONTRACT_FUNCTIONS.md#zzzlpbalancemath) | `target: bytes32`<br>`venue: bytes32` | `policyFingerprint(LP_DESTINATION_POOL_ID, EXECUTION_POOL_ID_OR_ZERO)` | Read execution policy commitment |
| `R` [LPBalanceMath.principalAmounts](CONTRACT_FUNCTIONS.md#zzzlpbalancemath) | `positionManager: address`<br>`state: address`<br>`id: uint256` | `principalAmounts(POSITION_MANAGER_ADDRESS, STATE_ADDRESS, LP_TOKEN_ID)` | Read principal amounts |
| `R` [LPBalanceMath.seed](CONTRACT_FUNCTIONS.md#zzzlpbalancemath) | `x` [ZZZLPBalanceMath.Context](#input-zzzlpbalancemath-context)<br>`direction: bool`<br>`fee: uint256` | `seed(["TARGET", "SPOT", "LOWER", "UPPER", "AMOUNT0", "AMOUNT1", ["LOWER0", "UPPER0", "LOWER1", "UPPER1", "SCALE1", "REFERENCE_X96", "EXTRA_LOSS"], "MAIN_FLOOR", ["MARKS", "MARKS", "MARKS", "MARKS"]], DIRECTION, FEE)` | Read seed |
| `R` [LPBalanceMath.validSpot](CONTRACT_FUNCTIONS.md#zzzlpbalancemath) | `price: uint160`<br>`referencePrice: uint160`<br>`deviation: uint16` | `validSpot(SPOT_SQRT_PRICE_X96, REFERENCE_SQRT_PRICE_X96, MAX_DEVIATION_BPS)` | Check spot deviation band |
| `R` [LPBalanceMath.validateRebalance](CONTRACT_FUNCTIONS.md#zzzlpbalancemath) | `bucket: uint256`<br>`minimumLiquidity: uint128`<br>`emergency: bool`<br>`checks: uint8` | `validateRebalance(BUCKET_ID, MINIMUM_LIQUIDITY, EMERGENCY_MODE, RETAINED_CHECKS_MASK)` | Check rebalance prerequisites |
| `R` [LPBalanceMath.validateResidualClose](CONTRACT_FUNCTIONS.md#zzzlpbalancemath) | `bucket: uint256`<br>`busy: bool` | `validateResidualClose(BUCKET_ID, ACTUAL_BUDGET_BUSY)` | Check residual close prerequisites |

</details>

<a id="zzzv4routeexecutor"></a>

#### V4RouteExecutor

<details>
<summary>Read functions and constants (7)</summary>

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `R` [V4RouteExecutor.NATIVE_ASSET_CODE_HASH](CONTRACT_FUNCTIONS.md#zzzv4routeexecutor) | None | `NATIVE_ASSET_CODE_HASH()` | Read native asset code hash |
| `R` [V4RouteExecutor.ROUTE_DOMAIN](CONTRACT_FUNCTIONS.md#zzzv4routeexecutor) | None | `ROUTE_DOMAIN()` | Read route domain |
| `R` [V4RouteExecutor.parent](CONTRACT_FUNCTIONS.md#zzzv4routeexecutor) | None | `parent()` | Read parent |
| `R` [V4RouteExecutor.route](CONTRACT_FUNCTIONS.md#zzzv4routeexecutor) | `id: bytes32` | `route(REVIEWED_ROUTE_ID)` | Read route |
| `R` [V4RouteExecutor.routeEnabled](CONTRACT_FUNCTIONS.md#zzzv4routeexecutor) | `input0: bytes32` | `routeEnabled(REVIEWED_ROUTE_ID)` | Read route enabled |
| `R` [V4RouteExecutor.routeExists](CONTRACT_FUNCTIONS.md#zzzv4routeexecutor) | `input0: bytes32` | `routeExists(REVIEWED_ROUTE_ID)` | Read route exists |
| `R` [V4RouteExecutor.validate](CONTRACT_FUNCTIONS.md#zzzv4routeexecutor) | `id: bytes32` | `validate(REVIEWED_ROUTE_ID)` | Read validate |

</details>

<details>
<summary>Contract-only calls: use the parent workflow (4)</summary>

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `M` [V4RouteExecutor.addRoute](CONTRACT_FUNCTIONS.md#zzzv4routeexecutor) | `policy` [ZZZV4RouteExecutor.Policy](#input-zzzv4routeexecutor-policy-468a198462fa) | `addRoute(["SOURCE_ADDRESS", "OUTPUT_ADDRESS", ["0x0000000000000000000000000000000000000000", "ZZZ_ADDRESS", "FEE", "TICK_SPACING", "0x0000000000000000000000000000000000000000"], "POOL_MANAGER_ADDRESS", "STATE_VIEW_ADDRESS", "SOURCE_CODE_HASH", "OUTPUT_CODE_HASH", "POOL_MANAGER_CODE_HASH", "STATE_VIEW_CODE_HASH", "REVIEW_HASH"])` | Admit reviewed swap route |
| `M` [V4RouteExecutor.execute](CONTRACT_FUNCTIONS.md#zzzv4routeexecutor) | `id: bytes32`<br>`amountIn: uint256`<br>`minimumOut: uint256`<br>`deadline: uint256`<br>`value: wei` (separate) | `execute(REVIEWED_ROUTE_ID, AMOUNT_IN, MINIMUM_OUT, UNIX_DEADLINE); value=SETTLEMENT_WEI wei` | Execute authenticated conversion route |
| `M` [V4RouteExecutor.setRouteEnabled](CONTRACT_FUNCTIONS.md#zzzv4routeexecutor) | `id: bytes32`<br>`enabled: bool` | `setRouteEnabled(REVIEWED_ROUTE_ID, false)` | Enable or disable reviewed route |
| `C` [V4RouteExecutor.unlockCallback](CONTRACT_FUNCTIONS.md#zzzv4routeexecutor) | `payload: bytes` | `unlockCallback(PAYLOAD)` | Settle authenticated core callback |

</details>

<a id="zzzcustodyvalidation"></a>

#### CustodyValidation

<details>
<summary>Read functions and constants (15)</summary>

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `R` [CustodyValidation.access](CONTRACT_FUNCTIONS.md#zzzcustodyvalidation) | None | `access()` | Read access |
| `R` [CustodyValidation.captureConsolidation](CONTRACT_FUNCTIONS.md#zzzcustodyvalidation) | `r` [EmergencyRebalance](#input-emergencyrebalance-d438d031b205)<br>`forced: bool` | `captureConsolidation(["BUCKET_ID", "CONSOLIDATION_CUSTODY_HASH", "14", "CURRENT_MAIN_LOWER_TICK", "CURRENT_MAIN_UPPER_TICK", "0x0000000000000000000000000000000000000000000000000000000000000000", false, "0", "0", "MINIMUM_ADDED_LIQUIDITY", "UNIX_DEADLINE", "REVIEW_HASH"], false)` | Capture same-main consolidation proof |
| `R` [CustodyValidation.captureResidualClose](CONTRACT_FUNCTIONS.md#zzzcustodyvalidation) | `encoded: bytes` | `captureResidualClose(ENCODED_PARKING_REQUEST)` | Capture raw residual-close proof |
| `R` [CustodyValidation.consolidationCustodyHash](CONTRACT_FUNCTIONS.md#zzzcustodyvalidation) | `bucket: uint256` | `consolidationCustodyHash(BUCKET_ID)` | Read consolidation custody hash |
| `R` [CustodyValidation.consolidationEmergencyFingerprint](CONTRACT_FUNCTIONS.md#zzzcustodyvalidation) | `request` [EmergencyRebalance](#input-emergencyrebalance-f5e1cc12739a) | `consolidationEmergencyFingerprint(["BUCKET_ID", "CONSOLIDATION_CUSTODY_HASH", "14", "CURRENT_MAIN_LOWER_TICK", "CURRENT_MAIN_UPPER_TICK", "0x0000000000000000000000000000000000000000000000000000000000000000", false, "0", "0", "MINIMUM_ADDED_LIQUIDITY", "UNIX_DEADLINE", "REVIEW_HASH"])` | Read forced consolidation context |
| `R` [CustodyValidation.emergencyCustodyHash](CONTRACT_FUNCTIONS.md#zzzcustodyvalidation) | `bucket: uint256` | `emergencyCustodyHash(BUCKET_ID)` | Read emergency custody identity |
| `R` [CustodyValidation.emergencyFingerprint](CONTRACT_FUNCTIONS.md#zzzcustodyvalidation) | `request` [EmergencyRebalance](#input-emergencyrebalance-31ee79ed44cb) | `emergencyFingerprint(["BUCKET_ID", "CUSTODY_HASH", "31", "LOWER_TICK", "UPPER_TICK", "SWAP_POOL", "ZERO_FOR_ONE", "AMOUNT_IN", "MINIMUM_OUT", "MINIMUM_LIQUIDITY", "UNIX_DEADLINE", "REVIEW_HASH"])` | Read emergency fingerprint |
| `R` [CustodyValidation.migration](CONTRACT_FUNCTIONS.md#zzzcustodyvalidation) | None | `migration()` | Read migration |
| `R` [CustodyValidation.residualMainFingerprint](CONTRACT_FUNCTIONS.md#zzzcustodyvalidation) | `bucket: uint256` | `residualMainFingerprint(BUCKET_ID)` | Read residual main fingerprint |
| `R` [CustodyValidation.validReservationIdentity](CONTRACT_FUNCTIONS.md#zzzcustodyvalidation) | `pool: bytes32`<br>`bucket: uint256` | `validReservationIdentity(POOL_ID, BUCKET_ID)` | Test bucket identity only |
| `R` [CustodyValidation.validateEmergency](CONTRACT_FUNCTIONS.md#zzzcustodyvalidation) | `r` [EmergencyRebalance](#input-emergencyrebalance-f70a67c0dc65) | `validateEmergency(["BUCKET_ID", "CUSTODY_HASH", "31", "LOWER_TICK", "UPPER_TICK", "SWAP_POOL", "ZERO_FOR_ONE", "AMOUNT_IN", "MINIMUM_OUT", "MINIMUM_LIQUIDITY", "UNIX_DEADLINE", "REVIEW_HASH"])` | Validate full emergency request |
| `R` [CustodyValidation.validateParking](CONTRACT_FUNCTIONS.md#zzzcustodyvalidation) | `encoded: bytes` | `validateParking(ENCODED)` | Read validate parking |
| `R` [CustodyValidation.validateZZZ](CONTRACT_FUNCTIONS.md#zzzcustodyvalidation) | `token: address`<br>`codeHash: bytes32`<br>`reviewHash: bytes32` | `validateZZZ(FIXED_ZZZ_ADDRESS, TOKEN_CODE_HASH, REVIEW_HASH)` | Validate fixed ZZZ binding |
| `R` [CustodyValidation.verifyConsolidation](CONTRACT_FUNCTIONS.md#zzzcustodyvalidation) | `r` [EmergencyRebalance](#input-emergencyrebalance-d438d031b205)<br>`forced: bool`<br>`beforeState` [ZZZCustodyValidation.Consolidation](#input-zzzcustodyvalidation-consolidation) | `verifyConsolidation(["BUCKET_ID", "CONSOLIDATION_CUSTODY_HASH", "14", "CURRENT_MAIN_LOWER_TICK", "CURRENT_MAIN_UPPER_TICK", "0x0000000000000000000000000000000000000000000000000000000000000000", false, "0", "0", "MINIMUM_ADDED_LIQUIDITY", "UNIX_DEADLINE", "REVIEW_HASH"], false, ["CAPTURED_MAIN_HASH", "CAPTURED_MAIN_LIQUIDITY", "CAPTURED_SECONDARY_ID", "CAPTURED_RESIDUAL_COUNT"])` | Verify same-main consolidation result |
| `R` [CustodyValidation.verifyResidualClose](CONTRACT_FUNCTIONS.md#zzzcustodyvalidation) | `encoded: bytes`<br>`beforeState` [ZZZCustodyValidation.ResidualClose](#input-zzzcustodyvalidation-residualclose) | `verifyResidualClose(ENCODED_PARKING_REQUEST, ["CAPTURED_MAIN_HASH", "PREVIOUS_IDLE_ETH", "PREVIOUS_IDLE_ZZZ", "RESIDUAL_ID"])` | Verify raw residual-close receipts |

</details>

<a id="zzzfeescanonical"></a>

#### FeesCanonical

<details>
<summary>Read functions and constants (7)</summary>

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `R` [FeesCanonical.access](CONTRACT_FUNCTIONS.md#zzzfeescanonical) | None | `access()` | Read access |
| `R` [FeesCanonical.canonicalAssetCount](CONTRACT_FUNCTIONS.md#zzzfeescanonical) | None | `canonicalAssetCount()` | Read canonical asset count |
| `R` [FeesCanonical.canonicalBacking](CONTRACT_FUNCTIONS.md#zzzfeescanonical) | `index: uint256` | `canonicalBacking(0)` | Read canonical backing |
| `R` [FeesCanonical.canonicalCount](CONTRACT_FUNCTIONS.md#zzzfeescanonical) | None | `canonicalCount()` | Read canonical count |
| `R` [FeesCanonical.canonicalExport](CONTRACT_FUNCTIONS.md#zzzfeescanonical) | `row: uint256` | `canonicalExport(0)` | Read canonical export |
| `R` [FeesCanonical.canonicalValidate](CONTRACT_FUNCTIONS.md#zzzfeescanonical) | None | `canonicalValidate()` | Validate imported classified backing |
| `R` [FeesCanonical.fees](CONTRACT_FUNCTIONS.md#zzzfeescanonical) | None | `fees()` | Read fees |

</details>

<details>
<summary>Contract-only calls: use the parent workflow (7)</summary>

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `M` [FeesCanonical.canonicalAccept](CONTRACT_FUNCTIONS.md#zzzfeescanonical) | `index: uint256`<br>`input1: address`<br>`value: wei` (separate) | `canonicalAccept(0, TARGET_ADDRESS); value=0 wei` | Accept authenticated classified backing |
| `M` [FeesCanonical.canonicalActivate](CONTRACT_FUNCTIONS.md#zzzfeescanonical) | None | `canonicalActivate()` | Activate imported ledger state |
| `M` [FeesCanonical.canonicalCapture](CONTRACT_FUNCTIONS.md#zzzfeescanonical) | None | `canonicalCapture()` | Capture classified ledger backing |
| `M` [FeesCanonical.canonicalImport](CONTRACT_FUNCTIONS.md#zzzfeescanonical) | `row: uint256`<br>`record: bytes` | `canonicalImport(0, RECORD)` | Import authenticated accounting row |
| `M` [FeesCanonical.canonicalRelease](CONTRACT_FUNCTIONS.md#zzzfeescanonical) | `index: uint256`<br>`destination: address` | `canonicalRelease(0, DESTINATION_ADDRESS)` | Release authenticated classified backing |
| `M` [FeesCanonical.canonicalRestore](CONTRACT_FUNCTIONS.md#zzzfeescanonical) | `index: uint256`<br>`input1: address`<br>`value: wei` (separate) | `canonicalRestore(0, TARGET_ADDRESS); value=0 wei` | Restore captured source backing |
| `M` [FeesCanonical.canonicalSettle](CONTRACT_FUNCTIONS.md#zzzfeescanonical) | None | `canonicalSettle()` | Settle captured reward indexes |

</details>

<a id="zzzrewardscanonical"></a>

#### RewardsCanonical

<details>
<summary>Read functions and constants (7)</summary>

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `R` [RewardsCanonical.access](CONTRACT_FUNCTIONS.md#zzzrewardscanonical) | None | `access()` | Read fixed access controller |
| `R` [RewardsCanonical.canonicalAssetCount](CONTRACT_FUNCTIONS.md#zzzrewardscanonical) | None | `canonicalAssetCount()` | Read canonical asset count |
| `R` [RewardsCanonical.canonicalBacking](CONTRACT_FUNCTIONS.md#zzzrewardscanonical) | `index: uint256` | `canonicalBacking(0)` | Read canonical backing |
| `R` [RewardsCanonical.canonicalCount](CONTRACT_FUNCTIONS.md#zzzrewardscanonical) | None | `canonicalCount()` | Read canonical count |
| `R` [RewardsCanonical.canonicalExport](CONTRACT_FUNCTIONS.md#zzzrewardscanonical) | `row: uint256` | `canonicalExport(0)` | Read canonical export |
| `R` [RewardsCanonical.canonicalValidate](CONTRACT_FUNCTIONS.md#zzzrewardscanonical) | None | `canonicalValidate()` | Validate imported classified backing |
| `R` [RewardsCanonical.rewards](CONTRACT_FUNCTIONS.md#zzzrewardscanonical) | None | `rewards()` | Read fixed ledger parent |

</details>

<details>
<summary>Contract-only calls: use the parent workflow (8)</summary>

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `M` [RewardsCanonical.canonicalAccept](CONTRACT_FUNCTIONS.md#zzzrewardscanonical) | `index: uint256`<br>`input1: address`<br>`value: wei` (separate) | `canonicalAccept(0, TARGET_ADDRESS); value=0 wei` | Accept authenticated classified backing |
| `M` [RewardsCanonical.canonicalActivate](CONTRACT_FUNCTIONS.md#zzzrewardscanonical) | None | `canonicalActivate()` | Activate imported ledger state |
| `M` [RewardsCanonical.canonicalCapture](CONTRACT_FUNCTIONS.md#zzzrewardscanonical) | None | `canonicalCapture()` | Capture classified ledger backing |
| `M` [RewardsCanonical.canonicalImport](CONTRACT_FUNCTIONS.md#zzzrewardscanonical) | `row: uint256`<br>`record: bytes` | `canonicalImport(NEXT_LP_CANONICAL_ROW, SOURCE_AUTHENTICATED_RECORD_BYTES)` | Import authenticated accounting row |
| `M` [RewardsCanonical.canonicalRelease](CONTRACT_FUNCTIONS.md#zzzrewardscanonical) | `index: uint256`<br>`destination: address` | `canonicalRelease(0, DESTINATION_ADDRESS)` | Release authenticated classified backing |
| `M` [RewardsCanonical.canonicalRestore](CONTRACT_FUNCTIONS.md#zzzrewardscanonical) | `index: uint256`<br>`input1: address`<br>`value: wei` (separate) | `canonicalRestore(0, TARGET_ADDRESS); value=0 wei` | Restore captured source backing |
| `M` [RewardsCanonical.canonicalSettle](CONTRACT_FUNCTIONS.md#zzzrewardscanonical) | None | `canonicalSettle()` | Settle captured reward indexes |
| `M` [RewardsCanonical.creditCutoff](CONTRACT_FUNCTIONS.md#zzzrewardscanonical) | `token: address`<br>`amount: uint256` | `creditCutoff(0x0000000000000000000000000000000000000000, ACTUAL_CUTOFF_RECEIPT_WEI)` | Extend captured LP backing |

</details>

<a id="zzznftcanonical"></a>

#### NFTCanonical

<details>
<summary>Read functions and constants (9)</summary>

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `R` [NFTCanonical.access](CONTRACT_FUNCTIONS.md#zzznftcanonical) | None | `access()` | Read access |
| `R` [NFTCanonical.canonicalAssetCount](CONTRACT_FUNCTIONS.md#zzznftcanonical) | None | `canonicalAssetCount()` | Read canonical asset count |
| `R` [NFTCanonical.canonicalCount](CONTRACT_FUNCTIONS.md#zzznftcanonical) | None | `canonicalCount()` | Read canonical count |
| `R` [NFTCanonical.canonicalExport](CONTRACT_FUNCTIONS.md#zzznftcanonical) | `row: uint256` | `canonicalExport(0)` | Read canonical export |
| `R` [NFTCanonical.canonicalValidate](CONTRACT_FUNCTIONS.md#zzznftcanonical) | None | `canonicalValidate()` | Validate imported classified backing |
| `R` [NFTCanonical.deploymentConfigurationCommitment](CONTRACT_FUNCTIONS.md#zzznftcanonical) | None | `deploymentConfigurationCommitment()` | Read deployment policy commitment |
| `R` [NFTCanonical.metadataLifecycleContext](CONTRACT_FUNCTIONS.md#zzznftcanonical) | `id: uint256` | `metadataLifecycleContext(ACTUAL_NFT_ID)` | Read lifecycle JSON fragment |
| `R` [NFTCanonical.metadataLifecycleState](CONTRACT_FUNCTIONS.md#zzznftcanonical) | `id: uint256` | `metadataLifecycleState(ACTUAL_NFT_ID)` | Read lifecycle settlement flags |
| `R` [NFTCanonical.nft](CONTRACT_FUNCTIONS.md#zzznftcanonical) | None | `nft()` | Read nft |

</details>

<details>
<summary>Contract-only calls: use the parent workflow (4)</summary>

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `M` [NFTCanonical.canonicalActivate](CONTRACT_FUNCTIONS.md#zzznftcanonical) | None | `canonicalActivate()` | Activate imported ledger state |
| `M` [NFTCanonical.canonicalCapture](CONTRACT_FUNCTIONS.md#zzznftcanonical) | None | `canonicalCapture()` | Capture classified ledger backing |
| `M` [NFTCanonical.canonicalImport](CONTRACT_FUNCTIONS.md#zzznftcanonical) | `row: uint256`<br>`record: bytes` | `canonicalImport(0, RECORD)` | Import authenticated accounting row |
| `M` [NFTCanonical.canonicalSettle](CONTRACT_FUNCTIONS.md#zzznftcanonical) | None | `canonicalSettle()` | Settle captured reward indexes |

</details>

<a id="zzzvaultcanonical"></a>

#### VaultCanonical

<details>
<summary>Read functions and constants (21)</summary>

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `R` [VaultCanonical.access](CONTRACT_FUNCTIONS.md#zzzvaultcanonical) | None | `access()` | Read access |
| `R` [VaultCanonical.aliasBucket](CONTRACT_FUNCTIONS.md#zzzvaultcanonical) | `input0: bytes32` | `aliasBucket(POOL_ID)` | Read alias bucket |
| `R` [VaultCanonical.aliases](CONTRACT_FUNCTIONS.md#zzzvaultcanonical) | `input0: uint256` | `aliases(0)` | Read aliases |
| `R` [VaultCanonical.bucketIdentity](CONTRACT_FUNCTIONS.md#zzzvaultcanonical) | `pool: bytes32` | `bucketIdentity(POOL_ID)` | Read bucket identity |
| `R` [VaultCanonical.canonicalAssetCount](CONTRACT_FUNCTIONS.md#zzzvaultcanonical) | None | `canonicalAssetCount()` | Read canonical asset count |
| `R` [VaultCanonical.canonicalBacking](CONTRACT_FUNCTIONS.md#zzzvaultcanonical) | `index: uint256` | `canonicalBacking(0)` | Read canonical backing |
| `R` [VaultCanonical.canonicalCount](CONTRACT_FUNCTIONS.md#zzzvaultcanonical) | None | `canonicalCount()` | Read canonical count |
| `R` [VaultCanonical.canonicalExport](CONTRACT_FUNCTIONS.md#zzzvaultcanonical) | `row: uint256` | `canonicalExport(0)` | Read canonical export |
| `R` [VaultCanonical.canonicalValidate](CONTRACT_FUNCTIONS.md#zzzvaultcanonical) | None | `canonicalValidate()` | Validate imported classified backing |
| `R` [VaultCanonical.mintIdentity](CONTRACT_FUNCTIONS.md#zzzvaultcanonical) | `ordinal: uint256` | `mintIdentity(1)` | Read mint identity |
| `R` [VaultCanonical.mintPolicyFingerprint](CONTRACT_FUNCTIONS.md#zzzvaultcanonical) | None | `mintPolicyFingerprint()` | Read current mint policy |
| `R` [VaultCanonical.mintPrice](CONTRACT_FUNCTIONS.md#zzzvaultcanonical) | None | `mintPrice()` | Read mint price |
| `R` [VaultCanonical.mintProceedsRecipient](CONTRACT_FUNCTIONS.md#zzzvaultcanonical) | None | `mintProceedsRecipient()` | Read mint proceeds recipient |
| `R` [VaultCanonical.originChain](CONTRACT_FUNCTIONS.md#zzzvaultcanonical) | None | `originChain()` | Read origin chain |
| `R` [VaultCanonical.originVault](CONTRACT_FUNCTIONS.md#zzzvaultcanonical) | None | `originVault()` | Read origin vault |
| `R` [VaultCanonical.validateCancelledRoyaltyHop](CONTRACT_FUNCTIONS.md#zzzvaultcanonical) | None | `validateCancelledRoyaltyHop()` | Validate fixed return hop |
| `R` [VaultCanonical.validateContribution](CONTRACT_FUNCTIONS.md#zzzvaultcanonical) | `id: uint256`<br>`bucket: uint256`<br>`inputUSD: uint256`<br>`inputTotal: uint256`<br>`minimumLiquidity: uint128`<br>`activation: bool` | `validateContribution(NFT_ID, BUCKET_ID, INPUT_USD, INPUT_TOTAL, MINIMUM_LIQUIDITY, ACTIVATION)` | Read validate contribution |
| `R` [VaultCanonical.validateHolderExit](CONTRACT_FUNCTIONS.md#zzzvaultcanonical) | `id: uint256`<br>`migrationCaller: address` | `validateHolderExit(BUCKET_ID, MIGRATION_CALLER_ADDRESS)` | Read validate holder exit |
| `R` [VaultCanonical.validateMint](CONTRACT_FUNCTIONS.md#zzzvaultcanonical) | `caller: address`<br>`value: uint256`<br>`ordinal: uint256`<br>`expectedPolicy: bytes32` | `validateMint(FIXED_NFT_ADDRESS, 0, NEXT_MINT_ORDINAL, ACTIVE_BATCH_FINGERPRINT)` | Read authenticated mint identity |
| `R` [VaultCanonical.validateOwner](CONTRACT_FUNCTIONS.md#zzzvaultcanonical) | `id: uint256`<br>`caller: address`<br>`minted: bool`<br>`activation: bool` | `validateOwner(NFT_ID, CALLER_ADDRESS, MINTED, ACTIVATION)` | Read validate owner |
| `R` [VaultCanonical.vault](CONTRACT_FUNCTIONS.md#zzzvaultcanonical) | None | `vault()` | Read vault |

</details>

<details>
<summary>Contract-only calls: use the parent workflow (8)</summary>

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `M` [VaultCanonical.canonicalAccept](CONTRACT_FUNCTIONS.md#zzzvaultcanonical) | `index: uint256`<br>`input1: address`<br>`value: wei` (separate) | `canonicalAccept(0, TARGET_ADDRESS); value=0 wei` | Accept authenticated classified backing |
| `M` [VaultCanonical.canonicalActivate](CONTRACT_FUNCTIONS.md#zzzvaultcanonical) | None | `canonicalActivate()` | Activate imported ledger state |
| `M` [VaultCanonical.canonicalCapture](CONTRACT_FUNCTIONS.md#zzzvaultcanonical) | None | `canonicalCapture()` | Capture classified ledger backing |
| `M` [VaultCanonical.canonicalImport](CONTRACT_FUNCTIONS.md#zzzvaultcanonical) | `row: uint256`<br>`record: bytes` | `canonicalImport(0, RECORD)` | Import authenticated accounting row |
| `M` [VaultCanonical.canonicalRelease](CONTRACT_FUNCTIONS.md#zzzvaultcanonical) | `index: uint256`<br>`destination: address` | `canonicalRelease(0, DESTINATION_ADDRESS)` | Release authenticated classified backing |
| `M` [VaultCanonical.canonicalRestore](CONTRACT_FUNCTIONS.md#zzzvaultcanonical) | `index: uint256`<br>`input1: address`<br>`value: wei` (separate) | `canonicalRestore(0, TARGET_ADDRESS); value=0 wei` | Restore captured source backing |
| `M` [VaultCanonical.canonicalSettle](CONTRACT_FUNCTIONS.md#zzzvaultcanonical) | None | `canonicalSettle()` | Settle captured reward indexes |
| `M` [VaultCanonical.registerAlias](CONTRACT_FUNCTIONS.md#zzzvaultcanonical) | `pool: bytes32`<br>`bucket: uint256` | `registerAlias(POOL_ID, BUCKET_ID)` | Register authenticated local alias |

</details>

<a id="zzzpythpricefeed"></a>

#### PythPriceFeed

<details>
<summary>Read functions and constants (11)</summary>

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `R` [PythPriceFeed.MAX_CONFIDENCE_BPS](CONTRACT_FUNCTIONS.md#zzzpythpricefeed) | None | `MAX_CONFIDENCE_BPS()` | Read max confidence bps |
| `R` [PythPriceFeed.SOURCE_CALL_GAS](CONTRACT_FUNCTIONS.md#zzzpythpricefeed) | None | `SOURCE_CALL_GAS()` | Read source call gas |
| `R` [PythPriceFeed.core](CONTRACT_FUNCTIONS.md#zzzpythpricefeed) | None | `core()` | Read core |
| `R` [PythPriceFeed.decimals](CONTRACT_FUNCTIONS.md#zzzpythpricefeed) | None | `decimals()` | Read decimals |
| `R` [PythPriceFeed.expectedCoreCodeHash](CONTRACT_FUNCTIONS.md#zzzpythpricefeed) | None | `expectedCoreCodeHash()` | Read expected core code hash |
| `R` [PythPriceFeed.expectedExponent](CONTRACT_FUNCTIONS.md#zzzpythpricefeed) | None | `expectedExponent()` | Read expected exponent |
| `R` [PythPriceFeed.feedId](CONTRACT_FUNCTIONS.md#zzzpythpricefeed) | None | `feedId()` | Read feed id |
| `R` [PythPriceFeed.latestRoundData](CONTRACT_FUNCTIONS.md#zzzpythpricefeed) | None | `latestRoundData()` | Read latest round data |
| `R` [PythPriceFeed.maxAge](CONTRACT_FUNCTIONS.md#zzzpythpricefeed) | None | `maxAge()` | Read max age |
| `R` [PythPriceFeed.maxConfidenceBps](CONTRACT_FUNCTIONS.md#zzzpythpricefeed) | None | `maxConfidenceBps()` | Read max confidence bps |
| `R` [PythPriceFeed.reviewHash](CONTRACT_FUNCTIONS.md#zzzpythpricefeed) | None | `reviewHash()` | Read review hash |

</details>

<a id="zzzv4spotpricefeed"></a>

#### V4SpotPriceFeed

<details>
<summary>Read functions and constants (12)</summary>

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `R` [V4SpotPriceFeed.EXECUTION_SOURCE_VERSION](CONTRACT_FUNCTIONS.md#zzzv4spotpricefeed) | None | `EXECUTION_SOURCE_VERSION()` | Read execution source version |
| `R` [V4SpotPriceFeed.SOURCE_CALL_GAS](CONTRACT_FUNCTIONS.md#zzzv4spotpricefeed) | None | `SOURCE_CALL_GAS()` | Read upstream gas ceiling |
| `R` [V4SpotPriceFeed.config](CONTRACT_FUNCTIONS.md#zzzv4spotpricefeed) | None | `config()` | Read fixed source configuration |
| `R` [V4SpotPriceFeed.decimals](CONTRACT_FUNCTIONS.md#zzzv4spotpricefeed) | None | `decimals()` | Read USD answer precision |
| `R` [V4SpotPriceFeed.ethFeedDecimals](CONTRACT_FUNCTIONS.md#zzzv4spotpricefeed) | None | `ethFeedDecimals()` | Read ETH source precision |
| `R` [V4SpotPriceFeed.executionAsset](CONTRACT_FUNCTIONS.md#zzzv4spotpricefeed) | None | `executionAsset()` | Read execution asset identity |
| `R` [V4SpotPriceFeed.executionMarket](CONTRACT_FUNCTIONS.md#zzzv4spotpricefeed) | None | `executionMarket()` | Read live reference market |
| `R` [V4SpotPriceFeed.executionProof](CONTRACT_FUNCTIONS.md#zzzv4spotpricefeed) | `captured` [MarketState](#input-marketstate-7916958edd04) | `executionProof(["CAPTURED_SQRT_PRICE_X96", "CAPTURED_TICK", "PROTOCOL_FEE", "LP_FEE", "CAPTURED_LIQUIDITY"])` | Read captured live proof |
| `R` [V4SpotPriceFeed.latestRoundData](CONTRACT_FUNCTIONS.md#zzzv4spotpricefeed) | None | `latestRoundData()` | Read composite spot observation |
| `R` [V4SpotPriceFeed.poolId](CONTRACT_FUNCTIONS.md#zzzv4spotpricefeed) | None | `poolId()` | Read reference pool identity |
| `R` [V4SpotPriceFeed.roundAt](CONTRACT_FUNCTIONS.md#zzzv4spotpricefeed) | `state` [MarketState](#input-marketstate-24e8d149128c) | `roundAt(["CAPTURED_SQRT_PRICE_X96", "CAPTURED_TICK", "PROTOCOL_FEE", "LP_FEE", "CAPTURED_LIQUIDITY"])` | Read hypothetical captured round |
| `R` [V4SpotPriceFeed.zzzDecimals](CONTRACT_FUNCTIONS.md#zzzv4spotpricefeed) | None | `zzzDecimals()` | Read fixed ZZZ precision |

</details>

<a id="zzzactivationassetsfactory"></a>

#### ActivationAssetsFactory

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `P` [ActivationAssetsFactory.create](CONTRACT_FUNCTIONS.md#zzzactivationassetsfactory) | None | `create()` | Create caller-bound helper |

<details>
<summary>Read functions and constants (2)</summary>

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `R` [ActivationAssetsFactory.access](CONTRACT_FUNCTIONS.md#zzzactivationassetsfactory) | None | `access()` | Read access |
| `R` [ActivationAssetsFactory.assetsOf](CONTRACT_FUNCTIONS.md#zzzactivationassetsfactory) | `input0: address` | `assetsOf(TARGET_ADDRESS)` | Read assets of |

</details>

<a id="zzzroyaltyfactory"></a>

#### RoyaltyFactory

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `P` [RoyaltyFactory.create](CONTRACT_FUNCTIONS.md#zzzroyaltyfactory) | None | `create()` | Create caller-bound helper |

<details>
<summary>Read functions and constants (8)</summary>

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `R` [RoyaltyFactory.CODE_STORAGE_VERSION](CONTRACT_FUNCTIONS.md#zzzroyaltyfactory) | None | `CODE_STORAGE_VERSION()` | Read storage format |
| `R` [RoyaltyFactory.controller](CONTRACT_FUNCTIONS.md#zzzroyaltyfactory) | None | `controller()` | Read controller |
| `R` [RoyaltyFactory.creationCodeLength](CONTRACT_FUNCTIONS.md#zzzroyaltyfactory) | None | `creationCodeLength()` | Read creation payload length |
| `R` [RoyaltyFactory.part0](CONTRACT_FUNCTIONS.md#zzzroyaltyfactory) | None | `part0()` | Read first data child |
| `R` [RoyaltyFactory.part0CodeHash](CONTRACT_FUNCTIONS.md#zzzroyaltyfactory) | None | `part0CodeHash()` | Read first data hash |
| `R` [RoyaltyFactory.part1](CONTRACT_FUNCTIONS.md#zzzroyaltyfactory) | None | `part1()` | Read second data child |
| `R` [RoyaltyFactory.part1CodeHash](CONTRACT_FUNCTIONS.md#zzzroyaltyfactory) | None | `part1CodeHash()` | Read second data hash |
| `R` [RoyaltyFactory.royaltyCodeHash](CONTRACT_FUNCTIONS.md#zzzroyaltyfactory) | None | `royaltyCodeHash()` | Read fixed payload hash |

</details>

<a id="zzzroyaltycodedata"></a>

#### RoyaltyCodeData

### Expanded tuple examples

Fields are expanded recursively in exact ABI order. Uppercase symbols remain required snapshot/review inputs. These examples prove neither venue feasibility nor historical entitlement. Parameter semantics and bounds remain in the linked function/procedure.

<details>
<summary>AllowListData</summary>

<a id="input-allowlistdata"></a>

| Field | ABI type | Example input | Meaning / unit |
| --- | --- | --- | --- |
| `input1` | `(bytes32,string[],string)` | `["REVIEWED_TEAM_ALLOWLIST_ROOT", ["REVIEWED_PUBLIC_KEY_URI"], "SOURCE_BOUND_PROOF_MANIFEST_URI"]` | AllowListData(merkleRoot,publicKeyURIs[],allowListURI). Review every free-team and paid-allowlist leaf, payment, lifetime cap and time window; root must match the helper. |
| `input1.merkleRoot` | `bytes32` | `REVIEWED_TEAM_ALLOWLIST_ROOT` | Exact independently reviewed SeaDrop free-team/paid-allowlist root; must match helper settings and all intended leaf prices, stages, caps and windows. |
| `input1.publicKeyURIs` | `string[]` | `["REVIEWED_PUBLIC_KEY_URI"]` | Ordered string[] of reviewed public-key/document URIs. These are published strings, not signing secrets, token addresses or automatic proof validation. |
| `input1.publicKeyURIs[0]` | `string` | `REVIEWED_PUBLIC_KEY_URI` | Ordered string[] of reviewed public-key/document URIs. These are published strings, not signing secrets, token addresses or automatic proof validation. |
| `input1.allowListURI` | `string` | `SOURCE_BOUND_PROOF_MANIFEST_URI` | Reviewed public allowlist manifest URI. URI text alone does not authenticate the on-chain root or each Merkle leaf. |

</details>

<details>
<summary>CanonicalNFTRecord</summary>

<a id="input-canonicalnftrecord"></a>

| Field | ABI type | Example input | Meaning / unit |
| --- | --- | --- | --- |
| `value` | `(uint256,address,uint8,uint8,uint8,uint8,uint256,uint256,uint256,uint256,address,uint8)` | `["ID", "OWNER_ADDRESS", "RARITY", "COLOR", "PALETTE", "PATTERN", "REQUEST_ID", "REQUEST_EPOCH", "RARITY_WORD", "COLOR_WORD", "ORIGINAL_MINT_RECIPIENT_ADDRESS", "SOURCE_MINT_STAGE"]` | CanonicalNFTRecord in ABI order: id,currentOwner,rarity,color,palette,pattern,requestId,requestEpoch,rarityWord,colorWord,ORIGINAL mint recipient,mintStage. Preserve current owner separately from original buyer; stage1/2/3 reconstructs helper quotas. |
| `value.id` | `uint256` | `ID` | See linked operation; no field semantics inferred from its ABI type. |
| `value.owner` | `address` | `OWNER_ADDRESS` | See linked operation; no field semantics inferred from its ABI type. |
| `value.rarity` | `uint8` | `RARITY` | See linked operation; no field semantics inferred from its ABI type. |
| `value.color` | `uint8` | `COLOR` | See linked operation; no field semantics inferred from its ABI type. |
| `value.palette` | `uint8` | `PALETTE` | See linked operation; no field semantics inferred from its ABI type. |
| `value.pattern` | `uint8` | `PATTERN` | See linked operation; no field semantics inferred from its ABI type. |
| `value.requestId` | `uint256` | `REQUEST_ID` | See linked operation; no field semantics inferred from its ABI type. |
| `value.requestEpoch` | `uint256` | `REQUEST_EPOCH` | See linked operation; no field semantics inferred from its ABI type. |
| `value.rarityWord` | `uint256` | `RARITY_WORD` | See linked operation; no field semantics inferred from its ABI type. |
| `value.colorWord` | `uint256` | `COLOR_WORD` | See linked operation; no field semantics inferred from its ABI type. |
| `value.originalRecipient` | `address` | `ORIGINAL_MINT_RECIPIENT_ADDRESS` | See linked operation; no field semantics inferred from its ABI type. |
| `value.mintStage` | `uint8` | `SOURCE_MINT_STAGE` | See linked operation; no field semantics inferred from its ABI type. |

</details>

<details>
<summary>EmergencyRebalance</summary>

<a id="input-emergencyrebalance-31ee79ed44cb"></a>

| Field | ABI type | Example input | Meaning / unit |
| --- | --- | --- | --- |
| `request` | `(uint256,bytes32,uint8,int24,int24,bytes32,bool,uint128,uint128,uint128,uint256,bytes32)` | `["BUCKET_ID", "CUSTODY_HASH", "31", "LOWER_TICK", "UPPER_TICK", "SWAP_POOL", "ZERO_FOR_ONE", "AMOUNT_IN", "MINIMUM_OUT", "MINIMUM_LIQUIDITY", "UNIX_DEADLINE", "REVIEW_HASH"]` | Exact EmergencyRebalance(bucket,custodyHash,retained-check mask,ticks,swap details,min main L,deadline,reviewHash). |
| `request.bucket` | `uint256` | `BUCKET_ID` | See linked operation; no field semantics inferred from its ABI type. |
| `request.custodyHash` | `bytes32` | `CUSTODY_HASH` | See linked operation; no field semantics inferred from its ABI type. |
| `request.checks` | `uint8` | `31` | See linked operation; no field semantics inferred from its ABI type. |
| `request.lower` | `int24` | `LOWER_TICK` | See linked operation; no field semantics inferred from its ABI type. |
| `request.upper` | `int24` | `UPPER_TICK` | See linked operation; no field semantics inferred from its ABI type. |
| `request.swapPool` | `bytes32` | `SWAP_POOL` | See linked operation; no field semantics inferred from its ABI type. |
| `request.zeroForOne` | `bool` | `ZERO_FOR_ONE` | See linked operation; no field semantics inferred from its ABI type. |
| `request.amountIn` | `uint128` | `AMOUNT_IN` | See linked operation; no field semantics inferred from its ABI type. |
| `request.minimumOut` | `uint128` | `MINIMUM_OUT` | See linked operation; no field semantics inferred from its ABI type. |
| `request.minimumLiquidity` | `uint128` | `MINIMUM_LIQUIDITY` | See linked operation; no field semantics inferred from its ABI type. |
| `request.deadline` | `uint256` | `UNIX_DEADLINE` | See linked operation; no field semantics inferred from its ABI type. |
| `request.reviewHash` | `bytes32` | `REVIEW_HASH` | See linked operation; no field semantics inferred from its ABI type. |

</details>

<details>
<summary>EmergencyRebalance</summary>

<a id="input-emergencyrebalance"></a>

| Field | ABI type | Example input | Meaning / unit |
| --- | --- | --- | --- |
| `request` | `(uint256,bytes32,uint8,int24,int24,bytes32,bool,uint128,uint128,uint128,uint256,bytes32)` | `["BUCKET_ID", "CONSOLIDATION_CUSTODY_HASH", "14", "CURRENT_MAIN_LOWER_TICK", "CURRENT_MAIN_UPPER_TICK", "0x0000000000000000000000000000000000000000000000000000000000000000", false, "0", "0", "MINIMUM_ADDED_LIQUIDITY", "UNIX_DEADLINE", "REVIEW_HASH"]` | EmergencyRebalance in exact ABI order: bucket(shared custody account); custodyHash(current Migration.consolidationCustodyHash after pause, including recovery nonce/epoch and policy controls); checks(guarded14; forced0..31 retained bits1 raw trigger/cooldown,2 independent price agreement,4 value/quality/idle limits,8 operation flags,16 sampled evidence); lower/upper(EXACT existing main ticks); swapPool/zeroForOne/amountIn/minimumOut(guarded zero/false/0/0 for automatic reviewed routing, forced explicit admitted venue/direction/raw input/positive output or zero no-swap); minimumLiquidity(positive ADDED main liquidity delta, not total L/USD); deadline(now..now+600); reviewHash(nonzero source-bound commitment). No range/destination/custody-recipient change and no compound-reserve release. |
| `request.bucket` | `uint256` | `BUCKET_ID` | Shared bucket ID from Vault.nftBucket(NFT_ID) or Vault.poolBucket(POOL_ID), then Vault.group(bucketId); not the collection NFT ID or LP NFT ID. |
| `request.custodyHash` | `bytes32` | `CONSOLIDATION_CUSTODY_HASH` | Exact current Migration.consolidationCustodyHash(bucket), including nonce/epoch/policy controls; not emergencyCustodyHash. |
| `request.checks` | `uint8` | `14` | Retained-check mask uint8 0..31: 1 raw trigger/cooldown, 2 independent price bounds, 4 USD/loss/quality/idle, 8 operation flags, 16 sampled confirmation. Bits retain checks; they do not grant authority. |
| `request.lower` | `int24` | `CURRENT_MAIN_LOWER_TICK` | Signed int24 lower physical tick, aligned to pool spacing and below upper. For same-main consolidation copy Manager.ticks(mainPositionId).lower exactly; it does not follow the current tick. |
| `request.upper` | `int24` | `CURRENT_MAIN_UPPER_TICK` | Signed int24 upper physical tick, aligned to pool spacing and above lower. For same-main consolidation copy Manager.ticks(mainPositionId).upper exactly; a swap changes current price, not this boundary. |
| `request.swapPool` | `bytes32` | `0x0000000000000000000000000000000000000000000000000000000000000000` | Exact admitted native ETH/ZZZ venue PoolKey hash, bytes32; zero for no swap. Guarded consolidation requires zero and lets reviewed routing choose at execution. |
| `request.zeroForOne` | `bool` | `false` | True sells currency0/native ETH for currency1/ZZZ; false sells ZZZ for ETH. Guarded consolidation supplies false because explicit swap fields must be empty. |
| `request.amountIn` | `uint128` | `0` | Exact raw input uint128 of the selected direction; must fit supported signed deltas. Zero means no explicit swap; never a USD amount or percentage. |
| `request.minimumOut` | `uint128` | `0` | Caller minimum raw output uint128 of the opposite currency, positive when explicitly swapping and zero for no swap; preserve original review floors. |
| `request.minimumLiquidity` | `uint128` | `MINIMUM_ADDED_LIQUIDITY` | Positive raw physical main liquidity L floor: added delta for same-main consolidation, new main L for full replacement. Not USD, token quantity or sum of both ranges. |
| `request.deadline` | `uint256` | `UNIX_DEADLINE` | Original inclusive Unix-seconds expiry; execution requires now &lt;= deadline &lt;= now+600. Never extend it while reusing the same review. |
| `request.reviewHash` | `bytes32` | `REVIEW_HASH` | Nonzero bytes32 provenance commitment to reviewed evidence; not authority, a live state hash or proof that execution is safe. |

</details>

<details>
<summary>EmergencyRebalance</summary>

<a id="input-emergencyrebalance-ad5166df574a"></a>

| Field | ABI type | Example input | Meaning / unit |
| --- | --- | --- | --- |
| `request` | `(uint256,bytes32,uint8,int24,int24,bytes32,bool,uint128,uint128,uint128,uint256,bytes32)` | `["BUCKET_ID", "CUSTODY_HASH", "31", "LOWER_TICK", "UPPER_TICK", "SWAP_POOL", "ZERO_FOR_ONE", "AMOUNT_IN", "MINIMUM_OUT", "MINIMUM_LIQUIDITY", "UNIX_DEADLINE", "REVIEW_HASH"]` | EmergencyRebalance in exact ABI order: bucket(shared custody ID); custodyHash(current chain/Vault/full Position/total-share review hash); checks(retained bits1=raw trigger/cooldown,2=price agreement,4=financial loss/idle/quality,8=operations flag,16=sampled confirmation;0..31); lower/upper(raw spaced physical ticks, lower&lt;upper); swapPool(admitted native ETH/ZZZ venue or zero for no swap); zeroForOne(true sells ETH); amountIn(exact raw swap input, zero=no swap); minimumOut(positive raw output if swapping, zero without swap); minimumLiquidity(positive raw LP floor); deadline(now..now+600); reviewHash(nonzero exact review commitment). No swap requires swapPool and minimumOut zero; amounts fit positive signed-int128 deltas. Disabled financial checks can lose almost all principal. |
| `request.bucket` | `uint256` | `BUCKET_ID` | Shared bucket ID from Vault.nftBucket(NFT_ID) or Vault.poolBucket(POOL_ID), then Vault.group(bucketId); not the collection NFT ID or LP NFT ID. |
| `request.custodyHash` | `bytes32` | `CUSTODY_HASH` | Exact current Migration.emergencyCustodyHash(bucket), including chain, position, shares, nonce/epoch and current controls; not consolidationCustodyHash. |
| `request.checks` | `uint8` | `31` | Retained-check mask uint8 0..31: 1 raw trigger/cooldown, 2 independent price bounds, 4 USD/loss/quality/idle, 8 operation flags, 16 sampled confirmation. Bits retain checks; they do not grant authority. |
| `request.lower` | `int24` | `LOWER_TICK` | Signed int24 lower physical tick, aligned to pool spacing and below upper. For same-main consolidation copy Manager.ticks(mainPositionId).lower exactly; it does not follow the current tick. |
| `request.upper` | `int24` | `UPPER_TICK` | Signed int24 upper physical tick, aligned to pool spacing and above lower. For same-main consolidation copy Manager.ticks(mainPositionId).upper exactly; a swap changes current price, not this boundary. |
| `request.swapPool` | `bytes32` | `SWAP_POOL` | Exact admitted native ETH/ZZZ venue PoolKey hash, bytes32; zero for no swap. Guarded consolidation requires zero and lets reviewed routing choose at execution. |
| `request.zeroForOne` | `bool` | `ZERO_FOR_ONE` | True sells currency0/native ETH for currency1/ZZZ; false sells ZZZ for ETH. Guarded consolidation supplies false because explicit swap fields must be empty. |
| `request.amountIn` | `uint128` | `AMOUNT_IN` | Exact raw input uint128 of the selected direction; must fit supported signed deltas. Zero means no explicit swap; never a USD amount or percentage. |
| `request.minimumOut` | `uint128` | `MINIMUM_OUT` | Caller minimum raw output uint128 of the opposite currency, positive when explicitly swapping and zero for no swap; preserve original review floors. |
| `request.minimumLiquidity` | `uint128` | `MINIMUM_LIQUIDITY` | Positive raw physical main liquidity L floor: added delta for same-main consolidation, new main L for full replacement. Not USD, token quantity or sum of both ranges. |
| `request.deadline` | `uint256` | `UNIX_DEADLINE` | Original inclusive Unix-seconds expiry; execution requires now &lt;= deadline &lt;= now+600. Never extend it while reusing the same review. |
| `request.reviewHash` | `bytes32` | `REVIEW_HASH` | Nonzero bytes32 provenance commitment to reviewed evidence; not authority, a live state hash or proof that execution is safe. |

</details>

<details>
<summary>EmergencyRebalance</summary>

<a id="input-emergencyrebalance-d438d031b205"></a>

| Field | ABI type | Example input | Meaning / unit |
| --- | --- | --- | --- |
| `r` | `(uint256,bytes32,uint8,int24,int24,bytes32,bool,uint128,uint128,uint128,uint256,bytes32)` | `["BUCKET_ID", "CONSOLIDATION_CUSTODY_HASH", "14", "CURRENT_MAIN_LOWER_TICK", "CURRENT_MAIN_UPPER_TICK", "0x0000000000000000000000000000000000000000000000000000000000000000", false, "0", "0", "MINIMUM_ADDED_LIQUIDITY", "UNIX_DEADLINE", "REVIEW_HASH"]` | EmergencyRebalance in exact ABI order: bucket(shared custody account); custodyHash(current Migration.consolidationCustodyHash after pause, including recovery nonce/epoch and policy controls); checks(guarded14; forced0..31 retained bits1 raw trigger/cooldown,2 independent price agreement,4 value/quality/idle limits,8 operation flags,16 sampled evidence); lower/upper(EXACT existing main ticks); swapPool/zeroForOne/amountIn/minimumOut(guarded zero/false/0/0 for automatic reviewed routing, forced explicit admitted venue/direction/raw input/positive output or zero no-swap); minimumLiquidity(positive ADDED main liquidity delta, not total L/USD); deadline(now..now+600); reviewHash(nonzero source-bound commitment). No range/destination/custody-recipient change and no compound-reserve release. |
| `r.bucket` | `uint256` | `BUCKET_ID` | See linked operation; no field semantics inferred from its ABI type. |
| `r.custodyHash` | `bytes32` | `CONSOLIDATION_CUSTODY_HASH` | See linked operation; no field semantics inferred from its ABI type. |
| `r.checks` | `uint8` | `14` | See linked operation; no field semantics inferred from its ABI type. |
| `r.lower` | `int24` | `CURRENT_MAIN_LOWER_TICK` | See linked operation; no field semantics inferred from its ABI type. |
| `r.upper` | `int24` | `CURRENT_MAIN_UPPER_TICK` | See linked operation; no field semantics inferred from its ABI type. |
| `r.swapPool` | `bytes32` | `0x0000000000000000000000000000000000000000000000000000000000000000` | See linked operation; no field semantics inferred from its ABI type. |
| `r.zeroForOne` | `bool` | `false` | See linked operation; no field semantics inferred from its ABI type. |
| `r.amountIn` | `uint128` | `0` | See linked operation; no field semantics inferred from its ABI type. |
| `r.minimumOut` | `uint128` | `0` | See linked operation; no field semantics inferred from its ABI type. |
| `r.minimumLiquidity` | `uint128` | `MINIMUM_ADDED_LIQUIDITY` | See linked operation; no field semantics inferred from its ABI type. |
| `r.deadline` | `uint256` | `UNIX_DEADLINE` | See linked operation; no field semantics inferred from its ABI type. |
| `r.reviewHash` | `bytes32` | `REVIEW_HASH` | See linked operation; no field semantics inferred from its ABI type. |

</details>

<details>
<summary>EmergencyRebalance</summary>

<a id="input-emergencyrebalance-f5e1cc12739a"></a>

| Field | ABI type | Example input | Meaning / unit |
| --- | --- | --- | --- |
| `request` | `(uint256,bytes32,uint8,int24,int24,bytes32,bool,uint128,uint128,uint128,uint256,bytes32)` | `["BUCKET_ID", "CONSOLIDATION_CUSTODY_HASH", "14", "CURRENT_MAIN_LOWER_TICK", "CURRENT_MAIN_UPPER_TICK", "0x0000000000000000000000000000000000000000000000000000000000000000", false, "0", "0", "MINIMUM_ADDED_LIQUIDITY", "UNIX_DEADLINE", "REVIEW_HASH"]` | EmergencyRebalance in exact ABI order: bucket(shared custody account); custodyHash(current Migration.consolidationCustodyHash after pause, including recovery nonce/epoch and policy controls); checks(guarded14; forced0..31 retained bits1 raw trigger/cooldown,2 independent price agreement,4 value/quality/idle limits,8 operation flags,16 sampled evidence); lower/upper(EXACT existing main ticks); swapPool/zeroForOne/amountIn/minimumOut(guarded zero/false/0/0 for automatic reviewed routing, forced explicit admitted venue/direction/raw input/positive output or zero no-swap); minimumLiquidity(positive ADDED main liquidity delta, not total L/USD); deadline(now..now+600); reviewHash(nonzero source-bound commitment). No range/destination/custody-recipient change and no compound-reserve release. |
| `request.bucket` | `uint256` | `BUCKET_ID` | See linked operation; no field semantics inferred from its ABI type. |
| `request.custodyHash` | `bytes32` | `CONSOLIDATION_CUSTODY_HASH` | See linked operation; no field semantics inferred from its ABI type. |
| `request.checks` | `uint8` | `14` | See linked operation; no field semantics inferred from its ABI type. |
| `request.lower` | `int24` | `CURRENT_MAIN_LOWER_TICK` | See linked operation; no field semantics inferred from its ABI type. |
| `request.upper` | `int24` | `CURRENT_MAIN_UPPER_TICK` | See linked operation; no field semantics inferred from its ABI type. |
| `request.swapPool` | `bytes32` | `0x0000000000000000000000000000000000000000000000000000000000000000` | See linked operation; no field semantics inferred from its ABI type. |
| `request.zeroForOne` | `bool` | `false` | See linked operation; no field semantics inferred from its ABI type. |
| `request.amountIn` | `uint128` | `0` | See linked operation; no field semantics inferred from its ABI type. |
| `request.minimumOut` | `uint128` | `0` | See linked operation; no field semantics inferred from its ABI type. |
| `request.minimumLiquidity` | `uint128` | `MINIMUM_ADDED_LIQUIDITY` | See linked operation; no field semantics inferred from its ABI type. |
| `request.deadline` | `uint256` | `UNIX_DEADLINE` | See linked operation; no field semantics inferred from its ABI type. |
| `request.reviewHash` | `bytes32` | `REVIEW_HASH` | See linked operation; no field semantics inferred from its ABI type. |

</details>

<details>
<summary>EmergencyRebalance</summary>

<a id="input-emergencyrebalance-f70a67c0dc65"></a>

| Field | ABI type | Example input | Meaning / unit |
| --- | --- | --- | --- |
| `r` | `(uint256,bytes32,uint8,int24,int24,bytes32,bool,uint128,uint128,uint128,uint256,bytes32)` | `["BUCKET_ID", "CUSTODY_HASH", "31", "LOWER_TICK", "UPPER_TICK", "SWAP_POOL", "ZERO_FOR_ONE", "AMOUNT_IN", "MINIMUM_OUT", "MINIMUM_LIQUIDITY", "UNIX_DEADLINE", "REVIEW_HASH"]` | Existing whole-replacement EmergencyRebalance tuple in exact ABI order; preserve its original raw tick, optional swap, retained-mask and new-L floor semantics. CustodyHash is emergencyCustodyHash for full replacement, not the consolidation hash. |
| `r.bucket` | `uint256` | `BUCKET_ID` | See linked operation; no field semantics inferred from its ABI type. |
| `r.custodyHash` | `bytes32` | `CUSTODY_HASH` | See linked operation; no field semantics inferred from its ABI type. |
| `r.checks` | `uint8` | `31` | See linked operation; no field semantics inferred from its ABI type. |
| `r.lower` | `int24` | `LOWER_TICK` | See linked operation; no field semantics inferred from its ABI type. |
| `r.upper` | `int24` | `UPPER_TICK` | See linked operation; no field semantics inferred from its ABI type. |
| `r.swapPool` | `bytes32` | `SWAP_POOL` | See linked operation; no field semantics inferred from its ABI type. |
| `r.zeroForOne` | `bool` | `ZERO_FOR_ONE` | See linked operation; no field semantics inferred from its ABI type. |
| `r.amountIn` | `uint128` | `AMOUNT_IN` | See linked operation; no field semantics inferred from its ABI type. |
| `r.minimumOut` | `uint128` | `MINIMUM_OUT` | See linked operation; no field semantics inferred from its ABI type. |
| `r.minimumLiquidity` | `uint128` | `MINIMUM_LIQUIDITY` | See linked operation; no field semantics inferred from its ABI type. |
| `r.deadline` | `uint256` | `UNIX_DEADLINE` | See linked operation; no field semantics inferred from its ABI type. |
| `r.reviewHash` | `bytes32` | `REVIEW_HASH` | See linked operation; no field semantics inferred from its ABI type. |

</details>

<details>
<summary>MarketState</summary>

<a id="input-marketstate-24e8d149128c"></a>

| Field | ABI type | Example input | Meaning / unit |
| --- | --- | --- | --- |
| `state` | `(uint160,int24,uint24,uint24,uint128)` | `["CAPTURED_SQRT_PRICE_X96", "CAPTURED_TICK", "PROTOCOL_FEE", "LP_FEE", "CAPTURED_LIQUIDITY"]` | MarketState(sqrtPriceX96,tick,protocolFee,lpFee,liquidity), in exact ABI order; use the authenticated actual-core quote/observation, never estimated fields. |
| `state.sqrtPriceX96` | `uint160` | `CAPTURED_SQRT_PRICE_X96` | See linked operation; no field semantics inferred from its ABI type. |
| `state.tick` | `int24` | `CAPTURED_TICK` | See linked operation; no field semantics inferred from its ABI type. |
| `state.protocolFee` | `uint24` | `PROTOCOL_FEE` | See linked operation; no field semantics inferred from its ABI type. |
| `state.lpFee` | `uint24` | `LP_FEE` | See linked operation; no field semantics inferred from its ABI type. |
| `state.liquidity` | `uint128` | `CAPTURED_LIQUIDITY` | See linked operation; no field semantics inferred from its ABI type. |

</details>

<details>
<summary>MarketState</summary>

<a id="input-marketstate-7916958edd04"></a>

| Field | ABI type | Example input | Meaning / unit |
| --- | --- | --- | --- |
| `captured` | `(uint160,int24,uint24,uint24,uint128)` | `["CAPTURED_SQRT_PRICE_X96", "CAPTURED_TICK", "PROTOCOL_FEE", "LP_FEE", "CAPTURED_LIQUIDITY"]` | MarketState(sqrtPriceX96,tick,protocolFee,lpFee,liquidity), in exact ABI order; use the authenticated actual-core quote/observation, never estimated fields. |
| `captured.sqrtPriceX96` | `uint160` | `CAPTURED_SQRT_PRICE_X96` | See linked operation; no field semantics inferred from its ABI type. |
| `captured.tick` | `int24` | `CAPTURED_TICK` | See linked operation; no field semantics inferred from its ABI type. |
| `captured.protocolFee` | `uint24` | `PROTOCOL_FEE` | See linked operation; no field semantics inferred from its ABI type. |
| `captured.lpFee` | `uint24` | `LP_FEE` | See linked operation; no field semantics inferred from its ABI type. |
| `captured.liquidity` | `uint128` | `CAPTURED_LIQUIDITY` | See linked operation; no field semantics inferred from its ABI type. |

</details>

<details>
<summary>MarketState</summary>

<a id="input-marketstate"></a>

| Field | ABI type | Example input | Meaning / unit |
| --- | --- | --- | --- |
| `expectedAfter` | `(uint160,int24,uint24,uint24,uint128)` | `["POST_SWAP_SQRT_PRICE_X96", "POST_SWAP_TICK", "PROTOCOL_FEE", "LP_FEE", "POST_SWAP_LIQUIDITY"]` | MarketState(sqrtPriceX96,tick,protocolFee,lpFee,liquidity), in exact ABI order; use the authenticated actual-core quote/observation, never estimated fields. |
| `expectedAfter.sqrtPriceX96` | `uint160` | `POST_SWAP_SQRT_PRICE_X96` | See linked operation; no field semantics inferred from its ABI type. |
| `expectedAfter.tick` | `int24` | `POST_SWAP_TICK` | See linked operation; no field semantics inferred from its ABI type. |
| `expectedAfter.protocolFee` | `uint24` | `PROTOCOL_FEE` | See linked operation; no field semantics inferred from its ABI type. |
| `expectedAfter.lpFee` | `uint24` | `LP_FEE` | See linked operation; no field semantics inferred from its ABI type. |
| `expectedAfter.liquidity` | `uint128` | `POST_SWAP_LIQUIDITY` | See linked operation; no field semantics inferred from its ABI type. |

</details>

<details>
<summary>NFTMetadataInput</summary>

<a id="input-nftmetadatainput"></a>

| Field | ABI type | Example input | Meaning / unit |
| --- | --- | --- | --- |
| `input` | `(uint256,uint8,uint8,uint8,uint8,bool,bool,uint256,uint8,string)` | `["ID", "RARITY", "PALETTE", "PATTERN", "STAGE", "TRAITS_READY", "VALUATION_AVAILABLE", "VALUE_USD", "ROYALTY_WEIGHT", "IPFS_BASE_URI"]` | NFTMetadataInput(id,rarity,palette,pattern,stage,traitsReady,valuationAvailable,valueUSD,royaltyWeight,baseURI); royaltyWeight reflects actual activated ledger eligibility, separate from fixed rarity trait. |
| `input.id` | `uint256` | `ID` | See linked operation; no field semantics inferred from its ABI type. |
| `input.rarity` | `uint8` | `RARITY` | See linked operation; no field semantics inferred from its ABI type. |
| `input.palette` | `uint8` | `PALETTE` | See linked operation; no field semantics inferred from its ABI type. |
| `input.pattern` | `uint8` | `PATTERN` | See linked operation; no field semantics inferred from its ABI type. |
| `input.stage` | `uint8` | `STAGE` | See linked operation; no field semantics inferred from its ABI type. |
| `input.traitsReady` | `bool` | `TRAITS_READY` | See linked operation; no field semantics inferred from its ABI type. |
| `input.valuationAvailable` | `bool` | `VALUATION_AVAILABLE` | See linked operation; no field semantics inferred from its ABI type. |
| `input.valueUSD` | `uint256` | `VALUE_USD` | See linked operation; no field semantics inferred from its ABI type. |
| `input.royaltyWeight` | `uint8` | `ROYALTY_WEIGHT` | See linked operation; no field semantics inferred from its ABI type. |
| `input.baseURI` | `string` | `IPFS_BASE_URI` | See linked operation; no field semantics inferred from its ABI type. |

</details>

<details>
<summary>PoolConfig</summary>

<a id="input-poolconfig"></a>

| Field | ABI type | Example input | Meaning / unit |
| --- | --- | --- | --- |
| `config` | `((address,address,uint24,int24,address),bool,bool,uint16,uint16,uint16,uint16,uint32,uint256,uint256)` | `[["0x0000000000000000000000000000000000000000", "ZZZ_ADDRESS", "FEE", "TICK_SPACING", "0x0000000000000000000000000000000000000000"], "DEPOSITS_ENABLED", "OPERATIONS_ENABLED", "RANGE_BPS", "TRIGGER_BPS", "MAX_SPOT_DEVIATION_BPS", "MAX_SLIPPAGE_BPS", "MIN_REBALANCE_INTERVAL", "MIN_DEPOSIT_USD", "MAX_POSITION_USD"]` | key.currency0: Ordered lower-address accounting currency; address zero is native ETH.; key.currency1: Ordered higher-address currency; configureNative requires the fixed canonical ZZZ.; key.fee: Static LP fee in millionths, not percent or BPS; e.g. 10020 means 1.002% LP fee. Protocol fee is separate.; key.tickSpacing: Positive signed-int24 v4 tick spacing; must match the actual initialized pool.; key.hooks: Must be address zero for the currently supported hookless venues.; depositsEnabled: Desired contribution acceptance; only one pool may be true at a time. Must be false for post-exit Ready-phase reserve venues.; operationsEnabled: Desired ordinary maintenance/deployment acceptance; does not erase custody/history.; rangeBps: Price width in basis points; 100..9999, with orientation selected separately by Strategy.; triggerBps: Retained historical policy1 movement field, at least100 and below rangeBps; policy2 never uses it to authorize ordinary replacement.; maxSpotDeviationBps: Allowed spot-versus-oracle deviation in BPS, 1..500 and below rangeBps.; maxSlippageBps: Per-venue swap minimum guard in BPS, 1..1000 and sufficient for static LP fee. Separate from aggregate contribution/maintenance caps.; minRebalanceInterval: Cooldown seconds, 600..604800.; minDepositUSD: Pool minimum in USD18 (1 USD=10**18); actual input must satisfy both current ProtocolPolicy action minimum and this stronger pool minimum.; maxPositionUSD: Maximum cumulative admitted gross contribution per NFT in USD18, at least minDepositUSD; not current NAV or a total pool cap. |
| `config.key` | `(address,address,uint24,int24,address)` | `["0x0000000000000000000000000000000000000000", "ZZZ_ADDRESS", "FEE", "TICK_SPACING", "0x0000000000000000000000000000000000000000"]` | Exact initialized native ETH/fixed-ZZZ static hookless PoolKey; recompute poolId as Keccak(abi.encode(key)). |
| `config.key.currency0` | `address` | `0x0000000000000000000000000000000000000000` | Actual ordered token0 address; native ETH is address(0), not WETH. Read the initialized PoolKey and recompute its pool ID. |
| `config.key.currency1` | `address` | `ZZZ_ADDRESS` | Actual ordered token1 address; principal admission requires the one fixed ZZZ token. Read the initialized PoolKey. |
| `config.key.fee` | `uint24` | `FEE` | Static LP fee in millionths (10020 = 1.002%), not basis points; directional protocol fees are separate and may change. |
| `config.key.tickSpacing` | `int24` | `TICK_SPACING` | Positive int24 tick spacing of the initialized pool; lower/upper ticks must align. Principal admission permits 1..32767. |
| `config.key.hooks` | `address` | `0x0000000000000000000000000000000000000000` | Hook address from the exact PoolKey; supported principal and v4 conversion venues require address(0). |
| `config.depositsEnabled` | `bool` | `DEPOSITS_ENABLED` | True selects this as the sole contribution pool; another currently enabled destination must first be disabled. False also required for post-exit Ready reserve-only admission. |
| `config.operationsEnabled` | `bool` | `OPERATIONS_ENABLED` | True enables ordinary maintenance/deployment for this admitted venue. False does not erase custody, claims or existing LP. |
| `config.rangeBps` | `uint16` | `RANGE_BPS` | Human-price width in basis points, 100..9999; Strategy.setRangeOrientation separately selects raw/inverse price. Desired width changes existing geometry only at replacement. |
| `config.triggerBps` | `uint16` | `TRIGGER_BPS` | Historical movement field, 100..rangeBps-1. Current portfolio threshold policy does not authorize ordinary replacement from this field alone. |
| `config.maxSpotDeviationBps` | `uint16` | `MAX_SPOT_DEVIATION_BPS` | Allowed spot/reference deviation in basis points, 1..500 and below rangeBps. This is distinct from source agreement and loss budgets. |
| `config.maxSlippageBps` | `uint16` | `MAX_SLIPPAGE_BPS` | Per-venue gross swap floor in basis points, 1..1000; key.fee must be strictly below value*100 fee-pips. Aggregate/caller/additional-loss protections remain separate. |
| `config.minRebalanceInterval` | `uint32` | `MIN_REBALANCE_INTERVAL` | Hard ordinary rebalance cooldown in seconds, 600..604800; selected policy43200 (12h), separate from compound and harvest intervals. |
| `config.minDepositUSD` | `uint256` | `MIN_DEPOSIT_USD` | Positive USD18 pool minimum (1 USD=10**18), checked alongside the stronger current action minimum; not raw ZZZ or current pool TVL. |
| `config.maxPositionUSD` | `uint256` | `MAX_POSITION_USD` | Maximum cumulative gross contribution per NFT in USD18, at least minDepositUSD; not total bucket capacity or current mark-to-market value. |

</details>

<details>
<summary>PoolConfig</summary>

<a id="input-poolconfig-89a1cfd481b0"></a>

| Field | ABI type | Example input | Meaning / unit |
| --- | --- | --- | --- |
| `c` | `((address,address,uint24,int24,address),bool,bool,uint16,uint16,uint16,uint16,uint32,uint256,uint256)` | `[["0x0000000000000000000000000000000000000000", "ZZZ_ADDRESS", "FEE", "TICK_SPACING", "0x0000000000000000000000000000000000000000"], "DEPOSITS_ENABLED", "OPERATIONS_ENABLED", "RANGE_BPS", "TRIGGER_BPS", "MAX_SPOT_DEVIATION_BPS", "MAX_SLIPPAGE_BPS", "MIN_REBALANCE_INTERVAL", "MIN_DEPOSIT_USD", "MAX_POSITION_USD"]` | PoolConfig containing raw key/tick spacing and desired rangeBps; other fields do not authorize execution. |
| `c.key` | `(address,address,uint24,int24,address)` | `["0x0000000000000000000000000000000000000000", "ZZZ_ADDRESS", "FEE", "TICK_SPACING", "0x0000000000000000000000000000000000000000"]` | See linked operation; no field semantics inferred from its ABI type. |
| `c.key.currency0` | `address` | `0x0000000000000000000000000000000000000000` | See linked operation; no field semantics inferred from its ABI type. |
| `c.key.currency1` | `address` | `ZZZ_ADDRESS` | See linked operation; no field semantics inferred from its ABI type. |
| `c.key.fee` | `uint24` | `FEE` | See linked operation; no field semantics inferred from its ABI type. |
| `c.key.tickSpacing` | `int24` | `TICK_SPACING` | See linked operation; no field semantics inferred from its ABI type. |
| `c.key.hooks` | `address` | `0x0000000000000000000000000000000000000000` | See linked operation; no field semantics inferred from its ABI type. |
| `c.depositsEnabled` | `bool` | `DEPOSITS_ENABLED` | See linked operation; no field semantics inferred from its ABI type. |
| `c.operationsEnabled` | `bool` | `OPERATIONS_ENABLED` | See linked operation; no field semantics inferred from its ABI type. |
| `c.rangeBps` | `uint16` | `RANGE_BPS` | See linked operation; no field semantics inferred from its ABI type. |
| `c.triggerBps` | `uint16` | `TRIGGER_BPS` | See linked operation; no field semantics inferred from its ABI type. |
| `c.maxSpotDeviationBps` | `uint16` | `MAX_SPOT_DEVIATION_BPS` | See linked operation; no field semantics inferred from its ABI type. |
| `c.maxSlippageBps` | `uint16` | `MAX_SLIPPAGE_BPS` | See linked operation; no field semantics inferred from its ABI type. |
| `c.minRebalanceInterval` | `uint32` | `MIN_REBALANCE_INTERVAL` | See linked operation; no field semantics inferred from its ABI type. |
| `c.minDepositUSD` | `uint256` | `MIN_DEPOSIT_USD` | See linked operation; no field semantics inferred from its ABI type. |
| `c.maxPositionUSD` | `uint256` | `MAX_POSITION_USD` | See linked operation; no field semantics inferred from its ABI type. |

</details>

<details>
<summary>PoolKey</summary>

<a id="input-poolkey"></a>

| Field | ABI type | Example input | Meaning / unit |
| --- | --- | --- | --- |
| `key` | `(address,address,uint24,int24,address)` | `["0x0000000000000000000000000000000000000000", "ZZZ_ADDRESS", "FEE", "TICK_SPACING", "0x0000000000000000000000000000000000000000"]` | Typed reviewed static hookless native ETH/fixed-ZZZ PoolKey. |
| `key.currency0` | `address` | `0x0000000000000000000000000000000000000000` | See linked operation; no field semantics inferred from its ABI type. |
| `key.currency1` | `address` | `ZZZ_ADDRESS` | See linked operation; no field semantics inferred from its ABI type. |
| `key.fee` | `uint24` | `FEE` | See linked operation; no field semantics inferred from its ABI type. |
| `key.tickSpacing` | `int24` | `TICK_SPACING` | See linked operation; no field semantics inferred from its ABI type. |
| `key.hooks` | `address` | `0x0000000000000000000000000000000000000000` | See linked operation; no field semantics inferred from its ABI type. |

</details>

<details>
<summary>PublicDrop</summary>

<a id="input-publicdrop"></a>

| Field | ABI type | Example input | Meaning / unit |
| --- | --- | --- | --- |
| `input1` | `(uint80,uint48,uint48,uint16,uint16,bool)` | `["REVIEWED_MINT_PRICE_WEI", "PUBLIC_START_UNIX", "PUBLIC_END_UNIX", "PUBLIC_LIFETIME_WALLET_LIMIT", "REVIEWED_PRIMARY_FEE_BPS", true]` | PublicDrop in ABI order: gross native mintPriceWei, inclusive public start/end UNIX seconds, lifetime wallet limit, reviewed feeBps, restrictFeeRecipients=true. Must match helper.expectedPublicDrop() before minting. |
| `input1.mintPrice` | `uint80` | `REVIEWED_MINT_PRICE_WEI` | Gross native ETH price in wei, uint80, from SeaDropMint.expectedPublicDrop(); not net creator proceeds or USD. |
| `input1.startTime` | `uint48` | `PUBLIC_START_UNIX` | Inclusive Unix seconds, uint48, matching configured publicStart; never browser milliseconds. |
| `input1.endTime` | `uint48` | `PUBLIC_END_UNIX` | Inclusive Unix seconds, uint48, matching publicEnd and NFT/RoyaltyRewards mintEnd; the separate royalty opening is end+3600. |
| `input1.maxTotalMintableByWallet` | `uint16` | `PUBLIC_LIFETIME_WALLET_LIMIT` | Lifetime original-recipient mint count limit, uint16; not current wallet balance or per-transaction quantity. |
| `input1.feeBps` | `uint16` | `REVIEWED_PRIMARY_FEE_BPS` | Paid platform fee in basis points, 0..10000, included in gross price. Must match reviewed helper settings. |
| `input1.restrictFeeRecipients` | `bool` | `true` | Must be true for the reviewed single allowed platform fee recipient; not a user-selectable payout override. |

</details>

<details>
<summary>SignedMintValidationParams</summary>

<a id="input-signedmintvalidationparams"></a>

| Field | ABI type | Example input | Meaning / unit |
| --- | --- | --- | --- |
| `input2` | `(uint80,uint24,uint40,uint40,uint40,uint16,uint16)` | `["UNSUPPORTED_MIN_MINT_WEI", "UNSUPPORTED_WALLET_LIMIT", "UNSUPPORTED_MIN_START_UNIX", "UNSUPPORTED_MAX_END_UNIX", "UNSUPPORTED_STAGE_SUPPLY", "UNSUPPORTED_MIN_FEE_BPS", "UNSUPPORTED_MAX_FEE_BPS"]` | Unsupported signed-stage bounds in exact ABI order; never enables a signer. |
| `input2.minMintPrice` | `uint80` | `UNSUPPORTED_MIN_MINT_WEI` | See linked operation; no field semantics inferred from its ABI type. |
| `input2.maxMaxTotalMintableByWallet` | `uint24` | `UNSUPPORTED_WALLET_LIMIT` | See linked operation; no field semantics inferred from its ABI type. |
| `input2.minStartTime` | `uint40` | `UNSUPPORTED_MIN_START_UNIX` | See linked operation; no field semantics inferred from its ABI type. |
| `input2.maxEndTime` | `uint40` | `UNSUPPORTED_MAX_END_UNIX` | See linked operation; no field semantics inferred from its ABI type. |
| `input2.maxMaxTokenSupplyForStage` | `uint40` | `UNSUPPORTED_STAGE_SUPPLY` | See linked operation; no field semantics inferred from its ABI type. |
| `input2.minFeeBps` | `uint16` | `UNSUPPORTED_MIN_FEE_BPS` | See linked operation; no field semantics inferred from its ABI type. |
| `input2.maxFeeBps` | `uint16` | `UNSUPPORTED_MAX_FEE_BPS` | See linked operation; no field semantics inferred from its ABI type. |

</details>

<details>
<summary>TokenGatedDropStage</summary>

<a id="input-tokengateddropstage"></a>

| Field | ABI type | Example input | Meaning / unit |
| --- | --- | --- | --- |
| `input2` | `(uint80,uint16,uint48,uint48,uint8,uint32,uint16,bool)` | `["UNSUPPORTED_MINT_PRICE_WEI", "UNSUPPORTED_WALLET_LIMIT", "UNSUPPORTED_START_UNIX", "UNSUPPORTED_END_UNIX", "UNSUPPORTED_STAGE_INDEX", "UNSUPPORTED_STAGE_SUPPLY", "UNSUPPORTED_FEE_BPS", true]` | Unsupported token-gated stage in exact ABI order; never enables token-gated minting. |
| `input2.mintPrice` | `uint80` | `UNSUPPORTED_MINT_PRICE_WEI` | See linked operation; no field semantics inferred from its ABI type. |
| `input2.maxTotalMintableByWallet` | `uint16` | `UNSUPPORTED_WALLET_LIMIT` | See linked operation; no field semantics inferred from its ABI type. |
| `input2.startTime` | `uint48` | `UNSUPPORTED_START_UNIX` | See linked operation; no field semantics inferred from its ABI type. |
| `input2.endTime` | `uint48` | `UNSUPPORTED_END_UNIX` | See linked operation; no field semantics inferred from its ABI type. |
| `input2.dropStageIndex` | `uint8` | `UNSUPPORTED_STAGE_INDEX` | See linked operation; no field semantics inferred from its ABI type. |
| `input2.maxTokenSupplyForStage` | `uint32` | `UNSUPPORTED_STAGE_SUPPLY` | See linked operation; no field semantics inferred from its ABI type. |
| `input2.feeBps` | `uint16` | `UNSUPPORTED_FEE_BPS` | See linked operation; no field semantics inferred from its ABI type. |
| `input2.restrictFeeRecipients` | `bool` | `true` | See linked operation; no field semantics inferred from its ABI type. |

</details>

<details>
<summary>ZZZAccessController.PreparationNotice</summary>

<a id="input-zzzaccesscontroller-preparationnotice"></a>

| Field | ABI type | Example input | Meaning / unit |
| --- | --- | --- | --- |
| `notice` | `(uint256,address,bytes32,bytes32)` | `["DESTINATION_CHAIN", "SUCCESSOR_CONTROLLER_ADDRESS", "DEPLOYMENT_COMMITMENT", "REVIEW_HASH"]` | Explicit current chain ID, successor controller distinct from source, deployment commitment and nonzero review hash. A notice alone never authorizes a freeze/import. |
| `notice.destinationChain` | `uint256` | `DESTINATION_CHAIN` | Exact current block.chainid uint256. Current canonical transport is same-chain only; this field does not implement bridging. |
| `notice.successorController` | `address` | `SUCCESSOR_CONTROLLER_ADDRESS` | Reviewed distinct destination controller address. A usable importer is sealed/inert and bound to this source; this notice alone does not approve or freeze it. |
| `notice.deploymentCommitment` | `bytes32` | `DEPLOYMENT_COMMITMENT` | Exact destination CanonicalHandoff.deploymentCommitment() bytes32 from a reviewed matching deployment; not its address or a generic source hash. |
| `notice.reviewHash` | `bytes32` | `REVIEW_HASH` | Nonzero bytes32 provenance commitment to reviewed evidence; not authority, a live state hash or proof that execution is safe. |

</details>

<details>
<summary>ZZZActivationEntry.Request</summary>

<a id="input-zzzactivationentry-request"></a>

| Field | ABI type | Example input | Meaning / unit |
| --- | --- | --- | --- |
| `request` | `(uint256,bytes32,address,uint256,uint128,uint256,bool)` | `["NFT_ID", "POOL_ID", "0x0000000000000000000000000000000000000000", "ETH_INPUT_WEI", "MINIMUM_LIQUIDITY", "UNIX_DEADLINE", false]` | Seven-field static Request: nftId actual canonical ID; poolId exact admitted pool; sourceAsset native zero or the fixed ZZZ, already a pool currency; amountIn raw units/wei; minimumLiquidity positive actual LP units; deadline Unix seconds through now+600; increase false activation / true growth. No pre-Vault route or conversion output minimum. |
| `request.nftId` | `uint256` | `NFT_ID` | See linked operation; no field semantics inferred from its ABI type. |
| `request.poolId` | `bytes32` | `POOL_ID` | See linked operation; no field semantics inferred from its ABI type. |
| `request.sourceAsset` | `address` | `0x0000000000000000000000000000000000000000` | See linked operation; no field semantics inferred from its ABI type. |
| `request.amountIn` | `uint256` | `ETH_INPUT_WEI` | See linked operation; no field semantics inferred from its ABI type. |
| `request.minimumLiquidity` | `uint128` | `MINIMUM_LIQUIDITY` | See linked operation; no field semantics inferred from its ABI type. |
| `request.deadline` | `uint256` | `UNIX_DEADLINE` | See linked operation; no field semantics inferred from its ABI type. |
| `request.increase` | `bool` | `false` | See linked operation; no field semantics inferred from its ABI type. |

</details>

<details>
<summary>ZZZClaimRouter.Claim[]</summary>

<a id="input-zzzclaimrouter-claim-array"></a>

| Field | ABI type | Example input | Meaning / unit |
| --- | --- | --- | --- |
| `claims` | `(uint256,address,bool)[]` | `[["NFT_ID", "0x0000000000000000000000000000000000000000", false], ["NFT_ID", "0x0000000000000000000000000000000000000000", true]]` | At most32 distinct tuples of nftId, actual asset address and royalty flag; input order determines result order. |
| `claims[0]` | `(uint256,address,bool)` | `["NFT_ID", "0x0000000000000000000000000000000000000000", false]` | At most32 distinct tuples of nftId, actual asset address and royalty flag; input order determines result order. |
| `claims[0].nftId` | `uint256` | `NFT_ID` | See linked operation; no field semantics inferred from its ABI type. |
| `claims[0].asset` | `address` | `0x0000000000000000000000000000000000000000` | See linked operation; no field semantics inferred from its ABI type. |
| `claims[0].royalty` | `bool` | `false` | See linked operation; no field semantics inferred from its ABI type. |

</details>

<details>
<summary>ZZZCustodyValidation.Consolidation</summary>

<a id="input-zzzcustodyvalidation-consolidation"></a>

| Field | ABI type | Example input | Meaning / unit |
| --- | --- | --- | --- |
| `beforeState` | `(bytes32,uint128,uint256,uint256)` | `["CAPTURED_MAIN_HASH", "CAPTURED_MAIN_LIQUIDITY", "CAPTURED_SECONDARY_ID", "CAPTURED_RESIDUAL_COUNT"]` | Consolidation snapshot in exact ABI order: mainHash(mandatory unchanged pool/main/full-info/owner/centre/clock/shares/deposit/registry/policy/governance/nonce/epoch proof), liquidity(pre-operation uint128 main L), secondary(actual prior residual ID or0), count(prior global registered residual count). Only capture immediately before this same atomic call; never synthesize a proof. |
| `beforeState.mainHash` | `bytes32` | `CAPTURED_MAIN_HASH` | See linked operation; no field semantics inferred from its ABI type. |
| `beforeState.liquidity` | `uint128` | `CAPTURED_MAIN_LIQUIDITY` | See linked operation; no field semantics inferred from its ABI type. |
| `beforeState.secondary` | `uint256` | `CAPTURED_SECONDARY_ID` | See linked operation; no field semantics inferred from its ABI type. |
| `beforeState.count` | `uint256` | `CAPTURED_RESIDUAL_COUNT` | See linked operation; no field semantics inferred from its ABI type. |

</details>

<details>
<summary>ZZZCustodyValidation.ResidualClose</summary>

<a id="input-zzzcustodyvalidation-residualclose"></a>

| Field | ABI type | Example input | Meaning / unit |
| --- | --- | --- | --- |
| `beforeState` | `(bytes32,uint256,uint256,uint256)` | `["CAPTURED_MAIN_HASH", "PREVIOUS_IDLE_ETH", "PREVIOUS_IDLE_ZZZ", "RESIDUAL_ID"]` | Raw-close snapshot in exact ABI order: mainHash(exact unchanged main/control including L), idle0(previous attributed ETH wei), idle1(previous attributed ZZZ units), secondary(actual nonzero residual ID). Returned by captureResidualClose inside the same atomic parent call. |
| `beforeState.mainHash` | `bytes32` | `CAPTURED_MAIN_HASH` | See linked operation; no field semantics inferred from its ABI type. |
| `beforeState.idle0` | `uint256` | `PREVIOUS_IDLE_ETH` | See linked operation; no field semantics inferred from its ABI type. |
| `beforeState.idle1` | `uint256` | `PREVIOUS_IDLE_ZZZ` | See linked operation; no field semantics inferred from its ABI type. |
| `beforeState.secondary` | `uint256` | `RESIDUAL_ID` | See linked operation; no field semantics inferred from its ABI type. |

</details>

<details>
<summary>ZZZLPBalanceMath.Context</summary>

<a id="input-zzzlpbalancemath-context"></a>

| Field | ABI type | Example input | Meaning / unit |
| --- | --- | --- | --- |
| `x` | `(bytes32,uint160,uint160,uint160,uint256,uint256,(uint256,uint256,uint256,uint256,uint256,uint160,uint16),uint16,uint256[4])` | `["TARGET", "SPOT", "LOWER", "UPPER", "AMOUNT0", "AMOUNT1", ["LOWER0", "UPPER0", "LOWER1", "UPPER1", "SCALE1", "REFERENCE_X96", "EXTRA_LOSS"], "MAIN_FLOOR", ["MARKS", "MARKS", "MARKS", "MARKS"]]` | Context(target PoolId,Q64.96 target spot and sqrt bounds,exact ETH/ZZZ budgets,independent price bounds/scales/reference/additional-loss policy,mainFloor bps,marks[price0,price1,scale0,scale1]). Partial allocation uses captured marks only; fresh trading-price guards remain separate. |
| `x.target` | `bytes32` | `TARGET` | See linked operation; no field semantics inferred from its ABI type. |
| `x.spot` | `uint160` | `SPOT` | See linked operation; no field semantics inferred from its ABI type. |
| `x.lower` | `uint160` | `LOWER` | See linked operation; no field semantics inferred from its ABI type. |
| `x.upper` | `uint160` | `UPPER` | See linked operation; no field semantics inferred from its ABI type. |
| `x.amount0` | `uint256` | `AMOUNT0` | See linked operation; no field semantics inferred from its ABI type. |
| `x.amount1` | `uint256` | `AMOUNT1` | See linked operation; no field semantics inferred from its ABI type. |
| `x.prices` | `(uint256,uint256,uint256,uint256,uint256,uint160,uint16)` | `["LOWER0", "UPPER0", "LOWER1", "UPPER1", "SCALE1", "REFERENCE_X96", "EXTRA_LOSS"]` | See linked operation; no field semantics inferred from its ABI type. |
| `x.prices.lower0` | `uint256` | `LOWER0` | See linked operation; no field semantics inferred from its ABI type. |
| `x.prices.upper0` | `uint256` | `UPPER0` | See linked operation; no field semantics inferred from its ABI type. |
| `x.prices.lower1` | `uint256` | `LOWER1` | See linked operation; no field semantics inferred from its ABI type. |
| `x.prices.upper1` | `uint256` | `UPPER1` | See linked operation; no field semantics inferred from its ABI type. |
| `x.prices.scale1` | `uint256` | `SCALE1` | See linked operation; no field semantics inferred from its ABI type. |
| `x.prices.referenceX96` | `uint160` | `REFERENCE_X96` | See linked operation; no field semantics inferred from its ABI type. |
| `x.prices.extraLoss` | `uint16` | `EXTRA_LOSS` | See linked operation; no field semantics inferred from its ABI type. |
| `x.mainFloor` | `uint16` | `MAIN_FLOOR` | See linked operation; no field semantics inferred from its ABI type. |
| `x.marks` | `uint256[4]` | `["MARKS", "MARKS", "MARKS", "MARKS"]` | See linked operation; no field semantics inferred from its ABI type. |
| `x.marks[0]` | `uint256` | `MARKS` | See linked operation; no field semantics inferred from its ABI type. |

</details>

<details>
<summary>ZZZLPBalanceMath.Prices</summary>

<a id="input-zzzlpbalancemath-prices"></a>

| Field | ABI type | Example input | Meaning / unit |
| --- | --- | --- | --- |
| `p` | `(uint256,uint256,uint256,uint256,uint256,uint160,uint16)` | `["ETH_LOWER_USD18", "ETH_UPPER_USD18", "ZZZ_LOWER_USD18", "ZZZ_UPPER_USD18", "ZZZ_RAW_SCALE", "REFERENCE_SQRT_PRICE_X96", "ADDITIONAL_LOSS_BPS"]` | Prices tuple(lower0,upper0,lower1,upper1,scale1,referenceX96,extraLoss). |
| `p.lower0` | `uint256` | `ETH_LOWER_USD18` | See linked operation; no field semantics inferred from its ABI type. |
| `p.upper0` | `uint256` | `ETH_UPPER_USD18` | See linked operation; no field semantics inferred from its ABI type. |
| `p.lower1` | `uint256` | `ZZZ_LOWER_USD18` | See linked operation; no field semantics inferred from its ABI type. |
| `p.upper1` | `uint256` | `ZZZ_UPPER_USD18` | See linked operation; no field semantics inferred from its ABI type. |
| `p.scale1` | `uint256` | `ZZZ_RAW_SCALE` | See linked operation; no field semantics inferred from its ABI type. |
| `p.referenceX96` | `uint160` | `REFERENCE_SQRT_PRICE_X96` | See linked operation; no field semantics inferred from its ABI type. |
| `p.extraLoss` | `uint16` | `ADDITIONAL_LOSS_BPS` | See linked operation; no field semantics inferred from its ABI type. |

</details>

<details>
<summary>ZZZMigration.ParkingRequest</summary>

<a id="input-zzzmigration-parkingrequest-9ddf4a5cd872"></a>

| Field | ABI type | Example input | Meaning / unit |
| --- | --- | --- | --- |
| `r` | `(uint256,bytes32,uint256,uint256,uint256,uint64,uint64,address,address,uint128,uint128,uint256,bytes32,bytes32)` | `["BUCKET_ID", "POOL_ID", "LP_TOKEN_ID", "TOTAL_SHARES", "DEPOSIT_USD", "CUSTODY_EPOCH", "CURRENT_NONCE", "0x0000000000000000000000000000000000000000", "ZZZ_ADDRESS", "MINIMUM0", "MINIMUM1", "UNIX_DEADLINE", "REVIEW_HASH", "PORTFOLIO_HASH"]` | ParkingRequest(bucketId,poolId,mainLpId,totalShares,depositUSD,custodyEpoch,parkingNonce,token0,token1,minimum0,minimum1,deadline,reviewHash,portfolioHash). Exact current main/associated residual, shares and L-sensitive Manager.executionPortfolioFingerprint; token0 native ETH and token1 fixed ZZZ. Minima cover residual principal receipts ONLY (wei/raw ZZZ), both may explicitly be zero for a raw paused-governance close; positive submitted floors still bind; deadline now..now+600; nonzero review commitment. |
| `r.bucketId` | `uint256` | `BUCKET_ID` | Shared bucket ID from Vault.nftBucket(NFT_ID) or Vault.poolBucket(POOL_ID), then Vault.group(bucketId); not the collection NFT ID or LP NFT ID. |
| `r.poolId` | `bytes32` | `POOL_ID` | Current Vault.group(bucketId).poolId, the bytes32 Keccak PoolKey hash. External swaps change spot, not this identity. |
| `r.lpTokenId` | `uint256` | `LP_TOKEN_ID` | Current Vault.group(bucketId).lpTokenId; physical main position ID, not the bucket or collection NFT ID. |
| `r.totalShares` | `uint256` | `TOTAL_SHARES` | Exact Vault.bucketTotalShares(bucketId) integer; contributions before inclusion invalidate this physical custody snapshot. |
| `r.depositUSD` | `uint256` | `DEPOSIT_USD` | Current Position.depositUSD bookkeeping integer in USD18, not current LP value; copy the exact group field. |
| `r.custodyEpoch` | `uint64` | `CUSTODY_EPOCH` | Current Migration.custodyEpoch(bucketId), uint64; reread after custody-changing operations. |
| `r.nonce` | `uint64` | `CURRENT_NONCE` | Current Migration.parkingNonce(bucketId), uint64; do not reuse a consumed or invalidated request. |
| `r.token0` | `address` | `0x0000000000000000000000000000000000000000` | Actual pool currency0 from PoolRegistry.accounting(poolId).key: address(0) for native ETH. |
| `r.token1` | `address` | `ZZZ_ADDRESS` | Actual pool currency1 from PoolRegistry.accounting(poolId).key: fixed ZZZ, not a currency ticker. |
| `r.minimum0` | `uint128` | `MINIMUM0` | Caller-reviewed minimum raw native ETH wei received from the scope of this close; uint128, zero is an explicit raw-close choice. Scope: residual principal only; main remains unchanged. |
| `r.minimum1` | `uint128` | `MINIMUM1` | Caller-reviewed minimum raw fixed-ZZZ units received from the scope of this close; uint128, use admitted ZZZ decimals, zero is explicit. Scope: residual principal only; main remains unchanged. |
| `r.deadline` | `uint256` | `UNIX_DEADLINE` | Original inclusive Unix-seconds expiry; execution requires now &lt;= deadline &lt;= now+600. Never extend it while reusing the same review. |
| `r.reviewHash` | `bytes32` | `REVIEW_HASH` | Nonzero bytes32 provenance commitment to reviewed evidence; not authority, a live state hash or proof that execution is safe. |
| `r.portfolioHash` | `bytes32` | `PORTFOLIO_HASH` | LiquidityManager.executionPortfolioFingerprint(lpTokenId), including both physical legs and their liquidity. Capture after pause; a new contribution can invalidate it, while an ordinary outside swap does not change fixed position ticks/L. |

</details>

<details>
<summary>ZZZMigration.ParkingRequest</summary>

<a id="input-zzzmigration-parkingrequest"></a>

| Field | ABI type | Example input | Meaning / unit |
| --- | --- | --- | --- |
| `r` | `(uint256,bytes32,uint256,uint256,uint256,uint64,uint64,address,address,uint128,uint128,uint256,bytes32,bytes32)` | `["BUCKET_ID", "POOL_ID", "LP_TOKEN_ID", "TOTAL_SHARES", "DEPOSIT_USD", "CUSTODY_EPOCH", "CURRENT_NONCE", "0x0000000000000000000000000000000000000000", "ZZZ_ADDRESS", "MINIMUM0", "MINIMUM1", "UNIX_DEADLINE", "REVIEW_HASH", "PORTFOLIO_HASH"]` | ParkingRequest(bucketId,poolId,mainLpId,totalShares,depositUSD,custodyEpoch,nonce,token0,token1,minimum0,minimum1,deadline,reviewHash,portfolioHash). portfolioHash equals current Manager.executionPortfolioFingerprint(main), including BOTH L values. Minima are combined raw close proceeds; ETH uses wei. Paused governance may explicitly set both to zero; any positive submitted floor remains binding. Deadline fresh/reviewHash nonzero. |
| `r.bucketId` | `uint256` | `BUCKET_ID` | Shared bucket ID from Vault.nftBucket(NFT_ID) or Vault.poolBucket(POOL_ID), then Vault.group(bucketId); not the collection NFT ID or LP NFT ID. |
| `r.poolId` | `bytes32` | `POOL_ID` | Current Vault.group(bucketId).poolId, the bytes32 Keccak PoolKey hash. External swaps change spot, not this identity. |
| `r.lpTokenId` | `uint256` | `LP_TOKEN_ID` | Current Vault.group(bucketId).lpTokenId; physical main position ID, not the bucket or collection NFT ID. |
| `r.totalShares` | `uint256` | `TOTAL_SHARES` | Exact Vault.bucketTotalShares(bucketId) integer; contributions before inclusion invalidate this physical custody snapshot. |
| `r.depositUSD` | `uint256` | `DEPOSIT_USD` | Current Position.depositUSD bookkeeping integer in USD18, not current LP value; copy the exact group field. |
| `r.custodyEpoch` | `uint64` | `CUSTODY_EPOCH` | Current Migration.custodyEpoch(bucketId), uint64; reread after custody-changing operations. |
| `r.nonce` | `uint64` | `CURRENT_NONCE` | Current Migration.parkingNonce(bucketId), uint64; do not reuse a consumed or invalidated request. |
| `r.token0` | `address` | `0x0000000000000000000000000000000000000000` | Actual pool currency0 from PoolRegistry.accounting(poolId).key: address(0) for native ETH. |
| `r.token1` | `address` | `ZZZ_ADDRESS` | Actual pool currency1 from PoolRegistry.accounting(poolId).key: fixed ZZZ, not a currency ticker. |
| `r.minimum0` | `uint128` | `MINIMUM0` | Caller-reviewed minimum raw native ETH wei received from the scope of this close; uint128, zero is an explicit raw-close choice. Scope: combined main+residual principal close; attributed idle/compound remain separately accounted. |
| `r.minimum1` | `uint128` | `MINIMUM1` | Caller-reviewed minimum raw fixed-ZZZ units received from the scope of this close; uint128, use admitted ZZZ decimals, zero is explicit. Scope: combined main+residual principal close; attributed idle/compound remain separately accounted. |
| `r.deadline` | `uint256` | `UNIX_DEADLINE` | Original inclusive Unix-seconds expiry; execution requires now &lt;= deadline &lt;= now+600. Never extend it while reusing the same review. |
| `r.reviewHash` | `bytes32` | `REVIEW_HASH` | Nonzero bytes32 provenance commitment to reviewed evidence; not authority, a live state hash or proof that execution is safe. |
| `r.portfolioHash` | `bytes32` | `PORTFOLIO_HASH` | LiquidityManager.executionPortfolioFingerprint(lpTokenId), including both physical legs and their liquidity. Capture after pause; a new contribution can invalidate it, while an ordinary outside swap does not change fixed position ticks/L. |

</details>

<details>
<summary>ZZZOracle.SourcePolicy</summary>

<a id="input-zzzoracle-sourcepolicy"></a>

| Field | ABI type | Example input | Meaning / unit |
| --- | --- | --- | --- |
| `primary` | `(address,bytes32,bytes32,uint32,uint8)` | `["PRIMARY_FEED_ADDRESS", "PRIMARY_CODE_HASH", "PRIMARY_INDEPENDENCE_ID", "PRIMARY_MAX_AGE", "PRIMARY_FEED_DECIMALS"]` | SourcePolicy(source,expectedCodeHash,independenceId,maxAge,feedDecimals); exact AggregatorV3 runtime/independent source identity, original round age 1..86400 seconds and precision &lt;=18. |
| `primary.source` | `address` | `PRIMARY_FEED_ADDRESS` | Reviewed deployed AggregatorV3-compatible source address, not an API URL or token address; independent upstream admission is an external obligation. |
| `primary.expectedCodeHash` | `bytes32` | `PRIMARY_CODE_HASH` | Exact Keccak-256 runtime code hash from the reviewed deployment, rechecked on admission/use; a proxy code hash alone does not freeze its upstream implementation. |
| `primary.independenceId` | `bytes32` | `PRIMARY_INDEPENDENCE_ID` | Nonzero bytes32 independently reviewed source identity, distinct from the other source; contract inequality cannot prove economic independence. |
| `primary.maxAge` | `uint32` | `PRIMARY_MAX_AGE` | Maximum original source age in seconds, 1..86400; compare actual round updatedAt at execution. Not a new timestamp assigned by a wrapper. |
| `primary.feedDecimals` | `uint8` | `PRIMARY_FEED_DECIMALS` | Exact source decimals() result, 0..18, retained and checked against the admitted source; not token decimals or USD18. |

</details>

<details>
<summary>ZZZOracle.SourcePolicy</summary>

<a id="input-zzzoracle-sourcepolicy-3cafc86a58ce"></a>

| Field | ABI type | Example input | Meaning / unit |
| --- | --- | --- | --- |
| `secondary` | `(address,bytes32,bytes32,uint32,uint8)` | `["SECONDARY_FEED_ADDRESS", "SECONDARY_CODE_HASH", "SECONDARY_INDEPENDENCE_ID", "SECONDARY_MAX_AGE", "SECONDARY_FEED_DECIMALS"]` | Same SourcePolicy semantics, with distinct source and independenceId. Independent upstream/admin/data-market review is external, not proved by different addresses. |
| `secondary.source` | `address` | `SECONDARY_FEED_ADDRESS` | Reviewed deployed AggregatorV3-compatible source address, not an API URL or token address; independent upstream admission is an external obligation. |
| `secondary.expectedCodeHash` | `bytes32` | `SECONDARY_CODE_HASH` | Exact Keccak-256 runtime code hash from the reviewed deployment, rechecked on admission/use; a proxy code hash alone does not freeze its upstream implementation. |
| `secondary.independenceId` | `bytes32` | `SECONDARY_INDEPENDENCE_ID` | Nonzero bytes32 independently reviewed source identity, distinct from the other source; contract inequality cannot prove economic independence. |
| `secondary.maxAge` | `uint32` | `SECONDARY_MAX_AGE` | Maximum original source age in seconds, 1..86400; compare actual round updatedAt at execution. Not a new timestamp assigned by a wrapper. |
| `secondary.feedDecimals` | `uint8` | `SECONDARY_FEED_DECIMALS` | Exact source decimals() result, 0..18, retained and checked against the admitted source; not token decimals or USD18. |

</details>

<details>
<summary>ZZZRewardConverter.RoutePolicy</summary>

<a id="input-zzzrewardconverter-routepolicy"></a>

| Field | ABI type | Example input | Meaning / unit |
| --- | --- | --- | --- |
| `policy` | `(address,address,address,address,uint24,bytes32,bytes32,bytes32,bytes32,bytes32)` | `["SOURCE_ADDRESS", "ROUTER_ADDRESS", "FACTORY_ADDRESS", "POOL_ADDRESS", "FEE", "SOURCE_CODE_HASH", "ROUTER_CODE_HASH", "FACTORY_CODE_HASH", "POOL_CODE_HASH", "REVIEW_HASH"]` | Typed immutable route/wrapper descriptor with actual runtime/dependency/review pins. |
| `policy.source` | `address` | `SOURCE_ADDRESS` | Actual nonzero LP reward token address admitted by the bound ledger; fresh Rewards admits fixed ZZZ. Raw token units use source decimals. |
| `policy.router` | `address` | `ROUTER_ADDRESS` | Reviewed deployed v3 router, whose supported exactInputSingle ABI and factory relationship must match the pinned dependencies. |
| `policy.factory` | `address` | `FACTORY_ADDRESS` | Reviewed deployed v3 factory, independently validated against router/pool wiring. |
| `policy.pool` | `address` | `POOL_ADDRESS` | Actual v3 source/wrapper pool contract address, not a v4 pool ID. The immutable wrapper must be nonzero for this compatibility route. |
| `policy.fee` | `uint24` | `FEE` | Actual v3 pool fee in millionths, not basis points; source/wrapper/fee identity must match the factory pool. |
| `policy.sourceCodeHash` | `bytes32` | `SOURCE_CODE_HASH` | Exact Keccak-256 runtime code hash from the reviewed deployment, rechecked on admission/use; a proxy code hash alone does not freeze its upstream implementation. |
| `policy.routerCodeHash` | `bytes32` | `ROUTER_CODE_HASH` | Exact Keccak-256 runtime code hash from the reviewed deployment, rechecked on admission/use; a proxy code hash alone does not freeze its upstream implementation. |
| `policy.factoryCodeHash` | `bytes32` | `FACTORY_CODE_HASH` | Exact Keccak-256 runtime code hash from the reviewed deployment, rechecked on admission/use; a proxy code hash alone does not freeze its upstream implementation. |
| `policy.poolCodeHash` | `bytes32` | `POOL_CODE_HASH` | Exact Keccak-256 runtime code hash from the reviewed deployment, rechecked on admission/use; a proxy code hash alone does not freeze its upstream implementation. |
| `policy.reviewHash` | `bytes32` | `REVIEW_HASH` | Nonzero bytes32 provenance commitment to reviewed evidence; not authority, a live state hash or proof that execution is safe. |

</details>

<details>
<summary>ZZZRewardConverter.WrapperPolicy</summary>

<a id="input-zzzrewardconverter-wrapperpolicy"></a>

| Field | ABI type | Example input | Meaning / unit |
| --- | --- | --- | --- |
| `policy` | `(bytes32,address,address,address,bytes32,bytes32,bytes32)` | `["CODE_HASH", "ADMIN_ADDRESS", "IMPLEMENTATION_ADDRESS", "ADMIN_OWNER_ADDRESS", "ADMIN_CODE_HASH", "IMPLEMENTATION_CODE_HASH", "REVIEW_HASH"]` | Typed immutable route/wrapper descriptor with actual runtime/dependency/review pins. |
| `policy.codeHash` | `bytes32` | `CODE_HASH` | Reviewed exact immutable wrapper runtime code hash. A zero immutable wrapper disables this optional v3 compatibility path. |
| `policy.admin` | `address` | `ADMIN_ADDRESS` | Reviewed proxy administrator address, or address(0) for explicitly reviewed nonproxy wrapper; zero requires every related proxy field/hash zero. |
| `policy.implementation` | `address` | `IMPLEMENTATION_ADDRESS` | Exact reviewed proxy implementation address reported by the selected admin; zero only in the nonproxy policy. |
| `policy.adminOwner` | `address` | `ADMIN_OWNER_ADDRESS` | Exact owner() of the reviewed proxy admin; zero only in the nonproxy policy. Code hashes alone do not prove upstream immutability. |
| `policy.adminCodeHash` | `bytes32` | `ADMIN_CODE_HASH` | Exact reviewed admin runtime hash, or zero for the nonproxy policy. |
| `policy.implementationCodeHash` | `bytes32` | `IMPLEMENTATION_CODE_HASH` | Exact reviewed implementation runtime hash, or zero for the nonproxy policy. |
| `policy.reviewHash` | `bytes32` | `REVIEW_HASH` | Nonzero bytes32 provenance commitment to reviewed evidence; not authority, a live state hash or proof that execution is safe. |

</details>

<details>
<summary>ZZZSeaDropMint.MintConfig</summary>

<a id="input-zzzseadropmint-mintconfig"></a>

| Field | ABI type | Example input | Meaning / unit |
| --- | --- | --- | --- |
| `next` | `(uint16,uint16,uint16,uint16,uint8,uint48,uint48,uint48,uint48,uint48,uint48,bool,bytes32,address,bytes32)` | `["20", "500", "PUBLIC_LIFETIME_WALLET_LIMIT", "REVIEWED_PRIMARY_FEE_BPS", "CONFIGURED_MAX_MINT_BATCH", "TEAM_START_UNIX", "TEAM_END_UNIX", "ALLOWLIST_START_UNIX", "ALLOWLIST_END_UNIX", "PUBLIC_START_UNIX", "PUBLIC_END_UNIX", false, "REVIEWED_TEAM_ALLOWLIST_ROOT", "REVIEWED_PLATFORM_FEE_RECIPIENT_ADDRESS", "REVIEWED_SORTED_PAYERS_ARRAY_HASH"]` | MintConfig in ABI order: teamAllocation (initial20 free units), allowlistAllocation (initial500 paid units), publicWalletLimit (lifetime count), feeBps (reviewed paid platform basis points), maxBatch (1..10), teamStart/teamEnd, allowlistStart/allowlistEnd, publicStart/publicEnd (inclusive UNIX seconds with strictly disjoint stages), releaseUnusedTeamToPublic (initialfalse; retain unminted team reserve), merkleRoot (reviewed free-team/paid-allowlist proofs; zero only when both allocations are zero), feeRecipient (exact approved platform address), allowedPayersHash (Keccak of ABI-encoded sorted bounded reviewed payer array, including explicit empty array). Team+allowlist&lt;=1000; issued counts never reset. Unused allowlist capacity rolls into public. |
| `next.teamAllocation` | `uint16` | `20` | Reserved free-team NFT count, uint16, initially20; cannot fall below already issued team count; team+allowlist&lt;=1000. |
| `next.allowlistAllocation` | `uint16` | `500` | Paid allowlist NFT count, uint16, initially500; cannot fall below issued allowlist count. Unused allowance rolls into public. |
| `next.publicWalletLimit` | `uint16` | `PUBLIC_LIFETIME_WALLET_LIMIT` | Lifetime original-recipient count ceiling, 1..1000; transfers do not restore mint quota. |
| `next.feeBps` | `uint16` | `REVIEWED_PRIMARY_FEE_BPS` | Reviewed paid platform share in basis points, 0..10000, included in gross governed mint price. |
| `next.maxBatch` | `uint8` | `CONFIGURED_MAX_MINT_BATCH` | Maximum NFTs in one mint callback, 1..10; engineering ceiling is not actual VRF/payment/gas qualification. |
| `next.teamStart` | `uint48` | `TEAM_START_UNIX` | Positive inclusive Unix seconds uint48; at or before teamEnd. |
| `next.teamEnd` | `uint48` | `TEAM_END_UNIX` | Inclusive Unix seconds uint48; strictly below allowlistStart. |
| `next.allowlistStart` | `uint48` | `ALLOWLIST_START_UNIX` | Inclusive Unix seconds uint48; strictly after teamEnd and at or before allowlistEnd. |
| `next.allowlistEnd` | `uint48` | `ALLOWLIST_END_UNIX` | Inclusive Unix seconds uint48; strictly below publicStart. |
| `next.publicStart` | `uint48` | `PUBLIC_START_UNIX` | Inclusive Unix seconds uint48; strictly after allowlistEnd and at or before publicEnd. |
| `next.publicEnd` | `uint48` | `PUBLIC_END_UNIX` | Inclusive final Unix seconds uint48; match NFT.setMintEnd and public-drop end. The separate royalty opening is end+3600. |
| `next.releaseUnusedTeamToPublic` | `bool` | `false` | False initially preserves unminted free-team slots; true releases unused team capacity. Issued history never resets. |
| `next.merkleRoot` | `bytes32` | `REVIEWED_TEAM_ALLOWLIST_ROOT` | Independently reviewed shared free-team/paid-allowlist root with correct phase leaves; zero allowed only when both reserved allocations are zero. |
| `next.feeRecipient` | `address` | `REVIEWED_PLATFORM_FEE_RECIPIENT_ADDRESS` | Exact reviewed nonzero platform recipient; match the one allowed upstream recipient, not creator proceeds or royalty receiver. |
| `next.allowedPayersHash` | `bytes32` | `REVIEWED_SORTED_PAYERS_ARRAY_HASH` | Keccak-256 of abi.encode(address[]) of sorted unique reviewed nonzero payer addresses, maximum16; use the encoded empty array for no payers, not bytes32(0). |

</details>

<details>
<summary>ZZZV4RouteExecutor.Policy</summary>

<a id="input-zzzv4routeexecutor-policy"></a>

| Field | ABI type | Example input | Meaning / unit |
| --- | --- | --- | --- |
| `policy` | `(address,address,(address,address,uint24,int24,address),address,address,bytes32,bytes32,bytes32,bytes32,bytes32)` | `["SOURCE_ADDRESS", "OUTPUT_ADDRESS", ["0x0000000000000000000000000000000000000000", "ZZZ_ADDRESS", "FEE", "TICK_SPACING", "0x0000000000000000000000000000000000000000"], "POOL_MANAGER_ADDRESS", "STATE_VIEW_ADDRESS", "SOURCE_CODE_HASH", "OUTPUT_CODE_HASH", "POOL_MANAGER_CODE_HASH", "STATE_VIEW_CODE_HASH", "REVIEW_HASH"]` | Typed immutable route/wrapper descriptor with actual runtime/dependency/review pins. |
| `policy.source` | `address` | `SOURCE_ADDRESS` | Actual nonzero LP reward token, fresh fixed ZZZ; not an arbitrary royalty payment currency. |
| `policy.output` | `address` | `OUTPUT_ADDRESS` | Must be address(0), native ETH paid back to the same bound LP reward ledger. |
| `policy.key` | `(address,address,uint24,int24,address)` | `["0x0000000000000000000000000000000000000000", "ZZZ_ADDRESS", "FEE", "TICK_SPACING", "0x0000000000000000000000000000000000000000"]` | Exact initialized hookless source/native-ETH v4 PoolKey, in currency-address order. |
| `policy.key.currency0` | `address` | `0x0000000000000000000000000000000000000000` | Actual ordered token0 address; native ETH is address(0), not WETH. Read the initialized PoolKey and recompute its pool ID. |
| `policy.key.currency1` | `address` | `ZZZ_ADDRESS` | Actual ordered token1 address; principal admission requires the one fixed ZZZ token. Read the initialized PoolKey. |
| `policy.key.fee` | `uint24` | `FEE` | Static LP fee in millionths (10020 = 1.002%), not basis points; directional protocol fees are separate and may change. |
| `policy.key.tickSpacing` | `int24` | `TICK_SPACING` | Positive int24 tick spacing of the initialized pool; lower/upper ticks must align. Principal admission permits 1..32767. |
| `policy.key.hooks` | `address` | `0x0000000000000000000000000000000000000000` | Hook address from the exact PoolKey; supported principal and v4 conversion venues require address(0). |
| `policy.poolManager` | `address` | `POOL_MANAGER_ADDRESS` | Reviewed actual v4 PoolManager address; native balance settlement happens through this fixed core, not a pool contract. |
| `policy.stateView` | `address` | `STATE_VIEW_ADDRESS` | Reviewed StateView for the same PoolManager; verify parent/core wiring, runtime and initialized key. |
| `policy.sourceCodeHash` | `bytes32` | `SOURCE_CODE_HASH` | Exact Keccak-256 runtime code hash from the reviewed deployment, rechecked on admission/use; a proxy code hash alone does not freeze its upstream implementation. |
| `policy.outputCodeHash` | `bytes32` | `OUTPUT_CODE_HASH` | Native ETH uses the executor NATIVE_ASSET_CODE_HASH constant, not extcodehash(address(0)); read the exact constant from the reviewed child. |
| `policy.poolManagerCodeHash` | `bytes32` | `POOL_MANAGER_CODE_HASH` | Exact Keccak-256 runtime code hash from the reviewed deployment, rechecked on admission/use; a proxy code hash alone does not freeze its upstream implementation. |
| `policy.stateViewCodeHash` | `bytes32` | `STATE_VIEW_CODE_HASH` | Exact Keccak-256 runtime code hash from the reviewed deployment, rechecked on admission/use; a proxy code hash alone does not freeze its upstream implementation. |
| `policy.reviewHash` | `bytes32` | `REVIEW_HASH` | Nonzero bytes32 provenance commitment to reviewed evidence; not authority, a live state hash or proof that execution is safe. |

</details>

<details>
<summary>ZZZV4RouteExecutor.Policy</summary>

<a id="input-zzzv4routeexecutor-policy-468a198462fa"></a>

| Field | ABI type | Example input | Meaning / unit |
| --- | --- | --- | --- |
| `policy` | `(address,address,(address,address,uint24,int24,address),address,address,bytes32,bytes32,bytes32,bytes32,bytes32)` | `["SOURCE_ADDRESS", "OUTPUT_ADDRESS", ["0x0000000000000000000000000000000000000000", "ZZZ_ADDRESS", "FEE", "TICK_SPACING", "0x0000000000000000000000000000000000000000"], "POOL_MANAGER_ADDRESS", "STATE_VIEW_ADDRESS", "SOURCE_CODE_HASH", "OUTPUT_CODE_HASH", "POOL_MANAGER_CODE_HASH", "STATE_VIEW_CODE_HASH", "REVIEW_HASH"]` | Full typed policy: exact source/output, ordered PoolKey, manager/view addresses, all runtime hashes and nonzero reviewHash. Native zero asset uses the dedicated sentinel; fee and tick spacing must be valid. |
| `policy.source` | `address` | `SOURCE_ADDRESS` | See linked operation; no field semantics inferred from its ABI type. |
| `policy.output` | `address` | `OUTPUT_ADDRESS` | See linked operation; no field semantics inferred from its ABI type. |
| `policy.key` | `(address,address,uint24,int24,address)` | `["0x0000000000000000000000000000000000000000", "ZZZ_ADDRESS", "FEE", "TICK_SPACING", "0x0000000000000000000000000000000000000000"]` | See linked operation; no field semantics inferred from its ABI type. |
| `policy.key.currency0` | `address` | `0x0000000000000000000000000000000000000000` | See linked operation; no field semantics inferred from its ABI type. |
| `policy.key.currency1` | `address` | `ZZZ_ADDRESS` | See linked operation; no field semantics inferred from its ABI type. |
| `policy.key.fee` | `uint24` | `FEE` | See linked operation; no field semantics inferred from its ABI type. |
| `policy.key.tickSpacing` | `int24` | `TICK_SPACING` | See linked operation; no field semantics inferred from its ABI type. |
| `policy.key.hooks` | `address` | `0x0000000000000000000000000000000000000000` | See linked operation; no field semantics inferred from its ABI type. |
| `policy.poolManager` | `address` | `POOL_MANAGER_ADDRESS` | See linked operation; no field semantics inferred from its ABI type. |
| `policy.stateView` | `address` | `STATE_VIEW_ADDRESS` | See linked operation; no field semantics inferred from its ABI type. |
| `policy.sourceCodeHash` | `bytes32` | `SOURCE_CODE_HASH` | See linked operation; no field semantics inferred from its ABI type. |
| `policy.outputCodeHash` | `bytes32` | `OUTPUT_CODE_HASH` | See linked operation; no field semantics inferred from its ABI type. |
| `policy.poolManagerCodeHash` | `bytes32` | `POOL_MANAGER_CODE_HASH` | See linked operation; no field semantics inferred from its ABI type. |
| `policy.stateViewCodeHash` | `bytes32` | `STATE_VIEW_CODE_HASH` | See linked operation; no field semantics inferred from its ABI type. |
| `policy.reviewHash` | `bytes32` | `REVIEW_HASH` | See linked operation; no field semantics inferred from its ABI type. |

</details>

<details>
<summary>ZZZV4SpotPriceFeed.Config</summary>

<a id="input-zzzv4spotpricefeed-config"></a>

| Field | ABI type | Example input | Meaning / unit |
| --- | --- | --- | --- |
| `c` | `(address,bytes32,address,bytes32,(address,address,uint24,int24,address),bytes32,address,bytes32,address,bytes32,uint32,uint128,bytes32)` | `["REFERENCE_CORE_ADDRESS", "REFERENCE_CORE_CODE_HASH", "REFERENCE_STATE_VIEW_ADDRESS", "REFERENCE_STATE_VIEW_CODE_HASH", ["0x0000000000000000000000000000000000000000", "ZZZ_ADDRESS", "REFERENCE_FEE", "REFERENCE_TICK_SPACING", "0x0000000000000000000000000000000000000000"], "REFERENCE_POOL_ID", "ZZZ_ADDRESS", "ZZZ_CODE_HASH", "ETH_USD_FEED_ADDRESS", "ETH_USD_FEED_CODE_HASH", "MAX_ETH_AGE_SECONDS", "MINIMUM_ACTIVE_LIQUIDITY", "REVIEW_HASH"]` | Config in exact ABI order: reviewed core+hash, StateView+hash, full PoolKey(currency0=native ETH0,currency1=fixed ZZZ,static fee&lt;1e6,valid tickSpacing,hooks0), expectedPoolId, fixed ZZZ+hash, ETH/USD feed+hash, maxETHAge1..86400seconds, positive uint128 minimumLiquidity, nonzero reviewHash. No production values selected. Active L does not prove depth or exclusion of PoPL LP. Proxy/admin/source independence requires separate review. |
| `c.core` | `address` | `REFERENCE_CORE_ADDRESS` | See linked operation; no field semantics inferred from its ABI type. |
| `c.expectedCoreCodeHash` | `bytes32` | `REFERENCE_CORE_CODE_HASH` | See linked operation; no field semantics inferred from its ABI type. |
| `c.stateView` | `address` | `REFERENCE_STATE_VIEW_ADDRESS` | See linked operation; no field semantics inferred from its ABI type. |
| `c.expectedStateViewCodeHash` | `bytes32` | `REFERENCE_STATE_VIEW_CODE_HASH` | See linked operation; no field semantics inferred from its ABI type. |
| `c.key` | `(address,address,uint24,int24,address)` | `["0x0000000000000000000000000000000000000000", "ZZZ_ADDRESS", "REFERENCE_FEE", "REFERENCE_TICK_SPACING", "0x0000000000000000000000000000000000000000"]` | See linked operation; no field semantics inferred from its ABI type. |
| `c.key.currency0` | `address` | `0x0000000000000000000000000000000000000000` | See linked operation; no field semantics inferred from its ABI type. |
| `c.key.currency1` | `address` | `ZZZ_ADDRESS` | See linked operation; no field semantics inferred from its ABI type. |
| `c.key.fee` | `uint24` | `REFERENCE_FEE` | See linked operation; no field semantics inferred from its ABI type. |
| `c.key.tickSpacing` | `int24` | `REFERENCE_TICK_SPACING` | See linked operation; no field semantics inferred from its ABI type. |
| `c.key.hooks` | `address` | `0x0000000000000000000000000000000000000000` | See linked operation; no field semantics inferred from its ABI type. |
| `c.expectedPoolId` | `bytes32` | `REFERENCE_POOL_ID` | See linked operation; no field semantics inferred from its ABI type. |
| `c.zzz` | `address` | `ZZZ_ADDRESS` | See linked operation; no field semantics inferred from its ABI type. |
| `c.expectedZZZCodeHash` | `bytes32` | `ZZZ_CODE_HASH` | See linked operation; no field semantics inferred from its ABI type. |
| `c.ethUsdFeed` | `address` | `ETH_USD_FEED_ADDRESS` | See linked operation; no field semantics inferred from its ABI type. |
| `c.expectedETHFeedCodeHash` | `bytes32` | `ETH_USD_FEED_CODE_HASH` | See linked operation; no field semantics inferred from its ABI type. |
| `c.maxETHAge` | `uint32` | `MAX_ETH_AGE_SECONDS` | See linked operation; no field semantics inferred from its ABI type. |
| `c.minimumLiquidity` | `uint128` | `MINIMUM_ACTIVE_LIQUIDITY` | See linked operation; no field semantics inferred from its ABI type. |
| `c.reviewHash` | `bytes32` | `REVIEW_HASH` | See linked operation; no field semantics inferred from its ABI type. |

</details>

### Deployment constructors

<details>
<summary>Deployment-only inputs; no deployment authorization</summary>

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `D` [AccessController.constructor](CONTRACT_FUNCTIONS.md#zzzaccesscontroller) | `initialGovernance: address`<br>`initialKeeper: address`<br>`initialGuardian: address` | `deploy AccessController(INITIAL_GOVERNANCE_ADDRESS, INITIAL_KEEPER_ADDRESS, INITIAL_GUARDIAN_ADDRESS)` | Deploy bound implementation |

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `D` [ActivationAssets.constructor](CONTRACT_FUNCTIONS.md#zzzactivationassets) | `controller: address`<br>`poolRegistry: address` | `deploy ActivationAssets(CONTROLLER_ADDRESS, POOL_REGISTRY_ADDRESS)` | Deploy bound implementation |

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `D` [ActivationAssetsFactory.constructor](CONTRACT_FUNCTIONS.md#zzzactivationassetsfactory) | None | `deploy ActivationAssetsFactory()` | Deploy bound implementation |

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `D` [ActivationEntry.constructor](CONTRACT_FUNCTIONS.md#zzzactivationentry) | `controller: address`<br>`poolRegistry: address`<br>`assets: address` | `deploy ActivationEntry(CONTROLLER_ADDRESS, POOL_REGISTRY_ADDRESS, ASSETS_ADDRESS)` | Deploy bound implementation |

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `D` [Buyback.constructor](CONTRACT_FUNCTIONS.md#zzzbuyback) | `controller: address`<br>`zzzToken: address`<br>`maximumTradeUSD: uint256` | `deploy Buyback(CONTROLLER_ADDRESS, ZZZ_TOKEN_ADDRESS, MAXIMUM_TRADE_USD)` | Deploy bound implementation |

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `D` [CanonicalHandoff.constructor](CONTRACT_FUNCTIONS.md#zzzcanonicalhandoff) | `controller: address` | `deploy CanonicalHandoff(CONTROLLER_ADDRESS)` | Deploy bound implementation |

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `D` [ClaimRouter.constructor](CONTRACT_FUNCTIONS.md#zzzclaimrouter) | `controller: address`<br>`nftController: address`<br>`royaltyLedger: address` | `deploy ClaimRouter(CONTROLLER_ADDRESS, NFT_CONTROLLER_ADDRESS, ROYALTY_LEDGER_ADDRESS)` | Deploy bound implementation |

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `D` [Compounder.constructor](CONTRACT_FUNCTIONS.md#zzzcompounder) | `controller: address` | `deploy Compounder(CONTROLLER_ADDRESS)` | Deploy bound implementation |

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `D` [ContributionPricing.constructor](CONTRACT_FUNCTIONS.md#zzzcontributionpricing) | `controller: address`<br>`priceOracle: address` | `deploy ContributionPricing(CONTROLLER_ADDRESS, PRICE_ORACLE_ADDRESS)` | Deploy bound implementation |

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `D` [CustodyValidation.constructor](CONTRACT_FUNCTIONS.md#zzzcustodyvalidation) | `controller: address` | `deploy CustodyValidation(CONTROLLER_ADDRESS)` | Deploy bound implementation |

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `D` [FeeController.constructor](CONTRACT_FUNCTIONS.md#zzzfeecontroller) | `controller: address` | `deploy FeeController(CONTROLLER_ADDRESS)` | Deploy bound implementation |

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `D` [FeesCanonical.constructor](CONTRACT_FUNCTIONS.md#zzzfeescanonical) | `controller: address`<br>`feeController: address` | `deploy FeesCanonical(CONTROLLER_ADDRESS, FEE_CONTROLLER_ADDRESS)` | Deploy bound implementation |

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `D` [LPBalanceMath.constructor](CONTRACT_FUNCTIONS.md#zzzlpbalancemath) | None | `deploy LPBalanceMath()` | Deploy bound implementation |

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `D` [LPBalancer.constructor](CONTRACT_FUNCTIONS.md#zzzlpbalancer) | `controller: address`<br>`core: address`<br>`state: address` | `deploy LPBalancer(CONTROLLER_ADDRESS, CORE_ADDRESS, STATE_ADDRESS)` | Deploy bound implementation |

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `D` [LPPositionExecutor.constructor](CONTRACT_FUNCTIONS.md#zzzlppositionexecutor) | `controller: address`<br>`positionManager_: address`<br>`stateView_: address`<br>`poolManager_: address`<br>`permit2_: address`<br>`balancer_: address` | `deploy LPPositionExecutor(CONTROLLER_ADDRESS, POSITION_MANAGER_ADDRESS, STATE_VIEW_ADDRESS, POOL_MANAGER_ADDRESS, PERMIT2_ADDRESS, BALANCER_ADDRESS)` | Deploy bound implementation |

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `D` [LPRewardConverter.constructor](CONTRACT_FUNCTIONS.md#zzzlprewardconverter) | `controller: address`<br>`rewards: address`<br>`wrappedETH: address` | `deploy LPRewardConverter(CONTROLLER_ADDRESS, REWARDS_ADDRESS, WRAPPED_ETH_ADDRESS)` | Deploy bound implementation |

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `D` [LiquidityManager.constructor](CONTRACT_FUNCTIONS.md#zzzliquiditymanager) | `controller: address`<br>`positionManager_: address`<br>`stateView_: address`<br>`poolManager_: address`<br>`permit2_: address`<br>`balancer_: address` | `deploy LiquidityManager(CONTROLLER_ADDRESS, POSITION_MANAGER_ADDRESS, STATE_VIEW_ADDRESS, POOL_MANAGER_ADDRESS, PERMIT2_ADDRESS, BALANCER_ADDRESS)` | Deploy bound implementation |

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `D` [Membership.constructor](CONTRACT_FUNCTIONS.md#zzzmembership) | `controller: address` | `deploy Membership(CONTROLLER_ADDRESS)` | Deploy bound implementation |

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `D` [Migration.constructor](CONTRACT_FUNCTIONS.md#zzzmigration) | `controller: address` | `deploy Migration(CONTROLLER_ADDRESS)` | Deploy bound implementation |

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `D` [MigrationBudget.constructor](CONTRACT_FUNCTIONS.md#zzzmigrationbudget) | `controller: address` | `deploy MigrationBudget(CONTROLLER_ADDRESS)` | Deploy bound implementation |

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `D` [NFT.constructor](CONTRACT_FUNCTIONS.md#zzznft) | `controller: address`<br>`baseURI: string`<br>`renderer: address` | `deploy NFT(CONTROLLER_ADDRESS, IPFS_BASE_URI, PREDEPLOYED_METADATA_RENDERER_ADDRESS)` | Deploy fixed NFT collection |

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `D` [NFTCanonical.constructor](CONTRACT_FUNCTIONS.md#zzznftcanonical) | `controller: address`<br>`collection: address` | `deploy NFTCanonical(CONTROLLER_ADDRESS, COLLECTION_ADDRESS)` | Deploy bound implementation |

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `D` [NFTMetadata.constructor](CONTRACT_FUNCTIONS.md#zzznftmetadata) | `controller: address` | `deploy NFTMetadata(CONTROLLER_ADDRESS)` | Deploy bound implementation |

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `D` [Oracle.constructor](CONTRACT_FUNCTIONS.md#zzzoracle) | `controller: address`<br>`sequencer: address` | `deploy Oracle(CONTROLLER_ADDRESS, SEQUENCER_ADDRESS)` | Deploy bound implementation |

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `D` [PoolRegistry.constructor](CONTRACT_FUNCTIONS.md#zzzpoolregistry) | `controller: address` | `deploy PoolRegistry(CONTROLLER_ADDRESS)` | Deploy bound implementation |

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `D` [PortfolioPolicy.constructor](CONTRACT_FUNCTIONS.md#zzzportfoliopolicy) | `controller: address` | `deploy PortfolioPolicy(CONTROLLER_ADDRESS)` | Deploy bound implementation |

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `D` [ProtocolPolicy.constructor](CONTRACT_FUNCTIONS.md#zzzprotocolpolicy) | `controller: address`<br>`initialMintRecipient: address` | `deploy ProtocolPolicy(CONTROLLER_ADDRESS, INITIAL_MINT_RECIPIENT_ADDRESS)` | Deploy bound implementation |

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `D` [PythPriceFeed.constructor](CONTRACT_FUNCTIONS.md#zzzpythpricefeed) | `source: address`<br>`codeHash: bytes32`<br>`id: bytes32`<br>`exponent: int32`<br>`age: uint32`<br>`confidenceBps: uint16`<br>`review: bytes32` | `deploy PythPriceFeed(SOURCE_ADDRESS, CODE_HASH, ID, EXPONENT, AGE, CONFIDENCE_BPS, REVIEW)` | Deploy bound implementation |

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `D` [RebalanceConfirmation.constructor](CONTRACT_FUNCTIONS.md#zzzrebalanceconfirmation) | `controller: address` | `deploy RebalanceConfirmation(CONTROLLER_ADDRESS)` | Deploy bound implementation |

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `D` [Rewards.constructor](CONTRACT_FUNCTIONS.md#zzzrewards) | `controller: address` | `deploy Rewards(ACCESS_CONTROLLER_ADDRESS)` | Deploy exact LP ledger |

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `D` [RewardsCanonical.constructor](CONTRACT_FUNCTIONS.md#zzzrewardscanonical) | `controller: address` | `deploy RewardsCanonical(ACCESS_CONTROLLER_ADDRESS)` | Construct fixed LP codec |

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `D` [RoyaltyCodeData.constructor](CONTRACT_FUNCTIONS.md#zzzroyaltycodedata) | `data: bytes` | `deploy RoyaltyCodeData(SOURCE_BOUND_CREATION_SLICE)` | Construct fixed code data |

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `D` [RoyaltyFactory.constructor](CONTRACT_FUNCTIONS.md#zzzroyaltyfactory) | None | `deploy RoyaltyFactory()` | Deploy bound implementation |

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `D` [RoyaltyRewards.constructor](CONTRACT_FUNCTIONS.md#zzzroyaltyrewards) | `nftController: address` | `deploy RoyaltyRewards(NFT_CONTROLLER_ADDRESS)` | Deploy bound implementation |

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `D` [SeaDropMint.constructor](CONTRACT_FUNCTIONS.md#zzzseadropmint) | `controller: address`<br>`collection: address`<br>`seaDropImplementation: address`<br>`expectedCodeHash: bytes32` | `deploy SeaDropMint(CONTROLLER_ADDRESS, EMPTY_NFT_ADDRESS, VERIFIED_SEADROP_ADDRESS, VERIFIED_SEADROP_RUNTIME_HASH)` | Deploy fixed mint policy |

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `D` [Strategy.constructor](CONTRACT_FUNCTIONS.md#zzzstrategy) | `controller: address`<br>`portfolio: address`<br>`confirmation: address` | `deploy Strategy(CONTROLLER_ADDRESS, PORTFOLIO_ADDRESS, CONFIRMATION_ADDRESS)` | Deploy bound implementation |

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `D` [V4RouteExecutor.constructor](CONTRACT_FUNCTIONS.md#zzzv4routeexecutor) | None | `deploy V4RouteExecutor()` | Deploy bound implementation |

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `D` [V4SpotPriceFeed.constructor](CONTRACT_FUNCTIONS.md#zzzv4spotpricefeed) | `c` [ZZZV4SpotPriceFeed.Config](#input-zzzv4spotpricefeed-config) | `deploy V4SpotPriceFeed(["REFERENCE_CORE_ADDRESS", "REFERENCE_CORE_CODE_HASH", "REFERENCE_STATE_VIEW_ADDRESS", "REFERENCE_STATE_VIEW_CODE_HASH", ["0x0000000000000000000000000000000000000000", "ZZZ_ADDRESS", "REFERENCE_FEE", "REFERENCE_TICK_SPACING", "0x0000000000000000000000000000000000000000"], "REFERENCE_POOL_ID", "ZZZ_ADDRESS", "ZZZ_CODE_HASH", "ETH_USD_FEED_ADDRESS", "ETH_USD_FEED_CODE_HASH", "MAX_ETH_AGE_SECONDS", "MINIMUM_ACTIVE_LIQUIDITY", "REVIEW_HASH"])` | Deploy reviewed spot reader |

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `D` [Vault.constructor](CONTRACT_FUNCTIONS.md#zzzvault) | `controller: address`<br>`nftHomeChain: uint256`<br>`budget: address` | `deploy Vault(CONTROLLER_ADDRESS, NFT_HOME_CHAIN, BUDGET_ADDRESS)` | Deploy bound implementation |

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `D` [VaultCanonical.constructor](CONTRACT_FUNCTIONS.md#zzzvaultcanonical) | `controller: address`<br>`vaultController: address`<br>`chain: uint256` | `deploy VaultCanonical(CONTROLLER_ADDRESS, VAULT_CONTROLLER_ADDRESS, CHAIN)` | Deploy bound implementation |

</details>

### ETH receive hooks

<details>
<summary>No ABI arguments; sender/value authentication still applies</summary>

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `M` [Buyback.receive](CONTRACT_FUNCTIONS.md#zzzbuyback) | `value: wei` (separate) | `send ETH; data=0x; value=SETTLEMENT_WEI wei` | Receive authenticated ETH settlement |

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `M` [FeeController.receive](CONTRACT_FUNCTIONS.md#zzzfeecontroller) | `value: wei` (separate) | `send ETH; data=0x; value=SETTLEMENT_WEI wei` | Receive authenticated ETH settlement |

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `M` [FeesCanonical.receive](CONTRACT_FUNCTIONS.md#zzzfeescanonical) | `value: wei` (separate) | `send ETH; data=0x; value=SETTLEMENT_WEI wei` | Receive authenticated ETH settlement |

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `M` [LPPositionExecutor.receive](CONTRACT_FUNCTIONS.md#zzzlppositionexecutor) | `value: wei` (separate) | `send ETH; data=0x; value=SETTLEMENT_WEI wei` | Receive authenticated ETH settlement |

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `M` [LPRewardConverter.receive](CONTRACT_FUNCTIONS.md#zzzlprewardconverter) | `value: wei` (separate) | `send ETH; data=0x; value=SETTLEMENT_WEI wei` | Receive authenticated ETH settlement |

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `M` [LiquidityManager.receive](CONTRACT_FUNCTIONS.md#zzzliquiditymanager) | `value: wei` (separate) | `send ETH; data=0x; value=SETTLEMENT_WEI wei` | Receive authenticated ETH settlement |

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `M` [Migration.receive](CONTRACT_FUNCTIONS.md#zzzmigration) | `value: wei` (separate) | `send ETH; data=0x; value=SETTLEMENT_WEI wei` | Receive authenticated ETH settlement |

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `M` [Rewards.receive](CONTRACT_FUNCTIONS.md#zzzrewards) | `value: wei` (separate) | `send ETH; data=0x; value=SETTLEMENT_WEI wei` | Receive authenticated ETH settlement |

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `P` [RewardsCanonical.receive](CONTRACT_FUNCTIONS.md#zzzrewardscanonical) | `value: wei` (separate) | `send ETH; data=0x; value=AUTHENTICATED_INCOMING_WEI wei` | Receive ETH without allocation |

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `P` [RoyaltyRewards.receive](CONTRACT_FUNCTIONS.md#zzzroyaltyrewards) | `value: wei` (separate) | `send ETH; data=0x; value=ROYALTY_ETH_WEI wei` | Receive marketplace ETH royalties |

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `M` [V4RouteExecutor.receive](CONTRACT_FUNCTIONS.md#zzzv4routeexecutor) | `value: wei` (separate) | `send ETH; data=0x; value=SETTLEMENT_WEI wei` | Receive authenticated ETH settlement |

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `M` [Vault.receive](CONTRACT_FUNCTIONS.md#zzzvault) | `value: wei` (separate) | `send ETH; data=0x; value=SETTLEMENT_WEI wei` | Receive authenticated ETH settlement |

| Function name | Expected input | Example call inputs | Explanation |
| --- | --- | --- | --- |
| `M` [VaultCanonical.receive](CONTRACT_FUNCTIONS.md#zzzvaultcanonical) | `value: wei` (separate) | `send ETH; data=0x; value=SETTLEMENT_WEI wei` | Receive authenticated ETH settlement |

</details>

<!-- END GENERATED OPERATOR CALLS -->
