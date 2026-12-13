# Current project review

## V12 wallet integrity and recovery

**13 December 2026.** This pass follows fixed-artwork V12 reads from the
HTTP request through the worker, confirmed history, contract getters,
portfolio totals, individual cards and final response. It addresses
reader discrepancies. No contract, signing, reward rule, fee limit,
checkpoint version or running environment changed.

| Previously possible failure | Correction and remaining boundary |
| --- | --- |
| A fixed read could disagree with the confirmed header at the same height. A malformed cursor could look like a wallet error. | Check selected height, hash, time and deployment anchor. Reject invalid decimal IDs, addresses, fixed snapshots and misaligned cursors before dispatch. |
| Ownership pages could return an ID inconsistent with V12 mint order. | Check original mint identity against ordered Transfer replay, including transfers and canonical successors. Keep owner and balance comparisons. |
| A contribution replay could combine unrelated logs. | Bind share changes, initial membership and activation, and the final addition to the correct NFT and transaction at one block. Growth retains prior activation. Fix two synthetic fixtures that split receipts. |
| A summary could count an early royalty or stop checking later claims after one failed getter. | Read the opening gate at the pinned block. Check both ETH claims per NFT. Reject a positive locked claim. An unavailable component leaves the combined total unavailable. LP fees still accrue independently. |
| A card could accept inconsistent weighted tickets or a positive deferred-token claim. | Bound the currency prefix against activation order, the NFT's ticket interval and remaining weights. Preserve valid delayed enrollment at opening. |
| An unsupported custody state or active shares after closing could escape summary validation. | Enforce V12 custody states, at most four represented buckets, mixed closing states and completed exit before allocation. Exited holders retain royalties. |
| A provider could close the socket after a successful chain preflight. | New worker connections must begin with a fresh chain check. Keep bounded retries, time, call and POST limits. Require the same behavior in the direct provider screen. |
| A result could expire during decoding, cleanup or logging. | Check wall and monotonic time through release, preserve cleanup quarantine, handle decimal configuration and cap transport age at 120 seconds. |

### Ubuntu results

The [first trials](../evidence/v12-integrity-20261213/FIRST.json)
include a single-owner pass and a concurrent **refusal**. The four clients
passed their data assertions, but only 138 of 140 worker records decoded.
Two lines were unreadable. Unbuffered printing can interleave the JSON
and newline across threads. The collector did not retain the malformed
lines, so their exact contents remain unknown. Serialize request and
quarantine records together. A forced split-write test checks all 40
lines. Retain the refusal and the original worker digest separately.

