# Confirmed frontend read API

The historical [compact wallet pages](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/compact-wallet-20261121/REVIEW.md)
reduced the separate-route190-read shape to64 core reads for1,000 NFTs/three
currencies. Optional `wallet_read_batch: 1` now separates16-ID ownership/summary
pages from four-currency whole-wallet earnings pages. With1,000 NFTs and66
currency descriptors, the data-page shape falls from63x17=1,071 to63+17=80;
protocol, final proofs and card requests are additional. Existing accounting,
limits and canonical checks remain. This count is not actual host/provider,
freshness, full F6/V10 or maximum-lineage qualification. Legacy routes retain
their original refusal boundaries.

The local [mint2/V10 website consumer](SOURCE10_WEBSITE_PROFILE.md) now implements explicit
website schema5/source10 over accounting7, with33 browser runtime pins and
unsigned holdings, contribution and claim/history reviews. Source9/schema4/V9
retains its original profile and evidence. Direct mint preparation is disabled
for mint2; OpenSea eligibility is unverified. Both public configurations stay
null, source10 never constructs the unchanged shared signer (even on Anvil),
and served current3 poplint/popldemo, services, journals and existing Anvil8902
are unchanged. [Verification](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/v10-website-20261109/REVIEW.md) is synthetic backend/browser compatibility,
not actual market/provider/VRF/OpenSea/wallet/hosting or independent acceptance.


## Fixed artwork V12

