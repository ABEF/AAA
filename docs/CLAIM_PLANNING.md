# Gas-aware unsigned claim planning

## Review a V12 wallet

Use the [V12 browser profile](FRONTEND_API.md#v12-browser-profile) with mint3,
canonical V12, accounting7, royalty reporting5, policy2 and the reviewed
`--transaction-config`. Use the deployment and transaction configuration
hashes from independent review. This page cannot sign or send.

1. Choose **Preview claim all**. Start from the displayed page and wrap
   once through the owner's NFTs. Each press reads at most eight additional
   cards at the original block. One entry identifies an NFT, currency address
   and LP or royalty ledger. Only positive, open claims qualify. An exited NFT
   can retain claims. Dormant NFTs and unopened royalties do not contribute.
2. Sum raw units by currency address across both ledgers and all discovered
   NFTs. Compare `raw total × USD price in 18 decimals` with
   `10^token decimals × 10^18` before display rounding. Exactly $1 qualifies.
   For example, $0.35 LP and $0.65 royalties in ETH qualify together. Two
   different $0.60 tokens stay separate. A confirmed subtotal can release
   earlier entries as soon as it reaches the threshold. Incomplete scans or
   failed reads can leave a lower bound. Keep checking before treating it as
   a final total. The threshold is per currency across the wallet, so an
   individual batch can still be worth less than $1.
3. **Include balances under $1** or **Include tokens without a USD price**
   restarts discovery. Both start off. An unreadable balance remains unknown
   even with both enabled. Individual actions remain available. No receipt is
   forfeited, converted or moved by these preferences. Compare the simulated
   amounts and maximum network cost. Unpriced amounts have no assumed USD value.
4. Send at most 32 entries for up to ten simulation trials. Over-budget
   selections shrink. A mixed-currency execution refusal can trigger a
   native-only or same-token probe. A single opaque failure gives other
   currencies priority. The planner preserves original indices and never
   infers a bad currency from an opaque error. Failed RPC or proof checks
   stop the review. Only the revalidated selection is a draft.
5. Check every included and deferred entry. Verify both hashes per selected
   NFT when the planner uses a newer block. The earlier of the 60-second
   draft and 120-second wallet deadlines applies. **Review next group**
   replaces the preview and never queues a payment. Refresh after expiry,
   transfer, balance change or settlement. Use a fresh preview or the
   individual card for skipped claims. A reverting batch pays nobody.

### Resume after an interruption

Keep a separate row for each NFT ID, contract address and ledger. Re-read
the current owner and both balances before resuming. A price change can
move a currency across the display threshold. Use fresh quotes for the
whole selection. The underlying units owed do not change with the quote.
After a refresh or a change to either inclusion option, begin a new scan.
Never carry a prior cursor or subtract amounts merely previewed. Unknown
balances still need a working read. Missing USD prices cannot support a
net USD estimate. If a separate wallet sent a claim, reconcile its hash
and confirmed balances before another review.

The [six-plan replay](../TODO.md#browser-and-payment-recovery) compared
72 separate rights on retained responses. Its final preview is unsigned.

During a collective exit, [check principal and reward state independently](HOLDER_COLLECTIVE_EXIT.md#rewards-while-principal-distribution-continues).
A paid principal flag does not close the NFT's reward books. After a
transfer or token refusal, resume from a fresh owner and currency scan.
The RC1 exercise used direct ClaimRouter calls, including a deliberate
source-ZZZ recovery. It does not change the website's default selection.

### Two holders and an interrupted selection

The [RC1 exercise](../rehearsal/popl-offline/rc_claim_flow.py) joined the
JavaScript selection and review modules to Python planning, projected
Anvil calls and the offline receipt check. With the default filters the
first NFT's selection was empty. Including both small and unpriced rows
exposed the funded entries. No entitlement was forfeited.

A currency failed after review. Another review lost its owner after a
transfer. Both calls rolled back. The previous owner was refused and 35
unpaid entries followed the NFT. Across both holders, four batches of 32
and a final six paid all 134 entries exactly once. Peak padded estimate
was 7,290,057 gas out of 12M. Re-estimate each actual wallet envelope.

The first long attempt reached the local request ceiling after six reviews.
A fresh process matched all twelve retained drafts and receipt files and
checked the remaining six entries. The rehearsal replays private simulated
effects only. Never replay a real signed transaction to recover its state.
Use the [operator steps](OPERATOR_MANUAL.md#recover-a-partial-claim-all-selection)
and [scoped results](../evidence/popl-offline-20261231/VAULT_RC_WALLET_AND_RESTART.json).
A [second exercise](../evidence/popl-offline-20261231/VAULT_RC_SERVICE_CONTINUITY.json)
completed the same journey in one isolated process. The [fixture](../rehearsal/popl-offline/rc_claim_single.py)
grouped 6,835 static getter results into 61 existing helper calls, with
481 direct comparisons. Total local calls were 10,616 of 13,000. All
seven drafts and seven simulated receipts matched the retained files.
Both failures paid zero. The first six summaries in the earlier run came
from retained drafts. This time each plan was freshly computed.
Live wallet, inclusion and provider capacity remain open.

### Rehearse claims and recovery together

Use the prerequisites below and the [complete assembly](DEPLOYMENT_PREPARATION.md#fixed-artwork-release-candidate).
Keep the original private guarded fixtures, including the reviewed
`cache-lifecycle-timing-1/private-merged.json`. Set `$capsule` to the new
assembled directory, `$lab` to a new empty private directory, `$anvil` and
`$solc` to the pinned lab executables. Use the private Q03 and population
paths in place of the examples. Stop after any nonzero exit. These checks
use local calls only and write new files. Never point them at running services.

~~~powershell
$tools = "rehearsal/popl-integration"
$seed = @("--cache", "cache-q03-fullgraph-20261203", "--population", "cache-guard-graph-population-004")
$end = "$lab/years/private-end.json"
python -I -B "$tools/years.py" @seed --anvil $anvil --output "$lab/years"
python -I -B rehearsal/v12-cohorts/ledger.py @seed --year-three --reopened $end --output "$lab/ledger.json"
python -I -B "$tools/joined.py" $capsule $end $solc @seed --anvil $anvil --output "$lab/priced"
python -I -B "$tools/joined.py" $capsule $end $solc @seed --anvil $anvil --remaining "$lab/priced" --output "$lab/unpriced"
node "$tools/chrome.cjs" $capsule "$lab/priced" "$lab/browser-priced.json"
node "$tools/chrome.cjs" $capsule "$lab/unpriced" "$lab/browser-unpriced.json"
python -I -B "$tools/restore.py" $capsule "$lab/history"
~~~

The [timeline](../evidence/popl-integration-20261218/YEARS.json) advances
empty local blocks and carries forward exact simulated state changes. Delays
between observations represent elapsed time. They do not prove continuous
availability. The [claim check](../evidence/popl-integration-20261218/CLAIMS.json)
uses two NFTs on this graph. The first mixed transfer refusal gives no
diagnosis of an individual row. Three ETH entries survive revalidation.
After the external currency recovers, eight entries clear with small balances
enabled. The follow-up reconstructs only that exact private prefix and checks
remaining rights before opting into 61 unpriced rows. A stricter **lab-only**
fee budget of 0.0038 ETH splits those rows into 16, 16, 15 and 14. Do not copy
this budget or the synthetic prices into production. Every fresh preview
still requires the usual 20% padding inside 12M gas. Chrome replays the
captured planner replies through the review modules with intercepted requests.

The [recovery check](../evidence/popl-integration-20261218/RESTORE.json)
creates a separate synthetic SQLite history, catalogue and checkpoint, then
compares source and restored data through block 99. Only the independently
verified path-bound identities differ. Compare the full 86,400-second and
lifetime amounts. The optional `--retained` path is restricted to the original
reviewed backup for reproducing the comparison. Fresh runs omit it. Keep
private captures out of Git. These checks grant no approval for live chain
data, RPC performance, wallet signing or operating a keeper.

### Check contract wallet outcomes

For a contract owner, simulate through the exact wallet and inspect its execution
result and inner router logs. A wallet can consume a nonce and emit a successful
outer receipt after the router reverts. Resolve that wallet operation before
rebuilding the selection. Match every paid NFT, ledger, currency, amount and
recipient, then reread balances and ownership on a confirmed block. A repeated
zero payout does not prove which transaction settled the original review.

The [32-entry rehearsal](../evidence/popl-integrity-20261230/WALLET_CLAIM.json)
used eight NFTs, two positions and 1,000 active NFTs overall. A rejecting ETH
receiver, ownership change during callback and failing token each preserved
the selected rights. With the token still failing, 24 other entries could settle.
After transferring one NFT, the stale eight-entry selection failed. On recovery
the remaining currency paid seven entries to the old wallet and one to the new
owner. This proves neither a specific wallet implementation nor its outer gas
budget. Keep the normal limits, isolate failing entries and review again after
each confirmed outcome. Never redirect a payout to a signer of the wallet.

The [RC1 contract owner check](../evidence/popl-offline-20261231/VAULT_RC_CUTOVER.json)
used a separate 1,000-active fixture. A four-entry selection rolled back
on insufficient callback gas for either native payment or a mid-call
ownership change. A successful 32-entry call settled two LP and 30 royalty
entries. A repeat of the first four paid zero. On a separate branch, two
token entries settled before transfer and only the new owner could collect
the remaining native payments. These were bounded call frames. Obtain a
new estimate through the actual wallet and preserve the claim planner's
padding and limits. [Principal distribution](OPERATOR_MANUAL.md#resolve-a-deferred-contract-payment)
has a different gas policy and retry procedure.

### Compare a saved claim with its receipt

The [offline checker](OPERATOR_MANUAL.md#verify-claims-from-a-contract-wallet)
covers one direct owner-to-router CALL inside the reviewed transaction.
Keep the exact saved `next_batch` draft object (at most 1 MiB) and independently
pin its bytes. Preserve the original transaction hash. Verify the provider,
canonical block, finality, current ownership, contract identities and full
receipt and trace provenance independently. Use a private JSON capture of at
most 2 MiB with exactly these top-level fields.

| Field | Required value |
| --- | --- |
| `schema`, `chain_id` | Integers 1 and 4663 |
| `draft_sha256` | SHA-256 of the saved draft bytes, lowercase hex without a prefix |
| `transaction_hash`, `block_hash` | Original transaction and confirmed block hashes |
| `owner`, `router`, `rewards`, `royalties` | Reviewed execution owner, ClaimRouter, LP and royalty ledger addresses |
| `receipt` | Complete receipt with status, transaction and block identifiers, height, transaction index and ordered logs, at most 1,024. Keep log indexes, addresses, topics, data, removed flags and transaction and block fields. |
| `router_call` | Actual frame from the same transaction with `type`, `from`, `to`, `input`, `value`, `output` and any error or revert reason. Use null for a missing frame. |

Use canonical lowercase RPC hex quantities. Never reconstruct call output
from the preview. Check every ordered `Claimed` event and the final router
`BatchClaimed` event. Extra claims or ambiguous frames require manual review.
Compare actual transfers and balances, including ETH returned by the receiving
wallet. These checks cannot authenticate user-supplied evidence.

In the [RC1 contract-wallet rehearsal](../evidence/popl-offline-20261231/VAULT_RC_ALERTS_AND_PAYOUTS.json),
a failing last currency rolled back 31 transfers while the wrapper reported
success. After confirming zero payment, a 31-entry healthy batch and one
recovered claim settled separately. Another selection of 32 exceeded the 12M
cap. Two freshly estimated batches of 16 fit with 20% padding. Group sizes
depend on the selection and wrapper. Simulate the real envelope each time.
After resolving the original attempt, refresh ownership and restart Claim all
from current balances. Check small and unpriced balances separately when
filters are enabled. A preview cursor records no payment.

### Reproduce the isolated V12 checks

Use a private working directory for new output paths. From the contract
root use Python 3.11+, Node 24, Playwright, `POPL_CHROME` pointing to Chrome,
the [matching website checkout](DEPLOYMENT_PREPARATION.md#fixed-artwork-release-candidate),
the original private V12 browser capture directory and the prior
[unsigned fixture](FRONTEND_API.md#reproduce-the-isolated-browser-check).
The payment check requires the guarded population, Q03 cache, pinned
Anvil 1.4.4 and the Windows solc 0.8.37 digest in `payments.py`. That
compiler builds only the two external transfer models.

~~~powershell
python -I -B rehearsal/v12-claims-delivery/plans.py "$newPlans"
if ($LASTEXITCODE) { throw "Plan generation refused" }
node rehearsal/v12-claims-delivery/claim-ui.mjs "$website" "$originalCapture" "$newPlans" "$newResult"
if ($LASTEXITCODE) { throw "Claim review refused" }
node rehearsal/v12-claims-delivery/individual.mjs "$website" "$originalCapture" "$pinnedDrafts" "$newSingle"
if ($LASTEXITCODE) { throw "Single review refused" }
python -I -B rehearsal/v12-claims-delivery/payments.py --compiler "$labSolc" --anvil "$anvil" --population "$population" --cache "$cache" --output "$newPayments"
if ($LASTEXITCODE) { throw "Payment rehearsal refused" }
~~~

The [planner check](../evidence/popl-release-20261218/CLAIMS.json)
models RPC outcomes against the actual planner and intercepts browser
traffic. The [individual check](../evidence/popl-release-20261218/INDIVIDUAL.json)
covers single-entry reviews and dormant-only discovery across 1,000 IDs.
The [payment check](../evidence/v12-claims-delivery-20261218/PAYMENTS.json)
uses call overlays on the isolated graph. Keep real currency admission,
live provider timing, wallet confirmation and settlement review separate.

## Earlier accounting and gas evidence

The current 1,000-active-NFT bitmap fixture qualified five requests through the
normal local HTTP worker. A funded 32-entry selection of native LP and ETH/ERC20
royalties fit at 6,494,308 gas with full 20% padding. After its confirmed payout,
all 32 entries read zero. Separate controls verified that a healthy claim paid
during a currency fault, the fault stayed visible, and the new owner received the
transferred NFT's attached LP rewards. The recovered currency's exact remaining
amount was verified in a fresh draft. Qualify actual provider capacity and fees
separately. [Current workload and limits](https://github.com/ABEF/AAA/blob/ed636580b72875d9f69d8d3cf1ec5d71b553fc2e/reports/CURRENT_REVIEW.md#q03-mixed-claim-planning-and-settlement).

[Current full-normal evidence](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/full-claim-admission-20261120/REVIEW.md)
uses the normal Projection with real F6 Access/Registry and all26 API pins.
A32-entry late-currency failure exhausted1,024 calls after healthy prefixes.
Planning now stops at its FIRST successful prefix, then performs the same full
fresh final preparation. This can produce smaller batches/more transactions;
optimal packing is not promised. Every remaining selection stays explicit.
Current16 claims pay under12M/full20% using885 reads; remaining review uses653.
The previous1,000-NFT fixture/admission seam retains its original scope.

[Current maximum-state evidence](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/lp-claims-maximum-20261120/REVIEW.md)
adds cold actual F6 claims and planner checks, with an explicit full deployment-
admission seam. Eight unsettled LP-ETH entries fit12M/full20%;16 require13,656,959
padded and refuse. Eight converted-direct ETH entries need1,479,617 padded in the
tested state. Entry count is never gas approval. The new planner proof cache
reuses successful runtime verification only within the exact same canonical
request/block/target/pin; all mutable and final checks remain fresh.

The [current1000-NFT claim stress](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/launch-workload-20261117/claims/REVIEW.md) includes16 ERC20 royalty currencies plus ETH and four LP accounts. A19-entry pending mixed selection and32 LP entries refuse12M atomically; smaller selected batches preserve exact payments and failed-currency recovery. Stored19-entry body success is not a universal count or RPC/fee approval. Keep the planner's fresh exact simulation and existing limits; later same-test recovery chunks are functional evidence, not independent cold transaction estimates.

**Mint-profile boundary:** backend source implements explicit opt-in
`mint_integration_version:2` on accounting7 for V10 reads and owned reward claims.
Omitted/default1 on accounting7 retains V9; source9/schema16 website configuration
remains its exact prior profile. [SeaDrop mint2/schema17/V10](OPENSEA_MINT.md)
requires separately reviewed deployment/configuration and operating acceptance.
No service, checkpoint, journal, served site or signer is automatically adopted,
upgraded or relabeled.


The optional `POST /v1/claims/plan` endpoint prepares **one next claim batch**
within the existing gas and network-fee limits. It never signs, broadcasts,
queues later transactions or changes a ledger. The existing
`/v1/transactions/prepare` retains historical/default1 direct mint and claim
behavior. Explicit mint integration2 supports V10 owned claims here but rejects
direct mint preparation with "Use OpenSea" before RPC/simulation. Public signing
remains disabled; the shared browser signer remains Anvil-only.
Accounting7 admission authenticates exact LP1 and the fixed Rewards canonical
companion, with V9 under omitted/default1 or V10 under explicit2. The latter
also verifies independently pinned `seadrop_mint`/`seadrop` runtime and fixed
NFT/helper/controller/implementation bindings at the same canonical block;
mutable sale prices, phases and proof eligibility never gate existing claims. LP funded claims are exact whole units in
ETH or fixed ZZZ; original royalty currencies remain separate. Historical policy1 keeps schema1; optional policy2 returns schema2 with the same explicit claim selection; no historical6 runtime is relabeled.

The exact-host cold32-entry rehearsal consumed31,085,813raw execution gas,
above the unchanged12M service budget. It used16NFTs across four buckets and
both LP currencies in a1,000-minted/900-active fixture; this is NOT an approved
32-entry operating batch or target-chain fee measurement. Let the planner test
smaller prefixes, publish only a fresh successful draft and replan the remainder
after confirmation. A direct single-currency cold claim measured1,259,505raw gas
in its explicit fixture. Neither measurement fixes the size of future batches;
see [source/gas evidence](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/exact-lp-integration-20261106/VERIFICATION.md).

The same controlled cold fixture's8entries (four NFTs/all four buckets) measured
8,819,431raw gas. It fits that test's12M budget, but is not universal8-entry
approval: recipient/token behavior, tree state, other currencies and transaction
overhead differ. The ordinary exact final simulation/estimate remains mandatory.

This is a local source feature, not a deployed endpoint or target-chain gas
qualification. Enabling it on an operating service requires a separate reviewed
rollout. The default read API remains GET-only. The existing reviewed
`--transaction-config` opt-in enables unsigned preparation and this planning
method through the same isolated workers and preparation admission limits.
The checked-in Nginx template has an exact POST-only allowlist entry for this
path on the existing8787 backend. No operating proxy was changed or reloaded;
actual ingress qualification is still required.

## Request

Use the same explicit claim selection as ordinary preparation. No wallet-wide
discovery, arbitrary contract call, recipient, gas override or RPC URL is accepted.
Replace the owner and token ID in this template with confirmed values first:

```json
{
  "action": "claim",
  "wallet": "0xREPLACE_WITH_CURRENT_OWNER",
  "claims": [
    {
      "token_id": "REPLACE_WITH_DECIMAL_TOKEN_ID",
      "asset": "0x0000000000000000000000000000000000000000",
      "royalty": true
    }
  ]
}
```

| Field | Meaning |
| --- | --- |
| `wallet` | Current owner of the claims to execute. An approved NFT operator is not the claim owner. |
| `claims` | One to32 distinct `(token_id, asset, royalty)` entries, in the preferred order. |
| `token_id` | Canonical decimal string; JSON numbers can lose precision. |
| `asset` | Exact admitted currency address; zero means native ETH. |
| `royalty` | `true` for the royalty ledger; `false` for the LP rewards ledger. |

Royalties retain their original currencies. LP conversion is a separate
operation: this endpoint does not swap tokens, unwrap assets or invent an ETH
equivalent. Amounts for different assets are never added together. Neither a
price feed nor a liquidity valuation is needed merely to plan funded claims.

## Result and continuation

The result has `kind: "unsigned_claim_plan"` (schema1 for historical policy1, schema2 for explicitly reviewed policy2) and contains:

| Field | Use |
| --- | --- |
| `next_batch` | One ordinary `unsigned_transaction_draft`, or `null`. Only this object contains reviewed transaction calldata and gas/fee details. |
| `entries` | Every original selection, its index, identity, status, reason and observed raw amount when available. Missing amounts stay `null`. |
| `remaining_claims` | Every selection outside the next batch that still needs assessment/action, including blocked or unavailable entries. Zero-balance entries are identified in `entries` rather than silently discarded. |
| `planning` | Trial count, exact selection indices, result categories, actual effective gas cap and bounded-work policy. It does not guarantee the mathematically largest possible batch. |
| `provenance` | Confirmed block/hash/time, reviewed configuration identities and explicit accounting/custody/royalty profile; opt-in2 additionally states mint_integration_version2. |
| `expires_at` | Client review expiry. It is not an on-chain deadline added to the claim router. |

| Entry status | Meaning |
| --- | --- |
| `in_next_batch` | Included in the freshly prepared, simulated next draft. Review its `claim_operations` and `network_gas`. |
| `zero` | The confirmed claimable read returned zero. This is not a promise that future receipts will remain zero. |
| `blocked` | A verified condition prevents this selection, such as another owner, no mint ordinal, an unadmitted ledger currency, unopened royalty window, or an individually unfillable reviewed execution budget. |
| `unavailable` | Currency verification, a claim view or an individual execution could not be established. An opaque execution refusal is **not** a diagnosis of a bad token. |
| `unassessed` | Outside the next batch, or the fixed planning-attempt limit was reached. Replan it; it is not assumed successful, zero or unsafe. |

Submit nothing automatically. If the owner chooses to proceed, the wallet must
perform its existing account/network/deployment/expiry, latest simulation and gas
checks before signing **only `next_batch`**. After its transaction is confirmed,
request a new plan for the remaining selection against new confirmed state. Do
not pre-sign later batches or reuse an old plan as a continuation token. If a
wallet already submitted a transaction, recover that saved hash before starting
another action. The planner does not manage pending nonces or resend transactions.

## How batching works

All planning reads and EVM trials use one confirmed canonical block. The planner
checks deployment/lifecycle, complete admitted-currency identity and selected
NFT ownership, then reads the selected funded balances. It tries an ordered
batch and, when necessary, smaller subsets in original order. Known gas/fee/balance limits can
require a smaller batch. An opaque execution refusal can also lead to bounded
smaller probes, while its cause remains unclassified.

Before publication, the selected batch is prepared again through the **existing
transaction preparer**, with fresh same-snapshot ownership, claimable amounts,
lifecycle, exact calldata simulation, estimate, gas price and wallet balance.
Final canonicality and freshness checks must pass. A previously good trial is
not published if final verification fails.

Recognized transport, rate-limit, missing-block, parameter or internal-provider
failures invalidate the plan with no draft. Optional metadata failures cannot
hide a detectable global RPC failure. Only sanitized execution refusals may be
probed; malformed return values or gas quantities are rejected. Successful smaller
simulation proves that selected batch, not the reason a larger batch failed.

Successful identity/admission metadata may be reused **only within this request
at the same block hash**. This includes the exact LP capability and typed
canonical-module parent links and optional `EXECUTION_PRICE_VERSION()` /
`executionStrategy()` bindings, not tree balances or claimable components. Some
of those settings are configurable across blocks.
Owners, claimable/wallet balances, lifecycle, simulations, estimates, fee prices,
heads and canonicality checks are not cached. No cache is retained across users,
requests or blocks.

The [11November follow-up](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/daily-reconciliation-audit-20261111/backend/REVIEW.md)
adds only those two immutable selectors to the existing request-local allowlist.
One measured fresh-profile selection/trial/final composition drops their reads
from18 to6 while preserving the same18-unit payout. Live scope, source revision,
prices, ownership and balances are never cached; healthy claims need no live
Oracle reads. This is a bounded-RPC improvement,
not operating latency or gas qualification.

## Strict bounds and errors

- At most32 selected operations and10 planning trials, plus one final preparation.
- Policy1 retains12M. Explicit [policy2](FRONTEND_TRANSACTIONS.md#reviewed-gas-policy2-operator-configuration) uses the lesser of the reviewed operator cap and authenticated confirmed-block gas limit, with full20% estimate headroom. Changed same-hash block policy aborts the entire plan. No automatic widening, client override or change to fee/balance/work budgets.
- Confirmed snapshots must meet the existing preparation freshness limit of at
  most120seconds; reviews last at most60seconds and never outlive that snapshot.
- Nested work shares the ordinary25-second request budget,1024logical RPC calls
  and2048HTTP posts. Existing isolated-worker supervision remains30seconds.
- Existing HTTP host/framing checks,16KiB body limit, duplicate-key rejection,
  bounded JSON nesting, no-store responses and preparation rate/concurrency limits
  apply to the new endpoint too.

Malformed selections return the existing sanitized400 input error. A service,
provider, canonicality or final-review failure returns503
`claim_planning_unavailable`, with no transaction draft. The absence of a draft is
not a token balance of zero and does not authorize a broader financial limit.
Large or faulted currency populations can exhaust these bounds; they require
smaller explicit selections and actual provider/gas qualification, not guessed
readiness or an increased running-service limit.

Source files: [planner](../frontend_api/claim_planner.py),
[transaction preparer](../frontend_api/transactions.py),
[HTTP adapter](../frontend_api/server.py) and [workers](../frontend_api/worker.py).
Tests cover synthetic exact adapters and the real loopback HTTP/worker dispatch;
they do not qualify deployed services, arbitrary tokens, target-chain capacity,
public signing or independent security review.