The [final trials](../evidence/v12-integrity-20261213/RUNS.json) used the
new worker and fresh checkpoint in each private Ubuntu unit. Compare
[W2/W1](#v12-wallet-request-reduction) at identical workload and delay
settings. Opening verification adds three calls and three chain checks
per wallet inside existing POSTs.

| Workload | HTTP POSTs | Accepted RPC methods | Elapsed | Final age | Time left |
| --- | ---: | ---: | ---: | ---: | ---: |
| A2, 1,000 NFTs in one wallet | 5,076 | 31,660 | 84.575 s | 85.321 s | 34.679 s |
| A1, four 250-NFT wallets | 14,257 | 90,640 | 94.282 s | 95.181 s | 24.819 s |

A1 includes one interrupted chain preflight. Budget **122,301 attempted
methods** across both trials. All 175 GETs and 175 worker records passed.
Each wallet covered 17 earnings pages, 66 currencies, 86,400 seconds,
eight card pairs and 602 independent getters. The fixture checked raw
earnings and claim values. Inventory and totals matched W2/W1, including
$2,500,000 of synthetic LP value and 96,000 wei claimable per workload.
Peak API memory stayed below 512 MiB. Both temporary units stopped and
were removed.

[Evidence and source pins](../evidence/v12-integrity-20261213/INDEX.json)
cover 36 new focused methods and two affected fixture checks. The delayed
log-flush case was rechecked after serialization and counted once.
The earlier provider samples retain their original scope. No unchanged
contract, browser, keeper or general CI suite was run. No public transaction,
deployment or activation of services occurred.

Use the [operator procedure](../docs/OPERATOR_MANUAL.md#qualify-v12-wallet-reads-on-ubuntu)
with a newly reviewed runtime, catalogue and checkpoint. The synthetic
provider cannot establish real regional throughput, fourth-helper parity
against deployed V12 contracts, sustained load, live reorganizations or
browser integration. The website still needs a compatible V12 consumer.
[Production acceptance remains open](../docs/AUDIT_FINDINGS.md#v12-wallet-provider-capacity).

## V12 wallet request reduction

**13 December 2026.** The opt-in reader reduced HTTP POSTs by about 16%
in both isolated Ubuntu workloads. Every accepted RPC method count matched
[the prior K2/K1 run](#v12-transport-qualification). No accounting, contract,
helper bytecode, admission, signing, gas or time limit changed.

| Ubuntu run | POSTs before and after | Accepted methods | Elapsed | Final snapshot age | Remaining |
| --- | ---: | ---: | ---: | ---: | ---: |
| W2, one wallet of 1,000 NFTs | 6,042 to 5,076 | 31,654 | 85.051 s | 85.465 s | 34.535 s |
| W1, four 250-NFT wallets together | 16,969 to 14,257 | 90,616 | 93.890 s | 94.002 s | 25.998 s |

**Where the 966 requests went in W2.** Packing six existing helpers per
full POST saved 396. Grouping fresh header pairs saved 140. Reading the
two fixed LP assets at admission saved 68. Grouping the main and
residual proofs saved 198. Reward tree and exact component reconciliation
saved 164. Each wallet sends 694 individual chain checks instead of 1,024.
The other checks moved into groups. Every row still has a preflight.
[Receipts](../evidence/v12-windows-20261213/RUNS.json) and
[comparison and hashes](../evidence/v12-windows-20261213/INDEX.json)
include both workload breakdowns.

**Proof order.** Two groups of six fixed helper calls can overlap on a
single endpoint. Each call still covers at most three NFTs with its own
24M gas bound. Both preflights precede data. Both replies must validate
before the first selection enters the request cache. Small selections
are released after use. Preserve failed getters, exact widths, ordered
IDs, canonical block and all final checks. See the [API rules](../docs/FRONTEND_API.md#connection-reuse-and-paired-v12-reads).
The opening and closing header pairs are fresh. Any missing, changed,
misnumbered or oversized reply stops the view. Neither pair can supply
a financial read at another hash.

**What matched.** Each fresh lab built a catalogue with 93 runtime pins
and a new checkpoint at block 21. Across 175 successful GETs all five
inventories, LP totals, claimable ETH, raw comparisons, block proofs and
history dimensions matched their prior cases. Each client covered 66
currencies, 17 earnings pages, 86,400 seconds, eight cards and 602
independent getter checks. Each scenario totals 2,500,000 synthetic USD
in LP and 96,000 wei claimable. The lab has no live price service.

W2 added 5 ms per POST. W1 added 2 ms with 222 spikes to 12 ms and one
interrupted preflight, counted in 90,617 attempted methods. The retry
kept all data checks. Slowest requests took 3.877 s and 4.136 s.
API memory peaked at 138,752,000 and 376,995,840 bytes under the
536,870,912-byte cap. All memory events stayed zero. Both private units
exited and were removed. Fewer POSTs also mean fewer injected spikes.
One run per workload cannot predict sustained latency.

**Verification scope.** Four new account-window tests, seven header tests,
five LP and replay tests and one capacity test passed. One failover test
initially used an incorrect mock signature. Only the corrected case was
repeated. The [83 runtime and 90 fixture files](../evidence/v12-windows-20261213/MANIFEST.json)
and [inventory](../evidence/v12-windows-20261213/INVENTORY.json) have new
pins. Rebuild and review checkpoint2 before adoption.

**Still open.** The [operator's calculator](../docs/OPERATOR_MANUAL.md#screen-a-robinhood-wallet-provider)
now estimates 3,338 and 2,546 optimistic sequential intervals per client.
It counts header pairs, binding calls and unmatched helper tails separately,
then assumes perfect overlap for all other eligible work. Even the earlier
32.205 ms Frankfurt minimum extended across W2 gives 107.5 s before
processing. The public plan's daily method quota still fails. Use the
[current compatibility manifest](../evidence/v12-windows-20261213/PROVIDER.json)
for a future approved provider check. The earlier regional samples remain
tied to their own sources. Actual V12 runtimes, billing, provider pressure,
shared IPs, browser, reorgs, lineage and sustained operation remain open.
No live endpoint, deployment, website, keeper or journal changes.

## V12 regional archive checks

**13 December 2026. No provider qualified for full V12 wallets.**
Two temporary Ubuntu 24.04 units ran the [same 20-file source set](../evidence/v12-regional-20261213/MANIFEST.json).
Both removed their private directories and ended inactive with no active
process. [Receipts](../evidence/v12-regional-20261213/RUNS.json) and
[checks, source hashes and capacity calculations](../evidence/v12-regional-20261213/INDEX.json)
cover only these paced read-only samples. No deployed V12 state, existing
journal, service, signer or website was used or changed.

| Endpoint | Verified from Ubuntu | Decision |
| --- | --- | --- |
| NodeFlare public | Eight successful POSTs, 12 methods, one TLS connection. All responses reported Frankfurt. The three historical calls at block 135,824,072 took 51.219 ms together and returned the expected height and both decimal values. The observed head matched on reread. | Reject this public plan. [Its limits](https://nodeflare.app/docs/rate-limits) allow 20,000 calls/day per IP, 50 requests per 10 s and no keyless historical log query. |
| Pinax public | All 16 controls passed through V12 WalletHTTP. All 32 POSTs used one connection, with 31 retained reuses. The 122 methods covered historical state, code, the pool event at 65,181,311, two expected refusals and three helper programs. The anchor at 136,810,855 matched on reread. | Compatible sample. Regional routing, quotas and full-view time remain unverified. The paced 46.647 s run measured control traffic only. |

[NodeFlare's route label](https://nodeflare.app/terms) identifies an upstream
route. It cannot certify physical location or every archived block.
[Pinax documents archive depth](https://pinax.network/chain/robinhood).
Its eight reused scalar chain checks averaged 110.059 ms. At that mean,
1,024 such checks alone would take 112.700 s. No throughput trial was
sent to either public endpoint.

**Capacity screen.** Reuse [K2 and K1](#v12-transport-qualification) with
the actual [ordered client](../rehearsal/v12-backend/client.py) and
[paired transport](../frontend_api/wallet_transport.py). Each wallet has
1,978 scalar POSTs including royalty reads. Each binding, summary and
earnings helper group adds two serial POSTs including its chain check.
Give every remaining batch perfect two-way overlap. Divide the four-client
total evenly and omit the lost preflight from timing only.

| Existing workload | Attempted POSTs / methods | Ideal sequential intervals per client | Equal time per interval at 120 s | NodeFlare CU for accepted methods |
| --- | ---: | ---: | ---: | ---: |
| K2, one wallet of 1,000 NFTs | 6,042 / 31,654 | 5,251 | 22.85 ms | 83,646 |
| K1, four concurrent wallets of 250 NFTs | 16,969 / 90,617 | 3,451 | 34.77 ms | 226,584 |

These are optimistic planning figures. Actual calls have different costs.
Even assigning the fastest Frankfurt observation (32.205 ms) to every
K2 interval gives 169.108 s before processing. A faster private path may
behave differently. The K1 retry adds one attempted method of unknown
billing. Both runs in a day would need 122,271 attempted calls before
other traffic. Leave room for setup, existing snapshot age, peaks, CPU,
logs and provider compute. The 120 s and 25/30 s ceilings still apply.

Six new route, transport and file checks and three offline sizing checks
passed. The 20,000-call example correctly refused both workloads.
No unchanged workload was replayed. Next use the
[operator procedure](../docs/OPERATOR_MANUAL.md#screen-a-robinhood-wallet-provider)
on one provisioned regional archive plan. Verify the fourth helper against
the reviewed V12 graph separately, then time real single and concurrent
views including 66 currencies, eight cards and all 86,400 seconds.
Keep CWR07 open until those checks and sustained operation pass.

## V12 transport qualification

**13 December 2026 · P05 and P17–19 remain open.** Request-local
HTTP/1.1 connections and paired reads passed two isolated Ubuntu
workloads with added delay. Production provider performance remains
unverified. [Checks and hashes](../evidence/v12-transport-20261213/INDEX.json) ·
[receipts](../evidence/v12-transport-20261213/RUNS.json) ·
[manifest](../evidence/v12-transport-20261213/MANIFEST.json) ·
[operator procedure](../docs/OPERATOR_MANUAL.md#qualify-v12-wallet-reads-on-ubuntu).

| Synthetic Ubuntu workload | Delay per POST | Connections / POSTs | Elapsed | Final snapshot age | Time left |
| --- | --- | ---: | ---: | ---: | ---: |
| K2 · one owner of 1,000 NFTs | 5 ms | 70 / 6,042 | 97.458 s | 97.489 s | 22.511 s |
| K1 · four owners of 250 NFTs each | 2 ms, 265 spikes at 12 ms and one disconnect | 281 / 16,969 | 94.662 s | 95.549 s | 24.451 s |

**Safeguards.** The new `wallet_transport_batch` option is off by
default. One endpoint allows two simultaneous independent groups of
up to 16 reads at a single confirmed hash. Multi-endpoint reads retain
serial failover. Each row keeps its chain verification. Both groups must
pass preflight before data. Separate sockets and request ID sequences
prevent responses from being interchanged. The caller validates and
publishes the whole stage in order. The shared budget still allows
1,024 calls, 2,048 POSTs, 25 seconds per request, 30 seconds in the
supervisor and 120 seconds of snapshot age. The process closes both
connections before returning its result. No cross-request caching.

**What matched.** Compared with [J2/J1](#v12-binding-reads), all
accepted method counts, wallet inventory digests, LP and claimable ETH
totals and block proofs matched. All 175 GETs passed. Each client
checked 66 currencies, 17 earnings pages, both LP legs, 86,400 seconds
of history, eight cards and 602 independent raw getters. Both runs
used fresh checkpoints at height 21 with 93 runtime pins, a confirmed
snapshot at 99 and a final head of 110. Each scenario totals 2,500,000
synthetic USD of LP and 96,000 wei claimable.

All 2,986 and 8,344 data POSTs respectively followed matching
same-socket chain checks in the lab. Peak concurrent POSTs were two
and seven. K1 lost one one-row chain check before processing. The retry
cost one additional POST, with 90,617 attempted and 90,616 accepted
methods. No data row was skipped or repeated. K2 accepted 31,654
methods. Slowest requests took 4.419 and 4.060 seconds. API memory
peaked at 138,625,024 and 375,533,568 bytes under the shared 512 MiB
limit. Memory event counters stayed zero. Both private units were removed.

**Targeted controls.** Six HTTP and seven orchestration tests passed.
An initial test exposed a race that could mask a terminal HTTP refusal
behind a sibling cancellation. The corrected path preserves terminal
errors and budget exhaustion. Only the two affected refusal and limit
checks were repeated. A disposable local TLS check rejected an untrusted
issuer and wrong hostname before sending HTTP and then reused one trusted
connection for four POSTs.

A separate [Windows loopback comparison](../rehearsal/v12-backend/verify_transport.py)
held the input constant at 64 direct getter words, four groups and eight
POSTs. At 34 ms artificial delay the stage took 343 ms serial and 156 ms
paired. At 109 ms it took 953 ms and 484 ms. Each pair of measurements
is a single sample. The Ubuntu runs used different delays from J2/J1.
They establish correctness under those delays, without measuring a
whole-wallet speedup or a live provider's latency.

**Remaining qualification.** Real TLS setup and regional provider
queues, historical state, compute charges, quota refusals, actual
contract gas and all four helper programs still require measurement.
Each wallet still sends 1,024 individual chain POSTs, and only independent
groups overlap. The [earlier Pinax extrapolation](#v12-binding-reads)
therefore remains a warning. Distinct client IPs do not cover the
[shared-IP limit](../docs/AUDIT_FINDINGS.md#v12-wallet-provider-capacity).
Browser, reorg, lineage and sustained-load checks remain open. No public
transactions, deployment, sealing, signer or service adoption.

## V12 binding reads

**13 December 2026 · P05 and P17–19 remain open.** The opt-in reader
reduced individual chain-ID POSTs from **2,199 to 1,024 per wallet**
(53.4%). Both isolated Ubuntu runs passed under 120 seconds. Most of the
benefit here is fewer network round trips. The fixture used local sockets.
[Checks and hashes](../evidence/v12-binding-reads-20261213/INDEX.json) ·
[Ubuntu receipts](../evidence/v12-binding-reads-20261213/RUNS.json) ·
[package](../evidence/v12-binding-reads-20261213/MANIFEST.json) ·
[operator procedure](../docs/OPERATOR_MANUAL.md#qualify-v12-wallet-reads-on-ubuntu).

| Compared with [H2 and H1](#v12-royalty-ledger-reads) | Upstream POSTs | RPC methods | Chain-ID POSTs including groups | Elapsed | Final age | Time left |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| J2 · one owner of 1,000 NFTs | 8,472 → 6,042 | 38,940 → 31,654 | 4,271 → 3,056 | 61.768 s | 62.163 s | 57.837 s |
| J1 · four owners of 250 NFTs each | 26,688 → 16,968 | 119,760 → 90,616 | 13,484 → 8,624 | 94.212 s | 94.543 s | 25.457 s |

**Where the savings come from.** Every upstream data row still gets
a matching chain check before submission to the same endpoint. Independent
chain guards remain. After runtime, identity and seal verification, a
[pinned read program](../frontend_api/read_batch/WalletBindingBatch.sol)
uses 105 bounded STATICCALLs on 23 reviewed roles in one canonical
`eth_call`. The 105 logical charges and individual link comparisons remain.
Across 35 requests this saves 3,640 calls per wallet. Sharing three
identical reads inside the initial protocol request saves three more.
Matching chain rows fall by the same 3,643. For J2 this means 15,862
chain-ID methods, including grouped ones. For J1 the total is 45,448.
Further grouping covers verified custody, geometry, card, currency and
earnings reads. No chain ID or live balance carries over to another request.

**What matched.** New source-bound checkpoints and 93 runtime pins per
fixture. All five clients passed 35/35 GETs including 17 earnings pages,
66 descriptors, 86,400 seconds, eight cards and final canonical checks.
The harness separately verified 602 raw getters per client. Per-owner
inventory digests, LP and claimable ETH totals, block 99 and final head
110 match the prior receipts. Each scenario totals 2,500,000 synthetic
USD in LP and 96,000 wei claimable. Both main and residual were present.
Maximum API request times were 3.110 and 4.552 seconds for J2 and J1.
API memory peaked at 137,494,528 and 370,089,984 bytes under 512 MiB.
All memory event counters stayed zero. Both private units were removed.

**Evidence boundary.** Seven new Python checks passed, covering
admission, equivalent reads, ordering, preflight, budgets, code and seal
failures, later link corruption and conditional financial inputs. The
updated builder reproduced all three of its artifacts. Disposable Anvil
matched 105 direct synthetic getters and rejected an altered plan,
wrong chain or arguments and five final-row faults. The Ubuntu RPC
fixture models the helper responses. Neither run establishes gas or
sender independence for the actual deployed contracts. Earlier
[provider screens](#v12-ubuntu-rpc-benchmark) cover the first three
programs only. No public traffic, transactions, deployment or adoption.

**Remaining capacity.** At zero initial age, J2 needs 50.35 POSTs and
263.79 methods per second. J1 needs 141.4 POSTs and 755.14 methods per
second across four distinct clients (rounded up). With lab work held
fixed and one serial stream per client, only about 9.57 and 6.00 ms
extra per POST remain. Extrapolating the previous four Pinax samples
at 108.65 ms gives roughly **111 s for just the individual chain checks**
per wallet. This is a sensitivity estimate. It excludes grouped checks,
data, computation and initial age. Qualify all four programs against
actual contracts and measure a nearby archive service under the full
workload. Shared-IP admission, reorgs, lineage, sustained capacity and
browser adoption remain separate. No downstream or financial limits changed.

## V12 Ubuntu RPC benchmark

**13 December 2026 · P05 and P17–19 remain open.** Of nine public
Robinhood endpoints sampled from Ubuntu, Pinax passed the complete RPC
compatibility check. No endpoint qualified for a complete wallet within
120 seconds. No private service was provisioned or measured.
[Measurements and model](../evidence/v12-rpc-benchmark-20261213/INDEX.json) ·
[12 receipts](../evidence/v12-rpc-benchmark-20261213/RUNS.json) ·
[exact sources and isolation](../evidence/v12-rpc-benchmark-20261213/MANIFEST.json) ·
[operator procedure](../docs/OPERATOR_MANUAL.md#screen-a-robinhood-wallet-provider).

| Public service | Scope | Attempted POSTs | Result |
| --- | --- | ---: | --- |
| Pinax | Wallet compatibility | 32 | All 16 checks passed, 122 RPC methods, median 312.8 ms per POST |
| Robinhood | Wallet compatibility | 22 | Passed 10 checks, historical height and token group refused |
| PublicNode | Headers only | 8 | Passed, median 71.0 ms |
| NodeFlare | Headers only | 8 | Passed, median 73.7 ms |
| dRPC | Headers only | 8 | Passed, median 81.5 ms |
| SwiftNodes | Headers only | 8 | Passed, median 195.9 ms |
| BlockMachine | Headers only | 2 | RPC error reading genesis |
| BlockReq | Headers only | 2 | RPC error reading genesis |
| Tatum | Headers only | 6 | HTTP 429 at anchor, stopped |

**What passed.** Pinax checked chain 4663, genesis, current and archived
state including pinned code, two missing-hash refusals, one historical
pool event, the original anchor at 136,774,219 and the advancing head.
The three read programs ran against precompiles with independently checked
outputs and expected refusals. The new royalty group checked 455 words
in three modes for 65 registry entries. The largest sampled helper group
was six earnings calls, 49,913 request and 47,857 response bytes. Pinax
finished in 46.824 s including deliberate pacing, at anchor age 43.686 s.
That measures the compatibility check only. The first two groups on
Robinhood matched Pinax byte for byte on the checked outputs. The old
header succeeded but the state group at 135,824,072 failed. Individual
member and cause are unknown. Retain the [earlier refusal](#v12-robinhood-wallet-rpc)
as a separate observation.

**Why stop at headers elsewhere?** Public plans have different
restrictions on [historical access](https://robinhood.publicnode.com/),
[batch size](https://drpc.org/docs/howitworks/ratelimiting),
[method quotas](https://nodeflare.app/docs/rate-limits) and
[request rate](https://swiftnodes.io/public-rpc/robinhood-chain).
These small samples establish neither deep history nor sustained capacity.
All calls were paced at least 1.5 s apart. No quota rotation, fallback,
live wallet load or paid service was used.

**Connection cost.** Three further eight-POST samples kept a single
verified TLS connection open. For individual chain ID checks the mean
times in ms, excluding deliberate pacing, were as follows. Connection
setup is included in the ordinary client and recorded separately in
the persistent experiment. Different runs may reach different backends.

| Provider | Ordinary client | Same connection, four checks | Initial connection |
| --- | ---: | ---: | ---: |
| Pinax | 310.49 (9) | 108.65 | 223.40 |
| PublicNode | 70.03 (4) | 34.41 | 34.38 |
| NodeFlare | 74.33 (4) | 34.26 | 36.53 |

**Earlier capacity estimate.** These [H2 and H1 counts](#v12-royalty-ledger-reads) predate [J2 and J1](#v12-binding-reads).
At one serial stream per active client, even a zero-age start with no
other work gives the following budgets. The last column instead holds
the earlier lab costs and initial age fixed and spreads the remaining
time across every POST. These are planning estimates, not measured quotas.

| Workload | HTTP POSTs/s | RPC methods/s | Ideal mean per POST | Extra time per POST over lab |
| --- | ---: | ---: | ---: | ---: |
| One owner, 1,000 NFTs | 70.6 | 324.5 | 14.16 ms | 6.68 ms |
| Four distinct clients, 250 NFTs each | 222.4 | 998 | 17.99 ms | 3.50 ms |

Each grouped read has a matching chain check of equal size. Subtract
the non-chain method count from the chain method count to get standalone
checks. Add that difference to unbatched POSTs and halve to get individual
chain POSTs. Both fixtures yield 2,199 per wallet. At the observed Pinax
persistent mean those requests alone would take **238.93 s** per serial
stream. This extrapolates four measurements. No full public journey ran.
A provider must also absorb bursts, compute billing, confirmations and
real contract execution. Four views on the same downstream IP have a
[separate admission constraint](../docs/AUDIT_FINDINGS.md#v12-wallet-provider-capacity).

**Decision at this revision.** Reduce serial round trips in the isolated reader and
check a regional archive trial against the full traffic envelope before
selecting a plan. Reconcile all raw values, chain checks, history and
final proofs. Keep the 120 s deadline. A faster header alone cannot
qualify a wallet. Eight new offline methods and two affected compatibility
paths passed. All 12 transient units were removed. The production client,
wallet, contracts, services and limits are unchanged.

## V12 royalty ledger reads

**13 December 2026 · P05, P17–19 · isolated pass, provider open.**
[Checks and hashes](../evidence/v12-royalty-reads-20261213/INDEX.json) ·
[Ubuntu receipts](../evidence/v12-royalty-reads-20261213/RUNS.json) ·
[source manifest](../evidence/v12-royalty-reads-20261213/MANIFEST.json) ·
[operator procedure](../docs/OPERATOR_MANUAL.md#qualify-v12-wallet-reads-on-ubuntu).

The optional `wallet_royalty_batch` reader replaces repeated individual
RPC methods for the registry and three cohort getters with fixed, read-only
constructor calls. Each wallet still requires 8,645 ledger results. Each
of the 67 calls has its own chain check and canonical hash. They replace
8,578 `eth_call` requests and their chain probes per wallet. Untrusted token
code, decimals, pending balances and per-NFT payouts remain on the existing
paths. The raw eligible count reconciles replay. The effective count checks
card eligibility at royalty opening. Neither can stand in for the other.

| Ubuntu 24.04 case | RPC methods including chain checks | `eth_call` | Upstream POSTs | Elapsed | Final snapshot age | Peak API bytes |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| H2 · one owner of 1,000 NFTs | 56,096 → 38,940 (−30.6%) | 24,311 → 15,733 | 9,536 → 8,472 | 62.739 s | 63.366 s | 138,174,464 |
| H1 · four owners of 250 NFTs each | 188,384 → 119,760 (−36.4%) | 79,244 → 44,932 | 30,944 → 26,688 | 96.081 s | 96.680 s | 370,954,240 |

Compared with [G2 and G1](#v12-grouped-deployment-and-account-reads) at
[the prior revision](https://github.com/ABEF/AAA/tree/a5952c52cd329d87537fd4442f1d0dd78a1af236),
inventory hashes, summaries, final depth and coverage match. Both cases
sum to 96,000 claimable wei and $2,500,000 of synthetic marked LP across
two physical legs. Each wallet passed 35 requests, all 17 pages across
66 descriptors, all 86,400 seconds, eight card pairs and 602 independent
getter comparisons. Code reads, head and header counts matched exactly.
The two fresh checkpoints bound 36 semantic files and 93 runtime targets.
The capsule has 78 runtime and 90 fixture files. Both temporary units
exited cleanly with zero memory events and were verified removed.

**Evidence boundaries.** Ubuntu used synthetic ABI responses from an
independent decoder. A separate disposable Anvil with a synthetic ledger
override executed the actual compiled helper. All 455 words matched direct
getters. Fifteen final-row faults and six invalid selections reverted.
The backend also rejects duplicate currencies. Six new Python methods
covered identity, wrong chain, malformed or conflicting data, replay and
request bounds. Both outputs of the changed compiler tool reproduced
exactly. No unchanged suites ran. No V12 protocol contract changed.

**Opening boundary.** A separate Anvil check used the pinned 24,482-byte
V12 royalty runtime template and its compiler storage layout. It exercised
only getters independent of constructor immutables. With three synthetic
currencies and an explicit time override, 63 direct reads matched nine
helper calls. The lagging currency had recorded/effective counts 1/1 one
second before opening, 1/4 exactly at opening and 1/4 after finalization
with a fifth activation. The original header-based attempt failed. A
diagnostic found genesis `eth_call` time 1, too early for a one-hour
cutoff. The final harness verifies EVM time before comparing results.
These are simulated states, without a mint, transfer or allocation write.

This reduces provider requests. The underlying ledger getters still run,
and the two elapsed times are close to G2/G1. At zero other cost, the
average transport allowance would be 14.16 ms per POST for H2 and
17.99 ms for four parallel clients in H1. Actual headroom is smaller.
The earlier Pinax control covered different helpers. Real execution
cost, supported request limits, retained historical state, shared-IP
admission, sustained load, browser integration and rollout remain open.

## V12 grouped deployment and account reads

**13 December 2026 · P05, P17–19 · isolated pass, provider open.**
[Measured runs](../evidence/v12-proof-groups-20261213/RUNS.json) ·
[comparisons and scope](../evidence/v12-proof-groups-20261213/INDEX.json) ·
[reviewed files](../evidence/v12-proof-groups-20261213/MANIFEST.json) ·
[operator procedure](../docs/OPERATOR_MANUAL.md#screen-a-robinhood-wallet-provider).

| Ubuntu 24.04, synthetic RPC | Upstream POSTs before → after | Fewer | Method rows unchanged | Elapsed | Final age / 120 s |
| --- | ---: | ---: | ---: | ---: | ---: |
| G2, 1,000 NFTs in one wallet | 27,920 → 9,536 | 65.8% | 56,096 | 62.872 s | 62.971 s |
| G1, four 250-NFT wallets | 75,680 → 30,944 | 59.1% | 188,384 | 95.990 s | 96.568 s |

Compared with [U7 and U6](#v12-ubuntu-wallet-qualification), every RPC
method count, owner inventory digest and wallet summary matched. The
new opt-in `wallet_proof_batch` groups pinned code, then identity, then
sealed relationships. It also packs independent three-ID helper calls
into a bounded exchange. Reversed replies resolve by ID. Every helper
keeps its 24M field, same hash, exact input digest, shape and inner getter
checks. Consumers still authenticate the original rights. No cross-request
balance reuse. Fewer HTTP exchanges do not guarantee lower per-method fees.

**Measured scope.** The 75-file reader and 90 support files use
[the prior source](https://github.com/ABEF/AAA/tree/c5e92b1527c47d4b59bbd7bfc8e508e389bbd82c)
with six reviewed reader changes. Both isolated cases built new 33-source
checkpoint2 prefixes and reviewed 93 runtime targets. Each wallet passed
35 GETs, 66 descriptors, 17 earnings pages, eight card pairs, 602 independent
getter comparisons and a complete 86,400-second window. Each case summed to
96,000 claimable wei and 2,500,000 USD of marked fixture LP across the two
physical legs. Maximum API memory was 137,154,560 B and 370,688,000 B
respectively under 512 MiB. No memory events. Both labs and the separate
provider unit were verified inactive and removed.

**Actual Robinhood transport.** Pinax passed 14 controls from Ubuntu in
41.020 seconds including pacing. At block 136745506 five summary helpers
returned the expected records. At 135824072 six earnings helpers returned
the expected records, including a one-ID tail. These are fixed precompile
checks. The historical group tests execution context. The earlier
[historical token reads](#v12-robinhood-wallet-rpc) have separate evidence.
Neither proves full deployed balances, retention at every height or maximum
EVM load. The public check used 28 POSTs and 78 method rows. The median
POST took 299.974 ms excluding pacing. No public workload ran.

**Capacity decision.** Even before tip age or local work, G2 allows only
12.584 ms average serial wait and G1 allows 15.512 ms assuming balanced
streams. At these counts the 120-second window needs at least 79.47 or
257.87 POSTs/s respectively, and 467.47 or 1,569.87 method rows/s. With
other observed timings fixed the added wait margin is only 5.98 or
3.03 ms per POST. These are sizing calculations. Pinax is unsuitable for
this pairing on the measurements. A shared archive service can qualify
if it meets the same requirements. No provisioned regional endpoint
was supplied. [Remaining gates](../docs/AUDIT_FINDINGS.md#v12-wallet-provider-capacity).

**Focused checks.** Fourteen new methods passed across helper grouping,
deployment parity, profile gates, refusal and private-file handling. One
initial test expected rejection after the first code group. The corrected
assertion verifies both code groups complete before any getter runs.
Review also caught an import that could obscure public HTTP refusals.
The revised wrapper passed the affected public refusal method and private
refusal check. The new private path additionally checks archived code and
decimals. The published receipt pins the public probe as executed before
those wrapper corrections. No unchanged suites ran. No provider, live
service or site adoption, public transaction, deployment or sealing.

## V12 Robinhood wallet RPC

**13 December 2026 · P05, P17–19 · production provider unqualified.**
[Public receipts](../evidence/v12-provider-20261213/RUNS.json) ·
[exact sources and capacity calculations](../evidence/v12-provider-20261213/INDEX.json) ·
[runbook](../docs/OPERATOR_MANUAL.md#screen-a-robinhood-wallet-provider).

Pinax passed all 14 compatibility checks from an isolated Ubuntu process.
The main Robinhood endpoint returned HTTP 403 on the first chain check
from both Windows and Ubuntu. That is an access result for these clients.
Neither endpoint qualifies for the complete V12 wallet.

| Pinax mainnet check | Observed result |
| --- | --- |
| Identity and freshness | Chain 4663, pinned genesis, anchor 136725850, initial tip 136725861, final tip 136726148. Same numbered header on final read. Final age 38.088 s. |
| Hash selection | ArbSys returned the requested height at the anchor and block 135824072, 100,564 s earlier. Both canonical decimals batches returned 18 for ZZZ and the wrapped probe token. Unknown hash explicitly refused for call and code. |
| V12 grouped transport | 16 chain checks followed by 16 code reads. Seven independently pinned runtimes and nine empty-code controls. Data reply 174,841 bytes. |
| Summary helper | Actual constructor-only `eth_call` with the 24M field. SHA-256, RIPEMD-160 and deliberate unavailable rows matched all 3,008 expected bytes. The ordinary decoder and request cache processed three test IDs. |
| Timing | 28 HTTPS POSTs, 62 method rows in 40.834 s including 1.5 s pacing. Excluding pacing, minimum 294.291 ms, median 315.821 ms, mean 329.199 ms. |

The old [earnings helper witness](../evidence/wallet-f6-20261127/provider-current/provider-current__RESULT.json)
keeps its original scope. This new check used no state overrides or real
NFTs. The gas field does not prove 24M execution capacity. A historical
block does not establish log completeness, reorg handling or failover.

**Why full load stopped here.** Reuse the [U7 and U6 counts](#v12-ubuntu-wallet-qualification).
Each worker waits for its upstream response. With zero initial block age,
zero local cost and perfectly balanced streams, the maximum average wait
is `120000 × streams / POSTs` milliseconds. Actual budgets are tighter.

| Existing workload | POSTs / RPC rows | Minimum average POSTs / rows per second | Ideal mean wait ceiling |
| --- | ---: | ---: | ---: |
| U7, one stream | 27,920 / 56,096 | 232.67 / 467.47 | 4.298 ms |
| U6, four streams | 75,680 / 188,384 | 630.67 / 1,569.87 | 6.342 ms |

Even the fastest sampled request exceeded both ceilings. This screen
rejects the current endpoint and transport pairing for launch. It does
not measure sustained capacity. No public load campaign ran. The next
experiment needs a nearby dedicated archive endpoint or substantially
fewer sequential calls, with [unchanged acceptance gates](../docs/AUDIT_FINDINGS.md#v12-wallet-provider-capacity).

Five new offline methods covered access refusals, incorrect identity or
expiry, substituted history, ambiguous hash errors and code mismatches.
Both temporary Ubuntu units were inactive, absent and had no main PID
afterward. No existing suites, live services, credentials, wallet data,
transactions, deployment or sealing were involved.

## V12 Ubuntu wallet qualification

**13 December 2026 · controlled read-only pass · production NOT APPROVED.**
[Measurements](../evidence/v12-ubuntu-20261213/RUNS.json) ·
[scope and hashes](../evidence/v12-ubuntu-20261213/INDEX.json) ·
[reader manifest](../evidence/v12-ubuntu-20261213/MANIFEST.json) ·
[procedure](../docs/OPERATOR_MANUAL.md#qualify-v12-wallet-reads-on-ubuntu).

| Final reader on Ubuntu 24.04 | Successful GETs | Elapsed | Final snapshot age / 120 s | RPC POSTs | Peak API memory / 512 MiB |
| --- | ---: | ---: | ---: | ---: | ---: |
| U7, one wallet holding 1,000 NFTs | 35/35 | 71.447 s | 72.069 s | 27,920 | 137,076,736 B |
| U6, four simultaneous wallets with 250 NFTs each | 140/140 | 110.499 s | 110.520 s | 75,680 | 370,778,112 B |

One collection per case, 1,000 distinct V12 IDs, one main and one residual,
equal shares, 600/300/100 activated NFTs by rarity. The real SQLite reader
consumed a synthetic 6,400-event history, checkpoint at 21 and suffix through
99. Each new checkpoint has 33 semantic pins. Each catalogue verified 93
runtime targets. The isolated API ran the 75-file reader separately from
90 fixture/support files, with four spawn workers, unchanged admission,
25/30 s limits, 1,024 calls, 2,048 POSTs, bounded canonical cache and final
depth checks. Longest U6 request 4.980 s. No memory events or surviving API
processes. All seven transient labs were verified inactive and absent.

Each owner verified a complete summary, 17 earnings pages and eight detail
and earnings pairs. LP credits per NFT per LP asset were 64 individual
plus 8 collective all time and 48 plus 6 for the last 86,400 seconds.
Royalties per admitted currency were 16 and 9 respectively per rarity
weight. The 66 descriptors cover ETH and ZZZ for LP, with ETH shared by
both ledgers and 64 additional royalty tokens. Missing USD inputs remained
unavailable. The four summaries sum to the same 96,000 claimable wei and
2,500,000 USD of marked fixture LP as the single wallet. Each client also
compared 602 plain getters against the same controlled transcript and
rechecked the anchor. These prove the reader against the fixture, not the
truth of an external provider.

**Progression.** U1 lacked a dynamically imported test helper. The corrected
scalar baseline U2 took 95.265 s for one owner. U3 and U4 expired at 76 and
107 of 140 successful GETs. U4 compacted immutable checkpoint keys and equal
cohort sets, avoided repeated JSON sizing and used private checked-hash
bytecode. U5 grouped asset and cohort reads and completed in 118.859 s.
U6 also grouped card getters and hardened malformed-group refusal. U5 and
U6 executed the same 188,384 RPC method calls including chain checks. POSTs
fell from 102,752 to 75,680. U2 and U7 both used 56,096 method calls.
These are finite observations, not isolated causal estimates. No test
overwrites an earlier refusal. Fifteen new focused Python methods passed
across the changes. Two fixture setup errors preceded the corrected
admission check. No unchanged suites ran. The refreshed [workload inventory](../evidence/v12-ubuntu-20261213/INVENTORY.json)
differs only in Python digest and counts. No economic or contract change.

**Limit.** RPC data and read constructors were simulated on loopback.
The V12 package derives from [0651a0a2](https://github.com/ABEF/AAA/tree/0651a0a24ad19cd09bfd0a8bc5904b44d7af94ec)
plus the pinned overlay. It cannot certify a live chain, public ingress,
browser journey or sustained load. U6 had just 9.480 seconds left on a
fresh block. [Outstanding provider and workload gates](../docs/AUDIT_FINDINGS.md#v12-ubuntu-wallet-reads)
remain. No adoption, signing, public transactions, deployment or sealing.

## V12 backend integration

**13 December 2026 · source candidate · production NOT APPROVED.** Based on
[851dfd02](https://github.com/ABEF/AAA/tree/851dfd02733d534d4b85ae092fe069aeaf093475).
[Focused evidence](../evidence/v12-backend-20261213/INDEX.json) ·
[workload inventory](../evidence/v12-backend-20261213/INVENTORY.json) ·
[operator procedure](../docs/OPERATOR_MANUAL.md#prepare-a-v12-backend).

| Area | What changed and what was checked |
| --- | --- |
| P17 identity and portfolio | Require the explicit V12 profile, all pinned roles, canonical domain and fixed order. Verified the full 1,000-row Solidity table offline. Checked confirmed protocol and last-assignment reads without VRF. Independently deriving the original ID closes a gap where swapped IDs could agree with both mapping getters, owner and rarity. Reject ordinals above minted supply, a wrong activated weight, mixed profile pages and orphaned snapshots. |
| P12 / P17 financial reads | Controlled contract replies and SQLite cover two LP legs, transfer, missing USD, an unreadable currency and partial principal return. A joined three-NFT scenario has 199 and 200 shares plus a dormant NFT. Principal of 19 wei and 201 raw ZZZ units resolves to (9,100) paid and (10,101) outstanding. Exited holders retain reward rights. Wallet and individual earnings agree without counting principal. |
| P18 earnings and recovery | Built a fresh 20,632-byte checkpoint2 at block 21 and replayed the suffix through 99. Current-owner wallet, per-NFT and collection results reconcile with full SQLite replay. The 86,400-second window includes its upper bound only. A shorter history, changed block after parent admission and mismatched peer fail. Also checked restored history with an external catalogue and synthetic two-epoch checkpoint3 using substituted lifecycle/getter replies. |
| P11 / P19 preparation | ETH activation, ZZZ growth and exact approval bind the private read digest. A quote inconsistent with actual settlement was previously accepted by trace review. V12 checks exact balances, range, route, signed deltas and plan stability. Owned LP and original-currency claims include direct and planned batches. Website mint drafts remain unavailable. Tested active B/C/D, park, residual close, resume and four collective return operations with the assembled source catalogue and synthetic chain 4663 replies. |

**Verification scope.** 36 new methods and two directly affected profile
checks passed. An impossible supply initially failed inside the fixture. The
corrected test injects the malformed response into the reader. A preliminary
inventory correctly detected drift after final trace edits. The refreshed
inventory differs from the earlier operator inventory only in Python digest
and counts. The fixtures use real backend code, synthetic RPC data and local
SQLite. The 1,000-row table check is not a 1,000-NFT service workload.
No Solidity, economics, authorization, signer, deployment, sealing, service,
existing journal or prior checkpoint changed. No unchanged suites ran.

**Follow-through.** [The private Ubuntu rehearsal](#v12-ubuntu-wallet-qualification)
covers the maximum original snapshot with a synthetic provider. Match real
runtime, provider, event coverage and separate consumer evidence before
adoption. Require real traces, fees and operator wallet approval before use.
The active keeper and recovery tools still need their own matching release.
See [remaining findings](../docs/AUDIT_FINDINGS.md#v12-backend-follow-through).

## V12 operator and keeper review

**13 December 2026 · NOT APPROVED.** Follow-through from
[1d70314b](https://github.com/ABEF/AAA/tree/1d70314b08e15e75588b57ee2ffb84964b4d5785).
[Scope and focused checks](../evidence/v12-operations-20261213/INDEX.json) ·
[workload inventory](../evidence/v12-operations-20261213/INVENTORY.json) ·
[remaining decisions](../docs/AUDIT_FINDINGS.md#operator-and-keeper-follow-through).

| Package | Source improvement and evidence | What it cannot establish |
| --- | --- | --- |
| P11 | The [V12 call sheet](../docs/V12_CALLS.md) joins 948 functions, 40 constructors and 13 receivers to the actual capsule ABI, compiler declarations, selector or entry kind, ordered inputs, outputs, value, caller and example. Checked the seven keeper modifiers and the reviewed inline and delegated management exceptions. New offline review provenance covers 80 management and bootstrap layouts. SeaDrop configuration keeps its own sale commitment. | No blanket execution proof. A typed record can still contain stale ticks, an unauthorized sender or unsafe amounts. Require actual authority, live simulation and receipt review. |
| P12 / P17 | A 25% share could be shown the full bucket when a second view repeated the same wrong amounts. Added independent per-asset cumulative allocation, coverage, paid, backing and repeat-simulation checks. A same-anchor API settlement read per funded allocated bucket checks custody and allocation, bounded to four per request. | An isolated middle ordinal can be within one unit of its ideal share. Exact attribution requires the prefix or full assigned cohort. A count alone cannot identify paid NFTs. No change to contracts, ownership or economic rights. |
| P20 / P21 | [Read-only V12 keeper review](../docs/OPERATOR_MANUAL.md#inspect-v12-keeper-decisions) verifies reciprocal pins even for empty buckets. Corrected address alias confusion and rejection of incompatible markers. Legacy journal diagnostics now parse bounded stable bytes, rejecting duplicates and ambiguous input. | V12 has no approved journal, simulation, live scheduling, recovery or health release. Old releases retain their matching evidence and pending debt. No service adoption. |
| P22 | Earlier sale checks admitted known collisions involving renderer and fee recipient, Vault and manager, bootstrap and ZZZ, or governance and Permit2. Now refused. [Binding review](../docs/PRODUCTION_PREFLIGHT.md#companion-binding-check) links 39 instances, all 16 bootstrap modules, six canonical domains, reciprocal references, known grants, network dependencies and both payload pieces. | Synthetic RPC with V12 ABI and payload. The separate schema 3 pass does not verify sale state, unknown grants or a full deployment. Require both plans at one anchor, complete event history and deployment-specific readback. |

**Verification.** 41 distinct focused Python methods across the affected waves
(6 review, 8 observer, 11 keeper, 12 management, 4 API). Additional finite
checks covered 18 known-address substitutions, 6,048 valid payout combinations
and six historical fixture projections. Corrected a test mutation which had
left its pin unchanged. Preserved negative findings before correction. The
[previous package evidence](../evidence/v12-audit-20261213/INDEX.json) retains
its original scope. Only the Python file count, definition count and digest
changed in the workload inventory. The API source change requires a fresh
reviewed checkpoint and compatible catalogue before hosting. Changed keeper
hashes require matching writer, health and recovery release review. No old
package, journal or snapshot was relabeled. No unchanged suite, public
transaction, deployment, sealing or service change.

**P03–05 and P14.** At chain 4663 block 136674072, the
[Robinhood RPC](../evidence/v12-operations-20261213/RPC.json) and
[Pinax](../evidence/v12-operations-20261213/PINAX.json) matched the block hash,
slot, manager, 18 ZZZ decimals and zero *active* liquidity for the test pool.
This does not determine out-of-range deposits. [Dependency reads](../evidence/v12-operations-20261213/DEPENDENCIES.json)
confirm the Position Manager links to PoolManager and Permit2. Pinax returned
a getter trace and a historical read 94,614 seconds earlier. The network RPC
refused tracing and the 100,000-block-old state read. See [fee limits](../docs/ROBINHOOD_GAS.md#v12-provider-screen).
No production venue was selected, and independent feeds, executable depth,
actual V12 fees and sustained provider history remain open.

The official endpoint matched the pinned 21,081-byte SeaDrop runtime. Pinax
confirmed its size. [Studio's standard stages](https://docs.opensea.io/reference/save_drop_edits)
still reject Merkle presales. Runtime presence cannot prove publication or
checkout. Keep the existing TEAM and ALLOWLIST terms and PUBLIC rollover
rules until [platform evidence](../docs/OPENSEA_MINT.md) resolves P14.
No platform edit, sale or wallet operation was attempted.

**Follow-up.** The [V12 backend](#v12-backend-integration) now has targeted
coverage of these projection and management cases. Reconcile authority events
through the intended pre-seal anchor before relying on any positive role reads.

## V12 package review

**13 December 2026 · NOT APPROVED.** Reviewed the fixed-artwork V12 candidate
from [ec0335fa](https://github.com/ABEF/AAA/tree/ec0335fab4cee5ccab9188912b3d1e4e2c09be8c)
and [website f4e5dcb](https://github.com/ABEF/AAA-website/tree/f4e5dcbebf9e2683331526a624aaa6ca3d2ba7a7).
[Evidence and focused commands](../evidence/v12-audit-20261213/INDEX.json) ·
[package owners and arithmetic](../evidence/v12-audit-20261213/CHECKS.json) ·
[build inventory](../evidence/v12-audit-20261213/INVENTORY.json) ·
[remaining findings](../docs/AUDIT_FINDINGS.md#v12-decision-update).
All 83 tasks have a roadmap owner. Review covered all 23 packages at different
depths. The [workload map](../docs/WORKLOAD_COVERAGE.md#fixed-artwork-v12),
[operator manual](../docs/OPERATOR_MANUAL.md) and
[V12 function delta](../profiles/fixed-artwork/FUNCTIONS.md) describe the
operation surfaces. An inventory entry is not an individual execution or
line-by-line assurance. No Solidity, permissions, NFT entitlements, transaction
limits, public signing or live environments changed.

Read the matrix at its stated revision. Later [backend integration](#v12-backend-integration)
and [operator checks](#v12-operator-and-keeper-review) supersede earlier
missing-source observations. Original performance and deployment limits remain.

### Decisions and corrections

1. **Launch blocker, checkout.** Started with [standard Studio](../docs/MINT_INTEGRATION_QUALIFICATION.md#v12-checkout-decision).
   Preserve Merkle TEAM and ALLOWLIST. A public checkout can be checked
   independently. Neither the usual signed-ticket price floor nor a simple
   supply limit guarantees our exact three-phase terms. A partial response
   can never become a complete review through missing fields, a changed flag
   or reuse of its hash. Get unsigned original evidence before adopting a path.
2. **High consequence before irreversible setup.** The previous build recorder
   could accept different same-length bytes. It now checks exact V12 identity
   around compilation, including every row. The former offline constructor validator
   accepted all 31 known targets as keeper or guardian and 24 as recipient.
   The V12 planners now refuse these substitutions, including additional
   known children and configured sequencer where visible. The pre-seal plan
   also rejects release of unused TEAM slots and known paid-recipient collisions.
   Guardrails apply to these tools. A raw contract call can bypass tooling.
3. **Incomplete setup evidence.** The optional [extended observer](../docs/OPERATOR_MANUAL.md#extend-the-sale-check-to-policy2-and-lp-bindings)
   verifies 19 runtime pins, 14 additional Policy2 reads and 45 or 46 LP and
   authority reads depending on shared bootstrap/governance. It compares
   revisions, policy fingerprints, gas controls and the supplied commitment
   at one canonical anchor. It checks both LP books and child, token identity,
   keeper enrollment, converter links and zero allowance. It cannot certify
   event completeness, swap execution or sealing. A missing deadline stays interim.
4. **Incorrect reporting during holder return.** A contradictory Ready row
   could pass aggregate checks and appear paid with neither asset assigned.
   In `ZZZMigration.sol` distribution skips empty rows. The three new Python
   negative controls reproduced acceptance before correction. API, management
   preparation, shared inventory and [website source](https://github.com/ABEF/AAA-website/commit/46ed375e5042dc6294c5297aca4ca6d03541ed0e)
   now reject paid-zero. With 201 equal shares of 100 raw ETH units and 200
   raw ZZZ units, a zero row can exist even when totals balance. It remains
   unpaid. Either single positive leg is valid. No on-chain principal moved.

### Coverage and next proof

| Package | Checked scope and result | Owner and next acceptance evidence |
| --- | --- | --- |
| P14 OpenSea | **New offline checks.** All 10,521 partial-fill count pairs. A supply-only solution overreleases in 10,020. Shared inclusive endpoints overlap. Exact signed-ticket payment can exceed a price floor by one wei. PUBLIC has a distinct schema 2 and digest. | Operator and OpenSea to supply supported Robinhood publication, caller authority and authentic original staged requests and responses. Verify gross, fee, net and receiver settlement. |
| P01 Identity | **Checked.** Reassembled the pinned 106-file capsule from V10 plus overlay. Mint3, Policy2, payload7 and canonical V12 remain distinct from root, V10 and V11. Only Python digest and named count changed in the new inventory. | Release owner to pin the full proposed runtime, settings, operators and dependencies. |
| P02 Build | **Corrected and checked on retained streams.** 101 production Solidity inputs, 49 size rows. Vault has 32 runtime bytes left, MigrationBudget 69 and RoyaltyRewards 94. Reviewed compiler exposure below. | Build owner to reproduce the final exact build independently, review fresh dependency advisories and run matched static admission before freeze. |
| P03 Prices | **Inspected.** Placement uses venue spot. Independent valuation needs actual distinct ZZZ risk. The recorded shared feed path and failed timestamp qualification remain insufficient. | Market operator to supply two reviewed exposures, token scale, sequencer, freshness, update and disagreement evidence at coherent blocks. |
| P04 Liquidity | **Inspected.** Deferred launch pool. Historical selected pool without active depth and synthetic substitutes supply no launch liquidity proof. Same-reference execution snapshots still require downstream consistency. | Operator to choose the pool and qualify actual usable depth excluding both owned ranges, both directions, hooks, live fees, approvals and post-close quotes. |
| P05 Network | **Reused with limits.** [RPC and gas history](../docs/ROBINHOOD_GAS.md) preserves refusals and older exact-state experiments. Header access cannot certify state retention. | Infrastructure owner to demonstrate archive, estimates, trace, finality, outage and full posting plus execution cost at matching V12 predecessors. |
| P06 Workloads | **Inventory checked.** Earlier Q03/MW01 includes 27,622,400 padded gas and a selected 6,494,308 mixed claim batch. No transfer of gas acceptance to V12. | Reconcile changed runtime paths under 32M including the full 20% padding, maintenance 24M with 25%, claims 12M with 20%, including faulty currencies, recovery, dense work and actual providers. |
| P07 Contributions | **Source and integer screen.** `ZZZContributionPricing.finish` uses upper input for net NAV and marginal deployed floors. $100/$103 bounds give $99.91 at 3%, while a separate 2% venue guard can require $100.94 net. Correct refusal can occur with valid feeds. | Market owner to measure feasible spreads, idle, existing LP repricing, entrant-only placement and one↔two-position transitions with the chosen pools. Keep all floors. |
| P08 Harvest | **Inspected.** Separate actual fee harvest from 80/10/5/5 split, same-NFT ZZZ conversion, reserve reinvestment and fixed-ZZZ burn. The new observer proves only selected preconditions. | Verify actual routes and both-position fee deltas. Resolve CF-DEP-01 for admitted token, Permit2 and periphery behavior before relying on late-fee classification. |
| P09 Royalties | **Inspected.** Original currencies, activated weights 1/2/3, opening at final end + 3,600 seconds, zero cohort and failed currency cohorts remain. [ERC-2981](https://eips.ethereum.org/EIPS/eip-2981) quotes do not establish actual receipts. | Reconcile real marketplace settlement, registered currencies and opening sync. Verify actual payout receipts and faults for the approved capacity. |
| P10 Strategy | **Inspected.** Same-side 85% threshold, 600s sampling, 300s maximum gap, 240s polling, 12h initial floor and 60–300s service delay. Price reversals between observations remain possible. Repeated geometry writes can mark a replacement pending. | Keeper owner to reconcile receipt, revision and pending state before any retry. Verify actual inclusion delays, price disagreement, post-close routes and adversarial execution costs. |
| P11 Authority | **Corrected.** Preserved shared roles where permitted, blocked known address collisions and added a readback for pre-seal enrollment. Emergency economic exceptions remain manual. | Governance to prove control, contract-wallet execution, receiver behavior, revocation, successor readiness and actual transaction envelopes. |
| P12 Holder exit | **Corrected.** Payment is a per-NFT fact. Reconcile positive original amounts even with balanced totals. A gas break before the next ID can leave no deferral event. Owner fallback in Ready does not require prior rejection. | Operator to reconcile every snapshot, ordinal, unpaid ID, receipt and both remaining totals. Qualify maximum batches and rejecting receivers in isolation. Never exercise terminal exit on launch funds. |
| P13 Handoff | **New arithmetic**, plus prior three-NFT commit and funded abort. At 1,000 NFTs and ETH + 16 royalty tokens the [one-bucket lower bound](../docs/CANONICAL_HANDOFF.md) is 6,054 or 6,078 calls. At 65 currencies it is 18,114 or 18,186. | Governance to budget both branches with actual aliases, escrow compatibility, backing, custody downtime and operator availability. Compact V11 cannot substitute. |
| P15 Assignment | **New cross-check.** Pinned order and decoded traits agree with website catalogue multiplicities across 600 Commun, 300 Rare and 100 Legendary. Public order permits timing preferences. | Operator to verify intended ordering and actual immutable directory before first mint. No VRF dependency on this profile. |
| P16 Content | **New Git evidence.** Four evolution lookups for each of 1,000 slots resolve to 2,168 distinct nonempty tracked files. LP exit keeps activated artwork with distinct status. | Content owner to verify actual bytes, URI, gateway and marketplace [ERC-4906](https://eips.ethereum.org/EIPS/eip-4906) refresh after tier changes and exit. No rendering proof here. |
| P17 Portfolio | **Corrected paid status.** `frontend_api/service.py`, `portfolio_v6.py` and `mint_readiness.py` still contain older mint/Policy1 assumptions. Prior R10 single-owner journey used 35 GETs in 98.23s. | API owner to add exact V12 admission, re-pin runtime, verify canonical reads, mixed owners, residuals and sustained four-way journeys within 120s. |
| P18 History | **Inspected.** `lineage.py` inherits policy expectations across earlier profiles. Three changed controls are runtime dependencies. Preserve old checkpoint identities and the full 86,400-second suffix. | Indexer owner to demonstrate matched original and predecessor profiles, checkpoint review, reorg and restore with identical raw totals. Rebuild where identities change. |
| P19 Wallet | **Source corrected and focused checks passed.** Shared Source9/10 validators refuse inconsistent returns. `deployment-source10.js` retains older mint2/Policy1 pins. Public config stays null and signing Anvil-only. | Product owner to approve a production submission approach separately and verify V12 reads, account changes, exact approvals, recovery and confirmed evolution. No rollout. |
| P20 Keeper | **Inspected.** Monitor, health and compound policy retain earlier version assumptions. Keep pending-first recovery, independent hourly harvest and software-only compound wait. | Keeper owner to prepare a matching source/config release and prove actual loop, interruption, timing and no duplicate send on isolated Ubuntu. |
| P21 Host | **Inspected.** Old recovery bundles and journals keep original pins. Mixed R11 worker evidence is narrower than four complete journeys. Desktop heartbeat stays paused. | Host owner to validate a new kit, off-host restore, fencing, stale backup detection and independent alert delivery. No service adoption or reset. |
| P22 Construction | **Corrected** address and sale guards, optional extended preflight. Existing constructor and sale rehearsals retain their original scope. `production_observer_v15.py` cannot admit the complete V12 graph. | Deployment reviewer to finish profile-specific full-graph admission and separately obtain actual role, code, history and binding evidence before any seal decision. |
| P23 Release | **Blocked.** No independent approval, live evidence or completed release record. | Release owner to close qualification, freeze exact artifacts, obtain independent review and remediate. Require separate closed deployment, sealing and opening decisions. |

### Evidence limits and operating consequences

Reviewed [Solidity advisories](https://docs.soliditylang.org/en/latest/bugs.html)
against the retained 0.8.26 via-IR, Cancun, optimizer runs 1 and disabled Yul
optimizer configuration. For the inspected warnings the optimizer prerequisite
of SOL-2026-10 is absent. The retained AST screen covered 84,466 IDs, 1,325
implemented functions and modifiers including dependencies, 2,033 internal
calls, 72 structs, 39 layouts and two Yul scopes. No unresolved internal
target, recursive array pattern, named-error require or explicit slot
reassignment was identified by that screen. This is a scoped applicability
review. A new compile, comprehensive static rerun and independent audit were
outside these changed checks.

Focused verification used saved compiler bytes, synthetic anchored RPC responses
and genuine getter ABI, offline checkout bodies, new Python exit fixtures and
three affected Node cases. No public call was submitted and no gas spent.
The new [inventory](../evidence/v12-audit-20261213/INVENTORY.json) covers 62
project Solidity files, 948 callable functions, 1,047 implemented definitions,
29 modifiers and 204 Python files with 2,301 named definitions. Counts overlap.
No unchanged contract, keeper or browser campaigns were run. Acceptance of an
individual scoped check never overrides an unsupported profile.

Refresh the reviewed tooling manifest for `zzz_ops/management_exit.py` and
related readers before using new unsigned reviews. Keep served sites, the
Anvil-only signer, current host, old evidence, chains, logs and recovery state
unchanged. No release flag or service setting has been authorized by this audit.

## V12 launch and recovery

**12 December 2026, baseline `29de5520`. Production is NOT APPROVED.**
The fresh build is `fixed-artwork-20261212` (mint3, ProtocolPolicy2, canonical
V12). Reused the reviewed V10 source ancestor plus overlay and exact compiler
output from [the fixed build](#fixed-artwork-at-mint-candidate). Root V11,
earlier VRF approvals/refusals and bitmap test results stay scoped to those
sources. No contract, holder right, loss ceiling or service was changed.

### Standard checkout follow-up

The [12 December comparison](../docs/MINT_INTEGRATION_QUALIFICATION.md#standard-studio-compatibility-review)
checks Studio's documented stages against the pinned SeaDrop implementation.
Its exact ticket payment check leaves discretion above the signer's minimum.
Pursue standard signed presales and public FCFS first to assess potential
development and operational savings. Verify equivalent safeguards before any
replacement decision. V12 still excludes signed presets. Keep Q05 open for Merkle publication,
three original unsigned checkouts and settlement verification. This document
review adds no live platform response, execution result or release approval.
Use the [full audit prompt](../docs/WHOLE_PROJECT_AUDIT_PROMPT.md) to trace
this and the remaining cross-profile risks before adoption.

### What changed and what was checked

- **Sale feasibility.** The [standard Studio limitation](#fixed-artwork-opensea-checkout-qualification)
  still applies. The [capture reviewer](../scripts/review-opensea-checkout.py)
  now binds three original request/response pairs to one manifest and reviewed
  intent. Six focused synthetic cases cover TEAM ×2, delegated ALLOWLIST ×1
  and PUBLIC ×3, exact one-time fee rounding on gross, sender restrictions,
  stage windows, price caps, payment shortfalls, malformed bodies and partial
  results. No project slug, platform-generated checkout or actual payout was
  authenticated. Obtain the supported publication path and genuine unsigned
  captures before relying on OpenSea.
- **Preparation.** The metadata renderer appends a filename directly. The
  unsigned planner previously admitted a nonempty prefix without a directory
  delimiter. V12 checks both the constructor and later one-time root path.
  Five affected Python methods cover invalid roots, unchanged ordering and
  expected controller, helper, policy, canonical and royalty identities.
  Offline setup exposes expected values separately from observations. A valid
  directory syntax does not verify its content, permanence or marketplace cache.
- **Local construction.** In a new, owned Windows Anvil with synthetic arguments
  and controlled native dependencies, 25 creates and 19 bindings yielded 39
  instances. Independently reconciled 44 ordered receipts, 132 preflight reads,
  260 nonce reads, CREATE traces and 124 final state observations from the
  original wire record. Total actual gas was 141,648,812. NFT creation peaked
  at 10,677,595 estimated and 13,346,994 with 25% padding. The deployment
  remained unsealed and unconfigured. The owned node stopped. Four focused
  Python methods also exercise capture tampering and missing/mixed sources.
  [Local evidence and transaction gas](../evidence/fixed-artwork-launch-20261212/INDEX.json)
  includes hashes for retained private captures. No target-chain fee estimate.
- **Configured sale.** The [read-only pre-sale observer](../docs/PRODUCTION_PREFLIGHT.md#v12-pre-sale-readback)
  compares nine runtime identities and bounded getters under one confirmed
  block hash. Three focused Python methods cover compiler ABI, synthetic state,
  interim and set deadlines, reorg, lifecycle, governance and sale mismatches.
  A separate [local configured sale](../evidence/fixed-artwork-launch-20261212/SALE.json)
  then used the pinned 44 setup inputs as prerequisites on a new PID-owned
  Anvil. Eleven new zero-value configuration calls used 1,192,015 gas in
  aggregate. The exact V12 graph and archived SeaDrop bytecode stored a
  synthetic 20/500/480 sale with two payers inserted in reverse order.
  Each of two confirmed block hashes returned nine runtimes and 79 exact
  getter responses. At block 53 the deadline was unset. Block 54 recorded
  the final public end and one-hour offset. Both had mint paused. A separate
  global pause at 55 confirmed the reader did not substitute the head.
  The original draft refused to decode the capture, then adopted the existing
  bounded evidence reader. An initial disposable node stopped on a pending
  first receipt. A fresh lab used bounded same-hash polling. Both stopped.
  Private wire digests and limits remain in the index. This rehearsal
  supplies no live OpenSea data, production authority, finality or fee proof.
- **Rights after replacement.** Two new isolated Forge methods exercise
  [V12 commit and funded abort](../rehearsal/fixed-artwork-v12/RESULT.json).
  Three mints span all stages, two activate with weights 2 and 1, one stays
  dormant and two transfers test original buyer versus current owner. After
  harvesting 2,000 wei, holders retain 1,800, compound and burn retain 100
  each. Transferees collect LP ETH and both royalty currencies on both paths.
  Freeze refused at +3,599s, at +3,600s before synchronization and after ETH
  alone. Full synchronization allowed freeze. A bad header, missing funding,
  incomplete restoration and reopening were rejected. The fourth ordinal
  remains unissued. The rehearsal corrected test-only dependency, private
  flag and integer-width issues. It uses synthetic Access lifecycle flags,
  one mock LP, correlated feeds and mock ZZZ. Local measured steps exclude
  transaction overhead. The 1,000-NFT row budgets are calculations only.
- **Source reconciliation.** The original bitmap workload check refused
  root `src/ZZZCanonicalHandoff.sol` and its old reference pin does not match
  the V11 catalogue. The separate [V12 check](../docs/WORKLOAD_COVERAGE.md#fixed-artwork-v12)
  compares the assembled build to the original Git catalogue. It reconciles
  62 project sources, 39 dependencies, 40 callable contracts, nine internal
  objects, 1,001 callable rows, 1,047 implemented definitions and 29 modifiers.
  Five functions were added, 25 removed and five retained input names changed.
  The [inventory](../evidence/fixed-artwork-launch-20261212/INVENTORY.json)
  also covers 204 production Python files and 2,297 named definitions
  (functions and classes). These counts establish review scope. Static requalification, broad
  V12 consumer admission and independent assurance are outstanding.

No unchanged suites, public transactions, sealing or service adoption.
The 18 focused Python methods and two Forge methods have distinct scopes above.
No relabelling of the historical Q03, F6, V10, V11 or current-site evidence.
The production pool remains undecided. Real independent ZZZ exposures, price
feeds, execution depth, provider capacity and complete fees, role assignments,
live content, keeper and wallet admission and operating recovery remain open.
The general observer still rejects V12. Continue the [launch gates](../docs/ROADMAP.md)
without substituting unapproved inputs or changing the Merkle design.

## Earlier review baselines

The 12 December 2026 V10 launch baseline and V11 maximum screen use AAA
baseline `f1aafadf`. V11 Nitro execution uses `f7d2465a`. Nitro admission
uses `c3c1ca01`, the exact-state follow-through
uses `8618638f`, the posting campaign uses `8b070e67` and the earlier
E18 source review uses `10b52418`.

Reviewed 11 December 2026; Q03 fault/recovery and aged accounting use baseline `a61ee707`; earlier real-control Q03 gas follow-through uses baseline `63bf5415`; bitmap static follow-through uses baseline `83134af1`; CWR07 source follow-through uses AAA baseline `4bd22419` and website baseline `a0a4a4e0`; the R10 consumer changes remain source-only without rollout. R11 four-worker follow-through uses AAA baseline `6c06cdb3` and unchanged website `f4e5dcbe`. Earlier 27 November card/history follow-through against contract baseline `0510bd7c` and unchanged website baseline `cccaa5fb`. Earlier F6/provider follow-through retains baseline `4ecfadf3`. Earlier wallet-read implementation used `bf5c91fc` / `89a8219b`. Earlier documentation reconciliation retains baseline `fdd599c7`. PoPL is an undeployed production candidate. **Production is NOT APPROVED.** Publishing source or this consolidation authorizes no deployment, seal, public transaction, signer adoption, website rollout, service restart or chain reset.

This is the current cross-project assessment. [Findings](../docs/AUDIT_FINDINGS.md) owns defects, accepted trust and unresolved limits; [the task ledger](../docs/project-todo.json), [generated Todo](../TODO.md), [qualification sequence](../docs/ROADMAP.md) and [release checklist](../docs/RELEASE_CHECKLIST.md) retain their distinct roles. Technical instructions remain in their owning guides and the [operator manual](../docs/OPERATOR_MANUAL.md).

## Source, architecture and financial rights

The reviewed V10 source base is `activation-bitmap-20261202` with explicit factory payload7 and a royalty enrollment bitmap, described below. The frozen normal-F6 baseline is `activation-final-six-20261118`: factory payload6/allocation2, accounting7/LP-allocation1, custody5, portfolio2, maintenance3, confirmation3, compound4, emergency2, LP-routing3/execution-price1, pricing2, direct Entry3/review2, governance2 and fee-intake1. Earlier mint2/schema17/reporting5 uses canonicalV10; earlier profiles, codecs, deployments, checkpoints and journals retain their original identities. Equal tuple length is not compatibility. Use [current identities](../docs/POSITION_V7.md) and [architecture](../docs/ARCHITECTURE.md).

There are 1,000 transferable NFTs with fixed artwork totals of 600 Commun, 300 Rare and 100 Legendary. Contributions and LP principal use native ETH and one fixed ZZZ. Ordinary holders cannot redeem principal. At most four logical historical buckets are admitted; each has one main or an optional main plus one residual in the same pool, both owned by the Vault. Entrants fund the main only and cannot consume incumbent/residual/compound backing. Replacement main/residual limits of 60%/40% are admission conditions, not continuously maintained allocations.

Actual LP receipts retain the fixed 80% individual shares / 10% equal activated collective / 5% compound / 5% buyback split. Rarity weights only separate royalties. Claims and exact same-NFT earned conversion preserve original entitlement and current-owner rights; principal returns, conversions and imports are not new income. Whole-unit pending/high/low phases, direct rights, reserve classifications and dust must survive canonical transfer. See [economics](../docs/ECONOMICS.md), [LP allocation](../docs/EXACT_LP_ALLOCATION.md), [royalties](../docs/EXACT_ROYALTY_ALLOCATION.md) and [history](../docs/EARNINGS_HISTORY.md).

One human governance/operator and a separate restricted keeper key remain the selected trust model. Direct governance has no timelock. Paused manual emergency operations can explicitly bypass selected financial guards and risk nearly all principal; this is an accepted governance risk, never an automatic keeper fallback. Sealed implementations and token/parent identities cannot be patched in place. Same-pair movement and parking preserve protocol custody; irreversible collective exit returns actual ETH and ZZZ to current NFT owners, with transfers and royalty/old reward rights retained. There is no external custody-address exit, bridge, cross-chain recovery or post-exit LP reopening. Authenticated same-chain canonical replacement is separate and pre-exit. [Controls](../docs/CHANGE_AND_RECOVERY.md), [manual emergency](../docs/EMERGENCY_REBALANCE.md), [holder return](../docs/HOLDER_COLLECTIVE_EXIT.md).

## Limits, build and workload qualification

Default activation/growth minima remain $100/$5, subject to a higher pool minimum. Default contribution/conversion/maintenance loss limits remain 3%/1%/3%, bounded governance ceilings 10%, with gas separate. The default contribution floor is 97% actual marginal LP. Independent swap, spot, caller, NET, fee, funding, additional execution-loss and idle limits remain distinct.

The selected contribution candidate is 32M gas with full 20% padding, maximum admitted estimate 26,666,666; backend decimal string and website integer must match. Keeper/manual maintenance remains 24M with full 25%; claims remain 12M with full 20%; historical defaults and source-specific evidence are not relabelled. All 13 controlled F6 cold cases retain their original 20M/full20% profile. Original expanded F6 measured11/12 within32M and one direct estimate476,135 above admission. The NEW bitmap source fixes that specific cold opening-ZZZ case at25,588,224 estimate/30,705,869 full20% padded; no old result is relabelled or unchanged suite rerun. Broader workload and provider qualification remain separate. Never substitute receipt/trace gas for a required fresh estimate.

The source-current bitmap inventory records199 Python files/2,251 named definitions/284 lambdas. The prior R11 reader inventory retains198/2,241/283 at its original source scope. Earlier V7/V8/R9 inventories retain their original source scopes. Solidity inventories retain61 project sources/39 dependencies/four build controls and1,021 ABI rows; the frozen F6 and new bitmap maps keep separate source pins. The workload plan enumerates 207 top-level scenario classes plus 105 service subfamily partitions; the previous187 label was stale, not a missing test result; this is an obligation map, not dynamic full coverage. The [current source-bound inventory](../evidence/bitmap-static-20261203/FUNCTION_INVENTORY_STATIC.json) includes the wallet-read/bundle changes; [the current anonymous-code inventory](../evidence/bitmap-static-20261203/ANONYMOUS_CODE_INVENTORY_STATIC.json) binds its exact source and line locations without claiming execution coverage. Tight EIP-170/initcode headroom remains a constraint; source size gates are not real constructor/provider approval.

## Q03 activation bitmap follow-through

The recorded direct cold maximum-state refusal is fixed for the NEW
`activation-bitmap-20261202` source build, with explicit off-chain factory
payload7. This is a separate fresh representation, not a relabelled F6 result.

| Exact isolated case | Cold estimate | Full20% padded | 32M admission |
| --- | ---: | ---: | --- |
| Original F6 opening-ZZZ/all-slow | 27,142,801 | 32,571,362 | Refused; preserved |
| New bitmap opening-ZZZ/all-slow | 25,588,224 | 30,705,869 | Pass; margin1,294,131 |

The estimate falls1,554,577gas. The exact padded call and padded financial trace
both pass; trace gas24,428,153 is recorded separately and was not substituted
for the estimate. The case has1,000 genuinely minted NFTs,999 prior activations,
64 slow ERC20 royalty currencies plus ETH, and two physical LP positions. It
rebuilds the changed enrollment state in an isolated EVM; no old case method,
contract/browser/keeper suite or existing chain is replayed. Saved original
traces identify the hotspot:64 packed enrollment arrays all open a new word at
the entrant. Controlled prices/VRF/SeaDrop/authority/registry and synthetic depth
remain fixture seams, not production-market or real-provider qualification.

The only Solidity change replaces the enrollment `uint16[]` with four direct
presence words, using bit(end-1). The full uint256 `roundsAt` coefficients,
normalized round books, credit/gross/paid arithmetic, old-cohort-first receipts,
opening cutoff, fault deferral and checked monetary liabilities remain. The next
set bit is the same first boundary at/after each activation ordinal. This avoids
the array-length write and most repeated word allocations without requiring a
nonzero full row for a zero-round birth. It does not coalesce different rarity
units or erase old rights. Sparse fault cohorts can cross storage boundaries
differently; no universal or every-workload gas reduction is claimed.

All48 normal runtime/initcode/constructor gates pass, with identical public ABI
and compiler/dependencies/settings. Royalty runtime is24,482bytes (80smaller;
94spare); Vault remains24,544bytes (32spare). Actual creation/carrier bytes and
the sole expected private cohort-layout delta are separately reviewed. The
new source-owned payload7 artifact and typed selection/observation gates reject
mixed or relabelled payloads; historical payloads3–6 and F6 build pins stay exact.
The source-current unsigned planners select the new build; their null template
still blocks107 missing inputs and every signing/deployment/sealing flag.

Eight NEW production-library component methods pass: dense and sparse queries
for every ordinal1–1000; word edges; zero/full-width coefficients; invalid
ordering; deferred cohorts; mixed rarity/unit transitions; partial/repeated
claims and an actual modulo2^256 round wrap. Expected births use an independent
sorted-array/linear search; monetary expectations use an individual-unit walk.
These are component proofs, not1,000 holder transactions or full canonical
handoff execution. Seven NEW offline payload/build/observer methods pass once.
The single NEW maximum producer and cold checker then verify the recorded
65-currency incumbent/newcomer allocations, original read caps/funding, marginal
LP/NAV shares, both LPs/reserves and unchanged custody. Any sampled claim
controls retain their exact recorded scope; totals are not all-holder claim proof.

The first component compile refusal and producer configuration/empty-selector
refusals are preserved. No production limit was raised. Contribution remains
32M/full20%, maintenance24M/full25%, claims12M/full20%; legacy defaults remain.
No pre-sync transaction, skipped currency or additional holder step is required.
Fresh estimates, padded simulation, actual fee review and admission still apply.

The current inventory binds199 production Python files/2,251 named definitions/
284 lambdas and the same61 project/39 dependency/four controls/1,021 ABI rows.
This is an obligation map, not executed coverage. Build, component, consumer and
maximum records are indexed in [machine evidence](../evidence/activation-q03-20261202/INDEX.json).
Raw states, operational configuration and deployed-runtime captures stay private;
sanitized RPC records are explicitly distinguished from their exact private hash.

Q03/MW01 remains open for other maximum-state/order/currency/failure/full-graph
rectangles and actual provider/complete fees. The subsequent refreshed bitmap
static gate is complete at the source-specific scope below; the original gas
task did not run that analyzer or claim full CI. The frozen F6 review remains
unchanged and is not relabelled. The larger fixture still uses its
recorded controlled Access/registry seams. Existing F6 wallet/R11 performance,
checkpoints, packages, sites, services, journals, Anvil8902 and the paused
heartbeat keep their original identities. New bitmap consumers require NEW
matching runtime/catalogue/checkpoint/configuration review and separate adoption.
Public signing remains disabled/Anvil-only; no public transaction, deployment or
seal is authorised or performed. **Production remains NOT APPROVED.**

## Q03 real-contract composition follow-through

This separate isolated follow-through uses baseline `63bf5415` and the same
admitted `activation-bitmap-20261202` source. No production contract, economic
right, financial safeguard or gas default changes. The selected contribution
budget remains32M with the complete20% padding; maintenance remains24M/full25%.

The NEW39-instance construction passes with actual normal Access and Pool
Registry implementations, their actual Entry/Assets children, all16 bindings,
fixed native dependencies and a genuine one-time seal clearing bootstrap. An
independent offline proof checks25 original CREATE traces, all39 exact normal
creation objects/independently encoded constructor inputs/parents and actual
returned code. No immutable or metadata bytes are masked. All100 normal compiler
source bytes match; five deliberately corrupted proof inputs refuse. See
[the structural receipt](../evidence/q03-fullgraph-20261203/RUNTIME_VERIFICATION.json).

All four NEW cold compositions pass: ETH/ZZZ opening activation after999 genuine
Entry activations, then ETH/ZZZ growth at1,000 active NFTs, with64 slow ERC20
royalty currencies plus ETH and two actual LP legs. Each uses a fresh estimate,
the exact fully padded call and trace, and an included local transaction.

| Exact real-control case | Cold estimate | Full20% padded | Receipt gas used |
| --- | ---: | ---: | ---: |
| Opening ZZZ | 23,018,666 | 27,622,400 | 21,563,610 |
| Opening ETH | 22,483,701 | 26,980,442 | 21,214,925 |
| Growth ETH | 9,664,161 | 11,596,994 | 9,213,261 |
| Growth ZZZ | 10,240,574 | 12,288,689 | 9,605,774 |

The worst padded requirement leaves4,377,600gas below32M. These are different
price/depth/venue fixtures from the earlier simplified-control bitmap case;
the smaller estimate is not an apples-to-apples optimization gain. ZZZ growth
does not fit the unchanged legacy12M budget after padding. No financial guard,
caller floor, entitlement, padding or production default was weakened.

Every case independently checks65,000 royalty claimable views against an
individual-ticket model and all260 actual enrollment words against admitted
storage layout. All1,000 owners, shares, membership and rarity rights are checked.
Each also reads2,000 LP claimable balances and reconciles their totals to actual
liabilities/backing; individual LP entitlement formulae are not independently
recomputed by this new checker. Both physical LP values are independently
calculated from actual ticks, square-root price and liquidity. Main identity,
range, centre and rebalance clock remain unchanged; residual identity, range,
liquidity and custody remain unchanged although its token amounts can reprice.
There are no holder claim/payout transactions in this qualification. Repeated
checks cover the same1,000 NFTs, not4,000 distinct holders.

The setup also performs one actual guarded geometry-change replacement after
43,220seconds, producing main plus residual without emergency bypass. Its
11,364,053 estimate/14,205,067 full25% fits24M. This is setup evidence, not the
ordinary sampled-trigger/jitter or an entire maintenance-workload qualification.
Exactly four new profile estimates and four padded traces ran. Four small
test-helper compiles ran; the production graph and unchanged suites did not.

Controlled VRF/SeaDrop installation, correlated price publications, synthetic
native dependency constructor state/token balances and outside depth remain
explicit fixture seams. No total-supply/history, independent reference-market,
provider, complete Robinhood fee, holder-payment or production qualification is
implied. Earlier simplified-control results retain their original scope.

The first genuine999-active/hybrid attempt stopped before the first cold profile:
an omitted scalar-read `from` defaults to zero, matching the test currency's
disabled fault-reader sentinel. A confirmed exact ZZZ approval already exists;
no Entry case was submitted or pending. NEW caller-explicit diagnostic helpers
retain the original failed sources. A separately specified
[fixture reconstruction](../evidence/q03-fullgraph-20261203/RECOVERY_PLAN.json)
reused986 included envelopes and two recorded empty-block events, not earlier
gas-estimate/simulation qualifications. The reconstructed complete account-state
root, receipt gas/logs, books, both LPs, nonces and confirmed exact approval match
before the four first-time cases.922 captured timestamps were reused;64 explicitly
NEW times for proven time-independent calls leave135 header hashes different.
Original timestamps/header history and physical-host recovery are not claimed.
No uncertain or public transaction is resent. Original failures, journals and
capture bytes remain unchanged; no production code or limit was repaired.

The fixture-only metadata guard now collects each of119 actual code hashes on
every guard using bounded constructor reads, rather than repeatedly downloading
full code; no live observation or financial result is reused. Scalar diagnostic
reads name the caller explicitly, and fresh Oracle bounds size each synthetic
$110 input with actual decimals rather than assuming ZZZ is worth$1. The original
confirmed exact approval is reused and its proper consumption/cleanup verified.

All100 admitted compiler sources and four build controls remain exact. The owned
node is stopped with no pending transaction. [Machine evidence and original
refusals](../evidence/q03-fullgraph-20261203/INDEX.json) retain source identities,
private capture hashes and exact proof scopes. Broader input/order/fault/lifetime,
smart-wallet, actual provider/complete fees, independent depth, pool selection,
matching consumer adoption and independent audit remain open. **Production is
NOT APPROVED.** No site, service, signer, existing chain or paused monitor changed.

## Q03 faulty-currency recovery and aged accounting

Five NEW profiles pass on the same admitted bitmap source and real39-instance
Access/PoolRegistry graph. The original structural proof,100 compiler sources,
four build controls and four healthy cases remain unchanged. No production
contract, economic right, safeguard, gas default or public profile is changed.

| New isolated Entry case | Cold estimate | Full20% padded | Receipt gas used |
| --- | ---: | ---: | ---: |
| ETH activation, one faulty royalty currency | 22,375,152 | 26,850,183 | 21,116,186 |
| ETH growth while that fault persists | 9,664,161 | 11,596,994 | 9,213,261 |
| ZZZ activation, aged wide books and one fault | 20,252,073 | 24,302,488 | 19,236,686 |
| ZZZ growth, aged and previously claimed wide books | 10,239,356 | 12,287,228 | 9,604,556 |
| ZZZ activation, all64 royalty ERC20s faulty | 16,076,132 | 19,291,359 | 15,244,314 |

The new subset's worst padded requirement leaves5,149,817 below32M. The previous
healthy ZZZ case at27,622,400 remains the larger known requirement and keeps its
4,377,600 margin. These are different states, not an optimization comparison.
All five use fresh exact estimates, full rounded-up padding, exact padded calls
and traces, actual included receipts and unchanged marginal-LP/net-NAV/whole-LP
checks. Trace/receipt gas is never substituted for an estimate.

The faults affect optional six-decimal royalty currencies, not required ETH/ZZZ
principal. Actual50k bounded invalid-opcode reads defer only the affected assets.
Growth performs no royalty intake or reenrollment. Recovery protects the initial
cutoff or older ordinary cohort before waiting NFTs join future receipts.
Partial recovery leaves33 healthy currencies and32 explicitly unavailable; it
does not fabricate zero claimables or silently drop a selected failed claim.

The aged branch performs actual funding, synchronization, prior claims and two
NFT transfers over four deliberate forward-clock jumps totaling30 days. All64
ERC20 books cross the223-bit packed coefficient boundary through actual mint/
transfer/credit calls, with full-width storage witnesses and newcomer birth
checks. The large raw token amounts are synthetic arithmetic/gas coverage;
this is not30 days of continuous market/service operation. No protocol storage
graft is used. Existing component modulo256-wrap proof is reused, not relabelled
as a new full-graph wrap test. The mixed GCD1 fixture does not qualify every
homogeneous-rarity/cohort ordering or lifetime state.

Each of three recovered final branches checks all1,000 NFTs against a NEW
independent per-ticket receipt/paid/cursor model:65,000 actual royalty views and
2,000 observed ETH/ZZZ LP claimables per branch. Every recovered royalty unit is
assigned or already paid; final opening/unallocated/pending amounts are zero.
LP totals equal actual liabilities and backing, without a new independent
per-holder LP formula proof or LP payout campaign. These repeat the same1,000
NFTs, not3,000 distinct holders. A separate public offline verifier uses circular
interval intersections to reproduce the royalty amounts without importing the
producer's model or making any EVM/RPC call.

Fifteen actual selected royalty claims verify current-owner original-currency
payouts, including two zero claims and three native claims with gas separate.
Both NFT transfers preserve unpaid rights; previous-owner simulations reject
specifically with Unauthorized and change neither head nor nonce. Independent
offline extraction verifies all15 actual recipient balance deltas. Five of30
pre/post balance bindings have complete headers;25 bind successful receipts
within no-other-mutation intervals and explicitly lack account-state roots.
This retains the local provider/trace truth assumption. The first overstrict
offline extractor refusal is preserved; missing headers are not manufactured
and no claims are rerun to fill them.

The source-specific fixture reconstructs986 known included setup envelopes and
matches the original complete account-state root before new work. This adds no
test coverage and does not authorize resending uncertain transactions. The run
then includes509 new control/funding/sync/claim/transfer transactions and five
Entry transactions. There are514 estimates in total (five Entry/509 other) and
five Entry traces;73 explicit sync transactions include two syncAll calls.
No old healthy case, unchanged suite, analyzer or compiler is rerun.

Pre-execution review corrected test-model serialization, the feed-refresh ABI,
source-pin-before-import order and an artificial lifetime ceiling in the oracle:
historical received/paid totals are unbounded Python integers; actual unpaid
same-currency balances retain uint256 limits. No production fix was justified
by the observed results. [Machine evidence](../evidence/q03-faults-20261211/INDEX.json)
retains executed source pins, bounded partitions, original capture limitations,
private capture hashes and cleanup. The owned node is stopped, pending empty;
protected files, existing environments and paused heartbeat remain untouched.
Other token behaviors, principal-token faults, maximum input/order/lifetime/
claim workloads, real providers/complete fees, consumer adoption and independent
audit remain open. **Production remains NOT APPROVED.**

## Q03 mixed claim planning and settlement

At baseline `f814465b`, the normal unsigned HTTP planner and its isolated request
worker ran against the reviewed bitmap graph. The fixture had 1,000 activated NFTs,
64 royalty ERC20s plus ETH, and two Vault-owned LP positions. The API checked its
26 configured roles and 66 asset descriptors, including fixed ZZZ. Setup reused
986 known included transactions to recover the prior account state and added one
activation. Claim qualification began from the resulting funded positions.

The initial selection had 24 native LP claims and eight royalties in ETH and an
admitted ERC20. All 32 fit the first batch. Its 5,411,923 gas estimate padded to
6,494,308 under the 12M ceiling, and the receipt used 4,919,016. The loopback
request took 21.609 seconds and made 1,556 physical RPC POSTs, with 780 chain-check
attempts as an upper bound on logical calls. All five plans returned HTTP 200
under the existing 25-second, 1,024-call and 2,048-POST limits. A fresh request
for the 32 confirmed payments read zero for each entry and issued no draft.

Separate funded controls exercised an actual NFT transfer and a royalty read
failure. The former owner's LP claim appeared as blocked, the affected ERC20
amount stayed unavailable, and a healthy native royalty paid during the fault.
After recovery the original currency's two raw units produced a fresh unsigned
draft. Those two units remain backed. The new owner then claimed the transferred
NFT's exact attached ETH LP entitlement. The NFT's separate fixed-ZZZ LP rights
were verified as still attached.

Three included batches paid 34 selected operations. Independent receipt and
balance checks verified payout order, exact raw entitlement and native gas,
selected and sampled nonselected rights, both LPs and classified backing. The
isolated node and listeners stopped with no pending transaction. The new workload
used stock HTTP admission and a read-only loopback recorder with one confirmation
and real wall-clock checks. The measured 32 entries fit without prefix reduction.
Earlier over-budget and smaller-prefix evidence retains its original source and
workload scope. Actual Robinhood provider capacity, complete network fees, other
heavy selections and operating adoption remain open. [Evidence and source pins](../evidence/claim-fullgraph-20261211/INDEX.json).

## E18 same-chain cutover and funded abort

Two fresh 39-contract bitmap/payload7 V10 peers used actual Access, Pool
Registry and native Uniswap v4 custody in isolated Anvil. The fixture supplied
outside market depth, controlled feeds and randomness, and one test royalty
token. The source had three revealed NFTs across two owners. Two were active
with unequal principal shares and royalty weights ×1 and ×3. The ×3 NFT had
transferred. The third NFT was dormant and accrued no holder rewards.

The operator parked the actual main and residual and checked both physical
liquidity balances reached zero. The same bucket retained its share denominator,
7.516735823657594035 ETH and 3,077.180264275111210938 ZZZ of attributed principal.
Freeze captured six cutoffs. The 385 export and 385 import pages matched the
independently recomputed six roots and one state root across 3,062 records. The
2,023 full-width LP records contained six nonzero pending words. Direct credits
and high/low carry limbs were zero in this fixture.

- **Commit.** All eight nonzero backing legs moved in exact units across Vault,
  Rewards, Royalties and Fees. One transaction retired the source and activated
  the successor. NFT ownership, original mint records, artwork traits, shares,
  collective eligibility, individual and collective LP rewards, original-currency
  royalties, compound, buyback and dust reconciled to their settled source
  values and physical backing.
- **Funded abort.** From the same authenticated inert import on the disposable
  node, the separate branch moved the Vault ETH leg and the ERC-20 royalty leg.
  It returned exactly 7,516,735,823,657,594,035 wei and 6,000,010 smallest royalty
  token units. The other six backing legs stayed at the source. Early commit,
  early finish, unfunded return and duplicate return each failed with the
  expected selector. The replacement stayed cancelled and all settled rights
  were restored to the paused source, with principal still parked.
- **Holder claims.** Eight owner-context payout simulations matched the exact
  claimable units on each branch. The inactive peer and former owner were
  refused. The transferred NFT's current owner received the same ZZZ LP and
  ETH royalty amounts in two actual transactions on each branch. Wallet,
  liability and backing debits reconciled, with ETH gas accounted separately.

| Isolated stage | Receipts | Total gas used | Peak gas used | Peak padded gas |
| --- | ---: | ---: | ---: | ---: |
| Freeze through completed import, shared prefix | 778 | 713,402,653 | 3,048,169 | 3,868,910 |
| Fund and commit | 9 | 3,555,068 | 1,145,805 | 1,450,783 |
| Two-leg funded abort and restoration | 6 | 1,820,477 | 575,370 | 725,400 |
| Holder payouts after commit | 2 | 518,621 | 406,762 | 505,523 |
| Holder payouts after abort | 2 | 540,521 | 406,762 | 505,523 |

From freeze, the complete sequence used 716,957,721 gas for commit or
715,223,130 for the funded abort. Count the shared prefix once per branch.
The separate preparation notice used 461,627 gas and parking used 1,069,627.
Coordinator measurements preserve full 25% estimate padding and the local 24M
ceiling. The maximum fresh estimate was 3,095,128. Holder claims preserve the
12M ceiling and full 20% padding. Aggregate costs matter even when individual
calls fit comfortably.

The first attempt was intentionally refused before handoff to correct fixture
parking field indexes. The second stopped after park because the fixture's
generic ABI encoder refused the zero-address native asset sentinel. The final
attempt used the corrected fixture. Its extra unused Anvil debug snapshot left
the block and state root identical. The successful branch snapshot was taken
after completed import and before funding. The isolated node stopped with no
pending intent. Production code, limits and existing environments were
preserved. No unchanged tests ran. [Machine evidence and exact sources](../evidence/canonical-e18-20261212/INDEX.json).

Maximum holder/currency/alias dimensions, populated direct and carry rights,
actual escrow compatibility, late royalty forwarding, LP resumption after
cutover, sustained target-chain access and complete fees remain qualification
work. This fixture has two same-release peers and externally owned holders.
Deployment, downstream cutover and independent approval remain open.

## E18 compact V11 handoff

Compact V11 groups the 1,000 artwork entries into 32 bounded pages and 2,023
logical LP nodes into 253 bounded pages. The LP source computes every presence
bit from its frozen pending funds and full-width carry. Import re-reads the
exact source bytes and restores the original weights and direct credits before
any node page. Each original valid nonzero record still reaches the same
parent writer. Inactive pristine defaults keep their exact logical meaning.
Mixed V10/V11 peer configurations refuse before preparation or funding. The
classified backing, one-use legs, atomic commit and fully restored abort
remain the original procedures. [Wire format and operation](../docs/CANONICAL_HANDOFF.md).

The exact 100-source Solidity 0.8.26 build passes all 48 normal size gates.
Public ABI and semantic storage layouts match the prior build. Executable
runtime changes are confined to the coordinator and three companion codecs.
Access, Rewards and Vault templates also have new compiler metadata suffixes.
Rewards constructor bytes include its new compact child. Ordinary NFT mint and
draw bytecode and the royalty factory payload stay exact. No old runtime pin
can stand in for the new build. [Compiler evidence](../evidence/canonical-compact-20261212/build/REFERENCE_BUILD.json).

The explicit unsigned V11 constructor and sequence profiles bind that build.
The isolated exact 39-instance constructor rehearsal reconciled 44 included
receipts, 113 binding observations and the V11 `SCHEMA()` wire response.
Its 14,194,368 peak padded gas covers construction, with separate handoff gas
below. The rehearsal stopped with no pending transaction. Prospective CREATE
addresses matched all 25 observed top-level local instances. Production
inventory, readers, pre-seal and project-wide workload/static gates retain
their earlier source identities pending separate review.

Two matched V11 Foundry fixtures minted and revealed all 1,000 NFTs and moved
7,303 ordered wire rows per handoff. The six actual canonical domains used a
controlled one-bucket venue, ETH and fixed ZZZ for LP, and ETH plus one fixture
royalty ERC-20. The sparse case had two active NFTs and one populated LP node.
The dense case had 1,000 active NFTs, 1,499 populated logical nodes, 1,998 nonzero
high carry words, 1,998 nonzero low carry words and 500 funded direct-credit
entries. Both cases compared all 1,000 NFTs' ownership, shares, eligibility,
entitlements, traits and backing at commit and after a two-leg funded abort.
The transferred NFT's current holder received the exact next LP and royalty
claims on each operating peer. The source stayed paused and parked after abort.

| 1,000-NFT case | Wire rows | Freeze through commit calls | Commit-path call-frame gas | Funded abort-path call-frame gas | Peak call frame |
| --- | ---: | ---: | ---: | ---: | ---: |
| Sparse | 7,303 | 1,849 | 1,718,573,138 | 1,716,846,544 | 4,411,307 |
| Dense | 7,303 | 2,791 | 2,740,442,474 | 2,738,715,880 | 4,411,307 |

These are measured EVM call-frame costs in the focused Foundry suite, with
known module addresses cooled between calls. The dense relay uses two LP wire
rows per call and the sparse relay uses up to eight. Each populated export and
import was executed. Full 25% padding of the measured peak is 5,514,134 as a
local screen. Fresh direct estimates, the exact provider, included fees and
maximum live operating budgets need separate proof. Totals exclude setup,
notice, park, claim verification and test assertions. Both paths share their
import prefix. The V10 three-NFT receipt totals above have a different workload
and measurement scope.

A separate actual native-v4 three-NFT V11 rehearsal used the same domain
dimensions as the V10 receipt baseline. It parked both physical legs and
verified all 1,000 draw slots, all 2,023 reconstructed LP nodes, eight backing
legs, both exact abort returns and two actual holder payouts per branch. The
logical LP-node digest and all compared monetary fields matched across runs.

| Matched three-NFT path | V10 transactions | V11 transactions | V10 receipt gas | V11 receipt gas |
| --- | ---: | ---: | ---: | ---: |
| Freeze through commit | 787 | 103 | 716,957,721 | 312,655,467 |
| Freeze through funded abort | 784 | 100 | 715,223,130 | 310,919,477 |

Wire rows fell from 3,062 to 324. Successful cutover used **56.39% less gas**
and **86.91% fewer transactions**. The highest V11 receipt used 4,600,848 gas
with a fresh estimate padded to 5,788,759, above the V10 peak padded 3,868,910
and within the same 24M ceiling. Totals exclude notice, parking, fixture setup
and separate claims, consistent with the V10 comparison. Both were independent
fresh local chains. [Direct gas and backing evidence](../evidence/canonical-compact-20261212/MATCHED_RECEIPT_COMPARISON.json).

The separate 999-mint fixture computed the last artwork draw from the original
inventory and matched it against the actual legal 1,000th mint on an open-sale
branch. The imported inventory and restored source yielded the same result.
Both operating peers then refused minting after the cutoff. The standalone LP
round-trip also paid exact claims with a nonzero high carry and a low carry
wider than 128 bits. The initial maximum test attempt stopped at a fixture gas
metering issue. An isolated negative control reproduced it and the corrected
test kept the product bytecode unchanged.

An offline candidate Slither run over the already compiled V11 AST emitted
610 records. The eight changed descriptions covered bounded calls, assembly
memory handling and import complexity. None changed High or Medium
descriptions. Those results are separate from the existing static admission.
Higher currency or bucket counts, real provider fees and finality, contract
holders, live successor adoption and independent review remain open.
[Candidate build, measurements and focused proof](../evidence/canonical-compact-20261212/INDEX.json).

### Compact V11 Robinhood fee qualification

The read-only public campaign priced posting for every captured coordinator
envelope from the matched native-v4 three-NFT V11 rehearsal. Pinax completed
49 distinct quotes covering 109 envelopes across the shared prefix and both
terminal branches. Both paths had zero quoted posting at the same rechecked
canonical Robinhood block 136,036,658, with a 20,078,000 wei/gas prospective
base fee and zero estimated L1 price. Four of these V11 inputs returned
378–1,669 posting gas at block 113,263,446 (7,601,580,000–33,563,590,000 wei).
Preparation, parking, holder claims and the 1,000-NFT cases are outside this
posting campaign. The representative transaction shape and price can change.

The 32M transaction and block execution parameters were observed independently
on Pinax and PublicNode. Pinax traced the harmless identity call with log
capture enabled. PublicNode refused that method and later restricted the
historical state read. The official RPC returned a complete 21,296-gas estimate
for that identity call, including zero posting gas at that block. On official
Robinhood and dRPC a small code override changed direct gas estimation by
183 gas. It left the complete-fee endpoint's
execution estimate unchanged. The retained freeze pre-state alone would need
a roughly 3 MB account override and a compatible clock. An exact import
pre-state would require replay and reconciliation of the preceding stages.
No private fixture state was sent. The matched local maximum was 5,788,759
padded gas and is useful for sizing the future campaign.

Complete V11 execution gas, total costs, provider capacity and live cutover
remain open. V10 remains the admitted baseline. No execution limits were
changed, no unchanged suites reran and no public transactions or sealing took
place. [Evidence and source pins](../evidence/canonical-v11-robinhood-20261212/INDEX.json).

### Compact V11 exact-state fee follow-through

Pinax honored combined code, storage and clock overrides in direct
`eth_estimateGas` at canonical Robinhood block 136,046,261. A harmless
timestamp-sensitive call estimated 23,476 gas. Wrong-time and wrong-storage
controls both returned execution reverts. The independent trace returned
the expected timestamp and a two-call unsigned simulation preserved its
intermediate write. The official public endpoint returned HTTP 403 at its
first request in a separate attempt. The earlier unqualified override
result for `gasEstimateComponents` retains its original scope.

An owned Anvil restored the exact parked block 188, before `freeze`. The
snapshot's 189 archived headers, latest state root and 96 executable account
runtimes reconciled. The 94 ordered shared calls and both terminal tails are
available. Exact original headers are absent for some intermediate operations,
including the predecessor of the peak import call. Bind any derived state to
the recorded settled and completed-import barriers before estimating dependent
calls. The first local replay stopped at an impersonation response-shape
mismatch. The next stopped when its first receipt lookup returned null. That
lookup was earlier than the original driver's bounded receipt polling window.
Both instances stopped and the unresolved local attempt was preserved without
a resend. Neither replay qualified a branch.
An independent read-only run at the same exact restored block reproduced
`freeze()`'s return and its local estimate of 2,652,042 gas. Full 25% padding
gives 3,315,053. The block and sender nonce stayed unchanged and the owned
instance stopped cleanly.

A full-target Nitro environment was unavailable. The small public witnesses
are evidence about RPC semantics, with complete V11 execution gas and fees
still open. An owned private Nitro replay can advance the fixture qualification.
The eventual provider quote also depends on the deployed bindings, exact outer
caller and live predecessor state. V10 remains the baseline. This follow-through
used no public transactions, sealing or unchanged test reruns.
[Evidence](../evidence/canonical-v11-exact-state-20261212/INDEX.json).

### Isolated Nitro admission and predecessor proof

The owned Ubuntu host started the digest-pinned Nitro 3.11.3 executable
without a container installation. An unprivileged transient unit used a
network namespace with only loopback, an isolated database and disabled
sequencing, forwarding, validation and batch posting. The node reported
ArbOS 61 and 32M for both chain execution caps. Its standalone fee model
used 100,000,000 wei/gas and 50,000,000,000 wei per posting data unit. A
harmless complete estimate returned 1,330,152 gas including 1,297,450 gas
of posting. The node returned the same complete gas from the direct
estimator and NodeInterface. It refused a temporary override of the
protected ArbOS state. The published Robinhood bootstrap example and
historical posting-price input cannot establish the lab's current pricing.

The separate local application replay verified 109 distinct operations in
read-only traces. The 94 shared steps precede nine commit calls or six funded
abort calls. Both terminal application states matched the archive. Eight
original roots reconciled, including completed import, final commit and
`finishAbort`. Each derived predecessor retains its source-envelope and
event digest. Intermediate clocks without a retained header are identified
as derived and checked against execution effects. To authenticate the
original Anvil roots, the preparation retained explicit zero cache leaves.
The canonical application projection for Nitro independently omits those
leaves. The authenticated allocation contains 101 accounts, 96 runtimes
and 830 recorded storage words.

Automatic approval review blocked transferring the private fixture to the
owned Ubuntu host pending separate approval for that destination and data.
The fixture stayed local. Both owned replay and Nitro processes stopped.
The complete V11 paths have no Nitro gas estimate in this follow-through,
and launch pricing requires same-anchor fee readbacks on an exact supported
environment. V10 remains the baseline. No public transactions, sealing or
unchanged test reruns took place.
[Nitro and local predecessor evidence](../evidence/canonical-v11-nitro-20261212/INDEX.json).

### Verified V11 Nitro commit and funded abort

After specific transfer approval, the owned isolated Nitro lab loaded the
synthetic three-NFT allocation. All 101 account fingerprints and 96 executable
runtimes matched the canonical application projection. Both paths replayed
via unsigned calls on the pinned ArbOS 61 runtime. All 109 returned predecessor
hashes matched the authenticated reconstruction. Return data and ordered event
bodies matched the archive at the padded gas limit. Eight original inclusion
clocks were available. Interpolated clocks for the other calls retain their
previous execution and archived-root proof scope. The first freeze estimate
at the older Anvil gas envelope refused. Using the unchanged 24M review ceiling
admitted exact estimation and the padded limit for every call.

| Three-NFT path | Calls | Lab inclusive gas | Lab inclusive fee | Robinhood-rate projection |
| --- | ---: | ---: | ---: | ---: |
| Freeze through commit | 103 | 554,737,238 | 0.0554737238 ETH | 0.006321943571144 ETH |
| Freeze through funded abort | 100 | 546,666,435 | 0.0546666435 ETH | 0.006284873404498 ETH |

Lab prices were 100,000,000 wei/gas and 50,000,000,000 wei per posting data unit.
The largest inclusive estimate was 9,704,507 gas for the first Rewards import,
or **12,130,634** with full 25% padding. The largest direct execution-only estimate
was 4,652,752 gas for a different Rewards import, or **5,815,940** padded. The
execution-only method uses Nitro's read-only `skipL1Charging` flag. For the
freeze control, omitted and explicit false both produced 3,974,237 gas and
explicit true produced 2,666,490. The complete padded simulation retained the
bootstrap posting charge. The direct computation estimates use the same
verified predecessor states.

At canonical Robinhood block 136,067,201 (04:29:47 UTC), Pinax reported
20,002,000 wei/gas as prospective base, 20,000,000 in the block header, and
zero L1 posting price and zero posting gas for the inert witness. PublicNode
and dRPC refused the separate confirmation attempts with HTTP 403. The projection uses the
fresh prospective price and zero posting rate for the exact synthetic
execution-only estimates. The full 25% padded reserves at that same price
are 0.007902430264010 ETH for commit and 0.007856092530700 ETH for abort.
Each total counts the shared prefix once and excludes preparation, parking,
site cutover and separate claims. The projection is anchored to these observed
prices. A live V11 deployment, authority wrapper, provider and current fees
still need separate admission.

The three isolated fixture units stopped and their private directories are
owner-only. V10 remains the baseline. No public transactions, sealing or
unchanged suites ran. [Replay, fees and cleanup evidence](../evidence/canonical-v11-nitro-replay-20261212/INDEX.json).

### V10 launch baseline and V11 maximum screen

V10 and V11 encode the same-chain whole-collection handoff. V11 compresses
the relay records. The wire version is separate from ordinary holder
operations. The retained launch preparation baseline is V10. Keep the
handoff choice explicit before sealing because an operating V10 source
requires a V10 successor. New approval for V11 would require matching
release configuration, consumers, source review and exact operating evidence.

The stock unsigned planner admitted a fresh V10 source view containing
61 project files from `7b55c8900f657e29416c887f8223673b128081e9`, 39
pinned npm dependency files and four pinned build evidence files. It checked
all 100 sources and the retained 48 size gates. Four canonical Solidity
files differ in current compact main. The exact V10 source view preserves
those original bytes for preparation. Its bitmap/payload7 creation object
and both data-child hashes also match the stock preflight artifact. The
unsigned preview preserves unknown fields and stays blocked on actual inputs.

The existing sparse and dense V11 fixtures each retained all 7,303 relay
rows in their logs. Their commitments, ordered record identities, batch
boundaries and inner calldata were reconstructed without running the fixtures.
Maximum calldata was 3,684 bytes for sparse and 16,164 bytes for dense.
The dense frame-plus-ordinary-intrinsic screen was 2,818,027,766 aggregate
gas through commit and 2,816,236,860 through funded abort. At the historical
20,002,000 wei/gas zero-posting anchor, those screens give approximately
0.05637 and 0.05633 ETH. These are planning figures using the recorded call
frames. Exact top-level gas, fees and authority calldata still need a live
provider or an authenticated full-state rehearsal for the chosen workload.

The QuickNode documentation endpoint independently authenticated the
historic WETH runtime and logged a discarded Approval transaction simulation
at canonical block 113,263,446. Its same-hash estimate refused with `-32000`.
SwiftNodes and OnFinality estimated 34,144 gas and refused the trace at HTTP
403 and 429. None of those endpoints completed both checks on that block.
The public matrix can guide selection of a dedicated provider. It does not
qualify the actual launch provider, its numerical workload budgets or its
availability. Advance pool/feed/route and OpenSea/VRF qualification while
keeping the exact V10 release review separate from V11 candidate benchmarks.

No public transactions, sealing or unchanged suites were run.
[Scope and evidence](../evidence/canonical-v11-maximum-screen-20261212/INDEX.json).

## Fixed artwork at mint candidate

The selected fresh source family `fixed-artwork-20261212` uses mint3,
ProtocolPolicy2 and fixed-artwork canonical V12. It is an isolated source
overlay on frozen V10. The historical tree, proofs and deployment profiles
stay separately reproducible. The compact V11 work is deferred.

The published order commitment is
`0x971234fbc413a456b1c55820f805b7e4026206930c37c8bc7ef10a89353f3646`.
All 1,000 ordinal slots are fixed before sale and buyers can predict the
next rarity. After the ERC-721 receiver accepts, the same mint transaction
stores immutable traits. A reverting receiver or platform payout rolls back
the entire issuance and its ordinal. The same SeaDrop helper and Merkle
eligibility paths remain. Commun, Rare and Legendary retain weights ×1/×2/×3,
with actual royalty participation beginning after activation. Metadata
evolution retains the on-chain LP lifecycle.

The new source removes the subscription, per-mint request, callback, pending
reveal and operator randomness configuration. The prospective seal requires
the fixed profile and artwork content binding. The same-chain handoff pins the
artwork order and replays token ID, ordinal, current owner, original recipient
and sale stage. The destination derives traits from the fixed order and must
match the source order. The NFT domain has one header and one row per minted NFT.

The exact normal 0.8.26/Cancun build compiled 62 project and 39 dependency
sources and passed all 49 emitted-object size gates. NFT runtime is 21,463
bytes and Access initcode with fixed arguments is 48,562 bytes. The affected
test pass used five newly written Foundry methods in isolation. They match
all 1,000 ordinals and catalogue multiplicities, exercise actual SeaDrop V1
runtime for free team, paid Merkle and paid public mint paths, and prove atomic
rollback on the second NFT's receiver rejection. The royalty test verifies the
actual ledger against synthetic authorized shares. No LP execution, hosted
OpenSea checkout, full V12 handoff or provider gas quotation was proved by
these tests. Original RPC, feed, liquidity and independent-audit gates remain.

The unsigned tools admit the exact source capsule and compiler artifacts.
The null example stays blocked. A synthetic complete setup verifies all
12 configuration families and three Merkle proofs. An explicitly empty NFT
constructor URI produces one `setBaseURI` call. A bound constructor URI
produces none. Missing content evidence blocks sale configuration and a
wrong mint source digest rejects the proof artifact. All transaction and
seal readiness flags remain false.

The next qualification uses this exact published build for OpenSea-supported
custom Merkle checkout on Robinhood. The local EVM mint and synthetic unsigned
proof evidence above retain their scope. No platform-generated TEAM, ALLOWLIST
or PUBLIC payload has been qualified. Continue with the
[unsigned checkout procedure](../docs/OPERATOR_MANUAL.md#resume-unsigned-opensea-checkout-qualification).
Production pool selection remains a separate decision.

This work used no seal invocation or public transaction. Existing chains,
services, signers and journals were preserved. No unchanged tests ran.
[Operator checks](../docs/OPERATOR_MANUAL.md#fixed-artwork-at-mint) ·
[Evidence](../evidence/fixed-artwork-20261212/INDEX.json).

## Fixed-artwork OpenSea checkout qualification

The documented standard Studio path fails the compatibility review for
`fixed-artwork-20261212`. Its editor refuses Merkle presales and requires
adjacent stages to share a timestamp. The candidate uses disjoint inclusive
windows. Studio publishes via `multiConfigure` from the collection's on-chain
owner. The candidate exposes individual setters through typed Access,
without NFT `owner()` or `multiConfigure`. Its signed-mint setter reverts.
SeaDrop V1 itself supports Merkle mints. [Studio stage rules](https://docs.opensea.io/reference/save_drop_edits) ·
[Publish rules](https://docs.opensea.io/reference/build_drop_publish_transaction) ·
[Custom contracts](https://docs.opensea.io/docs/customize-a-seadrop-contract) ·
[SeaDrop V1](https://docs.opensea.io/docs/seadrop).

The published existing-contract adapters require a delegated mint function or
pre-minted inventory and still use Studio publication. They supply no evidence
for direct checkout through PoPL's bound helper and original-recipient book.
[Existing-contract adapters](https://docs.opensea.io/docs/drop-from-an-existing-contract).

The unsigned mint builder requires an admitted drop slug and API key. It
targets the active stage and accepts an expected stage UUID and maximum
total wei. The documented SDK forwards to that builder. Robinhood NFT
listings and other drops provide chain-level evidence. They cannot supply
this collection's authority, Merkle proof delivery or original checkout
payloads. [Builder](https://docs.opensea.io/reference/build_drop_mint_transaction) ·
[SDK](https://github.com/ProjectOpenSea/opensea-sdk/blob/main/src/api/drops.ts) ·
[Robinhood on OpenSea](https://blog-v3.opensea.io/articles/robinhood-chain-is-live-on-opensea).

The exact fixed-artwork `review-mint` CLI matched three newly encoded
synthetic transactions using the retained proof and assembled sources.
TEAM and ALLOWLIST used `mintAllowList`, while PUBLIC used `mintPublic`.
The original calldata was retained. Gross wei was 0 for TEAM and
50,000,000,000,000,000 for each paid mint. A one-wei shortfall refused and
produced no review. All readiness flags remained false. The ABI check
confirmed the supported mint and individual configuration functions along
with the absence of `owner()` and `multiConfigure`. No unchanged tests,
public transactions or sealing calls ran.
[Offline checkout evidence](../evidence/opensea-checkout-qualification-20261212/OFFLINE_REVIEW.json).

No supported custom route, project drop slug or original platform payload
for this build was found in the reviewed sources. OpenSea must confirm how
to bind the collection and publish typed settings and its Merkle proofs.
Then obtain one original unsigned payload each for TEAM, ALLOWLIST and
PUBLIC, or record any deployment prerequisite for separate approval.
Pool selection is independent. Local exact evidence and the capture
procedure remain available. [Operator procedure](../docs/OPERATOR_MANUAL.md#resume-unsigned-opensea-checkout-qualification).

## V10 launch dependency qualification

The 12 December scope is the retained V10 launch baseline: bitmap/payload7,
schema17, mint2 and canonicalV10 from `7b55c8900f657e29416c887f8223673b128081e9`.
The checks used public read-only calls and source review. No provider, market,
feed or mint service was admitted. No public transaction, sealing, environment
change or unchanged suite ran. V11 work is deferred.

| Gate | 12 December evidence | Remaining acceptance |
| --- | --- | --- |
| RPC and fees | Alchemy docs-demo and NodeFlare public both refused the first chain-ID call with HTTP 403. Reused the existing trace/estimate split and Pinax interface evidence. No configured dedicated endpoint was found in the checked local locations. | Review QuickNode managed archive and independently provisioned Chainstack Global archive as candidates. Both need same-hash history, estimate and with-log trace proofs, actual capacity and failover, and complete V10 fees on real inputs. |
| Pool and routes | At block 136,080,844, the supplied hookless native ETH/ZZZ integration pool's key and core/periphery bindings match. An independent public endpoint confirmed zero active liquidity and 1.1010% directional trading fees. A 0.025 ETH quote loses 14.20% against that pool's own starting spot, and neither 100 nor 1,000 ZZZ fills in reverse. The bounded 95-key screen and 28 quotes across eight venues produced no qualifying route. Two nominally sub-1% venues refused even 1 ZZZ of full reverse input. | Final pool selection remains operator-deferred. Qualify representative two-way depth after removing PoPL liquidity, independent reference bands, exact contributions and maintenance, and the separate 1%-eligible ZZZ→ETH reward conversion. |
| Prices | At block 136,081,319, checked Chainlink ETH proxies still shared one aggregator. Its ETH/USD round reported $1,462.93672892, aged 615 seconds. Stored Pyth was 1,157,235 seconds old and the API3 read reverted. In two further canonical reads, Squidlor's `updatedAt` advanced with the block while its answer, round and actual observation time were unchanged. V10 ages feeds by `updatedAt`, so the direct candidate is rejected even though its observed price agreed closely with Chainlink. | Verify an independent ETH source with original timestamps and two independently usable fixed-ZZZ paths at the same anchor. Keep the 3% agreement guard and spot policy. No complete price pair or publication service is qualified. |
| OpenSea | The official SeaDrop singleton returned the exact pinned 21,081-byte runtime at Robinhood safe block 136,075,133, with a matching canonical readback. Standard Studio rejects Merkle presales and applies different stage-boundary and publish conventions. | Obtain OpenSea-supported custom onboarding, Access authority proof, actual fee and payer terms, and saved unsigned TEAM, ALLOWLIST and PUBLIC payloads. |
| Randomness | Chainlink VRF v2.5 and Pyth Entropy published networks omit Robinhood. RH-VRF's refund can invalidate the original request. The pinned OpenVRF source uses a payable one-word path. | Obtain an operating proof-verifying Robinhood service with the V10 subscription ABI, two words and original-request recovery, or review a separately authorized design before any binding. |

[Evidence and scope](../evidence/v10-launch-20261212/INDEX.json) · [Mint acceptance](../docs/MINT_INTEGRATION_QUALIFICATION.md#v10-qualification-12-december-2026).

## Refreshed bitmap static analysis

At source baseline `83134af1`, actual offline Slither0.11.6/crytic-compile0.4.2
completes in92.969seconds using the admitted `activation-bitmap-20261202`
100-source compiler AST. No rebuild or contract/browser/keeper test campaign is
requested. All61 project/39 dependency bytes, six scan controls, tool sources and
the build bundle remain unchanged across the scan. Normal48 size gates and the
Q03 gas/component evidence are reused at their exact unchanged source scope.

All604 detector records are retained and reviewed:40 fresh individual contexts
(10 library and30 royalty transitive contexts), plus564 unique exact normalized
fingerprint/description-referenced-source reuses. Dispositions are242 false
positives,164 accepted risks and198 informational records. These are analyzer
record counts, not604 vulnerabilities or fixes. Seven old library fingerprints
move/change; none is declared a resolved vulnerability merely because it disappears.
Accepted authority, token/dependency, timing and operating risks remain accepted
risks, not silently closed findings. Reuse does not establish all mutable or
opaque transitive dependency behavior.

Two new High/High `incorrect-shift` records are narrowly assessed false positives.
The actual Yul deliberately shifts the constant1 by a masked0..255 distance to
set a presence bit or form its lower-bound mask. Slither's installed heuristic
flags a constant shifted value with a variable distance; this is not proof of
reversed operands. Caller1..1000 bounds, compiled offsets, four-word scanning,
scratch memory and the nonzero guard before BitMath were inspected. Both
alerts stay in the review with their exact identities and explanations; no
detector, severity, source check or matching rule is suppressed. See the
[pinned Yul semantics](https://docs.soliditylang.org/en/v0.8.26/yul.html#evm-dialect)
and [EVM shift definition](https://eips.ethereum.org/EIPS/eip-145).

The refreshed default now selects
`evidence/bitmap-static-20261203/static-review.json`. The old F6 review remains
byte-exact and demonstrably refuses this current scan. The only checker code
change is that selected path; normalization, duplicate handling, accepted
dispositions and narrow existing write-bundle rules are unchanged. Three NEW
focused methods verify the actual complete detector projection, current100-source
pins, preserved F6 refusal and actual CLI success/failure/missing-record behavior.
Two affected existing admission methods also pass after replacing obsolete
metadata assumptions with actual ignore-compile facts and an independently
derived source delta. No unchanged test methods run. No Solidity source, entitlement, safeguard,
currency, gas/padding limit, ABI or permission changes.

A bounded compiler-advisory delta review also checks the changed bitmap and
new BitMath edge against the retained November assessment. The observed
[official registry](https://raw.githubusercontent.com/ethereum/solidity/develop/docs/bugs.json)
adds SOL-2026-9, requiring ABI-v1/legacy codegen; unchanged viaIR excludes that
condition. No newly relevant trigger was identified in the delta. This is not a
renewed whole-project AST/IR proof, an immutable registry capture or a compiler
correctness guarantee; fetch/version limits remain explicit.

[Machine evidence](../evidence/bitmap-static-20261203/INDEX.json) binds the scan,
all604 assessments, complete detector projection, reuse/removed-record proofs,
tool and compiler identities, and focused gate checks. Repeated element/AST
metadata stays in the exact private raw122MB capture; the public projection
retains every record's original classification and description in order. It is
not a second scan or a synthetic clean report. Raw and projected in-process
strict checks both pass. Windows findings-present exit4294967295 remains recorded;
it is not relabelled exit0. This source-specific internal static gate is complete,
not a green full CI run, independent audit, provider/market qualification or
deployment/sealing/service approval. Existing environments and the paused
heartbeat are unchanged. **Production remains NOT APPROVED.**

## Maximum-wallet follow-through: CWR07

**The actual R10 isolated maximum journey passes:** 1,000 genuinely minted and
activated normal-F6 NFTs, 66 financial descriptors and eight cards complete in
**98.230088 seconds / 35 successful GETs / 1,181 client-and-independent RPC calls**.
Final snapshot age is102.712s, leaving17.288s within the unchanged120s maximum.
The measured journey includes final independent raw financial/canonical proofs,
lossless bounded evidence capture and the complete86,400-second history. This
uses the new129-file R10 reader generation, matching reviewed catalogue/checkpoint
and three read-only Source10 consumer changes. [Machine evidence and exact
scopes](../evidence/wallet-1000-20261201/INDEX.json).

This closes the finite single-owner/one-main controlled-fixture maximum-view
measurement, not the whole CWR07 release gate. The R11 mixed four-worker and
HTTP/timeout results below are separate new evidence. Real-provider latency/
quotas, sustained or complete-wallet concurrent operation, mixed-owner/rarity,
residual/lineage and matching site/service/checkpoint adoption remain separately
qualified. Prices, randomness, depth and historical chronology are controlled test
dependencies. Frozen protocol contracts, financial rights, full24h, request/cache/
gas/queue limits, existing environments and public-null/Anvil-only signing stay.

The following source-specific history explains the changes and original failures;
earlier timings are not measurements of the final R10 consumer.

The new source candidate reduces aggregate helper calls from375 to334 per
1,000-NFT earnings page by using15-ID internal groups (ownership pages remain16;
each helper remains at most3NFTs/four currencies). A duplicate prefetch is skipped
only for the exact initial projection/transport/block/currencies. Currency-wide
cohort/GCD calculations are shared inside a request; every NFT's own actual
claimable, earned, paid, ownership and replay checks remain.

The offline checkpoint builder now verifies all currencies in independent15-NFT
raw-cache groups, retaining one whole-job budget. It rejects an enclosing cache
rather than resetting one, and releases completed groups without dropping a
monetary assertion. Defaults remain60s/4096logical/8192POST, with the existing
3600s/65536 ceilings. The new isolated maximum job selects600s/65536/65536;
HTTP still has25s/1024/2048, full86400-second history and120-second maximum age.

An optional source/configuration-bound runtime catalogue removes repeated Python
Keccak computation without skipping a live canonical code read. An offline
producer/checker recomputes Ethereum Keccak against reviewed address/code pins;
separate review pins the index SHA and binary-body SHAs. Every reader compares
its own actual code bytes and its own expected pin. The1MiB index,24576-byte
bodies and64KiB entries retain the shared8MiB cache bound. Unknown/missing/changed
catalogues fail closed; the default keeper and pure-hash paths remain. This is
trusted reviewed static data, not a proof of log completeness or a financial
cache. It requires a NEW reviewed checkpoint and separate adoption.

Eighteen NEW aggregate/checkpoint/catalogue methods plus five affected wire-
capture methods pass, with receipt scopes retained. The injected1,000-NFT/four-
currency page uses334helpers/561logical calls/173175bytes and takes5.625s without
physicalHTTP; it is not a real-provider performance result. The17-NFT/65-currency
checkpoint composition uses251calls and472860 peak retained bytes. Historical
contract/browser/keeper suites were not rerun. No safeguards, rights, public
signing, live services or existing Anvil state changed.

**Historical maximum qualification sequence.** The genuine normal-F6
fixture now has1,000 actually minted/activated NFTs,65 royalty currencies plus
fixed ZZZ (66 financial descriptors), full86400-second history, one owner and one
physical main position. Randomness, prices and market depth are controlled test
dependencies, and historical chronology is explicitly simulated.

The V7 source-bound checkpoint passes in155.815709s with11,676 logical reads and
23,349 POSTs under the selected600s/65,536/65,536 offline bounds. Independent
review verifies the literal1,000-NFT shares, weights, exact LP units, royalty
cohorts/cursors and eight historical card references. Passed catalogue,
checkpoint, review and configuration artifacts are reused byte-exact, with
separate provenance; they are not rerun or relabelled after source changes.

The first actual consumer probe is NONPASS: protocol and ownership/summary
complete, but the third GET (1,000-NFT/four-currency earnings) returns503.
A direct same-budget diagnostic identifies the unchanged8MiB canonical-cache
ceiling during initial prefetch, with673/1,024 logical reads and1,345/2,048 POSTs
used after2.752s. This is not a25s or RPC-count exhaustion. No full97-GET campaign
was launched against this known refusal. A separate profile identifies repeated
raw ownership-history work and constructor cost; profiler times are not latency
qualification.

The follow-up source streams complete15-NFT identity/monetary proof groups before
releasing their temporary replies, retaining global captures, transport identity
and the same whole-request budget. Eight NEW focused group methods pass; earlier
V7 methods retain their original source scopes. The guarded ownership-summary
candidate uses the already reviewed checkpoint's compact history and existing
bounded helper, with live owner/custody/value/claim and final checks retained.
It requires a NEW matching catalogue/checkpoint and actual120s qualification.

The NEW V8 source-matched catalogue and checkpoint now pass independently:
93 runtime pins/31 distinct bodies, full Ethereum Keccak review, a16,323,466-byte
checkpoint built in153.579074s with11,676 logical reads/23,349 POSTs, and1,077
independent live review reads covering all1,000 NFTs and eight card references.
The original raw database is unchanged. The first V8 consumer probe remains
NONPASS: its first GET receives502 in7.14ms, before any API result. The lab
controller did not wait for a listening API; process startup is not readiness.
A new bounded OS-owned listener gate precedes the follow-up, reusing
these exact passed artifacts. The502 alone does not establish an accounting
defect, and the empty selected Nginx error log does not prove its precise cause.
The failed probe and metadata-export formatting failures remain preserved;
no full97-GET campaign ran against that refusal. All C851 units are stopped.

The subsequent C852 reuse and owned-listener checks pass. All five sampled GETs
return200: protocol1.522s, sixteen-ID ownership1.544s, the actual1,000-NFT/four-
currency earnings page5.543s, one card detail2.133s and its history2.267s.
Thus the original8MiB aggregate refusal is fixed. The sample takes13.089s, but
does not pass final proof: the separate NFT valuation wrapper reports unavailable
under the proof tool's500k allowance. Whether that wrapper needs more gas remains
unverified; API200 alone is insufficient proof of every field. A diagnostic also
finds a confirmed tool ABI error: `Strategy.validateExitPrice` returns one uint160
word, not zero words. The corrected diagnostic reaches the stopped-node guard and
sends no RPC; neither failed diagnostic qualifies a new gas allowance.

Extrapolating the captured serial request costs gives about228s before final
proofs, not an actual full-journey measurement. No unchanged HTTP sample or known
over-budget97-GET campaign is rerun. All C852 services/node are stopped. Candidate
reader generation **R9** therefore adds default-off eager immutable checkpoint
admission and selected independent seed materialisation, retaining fresh workers,
per-child file/source/parsed identity checks, all live proofs and full86400s.
It is not old website Source9 or canonicalV9. Eleven NEW codec methods and ten
NEW accounting/integration methods pass in their captured draft source scopes.
Nine unique NEW transport methods have passing scoped evidence: three original
passes are reused, while only the five failed/error controls and one NEW early-
cancel control run after correcting Windows fixture faults. The original NONPASS
is retained. Transfer begins after tracked spawn; uncertain sender/child cleanup
quarantines the slot before reuse. These finite Windows controls do not establish
actual Ubuntu maximum-memory or120s performance. Exact125-file R9 source staging
passes without application execution/adoption. The subsequent NEW source-matched
R9 catalogue/checkpoint passes in153.556955s with11,676 logical reads/23,349 POSTs;
its independent1,077-read review covers all1,000 NFTs and eight card references.
The immutable original history database remains unchanged. No existing release,
checkpoint, site, service or journal is adopted.

Actual isolated Ubuntu R9 admission/IPC measurements now pass. Profiled fresh-
worker construction falls from2,092.093ms to26.233ms; profiler timings are not
HTTP qualification. The actual four-client WorkerPool executes two **serial**
requests in distinct fresh supervisors: a16-NFT view in948.644ms and a1,000-NFT/
four-currency aggregate in4,604.375ms, including private-pipe transfer. Both
children are reaped. Sampled summed RSS peaks at275,378,176bytes under the
unchanged512MiB job limit; shared pages may be counted twice, and this is neither
cgroup peak nor four-request concurrency evidence. A separate15-call NAV review
confirms the actual NFT wrapper is available at1M gas and matches independently
valued physical LP plus attributed balances/shares; the tool's500k **outer**
wrapper allowance was insufficient. The approved500k **inner LP-component**
allowance and every product limit remain unchanged. Completed transient units
are authenticated against immutable launch receipts; unavailable OS exit status
is reported unavailable, never invented as zero. All C853/C854 units are stopped.

At the R9 source, full120s remains open: the measured63 ownership pages plus17 aggregate pages
already forecast about138s before cards/final proofs. No known-over-budget97-GET
campaign is rerun. The new explicit opt-in R10 complete-wallet summary retains
every actual NFT valuation, ownership, custody, status, native reward and ordinal
proof while grouping all1,000 NFTs in one bounded request. Existing earnings and
eight-card checks remain; old16-ID routes keep their profiles. A separate pinned
2,682-byte constructor-only helper uses fixed bounded STATICCALLs; it changes no
frozen protocol contracts. Backend flag1 is bound before NEW catalogue/checkpoint
construction, and Source10 requires its separate explicit manifest/capability.
The compiled helper, backend and three read-only consumer modules pass34 unique
NEW focused methods in separate scopes:9 helper-protocol,13 backend,3 tiny-fixture
EVM and9 consumer controls. Original fixture refusals, incomplete capture and
timeouts are preserved; only affected failed methods repeat. EVM node output
now avoids undrained pipes; the nested CREATE negative carrier does not qualify
provider availability for a failing top-level creation call. The
[scope record](../evidence/wallet-1000-20261201/FOCUSED_SCOPES_R10.json) separates
known method executions from unique passes and the prior unknown capture.

Exact129-file R10/26-file website source-only staging passes; the unexecuted
generation draft with a stale inherited ingress pin remains preserved. The
matching R10 catalogue and16,324,232-byte checkpoint now pass:153.349416s,
11,676 logical reads/23,349 POSTs, checkpoint SHA `a421f8917e79f453096613ff647360b2f2178fbe9e8af88ce2cb51429d9c4b3c`.
The first independent reviewer refused because its expected identity omitted the
required new flag. A NEW reviewer explicitly requires integer flag1 and includes
that key; all financial/source assertions remain. Two NEW offline identity
controls pass, followed by the actual corrected1,000-NFT independent review and
checkpoint binding. The passed catalogue/checkpoint are reused byte for byte;
no successful construction or unchanged suite is repeated.

Serving preparation subsequently refuses before HTTP. Stopped diagnostics show
ProjectionError and a restored latest header22,422.826s old, which cannot satisfy
the unchanged120s snapshot rule; the original helper did not retain the exact
exception message. The continuation must establish a genuine fresh head and
indexed anchor before freshness-dependent preparation, retain startup age and
then capture the real consumer snapshot. No timestamp, source, balance or guard
is rewritten to pass. Fresh-head preparation subsequently passes. Its first
protocol GET then refuses404 because the private ingress expects `/v1` while the
Source10 manifest uses `/api/v1`. The corrected private exact allowlist strips
only `/api`; the separately added public prefixed template retains the existing
root template, common limits, fixed upstreams and three exact POST routes. This
is source-only; production POST/Origin/provider/rollout remain unqualified.

The affected five-GET probe then passes in11.304s with independent1,000-NFT
financial proof and a conservative102.258s whole-journey forecast. Full startup
next refuses before HTTP: the readiness helper reads a global Linux TCP table
and exceeds its1MiB bound. A NEW kernel-filtered listener query checks only the
owned ports/PIDs/inodes/identities within the original16KiB output and readiness
time bounds. The full-only continuation authenticates and reuses the successful
catalogue/checkpoint/review/binding/serving/manifest and historical micro forecast;
it cannot repeat those passed stages. After new real-UTC head/indexer catch-up,
the actual35-GET journey passes with the measurements above. Every final proof,
capture and freshness check is inside120s, and its owned services/node stop.
Original stale-head,404 and readiness failures remain failed evidence; no old
head, failed readiness or successful micro is relabelled as a full run.
Public-source staging itself runs no service or financial operation.
[Sanitized actual R9 evidence](../evidence/wallet-1000-20261201/ACTUAL_ADMISSION_IPC_AND_NAV_R9.json)
does not establish real-provider, lineage, residual, rollout or production approval.

Original refusals remain: pruned historical transaction-body metadata, worker
input permissions, bootstrap-versus-NFT creation metadata, a verifier's incorrect
activation/share event-order assumption, a saved fee-basis alias, and a laboratory
identifier replacement that changed a hash literal. Each is distinguished from
production code and economic behavior. The old substitute Access/Registry
fixture,121.438s model,32-NFT failures and moving-head proofs keep their original
scope; none is relabelled as the new maximum pass. Provider, lineage, residual,
sustained operation, consumer/service adoption and production approval remain
separate.

## Four-worker wallet isolation and cleanup: R11

**The isolated mixed four-worker and HTTP/timeout checks pass.** The new129-file
R11 runtime changes only six lines in `frontend_api/worker.py`; the other128
runtime files,26 website source files and frozen F6 protocol stay unchanged.
The confirmed defect was pool ownership: a poisoned supervisor left the available
queue without a pool-owned reference, allowing its temporary resource state to
be finalized before uncertain cleanup was resolved. An immutable tuple now keeps
exactly the original bounded supervisors until service teardown; no poisoned
slot is automatically reused and no budget, permission or financial rule changes.
Three NEW focused methods pass once, using synthetic clients, weak references
and real temporary directories; they prove ownership and clean reuse, not real
child IPC or financial behavior. Separate new descriptor-schema controls address
the private fixture correction described below.

Worker.py is explicitly checkpoint-semantic. A NEW schema2 checkpoint,
16,324,232bytes/SHA`0a0bf71fc32f5c3eb5b29682c67c399ddd1ef8b01cbbfe7ac97a22d6dcfedf3c`,
builds once in151.716296s with11,676logical reads/23,349POSTs. Independent review
checks all1,000NFTs/65 royalty currencies/66 descriptors in1,077reads/1.389s,
then binds that exact new artifact. The original database remains byte-exact.
The static catalogue and its original R10 Keccak receipts are reused only after
checking its five unchanged semantic sources, configuration identity and all31
body SHAs. This is compatibility reuse, not a fresh Keccak run or relabelled CP.
The [source-scoped evidence index](../evidence/wallet-concurrency-20261202/INDEX.json)
binds current reader generation `e6b16f59…` and all retained provenance.

Actual normal execution uses four distinct fresh children and supervisors over
two genuine UTC anchors3458/3459: one1,000-NFT complete summary and three
1,000-NFT/four-currency earnings slices(offsets0/4/8). All1,000 IDs,66-descriptor
inventory, actual summary LP/native values, selected raw-unit all-time/24h vectors,
canonical context and full86,400-second history checks pass. Old C859 financial
references are reused only with exact source/state identity, no new income and
proved unchanged window membership. These are four mixed requests, not four
complete35-GET wallet journeys or concurrent return of all66 monetary rows.
The fifth request raises ServiceBusy without another child. All slots, senders,
children and temporary request directories settle before a real healthy request.

The normal phase finishes in16.215695s; individual summary/aggregate calls take
11.063/14.325/14.273/14.289s. Final oldest-anchor age is22.441s/120s. Actual kernel
whole-group peak is504,582,144bytes(**481.207MiB/512MiB**), including the parent,
children, private transfer and measurement wrapper. Every memory.events counter
is zero. This is a true charged group peak through descendant cleanup, not sampled
summed RSS. The remaining30.793MiB is finite observed headroom, not a service SLA.

A separate actual loopback HTTP phase keeps the default two-active-per-client
and eight-connection limits. Two reads are active; the third returns429/client_busy
without another child. One real socket disconnects, the other financial reply
matches exactly, and admission/workers/senders/temp directories recover. This
proves bounded completion after disconnect, not immediate cancellation. A harness
then stops one exact owned child immediately after stock spawn while it awaits
private admission. The unchanged30s watchdog terminates/kills/reaps it in31.011s
including cleanup; the sender settles and the exact timed-out supervisor performs
a fresh stock read. That final call is direct WorkerClient recovery, with the
four pool slots independently shown healthy; no FIFO rotation is fabricated.
This phase finishes in41.836150s, final age68.268s/120s, charged peak343,556,096bytes
(327.641MiB), with every memory.events counter zero. Both producers, wrappers and
units exit0; peaks are captured while only the wrapper remains, then the owned
groups/node stop. The original60s/512MiB lab and25s/30s/API/cache/gas limits stay.

Original refusals remain NONPASS: C861 stopped before node/RPC startup because
preparation and reuse both exclusively created REFRESH_STOP. C862 observed four
children and overload refusal, but its private comparator received four-field
configuration descriptors instead of three-field manifest descriptors; financial
comparisons were not reached. Its live peak was below512MiB, but final cgroup
files were unavailable, so it did not qualify memory. Fresh C863 fixes only the
private marker/context mapping and lifecycle capture. Full configuration and live
runtime-pin checks remain; the unchanged checker now validates all66 descriptor
identities before requests. The bounded wrapper preserves the actual producer
exit while retaining the group for final kernel evidence. No old output is repaired.

This single-owner/one-main controlled F6 fixture does not establish distinct-wallet,
residual/lineage, real-provider/TLS/proxy, sustained-load or whole concurrent-wallet
acceptance. Randomness/feeds/depth and historical chronology retain their labelled
test scope. Existing services/sites, Anvil8902, NFT/LP/balances, journals, public-null/
Anvil-only signing and the paused heartbeat remain; production is NOT APPROVED.

## Card and history request-cost reduction

This follow-through uses contract baseline `0510bd7c` and unchanged website
baseline `cccaa5fb`. Existing `wallet_read_batch:1` now scopes individual NFT
detail and earnings reads to the already bounded canonical raw cache. The
original accounting bodies are unchanged. Exact canonical raw code must be
retained separately for each target/block/transport before its actual Ethereum
Keccak digest may be reused. Every consumer still compares its own expected
runtime pin; metadata shares the unchanged64KiB-entry/8MiB-total cache and clears
on exit. Uncacheable/full entries hash normally. There is no cross-request trust,
new source flag, crypto dependency, larger budget or relaxed age. The physical LP
observer's optional digest callback defaults to its original keeper behavior.

Six distinct NEW methods cover actual SQLite/checkpoint/replay DTO parity,
transfer/late activation/growth/LP conversion/claims/dormant boundaries, unchanged
live proofs, aliases, expiry, faults, cleanup and digest bounds. Both the actual
Projection and physical observer reject their own wrong expected pin after a
digest hit. The corrected composed method passed at the wrapper-only stage and
was rerun only because the digest change affects it. The other three passing
wrapper-hook bodies were not repeated. The first invalid bare-geometry fixture
and a runner syntax refusal before any test are retained separately. These
controlled checks are not EVM/provider/HTTP or maximum-workload qualification.

The first wrapper-only Ubuntu micros still took3.226s/NFT and3.238s/earnings;
actual transport occupied only about0.575s/0.567s. Their128.163s extrapolation
already exceeded120s before overhead, so the full known-failing journey was not
repeated. This measurement motivated the additional digest reuse; a forecast is
never consumer acceptance.

The isolated restore also exposed duplicate zero-height block records in the
pinned Anvil1.4.4 serialized state. Its original strict numeric-genesis gate
failed. One empty head/catch-up stage was mistakenly allowed by an exit-zero
capture before that JSON failure was inspected; no protocol transaction occurred.
Capture and runner now both refuse incomplete gates, and later mutation requires
an authenticated admission marker. A proposed deletion derivative correctly
refused because historical references existed. The final separate derivative
retains all461 block records and all12 references, permuting only four existing
zero slots so the independently authenticated genesis is loaded last. All457
nonzero positions and five other state components remain exact; original
snapshots/DB/WAL/SHM are untouched. The pinned loader's
[serialized HashMap ordering and last-number insertion](https://github.com/foundry-rs/foundry/blob/05794498bf47257b144e2e2789a1d5bf8566be0e/crates/anvil/src/eth/backend/mem/storage.rs#L378-L393)
explain the behavior. Actual fresh gates verify numeric0, creation states30/31,
445/current and all123 accounts; this does not claim genesis-state or `earliest`
tag recovery. The successful finite restore does not erase the failed gate.

The final affected Ubuntu Source10 composition completes the full32-NFT wallet
and all eight cards in **83.708 seconds**, with36 real API GETs and
381 direct consumer RPCs. All66 currency descriptors, full86400-second
history,96 independent on-chain wallet-total reads, each card's own canonical
LP/native comparisons and the final identity/freshness checks actually finish.
This is a scoped fixed-head/local-provider pass, not1000-NFT, moving-head,
maximum-lineage, live market or production-provider acceptance.

The first digest-candidate run reached its final application assertions in
83.825 seconds but its combined pretty-printed evidence file exceeded the1MiB
artifact limit. It remains NONPASS. Only evidence capture changed for the final
run: one complete wallet file, eight complete card files and a hash manifest,
each still bounded to1MiB. Reconstructing them must match the original compact
payload digest. No consumer assertions, request pacing, monetary/resource limits
or production sources changed for that affected capture rerun. New checkpoint
construction separately passes3098logical/6194POST/4.86628s; matching adoption
still requires explicit review. Independent economic/preservation conclusions
are in the evidence index; original failures are not relabelled.

Final source-scoped results and preserved failures are indexed in the
[card/history evidence](../evidence/wallet-cards-20261127/INDEX.json).
Full normal1000-NFT/lineage/provider/concurrent acceptance remains separate.
The subsequent CWR09 work below fixes the old latest-NFT/history race through an
explicit fixed-block capability; its finite moving-head proof is not sustained
provider or maximum-workload acceptance.

All existing25s/1024logical/2048POST/1MiB,120s freshness,86400s history and
financial/helper/transaction limits remain. Matching new checkpoint/review/config
pins are required; source publication changes no site, service, old checkpoint,
journal, signer or paused heartbeat. The pure keeper helper's hash changes but
not source13/19 membership: keep original packages with their original release.

## Coherent cards while confirmed blocks advance

Against contract baseline `c0dba1c5` and website baseline `cccaa5fb`, CWR09 now
uses additive `fixed_block_nft_view_profile:1` only for accounting7 with both
reviewed ownership and earnings history. New GET detail and earnings routes
accept the same canonical decimal block number and exact nonzero lowercase
hash. Both reuse the original complete financial bodies. Default/latest paths
remain unchanged; unknown advertised versions or a failed fixed route never
silently become latest data. Separate fresh transaction preparation is unchanged.

Every read retains live chain/deployment, exact expected hash, confirmation,
timestamp and final proof; the original120-second expiry never restarts. The
full86400-second history and exact whole-unit/per-owner/current-currency books
stay. The website distinguishes NFT-specific provenance from the existing
earnings provenance shape. Only request-stage429/503 may show history unavailable
after fresh proof; HTTP200 wrong anchors/currency books, cancellation, reorgs,
lost depth or expiry reject the read. Signer and public configurations stay exact.

Four NEW backend methods pass across4+2+1 staged invocations. Initial fixture
failures are preserved: missing mintEndRevision data, a reassigned test-clock
callable and indexer-progress metadata expected to stay static. Corrections only
change those test seams; HTTP/worker passes were not repeated. The final literal
block100 transfer and7-unit royalty claim are visible only in the new block:
fixed99 preserves the old owner/unclaimed7 and complete DTOs except explicitly
asserted head110→111 and four indexer_next_block100→101 metadata paths. Financial
body/default AST equivalence is independently recorded. Five NEW website
methods pass on their first run, using original source10 DTOs/native proofs with
declared head/activity/wallet-assembly seams. No unchanged suite/body reran.

One actual Ubuntu normal F6/32-NFT/65-royalty-currency/66-descriptor wallet plus
eight-card composition completes **84.262s**,36GET/381direct RPC.
All NFT/history reads remain459 while genuine confirmed heads become460/461.
The first history succeeds with indexer_next460, deliberately behind the new
head; normal one-header catchups then reach461/462. The second history remains
459 even when the database is ahead. The browser stays GET/read-RPC only; a
separate pinned operator mines exactly two empty UTC blocks and indexes them.
All96 independent monetary reads, eight card comparisons, complete raw totals
and final canonical/identity/freshness checks finish. The unchanged fixture
uses one API confirmation; this is not the keeper's12-confirmation qualification.

Actual final snapshot age is **114.514s/120s**, leaving only **5.486s**.
Approximately30.25s of initial lab-head age precedes the consumer run. Preserve
this thin finite margin; do not infer36s of age headroom from elapsed time or
rerun unchanged source to manufacture a better result. Actual providers,
1000-NFT/lineage, recent-window boundary and sustained concurrent operation
remain open. Original income predates this day's window; empty heads are not
new income. Constructor, prices, market depth and all transaction limits retain
their original controlled scopes.

New source-bound schema2 checkpoint construction separately passes3098logical/
6194POST/4.867401s. The122-file runtime closure and26-file website map remain
explicit; old source/checkpoint/configuration bytes are not relabelled. An outer
capture CLI's missing mover selector was corrected before that stage, without a
product/controller change. Final dumpState(false) is CURRENT-account preservation
only under unchanged caps, not an archive recovery snapshot; the original full
archive input remains retained. The [machine evidence](../evidence/wallet-moving-head-20261127/INDEX.json)
owns exact results, independent reconstruction and final123-state/host checks.
Publication adopts no service, site, checkpoint, journal, signer or paused heartbeat.

## Markets, prices and execution

Production-pool selection is operator-deferred. The recorded native ETH/ZZZ integration target `0x501122bfd256e408a63bddad901cc19a2512d74b2006f0474a3cf480e94afe1b` remains authorized for isolated testing, including explicitly synthetic depth; it is not a launch choice or independent market-depth proof. Preserve its configuration and the original empty-state observations. No replacement pool, WETH principal route or hook may be admitted automatically.

The operator selected spot for both placement and independent valuation; do not introduce TWAP automatically. Two ETH feeds using the same ZZZ pool are not independent ZZZ sources. Qualify two independent source paths, external depth excluding PoPL LP, actual directional fees, slippage, complete execution costs and same-core reference exclusions. Latest recorded route screens do not qualify a complete production route/source pair. Solidity's reviewed manual v3 earned-conversion capability is distinct from the current zero-wrapper graph and worker; configuration alone cannot enable it. [Prices](../docs/POOL_SPOT_PRICE_SOURCE.md), [routes](../docs/TYPED_V4_ROUTES.md), [reference swaps](../docs/REFERENCE_SWAP_EXECUTION.md), [services](../docs/PRODUCTION_SERVICES.md).

## Mint, randomness, metadata and irreversible setup

The selected mint design remains custom Merkle qualification: initial 20 free team / 500 same-price allowlist, one per listed address / 480 public FCFS, variable future windows/counts, original-recipient lifetime restrictions, unused allowlist rollover and reserved unused team slots. Paid price is 0.05 ETH gross by default, actual platform fee deducted, recipient receives net and gas is separate. Standard signed-stage adaptation was not selected. Actual OpenSea custom-drop onboarding, singleton/helper compatibility and fee terms remain unqualified.

The one-hour royalty opening supersedes the earlier 24-hour draft. The final OpenSea end must match the NFT end; claims open at end+3,600 seconds. Initial-cohort activation must finish strictly before the cutoff. Unset/past ends reject minting; once the old end has passed, there is no administrator extension or clock pause. Future currency admissions and pathological-token costs require separate gas/operating review.

Randomness still needs a qualified live coordinator/service, funding, callbacks, confirmations and unresolved-request response; a candidate address is not qualification. Administrator rarity selection, rerolls and silent provider rotation with unresolved requests remain excluded. Artwork distinguishes the 1,000-entry inventory, 542 selected base looks and 2,784 supported renderer states. Actual immutable content/root, hosting, cold tokenURI, marketplace cache/ERC4906 and sound/display behavior remain release checks. LP-exited differs from Dormant and retains royalties. [Mint](../docs/OPENSEA_MINT.md), [qualification](../docs/MINT_INTEGRATION_QUALIFICATION.md), [artwork](../docs/ARTWORK_PUBLICATION.md), [lifecycle](../docs/METADATA_LIFECYCLE.md).

## Backend, history and website consumers

Current source10/schema5/mint2/V10 read and unsigned-review support is implemented locally. Source9/V9, historical native/current profiles and actual served environments retain distinct identities. Public deployment/signing is null/disabled; the shared browser signer remains Anvil-only. A future production submission path needs separate review rather than silently extending that signer.

Complete ownership assembly requires every fixed-block page with exact owner/chain/NFT/configuration/block/digest/count and order; at most 16 IDs per page means 63 pages for 1,000 NFTs. A final page or eight cards is not a full wallet. The controlled source9 80-GET wallet/cards run finished in 98.834 seconds; final age 116.018 left only 3.982 seconds under 120. This is thin synthetic evidence, not robust provider/HTTP/full F6/V10 qualification. Profile1's 1,000-by-66 earnings cross-product remains outside the120-second envelope. Optional profile2 replaces that cross-product with separate63 ownership/LP plus17 full-wallet earnings slices:80 coreGETs before protocol/cards/final provenance. This is a source improvement; actual provider/F6/V10/maximum-lineage/freshness qualification remains open. Keep explicit incomplete/unavailable states, 1,024-read/1 MiB limits, ingress/concurrency budgets, and cache encoded key+JSON bounds of 64 KiB/entry and 8 MiB total.

Claim planning retains fresh complete validation and first-success safe prefixes; 32 is a count ceiling, not gas or optimal packing. Historical data requires canonical lineage, reorg rollback, exact raw amounts and the complete 86,400-second suffix. Changes to checkpoint semantic source require separately reviewed rebuild/re-pin for the matching consumer; preserve original checkpoint/review/DB/WAL and explicit codec generations. [API](../docs/FRONTEND_API.md), [claims](../docs/CLAIM_PLANNING.md), [checkpoint](../docs/EARNINGS_CHECKPOINTS.md), [history recovery](../docs/HISTORY_RECOVERY.md), [ingress](../docs/API_INGRESS.md).

## Complete-wallet financial read improvement

The optional API configuration `wallet_read_batch:1` selects wallet view profile2
only with accounting7 and configured complete earnings. Omitted/zero retains
profile1. Source9/source10 consumers independently prove all16-ID ownership/LP
pages, then assemble four-currency earnings for the complete current-owner NFT
inventory. Every slice binds the same block/configuration/IDs/count/digest and
complete currency coverage. Legacy compact-reader logic remains byte-identical;
unknown capability or a failed advertised endpoint cannot silently fall back.

Per-NFT whole-unit earnings and paid/converted balances are reconciled before
wallet aggregation. Claims/conversions/transfers/imports are not extra income;
lifetime earnings follow the currently held NFTs, including earlier owners.
Currency filtering reduces account bookkeeping without dropping global ledger
events, tree state, faults, cohorts or exact rounding. The complete86400-second
raw suffix remains mandatory and boundary semantics stay unchanged.

A separately pinned constructor-only STATICCALL program runs through canonical
creation eth_call. No helper is deployed, transaction signed, state override
used or wallet gas paid. Each call covers at most3NFTs/4royalty currencies and
uses fixed24M total virtual gas,50k plain/500k LP/1M royalty getter bounds;
successful wrong-size replies are integrity failures. Requests still decode and
authenticate individual raw getters. Explicit failed getters are retained only
inside the request, with no uncapped retry or cross-request financial cache.
The existing25s/1024RPC/2048POST/1MiB,64KiB-entry/8MiB cache and120s freshness
limits remain. A legitimate expensive view or long lineage may still refuse.

Review found and fixed three related issues: bind live mint ordinals to replayed
immutable mint history; classify contradictory prefetched replies as fatal
integrity errors; index each NFT's conversion history once and avoid creating
unselected zero paid-currency rows. ETH conversion credits retain all source
currencies, including those outside the current slice.

Checkpoint semantic source now includes the reader/helper source and artifact.
Old artifacts keep their exact original bytes and cannot be relabelled. Adoption
requires a NEW independently reviewed/re-pinned matching checkpoint and a
separately authorized worker/proxy/consumer rollout. Current protocol contracts,
public null configurations, Anvil-only signer, services/sites/chains/journals
and paused heartbeat remain unchanged. See [operator procedure](../docs/OPERATOR_MANUAL.md#optional-profile2-separate-complete-wallet-earnings).

### Focused wallet-read verification

| Partition | Actual evidence and scope |
| --- | --- |
| Exact backend |25 distinct NEW methods have staged PASS records:21 in completed receipts and four diagnostic passes retained from an interrupted campaign without a final source-stability receipt. Full-day boundaries, exact rounding/phase, claims/conversion/transfer, checkpoint source refusal and wrong live proofs are covered. This is not one final25-method suite. [Method ledger](../evidence/wallet-aggregate-20261127/BACKEND_VERIFICATION.json). |
| Maximum controlled wallet |1000 NFTs/66 descriptors complete all17 earnings slices, each under existing25s/1024RPC/1MiB bounds. Exact lost stdout measurements remain null; no invented latency/RPC maxima and no duplicate run. Deployment/getter/history/clock truths are injected. [Assertions](../evidence/wallet-aggregate-20261127/MAXIMUM_ASSERTIONS.json). |
| Read helper |Nine NEW protocol methods and two NEW actual EVM methods pass in distinct stages. The affected conflict method was rerun only after its fatal-classification fix. The EVM stage uses five compiled runtimes installed on a fresh owned node; actual constructor creation eth_call/STATICCALL executes, but normal F6/Robinhood/provider support is unqualified. |
| Browser consumer |24 NEW profile2 checks plus one affected existing future-capability assertion pass. A separate NEW actual backend-to-JS composition passes for17NFTs/five currencies, independent raw/USD/LP/ETH totals and unchanged request pacing. Its native/runtime/geometry/clock seams remain explicit. [Composition](../evidence/wallet-aggregate-20261127/consumer/composition-002/RESULT.json). |

Original nonpasses remain recorded: two read-helper receipt-setup failures ran
no EVM method bodies; the backend campaign was interrupted for repeated test
selector hashing; two many-conversion fixture failures preceded only that
corrected method's rerun. The first JS composition rejected an incomplete
controlled lifecycle. Its replacement was regenerated through actual readers
after completing the fixture truth, with no production guard weakened or DTO
edited after production. Original and replacement fixtures retain distinct hashes.
No unchanged test body or normal contract/browser/keeper suite was rerun.

The [source and helper binding check](../evidence/wallet-aggregate-20261127/FINAL_SOURCE_STATIC.json)
verifies compiled creation bytes, reviewed standard input/settings and exact raw
source pin; the compiler input normalizes CRLF to LF. It also checks Python
syntax and unchanged protected files, browser signer and public configurations.
Callable/operator generated bytes remain exact and the83 Todo IDs/statuses stay.
All source-scoped receipts are indexed by [the evidence manifest](../evidence/wallet-aggregate-20261127/RECEIPT_MANIFEST.json).
Actual current-F6/provider gas, archive/maximum-lineage, complete120s journey,
HTTP/host/concurrency and reviewed rollout remain open under CWR07/Q06/P17.

### Actual F6 and provider follow-through

The saved normal F6 fixture authenticates39 construction instances,123 runtime
roles,32 actually activated NFTs and65 royalty currencies/66 descriptors. Its
original snapshot lacks creation-time historical states; the initial restore
correctly refused them. A separate31-transaction replay reproduces every original
hash/receipt/header root. A new snapshot adds only genuine historical states30/31,
preserving the original accounts, head,446 headers and444 transactions. The fresh
Ubuntu restore passes actual creation absence/runtime checks and all123 pins.
Original files and failed attempts remain unchanged.

That actual F6 check found a valid LP component view using304,131 gas; the original
250k helper allowance refused it. The operator explicitly approved500k per LP
view and three NFTs per helper. Total virtual gas remains24M, plain50k/royalty1M,
with no transaction, fee, accounting or protocol-contract change. The sum of
maximum child allowances is19.05M, leaving4.95M for constructor/return/other work.
The compiler artifact and Python/Solidity pins match. Three affected and two NEW
focused methods have scoped passes across separate stages; the original negative
fixture timeout is retained, not accepted as proof of a revert.

Offline checkpoint construction also repeated identical pinned royalty reads
per NFT;32 NFTs by65 currencies alone imply at least6240 uncached reads, above
the existing4096 logical build default. Opt-in profile2 now uses the existing
job-local canonical cache during build. Every decoder and economic comparison
still runs; chain/head/header/final checks remain live, and scope exit clears all
raw replies. Omitted/zero remains unchanged. Defaults remain60s/4096 logical/
8192 physical POSTs, with64KiB-entry/8MiB retention; HTTP limits do not change.
Four NEW focused methods pass for the build hook, cleanup/budgets, legacy path
and old-builder source-pin refusal. Actual economic construction is separately
qualified below; hook tests do not establish it.

The affected controlled1000-NFT/66-descriptor method completes all17 independent
earnings pages within existing request limits: maximum603 logical reads,
173,175 response bytes and7.437s/page;375 constructors/page. Its121.438s total
uses injected transport and zero physical HTTP posts. This is a per-request pass,
not a120-second complete-wallet or provider pass. The older1000-NFT gas fixture
uses substitute Access/Registry and lacks complete chain history, so it cannot
be promoted to normal F6 website acceptance.

Public-provider observations comprise30 original attempts and10 NEW calls for
the changed helper. Both reviewed endpoints accept the new canonical creation
call and its45-row wire. The separate old-block witness succeeds at Pinax and
fails with unavailable historical state at the official endpoint. Cheap wrapper
execution does not prove24M work capacity, real F6 getters, sustained quotas,
archive reliability, finality or a production provider plan. No provider is adopted.

The maintained Ubuntu indexer reconciles 415 original headers and 898 financial
logs against saved actual receipts. Its closed database is copied into a fresh
lab and caught up only with new genuine headers. The current builder produces
a new 566,584-byte schema2 checkpoint at the original block445 in 5.400401s,
using 3,098 logical reads and 6,194 POSTs; database bytes stay unchanged during
construction. An independent literal-event review checks all32 NFT rights,
65 original royalty currencies,66 descriptors and exact reserve/earned-unit
conservation, while the maintained builder separately verifies live per-NFT
balances. The one-hour royalty opening and complete86,400-second suffix remain.
The32 NFTs share one owner and Commun weight1; ETH+ZZZ are two assets, not
proof of two physical LP positions. Mixed-owner/rarity/residual cases retain
their separate qualification scopes.
These old income events precede the current24-hour window; new empty headers
do not create income. This fixture does not replace recent-boundary, claim,
conversion, predecessor-lineage or full1000-NFT qualification.

The first actual Source10/proxy journey stops503 on its second GET: the isolated
source package omitted the pure physical-LP reader `keeper.compound_policy`.
The direct failed-stage diagnostic confirms ModuleNotFoundError; no gas or
economic guard was bypassed. Exactly that published helper and its empty package
initializer form a separately pinned122-file consumer closure; the original120
producer/checkpoint source generation is preserved. The original failure and all
earlier archive/export/fixture failures retain their exact results. The actual
consumer outcome is recorded separately below and in the
[source-scoped evidence index](../evidence/wallet-f6-20261127/INDEX.json).

After adding only the missing read dependency, the affected wallet page passes:
511 logical reads/1,019 POSTs,10,751 bytes and3.025s. The second strict Source10
journey remains **NONPASS**:33 API requests/261 direct RPCs/117.628s. Protocol,
both wallet pages and all17 currency slices return200 by76.450s. The sixth card's
earnings request reaches the unchanged120-second snapshot expiry; the next
queued card refuses stale input. There is no rate, connection, periphery or RPC
budget bypass. Complete financial and all-eight-card final assertions, including
the harness's independent96 raw-total reads, are not reached. Twenty successful
HTTP replies cannot be promoted to a full-wallet PASS. No third whole-journey
attempt was made at that unchanged source and no freshness/timeout was raised.

The later affected card/history source passes the32-NFT composition as recorded
above. The newer R10 maximum-view result and its remaining provider, two-position,
lineage and operating scope are recorded in CWR07 above; this earlier source
does not acquire that proof. Existing consumers, services and public configuration
are not upgraded by these finite results.

All new Node/API/proxy processes are confined to their owned Ubuntu lab. Node is
the exact official v24.13.1 Linux/x64 binary checked against the HTTPS official
checksum manifest, without separately verifying its detached signature. The
existing SSH key's forwarding restriction is retained; no tunnel or production
runtime/service is installed. Existing services, sites, Anvil8902, journals,
keys and the paused heartbeat remain preserved. Browser signing stays Anvil-only;
public configurations stay null.

## Keeper, recovery and diagnostic data

Pending-first behavior, durable intent before signer launch, one known-hash receipt recovery, nonce/spend/fee-day anchors, locks and source identities remain mandatory. Ordinary confirmation retains the sampled 85% physical plus independent-reference trigger, 600-second window / 300-second maximum gap / 240-second source polling, durable 60–300-second jitter after the initial 12 hours, and deadline-driven polling. Hourly harvest is independent; compound cadence and geometry eligibility remain separate. Future Nitro profile2 requires its exact reviewed chain4663/inclusive-fee/type2/priority0/configuration procedure; omitted/profile1 and original pending schema remain unchanged.

Current output changes compact JSON while preserving every event, field, order and flush. Two health-ID previews are capped at 32 numerically sorted IDs with full counts, completeness and full-list ASCII SHA-256; the original complete journal remains authoritative. Exact pretty-output limits are 64 KiB for selection and 1 MiB for staging export. Desktop archive reads are bounded, stable and alias-resistant; a serial collector refuses new capture at 10,000 entries while still verifying identical retained files. There is no automatic deletion, journal reformatting or live host logging/retention adoption. Updated source13/19 pins require reviewed matching tools/policy; older packages keep their exact original release.

Finite backup, scheduler, alert, off-host possession, clean-root and once-only recovery results have separate source/fixture scopes. The fresh 45-file / 808,416-byte desktop kit recovered one actual locally accepted stock harvest with zero recovery sends, three native calls and four stock processes in 2,119/6,000 RPC; included/final NFT/LP/rights/reserve vectors matched before the independently retained node stopped. The first target's pre-execution namespace failure and fresh target2 continuation remain distinct. External OS runtime and the continuously retained isolated chain were dependencies: no physical second host, complete OS/chain restoration, production signer recovery or cross-host fencing was proved.

Current fresh capture used the original 900-second allowance and real clock. The older 86,400-second synthetic review allowance is historical and changes no live freshness policy; stock 600-second head, 30-second future and original harvest 180-second calldata guards remain. Never initialize a used sender, rewrite pending/hash/config/policy/time, widen a cap, reset an outbox/clock, guess a resend or repair a failed output in place. Preserve partial attempts and signer material separately. [Recovery](../docs/KEEPER_RECOVERY.md), [native backup](../docs/KEEPER_BACKUP.md), [scheduling](../docs/KEEPER_SCHEDULING.md), [sidecars](../docs/KEEPER_SIDECAR_RECOVERY.md), [alerts](../docs/KEEPER_ALERTS.md), [operator procedure](../docs/OPERATOR_MANUAL.md#unsigned-keeper-restart-from-a-reconstructed-kit).

<a id="evidence-and-history"></a>

## What evidence does and does not establish

Retained historical successes are reused only where exact source/dependency/fixture applicability holds. Changed affected cases and missing compositions are verified explicitly; no unchanged test body is rerun merely to increase a pass count. Local mocks, direct storage/funding, synthetic depth, controlled prices/clocks, receipt-only proofs and saved-wire seams remain labelled. Estimates, padded limits, body traces, receipts and end-to-end runtime are different measurements.

Original failures stay failures: c813 lost its node before final vectors; the daemon-storage campaign retains its incorrect timing assertion and missing final physical capture; c826/c827 setup failures and the first c828 target were not relabelled. Current c828 target2 passed separately, and the original mid-observer host snapshot remains separate from the later settled five-state comparison with zero nonambient differences and one periodic observer invocation-ID change. A later correction does not rewrite a prior source's result.

Historical report narratives and superseded compatibility pages are preserved at the pre-consolidation Git revision and indexed by the consolidation manifest; retained raw/structured evidence keeps original hashes and privacy. Old relative claims such as “current” or “fresh” refer only to that report's recorded source. No unchanged test body, financial workload, server call or external qualification was rerun for consolidation. Four new focused checks verify the changed review-package behavior described below; they are not another keeper or financial rehearsal.

## Documentation consolidation and verification

This review replaces 818 historical report Markdown files. The findings register preserves current actions, accepted policies and stable-ID assessments from all 40 retired human assessment ledgers, including the original 64, 310, 24 and 57-row registries. All report text was scanned for unresolved obligations; the register distinguishes source fixes, obsolete architecture, unresolved implementation questions and external qualification. That reconciliation is not proof that every historical obligation is solved.

Nineteen additional deprecated or duplicate pages were merged or retired. Component responsibilities now live in Architecture; legacy profile boundaries remain in Position V7; instructions and current context live in AGENTS, this review and the operator manual. Required technical references remain separate from assessment. The Todo retains its 83 stable IDs, statuses, decisions and current acceptance conditions while removing accumulated report chronology.

The [retirement manifest](../evidence/documentation-consolidation-20261127/RETIRED_DOCUMENTS.json) records every removed path, original blob, SHA-256 and current owner. Original narratives and taxonomy are available at [the exact pre-consolidation revision](https://github.com/ABEF/AAA/tree/fdd599c7698d0e1c0709a4a8b50130e5557ba508). Use a separate checkout of that revision to recover retired files, then the package's recorded producing release and tools to reproduce its original validation. Old package manifests describe their original tree; they were not rewritten to pretend the reduced checkout is complete.

Compiler output, size/source maps, analyzer records, required fixtures, transaction/receipt/state evidence and recovery evidence remain byte-exact. Required structured analyzer assessments remain because verification consumes them; they are not a second human findings register. Unrelated untracked drafts, private recovery packages and the four protected dirty files were excluded.

During the earlier documentation consolidation, the application-code adjustment admitted exactly this report into schema4 auditor bundles, after the existing path and secret checks. Schemas1–3 and all other report admission rules remain unchanged. Four new focused methods passed once: exact schema admission, actual pack/verify and byte preservation, old-schema refusal, and lookalike/other-report exclusion. No old test bodies ran. Generated callable/operator text, Todo consistency, current links and source-bound workload inventory are checked as affected documentation/build inputs. Exact verification receipts accompany the retirement manifest; this work does not qualify a running service or production release.

The consolidated findings retain important limitations often lost in short summaries: V10 canonical peers cannot rotate SeaDrop transport; spend budgets are per sender journal rather than automatically global across rotated keys; a conditional late-fee callback accounting question needs real dependency reachability evidence; thin full-wallet freshness and direct cold maximum-state gas remain open. Raw forwarding of unadmitted late royalties to an authenticated successor is already implemented, so the old permanent-stuck-receiver claim is superseded.

## Remaining work and operating boundaries

The 83 stable task IDs remain 35 done / 40 in progress / seven todo / one excluded at their recorded task scopes; complete acceptance packages are not thereby approved. Q01–Q07 and the 23-package sequence still require real independent markets/prices/routes, complete provider/fee/gas/workloads, actual authorities/OpenSea/VRF/content, matching current consumer/site/submission adoption, full operating interruption/restore/alerts/durability/sustained history, and independent audit/remediation and named approval. Pool choice remains operator-deferred. Deployment, sealing and public opening are separate irreversible gates.

Keep original Anvil8902, NFTs/LP/balances, pending/nonce/receipt/spend journals, dist overlay and all existing sites/services unchanged. Popldemo remains simulation; served poplint is its own unconfigured current3 profile, not the fresh candidate. Heartbeat remains user-paused. Preserve the four unrelated dirty files listed in AGENTS and all unrelated untracked work; never publish raw operational configuration, credentials, keys, passwords, keystores or private bundles. Public authority and service changes require their own explicit authorization.