Use [the operator procedure](OPERATOR_MANUAL.md#prepare-a-v12-backend).
The following fragment supplements a complete private read configuration.
It cannot configure a deployment by itself.

~~~json
{
  "schema": 2,
  "accounting_version": 7,
  "custody_version": 5,
  "fee_intake_version": 1,
  "execution_price_version": 1,
  "mint_integration_version": 3,
  "mint_artwork_profile": 3,
  "protocol_policy_version": 2,
  "canonical_schema": 12,
  "royalty_reporting": {"schema": 5, "converter": null}
}
~~~

### Provider acceptance for V12

The [RPC screen](OPERATOR_MANUAL.md#screen-a-robinhood-wallet-provider)
checks selected wire behavior before a full trial. The [measured V12
requests](../TODO.md#https-wallet-qualification)
use six static helpers per full POST and two private lanes. Verify provider
support for the paired headers and simultaneous helper groups plus the
actual getter costs. Include confirmed block age, client admission, CPU,
ingress, RPC burst limits and final proofs in the actual
120-second limit. Eight paired cards reduce four 66-currency views from
140 to 108 successful GETs. With burst 12 and one read per second that
means at least 96 seconds to admit the last successful GET, even before
extra traffic or service time. Two active requests per client still apply.
A queue can push total elapsed time past 120 seconds. Record time before
the first admitted read separately from each snapshot's own deadline.
Preserve existing admission limits and start each view with its own
confirmed anchor. Never carry partial data into another snapshot.

### Wallet consistency and failure handling

Pin wallet pages, collection pages, cards and earnings to the selected
block. A conflicting header at the same height invalidates the view.
An invalid ID, wallet, fixed snapshot or misaligned page now has a distinct
HTTP 400 reason. Correct the input before retrying. On chain disagreement,
interruption beyond the retry budget or expiry, discard the view and
reconcile ownership at a new confirmed anchor.

[Two local branches](../evidence/popl-return-20261230/INDEX.json) shared
block 51. A failed ancestry read retained the old index through 55. After
proof, a log outage left 52 as the next block. Reopening the writer recovered
the replacement through 55. A request at the orphaned hash failed. Browser
refresh discarded inconsistent and unavailable replies. This check uses
intercepted GETs and local captures. Already rendered tabs need a refresh
or expiry to retire a view. [Recovery procedure](OPERATOR_MANUAL.md#recover-a-wallet-after-the-chain-replaces-recent-blocks).

V12 summaries read the royalty opening policy at the same hash. A locked
royalty ledger can coexist with claimable LP fees. A positive locked
royalty balance contradicts the contract. An unreadable opening gate or
claim balance makes the combined native total unavailable. The reader
still checks the other getter and remaining holdings. Card proofs enforce
weighted ticket bounds while allowing raw and effective counts to differ
at opening. Check earned amounts separately from current balances.

The transport profile accepts at most 120 seconds of configured age.
The supervisor checks the earlier applicable block or draft expiry and
its own 30-second limit through cleanup and logging. An `ok` worker log
describes the outcome before its own flush. The API can still reject
the response if that flush crosses a deadline.

### Grouped V12 wallet reads

A new opt-in transport groups independent calls on the read-only listener.
See the [qualification procedure](OPERATOR_MANUAL.md#qualify-v12-wallet-reads-on-ubuntu).
There is no new HTTP route. Build the fresh original V12 configuration with
integer `wallet_read_batch`, `wallet_summary_batch` and `wallet_rpc_batch`
all set to `1`. Omission of the last flag preserves scalar transport. The
grouped worker requires `--reuse-checkpoint-admission` and a new reviewed
checkpoint2. Builders and injected fixtures stay scalar. Preparation belongs
on a separate listener without this opt-in. The [Entry-only policy](OPERATOR_MANUAL.md#group-activation-and-growth-reads)
can group fixed-block reads for unsigned activation and growth independently.
It changes the activation configuration digest, retains the separate preview
projection and never enables checkpoint admission or a public batch endpoint.

Within one canonical request, groups of 1–16 static reads cover asset
enumeration, code and verified decimals, royalty cohort counters, cursors,
pending amounts, eligibility and NFT claims. The worker first requests one
chain ID per row at the same endpoint. It sends the data group only after
every chain response matches. Each row still consumes a call and each
physical POST uses the shared budget. HTTP reads retain the 8 MiB transport
bound. A group over 1 MiB fails before JSON parsing. The reader matches
[JSON-RPC responses by ID](https://www.jsonrpc.org/specification#batch)
and requires a single [canonical block hash](https://eips.ethereum.org/EIPS/eip-1898).
Fresh anchor pairs require the final transport option below. With only these
three options, fixed constructor calls also stay separate.

Set the additional integer `wallet_proof_batch: 1` only with the three
options above enabled. This groups the pinned runtimes first, then the
identity and seal checks. Only after seal verification can the fixed
one-word binding and lifecycle reads run. Each comparison remains in
the original decoder. Independent static helpers use up to three NFT
IDs per call and up to six calls at one block per group. The request
and response each fit a 64 KiB limit for helper groups. Each helper
still has its own 24M field. Every response must match its ID, pinned
program, chain, argument hash, length, order and getter status before
the entire selection can enter the request cache. An outer error
rejects the selection. A failed inner getter stays unavailable.
Changing sources or flags requires [new checkpoint admission](EARNINGS_CHECKPOINTS.md#v12-checkpoint-and-restore).
No combined gas allowance or implicit permission for other programs
is introduced.

The optional integer `wallet_royalty_batch: 1` requires all four flags
above. It uses [one pinned constructor](../frontend_api/read_batch/WalletRoyaltyBatch.sol)
on private V12 workers for two or more royalty currencies. Mode 0 reads
the list in contract order, including native ETH first. Mode 1 reads
allocation cursor, recorded eligible count and weight. Mode 2 substitutes
the opening-aware count for card eligibility. These are distinct cache
keys. Both modes use the validated list. Only the ledger is called,
with 50,000 gas per getter and 24M total. The maximum is 65 currencies,
195 exact one-word rows, returned in 6,368 bytes including the header.

The [reader](../frontend_api/royalty_batch.py) verifies the program,
chain, argument digest and exact reply size and count. A revert, invalid
width or conflict fails the selection before partial data can enter the
cache. Ordinary readers still check the decoded inventory and reconcile
each NFT. Currency code, decimals, pending amounts, eligibility and
claimable queries keep their existing paths. A single currency uses
the prior grouped transport. No alternate call is tried on failure.
API responses and the website configuration are unchanged.

The optional integer `wallet_binding_batch: 1` requires all five flags
above. On a private admitted V12 worker it first checks all 26 role code
pins, deployment identity and seal. Then [the binding reader](../frontend_api/binding_batch.py)
executes a fixed [constructor](../frontend_api/read_batch/WalletBindingBatch.sol)
at the same canonical hash. It replaces 105 wire calls with one while
charging 105 logical reads. All 23 targets, the packed plan of 95 getters,
nine module lookups and one handoff lookup, and all 105 result words must
match the ordinary verification path. It checks chain and arguments before
caching any result. Each STATICCALL has 50,000 gas and must return exactly
one word. Total call gas stays 24M. A partial plan, revert or bad result
stops verification.

This option also groups independent inputs to protocol controls, asset
counts, active custody and portfolio checks, NFT cards, earnings replay,
pending royalties and required opening balances. Runtime pins still
precede emitter calls. Both physical LP positions and all raw liabilities
retain their original comparisons. The protocol route can reuse identical
reads within its own canonical request. There is no chain-ID reuse between
groups or financial reuse between requests.

Missing, duplicate, foreign or malformed reply envelopes and wrong chains
fail the grouped read. A per-row error remains unavailable for that exact
getter. A missing currency contract cannot trigger a decimals query. Strict
earnings still require every relevant proof. Transport interruptions can
retry the entire group within existing attempt and request limits. No
fallback to scalar reads, a newer block or zero amounts after group failure.

#### Connection reuse and paired V12 reads

The optional integer `wallet_transport_batch: 1` requires all six
preceding flags. Only the private read worker for original V12 uses it.
Each request owns a [direct HTTP/1.1 session](../frontend_api/wallet_http.py).
HTTPS verifies certificates and hostnames. HTTP is for loopback only.
No proxy inheritance, user information in URLs, redirects or compression.
The reader accepts a single bounded Content-Length or plain chunked framing
without extensions or trailers. Treat incompatible framing as a refusal.
The 8 MiB outer, 1 MiB group and 64 KiB helper bounds remain.

For a single endpoint, [the worker](../frontend_api/wallet_transport.py)
overlaps two independent groups of up to 16 reads within one verification
stage at the same block hash. A group never skips its chain checks. Both
preflights must pass before either data POST. The sibling has a separate
socket and request IDs. Both share the original budget and expiry clocks.
Only the caller can publish results, in order, after all groups validate.
A new socket must first carry chain checks, including after a successful
reply with `Connection: close`. A retry repeats the failed group's chain
checks. A failed stage cannot
publish partial data. Multiple URLs retain serial failover.

For a single endpoint, the [account reader](../frontend_api/read_batch.py)
packs two ordered selections of up to nine IDs into six existing static
helpers, each with at most three IDs. Two six-call groups can overlap.
The reader checks both sets of IDs, argument hashes, chain, reply widths
and getter statuses before it exposes the first selection. It then
authenticates and releases one selection at a time under the same budget.
Small tails and already captured accounts keep their missing-only planner.
No helper bytecode, call gas, currency page size or claim arithmetic changes.

For admitted transport workers, deployment and view headers are requested
as a fresh pair after each opening or closing depth check. Both exact
heights are verified even when equal. No header is cached. The independent
head, chain and final freshness checks remain. Block-hash financial reads
stay separate from these numbered headers. The fixed LP asset slots are
read with admission. Balance and allocation-tree replies have exact ABI
widths. Only after the manager reports a valid secondary inventory does
the reader group the required position reads. The ordinary decoder still
checks both positions, including a live residual when its mode is disabled.

The child joins its worker and closes its connections at request end.
There is no cross-request socket or result reuse. This option changes
neither website routes nor responses. [Setup and recovery](OPERATOR_MANUAL.md#qualify-v12-wallet-reads-on-ubuntu).

### V12 deployment identity

Both V12 builds use the same schema. The gross-debt correction changes
`liquidity` and `lp_position_executor` together. Before attaching databases,
check the [guarded projection and unsigned keeper](OPERATOR_MANUAL.md#match-guarded-v12-consumers)
against the same graph, ZZZ address, decimals and runtime. Keep the financial
reader's sealed-state checks and live code verification. Never substitute
this offline result for a new history checkpoint, approved runtime catalogue
or provider trial.

Use all 26 distinct reviewed roles including `seadrop` and `seadrop_mint`.
The API verifies helper1, LP routing3, the Policy2 controller,
`MINT_ARTWORK_PROFILE() == 3` and the following two separate identities.

| Confirmed getter | Expected bytes32 |
| --- | --- |
| Handoff `SCHEMA()` | `0x61728f911777740a684212aa54db48e62f571653c44f7dd18cdf5b550d780e81` |
| NFT `artworkOrderHash()` | `0x971234fbc413a456b1c55820f805b7e4026206930c37c8bc7ef10a89353f3646` |

Use the same block, configuration and profile across pages. V12 provenance
identifies mint integration, artwork profile, policy, canonical schema and
artwork order. Ownership pages establish inventory. A card also checks the
one-based ordinal, minted supply and original ID derived from Ethereum Keccak
of ABI-encoded origin chain, origin Vault and ordinal. All four stored traits
must agree with the committed row. The three-field display format is retained.
Compact financial summaries check the ID and expected activation weight
without fetching four display getters for every NFT.

`/v1/mint-readiness` reports `assignment: fixed_at_mint` and
`last_verified_ordinal` (null before the first mint). It checks the last
assignment, supply and sale controls. It cannot certify every assignment or
a wallet's access to OpenSea. Stage eligibility stays unverified and
`available` stays null. No VRF calls or direct mint drafts exist on this path.
V9/default1 and V10/explicit2 keep their own profiles. Older website and
service evidence does not establish a V12 consumer or operating release.

Confirmed financial history rejects contradictory transaction-index/hash grouping
at ingestion and replay. Valid filtered-log gaps and optional historical indices
remain supported; consistency does not prove provider/database completeness.
Observation also rechecks final confirmation depth and signed legacy gas-price
agreement. Contradictory evidence is an error/unavailable amount, never guessed 0.
See [archived review](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/whole-project-execution-20261029/BACKEND.md).

The `frontend_api` Python service reads confirmed contract state and optional
complete indexed history. It has no private keys, signer, broadcast method or
administrator write endpoint. Optional typed preparation returns simulated,
unsigned drafts only; public signing remains disabled. Production hosting,
current-profile website integration and actual dependencies are not qualified.

Fresh source uses accounting7/exact LP1, maintenance3, confirmation3 and optional portfolio2.
Its exactly two LP assets are native ETH and the pinned
`principal_exit.currentZZZ()` identity. Registry's private ZZZ constant has no
getter; the reader never invents one or falls back after an identity failure.
See [actual-source correction](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/source9-actual-entry-20261109/REVIEW.md).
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

### Public inputs for aggregate wallet reads

On the original V12 read-only listener with `--reuse-checkpoint-admission`
and `wallet_transport_batch: 1` the parent derives public inputs after
admitting the full checkpoint. It hashes the 1,000 possible chain, vault and
mint-ordinal encodings once. It also generates likely three-NFT helper
arguments from the prefix using the exact module addresses and currencies.
The maximum is 17 pages of 333 complete triples. This costs startup time and
parent memory. It does not prefetch responses.

Only an aggregate request receives the identity rows and at most one page
over the existing private worker pipe. The child looks up the complete encoded
bytes. A transfer, new currency, partial group or different origin that changes
those inputs uses normal Keccak on a miss. A match supplies only the expected
digest. The child still authenticates the current source, checkpoint, canonical
block, owner, ID, getter results and amounts. No table is accepted from HTTP
or configuration. The request scope ends on success or error.

Use a new checkpoint after changing these sources. On startup failure retain
the prior release and its own checkpoint separately. Do not mix pins or
reuse financial responses. Keep the 25-second calculation, 30-second worker
and 120-second snapshot limits. Measure startup separately from request latency.
See the [linked browser check](../TODO.md#browser-and-payment-recovery).

#### Check the packaged reader in isolation

Use the [assembled candidate](DEPLOYMENT_PREPARATION.md#fixed-artwork-release-candidate)
and a Windows lab with Python, Node, Playwright and a reviewed Chrome executable.
Set `POPL_CHROME` to that executable. Keep the two result directories and two
short bytecode paths fresh, private and separate from any service data.
Run each workload separately. No RPC credentials or wallet permissions are needed.
For the current package use the [shared reader check](#shared-reader-check).
These older commands and their 35-response assertions apply only to the
original `d835f0b0…` package and its own matched harness and pins.

~~~text
python -I -B -u -X pycache_prefix=FRESH_CACHE_A rehearsal/popl-linked/http_view.py PACKAGE NEW_SINGLE 1
python -I -B -u -X pycache_prefix=FRESH_CACHE_B rehearsal/popl-linked/http_view.py PACKAGE NEW_FOUR 4
~~~

The harness serves local fixture pins in memory, forwards browser GETs to
the four-worker API and simulates the upstream chain. The second case uses
four independent contexts and client addresses. Only accept `verified.json`
after a successful exit. Compare all 35 responses per client with the raw
checks, including final age. A browser screenshot or `browser.json` alone
cannot establish that result. Keep private captures local and retain any
failure with its original source. Shared ingress, different owner histories,
real RPC and longer traffic runs need separate evidence.

#### Shared reader check

Use the new, matched release for both layouts. The second uses four Chrome
contexts with distinct synthetic wallets and a common client IP. The lab
forwards to actual Python admission and mirrors the example ingress delay.
It does not run Nginx or use the public chain. Set `POPL_CHROME` as above.

~~~text
python -I -B -u -X pycache_prefix=FRESH_CACHE_A rehearsal/popl-shared/shared.py PACKAGE NEW_SINGLE 1
python -I -B -u -X pycache_prefix=FRESH_CACHE_B rehearsal/popl-shared/shared.py PACKAGE NEW_SHARED 4
node rehearsal/popl-shared/limits.mjs PACKAGE
~~~

Require `verified.json` and exit zero. For each wallet compare the 27
successes with 602 independent getters, all 17 currency pages, all eight
cards and both time windows while the synthetic chain advances. Reject
unexpected requests, participant failures and stale or mixed answers.
Count all 429s and report queue, click-to-result time and final block age
separately. The Node check uses a simulated wait clock only. Keep the
captures private. The [results](../TODO.md#shared-wallet-reads-and-prices)
do not certify an upstream plan or the production edge.

### V12 browser profile

Use the [manifest-matched website modules](../release/popl.json)
for an original fixed-artwork V12 deployment. See the [operator checklist](OPERATOR_MANUAL.md#review-the-v12-portfolio).
The default release is null. A disconnected page is the expected result.
Use the [assembled PoPL release](DEPLOYMENT_PREPARATION.md#fixed-artwork-release-candidate).
The website includes its own pure Keccak helper in `v12/keccak.js`.
It does not load a signer, obtain browser permissions or sign or send calldata.
An entered address identifies the portfolio to inspect and conveys no authority.

The [wallet reconciliation](../evidence/popl-four-20261230/INDEX.json)
checks the displayed cards against the summary at the same block. It compares
attached LP in USD at 18 decimals, claimable ETH in wei from both reward
books, and each original currency's personal LP, collective LP and royalty
earnings separately for 24 hours and all time. Complete, fully known card
sets must match the corresponding totals exactly. With a partial page or a
missing component, the visible known amounts are lower bounds. Null totals
remain unavailable. This check uses existing responses only. It cannot
detect overstatement hidden on an unseen page. Never sum two pages from
different anchors to infer agreement. An exited NFT retains positive shares
even after payment. Principal and reward balances are separate.

[Receipt-based recovery](../evidence/popl-dense-20261230/INDEX.json) adds
two complete wallets. The indexer rolled back an interrupted write after
block 38 and recovered through block 51. A block 25 checkpoint allowed
the entire preceding 86,400 seconds to be replayed. A checkpoint at the
wallet block cannot substitute for that window. Both wallets' raw lifetime
credits matched claims plus outstanding balances in this no-conversion
case. The lab modeled the creation boundary and initial ETH registration.
Browser GETs were intercepted locally. Hosted transport and live provider
finality still need separate checks.

The full reader serializes same-origin tabs within a browser storage partition
using Web Locks where available. It shares no addresses or results. The wait
expires after 360 seconds. A new snapshot starts only on admission. The
120-second wall, elapsed and confirmed-block age checks remain independent.
Portfolio GET starts are paced at least one second apart. Only HTTP 429
with `Retry-After` equal to 1, 2, 3 or the example edge's 10 seconds permits
a retry. Before any protocol data arrives, a rejected first GET may wait
10–12 seconds and then 60–62 seconds, subject to the 360-second admission
deadline including the lock wait. Each admitted read gets the original
120-second limit. Later retries add 0–249 ms to the header delay and use
the same anchor and remaining time. Count earlier refusals toward two retries
per GET and six per view. HTTP 503 stops the read. No POST retries automatically. Other browsers, devices or storage partitions
may share the server limit without sharing the lock. See the [recovery steps](OPERATOR_MANUAL.md#verify-shared-reads-and-recovery).

For a new isolated integration, independently review the chain and static
module inputs below. Never take pins from the same API response being checked,
a URL parameter or browser storage. Keep the site root structure and allow
only same-origin, no-store JSON over a trusted host. Serve wallet reads
through the reviewed V12 listener. Route both preparation paths and `/v1/claims/plan` separately
to their matching unsigned adapters, preserving origin and ingress checks.
Never expose loopback listeners directly.

| Static input in a private review copy | Meaning |
| --- | --- |
| `chain`, `nft`, `access`, `vault` | Numeric chain 31337 or 4663 and independently reviewed lowercase addresses. Original namespace only. |
| `configuration`, `checkpoint`, `confirmations`, `maxAgeSeconds` | Deployment and checkpoint SHA-256 in lowercase hex without a prefix, actual positive depth, age at most 120 seconds. |
| `assets`, `lpAssets`, `royaltyAssets` | Sorted unique address, symbol and decimals descriptors. ETH is the zero address. Supply the actual two LP addresses and exact admitted royalty set including ETH. |
| Optional `artworkCid` | Omit for local assets only. The [backup procedure](ARTWORK_PUBLICATION.md#verify-artwork-recovery) accepts just the reviewed CID on this origin. Images cannot override NFT state. |
| `review.preparation` for separate listeners | Static `{reader,projection}` from [offline comparison](OPERATOR_MANUAL.md#pair-the-reader-and-unsigned-previews). `reader` must equal `configuration`. `projection` binds previews only. With no pair, drafts must use the same digest as the reader. |
| Optional `review.entry` and `review.claim` | Each has a separate `target`, service configuration SHA-256 `identity` and reviewed `fees` containing `review_hash`, `max_gas_price_wei` and `max_network_fee_wei`. Keep integer amounts as decimal strings. Omitting a branch removes its form. |
| Entry `review.pool`, `review.fingerprint`, `review.lossBps` | Reviewed pool ID, contribution policy fingerprint and current integer contribution cap in basis points. A changed policy needs fresh pins. |

Each lookup checks wallet ownership and summary, four-currency history slices,
then up to eight fixed-block NFT and earnings pairs. Pages refresh the whole
snapshot. The browser checks the order, currency classes, individual and
collective LP, original royalties, prior payouts and separate exit amounts.
Coin quantities remain integers. A missing price blocks a USD total with a
nonzero unpriced component. A mismatched proof invalidates the view.
The 1 MiB JSON limit, request timeout and 120-second maximum still apply.
The source is intentionally limited to original history and a single epoch.

Use `/v1/transactions/prepare` for one funded claim and `/v1/activation/prepare`
for a contribution. The optional [batch planner](CLAIM_PLANNING.md#review-a-v12-wallet)
accepts up to 32 exact entries at `/v1/claims/plan`. Enable that route on the
unsigned claim listener for **Preview claim all**. A planner failure stops
that review. The $1 per-currency filter and the separate unpriced-token option
run in memory against the confirmed snapshot. Neither is sent to the server.
Single claims remain an independent user action. Entry
requests a 100-basis-point liquidity quote tolerance subject to all stronger
limits. Keep the 60-second maximum draft life, exact calldata, policy
schema 2, full 20% gas padding and the smaller of the confirmed block
limit and 32M for Entry or 12M for claims.

#### Verify unsigned previews across blocks

A single POST can prepare against a newer confirmed block. The portfolio
and its history stay at the original anchor. An identical anchor requires
no extra read. For a strictly newer block with a distinct hash and a
nondecreasing timestamp, validate the unsigned draft first. Then fetch
`/v1/nfts/{id}/at/{block}/{hash}` for each distinct NFT in the draft at the original and new
anchors, in that order. Each pair uses the existing bounded transport.
Neither may fall back to latest or synthesize a replacement draft.

Check the original card again, then verify the owner, lifecycle, fixed
traits, membership, share count, custody, LP identities and ranges. On a
contribution, compare the current attached value with the new NFT proof.
On growth also match the actual main ID, ticks and both physical legs.
A price move alone can change the valuation. A claim requires an unchanged
selected book, token and exact raw amount, even if a USD quote is missing.
Both clocks still apply. Expiry, cancellation, a changed owner, an unknown
anchor or any mismatch requires a fresh view. Never update portfolio
balances from a simulation. The confirmation checks rely on the configured
API and do not guarantee finality.

For the [moving-block evidence](../evidence/v12-rights-20261216/PREVIEWS.json)
use [the original preview source](https://github.com/ABEF/AAA-website/tree/843b72d620ca89da3696702cc0792a2f8a04a90c/v12), the original private capture, pinned
unsigned draft fixture and a new private output path. Use the same Node
and Chrome setup as below.

~~~powershell
node rehearsal/v12-rights/moving.mjs "$website" "$originalCapture" "$pinnedDrafts" "$newPreviewReceipt"
if ($LASTEXITCODE) { throw "Preview check refused" }
~~~

These are intercepted browser requests and modelled block changes. Measure
actual fixed-block availability, confirmation depth, API lag and elapsed
time before adoption. Signing, receipt recovery and reorg handling after
submission require separate qualification.

#### Reproduce the isolated browser check

Use the [original website revision](https://github.com/ABEF/AAA-website/tree/1cf2e3e52e286cedc4ae0ce52509b353e275f2cf/v12) with the exact original private capture and pins identified in
[the browser evidence](../evidence/v12-delivery-20261216/WEB.json), with
Node 24, Playwright and a disposable Chrome process. Set `NODE_PATH` to
the parent of the Playwright package if needed and `POPL_CHROME` to the
reviewed executable. Use new private output names. Run from the AAA root.

~~~powershell
python -I -B rehearsal/v12-delivery/drafts.py "$newDrafts"
if ($LASTEXITCODE) { throw "Synthetic preparation failed" }
node rehearsal/v12-delivery/check.mjs "$website" "$originalCapture" "$newDrafts" "$newBrowserReceipt"
if ($LASTEXITCODE) { throw "Browser check refused" }
~~~

The 35 GET responses come from the earlier controlled Projection fixture.
The browser intercepts requests, with a controlled wall clock. Separate
lifecycle variants and one-card form models exercise display transitions.
The current Python preparers produce five unsigned envelopes with injected
chain state. The browser checks the typed POST inputs and returned calls.
No public provider, live server, receipt, external delivery or signing
was tested. A different capture needs a separate reviewed input pin.

### Isolated V12 wallet consumer

The [read-only JS module](../rehearsal/v12-consumer/reader.mjs) validates the
original fixed-artwork V12 deployment profile with a single confirmed block hash,
exact integer balances and a full 86,400-second earnings window. Missing earnings
stay unavailable. A failed or expired read must never fall back to another block.
Clear the reader immediately on account change, network change or disconnect.
Use only the current result. The host must authenticate deployment, artwork,
asset and owner pins independently, enforce strict no-store JSON GETs with
duplicate-key rejection and a 1 MiB response limit, and recheck canonical state.

Use a new private scratch directory as `$scratch` and fresh output names.
Keep all raw captures and generated pins private. The pins here are synthetic.
Run from the repository root with Python 3.11+ and Node 24.

```powershell
python -I -B rehearsal/v12-consumer/capture.py --output "$scratch/client"
if ($LASTEXITCODE -ne 0) { throw "Response capture refused" }
python -I -B rehearsal/v12-consumer/pins.py "$scratch/client"
if ($LASTEXITCODE -ne 0) { throw "Fixture pins refused" }
node rehearsal/v12-consumer/check.mjs "$scratch/client" "$scratch/NEW-reads.json"
if ($LASTEXITCODE -ne 0) { throw "Consumer refused" }
```

[Control results](../evidence/v12-consumer-20261213/READS.json) cover a fresh
in-process Projection capture under 120 seconds after fixture construction.
The replay uses a controlled clock, 1,000 activated NFTs for one owner,
66 descriptors, 17 earnings pages and eight NFT and earnings pairs. It includes
32 rejection cases, unavailable data and cancellation. The [V12 browser check](#v12-browser-profile) adds isolated UI evidence.
Provider latency, lineage and live adoption still require separate evidence. The public website and Anvil-only signer remain unchanged.

## Current deployment profile

Shared contract-read shortcuts now use the same request call/expiry budget as
direct calls, including injected transports. RPC configuration is captured at
client construction. [Evidence and limits](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/consolidation-20261103/VERIFICATION.md).
No API schema, response economics or served website changes with this hardening.

The shared read-only RPC client checks response-body progress against attempt and
request budgets while retaining strict chain/envelope/size checks. This is not
hard preemption of every OS/header read; API workers retain independent bounded
process supervision. Preserve confirmed ownership/raw claims when optional USD
pricing fails, but reject inconsistent physical backing. A read503 after a mined
action is not evidence that the transaction failed; recover the same hash rather
than prepare a duplicate. [Action output boundaries](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/action-resilience-audit-20261102/ACTION_MATRIX.md).
Source publication does not update the currently served older integration site.

Earlier V9/V10 configuration uses explicit `accounting_version:7`, `custody_version:5`,
`protocol_policy_version:1`, `fee_intake_version:1` and royalty_reporting schema5
with read schema2. It verifies Vault7, Rewards LP-allocation1, direct governance2,
custody5 and the explicitly selected mint/canonical profile. Omitted or integer1
`mint_integration_version` retains `ZZZ_CANONICAL_SAME_CHAIN_EXACT_LP_V9`.
Integer2 is supported only with accounting7 and requires
`ZZZ_CANONICAL_SAME_CHAIN_EXACT_LP_SEADROP_V10`; booleans, unknown values and
non7/2 combinations are rejected. Position still has eight words;
dormant/parked/exited states remain3/4/5. The main physical LP ID is never
replaced by an aggregate or virtual ID.

Profile7 requires these additional `{address,code_hash}` pins, beyond the existing
base contracts and `principal_exit`:

| Boundary | Explicit contract roles |
| --- | --- |
| Principal and strategy | `pools`, `liquidity`, `strategy`, `budget` |
| Exact LP canonical companion | `rewards_canonical`; authenticate Rewards.canonicalModule(), child access()/rewards() and Handoff.moduleAt(3) |
| Protocol and strategy policy | `protocol_policy`, `portfolio_policy`, `rebalance_confirmation` |
| Typed LP execution | `balancing_router`, `lp_balance_math`, `lp_position_executor` |
| Reviewed v4 dependencies | `pool_manager`, `state_view`, `position_manager`, `permit2` |
| Mint integration 2 or 3 | `seadrop_mint`, `seadrop`; both require distinct `{address,code_hash}` pins |

For opt-in 2 or 3, the SAME confirmed canonical block must authenticate
`NFT.seaDropMint()`, the helper's `access()`, `nft()`,
`MINT_INTEGRATION_VERSION()==1`, `seaDrop()` and `seaDropCodeHash()` against
those independent pins. Helper capability1 and API mint integration 2 or 3 are
different version boundaries. Mutable sale phases, price, proof/payer settings
and mint availability do not gate existing LP reads or reward claims.
`protocol.minting` labels OpenSea as the channel, disables direct transaction
preparation, and returns `available:null` with unverified stage eligibility.
An open collection sale window is only a coarse observation, not a proof that a
wallet may mint. Neither fixed nor legacy mint-readiness responses
qualify SeaDrop eligibility. Actual sale review remains the marketplace's path.

The service verifies runtime, sealed module, parent/child and dependency bindings.
Capabilities are accounting7/LP-allocation1/maintenance3/confirmation3/compound4/custody5,
LP routing3 for execution-price1 (otherwise routing2), portfolio2, execution quality1 and emergency2. Math is noncustodial;
the fixed PositionExecutor accepts only Manager's typed LP operations. No new
wallet, signing authority, generic executor or custody recipient is introduced.

Active positions authenticate the actual main and optional residual owners,
full PoolKeys, ticks and positive liquidity at the same canonical block.
Fresh7 independently recomputes floor principal from each actual L/tick range
and captured sqrt price, compares each `Manager.amounts(actualId)` and their
aggregate, proves residual containment, and reconstructs complete packed-info
stable and L-sensitive fingerprints. A coherent reported total alone is not
physical proof. This constrains contradictory provider/view data; it is not
Byzantine-RPC consensus or independent stored geometry. Historical5 is unchanged. `position.local_custody.portfolio` exposes both IDs/bounds,
raw physical principal, desired mode and pending geometry. NFT LP USD value also
includes attributed idle/compound through the existing on-chain share valuation.
Collection/wallet chunks reuse a verified bucket only within that request; there
is no cross-user/latest-state cache. A missing or contradictory leg fails closed. The fresh structural hash check
adds one same-block getter per bucket; contribution preparation reuses it and
keeps the public portfolio payload unchanged. See the [scoped audit](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/residual-lifecycle-20261106/VERIFICATION.md).
Desired single mode does not erase a residual awaiting atomic merging.

Accounting7 uses an explicit physical-only observation for this authentication.
It skips maintenance-price diagnostics, not owners, runtime bindings, PoolKeys,
main range geometry consistency, positive liquidity or aggregate raw amounts.
A reference-price outage therefore leaves confirmed ownership and funded raw
claim balances available; LP/USD valuation can remain unavailable. Contradictory
physical evidence still fails closed. Physical-only results carry no `allowed`,
`status` or maintenance readiness assertion. The default keeper observation
retains price/eligibility checks. [Regression evidence](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/day-audit-20261031/VERIFICATION.md).

Optional residual mode is disabled by default. Its approved default is half of
the corresponding main side (`residualSideBps=5000`), with an actual tick-spacing
gap; governance may review another fraction from 1 to 10000. For a main 50–150 around 100,
the outer targets are 75 or 125, not a forced 40% capital allocation. Ordinary
replacement proves the configured main floor(default60%, hardminimum60%) and
complementary residual ceiling(default40%) at captured USD marks. Subsequent market changes may alter
those percentages or make a residual mixed; the API must not call all capital
active or continuously 60% active.

The optional schema1 activation configuration explicitly declares range1,
maintenance3, LP routing3 for V12, execution quality1, confirmation3, direct Entry-routing3/review2 and `portfolio_version:2`.
It pins ProtocolPolicy2 for V12 (1 for V9/V10), PortfolioPolicy2/Confirmation/BalanceMath/PositionExecutor
as well as existing helpers. ProtocolPolicy version is explicit on the read
configuration; the activation subsection inherits it rather than accepting a duplicate key. Shared read/preparation pins and venue dependency hashes must match.
The unsigned context distinguishes physical threshold, independent agreement,
cooldown, sampled maturity and actual readiness; it reports no promised keeper
time. Its execution portfolio fingerprint includes current liquidity, while the
confirmation identity excludes mutable liquidity so another contribution does
not reset the window. Exact simulated deployment follows
Vault→Manager→PositionExecutor→PosM; later Policy bookkeeping reads cannot count
as marginal LP. Entrant funds increase/create only the main, not an incumbent
inventory-repair residual. [Preparation](ACTIVATION_PREPARATION.md).

Accounting1-6 readers remain explicit historical profiles. Omitting the version
selects legacy1, never7. Their codecs, addresses, runtimes, timing and journals
are not rewritten. API7 predecessor history requires explicit accounting7;
each peer selects its actual mint profile separately: omitted/default1 is V9,
explicit2 is V10. A successor never supplies its mint flag to an older peer.
This reader distinction does not authorize a cross-schema handoff: current V10
contracts reject V9 peers. Accounting6/V8 remains a separate historical profile; the retained record shape does not authorize relabelling old V5
accounting4/5 history. Historical accounting4 remains a separately pinned custody3 profile.

Fresh direct Entry3 preparation explicitly selects routing_version3 and
review_policy_version2; its seven-field tuple has no routeId/minimumOut and no
Entry v4 helper. Source rows carry only pool_id/source_asset/asset_policy_id.
The schema2 envelope and direct Entry3 tuple remain; accounting7 explicitly
changes LP allocation/getter semantics. Old index getters are not queried on7.
Historical routing2 retains its exact old ABI; a runtime/profile mismatch fails.

Historical production inventory schema17/mint2/exact LP1/reinvest1 is separate from
read schema2, mint integration1/2, and activation policy1/2. It authenticates
17modules/20callable helpers plus2inert Factory data children. Historical
schema16/V9/source9 retains its19-helper graph and actual configuration.
The Factory data verification is constructor/release-only, not extra per-holder
RPC work. Historical schema16/15/14/13/12/10/9/8/7/6 stay tied
to their recorded profiles. Actual provider/route/VRF/gas/service qualification is
still open. The served poplint accounting3 artifact remains unconfigured;
popldemo remains the separate simulation. Source changes do not deploy either
site, change Anvil, or enable public signing. Browser signing remains Anvil-only.

Fee-intake1 history still verifies actual funded-credit/allocation pairing and
final dust. Native ETH is address zero, without a wrapper or presumed USD peg.
Validated dormant NFTs cannot report positive available rewards. Currency outages
may leave the affected metric unavailable; contradictory core data is an error.
See [earnings semantics](EARNINGS_HISTORY.md) and [royalty reporting](ROYALTY_REPORTING.md).

After governance starts collective exit, `lifecycle.lp_exit_started` is permanent.
Mint/contribution preparation stops; NFT transfers and earned LP/royalty claims
remain available. Exited NFTs report verified zero LP and `evolution: lp_exited`,
while retaining their royalty weight. NFT/collection rows include a separate
`principal_return`: phase, current-owner beneficiary, allocated/paid flags and
ETH/ZZZ `allocated_raw`, `remaining_raw`, `claimable_raw`. Unallocated or not-yet
claimable values are null. Paid allocations remain historical amounts with zero
remaining principal. These amounts never enter rewards, earnings or previously
claimed reward totals. No principal-payout transaction endpoint is implemented.

## Optional reviewed earnings checkpoint

Historical explicit accounting6 earnings schema1 may include checkpoint1 through
`earnings_history.checkpoint:{path,sha256}`. It is a fixed reviewed local artifact,
not an HTTP-supplied file or automatically trusted cached total. Accounting6/
custody5/fee-intake1 only; no predecessors. Earnings endpoints report checkpoint
block/hash/digest and suffix counts while preserving all-time/24h fields and
current-price semantics. Missing/corrupt/new-source/too-young checkpoints fail;
default full replay remains unchanged. [Setup and recovery](EARNINGS_CHECKPOINTS.md).
Accounting7 rejects checkpoint1 before restoring state. It supports complete
bounded raw history, reviewed checkpoint2 for original deployments or checkpoint3
for a complete configured lineage. Raw trees/phase/direct credits and the full
rolling-day suffix remain. The configuration object and public response fields
are unchanged; missing/reorged peers, identities or suffix data fail closed. Other
history/preparation consumers are not silently switched to checkpoints. The new
explicit exact7/read1 original-deployment summary path uses the configured,
fully reviewed checkpoint's compact ownership/history section with original
creation/prefix/suffix validation, live owner/custody/NAV/ETH and final checks.
Unseeded/default/legacy/lineage summaries retain raw history. Full-wallet
aggregates complete each15-NFT monetary proof group before releasing temporary
captures within the SAME unchanged8MiB/25s/1024/2048 budget; final120s and full
86400-second history remain. Both paths need NEW source-matched artifacts and
separate operating adoption.

The separate [offline history recovery tool](HISTORY_RECOVERY.md) snapshots/validates all current-profile raw databases and exact checkpoint/review bytes. It restores into new files only, preserves full24h and never installs API configuration or changes request limits. Its sanitized offline profile needs independent path/provider review before separately authorized service adoption.

## Implemented endpoint

| GET path | Purpose / optional configuration |
| --- | --- |
| `/v1/protocol` | Verified lifecycle, controls and source-committed successor information |
| `/v1/mint-readiness` | V12 last fixed assignment and coarse controls, or legacy reveal inventory. No mint approval. |
| `/v1/nfts/{token-id}` | Canonical owner, traits, LP value, current claimable balances and available history |
| `/v1/wallets/{address}/nfts` | Legacy complete-or-failed confirmed inventory; large wallets can exceed the read budget |
| `/v1/wallets/{address}/nfts/{block}/{offset}` | At most16 canonically verified ownership IDs; assemble every same-block page before calling a large inventory complete |
| `/v1/wallets/{address}/summary/{block}/{offset}` | Up to 16 current holdings' LP/ETH values; complete every matching chunk before totaling |
| `/v1/collection/{block}/{offset}` | Up to 16 canonical positions and chunk LP totals; see [collection reads](COLLECTION_READS.md) |
| `/v1/earnings` | Processed collection LP/royalty history; requires `earnings_history` |
| `/v1/nfts/{token-id}/earnings` | That NFT's processed lifetime/24h earnings, including previous owners |
| `/v1/wallets/{address}/earnings/{block}/{offset}` | Up to 16 current holdings' lifetime earnings; requires `earnings_history` |
| `/v1/wallets/{address}/view/{block}/{offset}/{asset_offset}` | Profile1 combined ownership/LP/ETH plus4-currency earnings; profile2 offset0 supplies independent ownership/summary pages |
| `/v1/wallets/{address}/aggregate/{block}/{asset_offset}` | Explicit profile2 only: all currently held NFTs' earnings for up to4 currencies; complete the currency axis and independently verify ownership pages |

Base protocol/NFT/inventory/readiness responses use schema 2. Collection,
summary and earnings chunk responses have their own schema 1 under that same
schema 2 deployment configuration. Do not infer a contract profile from a response
schema number. Optional [unsigned preparation](FRONTEND_TRANSACTIONS.md) is enabled
separately; the ordinary read listener remains GET-only.

Token IDs are the actual uint256 identities, not mint ordinals or website
example numbers. JSON returns large token-unit integers as decimal **strings**;
never convert them to JavaScript `Number` for accounting.

The [lifecycle boundary](FRONTEND_LIFECYCLE.md)
requires two additional canonical helper pins. Locked deployments refuse NFT
and wallet projections; `/v1/protocol` remains available for verified lifecycle
and source-committed successor information without reading reward balances.

The response contains:

- Current owner, actual mint ordinal, reveal status and revealed rarity/palette/pattern.
- Strict canonical lifecycle, pause/preparation state, original identity and
  predecessor/successor information at the same confirmed hash.
- Canonical vault state, shared-bucket identity, nonredeemable shares and persistent
  activation/royalty eligibility.
- Explicit `parked` custody (current on-chain status 4), the authenticated local
  Vault and zero physical LP ID. Claims and eligibility remain available;
  current LP valuation is unavailable, and the API does not invent continued
  revenue from a closed position.
- Current marked LP value from `ZZZNFT.currentLPValue`, in USD with 18 decimals.
  If the contract reports unavailable, `raw` is `null`; it is never displayed as
  zero. Evolution can decrease with current value, independently of activation.
- Actual `ZZZRewards.claimable` amounts for every admitted LP reward asset.
  This is the combined individual and collective balance already allocated by
  the contracts. The hookless release has no creator-payment inbox or remote fee intake.
- Actual `ZZZRoyaltyRewards.claimable` amounts for every admitted royalty asset,
  including address-zero native ETH. This contract view includes pending
  admitted receipts at current membership weights. LP and royalties are separate
  arrays; amounts in different currencies are not summed.
- Verified canonical NFT/helper contract addresses, including `claim_router`.
  The API never requests approval, constructs a signature or submits a claim.
- Block number/hash/timestamp, observed head, confirmation depth, deployment
  anchor and configuration identity. `protocol_finalized` is **false**: configured
  confirmation depth is not a proof of L1 settlement or protocol finality.

With optional [confirmed indexer history](FRONTEND_HISTORY.md), wallet inventory
and cumulative `previously_claimed` LP-plus-royalty amounts are now implemented.
They require exact creation-to-target coverage and raw-log replay; current
ownership additionally agrees with on-chain counts/owners. Without that
configuration, NFT history is explicitly unavailable and wallet requests fail
503. The inventory endpoint isolates per-currency runtime/decimal read failures:
an optional royalty currency outage does not hide verified ownership. It returns
no currency balances or valuations; admitted address inventories, core module
bindings, complete history, current owners and canonical confirmation checks
remain strict. Financial endpoints retain their own unavailable-currency rules.
These position endpoints do not reconstruct earned history. Use the
separate [earnings endpoints](EARNINGS_HISTORY.md) for processed all-time/24h
LP/collective/royalty earnings and optional current-price USD values. Claimable and lifetime
claimed amounts are not lifetime gross revenue. No assumed historical token
price or current-balance subtraction is substituted.

For imported successors, the optional [predecessor history](FRONTEND_LINEAGE.md)
configuration verifies and combines the complete same-chain LP/royalty claim
lineage. Without it, `previously_claimed` remains explicitly unavailable.
Current-deployment claims must never be presented as the NFT's lifetime total.

These endpoints are an unhosted integration foundation. The read-only history
consumer validates the configured indexer's exact confirmed snapshot and replays
both ledgers. Actual price/ingestion qualification, live website integration and
operating rehearsals remain release work. Native contract batched claims are a
separate `ZZZClaimRouter` capability; this read service neither invokes it nor guarantees execution at a
later block. The wallet must recheck owner/network and simulate immediately
before signing. A quoted confirmed balance can change before execution.

## Deployment configuration

The configuration is an operator-reviewed JSON file, outside the public web
document root. No PoPL addresses have been chosen/deployed by this implementation.
The following block is the explicit historical accounting4 base shape only;
accounting7 additionally needs the complete role graph above, explicit custody5,
the matching ProtocolPolicy and original-currency royalty schema5. V10 also requires
`mint_integration_version:2` and the two extra mint contract pins; omission
continues to select historical V9 and cannot adopt a V10 deployment. Bracketed values are
**unusable placeholders**, not an approved deployment configuration. The optional strict `history` object is
specified in [history configuration](FRONTEND_HISTORY.md#configuration-and-genuine-coverage):

```json
{
  "schema": 2,
  "accounting_version": 4,
  "fee_intake_version": 1,
  "chain_id": 46630,
  "rpc_urls": ["https://<reviewed-provider>"],
  "deployment_block": 123,
  "deployment_block_hash": "0x<64 hex digits>",
  "confirmations": 12,
  "max_block_age_seconds": 120,
  "contracts": {
    "access": {"address": "0x<40 hex digits>", "code_hash": "0x<64 hex digits>"},
    "nft": {"address": "0x<40 hex digits>", "code_hash": "0x<64 hex digits>"},
    "vault": {"address": "0x<40 hex digits>", "code_hash": "0x<64 hex digits>"},
    "rewards": {"address": "0x<40 hex digits>", "code_hash": "0x<64 hex digits>"},
    "royalties": {"address": "0x<40 hex digits>", "code_hash": "0x<64 hex digits>"},
    "claim_router": {"address": "0x<40 hex digits>", "code_hash": "0x<64 hex digits>"},
    "handoff": {"address": "0x<40 hex digits>", "code_hash": "0x<64 hex digits>"},
    "vault_canonical": {"address": "0x<40 hex digits>", "code_hash": "0x<64 hex digits>"},
    "principal_exit": {"address": "0x<40 hex digits>", "code_hash": "0x<64 hex digits>"}
  },
  "assets": [
    {"address": "0x0000000000000000000000000000000000000000", "decimals": 18, "symbol": "ETH", "code_hash": null},
    {"address": "0x<ERC20 address>", "decimals": 18, "symbol": "ZZZ", "code_hash": "0x<64 hex digits>"}
  ]
}
```

Choose `deployment_block` at or after all nine pinned contracts and immutable helpers
exist and the access controller is sealed. Pin its independently checked block
hash. Chain 46630 is Robinhood Testnet; chain 4663 is Robinhood mainnet. Network
choice, twelve confirmations and 120 seconds above are examples requiring a
reviewed chain-specific finality/outage policy, not approved production settings.

Runtime `code_hash` is Ethereum **Keccak-256 of deployed runtime bytecode**,
including constructor-resolved immutable values, not SHA-256 or initcode hash.
Source/build verification and deployment receipts must supply the expected
identity independently of the RPC used to serve the site. ERC20 proxy runtime
hashes alone do not pin their implementation, underlying backing or upgrade
authority: their governance/implementation policy still needs separate review.

The asset descriptors must match the **exact union** of both admitted on-chain
asset lists; no silently omitted assets or unreviewed decimal/symbol guesses are
allowed. Native ETH has address zero, 18 decimals and `code_hash: null`; it is
valid in both current native LP and royalty ledgers. Historical accounting1
profiles retain their original ERC20-only LP boundary. Symbols are
reviewed display labels, not prices. An on-chain asset addition requires updating
and reviewing this configuration before the endpoint becomes available again.
ERC20 `decimals()` must match its configured descriptor at the same pinned block.

## Consistency and failure behavior

For each request, the service selects `head - confirmations + 1`, checks the
deployment anchor and header age, and uses EIP-1898
`{"blockHash": "...", "requireCanonical": true}` for every `eth_call` and
`eth_getCode`. Providers that do not support hash-pinned calls fail closed; no
fallback to `latest` or a number-only call is used.

Historical accounting4 verifies its nine base runtime pins and accounting5 its
explicit old portfolio graph. Accounting6 additionally authenticates ProtocolPolicy1
and Portfolio2 with its execution/dependency graph. Fresh7 adds LP-allocation1,
V9 and the fixed Rewards canonical companion; it never aliases the old6 reader.
Every request checks sealed module bindings and their common
controller; the Vault's home chain; NFT/royalty/helper ownership; and canonical
lifecycle/origin. NFT and wallet requests additionally verify the full admitted
asset inventory and asset code/decimals. The status endpoint omits those asset
reads so moved backing or token outages do not hide the deployment's lifecycle.
It checks the selected block's full identity/timestamp and deployment anchor,
current confirmation depth and final freshness again before releasing a
successful result. Provider failover onto a competing fork, an anchor mismatch,
stale/future headers, ABI failures, wrong bindings, unknown asset admission or
changed runtime code produce an unavailable response. There is **no cache** to
invalidate or serve across reorgs. A reorg after the response remains possible;
the response hash/depth lets downstream consumers identify its exact snapshot.

The RPC URL, chain, target contracts and assets are fixed by operator
configuration. The user cannot supply an arbitrary RPC, contract, block, call
data or method. The shared RPC client independently checks chain ID for every
upstream request and refuses signing/broadcast methods.

HTTP status behavior:

CLI services additionally enforce [client admission](API_INGRESS.md): 429
`client_busy` / `client_rate_limited`, 503 `admission_capacity_unavailable`, and
400/403 for invalid explicit proxy identity/origin. Respect `Retry-After` with
bounded read retries; none of these responses is a zero balance or a transaction
submission. Public proxy errors may have a non-JSON body; check status first.

| Status | Meaning |
| --- | --- |
| 200 | Verified protocol status, NFT snapshot, or history-backed wallet inventory |
| 400 | Invalid Host, request body or out-of-range token ID |
| 404 | Unknown endpoint/noncanonical path, or NFT without a mint ordinal |
| 405 | Method other than GET when optional unsigned preparation is disabled |
| 503 | Locked deployment or unavailable confirmed projection; do not substitute demo/zero values |

Errors do not disclose RPC URLs, upstream error messages or credentials.
Responses use `Cache-Control: no-store` and no cross-origin grants. The server
does not log request paths/query strings.

For V12, `--transaction-config` allows unsigned `POST /v1/transactions/prepare`
and `POST /v1/claims/plan` for claims. Minting stays on OpenSea. Each POST
uses strict bounded JSON (16 KiB maximum). Preparation never signs.
[Review the transaction rules](FRONTEND_TRANSACTIONS.md) and
[paired configuration checks](OPERATOR_MANUAL.md#pair-the-reader-and-unsigned-previews).

## Local operation and verification

Follow the [three-listener example](API_INGRESS.md#split-the-paired-reader-and-previews)
for grouped V12. Keep GETs on 8787, claim reviews on 8789 and contribution
reviews on 8788. The [optional connection setting for 8788](OPERATOR_MANUAL.md#reuse-one-connection-per-entry-preview)
belongs only in the reviewed activation policy. It never shares a socket
with the wallet reader. The [browser rehearsal](OPERATOR_MANUAL.md#rehearse-unsigned-previews-with-concurrent-reads)
checks these listeners together using synthetic chain responses. The
[supervised variant](OPERATOR_MANUAL.md#check-concurrent-wallets-and-worker-recovery)
adds fresh worker processes and independent wallet contexts on one client IP.
Start only the reader for a read-only review. Without the
grouped flags a scalar read-only listener can still use
`python -m frontend_api.server --config /path/to/frontend-read.json --port 8787`.

The server binds **127.0.0.1 only**. It now defaults to four independent spawned
request workers and eight bounded HTTP connections, with no expensive-work waiting
queue. Set `--workers` (1-8) and `--max-connections` (1-32) explicitly when sizing
the service. Full capacity returns HTTP 503 `service_busy` / `Retry-After: 1`.
Each request owns its Projection, RPC client, database reader and budget; financial
results are not cached across users. See [concurrent operation](CONCURRENT_SERVICES.md)
for exact ingress/header/deadline limits, logs, sizing and stop/restart procedures.

Do not expose Python's standard-library server directly to the internet. A reviewed
HTTPS proxy must set the exact loopback Host for each upstream port, strip incoming proxy headers, bound
request/header/connection/response sizes and time, rate-limit expensive requests,
cap queue/concurrency, and enforce same-origin access. No proxy or public service
is installed by this change. Actual provider capacity, monitoring, archive coverage
and realistic Linux load/failover rehearsals remain production gates. Keep
credential-bearing configuration files out of source control.

The tests exercise actual static ABI encodings and mocked contract-returned
balances, native royalty receipts, decimal precision, ownership changes, current
value downgrades, unavailability without loss of claims, strict deployment and
asset checks, reorg rejection, unsupported EIP-1898, malformed ABI/input, and real
loopback HTTP error/no-cache behavior. They are offline integration evidence,
not a deployment, live-chain service rehearsal or independent audit.

## Request limits and mint-readiness observation

The read and activation command-line HTTP servers use supervised spawned read-only
request workers. Shared projection/preparation work has a 25-second monotonic
budget, 1,024 logical RPC calls and 2,048 physical RPC POSTs (including retry and
chain-check work). Snapshot/quote expiry shortens the deadline; nested history,
lineage and trace work cannot reset it. SQLite queries use a progress callback.
The parent stops a request at 30 seconds including startup, with terminate/kill
cleanup waits of up to one second each. Failed process/directory cleanup quarantines
that supervisor slot until operator recovery; other healthy slots continue.
Direct library users share cooperative limits but do not get the process supervisor
unless they use WorkerClient or WorkerPool. RPC stalls require that supervisor.

Timeouts/work exhaustion return unavailable, never partial history or an expired
transaction. Logs contain only sanitized outcome/elapsed fields. Public ingress,
queue/rate/connection limits and actual Linux/RPC operating qualification remain
required; these local controls are not hosted-service approval.

For V12 see [fixed assignment](#fixed-artwork-v12). No draw request or
finalization state is expected. On the earlier randomness profiles only,
`GET /v1/mint-readiness` returns a confirmed consistent mint/reveal inventory and
oldest unfinished request/epoch (awaiting randomness or ordered finalization).
The reveal condition alone does not approve handoff. Provider funding/liveness,
pending duration and other handoff requirements remain explicitly unverified.
It performs no signing or finalization and deploys no watcher. See [the operator
procedure](OPERATOR_MANUAL.md#mint-and-metadata) and [evidence](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/api-work-limits/VERIFICATION.md).

## Independent mint control

The confirmed `/v1/protocol` response includes `minting.paused` and
`minting.available_by_controls`. `/v1/mint-readiness` includes `mint_paused` and
`new_minting_stopped`, which combines exhausted 1,000-NFT supply, mint-only pause
and the existing global/canonical/preparation lifecycle restriction. Derived
`remaining_mint_supply` and `new_minting_stopped_by_supply` identify the cap
separately. V12 also stops at a closed or unconfigured sale window. On older profiles pending randomness stays observable
after sellout; sold out is not a VRF outage. Schema 2 and historical/current
profile identities remain unchanged. `new_minting_stopped_by_lifecycle`
keeps its original narrower meaning. These fields do not prove provider funding,
fulfillment, future mint availability or successful execution. LP contribution availability
is not turned off merely because minting is paused.

All reads use the same confirmed hash and final canonicality check; missing or
malformed getters fail rather than assuming minting is open. Deployment pins must
match this NFT implementation. Existing deployments without `mintPaused()` need
a compatible service version. See [controls evidence](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/operator-controls/VERIFICATION.md).

## Verified wallet inventory pages

The additive endpoint `GET /v1/wallets/{address}/nfts/{block}/{offset}` returns
schema1 with `kind:fixed_block_wallet_inventory_page`. It preserves current work,
HTTP and worker limits. The older schema2 complete endpoint is unchanged: it
never silently truncates a wallet, and may refuse a large complete read.

| Input / output | Meaning |
| --- | --- |
| `address` | Actual20-byte owner address; no signature or transaction. |
| `block` | Canonical decimal confirmed block number, also inside configured history/freshness bounds. |
| `offset` | Canonical decimal0,16,32...992; integer multiple16 and inside the actual inventory. |
| `count`, `verified_count` | Canonical total owner balance, and only the number verified in this page. |
| `token_ids` | Up to16 exact uint256 IDs as canonical decimal strings, numerically sorted. |
| `next_offset` | Next contiguous offset, or null when no later page remains. |
| `inventory_sha256` | Lowercase SHA256 of all numerically sorted decimal IDs joined with ASCII commas, with no spaces or leading zeros. |
| `complete` | True only if offset0 itself verifies the whole inventory. A later final page alone stays false. |
| `provenance` | Exact block/hash/time, chain, configuration identity and accounting profile; history provenance is separate. |

Choose a confirmed block from reviewed protocol state, then fetch offset0 and
follow every returned next offset at that SAME block. Before assembling complete
holdings, require identical wallet/chain/NFT contract/block hash/configuration/
inventory digest/count, contiguous offsets, no duplicate/missing IDs, total ID
count equal to canonical count and a matching recomputed digest. Sort IDs using
full integer precision, never JavaScript Number or lexical string order.
For1,000 holdings this is63 pages; the final page has8 IDs and does not by itself
establish completeness. Empty or small wallets may complete in the first page.

If history, ownership, confirmation/canonicality, freshness or identity fails,
stop assembly. Keep data explicitly partial/unavailable and retry a new complete
snapshot; never merge changing blocks or replace missing IDs with an empty wallet.
Use existing admission/concurrency bounds, not an unbounded page fan-out.

The [workload review](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/whole-workload-review-20261119/REVIEW.md) records
13 new injected/owned-loopback methods at that source. [Current website adoption](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/ownership-paging-20261121/REVIEW.md) adds69 NEW focused checks, with bounded all-page assembly in source9/source10 and unchanged legacy1-3 complete reads. Actual provider latency/history and populated financial workloads remain separate. Served websites/configurations are unchanged.
`service.py` is part of checkpoint semantic-source identity: preserve original
checkpoint1/2/3/review/raw DB bytes and explicitly rebuild/review/re-pin for a
separately authorized consumer rollout. No automatic hot-edit, migration or reset.

## Wallet summary chunks

`GET /v1/wallets/{address}/summary/{block-number}/{offset}` returns schema 1
summary chunks under the same schema 2 reviewed deployment. Each chunk covers
at most 16 holdings. Use the wallet inventory snapshot, offsets 0/16/32, and
require the same inventory digest, ordered IDs, owner, count and canonical block.
Only display totals once every chunk is verified; never present partial sums.
LP uses currentLPValue; funded ETH combines LP and royalties. Missing values
remain null. Historical earnings and unconverted source currencies are excluded.
See [aggregation and recovery procedure](LOCAL_API_REHEARSAL.md#full-wallet-totals).

## Optional complete inventory and scalar summary

The new reader candidate accepts integer `wallet_summary_batch:1` only with
accounting7, `wallet_read_batch:1`, original-deployment indexed earnings history
and no predecessor configuration. Omitted/integer0 retains existing routes.
It may be selected before constructing a NEW matching catalogue/checkpoint;
without a reviewed matching checkpoint, neither the capability nor the route
is available. A checkpoint built with flag0 cannot be relabelled flag1.

With that configuration, `/v1/protocol` advertises
`complete_wallet_summary_profile:1`. GET
`/v1/wallets/{owner}/summary-all/{block-number}` returns schema1/kind
`fixed_block_complete_wallet_summary`: all ordered IDs, digest/count,
`verified_count==count`, complete history/lifecycle/provenance and nested
`summary:{lp_usd_18,claimable_eth_wei}`. Each monetary field is independently
nullable; no partial sum becomes a total. There are no NFT/currency cursors.
The request still checks every actual owner/ordinal/status/custody/share, actual
NFT LP valuation and both native claimable books, plus both physical positions
when present. Fifteen-ID proof groups release only completed captures under one
unchanged25s/1024/2048/1MiB request and8MiB cache budget.

A separate pinned constructor-only STATICCALL helper handles at most3NFTs per
24M read call: seven plain50k getters, the actual NFT valuation wrapper1M,
Rewards ETH500k and Royalties ETH1M per NFT. Its1M outer NFT wrapper is distinct
from the existing500k inner LP component. It does not deploy, sign, change frozen
protocol contracts or replace actual values with derived shares of a total.
The old helper/profile2 wire is unchanged. NEW matching source/checkpoint and
provider/gas/workload review are required before separate adoption.

Source10 consumers explicitly select manifest `wallet_summary_profile:1` and
require that exact advertised capability with existing `wallet_view_profile:2`.
Source9 does not accept the selector. The new route replaces ownership-summary
pages only: all17 four-currency earnings slices for66 descriptors and eight
fixed-block detail/history pairs remain. Every slice must match the complete ID
inventory, block, configuration and lifecycle. Full86400-second history,
120-second expiry, final canonical checks and one-active/one-second GET pacing
remain. An opted-in capability or route failure never falls back to latest or
the older paged route. Source publication does not adopt a site or service.

## Compact wallet view and bounded currencies

Accounting7 with configured earnings history advertises `wallet_view_profile: 1`
unless the reviewed schema2 read configuration explicitly sets integer
`wallet_read_batch: 1`. Omission or integer0 keeps profile1; booleans, other
values, non-accounting7 or missing earnings history reject configuration.
Profile1's additive GET
`/v1/wallets/{owner}/view/{block}/{offset}/{asset_offset}` uses schema1/kind
`fixed_block_wallet_view_page`; legacy wires are unchanged. NFT offsets align16
within0..999, currency offsets align4 within the complete descriptor union.

Every page binds owner/chain/NFT, block number/hash/time, configuration, lifecycle,
raw history, full ordered NFT digest/count and selected IDs. It also binds sorted
full `asset_ids`, `asset_count`, `asset_inventory_sha256`, selected_asset_ids and
asset_offset/asset_chunk_size4/next_asset_offset. Complete earnings require the
entire NFT-by-currency rectangle. `summary` is present only on asset_offset0;
otherwise null. Earnings scope remains wallet_chunk with selected currency rows.
A safe earnings transport failure yields earnings:null/earnings_error:
`earnings_unavailable`; work, integrity, history and freshness failures still fail
requests. Selected currencies bound paid-entitlement and price reads. Full replay,
global reconciliation and all selected NFTs' exact LP components remain checked.

Identical complete eth_call/eth_getCode canonical blockHash requests can reuse
raw successful replies within one request. Profile2 additionally seeds the exact
fixed getter replies, including remembered failures, from the reviewed static
reader below. Ordinary decoders/runtime and semantic checks still run. A failed
prefetched getter is not retried; contradictory replies or malformed batch ABI
are fatal integrity errors. Head/chain/header and final/checkpoint proofs remain
live. Copied replies/failures clear on scope exit; misses retain work charges.
The unchanged raw cache bounds are64KiB per entry and8MiB per request. No
cross-request financial cache or higher budget is introduced.

The profile1 website consumer requires complete two-dimensional coverage, sums raw currencies
before USD rounding and paces current-profile GETs1second apart with one active
per origin/prefix. Infeasible currency windows remain unavailable while complete
ownership/summary can remain usable. No age, work, admission, monetary or signing
limit changes. See [operation](OPERATOR_MANUAL.md#complete-wallet-financial-view)
and [evidence](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/compact-wallet-20261121/REVIEW.md).

Checkpoint semantic identity changes: preserve original checkpoint/review/raw DB
bytes and explicitly rebuild/review/re-pin before separate adoption. Source
publication upgrades no installed services or consumers.

With the same explicit opt-in, single-NFT and earnings requests also reuse
identical canonical raw replies. Runtime-digest reuse requires a retained exact
code reply for that target/block/transport; all expected-pin comparisons remain.
Digest metadata shares64KiB-entry/8MiB-total limits and request cleanup. Without
an exact-runtime catalogue, full capacity falls back to hashing; no cross-request
trust or larger budget exists.

### Optional reviewed exact-runtime catalogue

Only accounting7 with integer `wallet_read_batch:1` accepts top-level
`runtime_catalogue:{"schema":1,"path":"/secure/runtime/release.json","sha256":"REVIEWED_64_LOWERCASE_HEX_DIGEST_WITHOUT_0x"}`.
The placeholder digest must be replaced with a reviewed bare64-character SHA-256.
Omission keeps the existing pure Ethereum-Keccak path; this compute option adds
no consumer capability, financial cache, signer permission or keeper adoption.

The bounded index commits the source/configuration identity and exact
address/expected-Keccak/body-SHA rows. Its sibling `release.json.bodies/` directory
contains deduplicated binary runtimes; copy it with the index. The index is at
most1MiB and each binary body at most24,576 bytes. Retained target rows, bodies,
metadata and ordinary canonical replies share the existing64KiB-entry/8MiB-total
request cache. They clear together; this adds no separate retention allowance.
Unscoped verification loads bounded temporary data without retaining results.

The offline producer and separate checker recompute every body's Ethereum Keccak
against the reviewed configuration pins. An independently reviewed file SHA and
NEW source-matched checkpoint bind the selected catalogue. A generated checksum
alone proves neither correct runtimes nor approval. Every runtime consumer still
reads its own target's code at the selected canonical block, checks exact bytes
and compares its own expected pin. Head, chain, header, history, entitlement,
expiry and final checks remain live. Missing, changed, malformed, incompatible or
over-budget configured catalogue data fails closed; no hashing fallback bypasses
that failure. See the [complete preparation procedure](OPERATOR_MANUAL.md#optional-reviewed-exact-runtime-catalogue).
Adding asset descriptors or changing another bound configuration field requires
a newly reviewed matching catalogue and checkpoint before separate adoption.

### Opt-in whole-wallet earnings profile2

Set top-level integer `"wallet_read_batch": 1` only in a reviewed accounting7
read configuration with earnings history and matching source/checkpoint pins.
`/v1/protocol` then advertises `wallet_view_profile: 2`. This selection is separate
from API schema2, response schema1, website schema5, mint2 and checkpoint2/3.
Source publication does not install the configuration, restart a service or
authorize website rollout or signing.

First assemble every16-ID `/view/{block}/{offset}/0` page. These pages preserve
ownership, summary and final checks but explicitly return `earnings:null` with
`earnings_error:"aggregate_earnings_required"`. Other currency offsets retain
the legacy tile behavior. Then request `/aggregate/{block}/0`, follow
`next_asset_offset` (increments4), and finish the independent currency axis.
The aggregate route has no NFT offset and never requires the NFT-by-currency
rectangle. Ordinary ownership and legacy earnings selections still cap16 IDs.

Each aggregate response uses schema1/kind `fixed_block_wallet_earnings_page` and
binds wallet/chain/NFT, confirmed block/hash/time, configuration, lifecycle,
history, complete ordered `token_ids`, `count`, `inventory_sha256`, and the full
currency descriptor digest/count plus selected currency IDs/cursor. Its
`earnings` has scope `wallet`, all-time/full24h rows, raw currencies, today's USD
values and exact canonical-epoch provenance. It preserves each NFT's whole-unit
allocation and rounding before summing; claims, conversions and principal are
not new income. These are lifetime earnings of NFTs held now, including earlier
owners, rather than the wallet's personal income.

`available:true` describes the authenticated envelope; `complete:true` and
`verified_count:count` require non-null earnings for this currency page only.
An isolated RPC failure can leave `earnings:null`, `complete:false` and
`verified_count:0`; no partial financial sum is returned. Integrity/history/work
failures reject the request. Clients must compare IDs/count/digest against the
independently assembled ownership pages, complete every matching currency page,
and recheck freshness/canonical identity after the final asynchronous result.
Never combine mixed snapshots or display a partial currency total as complete.

Aggregate proof groups align15 IDs with the three-NFT helper; this changes no
16-ID ownership cursor or response coverage. Repeated current-snapshot prefetch
is skipped only when projection, request transport, block and assets match.
Every subsequent per-NFT reconciliation still runs. Shared royalty summaries
contain currency-wide pending/cohort arithmetic, never a cached NFT payout.

The fixed read helper uses constructor-only `eth_call` with no destination,
zero sender/value and canonical blockHash; it is never deployed or broadcast.
It performs only STATICCALL getters for NFT identity, Vault shares/bucket,
royalty weight, exact LP bucket/components/claimable and selected royalty
claimable. Each invocation covers at most3 NFTs/four royalty currencies;
prefetch accepts at most16 IDs and splits them. Gas is24M per simulation,
50,000 per plain getter,500,000 per LP getter and1M per royalty getter. Initcode
and returned-code bounds remain49,152/24,576 bytes. This gas cap is a bounded
read workload, not a transaction profile or changed user fee limit. Unsupported
provider behavior or an expensive getter fails closed. See [concurrent work
bounds](CONCURRENT_SERVICES.md) and [checkpoint source identity](EARNINGS_CHECKPOINTS.md).

## Earlier separate wallet financial consumer

[The current source qualification](https://github.com/ABEF/AAA/blob/fdd599c7698d0e1c0709a4a8b50130e5557ba508/reports/wallet-view-20261121/REVIEW.md)
adds captured input/revision/expiry guards to wallet totals and earnings and
starts the two independent financial branches together, each with serial16-ID
pages. Each branch requires complete matching owner/chain/NFT/block/hash/time/
configuration/ID/digest coverage and rechecks after final asynchronous proof.
The wallet claimable total is explicitly ETH-only; original token claims stay
separate. Earnings preserve original raw currencies, full24h/current-owner
history and raw-first USD rounding; claims/conversions are not new income.

New actual production-handler/SQLite/exact-replay fixtures cover1/17/1,000
holdings and three currencies. The1,000 case uses190 handler requests,67,388 RPC
reads total; each request stays at most546 reads/8,743 JSON bytes/0.999 seconds.
These are controlled V9 fixtures with a fixed clock, not hosted throughput or
freshness approval.65-currency/16-NFT earnings correctly exhausts1,024 reads;
its1,040 royalty claimable calls alone cannot fit. Keep that workload open and
retain all limits.83 NEW JS methods pass across disjoint stages; no old suite
or previously passing method is rerun. Backend source and API wire are unchanged.

## Fixed-block NFT detail and earnings

For accounting7 with both reviewed ownership and earnings history configured,
`/v1/protocol` additionally advertises integer `fixed_block_nft_view_profile:1`.
This is an output capability, not a configuration flag or a new contract profile.
Omission retains the existing latest endpoints. Clients must reject unknown
advertised values and must not fall back to latest if an advertised route fails.

Capture one confirmed `provenance.block_number` and `block_hash` from the wallet
read. Keep that pair for all cards and their history:

| Read | Exact GET path |
| --- | --- |
| NFT detail | `/v1/nfts/{id}/at/{block}/{hash}` |
| NFT earnings | `/v1/nfts/{id}/earnings/at/{block}/{hash}` |
| Combined card | `/v1/nfts/{id}/card/at/{block}/{hash}` |

The V12 original-history listener advertises integer `fixed_block_card_profile:1`
with the reviewed complete summary and grouped transport enabled. One GET
returns the same detail plus `card_earnings` containing the full NFT earnings
reply. There is one fixed snapshot and one shared canonical cache and work
budget. Both finality checks still run. Both halves must match the NFT ID,
owner, lifecycle, chain, hash, height, timestamp and configuration. Apply
all normal per-reply and valuation checks. Missing earnings, changed ownership,
an error or a mismatched anchor invalidates the combined read. No retries on a
different endpoint or latest state. Only omission of the capability selects the
historical pair. Reject unknown values. Existing single-detail paths remain
available for explicit unsigned review.

`id` is a canonical decimal uint256. `block` is canonical decimal,1 through
2^63-1, at or after deployment and no later than the currently confirmed block.
`hash` is lowercase `0x` plus64 hexadecimal characters, nonzero, and must match
that block exactly. Do not substitute a newer head, a hash at the same height
after a reorg, leading-zero numbers, a query parameter or an unconfirmed block.
The DTO shapes and all financial calculations are unchanged. NFT provenance
includes native-accounting flags; earnings retains its own existing provenance
shape. Consumers compare their common block/hash/time/configuration fields and
still apply each response's separate identity/accounting validation.

Each call rechecks live chain/deployment, confirmation depth, the exact canonical
hash, timestamp and final state. Contract calls continue using
[`blockHash` with `requireCanonical:true`](https://eips.ethereum.org/EIPS/eip-1898).
The original120-second expiry is never restarted by another request or new head.
Retained raw getters/digests stay request-local and all25s/1024logical/2048POST/
1MiB/cache/helper bounds remain. History must cover the captured block; it may
lag newer blocks or already contain later blocks without changing this view.
The full86400-second earnings window ends at the captured timestamp.

Source9/source10 portfolios use the advertised capability for both reads. Only
request-stage429/503 may leave history explicitly unavailable, after live anchor
checks. A successful response with a wrong anchor, identity or currency book is
an integrity failure. Cancellation, reorg, lost depth or expiry reject results.
No old or partial earnings total becomes a complete total. A refreshed view
captures a new block; transaction preparation always performs its own fresh
read and never treats a displayed historical card as spending authority.

Adopt matching API/server/worker/proxy and website source, then independently
rebuild/review/re-pin a NEW matching checkpoint. Preserve old releases, config,
checkpoint/review/DB bytes and journals. Publication changes no running service,
site, signer or chain. See the [operator procedure](OPERATOR_MANUAL.md#fixed-block-card-history)
and [project Todo](../TODO.md#verification-and-history).

## Accounting7 policy and exact LP observation

V12 reads explicitly require protocol_policy_version 2 (V9/V10 use 1) and the reviewed bound
helper/runtime. Historical direct-mint1 sale/VRF provenance is `mint_policy`,
separate from `claim_operations` (empty for mint). Mint2 and mint3 prepare only
claims here; a mint action rejects with "Use OpenSea" before RPC/simulation. Entry minima/idle and cosmetic tier thresholds
are read at the same confirmed block; missing policy never becomes guessed
defaults. Stage1 means actual activation, not a persistent100USD value floor.
The older V10 release inventory is schema17/mint2/LP-allocation1/reinvest1;
source9/schema16/V9 remains its separate historical consumer profile. Public
signing remains disabled.
[Exact profile](POSITION_V7.md). Earned LP uses actual weight-sync/fee events and
exact whole-unit trees; selected `rewardBucket`, `claimableComponents`, `allocationTree`, funded liabilities
and direct credits reconcile at each pinned epoch. Claims/conversions/imports
are not new income. Source consumer9 does not update the served websites.
